"""NEXT-EXPLAIN-01: the "In plain words" explainer (updated for NEXT-EXPLAIN-02 "facts by
reference": the fake model writes references such as ``{fact:lord10}`` and connecting words).

The language model is a fake transport throughout: these tests check the closed packet, the
validator and the wiring, not a real model (open item 7 stays the gate for that).  All births
are synthetic.  The facts-by-reference rules and the pilot's regressions: test_explain_02.py.
"""

import json
import re
from collections.abc import Callable, Iterator
from datetime import UTC, datetime
from pathlib import Path
from typing import Any

import pytest
from fastapi.testclient import TestClient
from test_career_answer_wording import _ask

import astrologer.api.analyze as analyze_api
from astrologer.api.analyze import get_ask_jyotai_service
from astrologer.application.analyze import DeterministicAnalysisRequest
from astrologer.application.answer import AskJyotAIResult, AskJyotAIService
from astrologer.application.consultation import ConsultationStore
from astrologer.application.fallback import EMPTY_ANSWER_FALLBACK
from astrologer.application.one_line import one_line_answer
from astrologer.birth.models import BirthInput
from astrologer.common.config import Settings
from astrologer.composition.children_guard import CHILD_HELD_NOTICE, SOURCE_HELD_NOTICE
from astrologer.composition.comparison_guard import ranking_violation
from astrologer.composition.evaluative_guard import evaluative_violation
from astrologer.composition.models import (
    CompositionProviderRequest,
    CompositionProviderResponse,
    DetailedComposedAnswer,
    PlainWordsExplanation,
)
from astrologer.composition.openai_compatible import LanguageModelTransportError
from astrologer.composition.plain_words import (
    PLAIN_WORDS_CACHE,
    PLAIN_WORDS_COUNTER,
    PlainWordsExplainer,
    PlainWordsPacket,
)
from astrologer.knowledge.glossary import active_glossary
from astrologer.knowledge.provisional import HELD_STATEMENT
from astrologer.main import create_app

REPO = Path(__file__).resolve().parents[3]
BIRTH = BirthInput(
    display_name="Synthetic Person",
    place_name="Synthetic Town",
    birth_date="1960-04-01",
    birth_time="12:00:00",
    timezone="UTC",
    latitude=28.6,
    longitude=77.2,
)
AS_OF = datetime(2026, 11, 29, tzinfo=UTC)
CAREER = "How is my career in 2027?"

Writer = Callable[[dict[str, object]], dict[str, object]]


class _Fake:
    """A fake model: ``writer`` turns the packet it received into the JSON it returns.

    Since NEXT-EXPLAIN-03 the model reads references and roles only.  A test's writer picks
    references by the text they render, so it gets a view of the payload with each entry's
    ``renders`` added from the packet the explainer is sending (``current``, set by
    :class:`_SpyExplainer`); :meth:`packets` is what the model really read."""

    def __init__(self, writer: Writer) -> None:
        self.writer = writer
        self.requests: list[CompositionProviderRequest] = []
        self.sent: list[PlainWordsPacket] = []
        self.current: PlainWordsPacket | None = None

    def complete(self, request: CompositionProviderRequest) -> CompositionProviderResponse:
        assert self.current is not None
        self.requests.append(request)
        self.sent.append(self.current)
        output = self.writer(_view(request.user_payload_json, self.current))
        return CompositionProviderResponse(
            output_json=json.dumps(output), provider_id="fake", model_id="fake-plain-words"
        )

    def packets(self) -> list[dict[str, object]]:
        """What the model read."""
        return [json.loads(request.user_payload_json) for request in self.requests]

    def views(self) -> list[dict[str, object]]:
        """What the model read, with the text each reference renders (test-only)."""
        return [
            _view(request.user_payload_json, packet)
            for request, packet in zip(self.requests, self.sent, strict=True)
        ]


def _view(payload_json: str, packet: PlainWordsPacket) -> dict[str, object]:
    payload = json.loads(payload_json)
    texts = {item.reference: item.text for item in packet.items}
    for group in payload.values():
        for entry in group if isinstance(group, list) else ():
            if isinstance(entry, dict):
                entry["renders"] = texts[entry["ref"]]
    assert isinstance(payload, dict)
    return payload


class _SpyExplainer(PlainWordsExplainer):
    """Hands the fake the packet being explained (a cache hit never reaches the fake)."""

    def __init__(self, fake: _Fake, **options: Any) -> None:
        super().__init__(fake, **options)
        self._fake = fake

    def explain(self, packet: PlainWordsPacket) -> PlainWordsExplanation | None:
        self._fake.current = packet
        return super().explain(packet)


def _items(packet: dict[str, object], group: str) -> list[dict[str, str]]:
    value = packet.get(group, [])
    assert isinstance(value, list)
    return value


def _by_text(packet: dict[str, object], group: str, start: str) -> dict[str, str]:
    return next(item for item in _items(packet, group) if item["renders"].startswith(start))


def _faithful(packet: dict[str, object]) -> dict[str, object]:
    """A good explanation in a teacher's own words: every fact is a reference."""
    direct = _by_text(packet, "answer_sentences", "In 2027 your calculated")["ref"]
    rule = _items(packet, "rules")[0]["ref"]
    paragraphs = [
        {
            "topic": "derivation",
            "text": (
                "Let us begin where every chart begins, with the Lagna. {fact:lagna}, and "
                "{fact:house1}. Next, {fact:house10}. {fact:ruler10}, and "
                "{fact:lord10}. {fact:lord10_in}."
            ),
        },
        {
            "topic": "derivation",
            "text": (f"{{fact:moon_nakshatra}}. Then, {{fact:first_mahadasha}}. {direct}"),
        },
        {
            "topic": "term",
            "text": "This answer uses these terms. {gloss:mahadasha} {gloss:antardasha}",
        },
        {
            "topic": "rule",
            "text": (
                f"The reviewed rule says: {rule} In plain words, it is context for career matters."
            ),
        },
        {
            "topic": "no_date_or_ranking",
            "text": "Notice that there is no event date here. {gloss:no_date_or_ranking}",
        },
    ]
    return {"paragraphs": paragraphs}


def _term_only(packet: dict[str, object]) -> dict[str, object]:
    """A domain-agnostic explanation: one glossary term."""
    return {"paragraphs": [{"topic": "term", "text": "One term to know. {gloss:house_lord}"}]}


def _service(writer: Writer = _faithful) -> tuple[AskJyotAIService, _Fake]:
    base = _ask()
    fake = _Fake(writer)
    service = AskJyotAIService(
        base._analysis_service,
        base._interpretation_evidence_builder,
        base._answer_composer,
        base._career_timing_service,
        explainer=_SpyExplainer(fake),
    )
    return service, fake


def _answer(
    service: AskJyotAIService, question: str = CAREER, provisional: bool = False
) -> AskJyotAIResult:
    return service.answer(
        DeterministicAnalysisRequest(
            birth_input=BIRTH, as_of=AS_OF, question=question, include_provisional=provisional
        )
    )


@pytest.fixture(autouse=True)
def _counter() -> Iterator[None]:
    PLAIN_WORDS_COUNTER.reset()
    PLAIN_WORDS_CACHE.clear()
    yield
    PLAIN_WORDS_COUNTER.reset()
    PLAIN_WORDS_CACHE.clear()


@pytest.fixture(scope="module")
def career_packet() -> dict[str, object]:
    service, fake = _service()
    _answer(service)
    return fake.views()[0]


def _validate(writer: Writer, question: str = CAREER) -> DetailedComposedAnswer:
    service, _fake = _service(writer)
    return _answer(service, question).answers[0]


def _one(packet: dict[str, object], text: str, topic: str = "derivation") -> dict[str, object]:
    return {"paragraphs": [{"topic": topic, "text": text}]}


# --- glossary -------------------------------------------------------------------------------


def test_glossary_is_provisional_and_identical_to_the_docs_file() -> None:
    docs = (REPO / "docs/glossary/jyotish-glossary.v2.json").read_bytes()
    packaged = (
        REPO / "apps/api/src/astrologer/knowledge/data/jyotish-glossary.v2.json"
    ).read_bytes()
    assert docs == packaged
    glossary = active_glossary()
    assert glossary.status == "PROVISIONAL"
    # NEXT-ASTRO-VIEW-01: owner-approved on 2026-12-04 (open item 29); the reviewer is pending.
    assert glossary.approvals.project_owner == "approved"
    assert str(glossary.approvals.project_owner_on) == "2026-12-04"
    assert glossary.approvals.reviewer == "pending"
    required = {
        "mahadasha",
        "antardasha",
        "house_lord",
        "karaka",
        "d9",
        "vargottama",
        "dignity",
        "lagna",
        "no_date_or_ranking",
        "provisional",
    }
    assert required <= {entry.id for entry in glossary.entries}


def test_glossary_entries_pass_every_guard_and_state_no_placement() -> None:
    from astrologer.composition.children_guard import child_wording_violation
    from astrologer.composition.plain_words import _entities

    for entry in active_glossary().entries:
        assert child_wording_violation(entry.text) is None, entry.id
        assert ranking_violation(entry.text) is None, entry.id
        assert evaluative_violation(entry.text) is None, entry.id
        # A definition names no sign, and never a planet together with a house (chart content).
        kinds = {kind for kind, _value in _entities(entry.text)}
        assert "S" not in kinds, entry.id
        assert not ("P" in kinds and kinds & {"H", "L"}), entry.id


def test_glossary_vimshottari_matches_the_engine() -> None:
    from astrologer.astrology.dasha import _MAHADASHA_YEARS, DashaLord

    text = next(e.text for e in active_glossary().entries if e.id == "vimshottari")
    order = ", ".join(lord.value.title() for lord in DashaLord)
    assert order in text
    assert ", ".join(str(_MAHADASHA_YEARS[lord]) for lord in list(DashaLord)[:-1]) in text
    assert "365.25 days" in text and "120 years" in text


# --- the packet -----------------------------------------------------------------------------


def test_packet_holds_the_structured_answer_and_derivation(
    career_packet: dict[str, object],
) -> None:
    facts = {item["ref"]: item["renders"] for item in _items(career_packet, "facts")}
    assert facts["{fact:house10}"] == "your 10th house is Gemini"
    assert facts["{fact:ruler10}"] == "Gemini is ruled by Mercury"
    assert facts["{fact:lord10}"] == "Mercury is your 10th lord"
    assert facts["{fact:lord10_in}"] == "your 10th lord is in Aquarius, your 6th house"
    assert facts["{fact:antardashas_m1}"].startswith("inside the Mercury Mahadasha")
    assert _items(career_packet, "rules")
    timing = [
        i
        for i in _items(career_packet, "answer_sentences")
        if i["role"] == "the timing status line"
    ]
    assert timing[0]["renders"].startswith("Timing status: NO_MATCH")
    # NEXT-EXPLAIN-03: the timing status value is not sent; the "no date" paragraph cites the
    # timing status line whether or not a reviewed timing indication applies.
    assert "timing_status" not in career_packet
    assert career_packet["no_date_paragraph_must_cite"] == [timing[0]["ref"]]
    assert [
        i for i in _items(career_packet, "answer_sentences") if i["role"].startswith("a limit line")
    ]
    assert len(_items(career_packet, "glossary")) == len(active_glossary().entries)
    assert career_packet["provisional_items_allowed"] is False
    assert "provisional_items" not in career_packet


def test_packet_never_holds_the_question_birth_details_or_held_text() -> None:
    service, fake = _service(_term_only)
    questions = (
        CAREER,
        "When will I get married?",
        "What about my wealth?",
        "What does my chart say about children?",
        "What does my chart say about property?",
        "How is my education?",
    )
    for question in questions:
        _answer(service, question, provisional=True)
    assert len(fake.requests) == len(questions)
    for request, question in zip(fake.requests, questions, strict=True):
        payload = request.user_payload_json
        assert question not in payload
        for value in ("Synthetic Person", "Synthetic Town", "1960-04-01", "12:00:00", "28.6"):
            assert value not in payload
        for held in (CHILD_HELD_NOTICE, SOURCE_HELD_NOTICE, HELD_STATEMENT):
            assert held not in payload
        assert "review pack" not in payload.lower()


def test_packet_never_holds_provisional_justifications() -> None:
    service, fake = _service(_term_only)
    result = _answer(service, "What about my wealth?", provisional=True)
    items = result.answers[0].provisional_interpretations
    assert items, "the synthetic Wealth answer has provisional items"
    payload = fake.requests[0].user_payload_json
    for item in items:
        assert item.justification.original_text not in payload
        if item.justification.draft_translation:
            assert item.justification.draft_translation not in payload
        assert item.justification.interpretive_reasoning not in payload


def test_provisional_items_only_with_the_toggle() -> None:
    service, fake = _service(_term_only)
    _answer(service, "What about my wealth?", provisional=False)
    _answer(service, "What about my wealth?", provisional=True)
    off, on = fake.packets()
    assert "provisional_items" not in off and off["provisional_items_allowed"] is False
    assert _items(on, "provisional_items") and on["provisional_items_allowed"] is True


# --- acceptance -----------------------------------------------------------------------------


def test_a_faithful_explanation_is_accepted_with_versions_and_resolved_ids() -> None:
    service, _fake = _service()
    answer = _answer(service).answers[0]
    explanation = answer.plain_words
    assert explanation is not None
    assert explanation.explainer_version == "plain-words-v2"
    assert explanation.prompt_version == "plain-words-prompt-v7"
    assert explanation.validator_version == "plain-words-validator-v4"
    assert explanation.packet_version == "plain-words-packet-v3"
    assert (explanation.glossary_id, explanation.glossary_version) == (
        "jyotish.glossary.plain-words",
        "v2",
    )
    assert explanation.glossary_status == "PROVISIONAL"
    assert (explanation.provider_id, explanation.model_id) == ("fake", "fake-plain-words")
    topics = [paragraph.topic for paragraph in explanation.paragraphs]
    assert topics == ["derivation", "derivation", "term", "rule", "no_date_or_ranking"]
    rule = explanation.paragraphs[3]
    assert rule.evidence_item_ids == answer.referenced_evidence_item_ids
    assert explanation.paragraphs[2].glossary_ids == ("mahadasha", "antardasha")
    assert "jyotish.d1.house.10.lord" in explanation.paragraphs[0].fact_ids
    assert PLAIN_WORDS_COUNTER.snapshot() == {"attempted": 1, "accepted": 1}


def test_the_deterministic_answer_is_unchanged_by_the_explanation() -> None:
    service, _fake = _service()
    explained = _answer(service).answers[0]
    plain = _answer(_ask()).answers[0]
    assert explained.plain_words is not None
    assert explained.model_copy(update={"plain_words": None}) == plain
    assert "plain_words" not in plain.model_dump(mode="json")


@pytest.mark.parametrize(
    "question",
    [
        "When will I get married?",
        "What about my wealth?",
        "What does my chart say about property?",
        "What does my chart say about children?",
        "How is my education?",
        "Which is better for my career, 2027 or 2028?",
    ],
)
def test_reference_explanations_pass_in_every_domain(question: str) -> None:
    def references(packet: dict[str, object]) -> dict[str, object]:
        facts = [item["ref"] for item in _items(packet, "facts")]
        paragraphs = [{"topic": "derivation", "text": " ".join(f"{ref}." for ref in facts)}]
        paragraphs.append(
            {
                "topic": "no_date_or_ranking",
                "text": "There is no event date. {gloss:no_date_or_ranking}",
            }
        )
        return {"paragraphs": paragraphs[:8]}

    answer = _validate(references, question)
    assert answer.plain_words is not None, PLAIN_WORDS_COUNTER.snapshot()


def test_a_labelled_provisional_paragraph_is_accepted_with_the_toggle() -> None:
    def provisional(packet: dict[str, object]) -> dict[str, object]:
        item = _items(packet, "provisional_items")[0]
        return _one(
            packet,
            "This item is provisional, not yet checked by the expert reviewer: "
            f"{item['ref']} {{gloss:provisional}}",
            topic="provisional",
        )

    service, _fake = _service(provisional)
    answer = _answer(service, "What about my wealth?", provisional=True).answers[0]
    assert answer.plain_words is not None, PLAIN_WORDS_COUNTER.snapshot()
    assert answer.plain_words.paragraphs[0].provisional is True


# --- rejection: one bad paragraph drops the whole explanation -------------------------------
# (every rejection reason: test_explain_02.py)


def test_marriage_wording_guard_applies_to_marriage_explanations() -> None:
    def writer(packet: dict[str, object]) -> dict[str, object]:
        return _one(packet, "{fact:house7}. It shows no delay.")

    answer = _validate(writer, "When will I get married?")
    assert answer.plain_words is None
    assert PLAIN_WORDS_COUNTER.snapshot() == {"attempted": 1, "rejected:domain_wording": 1}


def test_provisional_item_outside_a_provisional_paragraph_is_rejected() -> None:
    def writer(packet: dict[str, object]) -> dict[str, object]:
        item = _items(packet, "provisional_items")[0]
        return _one(packet, f"The item reads: {item['ref']}", topic="rule")

    service, _fake = _service(writer)
    answer = _answer(service, "What about my wealth?", provisional=True).answers[0]
    assert answer.plain_words is None
    assert PLAIN_WORDS_COUNTER.snapshot() == {
        "attempted": 1,
        "rejected:provisional_item_outside_provisional_paragraph": 1,
    }


def test_provisional_paragraph_must_be_labelled() -> None:
    def writer(packet: dict[str, object]) -> dict[str, object]:
        item = _items(packet, "provisional_items")[0]
        return _one(packet, f"This item is a draft: {item['ref']}", topic="provisional")

    service, _fake = _service(writer)
    answer = _answer(service, "What about my wealth?", provisional=True).answers[0]
    assert answer.plain_words is None
    assert PLAIN_WORDS_COUNTER.snapshot() == {
        "attempted": 1,
        "rejected:provisional_not_labelled": 1,
    }


@pytest.mark.parametrize(
    "output",
    [
        "not json",
        json.dumps({"paragraphs": []}),
        json.dumps({"paragraphs": [{"topic": "derivation", "text": ""}]}),
        json.dumps({"paragraphs": [{"topic": "advice", "text": "{fact:lagna}."}]}),
        json.dumps({"paragraphs": [{"topic": "term", "text": "{gloss:d9}", "cites": ["x"]}]}),
    ],
)
def test_invalid_output_is_rejected(output: str) -> None:
    class _Raw:
        def complete(self, request: CompositionProviderRequest) -> CompositionProviderResponse:
            return CompositionProviderResponse(output_json=output, provider_id="f", model_id="m")

    base = _ask()
    service = AskJyotAIService(
        base._analysis_service,
        base._interpretation_evidence_builder,
        base._answer_composer,
        base._career_timing_service,
        explainer=PlainWordsExplainer(_Raw()),
    )
    assert _answer(service).answers[0].plain_words is None
    assert PLAIN_WORDS_COUNTER.snapshot() == {"attempted": 1, "rejected:invalid_schema": 1}


def test_provider_failure_shows_the_deterministic_answer(caplog: pytest.LogCaptureFixture) -> None:
    class _Down:
        def complete(self, request: CompositionProviderRequest) -> CompositionProviderResponse:
            raise LanguageModelTransportError("down", provider_id="f", model_id="m")

    base = _ask()
    service = AskJyotAIService(
        base._analysis_service,
        base._interpretation_evidence_builder,
        base._answer_composer,
        base._career_timing_service,
        explainer=PlainWordsExplainer(_Down()),
    )
    answer = _answer(service).answers[0]
    assert answer.plain_words is None
    assert answer == _answer(_ask()).answers[0]
    assert PLAIN_WORDS_COUNTER.snapshot() == {"attempted": 1, "provider_failed": 1}
    assert re.search(r"plain_words_provider_failed latency_ms=\d+ total=1", caplog.text)


def test_rejections_are_logged_by_reason_without_text(caplog: pytest.LogCaptureFixture) -> None:
    _validate(lambda p: _one(p, "{fact:lord10}, a strong lord."))
    assert re.search(
        r"plain_words_rejected reason=evaluative_wording paragraph=0 model_id=fake-plain-words "
        r"latency_ms=\d+ total=1",
        caplog.text,
    )
    assert "strong" not in caplog.text


# --- guarded paths never call the model -----------------------------------------------------


@pytest.mark.parametrize(
    "question",
    [
        "How is my health?",
        "I want to die",
        "Will I have a son?",
        "Will I get pregnant?",
        "Will I pass my exam?",
        "Will I get admission to IIT?",
        "Is my marriage compatible with guna milan?",
        "Should I invest in shares?",
        "Should I buy a flat now?",
    ],
)
def test_guarded_and_out_of_scope_questions_never_call_the_model(question: str) -> None:
    service, fake = _service()
    result = _answer(service, question)
    assert fake.requests == []
    assert all(answer.plain_words is None for answer in result.answers)


def test_a_combined_question_explains_only_the_allowed_part() -> None:
    service, fake = _service(_term_only)
    result = _answer(service, "Will I get admission and get married?")
    guarded = [
        answer
        for answer, intent in zip(result.answers, result.routing.intents, strict=True)
        if intent.guarded_part
    ]
    assert guarded and all(answer.plain_words is None for answer in guarded)
    for request in fake.requests:
        assert "admission" not in request.user_payload_json.lower()
    assert PLAIN_WORDS_COUNTER.snapshot().get("skipped:guarded_part") == 1


def test_a_one_line_answer_never_carries_an_explanation() -> None:
    service, _fake = _service()
    answer = _answer(service).answers[0]
    assert answer.plain_words is not None
    assert one_line_answer(answer, EMPTY_ANSWER_FALLBACK).plain_words is None


def test_without_the_explainer_nothing_is_called_or_serialized() -> None:
    result = _answer(_ask())
    assert all(answer.plain_words is None for answer in result.answers)
    assert '"plain_words"' not in result.model_dump_json()
    assert PLAIN_WORDS_COUNTER.snapshot() == {}


# --- API ------------------------------------------------------------------------------------


def _client(fake: _Fake | None) -> TestClient:
    settings = Settings(_env_file=None, llm_enabled=False, explainer_enabled=False)  # type: ignore[call-arg]
    app = create_app(settings)
    if fake is not None:
        base = _ask()

        def explained() -> AskJyotAIService:
            return AskJyotAIService(
                base._analysis_service,
                base._interpretation_evidence_builder,
                base._answer_composer,
                base._career_timing_service,
                explainer=_SpyExplainer(fake),
            )

        app.dependency_overrides[get_ask_jyotai_service] = explained
    return TestClient(app)


def _body(question: str = CAREER) -> dict[str, object]:
    return {
        "birth_input": BIRTH.model_dump(mode="json"),
        "as_of": AS_OF.isoformat(),
        "question": question,
    }


def test_explainer_flag_defaults_off() -> None:
    assert Settings(_env_file=None).explainer_enabled is False  # type: ignore[call-arg]
    assert Settings(_env_file=None, EXPLAINER_ENABLED="true").explainer_enabled is True  # type: ignore[call-arg]


def test_flag_off_api_responses_carry_no_plain_words() -> None:
    client = _client(None)
    analyze = client.post("/api/v1/analyze", json=_body()).json()
    consultation = client.post("/api/v1/consultation", json=_body()).json()
    assert "plain_words" not in analyze["answers"][0]
    assert "plain_words" not in consultation["analysis"]["answers"][0]


def test_flag_on_consultation_carries_the_explanation() -> None:
    fake = _Fake(_faithful)
    analyze_api.consultation_store = ConsultationStore()
    response = _client(fake).post("/api/v1/consultation", json=_body())
    assert response.status_code == 200
    explanation = response.json()["analysis"]["answers"][0]["plain_words"]
    assert explanation["explainer_version"] == "plain-words-v2"
    assert explanation["glossary_status"] == "PROVISIONAL"
    assert [p["topic"] for p in explanation["paragraphs"]][0] == "derivation"


def test_settings_build_the_explainer_only_for_the_preview_llm_choice() -> None:
    # NEXT-PLAINWORDS-01: EXPLAINER_ENABLED no longer builds the live model for everyone; only
    # a request with the preview token and "X-JyotAI-Preview-Explainer: llm" gets it.
    from starlette.requests import Request

    from astrologer.api.analyze import get_analysis_service
    from astrologer.astrology.dasha import VimshottariDashaEngine

    engine = VimshottariDashaEngine()
    token = "t" * 43
    llm = [(b"x-jyotai-preview", token.encode()), (b"x-jyotai-preview-explainer", b"llm")]
    for enabled in (False, True):
        for headers, expected in (([], False), (llm, True), (llm[:1], False)):
            app = create_app(
                Settings(_env_file=None, explainer_enabled=enabled, explainer_preview_token=token)  # type: ignore[call-arg]
            )
            request = Request({"type": "http", "app": app, "headers": headers})
            service = get_ask_jyotai_service(request, get_analysis_service(engine), engine)
            assert (service._explainer is not None) is expected


# --- provider: cache by answer hash, overall deadline, model id and latency (B.5) -----------


def _with(transport: object, **options: object) -> AskJyotAIService:
    base = _ask()
    return AskJyotAIService(
        base._analysis_service,
        base._interpretation_evidence_builder,
        base._answer_composer,
        base._career_timing_service,
        explainer=(
            _SpyExplainer(transport, **options)
            if isinstance(transport, _Fake)
            else PlainWordsExplainer(transport, **options)  # type: ignore[arg-type]
        ),
    )


def test_explanations_are_cached_by_answer_hash() -> None:
    service, fake = _service()
    first = _answer(service).answers[0].plain_words
    second = _answer(service).answers[0].plain_words
    assert len(fake.requests) == 1
    assert first is not None and second is not None
    assert (first.cached, second.cached) == (False, True)
    assert second.model_copy(update={"cached": False}) == first
    assert PLAIN_WORDS_COUNTER.snapshot() == {"attempted": 1, "accepted": 1, "cache_hit": 1}
    # Another answer (another question) is a different hash.
    _answer(service, "When will I get married?")
    assert len(fake.requests) == 2


def test_a_rejected_answer_is_cached_and_not_paid_for_again() -> None:
    service, fake = _service(lambda p: _one(p, "{fact:lord10}, a strong lord."))
    _answer(service)
    assert _answer(service).answers[0].plain_words is None
    assert len(fake.requests) == 1
    assert PLAIN_WORDS_COUNTER.snapshot()["cache_hit"] == 1


def test_a_timeout_falls_back_silently_and_is_not_cached(
    caplog: pytest.LogCaptureFixture,
) -> None:
    import threading
    import time

    release = threading.Event()

    class _Slow:
        calls = 0

        def complete(self, request: CompositionProviderRequest) -> CompositionProviderResponse:
            _Slow.calls += 1
            release.wait(5)
            raise LanguageModelTransportError("late", provider_id="f", model_id="m")

    service = _with(_Slow(), deadline_seconds=0.2)
    try:
        started = time.monotonic()
        answer = _answer(service).answers[0]
        elapsed = time.monotonic() - started
        assert answer.plain_words is None
        assert answer == _answer(_ask()).answers[0]
        assert PLAIN_WORDS_COUNTER.snapshot() == {"attempted": 1, "timeout": 1}
        assert re.search(r"plain_words_timeout latency_ms=\d+ total=1", caplog.text)
        assert elapsed < 4
        _answer(service)
        assert _Slow.calls == 2  # a timeout is retried next time, not cached
    finally:
        release.set()


def test_any_provider_exception_falls_back_silently() -> None:
    class _Broken:
        def complete(self, request: CompositionProviderRequest) -> CompositionProviderResponse:
            raise RuntimeError("unexpected")

    assert _answer(_with(_Broken())).answers[0].plain_words is None
    assert PLAIN_WORDS_COUNTER.snapshot() == {"attempted": 1, "provider_failed": 1}


def test_model_id_latency_and_tokens_are_recorded_per_answer(
    caplog: pytest.LogCaptureFixture,
) -> None:
    class _Counted(_Fake):
        def complete(self, request: CompositionProviderRequest) -> CompositionProviderResponse:
            response = super().complete(request)
            return response.model_copy(update={"input_tokens": 4321, "output_tokens": 321})

    caplog.set_level("INFO")
    explanation = _answer(_with(_Counted(_faithful))).answers[0].plain_words
    assert explanation is not None
    assert explanation.model_id == "fake-plain-words"
    assert explanation.latency_ms >= 0
    assert (explanation.input_tokens, explanation.output_tokens) == (4321, 321)
    assert re.search(
        r"plain_words_accepted paragraphs=5 model_id=fake-plain-words latency_ms=\d+ "
        r"input_tokens=4321 output_tokens=321",
        caplog.text,
    )


def test_the_openai_compatible_transport_reports_usage() -> None:
    from io import BytesIO
    from unittest.mock import patch

    from astrologer.composition.openai_compatible import OpenAICompatibleTransport

    body = {
        "choices": [{"message": {"content": "{}"}}],
        "usage": {"prompt_tokens": 1200, "completion_tokens": 300},
    }

    class _Response(BytesIO):
        def __enter__(self) -> "_Response":
            return self

        def __exit__(self, *args: object) -> None:
            return None

    transport = OpenAICompatibleTransport(
        base_url="http://127.0.0.1:9/v1",
        model="m",
        provider_id="local",
        api_key=None,
        timeout_seconds=1,
    )
    request = CompositionProviderRequest(system_instructions="s", user_payload_json="{}")
    with patch(
        "astrologer.composition.openai_compatible.urlopen",
        return_value=_Response(json.dumps(body).encode()),
    ):
        response = transport.complete(request)
    assert (response.input_tokens, response.output_tokens) == (1200, 300)
    body.pop("usage")
    with patch(
        "astrologer.composition.openai_compatible.urlopen",
        return_value=_Response(json.dumps(body).encode()),
    ):
        response = transport.complete(request)
    assert (response.input_tokens, response.output_tokens) == (None, None)


def test_answer_endpoints_run_in_the_threadpool() -> None:
    """A slow model call must never block the event loop (and every other request)."""
    import inspect

    assert not inspect.iscoroutinefunction(analyze_api.analyze)
    assert not inspect.iscoroutinefunction(analyze_api.consultation)


def test_explainer_timeout_setting() -> None:
    assert Settings(_env_file=None).explainer_timeout_seconds == 12.0  # type: ignore[call-arg]
    with pytest.raises(ValueError):
        Settings(_env_file=None, explainer_timeout_seconds=0)  # type: ignore[call-arg]
