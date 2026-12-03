"""NEXT-EXPLAIN-02: "facts by reference" and the Anthropic provider for the explainer.

The model writes references (``{fact:lord10}``, ``{period:p2}``, ``{rule:r1}``,
``{gloss:mahadasha}``, ``{answer:a3}``, ``{prov:v1}``) and connecting words; the app renders
every fact from the answer.  The fake transports here check the validator, the renderer and the
wiring; the real-model gate is ``tests/explain_gate.py``.  All births are synthetic.
"""

import json
import re
from collections.abc import Callable
from datetime import UTC, datetime
from typing import Any

import httpx2
import pytest
from pydantic import SecretStr
from test_career_answer_wording import _ask
from test_explain_01 import (
    CAREER,
    PLAIN_WORDS_CACHE,
    PLAIN_WORDS_COUNTER,
    Writer,
    _answer,
    _by_text,
    _counter,  # noqa: F401 - the autouse fixture resets the counter and the cache
    _faithful,
    _items,
    _one,
    _service,
    _validate,
)

from astrologer.application.analyze import DeterministicAnalysisRequest
from astrologer.birth.models import BirthInput
from astrologer.common.config import Settings
from astrologer.composition.anthropic_messages import (
    AnthropicMessagesTransport,
    cost_usd,
)
from astrologer.composition.models import CompositionProviderRequest, DetailedComposedAnswer
from astrologer.composition.openai_compatible import LanguageModelTransportError
from astrologer.composition.plain_words import (
    OUTPUT_JSON_SCHEMA,
    PacketItem,
    literal_fact,
    references,
    render,
)
from astrologer.knowledge.glossary import active_glossary


def _period(packet: dict[str, object], start: str) -> str:
    return _by_text(packet, "periods", start)["ref"]


def _sentence(packet: dict[str, object], start: str) -> str:
    return _by_text(packet, "answer_sentences", start)["ref"]


# --- every rejection reason: one bad paragraph drops the whole explanation ------------------

REJECTIONS: dict[str, tuple[str, Callable[[dict[str, object]], dict[str, object]]]] = {
    # References.
    "malformed reference": ("malformed_reference", lambda p: _one(p, "{fact lagna} is first.")),
    "unknown reference": ("unknown_reference", lambda p: _one(p, "{fact:lord12}.")),
    "reference of the wrong kind": ("unknown_reference", lambda p: _one(p, "{period:lagna}.")),
    "no reference": (
        "uncited_paragraph",
        lambda p: _one(p, "Every chart begins with the Lagna and its houses."),
    ),
    "a reference twice": ("duplicate_reference", lambda p: _one(p, "{fact:lagna}. {fact:lagna}.")),
    # No literal fact in the model's own words.
    "digits": ("literal_number", lambda p: _one(p, "{fact:lagna}, and this lasts 17 years.")),
    "a number word": ("literal_number", lambda p: _one(p, "{fact:lagna}, one of twelve signs.")),
    "a month": ("literal_date", lambda p: _one(p, "{fact:lagna}, as it was in March.")),
    "a planet": ("literal_chart_name", lambda p: _one(p, "{fact:lagna}, and Saturn matters.")),
    "a sign": ("literal_chart_name", lambda p: _one(p, "{fact:lagna}, not Leo.")),
    "a nakshatra": ("literal_chart_name", lambda p: _one(p, "{fact:lagna}, near Rohini.")),
    "a house ordinal": ("literal_house", lambda p: _one(p, "{fact:lord10}, in the sixth house.")),
    "a lord in words": ("literal_house", lambda p: _one(p, "{fact:lagna}; the seventh lord too.")),
    "lord of the fourth": ("literal_house", lambda p: _one(p, "{fact:lagna}, lord of the fourth.")),
    # References cannot be linked into a new claim.
    "a fact placed in another fact": (
        "references_joined_by_claim",
        lambda p: _one(p, "{fact:lord10} in {fact:house10}."),
    ),
    "a causal link": (
        "references_joined_by_claim",
        lambda p: _one(p, "{fact:house10}, so {fact:lord10_in}."),
    ),
    "a period inside another": (
        "references_joined_by_claim",
        lambda p: _one(
            p,
            f"{_period(p, 'the Venus Antardasha')} inside {_period(p, 'the Mercury Mahadasha')}.",
        ),
    ),
    "a whole-sentence reference inside a sentence": (
        "sentence_reference_inside_sentence",
        lambda p: _one(p, "{fact:lagna} because {gloss:lagna} matters here.", topic="term"),
    ),
    "words appended to a rule": (
        "sentence_reference_inside_sentence",
        lambda p: _one(p, f"{_items(p, 'rules')[0]['ref']} and more.", topic="rule"),
    ),
    # The model's own words.
    "new interpretation": (
        "new_interpretation",
        lambda p: _one(p, f"{_items(p, 'rules')[0]['ref']} This brings fame.", topic="rule"),
    ),
    "ranking": ("ranking_wording", lambda p: _one(p, "{fact:lagna}. It is the best start.")),
    "certainty": ("certainty_wording", lambda p: _one(p, "{fact:lagna}. That is definite.")),
    "evaluative": ("evaluative_wording", lambda p: _one(p, "{fact:lord10}, a strong lord.")),
    "children guard": ("children_wording", lambda p: _one(p, "{fact:lord10}, like a son.")),
    "remedy": ("banned_term", lambda p: _one(p, "{fact:lord10}; a gemstone helps here.")),
    "uncited term": ("uncited_term", lambda p: _one(p, "{fact:lagna}, then the Mahadasha.")),
    "uncited source": (
        "uncited_source_or_timing_claim",
        lambda p: _one(p, "According to Parashara: {gloss:lagna}", topic="term"),
    ),
    "timing phrase": (
        "uncited_source_or_timing_claim",
        lambda p: _one(p, "{fact:lagna}, and change comes soon."),
    ),
    "term without glossary": (
        "term_without_glossary_entry",
        lambda p: _one(p, "{fact:lagna}.", "term"),
    ),
    "provisional without items": (
        "provisional_without_provisional_item",
        lambda p: _one(p, "This is provisional. {gloss:provisional}", topic="provisional"),
    ),
    "too short": ("too_short", lambda p: _one(p, "{fact:house1}.")),
    # Pilot (NEXT-EXPLAIN-02): a glossary entry copied into the text and then referenced.
    "copied reference text": (
        "copied_reference_text",
        lambda p: _one(
            p,
            "Notice there is no date: the Dasha dates shown are calculated periods, not dates "
            "of events. {gloss:no_date_or_ranking}",
            "no_date_or_ranking",
        ),
    ),
}


@pytest.mark.parametrize("case", sorted(REJECTIONS))
def test_rejected_paragraphs_drop_the_whole_explanation(case: str) -> None:
    reason, bad = REJECTIONS[case]

    def writer(packet: dict[str, object]) -> dict[str, object]:
        good = _faithful(packet)["paragraphs"]
        assert isinstance(good, list)
        return {"paragraphs": [*good[:2], *bad(packet)["paragraphs"]]}  # type: ignore[index]

    answer = _validate(writer)
    assert answer.plain_words is None
    assert PLAIN_WORDS_COUNTER.snapshot() == {"attempted": 1, f"rejected:{reason}": 1}
    # The deterministic answer is shown exactly as without the explainer.
    assert answer == _answer(_ask()).answers[0]


@pytest.mark.parametrize(
    "text",
    [
        "{fact:lagna}. Next, {fact:house10}.",
        "{fact:ruler10}, and {fact:lord10}.",
        "{fact:house10} or {fact:house1}.",
        "Here is the Lagna: {gloss:lagna}",
        "Here is the step. {fact:lagna}.",
    ],
)
def test_references_listed_or_in_their_own_sentences_are_accepted(text: str) -> None:
    answer = _validate(lambda p: _one(p, text + " {fact:lord10_in}."))
    assert answer.plain_words is not None, PLAIN_WORDS_COUNTER.snapshot()


# --- the renderer ---------------------------------------------------------------------------


def _items_by_id(*items: PacketItem) -> dict[str, PacketItem]:
    return {item.id: item for item in items}


def test_render_replaces_references_with_the_answers_text() -> None:
    items = _items_by_id(
        PacketItem(id="fact:lagna", kind="fact", text="your Lagna is Virgo"),
        PacketItem(
            id="period:p1", kind="period", text="the Mercury Mahadasha (11 Apr 2024 to 11 Apr 2041)"
        ),
        PacketItem(id="gloss:lagna", kind="gloss", text="The Lagna is the rising sign."),
    )
    text = "{fact:lagna}. The answer names {period:p1}. {gloss:lagna}. Then we read on."
    rendered, pieces = render(text, items)
    assert rendered == (
        "Your Lagna is Virgo. The answer names the Mercury Mahadasha (11 Apr 2024 to 11 Apr "
        "2041). The Lagna is the rising sign. Then we read on."
    )
    assert pieces == (
        "Your Lagna is Virgo",
        "the Mercury Mahadasha (11 Apr 2024 to 11 Apr 2041)",
        "The Lagna is the rising sign.",
    )
    assert references(text) == ("fact:lagna", "period:p1", "gloss:lagna")


def test_an_accepted_paragraph_is_shown_rendered_with_its_references_as_cites() -> None:
    answer = _validate(_faithful)
    assert answer.plain_words is not None, PLAIN_WORDS_COUNTER.snapshot()
    first = answer.plain_words.paragraphs[0]
    assert first.cites == (
        "fact:lagna",
        "fact:house1",
        "fact:house10",
        "fact:ruler10",
        "fact:lord10",
        "fact:lord10_in",
    )
    assert "{" not in first.text and "}" not in first.text
    assert "Your Lagna is Virgo, and your 1st house is Virgo." in first.text
    assert first.text.endswith("Your 10th lord is in Aquarius, your 6th house.")
    assert answer.plain_words.paragraphs[2].glossary_ids == ("mahadasha", "antardasha")


def test_literal_fact_names_the_first_literal() -> None:
    assert literal_fact("Counting on from there, it rules this house.") is None
    assert literal_fact("The first Mahadasha comes from the Moon's star.") == "literal_chart_name"
    assert literal_fact("Its first step") is None
    assert literal_fact("the second house") == "literal_house"
    assert literal_fact("in 2027") == "literal_number"


# --- the pilot's regressions (docs/review/explain-pilot-samples.md) -------------------------


def _period_texts(packet: dict[str, object]) -> dict[str, str]:
    return {item["ref"]: item["renders"] for item in _items(packet, "periods")}


@pytest.mark.parametrize(
    "text",
    [
        # Pilot sample 7's error, on this chart: the Antardasha's dates given to the Mahadasha.
        "The current Mahadasha is from 7 Sep 2026 to 5 Sep 2027.",
        # Pilot sample 5's error: one Antardasha's dates under another lord.
        "The Antardashas mentioned run from 5 Sep 2027 to 6 Jul 2030, and then from 7 Sep 2026.",
        "The period begins on September 5.",
    ],
)
def test_a_date_can_no_longer_be_written_by_the_model(text: str) -> None:
    """Wrong-period dates are impossible: the model may not write a date at all."""
    answer = _validate(lambda p: _one(p, "{fact:lagna}. " + text))
    assert answer.plain_words is None
    (reason,) = [key for key in PLAIN_WORDS_COUNTER.snapshot() if key.startswith("rejected:")]
    assert reason in {"rejected:literal_number", "rejected:literal_date"}


def test_a_period_reference_always_carries_its_own_dates() -> None:
    """The way the model now names a period: the app renders it with the answer's dates."""

    def writer(packet: dict[str, object]) -> dict[str, object]:
        mahadasha = _period(packet, "the Mercury Mahadasha")
        antardasha = _period(packet, "the Ketu Antardasha")
        return _one(packet, f"The answer names {mahadasha} and {antardasha}.")

    answer = _validate(writer)
    assert answer.plain_words is not None, PLAIN_WORDS_COUNTER.snapshot()
    assert answer.plain_words.paragraphs[0].text == (
        "The answer names the Mercury Mahadasha (11 Apr 2024 to 11 Apr 2041) and the Ketu "
        "Antardasha (7 Sep 2026 to 5 Sep 2027)."
    )


_PERIOD_TEXT = re.compile(
    r"^the (?P<name>.+) \((?P<start>\d{1,2} \w{3} \d{4}) to (?P<end>\d{1,2} \w{3} \d{4})"
    r"(?:, continuing past the window)?\)$"
)
_PLANET = re.compile(r"\b(Sun|Moon|Mars|Mercury|Jupiter|Venus|Saturn|Rahu|Ketu)\b")


def test_every_period_item_states_the_dates_its_answer_sentence_states() -> None:
    """Self-consistency over every domain: each period renders the planets and the exact dates
    of one answer sentence, never another period's dates."""
    service, fake = _service(lambda p: _one(p, "One term first. {gloss:house_lord}", "term"))
    for question in (
        CAREER,
        "Which is better for my career, 2027 or 2028?",
        "When will I get married?",
        "Will I get married in 2038?",
        "Which is better for wealth, 2027 or 2028?",
        "When will I buy a house?",
        "When will I have children?",
        "When will I finish my studies?",
    ):
        _answer(service, question)
    checked = 0
    for packet in fake.views():
        sentences = [item["renders"] for item in _items(packet, "answer_sentences")]
        for ref, text in _period_texts(packet).items():
            match = _PERIOD_TEXT.match(text)
            assert match is not None, (ref, text)
            planets = _PLANET.findall(match.group("name"))
            span = f"{match.group('start')} to {match.group('end')}"
            assert any(
                span in sentence and all(planet in sentence for planet in planets)
                for sentence in sentences
            ), (ref, text)
            checked += 1
    assert checked >= 20


MATCH_BIRTH = BirthInput(  # the benchmark's P_MATCH profile (synthetic)
    birth_date="1978-01-01", birth_time="12:00:00", timezone="UTC", latitude=0, longitude=0
)


def _match_answer(writer: Writer, question: str) -> DetailedComposedAnswer:
    service, _fake = _service(writer)
    return service.answer(
        DeterministicAnalysisRequest(
            birth_input=MATCH_BIRTH, as_of=datetime(2026, 1, 1, tzinfo=UTC), question=question
        )
    ).answers[0]


@pytest.mark.parametrize(
    "question", ["Compare my career in 2027 vs 2028", "How is my career in 2027?"]
)
def test_a_missing_applying_timing_indication_is_still_caught(question: str) -> None:
    """Pilot sample 3: the "no date" paragraph omitted the reviewed timing indication."""
    silent = _match_answer(
        lambda p: _one(
            p, "There is no event date. {gloss:no_date_or_ranking}", "no_date_or_ranking"
        ),
        question,
    )
    assert silent.plain_words is None
    assert PLAIN_WORDS_COUNTER.snapshot() == {"attempted": 1, "rejected:timing_match_not_cited": 1}

    PLAIN_WORDS_COUNTER.reset()
    PLAIN_WORDS_CACHE.clear()

    def says_so(packet: dict[str, object]) -> dict[str, object]:
        # NEXT-EXPLAIN-03: the payload names the reference to include, not whether it applies.
        applies = packet["no_date_paragraph_must_cite"]
        assert isinstance(applies, list) and len(applies) == 1
        return _one(
            packet,
            f"Notice the answer gives no date: {applies[0]} {{gloss:no_date_or_ranking}}",
            "no_date_or_ranking",
        )

    explained = _match_answer(says_so, question)
    assert explained.plain_words is not None, PLAIN_WORDS_COUNTER.snapshot()


def test_a_term_the_answer_does_not_use_is_still_not_explained() -> None:
    """Pilot: Mahadasha and Antardasha explained for answers that name no Dasha period."""
    writer = lambda p: _one(p, "This answer uses a term. {gloss:mahadasha}", "term")  # noqa: E731
    assert _validate(writer, "What about my wealth?").plain_words is None
    assert PLAIN_WORDS_COUNTER.snapshot() == {"attempted": 1, "rejected:term_not_in_answer": 1}
    PLAIN_WORDS_COUNTER.reset()
    PLAIN_WORDS_CACHE.clear()
    assert _validate(writer).plain_words is not None  # the Career 2027 answer does


# --- the packet and the prompt --------------------------------------------------------------


def test_the_model_reads_references_with_their_roles() -> None:
    """NEXT-EXPLAIN-03: each reference with its type (group) and role, never its rendered text;
    rules and used glossary entries also with their fixed text."""
    service, fake = _service(_faithful)
    _answer(service)
    (request,) = fake.requests
    assert "FACTS BY REFERENCE" in request.system_instructions
    assert request.output_json_schema == OUTPUT_JSON_SCHEMA
    packet = json.loads(request.user_payload_json)
    groups = ("answer_sentences", "periods", "facts", "rules", "glossary")
    for group in groups:
        for item in _items(packet, group):
            assert re.fullmatch(r"\{(answer|period|fact|rule|gloss):[a-z0-9_]+\}", item["ref"])
            assert item["role"]
            assert set(item) <= {"ref", "role", "answer_uses_term", "text"}
            assert "renders" not in item
    assert {i["ref"] for i in _items(packet, "glossary")} == {
        "{gloss:" + entry.id + "}" for entry in active_glossary().entries
    }


# --- the Anthropic provider (fake SDK client: no network, no key) ---------------------------


class _Block:
    def __init__(self, text: str) -> None:
        self.type = "text"
        self.text = text


class _Usage:
    input_tokens = 3100
    output_tokens = 410


class _Message:
    def __init__(self, text: str = '{"paragraphs": []}', stop_reason: str = "end_turn") -> None:
        self.content = [_Block(text)]
        self.stop_reason = stop_reason
        self.model = "claude-haiku-5-5"
        self.usage = _Usage()


class _Client:
    def __init__(self, result: Any) -> None:
        self.result = result
        self.calls: list[dict[str, Any]] = []
        self.messages = self

    def create(self, **kwargs: Any) -> Any:
        self.calls.append(kwargs)
        if isinstance(self.result, Exception):
            raise self.result
        return self.result


_REQUEST = CompositionProviderRequest(
    system_instructions="explain",
    user_payload_json='{"facts": []}',
    output_json_schema={"type": "object"},
)


def _transport(client: _Client) -> AnthropicMessagesTransport:
    return AnthropicMessagesTransport(
        api_key=SecretStr("sk-test-not-a-key"),
        timeout_seconds=12,
        client=client,  # type: ignore[arg-type]
    )


def test_the_anthropic_transport_sends_only_the_request_with_the_schema() -> None:
    client = _Client(_Message('{"paragraphs": [{"topic": "term", "text": "x"}]}'))
    response = _transport(client).complete(_REQUEST)
    (call,) = client.calls
    assert call["model"] == "claude-haiku-5-5"
    assert call["system"] == "explain"
    assert call["messages"] == [{"role": "user", "content": '{"facts": []}'}]
    assert call["thinking"] == {"type": "disabled"}
    assert call["output_config"] == {
        "effort": "low",
        "format": {"type": "json_schema", "schema": {"type": "object"}},
    }
    assert set(call) == {"model", "max_tokens", "system", "messages", "thinking", "output_config"}
    assert response.output_json == '{"paragraphs": [{"topic": "term", "text": "x"}]}'
    assert (response.provider_id, response.model_id) == ("anthropic", "claude-haiku-5-5")
    assert (response.input_tokens, response.output_tokens) == (3100, 410)


_HTTP_REQUEST = httpx2.Request("POST", "https://api.anthropic.invalid/v1/messages")


@pytest.mark.parametrize(
    ("result", "category", "status"),
    [
        (None, "timeout", None),
        (None, "provider_http", 529),
        (None, "network", None),
        (_Message(stop_reason="refusal"), "provider_refusal", None),
        (_Message(stop_reason="max_tokens"), "provider_response_truncated", None),
        (_Message(text="  "), "provider_response_shape", None),
    ],
)
def test_anthropic_errors_carry_a_category_only(
    result: Any, category: str, status: int | None, caplog: pytest.LogCaptureFixture
) -> None:
    import anthropic

    if category == "timeout":
        result = anthropic.APITimeoutError(request=_HTTP_REQUEST)
    elif category == "provider_http":
        result = anthropic.APIStatusError(
            "overloaded: echo of sk-test-not-a-key",
            response=httpx2.Response(529, request=_HTTP_REQUEST),
            body=None,
        )
    elif category == "network":
        result = anthropic.APIConnectionError(request=_HTTP_REQUEST)
    with pytest.raises(LanguageModelTransportError) as raised:
        _transport(_Client(result)).complete(_REQUEST)
    error = raised.value
    assert (error.category, error.http_status_code) == (category, status)
    assert (error.provider_id, error.model_id) == ("anthropic", "claude-haiku-5-5")
    assert "sk-test" not in str(error) and "sk-test" not in repr(error.args)


def test_cost_per_call_uses_the_haiku_list_price() -> None:
    assert cost_usd("claude-haiku-5-5", 3_000, 400) == pytest.approx(0.0005)
    assert cost_usd("claude-haiku-5-5", None, 400) is None
    assert cost_usd("unknown-model", 3_000, 400) is None


# --- settings and wiring --------------------------------------------------------------------


def _explainer_for(**settings: Any) -> Any:
    from starlette.requests import Request

    from astrologer.api.analyze import get_analysis_service, get_ask_jyotai_service
    from astrologer.astrology.dasha import VimshottariDashaEngine
    from astrologer.main import create_app

    # NEXT-PLAINWORDS-01: the live model is built only for the preview token with the explicit
    # LLM choice; ``preview=False`` sends neither header.
    preview = settings.pop("preview", True)
    token = "t" * 43
    engine = VimshottariDashaEngine()
    app = create_app(
        Settings(_env_file=None, explainer_preview_token=token, **settings)  # type: ignore[call-arg]
    )
    headers = (
        [(b"x-jyotai-preview", token.encode()), (b"x-jyotai-preview-explainer", b"llm")]
        if preview
        else []
    )
    request = Request({"type": "http", "app": app, "headers": headers})
    return get_ask_jyotai_service(request, get_analysis_service(engine), engine)._explainer


def test_explainer_provider_settings_default_to_the_llm_transport(
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    # Hermetic: a developer shell may export the key (NEXT-EXPLAIN-PREVIEW).
    monkeypatch.delenv("EXPLAINER_API_KEY", raising=False)
    settings = Settings(_env_file=None)  # type: ignore[call-arg]
    assert (settings.explainer_provider, settings.explainer_model) == ("llm", "claude-haiku-5-5")
    assert settings.explainer_api_key is None
    assert _explainer_for(preview=False) is None


def test_the_anthropic_explainer_reads_its_key_from_the_environment(
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    monkeypatch.setenv("EXPLAINER_API_KEY", "sk-test-from-env")
    settings = Settings(_env_file=None)  # type: ignore[call-arg]
    assert settings.explainer_api_key is not None
    assert "sk-test-from-env" not in repr(settings) and "sk-test-from-env" not in str(settings)
    explainer = _explainer_for(explainer_provider="anthropic")
    assert isinstance(explainer._transport, AnthropicMessagesTransport)
    assert explainer._namespace == "anthropic:claude-haiku-5-5"
    assert explainer._deadline_seconds == 12.0


def test_without_its_key_the_anthropic_explainer_stays_off(
    monkeypatch: pytest.MonkeyPatch, caplog: pytest.LogCaptureFixture
) -> None:
    monkeypatch.delenv("EXPLAINER_API_KEY", raising=False)
    assert _explainer_for(explainer_provider="anthropic") is None
    assert "explainer_api_key_unset provider=anthropic explainer=off" in caplog.text
