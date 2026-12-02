"""NEXT-EXPLAIN-01: the "In plain words" explainer.

The language model is a fake transport throughout: these tests check the closed packet, the
validator and the wiring, not a real model (open item 7 stays the gate for that).  All births
are synthetic.
"""

import json
import re
from collections.abc import Callable, Iterator
from datetime import UTC, datetime
from pathlib import Path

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
)
from astrologer.composition.openai_compatible import LanguageModelTransportError
from astrologer.composition.plain_words import (
    PLAIN_WORDS_CACHE,
    PLAIN_WORDS_COUNTER,
    PlainWordsExplainer,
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
    """A fake model: ``writer`` turns the packet it received into the JSON it returns."""

    def __init__(self, writer: Writer) -> None:
        self.writer = writer
        self.requests: list[CompositionProviderRequest] = []

    def complete(self, request: CompositionProviderRequest) -> CompositionProviderResponse:
        self.requests.append(request)
        output = self.writer(json.loads(request.user_payload_json))
        return CompositionProviderResponse(
            output_json=json.dumps(output), provider_id="fake", model_id="fake-plain-words"
        )

    def packets(self) -> list[dict[str, object]]:
        return [json.loads(request.user_payload_json) for request in self.requests]


def _items(packet: dict[str, object], group: str) -> list[dict[str, str]]:
    value = packet.get(group, [])
    assert isinstance(value, list)
    return value


def _by_text(packet: dict[str, object], group: str, start: str) -> dict[str, str]:
    return next(item for item in _items(packet, group) if item["text"].startswith(start))


def _faithful(packet: dict[str, object]) -> dict[str, object]:
    """A good explanation in a teacher's own words, built only from the packet."""
    lagna = _by_text(packet, "calculated_derivation", "Your Lagna is")
    first = _by_text(packet, "calculated_derivation", "Your 1st house is")
    tenth = _by_text(packet, "calculated_derivation", "Your 10th house is")
    ruled = _by_text(packet, "calculated_derivation", "Gemini is ruled by")
    placed = _by_text(packet, "calculated_derivation", "Mercury is in")
    moon = _by_text(packet, "calculated_derivation", "At birth the Moon")
    began = _by_text(packet, "calculated_derivation", "So your Vimshottari")
    direct = _by_text(packet, "answer_sentences", "In 2027 your calculated")
    evidence = _items(packet, "evidence_items")[0]
    paragraphs = [
        {
            "topic": "derivation",
            "text": (
                "Let us begin where every chart begins, with the Lagna. Your Lagna is Virgo, so "
                "Virgo is your 1st house. Counting on from there, your 10th house is Gemini. "
                "Gemini is ruled by Mercury, which makes Mercury your 10th lord. Mercury sits "
                "in Aquarius, your 6th house."
            ),
            "cites": [lagna["id"], first["id"], tenth["id"], ruled["id"], placed["id"]],
        },
        {
            "topic": "derivation",
            "text": (
                f"{moon['text']} Its lord starts the count, so your Vimshottari sequence began "
                "with the Moon Mahadasha. In 2027 you are in the Mercury Mahadasha."
            ),
            "cites": [moon["id"], began["id"], direct["id"], "G:vimshottari"],
        },
        {
            "topic": "term",
            "text": (
                "A Mahadasha is a main period of the Vimshottari system, named after the planet "
                "whose turn it is. An Antardasha is a sub-period inside a Mahadasha."
            ),
            "cites": ["G:mahadasha", "G:antardasha"],
        },
        {
            "topic": "rule",
            "text": (
                "The reviewed rule looks at your 10th lord sitting in the sixth house. In plain "
                "words, it says this can indicate service or employment, competition and "
                "overcoming opposition, as context for career matters."
            ),
            "cites": [evidence["id"]],
        },
        {
            "topic": "no_date_or_ranking",
            "text": (
                "Notice that there is no event date here. JyotAI treats a date as "
                "meaningful only when a reviewed timing rule matches your chart; the Dasha "
                "dates shown are calculated periods, not dates of events."
            ),
            "cites": ["G:no_date_or_ranking"],
        },
    ]
    return {"paragraphs": paragraphs}


def _term_only(packet: dict[str, object]) -> dict[str, object]:
    """A domain-agnostic explanation: one glossary term, quoted."""
    entry = next(item for item in _items(packet, "glossary") if item["id"] == "G:house_lord")
    return {"paragraphs": [{"topic": "term", "text": entry["text"], "cites": ["G:house_lord"]}]}


def _service(writer: Writer = _faithful) -> tuple[AskJyotAIService, _Fake]:
    base = _ask()
    fake = _Fake(writer)
    service = AskJyotAIService(
        base._analysis_service,
        base._interpretation_evidence_builder,
        base._answer_composer,
        base._career_timing_service,
        explainer=PlainWordsExplainer(fake),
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
    return fake.packets()[0]


def _validate(writer: Writer, question: str = CAREER) -> DetailedComposedAnswer:
    service, _fake = _service(writer)
    return _answer(service, question).answers[0]


def _one(
    packet: dict[str, object], text: str, cites: list[str], topic: str = "derivation"
) -> dict[str, object]:
    return {"paragraphs": [{"topic": topic, "text": text, "cites": cites}]}


# --- glossary -------------------------------------------------------------------------------


def test_glossary_is_provisional_and_identical_to_the_docs_file() -> None:
    docs = (REPO / "docs/glossary/jyotish-glossary.v1.json").read_bytes()
    packaged = (
        REPO / "apps/api/src/astrologer/knowledge/data/jyotish-glossary.v1.json"
    ).read_bytes()
    assert docs == packaged
    glossary = active_glossary()
    assert glossary.status == "PROVISIONAL"
    assert glossary.approvals.project_owner == glossary.approvals.reviewer == "pending"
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
    from astrologer.composition.plain_words import _related_pairs

    for entry in active_glossary().entries:
        assert child_wording_violation(entry.text) is None, entry.id
        assert ranking_violation(entry.text) is None, entry.id
        assert evaluative_violation(entry.text) is None, entry.id
        # A definition never pairs a planet with a sign or house (that is chart content).
        assert not _related_pairs(entry.text, implied="placement"), entry.id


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
    texts = [item["text"] for item in _items(career_packet, "calculated_derivation")]
    assert "Your 10th house is Gemini." in texts
    assert "Gemini is ruled by Mercury." in texts
    assert "Mercury is your 10th lord." in texts
    assert "Mercury is in Aquarius, your 6th house." in texts
    assert any(text.startswith("Inside the Mercury Mahadasha") for text in texts)
    assert _items(career_packet, "evidence_items")
    assert _items(career_packet, "timing_items")[0]["text"].startswith("Timing status: NO_MATCH")
    assert career_packet["timing_status"] == "NO_MATCH"
    assert career_packet["reviewed_timing_applies_in"] == []
    assert _items(career_packet, "limits")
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
    assert explanation.explainer_version == "plain-words-v1"
    assert explanation.prompt_version == "plain-words-prompt-v1"
    assert explanation.validator_version == "plain-words-validator-v1"
    assert (explanation.glossary_id, explanation.glossary_version) == (
        "jyotish.glossary.plain-words",
        "v1",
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
def test_verbatim_explanations_pass_in_every_domain(question: str) -> None:
    def verbatim(packet: dict[str, object]) -> dict[str, object]:
        derivation = _items(packet, "calculated_derivation")
        paragraphs = [
            {
                "topic": "derivation",
                "text": " ".join(item["text"] for item in derivation[start : start + 10]),
                "cites": [item["id"] for item in derivation[start : start + 10]],
            }
            for start in range(0, len(derivation), 10)
        ]
        paragraphs.append(
            {
                "topic": "no_date_or_ranking",
                "text": next(
                    item["text"]
                    for item in _items(packet, "glossary")
                    if item["id"] == "G:no_date_or_ranking"
                ),
                "cites": ["G:no_date_or_ranking"],
            }
        )
        return {"paragraphs": paragraphs[:8]}

    answer = _validate(verbatim, question)
    assert answer.plain_words is not None, PLAIN_WORDS_COUNTER.snapshot()


def test_a_labelled_provisional_paragraph_is_accepted_with_the_toggle() -> None:
    def provisional(packet: dict[str, object]) -> dict[str, object]:
        item = _items(packet, "provisional_items")[0]
        return _one(
            packet,
            f"This item is provisional, not yet checked by the expert reviewer: {item['text']}",
            [item["id"], "G:provisional"],
            topic="provisional",
        )

    service, _fake = _service(provisional)
    answer = _answer(service, "What about my wealth?", provisional=True).answers[0]
    assert answer.plain_words is not None, PLAIN_WORDS_COUNTER.snapshot()
    assert answer.plain_words.paragraphs[0].provisional is True


# --- rejection: one bad paragraph drops the whole explanation -------------------------------


def _derivation_id(packet: dict[str, object], start: str) -> str:
    return _by_text(packet, "calculated_derivation", start)["id"]


REJECTIONS: dict[str, tuple[str, Callable[[dict[str, object]], dict[str, object]]]] = {
    "uncited planet": (
        "uncited_chart_entity",
        lambda p: _one(p, "Your 10th lord is Saturn.", [_derivation_id(p, "Mercury is your")]),
    ),
    "invented placement (pairing)": (
        "pairing_not_in_input:placement",
        lambda p: _one(p, "Mercury is in Gemini.", [_derivation_id(p, "Gemini is ruled by")]),
    ),
    "a rule's condition stated as a fact": (
        "pairing_not_in_input:placement",
        lambda p: _one(
            p,
            "Your 10th lord is in your 12th house.",
            [_items(p, "evidence_items")[0]["id"], _derivation_id(p, "Mercury is your")],
        ),
    ),
    "invented house placement": (
        "pairing_not_in_input:placement",
        lambda p: _one(
            p,
            "Mercury is in your 10th house.",
            [_derivation_id(p, "Mercury is your"), _derivation_id(p, "Your 10th house")],
        ),
    ),
    "number not in input": (
        "number_not_in_input",
        lambda p: _one(
            p,
            "Your Lagna is Virgo, and this lasts 17 years.",
            [_derivation_id(p, "Your Lagna is")],
        ),
    ),
    "date not in input": (
        "date_not_in_input",
        lambda p: _one(
            p,
            "In March 2027 you are in the Mercury Mahadasha.",
            [_by_text(p, "answer_sentences", "In 2027 your calculated")["id"]],
        ),
    ),
    "new interpretation": (
        "new_interpretation",
        lambda p: _one(
            p,
            "Your 10th lord in the sixth house brings success in career matters.",
            [_items(p, "evidence_items")[0]["id"]],
            topic="rule",
        ),
    ),
    "ranking": (
        "ranking_wording",
        lambda p: _one(
            p,
            "The Venus Antardasha is the better part of 2027.",
            [_by_text(p, "answer_sentences", "In 2027 your calculated")["id"]],
        ),
    ),
    "certainty": (
        "certainty_wording",
        lambda p: _one(
            p, "Mercury is your 10th lord; that is definite.", [_derivation_id(p, "Mercury is")]
        ),
    ),
    "evaluative": (
        "evaluative_wording",
        lambda p: _one(p, "Mercury is a strong 10th lord.", [_derivation_id(p, "Mercury is your")]),
    ),
    "children guard": (
        "children_wording",
        lambda p: _one(
            p, "Mercury is your 10th lord, like a son.", [_derivation_id(p, "Mercury is your")]
        ),
    ),
    "remedy": (
        "banned_term",
        lambda p: _one(
            p, "Mercury is your 10th lord; a gemstone helps.", [_derivation_id(p, "Mercury is")]
        ),
    ),
    "unknown citation": (
        "unknown_citation",
        lambda p: _one(p, "Your Lagna is Virgo.", ["Z99"]),
    ),
    "uncited term": (
        "uncited_term",
        lambda p: _one(
            p, "Mercury is your 10th lord and Mahadasha.", [_derivation_id(p, "Mercury is your")]
        ),
    ),
    "uncited source": (
        "uncited_source_or_timing_claim",
        lambda p: _one(
            p, "According to Parashara, your Lagna is Virgo.", [_derivation_id(p, "Your Lagna")]
        ),
    ),
    "timing phrase": (
        "uncited_source_or_timing_claim",
        lambda p: _one(
            p, "Your Lagna is Virgo, and change comes soon.", [_derivation_id(p, "Your Lagna")]
        ),
    ),
    "term without glossary": (
        "term_without_glossary_entry",
        lambda p: _one(p, "Your Lagna is Virgo.", [_derivation_id(p, "Your Lagna")], "term"),
    ),
    "provisional without items": (
        "provisional_without_provisional_item",
        lambda p: _one(p, "This is provisional.", [_derivation_id(p, "Your Lagna")], "provisional"),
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


def test_marriage_wording_guard_applies_to_marriage_explanations() -> None:
    def writer(packet: dict[str, object]) -> dict[str, object]:
        seventh = _by_text(packet, "calculated_derivation", "Your 7th house is")
        return _one(packet, f"{seventh['text']} It shows no delay.", [seventh["id"]])

    answer = _validate(writer, "When will I get married?")
    assert answer.plain_words is None
    assert PLAIN_WORDS_COUNTER.snapshot() == {"attempted": 1, "rejected:domain_wording": 1}


def test_provisional_item_outside_a_provisional_paragraph_is_rejected() -> None:
    def writer(packet: dict[str, object]) -> dict[str, object]:
        item = _items(packet, "provisional_items")[0]
        return _one(packet, item["text"], [item["id"]], topic="rule")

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
        text = re.sub("provisional", "draft", item["text"], flags=re.I)
        return _one(packet, text, [item["id"]], topic="provisional")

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
        json.dumps({"paragraphs": [{"topic": "derivation", "text": "x", "cites": []}]}),
        json.dumps({"paragraphs": [{"topic": "advice", "text": "x", "cites": ["D1"]}]}),
        json.dumps({"paragraphs": [{"topic": "term", "text": "x", "cites": ["G:d9"], "x": 1}]}),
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
    _validate(lambda p: _one(p, "Mercury is a strong 10th lord.", [_derivation_id(p, "Mercury")]))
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
                explainer=PlainWordsExplainer(fake),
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
    assert explanation["explainer_version"] == "plain-words-v1"
    assert explanation["glossary_status"] == "PROVISIONAL"
    assert [p["topic"] for p in explanation["paragraphs"]][0] == "derivation"


def test_settings_build_the_explainer_only_when_enabled() -> None:
    from starlette.requests import Request

    from astrologer.api.analyze import get_analysis_service
    from astrologer.astrology.dasha import VimshottariDashaEngine

    engine = VimshottariDashaEngine()
    for enabled in (False, True):
        app = create_app(Settings(_env_file=None, explainer_enabled=enabled))  # type: ignore[call-arg]
        request = Request({"type": "http", "app": app})
        service = get_ask_jyotai_service(request, get_analysis_service(engine), engine)
        assert (service._explainer is not None) is enabled


def test_a_rule_condition_framed_as_the_rule_is_accepted() -> None:
    def writer(packet: dict[str, object]) -> dict[str, object]:
        evidence = _items(packet, "evidence_items")[0]
        return _one(
            packet,
            "The reviewed rule is about a 10th lord in the sixth or twelfth house.",
            [evidence["id"]],
            topic="rule",
        )

    assert _validate(writer).plain_words is not None, PLAIN_WORDS_COUNTER.snapshot()


def test_a_negated_answer_sentence_licenses_no_placement() -> None:
    def writer(packet: dict[str, object]) -> dict[str, object]:
        negated = _by_text(packet, "answer_sentences", "Mercury does not occupy")
        return _one(packet, "Mercury occupies your 10th house.", [negated["id"]])

    assert _validate(writer).plain_words is None
    assert PLAIN_WORDS_COUNTER.snapshot() == {
        "attempted": 1,
        "rejected:pairing_not_in_input:placement": 1,
    }


# --- each planet-house pairing is checked against its stated relation (owner decision) -----


def _career_cites(packet: dict[str, object]) -> list[str]:
    return [
        _by_text(packet, "answer_sentences", "Mercury Mahadasha (11 Apr 2024")["id"],
        _by_text(packet, "answer_sentences", "Mercury occupies your 6th house")["id"],
        _derivation_id(packet, "Mercury is your"),
        _derivation_id(packet, "Mercury is in"),
        _derivation_id(packet, "Your 10th lord is in"),
        _derivation_id(packet, "Your 10th house is"),
        _by_text(packet, "answer_sentences", "Mercury does not occupy")["id"],
    ]


@pytest.mark.parametrize(
    ("text", "reason"),
    [
        # Both relations in one clause, each matching what the packet states.
        ("Mercury in your 6th house rules your 10th house.", None),
        ("The planet that rules your 10th house, Mercury, sits in Aquarius.", None),
        ("Mercury rules your 1st and 10th houses and occupies your 6th house.", None),
        ("Your 10th lord is in Aquarius, your 6th house.", None),
        # The same words with the relations swapped: the old clause-level check let these pass.
        ("Mercury in your 10th house rules your 6th house.", "pairing_not_in_input:placement"),
        ("Mercury rules your 6th house.", "pairing_not_in_input:owner"),
        (
            "Mercury occupies your 10th house and rules your 1st house.",
            "pairing_not_in_input:placement",
        ),
        ("Your 10th lord rules Aquarius.", "pairing_not_in_input:owner"),
        # An aspect is never implied by an owner or placement statement.
        ("Mercury aspects your 6th house.", "pairing_not_in_input:aspect"),
        ("Mercury aspects your 10th house.", "pairing_not_in_input:aspect"),
        # No relation word: read as a placement.
        ("Mercury, your 10th house.", "pairing_not_in_input:placement"),
        # A chain is checked link by link.
        ("Your 10th lord, Mercury, sits in Aquarius.", None),
        ("Your 10th lord, Mercury, sits in Gemini.", "pairing_not_in_input:placement"),
        ("Your 10th lord is in Aquarius, your 10th house.", "pairing_not_in_input:placement"),
    ],
)
def test_each_pairing_is_checked_against_its_stated_relation(text: str, reason: str | None) -> None:
    answer = _validate(lambda p: _one(p, text, _career_cites(p)))
    if reason is None:
        assert answer.plain_words is not None, PLAIN_WORDS_COUNTER.snapshot()
    else:
        assert answer.plain_words is None
        assert PLAIN_WORDS_COUNTER.snapshot() == {"attempted": 1, f"rejected:{reason}": 1}


# --- provider: cache by answer hash, overall deadline, model id and latency (B.5) -----------


def _with(transport: object, **options: object) -> AskJyotAIService:
    base = _ask()
    return AskJyotAIService(
        base._analysis_service,
        base._interpretation_evidence_builder,
        base._answer_composer,
        base._career_timing_service,
        explainer=PlainWordsExplainer(transport, **options),  # type: ignore[arg-type]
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
    service, fake = _service(
        lambda p: _one(p, "Mercury is a strong 10th lord.", [_derivation_id(p, "Mercury is your")])
    )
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


def test_inline_citation_markers_are_moved_out_of_the_text() -> None:
    def writer(packet: dict[str, object]) -> dict[str, object]:
        lagna = _derivation_id(packet, "Your Lagna is")
        first = _derivation_id(packet, "Your 1st house is")
        return _one(
            packet,
            f"Your Lagna is Virgo ({lagna}). Virgo is your 1st house [{first}].",
            [lagna, first],
        )

    explanation = _validate(writer).plain_words
    assert explanation is not None, PLAIN_WORDS_COUNTER.snapshot()
    assert explanation.paragraphs[0].text == "Your Lagna is Virgo. Virgo is your 1st house."


def test_an_inline_citation_missing_from_cites_is_rejected() -> None:
    def writer(packet: dict[str, object]) -> dict[str, object]:
        lagna = _derivation_id(packet, "Your Lagna is")
        first = _derivation_id(packet, "Your 1st house is")
        return _one(packet, f"Your Lagna is Virgo ({first}).", [lagna])

    assert _validate(writer).plain_words is None
    assert PLAIN_WORDS_COUNTER.snapshot() == {
        "attempted": 1,
        "rejected:inline_citation_not_cited": 1,
    }


# --- checks added after the local pilot (docs/review/explain-pilot-samples.md) ---------------


def _sentence_id(packet: dict[str, object], start: str) -> str:
    return _by_text(packet, "answer_sentences", start)["id"]


def _period_cites(packet: dict[str, object]) -> list[str]:
    return [
        _sentence_id(packet, "In 2027 your calculated"),
        _sentence_id(packet, "Mercury Mahadasha (11 Apr 2024"),
        _sentence_id(packet, "Ketu Antardasha (7 Sep 2026"),
        _sentence_id(packet, "Venus Antardasha (5 Sep 2027"),
        _derivation_id(packet, "Inside the Mercury Mahadasha"),
    ]


@pytest.mark.parametrize(
    ("text", "reason"),
    [
        (
            "The Mercury Mahadasha runs from 11 Apr 2024 to 11 Apr 2041, and within it the Ketu "
            "Antardasha runs from 7 Sep 2026 to 5 Sep 2027.",
            None,
        ),
        (
            "In 2027 you are in the Mercury Mahadasha with the Ketu Antardasha (Jan 1–Sep 5), and "
            "then the Venus Antardasha (Sep 5–Dec 31).",
            None,
        ),
        ("The Venus Antardasha begins on September 5, 2027.", None),
        # Pilot sample 7's error, on this chart: the Antardasha's dates given to the Mahadasha.
        (
            "The current Mahadasha is Mercury from 7 Sep 2026 to 5 Sep 2027, and the Antardasha "
            "is Ketu from 7 Sep 2026 to 5 Sep 2027.",
            "period_date_not_in_input",
        ),
        # Pilot sample 5's error: one Antardasha's dates under another lord.
        (
            "The current Mahadasha is Mercury, and the Antardashas mentioned are Mercury from "
            "5 Sep 2027 to 6 Jul 2030, and then Ketu from 7 Sep 2026 to 5 Sep 2027.",
            "period_date_not_in_input",
        ),
        ("The Ketu Mahadasha runs from 7 Sep 2026 to 5 Sep 2027.", "period_date_not_in_input"),
        ("The Venus Antardasha runs from 7 Sep 2026 to 5 Sep 2027.", "period_date_not_in_input"),
    ],
)
def test_a_date_must_belong_to_the_period_it_is_stated_for(text: str, reason: str | None) -> None:
    answer = _validate(lambda p: _one(p, text, _period_cites(p)))
    if reason is None:
        assert answer.plain_words is not None, PLAIN_WORDS_COUNTER.snapshot()
    else:
        assert answer.plain_words is None
        assert PLAIN_WORDS_COUNTER.snapshot() == {"attempted": 1, f"rejected:{reason}": 1}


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
def test_a_no_date_paragraph_must_cite_a_reviewed_timing_indication_that_applies(
    question: str,
) -> None:
    glossary_text = next(e.text for e in active_glossary().entries if e.id == "no_date_or_ranking")
    silent = _match_answer(
        lambda p: _one(p, glossary_text, ["G:no_date_or_ranking"], topic="no_date_or_ranking"),
        question,
    )
    assert silent.plain_words is None
    assert PLAIN_WORDS_COUNTER.snapshot() == {"attempted": 1, "rejected:timing_match_not_cited": 1}

    PLAIN_WORDS_COUNTER.reset()
    PLAIN_WORDS_CACHE.clear()

    def says_so(packet: dict[str, object]) -> dict[str, object]:
        applies = packet["reviewed_timing_applies_in"]
        assert isinstance(applies, list) and applies
        stated = next(
            item
            for group in ("answer_sentences", "timing_items")
            for item in _items(packet, group)
            if item["id"] in applies and "Jupiter Mahadasha" in item["text"]
        )
        return _one(
            packet,
            "The reviewed timing indication for Jupiter Mahadasha applies here. " + glossary_text,
            [stated["id"], "G:no_date_or_ranking"],
            topic="no_date_or_ranking",
        )

    assert _match_answer(says_so, question).plain_words is not None, PLAIN_WORDS_COUNTER.snapshot()


def test_a_term_the_answer_does_not_use_is_not_explained() -> None:
    mahadasha = next(e.text for e in active_glossary().entries if e.id == "mahadasha")

    def writer(packet: dict[str, object]) -> dict[str, object]:
        return _one(packet, mahadasha, ["G:mahadasha"], topic="term")

    # A Wealth outlook answer names no Dasha period.
    assert _validate(writer, "What about my wealth?").plain_words is None
    assert PLAIN_WORDS_COUNTER.snapshot() == {"attempted": 1, "rejected:term_not_in_answer": 1}
    PLAIN_WORDS_COUNTER.reset()
    PLAIN_WORDS_CACHE.clear()
    assert _validate(writer).plain_words is not None  # the Career 2027 answer does


def test_a_one_word_paragraph_is_rejected() -> None:
    answer = _validate(lambda p: _one(p, "Mahadasha.", ["G:mahadasha"], topic="term"))
    assert answer.plain_words is None
    assert PLAIN_WORDS_COUNTER.snapshot() == {"attempted": 1, "rejected:too_short": 1}


def test_every_period_sentence_of_the_answer_passes_when_quoted() -> None:
    """Self-consistency: the period check never rejects the answer's own period sentences."""
    service, fake = _service(_term_only)
    for question in (
        CAREER,
        "Which is better for my career, 2027 or 2028?",
        "When will I get married?",
        "Which is better for wealth, 2027 or 2028?",
        "When will I buy a house?",
        "When will I have children?",
        "When will I finish my studies?",
    ):
        _answer(service, question)
    from astrologer.composition import plain_words as pw

    checked = 0
    for request in fake.requests:
        packet_json = json.loads(request.user_payload_json)
        texts = [
            item["text"]
            for group in ("answer_sentences", "calculated_derivation")
            for item in _items(packet_json, group)
        ]
        table = pw._period_table(
            [pw.PacketItem(id=f"X{i}", kind="section", text=text) for i, text in enumerate(texts)]
        )
        for text in texts:
            # Split as the validator splits a paragraph (sentence ends and semicolons).
            for sentence in re.split(r"(?<=[.!?;])\s+", text):
                for binding in pw._period_bindings(sentence):
                    checked += 1
                    assert pw._period_stated(binding, table), (binding, sentence)
    assert checked > 40
