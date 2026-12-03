"""NEXT-EXPLAIN-PREVIEW-02: validator v4, the four rules the owner approved after gate run 5.

Each case runs through the real answer pipeline (synthetic birth, fake model) and checks the
rejection reason the explainer counts, or that the explanation is accepted."""

from collections.abc import Callable, Iterator

import pytest
from test_explain_01 import CAREER, _items, _one, _validate

from astrologer.composition.plain_words import (
    MAX_GLOSSARY_PER_PARAGRAPH,
    PLAIN_WORDS_CACHE,
    PLAIN_WORDS_COUNTER,
    VALIDATOR_VERSION,
)

Writer = Callable[[dict[str, object]], dict[str, object]]
EDUCATION = "What does my chart say about education?"


@pytest.fixture(autouse=True)
def _counter() -> Iterator[None]:
    PLAIN_WORDS_COUNTER.reset()
    PLAIN_WORDS_CACHE.clear()
    yield
    PLAIN_WORDS_COUNTER.reset()
    PLAIN_WORDS_CACHE.clear()


def _used_terms(packet: dict[str, object]) -> list[str]:
    return [entry["ref"] for entry in _items(packet, "glossary") if entry["answer_uses_term"]]


def _rejected(writer: Writer, reason: str, question: str = CAREER) -> None:
    answer = _validate(writer, question)
    assert answer.plain_words is None
    assert PLAIN_WORDS_COUNTER.snapshot() == {"attempted": 1, f"rejected:{reason}": 1}


def _accepted(writer: Writer, question: str = CAREER) -> None:
    answer = _validate(writer, question)
    assert answer.plain_words is not None, PLAIN_WORDS_COUNTER.snapshot()


def test_validator_v4() -> None:
    assert VALIDATOR_VERSION == "plain-words-validator-v4"
    assert MAX_GLOSSARY_PER_PARAGRAPH == 3


# --- 1. at most three glossary entries in a paragraph ----------------------------------------


def test_a_term_paragraph_with_three_glossary_entries_passes() -> None:
    def writer(packet: dict[str, object]) -> dict[str, object]:
        terms = _used_terms(packet)[:3]
        assert len(terms) == 3
        lead = ("The answer uses this term:", "It also uses this one:", "And this one:")
        return _one(packet, " ".join(f"{a} {b}" for a, b in zip(lead, terms, strict=True)), "term")

    _accepted(writer)


@pytest.mark.parametrize("topic", ["term", "derivation"])
def test_four_glossary_entries_in_one_paragraph_are_rejected(topic: str) -> None:
    def writer(packet: dict[str, object]) -> dict[str, object]:
        terms = _used_terms(packet)[:4]
        assert len(terms) == 4
        return _one(packet, "The answer uses these terms. " + " ".join(terms), topic)

    _rejected(writer, "too_many_glossary_entries")


# --- 2. no counting or enumeration ------------------------------------------------------------


@pytest.mark.parametrize(
    "text",
    [
        "Here is the first term the answer uses: {gloss:mahadasha}",
        "The answer uses this term: {gloss:mahadasha} Here is another: {gloss:antardasha}",
        "Last, the answer uses: {gloss:mahadasha}",
        "The second is this: {gloss:mahadasha}",
        "Then the period: {gloss:mahadasha}",
        "Next, the answer uses: {gloss:mahadasha}",
        "Finally, the answer uses: {gloss:mahadasha}",
        "Both words matter here. {gloss:mahadasha}",
        "A few words help here. {gloss:mahadasha}",
    ],
)
def test_counting_and_enumeration_words_are_rejected(text: str) -> None:
    _rejected(lambda packet: _one(packet, text, "term"), "counting_wording")


def test_step_words_before_facts_are_allowed() -> None:
    text = (
        "Let us read the chart step by step. First, {fact:lagna}. Next, {fact:house10}. "
        "Then, {fact:ruler10}. Then, {fact:lord10}. Finally, {fact:lord10_in}."
    )
    _accepted(lambda packet: _one(packet, text))


# --- 3. a fact reference is a whole clause -----------------------------------------------------


@pytest.mark.parametrize(
    "text",
    [
        "{fact:lagna}. Another step is {fact:lord10_in}.",
        "{fact:lagna}. The planet that rules it is {fact:ruler10}.",
        "{fact:lagna}. Here is where it sits: {fact:lord10_in}.",
        "{fact:lagna}. Still in the same chart, {fact:lord10_in}.",
        "{fact:lagna}. Then {fact:lord10_in}.",
        "{fact:lagna}. Counting on from there, {fact:house10}.",
    ],
)
def test_a_fact_reference_inside_a_sentence_is_rejected(text: str) -> None:
    _rejected(lambda packet: _one(packet, text), "fact_reference_inside_sentence")


@pytest.mark.parametrize(
    "text",
    [
        "{fact:lagna}. {fact:lord10_in}.",
        "Here is a step of the chart. {fact:house10}. {fact:lord10_in}.",
        "{fact:ruler10}, and {fact:lord10}. {fact:lord10_in}.",
        "{fact:house10} or {fact:house1}. {fact:lord10_in}.",
        "The answer uses this term: {gloss:lagna} {fact:lord10_in}.",
    ],
)
def test_fact_references_as_whole_clauses_are_accepted(text: str) -> None:
    _accepted(lambda packet: _one(packet, text))


def test_the_gate_run_5_sample_16_sentence_is_rejected() -> None:
    text = (
        "Let us read the chart step by step. First, {fact:lagna}. Next, {fact:house1}. Then, "
        "{fact:house5}. Then, {fact:ruler5}. Then, {fact:lord5}. Finally, {fact:lord5_in}. "
        "Another step is {fact:planet_mercury}."
    )
    _rejected(lambda packet: _one(packet, text), "fact_reference_inside_sentence", EDUCATION)


# --- 4. the "no date" paragraph cites the no-date entry ----------------------------------------


def test_a_no_date_paragraph_without_the_no_date_entry_is_rejected() -> None:
    def writer(packet: dict[str, object]) -> dict[str, object]:
        status = packet["no_date_paragraph_must_cite"]
        assert isinstance(status, list)
        return _one(
            packet, f"The answer opens with its timing line: {status[0]}", "no_date_or_ranking"
        )

    _rejected(writer, "no_date_without_no_date_entry")


def test_a_no_date_paragraph_with_the_no_date_entry_passes() -> None:
    def writer(packet: dict[str, object]) -> dict[str, object]:
        status = packet["no_date_paragraph_must_cite"]
        assert isinstance(status, list)
        return _one(
            packet,
            f"A word on dates. {{gloss:no_date_or_ranking}} The answer's timing line: {status[0]}",
            "no_date_or_ranking",
        )

    _accepted(writer)


# --- /health/explainer: rejection reasons and model-call latency --------------------------------


def test_usage_records_rejection_reasons_and_latency() -> None:
    from datetime import UTC, datetime

    from astrologer.composition.explainer_usage import ExplainerUsage

    usage = ExplainerUsage(clock=lambda: datetime(2026, 12, 3, 9, tzinfo=UTC))
    usage.record_outcome("rejected", reason="counting_wording", latency_ms=3000)
    usage.record_outcome("rejected", reason="counting_wording", latency_ms=2000)
    usage.record_outcome("invalid_schema", reason="invalid_schema", latency_ms=4000)
    usage.record_outcome("accepted", latency_ms=1000)
    usage.record_outcome("timeout", latency_ms=12000)
    snapshot = usage.snapshot()
    assert snapshot["rejection_reasons"] == {"counting_wording": 2, "invalid_schema": 1}
    assert snapshot["model_latency_ms"] == {"n": 5, "p50": 3000, "p95": 12000, "max": 12000}
    assert ExplainerUsage().snapshot()["model_latency_ms"] is None


def test_health_explainer_reports_reasons_and_latency(monkeypatch: pytest.MonkeyPatch) -> None:
    import json

    from fastapi.testclient import TestClient
    from pydantic import SecretStr
    from test_explain_01 import _body

    import astrologer.api.analyze as analyze_api
    from astrologer.common.config import Settings
    from astrologer.composition.models import (
        CompositionProviderRequest,
        CompositionProviderResponse,
    )
    from astrologer.main import create_app

    token = "preview-" + "Q1w2E3r4" * 5

    class Counting:
        def complete(self, request: CompositionProviderRequest) -> CompositionProviderResponse:
            text = "Here is another term: {gloss:mahadasha}"
            output = {"paragraphs": [{"topic": "term", "text": text}]}
            return CompositionProviderResponse(
                output_json=json.dumps(output), provider_id="fake", model_id="fake"
            )

    monkeypatch.delenv("EXPLAINER_API_KEY", raising=False)
    monkeypatch.setattr(analyze_api, "_transport", lambda _settings: Counting())
    settings = Settings(_env_file=None, explainer_preview_token=SecretStr(token))  # type: ignore[call-arg]
    client = TestClient(create_app(settings))
    body = client.post(
        "/api/v1/analyze",
        json=_body(),
        headers={"X-JyotAI-Preview": token, "X-JyotAI-Preview-Explainer": "llm"},
    )
    assert body.status_code == 200 and "plain_words" not in body.text
    health = client.get("/health/explainer", headers={"X-JyotAI-Preview": token}).json()
    assert health["rejection_reasons"] == {"counting_wording": 1}
    assert health["model_latency_ms"]["n"] == 1
    assert (health["model_calls"], health["rejected"], health["accepted"]) == (1, 1, 0)
