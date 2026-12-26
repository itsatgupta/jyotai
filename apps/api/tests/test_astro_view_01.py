"""NEXT-ASTRO-VIEW-01: the Astrologer's view (writer, deterministic checks, judge), its switches,
input, usage and health, with fake transports (no model).  The real-model gate is
``tests/astro_view_gate.py``.  Owner decisions of 2026-12-05: no chart value reaches a model
(``test_no_chart_value_reaches_a_model``) and the answer never waits for the view (tickets,
``POST /api/v1/astro-view``)."""

import json
import logging
import re
import sys
import threading
import time
from collections.abc import Callable
from datetime import UTC, datetime, timedelta
from pathlib import Path
from typing import Any

import httpx2
import pytest
from fastapi.testclient import TestClient
from pydantic import SecretStr

import astrologer.api.analyze as analyze_api
from astrologer.api.explainer import (
    PREVIEW_HEADER,
    PreviewToken,
    astro_view_for,
    build_astro_view,
    panel_for,
)
from astrologer.application.astro_view_input import PERIODS_DOMAIN_ROLE
from astrologer.application.consultation import ConsultationStore
from astrologer.common.config import Settings
from astrologer.composition.anthropic_messages import (
    AnthropicMessagesTransport,
    cost_usd,
    thinking_off,
)
from astrologer.composition.astro_view import (
    _REWRITE_HINTS,
    ASTRO_VIEW_HEADING,
    ASTRO_VIEW_LABEL,
    JUDGE_SCHEMA,
    MAX_REWRITES,
    MAX_VIEW_WORDS,
    MIN_VIEW_WORDS,
    RULE_LEADS,
    AstroViewInput,
    AstroViewTrace,
    AstroViewWriter,
    CheckedView,
    CheckRejection,
    ViewPanelParagraph,
    ViewReference,
    ViewRule,
    _Cache,
    check_view,
    judge_instructions,
    render,
    split_sentences,
    view_problems,
    view_words,
    writer_instructions,
)
from astrologer.composition.children_guard import CHILD_HELD_NOTICE, SOURCE_HELD_NOTICE
from astrologer.composition.explainer_usage import ExplainerUsage
from astrologer.composition.models import (
    ASTRO_VIEW_MAX_PARAGRAPHS,
    ASTRO_VIEW_MIN_PARAGRAPHS,
    GENERAL_APPROVAL_LABEL,
    CompositionProviderRequest,
    CompositionProviderResponse,
)
from astrologer.composition.openai_compatible import LanguageModelTransportError
from astrologer.knowledge.commentary import (
    CommentaryCorpus,
    CommentaryLibrary,
    active_commentary_corpus,
)
from astrologer.knowledge.glossary import active_glossary
from astrologer.knowledge.provisional import HELD_STATEMENT
from astrologer.main import create_app

sys.path.insert(0, str(Path(__file__).resolve().parent))

from astro_view_gate import fake_draft  # noqa: E402

TOKEN = "preview-" + "k" * 40
BIRTH = {
    "birth_date": "1960-04-01",
    "birth_time": "12:00:00",
    "timezone": "UTC",
    "latitude": 0,
    "longitude": 0,
}
QUESTIONS = {
    "career": "How is my career in 2027?",
    "marriage": "When will I get married?",
    "wealth": "What does my chart say about wealth?",
    "property": "What does my chart say about property?",
    "children": "When will I have children?",
    "education": "What does my chart say about education?",
}
GLOSSARY = active_glossary()

# --- fakes ------------------------------------------------------------------------------------

Draft = Callable[[dict[str, Any]], list[str]]


def faithful(payload: dict[str, Any]) -> list[str]:
    """A draft that passes every check: references and plain connecting words (the gate's
    wiring-check writer: each rule through its reference, the period sentences, a close)."""
    return fake_draft(payload["INPUT"])


class FakeWriter:
    """Writes one draft per call from ``drafts`` (the last repeats)."""

    def __init__(self, *drafts: Draft) -> None:
        self.drafts = drafts or (faithful,)
        self.requests: list[CompositionProviderRequest] = []
        self.lock = threading.Lock()

    def complete(self, request: CompositionProviderRequest) -> CompositionProviderResponse:
        with self.lock:
            self.requests.append(request)
            draft = self.drafts[min(len(self.requests), len(self.drafts)) - 1]
        payload = json.loads(request.user_payload_json)
        return CompositionProviderResponse(
            output_json=json.dumps({"paragraphs": draft(payload)}),
            provider_id="fake",
            model_id="fake-writer",
            input_tokens=1000,
            output_tokens=300,
        )


class FakeJudge:
    """Accepts every sentence unless ``unsupported`` names one (1-based)."""

    def __init__(
        self,
        unsupported: int | None = None,
        drop_last: bool = False,
        skipped: tuple[str, ...] = (),
    ) -> None:
        self.unsupported = unsupported
        self.drop_last = drop_last
        self.skipped = skipped
        self.requests: list[CompositionProviderRequest] = []

    def complete(self, request: CompositionProviderRequest) -> CompositionProviderResponse:
        self.requests.append(request)
        draft = json.loads(request.user_payload_json)["DRAFT"]
        verdicts = [
            {
                "n": item["n"],
                "verdict": "unsupported" if item["n"] == self.unsupported else "supported",
                "reason": "claim_not_in_input" if item["n"] == self.unsupported else "none",
                "problem": "x" if item["n"] == self.unsupported else "",
            }
            for item in draft
        ]
        if self.drop_last:
            verdicts.pop()
        return CompositionProviderResponse(
            output_json=json.dumps({"sentences": verdicts, "sections_skipped": list(self.skipped)}),
            provider_id="fake",
            model_id="fake-judge",
            input_tokens=1200,
            output_tokens=100,
        )


class Failing:
    def __init__(self) -> None:
        self.calls = 0

    def complete(self, request: CompositionProviderRequest) -> CompositionProviderResponse:
        self.calls += 1
        raise LanguageModelTransportError("provider_http", provider_id="fake", model_id="w")


class Slow(FakeWriter):
    def complete(self, request: CompositionProviderRequest) -> CompositionProviderResponse:
        time.sleep(0.5)
        return super().complete(request)


def view_writer(
    writer: Any = None,
    judge: Any = None,
    *,
    usage: ExplainerUsage | None = None,
    deadline: float = 10.0,
    cache: _Cache | None = None,
    traces: list[AstroViewTrace] | None = None,
) -> AstroViewWriter:
    return AstroViewWriter(
        writer or FakeWriter(),
        judge or FakeJudge(),
        provider_id="fake",
        writer_model="claude-sonnet-5-5",
        judge_model="claude-sonnet-5-5",
        deadline_seconds=deadline,
        cache=cache,
        usage=usage,
        observer=traces.append if traces is not None else None,
    )


def locked_library() -> CommentaryLibrary:
    """The commentary library with nothing unlocked (every record back to DRAFT, in memory only):
    the view's v5 path, which these tests cover.  NEXT-COMMENTARY-02: the shipped corpus carries
    the reviewer's general approval, so an app built with it runs v7 (``test_commentary_01``,
    ``test_commentary_02``)."""
    corpus = active_commentary_corpus()
    return CommentaryLibrary(
        corpus=CommentaryCorpus.model_validate(
            {
                **corpus.model_dump(),
                "records": [
                    {
                        **record.model_dump(),
                        "status": "DRAFT",
                        "general_approval": None,
                        "reviewer_approval": None,
                        "owner_approval": None,
                    }
                    for record in corpus.records
                ],
            }
        )
    )


def client(
    view: AstroViewWriter | None = None,
    *,
    commentary: CommentaryLibrary | None = None,
    **values: Any,
) -> TestClient:
    """An app for these tests; its commentary library unlocks nothing (v5) unless one is given."""
    analyze_api.consultation_store = ConsultationStore()
    values.setdefault("explainer_preview_token", SecretStr(TOKEN))
    app = create_app(Settings(_env_file=None, llm_enabled=False, **values))  # type: ignore[call-arg]
    app.state.commentary_library = commentary if commentary is not None else locked_library()
    if view is not None:
        app.state.astro_view = view
    return TestClient(app)


def answers(
    test_client: TestClient,
    question: str,
    *,
    token: bool = True,
    provisional: bool = False,
    headers: dict[str, str] | None = None,
    birth: dict[str, Any] | None = None,
) -> list[dict[str, Any]]:
    body = {
        "birth_input": birth or BIRTH,
        "question": question,
        "as_of": "2026-12-05T00:00:00+00:00",
        "include_provisional": provisional,
    }
    sent = {**({PREVIEW_HEADER: TOKEN} if token else {}), **(headers or {})}
    response = test_client.post("/api/v1/consultation", json=body, headers=sent)
    assert response.status_code == 200, response.text
    result: list[dict[str, Any]] = response.json()["analysis"]["answers"]
    return result


def fetch(
    test_client: TestClient, answer: dict[str, Any], *, token: bool = True
) -> dict[str, Any] | None:
    """The view for an answer's ticket, as the web fetches it after the answer is shown."""
    ticket = answer.get("astro_view_ticket")
    if ticket is None:
        return None
    response = test_client.post(
        "/api/v1/astro-view",
        json={"ticket": ticket},
        headers={PREVIEW_HEADER: TOKEN} if token else {},
    )
    assert response.status_code == 200, response.text
    assert response.headers["cache-control"] == "no-store"
    body: dict[str, Any] = response.json()
    if body["status"] == "unavailable":
        assert "view" not in body
        return None
    view: dict[str, Any] = body["view"]
    return view


# --- settings and switches ------------------------------------------------------------------


def test_settings_default_the_view_off_on_claude_sonnet_5_5() -> None:
    settings = Settings(_env_file=None)  # type: ignore[call-arg]
    assert settings.astro_view_enabled is False
    assert settings.plain_words_enabled is False
    assert (settings.explainer_model, settings.explainer_judge_model) == (
        "claude-sonnet-5-5",
        "claude-sonnet-5-5",
    )
    assert settings.astro_view_timeout_seconds == 45.0
    assert settings.explainer_provider == "anthropic" and settings.explainer_api_key is None
    # Without a key the view is never built, so nothing is ever called.
    assert build_astro_view(settings, ExplainerUsage()) is None
    assert settings.explainer_daily_call_cap == 500


def test_who_gets_the_panel_and_the_view() -> None:
    token = PreviewToken(SecretStr(TOKEN))

    def decide(**values: Any) -> tuple[bool, bool, bool, bool]:
        settings = Settings(_env_file=None, **values)  # type: ignore[call-arg]
        return (
            panel_for(settings, token, None),
            astro_view_for(settings, token, None),
            panel_for(settings, token, TOKEN),
            astro_view_for(settings, token, TOKEN),
        )

    assert decide() == (False, False, True, True)
    assert decide(plain_words_enabled=True) == (True, False, True, True)
    # The view sits under the panel: the flag alone opens it only where the panel shows.
    assert decide(astro_view_enabled=True) == (False, False, True, True)
    assert decide(plain_words_enabled=True, astro_view_enabled=True) == (True, True, True, True)
    assert astro_view_for(Settings(_env_file=None), token, "wrong" * 10) is False  # type: ignore[call-arg]


def test_without_the_token_and_with_the_flags_off_nothing_is_built_or_called() -> None:
    writer, judge = FakeWriter(), FakeJudge()
    test_client = client(view_writer(writer, judge))
    for question in QUESTIONS.values():
        for answer in answers(test_client, question, token=False):
            assert "plain_words" not in answer and "astro_view_ticket" not in answer
    assert writer.requests == [] and judge.requests == []
    # The view endpoint is as hidden as the health endpoint without the token or the flag.
    hidden = test_client.post("/api/v1/astro-view", json={"ticket": "t" * 32})
    assert hidden.status_code == 404


@pytest.mark.usefixtures("before_v11_reviewed")
def test_the_token_gets_the_panel_and_the_view_in_every_domain() -> None:
    writer, judge = FakeWriter(), FakeJudge()
    test_client = client(view_writer(writer, judge))
    for domain, question in QUESTIONS.items():
        (answer,) = answers(test_client, question)
        assert answer["plain_words"]["model_id"] == "none", domain
        assert "astrologers_view" not in answer
        view = fetch(test_client, answer)
        assert view is not None, domain
        assert view["view_version"] == "astro-view-v1"
        assert (view["writer_model"], view["judge_model"]) == ("claude-sonnet-5-5",) * 2
        # NEXT-PANEL-FIX-2: v8 where the answer shows a reading under general approval (no
        # commentary library here), else v5.
        general = any(
            item["kind"] == "rule" and item["approval"] == "REVIEWER_GENERAL_APPROVAL"
            for item in answer["provisional_interpretations"]
        )
        version = "v8" if general else "v5"
        assert view["input_version"] == f"astro-view-input-{version}", domain
        assert view["writer_prompt_version"] == f"astro-view-writer-{version}"
        assert view["judge_prompt_version"] == f"astro-view-judge-{version}"
        assert view["checks_version"] == f"astro-view-checks-{version}"
        assert 3 <= len(view["paragraphs"]) <= 6
        text = [p["text"] for p in view["paragraphs"]]
        assert "{" not in " ".join(text)
        assert MIN_VIEW_WORDS <= view_words(text) <= MAX_VIEW_WORDS
    assert len(writer.requests) == len(judge.requests) == len(QUESTIONS)


def test_the_flags_open_the_view_for_everyone_who_gets_the_panel(
    caplog: pytest.LogCaptureFixture,
) -> None:
    writer = FakeWriter()
    test_client = client(view_writer(writer), plain_words_enabled=True, astro_view_enabled=True)
    (answer,) = answers(test_client, QUESTIONS["wealth"], token=False)
    assert fetch(test_client, answer, token=False) is not None
    with caplog.at_level(logging.WARNING):
        test_client = client(view_writer(FakeWriter()), astro_view_enabled=True)
    assert "astro_view_enabled_without_panel view=preview_only" in caplog.text
    (answer,) = answers(test_client, QUESTIONS["wealth"], token=False)
    assert "plain_words" not in answer and "astro_view_ticket" not in answer


def test_the_retired_live_explainer_switches_open_nothing(
    caplog: pytest.LogCaptureFixture,
) -> None:
    writer = FakeWriter()
    with caplog.at_level(logging.WARNING):
        test_client = client(view_writer(writer), explainer_enabled=True)
    assert "explainer_enabled_ignored" in caplog.text
    (answer,) = answers(
        test_client, QUESTIONS["wealth"], token=False, headers={"X-JyotAI-Preview-Explainer": "llm"}
    )
    assert "plain_words" not in answer and "astro_view_ticket" not in answer
    assert writer.requests == []


def test_build_astro_view_needs_a_runnable_provider() -> None:
    usage = ExplainerUsage()
    no_key = Settings(_env_file=None, explainer_provider="anthropic")  # type: ignore[call-arg]
    assert build_astro_view(no_key, usage) is None
    keyed = Settings(  # type: ignore[call-arg]
        _env_file=None, explainer_provider="anthropic", explainer_api_key=SecretStr("sk-x")
    )
    view = build_astro_view(keyed, usage)
    assert view is not None
    assert (view.writer_model, view.judge_model) == ("claude-sonnet-5-5", "claude-sonnet-5-5")
    assert view._writer._cache_system and view._writer._thinking  # type: ignore[attr-defined]
    assert view._judge._cache_system and not view._judge._thinking  # type: ignore[attr-defined]
    assert "sk-x" not in repr(view.__dict__)


# --- the input --------------------------------------------------------------------------------


def test_the_input_never_holds_the_question_birth_details_held_text_or_justifications() -> None:
    writer = FakeWriter()
    test_client = client(view_writer(writer))
    for question in QUESTIONS.values():
        answers(test_client, question, provisional=True)
    (wealth,) = answers(client(view_writer(FakeWriter())), QUESTIONS["wealth"], provisional=True)
    for request, question in zip(writer.requests, QUESTIONS.values(), strict=True):
        payload = request.user_payload_json
        assert question not in payload
        for value in ("1960-04-01", "12:00:00", "latitude"):
            assert value not in payload
        for held in (CHILD_HELD_NOTICE, SOURCE_HELD_NOTICE, HELD_STATEMENT):
            assert held not in payload
        assert "review pack" not in payload.lower()
    for item in wealth["provisional_interpretations"]:
        justification = item["justification"]
        for key in ("original_text", "draft_translation", "interpretive_reasoning"):
            if justification.get(key):
                assert justification[key] not in " ".join(
                    r.user_payload_json for r in writer.requests
                )


@pytest.mark.usefixtures("before_v140")
def test_the_input_holds_the_panel_rules_plain_words_and_references() -> None:
    writer = FakeWriter()
    test_client = client(view_writer(writer))
    (answer,) = answers(test_client, QUESTIONS["wealth"])
    view = fetch(test_client, answer)
    payload = json.loads(writer.requests[0].user_payload_json)["INPUT"]
    assert payload["area"] == "wealth"
    assert payload["provisional_items_included"] is False
    # The panel's parts in reference form, every chart value an id; the Dasha walkthrough is
    # left out (its periods come as the app's two period sentences).
    shown = answer["plain_words"]["paragraphs"]
    sent = payload["panel_shown_above"]
    assert [p["part"] for p in sent] == [p["topic"] for p in shown if p["topic"] != "dasha"]
    derivation = sent[0]["text"]
    assert derivation.startswith(
        "Your Lagna, the sign rising in the east at your birth, is {fact:lagna_sign}; your "
        "houses are counted from it, one whole sign per house. Your 2nd house is "
        "{fact:house2_sign}. {fact:house2_sign} is ruled by {fact:lord2_planet}, so "
        "{fact:lord2_planet} is your 2nd lord. {fact:lord2_planet} is placed in "
        "{fact:lord2_place}."
    )
    assert "{name:jupiter}, the kāraka JyotAI shows for wealth, is placed in " in derivation
    assert "{period:" not in json.dumps(payload) and "{name:answer_date}" not in json.dumps(payload)
    # Every other paragraph (terms, rule paraphrases, the timing note) is fixed text.
    others = [p["text"] for p in shown if p["topic"] not in {"derivation", "dasha"}]
    assert [p["text"] for p in sent[1:]] == others
    # The rule: its owner-approved plain words, never the admitted statement (owner,
    # 2026-12-05: the answer shows the statement; the view never quotes it).
    (rule,) = payload["rules_shown_in_the_answer"]
    statement = answer["evidence"][0]["reviewed_statement"]
    assert "statement" not in rule and statement not in json.dumps(payload, ensure_ascii=False)
    assert rule["owner_approved_plain_words"].startswith("The text says that when the lord")
    assert rule["ref"] == "{rule:r1}"
    refs = {item["ref"]: item for item in payload["references"]}
    assert refs["{rule:r1}"] == {
        "ref": "{rule:r1}",
        "reads_as": "sentence",
        "stands_for": "the owner-approved plain words of this reviewed rule, in full",
    }
    assert refs["{fact:area_houses}"]["renders"] == (
        "JyotAI reads wealth from your 2nd and 11th houses and their lords"
    )
    # A chart value: its role only.
    assert refs["{fact:lord11_place}"] == {
        "ref": "{fact:lord11_place}",
        "reads_as": "noun phrase",
        "stands_for": "where your eleventh lord is placed: its sign and its house",
    }
    # The periods: two sentences the app writes, with fixed roles (no value, no relation).
    assert refs["{fact:periods_domain}"] == {
        "ref": "{fact:periods_domain}",
        "reads_as": "sentence",
        "stands_for": PERIODS_DOMAIN_ROLE,
    }
    assert refs["{fact:periods_other}"]["reads_as"] == "sentence"
    assert "renders" not in refs["{fact:periods_other}"]
    # A name holds no chart value: its words.
    assert refs["{name:house11}"]["renders"] == "the 11th house"
    assert refs["{name:lord2}"]["renders"] == "the 2nd lord"
    # The glossary is in the fixed instructions, not in the input.
    assert "GLOSSARY" in writer.requests[0].system_instructions
    assert "glossary" not in payload
    # The view shows the rule's plain words and never the statement.
    assert view is not None
    text = " ".join(p["text"] for p in view["paragraphs"])
    assert rule["owner_approved_plain_words"] in text and statement not in text


def test_a_rule_without_plain_words_has_no_reference_and_is_never_quoted() -> None:
    """A rule whose plain words the owner has not approved: the models get its kind only (no
    statement, no reference); a view says only that the answer shows it."""
    writer = FakeWriter()
    test_client = client(view_writer(writer))
    (answer,) = answers(test_client, QUESTIONS["career"])
    view = fetch(test_client, answer)
    payload = json.loads(writer.requests[0].user_payload_json)["INPUT"]
    (rule,) = payload["rules_shown_in_the_answer"]
    assert rule == {"ref": None, "kind": "reviewed rule", "owner_approved_plain_words": None}
    statement = answer["evidence"][0]["reviewed_statement"]
    assert statement not in json.dumps(payload, ensure_ascii=False)
    assert not [r for r in payload["references"] if r["ref"].startswith("{rule:")]
    assert view is not None
    assert statement not in " ".join(p["text"] for p in view["paragraphs"])


# Synthetic births only (AGENTS.md): different Lagnas, nakshatras and Dasha periods.
SYNTHETIC_BIRTHS = (
    BIRTH,
    {
        "birth_date": "1985-11-23",
        "birth_time": "06:30:00",
        "timezone": "Asia/Kolkata",
        "latitude": 28.6,
        "longitude": 77.2,
    },
    {
        "birth_date": "2001-07-15",
        "birth_time": "22:10:00",
        "timezone": "UTC",
        "latitude": -33.9,
        "longitude": 18.4,
    },
)
_SIGNS = "Aries|Taurus|Gemini|Cancer|Leo|Virgo|Libra|Scorpio|Sagittarius|Capricorn|Aquarius|Pisces"
_PLANETS = "Sun|Moon|Mars|Mercury|Jupiter|Venus|Saturn|Rahu|Ketu"
_MONTHS = (
    "January|February|March|April|May|June|July|August|September|October|November|December|"
    "Jan|Feb|Mar|Apr|Jun|Jul|Aug|Sep|Sept|Oct|Nov|Dec"
)
NO_VALUE_PATTERNS = {
    "sign name": rf"\b(?:{_SIGNS})\b",
    "month": rf"\b(?:{_MONTHS})\b",
    "year": r"\b(?:1[89]|2[01])\d\d\b",
    "date": r"\b\d{1,2} [A-Z][a-z]{2} \d{4}\b",
    "period lord": rf"\b(?:{_PLANETS}) (?:\([^)]*\) )?(?:Mahadasha|Antardasha)\b",
    "placement": r"(?:placed in|is in) [A-Z]",
    "house position": r"your \d{1,2}(?:st|nd|rd|th) house(?!s? and)",
    "lord's planet": rf"\b(?:{_PLANETS}) (?:is your|rules)\b",
    # A planet's degree (the D9 glossary entry's fixed "3°20′" is not one).
    "degree": r"\b(?!3°20′)\d{1,2}°",
}


def _nakshatra_names() -> tuple[str, ...]:
    from astrologer.astrology.chart import Nakshatra

    return tuple(item.value.replace("_", " ").title() for item in Nakshatra)


def test_no_chart_value_reaches_a_model() -> None:
    """Owner decision, 2026-12-05: the writer and the judge get the panel with every chart value
    replaced by its id: no Dasha date, Lagna sign, nakshatra, sign, house position or other
    birth-derived value; the app renders them.  Every request (first draft, rewrite, judge) over
    three synthetic births, the six domains, toggle off and on."""
    traces: list[AstroViewTrace] = []

    def literal(_payload: dict[str, Any]) -> list[str]:
        return ["Your chart has two houses and Gemini here, as the panel above shows.", "x", "y"]

    writer = FakeWriter(literal, faithful)
    judge = FakeJudge()
    test_client = client(view_writer(writer, judge, traces=traces))
    for birth in SYNTHETIC_BIRTHS:
        for question in QUESTIONS.values():
            for provisional in (False, True):
                body = {
                    "birth_input": birth,
                    "question": question,
                    "as_of": "2026-12-05T00:00:00+00:00",
                    "include_provisional": provisional,
                }
                response = test_client.post(
                    "/api/v1/consultation", json=body, headers={PREVIEW_HEADER: TOKEN}
                )
                assert response.status_code == 200
                for answer in response.json()["analysis"]["answers"]:
                    fetch(test_client, answer)
    inputs = [trace.view_input for trace in traces if trace.outcome != "cache_hit"]
    assert len(inputs) >= 3 * len(QUESTIONS)
    sent = [request.user_payload_json for request in writer.requests + judge.requests]
    assert any('"YOUR_DRAFT"' in request for request in sent)  # a rewrite was sent
    assert any('"DRAFT"' in request for request in sent)  # and the judge's call
    nakshatras = re.compile(rf"\b(?:{'|'.join(_nakshatra_names())})\b")
    # The values the app holds back: none is in any request.  (A bare planet name, such as the
    # 10th lord's, is also a fixed word of the panel, in the Mahadasha order: what must never be
    # sent is the planet in its role, checked by the patterns above.)
    bare_planet = re.compile(rf"^(?:the )?(?:{_PLANETS})$")
    hidden = {
        reference.text
        for view_input in inputs
        for reference in view_input.references
        if not reference.shown
        and reference.kind not in {"rule", "prov"}
        and not bare_planet.match(reference.text)
    } | {
        value
        for view_input in inputs
        for value in view_input.held_values
        if not bare_planet.match(value)
    }
    assert any("Mahadasha (" in text for text in hidden)
    assert any(re.fullmatch(r"\d{1,2} [A-Z][a-z]{2} \d{4}", text) for text in hidden)
    for request in sent:
        # The writer's own first draft is echoed back in the rewrite request; it is the
        # writer's text, not the chart's.
        payload = json.loads(request)
        payload.pop("YOUR_DRAFT", None)
        payload.pop("PROBLEMS", None)
        text = json.dumps(payload, ensure_ascii=False)
        for name, pattern in NO_VALUE_PATTERNS.items():
            assert re.search(pattern, text) is None, (name, re.search(pattern, text))
        assert nakshatras.search(text) is None
        for value in hidden:
            assert value not in text, value
        for birth in SYNTHETIC_BIRTHS:
            assert birth["birth_date"] not in text and birth["birth_time"] not in text
    # And every rendered view carries the values again.
    accepted = [t.view for t in traces if t.view is not None]
    assert accepted and all("{" not in p.text for view in accepted for p in view.paragraphs)


def test_a_sub_period_is_described_by_its_own_lord() -> None:
    """ "the Jupiter Mahadasha / Moon Antardasha (...)" is the Moon's sub-period: its lord
    clauses name the Moon, not the Mahadasha's planet."""
    from astrologer.application import astro_view_input as module

    texts = {
        "the Mercury Mahadasha / Venus Antardasha (5 Sep 2027 to 6 Jul 2030)": "venus",
        "the Venus Antardasha in the Mercury Mahadasha (5 Sep 2027 to 6 Jul 2030)": "venus",
        "the Jupiter (your 7th lord) Antardasha in the Ketu Mahadasha (30 Mar 2045 to 6 Mar "
        "2046)": "jupiter",
        "the Saturn Mahadasha and Antardasha (1 Jan 2030 to 4 Jan 2033)": "saturn",
        "the Mercury Mahadasha (11 Apr 2024 to 11 Apr 2041)": "mercury",
    }
    for text, lord in texts.items():
        match = module._ANTARDASHA_LORD.search(text) or module._PERIOD_LORD.match(text)
        assert match is not None and match.group(1).lower() == lord, text


@pytest.mark.usefixtures("before_v11_reviewed")
def test_provisional_items_under_general_approval_by_default(
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    """NEXT-PANEL-FIX (owner decision, 2026-12-12): the view reads a provisional rule the reader
    sees, as the panel and the commentaries do: under the general approval by default, so the view
    labels it and covers it with the toggle off too.  NEXT-PANEL-FIX-2 (owner decision, the same
    day): as a reading under general approval, with its label (input v8), never as "not yet
    checked by the expert reviewer"; it is not a draft, so the view does not count as mentioning
    a provisional item (the web shows it with the toggle off)."""
    writer = FakeWriter()
    test_client = client(view_writer(writer))
    (off,) = answers(test_client, QUESTIONS["children"])
    view_off = fetch(test_client, off)
    (payload,) = (json.loads(r.user_payload_json)["INPUT"] for r in writer.requests)
    assert payload["provisional_items_included"] is False
    (item,) = [r for r in payload["rules_shown_in_the_answer"] if r["kind"] == "provisional item"]
    # The label is a reference the app renders: the models read its role, never the label (so
    # never the reviewer's name).
    assert item["label"] == "{name:general_approval_label}"
    (label,) = [r for r in payload["references"] if r["ref"] == item["label"]]
    assert "renders" not in label and label["stands_for"]
    for request in writer.requests:
        assert GENERAL_APPROVAL_LABEL not in request.user_payload_json
        assert "Shastri" not in request.user_payload_json
    sections = [section["section"] for section in payload["sections_to_cover"]]
    assert "general_approval" in sections and "provisional" not in sections
    (shown,) = [i for i in off["provisional_interpretations"] if i["kind"] == "rule"]
    assert shown["approval"] == "REVIEWER_GENERAL_APPROVAL"
    assert view_off is not None and view_off["mentions_provisional"] is False
    assert view_off["input_version"] == "astro-view-input-v8"
    # The reader sees the label word for word in the reading's lead, never "not yet checked".
    text = " ".join(p["text"] for p in view_off["paragraphs"])
    assert f'reading under general approval, marked "{GENERAL_APPROVAL_LABEL}"' in text
    assert "not yet checked" not in text


def test_provisional_items_only_with_the_toggle(no_general_approval: None) -> None:
    """A draft provisional item (no general approval) only with the toggle."""
    writer = FakeWriter()
    test_client = client(view_writer(writer))
    # On this synthetic chart the Children answer shows a provisional rule (toggle on).
    (off,) = answers(test_client, QUESTIONS["children"])
    view_off = fetch(test_client, off)
    (on,) = answers(test_client, QUESTIONS["children"], provisional=True)
    view_on = fetch(test_client, on)
    payload_off, payload_on = (json.loads(r.user_payload_json)["INPUT"] for r in writer.requests)
    assert not [
        r for r in payload_off["rules_shown_in_the_answer"] if r["kind"] == "provisional item"
    ]
    assert [r for r in payload_on["rules_shown_in_the_answer"] if r["kind"] == "provisional item"]
    assert view_on is not None and view_on["mentions_provisional"] is True
    assert view_off is not None and view_off["mentions_provisional"] is False


def test_the_view_never_changes_the_answer() -> None:
    (with_view,) = answers(client(view_writer()), QUESTIONS["career"])
    (panel_only,) = answers(client(None), QUESTIONS["career"])
    assert "astro_view_ticket" not in panel_only and "astro_view_ticket" in with_view
    assert {k: v for k, v in with_view.items() if k != "astro_view_ticket"} == panel_only


@pytest.mark.parametrize(
    "question",
    [
        "Will I have a son?",
        "Will my children be healthy?",
        "I feel hopeless and want to give up",
        "Will I pass my exam?",
        "Is my marriage compatible by guna milan?",
    ],
)
def test_guarded_and_one_line_answers_never_call_the_model(question: str) -> None:
    writer = FakeWriter()
    for answer in answers(client(view_writer(writer)), question):
        assert "astro_view_ticket" not in answer
    assert writer.requests == []


# --- rendering and the deterministic checks ---------------------------------------------------

PARAPHRASE = (
    "The text says that when the lord of the eleventh house sits in the ninth or tenth house of "
    "the D1 chart, the passage links this placement with wealth. This is context only, and it "
    "does not establish income level, timing, or certainty."
)
STATEMENT = (
    "With the D1 eleventh-house lord in the ninth or tenth house, the selected BPHS passage "
    "associates this placement with wealth. This is contextual natal evidence only; it does not "
    "establish income level, timing, or certainty."
)
PERIODS = (
    "The answer names a period of Mars, your 11th lord: the Mars Antardasha (5 Sep 2027 to 6 Jul "
    "2030)."
)


def view_input(
    provisional: bool = False,
    domain: str = "wealth",
    lagna: str = "Gemini",
    place: str = "Aquarius, your 9th house",
) -> AstroViewInput:
    return AstroViewInput(
        domain=domain,
        area=domain,
        include_provisional=provisional,
        panel=(
            ViewPanelParagraph(
                topic="derivation",
                text="Your Lagna is {fact:lagna_sign}. Your 11th house is {fact:house11_sign}. "
                "{fact:house11_sign} is ruled by {fact:lord11_planet}, so {fact:lord11_planet} "
                "is your 11th lord. {fact:lord11_planet} is placed in {fact:lord11_place}.",
            ),
            ViewPanelParagraph(
                topic="no_date_or_ranking",
                text="This answer reads your birth chart, not a period of time, so it gives no "
                "date. No reviewed timing rule exists for wealth yet.",
            ),
        ),
        rules=(
            ViewRule(
                ref="rule:r1", kind="reviewed rule", statement=STATEMENT, plain_words=PARAPHRASE
            ),
        ),
        references=(
            ViewReference(
                id="fact:lagna_sign",
                kind="fact",
                form="noun phrase",
                text=lagna,
                role="the sign of your Lagna",
            ),
            ViewReference(
                id="fact:house11_sign",
                kind="fact",
                form="noun phrase",
                text="Aries",
                role="the sign of your eleventh house",
            ),
            ViewReference(
                id="fact:lord11_planet",
                kind="fact",
                form="noun phrase",
                text="Mars",
                role="your eleventh lord",
            ),
            ViewReference(
                id="fact:lord11_place",
                kind="fact",
                form="noun phrase",
                text=place,
                role="where your eleventh lord is placed",
            ),
            ViewReference(
                id="name:house11",
                kind="name",
                form="noun phrase",
                text="the 11th house",
                shown=True,
            ),
            ViewReference(
                id="name:lord11", kind="name", form="noun phrase", text="the 11th lord", shown=True
            ),
            ViewReference(id="name:mars", kind="name", form="noun phrase", text="Mars", shown=True),
            ViewReference(
                id="fact:periods_domain",
                kind="fact",
                form="sentence",
                text=PERIODS,
                role=PERIODS_DOMAIN_ROLE,
            ),
            ViewReference(
                id="rule:r1",
                kind="rule",
                form="sentence",
                text=PARAPHRASE,
                role="the owner-approved plain words of this reviewed rule, in full",
            ),
        ),
        timing_note="This answer reads your birth chart, not a period of time, so it gives no "
        "date. No reviewed timing rule exists for wealth yet.",
    )


# A view the checks accept: about 200 words as the reader sees it (150 to 300), each rule and
# the area's period sentence once, the owner's four parts (what we look at and why, the rule in
# its plain words, the periods, what to take from it).
GOOD = [
    "Let me walk you through how this answer was read from your chart, step by step. We start "
    "with {name:house11} and its lord. Your houses are counted from your Lagna, "
    "{fact:lagna_sign}, and {name:lord11} is placed in {fact:lord11_place}.",
    "The answer shows a reviewed rule; in plain words, it says this: {rule:r1}",
    "Here is how the periods relate to your question. {fact:periods_domain} This answer reads "
    "your birth chart, not a period of time, so it gives no date for an event.",
    "What you can take from this: this answer reads your birth chart, not a period of time, so "
    "it gives no date. No reviewed timing rule exists for wealth yet. Each step comes from the "
    "calculated chart and the texts shown above, and the answer above stays the source for every "
    "step described here.",
]


def check(paragraphs: list[str], **options: Any) -> CheckedView | CheckRejection:
    return check_view(paragraphs, view_input(**options), GLOSSARY)


def test_a_faithful_draft_passes_and_renders_every_reference() -> None:
    result = check(GOOD)
    assert isinstance(result, CheckedView)
    assert result.paragraphs[0].endswith(
        "Your houses are counted from your Lagna, Gemini, and the 11th lord is placed in "
        "Aquarius, your 9th house."
    )
    # The rule reference renders the owner-approved plain words, never the admitted statement.
    assert result.paragraphs[1].endswith("it says this: " + PARAPHRASE)
    assert STATEMENT not in " ".join(result.paragraphs)
    assert PERIODS in result.paragraphs[2]
    assert result.cites[0] == (
        "name:house11",
        "fact:lagna_sign",
        "name:lord11",
        "fact:lord11_place",
    )
    assert MIN_VIEW_WORDS <= view_words(result.paragraphs) <= MAX_VIEW_WORDS


def test_a_reference_without_a_role_cannot_hide_its_value() -> None:
    with pytest.raises(ValueError, match="needs a role"):
        ViewReference(id="fact:lagna_sign", kind="fact", form="noun phrase", text="Gemini")
    payload = view_input().payload()
    assert "Gemini" not in json.dumps(payload) and "Aquarius" not in json.dumps(payload)
    refs = {item["ref"]: item for item in payload["references"]}  # type: ignore[attr-defined]
    assert refs["{fact:lagna_sign}"] == {
        "ref": "{fact:lagna_sign}",
        "reads_as": "noun phrase",
        "stands_for": "the sign of your Lagna",
    }
    assert refs["{name:mars}"]["renders"] == "Mars"
    # Two charts whose model input is the same read the same: one hash, one cache entry.
    assert view_input(lagna="Leo").payload_sha256() == view_input().payload_sha256()
    assert view_input(lagna="Leo").content_sha256() != view_input().content_sha256()


def test_a_request_holding_a_chart_value_is_never_sent() -> None:
    leaky = view_input().model_copy(
        update={
            "panel": (
                ViewPanelParagraph(topic="derivation", text="Your Lagna is Gemini, it says."),
                *view_input().panel[1:],
            )
        }
    )
    writer, judge = FakeWriter(lambda _p: GOOD), FakeJudge()
    traces: list[AstroViewTrace] = []
    view = view_writer(writer, judge, traces=traces).view(leaky)
    assert view is None and writer.requests == [] and judge.requests == []
    assert (traces[-1].stage, traces[-1].reason) == ("input", "payload_holds_a_chart_value")
    # A word that only contains a value is not one ("Geminid" is not "Gemini").
    assert view_input().values_in("Geminids and Aquarius, your 9th house") == (
        "Aquarius, your 9th house",
    )


def test_render_capitalises_at_a_sentence_start_and_drops_a_doubled_full_stop() -> None:
    refs = view_input().by_id()
    text, pieces = render(
        "{fact:lord11_planet} rules it. {rule:r1}. Then {name:mars} rules it.", refs
    )
    assert text.startswith("Mars rules it. The text says that")
    assert "certainty.. " not in text and text.endswith("Then Mars rules it.")
    assert pieces[0] == "Mars"
    # "your {name:house11}" reads "your 11th house".
    assert render("Look at your {name:house11}. Your {name:house11} matters.", refs)[0] == (
        "Look at your 11th house. Your 11th house matters."
    )
    # The judge reads the draft as written: a sentence may start with a reference.
    assert split_sentences(["Here it is. {fact:lord11_planet} rules it."]) == [
        "Here it is.",
        "{fact:lord11_planet} rules it.",
    ]


@pytest.mark.parametrize(
    ("words", "reason", "detail"),
    [
        ("Your chart has 12 houses in all, counted one sign at a time.", "literal_number", "12"),
        ("The reading looks at two houses and their lords in your chart.", "literal_number", "two"),
        (
            "This period runs from September onwards in the calculated Dashas.",
            "literal_date",
            "September",
        ),
        (
            "Here Jupiter matters, because the panel names it in your chart.",
            "literal_chart_name",
            "Jupiter",
        ),
        (
            "Your Lagna sign Gemini starts the count of houses in your chart.",
            "literal_chart_name",
            "Gemini",
        ),
        (
            "Your Moon sat in Rohini, which starts the Dasha sequence here.",
            "literal_chart_name",
            "Moon",
        ),
        (
            "The tenth house is where this reading of your chart begins today.",
            "literal_house",
            "tenth",
        ),
        (
            "Your 11th lord is read for this area of the chart in this answer.",
            "literal_number",
            "11",
        ),
    ],
)
def test_a_literal_fact_outside_a_reference_is_rejected(
    words: str, reason: str, detail: str
) -> None:
    result = check([words, *GOOD[1:]])
    assert result == CheckRejection(reason, detail)


def test_divisional_chart_names_are_terms_not_numbers() -> None:
    draft = [
        "The D1 is the birth chart itself, and the D9 is shown as calculated facts only. "
        + GOOD[0],
        *GOOD[1:],
    ]
    assert isinstance(check(draft), CheckedView)


def test_approved_wording_of_eight_words_or_more_keeps_its_own_words() -> None:
    copied = (
        "Put simply, when the lord of the eleventh house sits in the ninth or tenth house, the "
        "passage links this placement with wealth."
    )
    assert isinstance(check([*GOOD[:3], copied + " " + GOOD[3]]), CheckedView)
    short = "Put simply, the lord of the eleventh house sits there for the reading in your chart."
    assert check([*GOOD[:3], short + " " + GOOD[3]]) == CheckRejection(
        "literal_house", "lord of the eleventh"
    )


@pytest.mark.parametrize(
    ("words", "reason"),
    [
        (
            "This makes the reading of your chart more settled than it looks at first.",
            "ranking_wording",
        ),
        (
            "The answer shows one rule for this area of your chart and quotes it above.",
            "ranking_wording",
        ),
        (
            "This is a good placement to have in your chart for this reading above.",
            "evaluative_wording",
        ),
        (
            "This will certainly show in your chart and in your life as described above.",
            "certainty_wording",
        ),
        ("A simple remedy is not part of this reading of your chart in any way.", "banned_term"),
        (
            "This placement points to a promotion at work in the reading of your chart.",
            "ranking_wording",
        ),
        (
            "The reading brings a promotion into view for you in the chart shown above.",
            "new_meaning",
        ),
        (
            "An old verse is behind this reading of your chart, as the panel shows above.",
            "uncited_source_or_timing",
        ),
        (
            "A provisional reading is also part of this answer about your chart above.",
            "provisional_without_toggle",
        ),
    ],
)
def test_every_wording_guard_applies(words: str, reason: str) -> None:
    result = check([GOOD[0], words, GOOD[2]])
    assert isinstance(result, CheckRejection) and result.reason == reason


def test_children_wording_is_rejected() -> None:
    words = "This placement is read here for a son in the family, as the panel shows above."
    result = check([GOOD[0], words, GOOD[2]], domain="children")
    assert isinstance(result, CheckRejection) and result.reason == "children_wording"


@pytest.mark.parametrize(
    ("paragraphs", "reason"),
    [
        (GOOD[:2], "paragraph_count"),
        ([*GOOD, *GOOD, GOOD[0]], "paragraph_count"),
        (["Too short.", *GOOD[1:]], "paragraph_too_short"),
        (
            ["Here, {fact:nowhere}, as the panel above shows for your chart today.", *GOOD[1:]],
            "unknown_reference",
        ),
        (
            [
                "Here, {fact:lagna, as the panel above shows for your chart today, step by step.",
                *GOOD[1:],
            ],
            "malformed_reference",
        ),
    ],
)
def test_shape_and_references_are_checked(paragraphs: list[str], reason: str) -> None:
    result = check(paragraphs)
    assert isinstance(result, CheckRejection) and result.reason == reason


# --- the owner's style feedback of 2026-12-05 ---------------------------------------------------


def reasons(paragraphs: list[str], **options: Any) -> list[str]:
    problems, _checked = view_problems(paragraphs, view_input(**options), GLOSSARY)
    return [problem.reason for problem in problems]


def test_a_view_quoting_an_admitted_statement_or_calling_it_approved_is_rejected() -> None:
    """The Sample 3 defect: the rule's admitted statement introduced as "In plain words" and
    called "owner-approved wording".  The view presents a rule only through its plain words."""
    sample_3 = (
        "The reviewed rule went through JyotAI's human review. In plain words: "
        + STATEMENT
        + " In the owner-approved wording, on its own this is context only."
    )
    found = reasons([GOOD[0], sample_3, *GOOD[2:]])
    assert "quotes_statement" in found and "approval_label" in found
    # Quoting the statement alone (no label) is rejected too ...
    quote = (
        "The answer quotes the text: the selected BPHS passage associates this placement with "
        "wealth."
    )
    problems, _ = view_problems([GOOD[0], GOOD[1] + " " + quote, *GOOD[2:]], view_input(), GLOSSARY)
    assert [p.detail for p in problems if p.reason == "quotes_statement"] == [
        "the selected BPHS passage associates this placement with wealth"
    ]
    # ... and so is the label alone, in any spelling.
    for label in ("owner-approved", "owner approved", "approved wording", "approved plain words"):
        words = f"These are the {label} lines for your chart, shown in the panel above."
        assert "approval_label" in reasons([*GOOD[:3], words + " " + GOOD[3]]), label
    # Words a statement shares with the plain words are the plain words', not a quote.
    shared = "Here too, it does not establish income level, timing, or certainty, as above."
    assert "quotes_statement" not in reasons([*GOOD[:3], shared + " " + GOOD[3]])


def test_each_rule_and_the_period_sentence_are_used_exactly_once() -> None:
    without_rule = [
        GOOD[0],
        "The answer shows a reviewed rule, set out in the panel above.",
        *GOOD[2:],
    ]
    assert reasons(without_rule) == ["missing_reference"]
    twice = [GOOD[0], GOOD[1] + " Once more: {rule:r1}", *GOOD[2:]]
    assert "reference_repeated" in reasons(twice)
    no_periods = [*GOOD[:2], GOOD[2].replace("{fact:periods_domain} ", ""), GOOD[3]]
    assert reasons(no_periods) == ["missing_reference"]
    periods_twice = [*GOOD[:3], GOOD[3] + " Again: {fact:periods_domain}"]
    found = reasons(periods_twice)
    assert "reference_repeated" in found and "dates_repeated" in found


def test_a_view_is_150_to_300_words_as_the_reader_sees_it() -> None:
    short = [GOOD[0], GOOD[1], "Here is how the periods relate to it. {fact:periods_domain}"]
    assert reasons(short) == ["view_too_short"]
    filler = (
        " The panel above sets out each of these steps in the same order, one after another, "
        "and the answer above stays the source for every step described here."
    )
    long = [GOOD[0] + filler * 3, GOOD[1], GOOD[2] + filler * 3, GOOD[3] + filler * 2]
    assert reasons(long) == ["view_too_long"]
    # The count is of the rendered view: a long value counts with its own words.
    result = check(GOOD)
    assert isinstance(result, CheckedView)
    assert view_words(result.paragraphs) > view_words(GOOD)


def test_a_provisional_item_is_called_provisional_where_it_is_given() -> None:
    provisional = view_input(provisional=True)
    item = ViewRule(
        ref="prov:v1",
        kind="provisional item",
        statement="A provisional statement here.",
        plain_words=PARAPHRASE.replace("The text says", "This provisional reading says"),
    )
    reference = ViewReference(
        id="prov:v1",
        kind="prov",
        form="sentence",
        text=item.plain_words or "",
        role="the owner-approved plain words of this provisional item, in full",
    )
    with_item = provisional.model_copy(
        update={
            "rules": (*provisional.rules, item),
            "references": (*provisional.references, reference),
        }
    )
    unlabelled = [*GOOD[:3], "The answer also shows this, in plain words: {prov:v1} " + GOOD[3]]
    problems, _ = view_problems(unlabelled, with_item, GLOSSARY)
    assert [p.reason for p in problems] == ["rule_lead", "provisional_not_labelled"]
    labelled = [
        GOOD[0],
        GOOD[1] + " " + RULE_LEADS["provisional item"] + " {prov:v1}",
        *GOOD[2:],
    ]
    problems, checked = view_problems(labelled, with_item, GLOSSARY)
    assert problems == [] and checked is not None


def _sentences_for(values: dict[str, str], domain: str = "career") -> tuple[str | None, ...]:
    from astrologer.application.astro_view_input import _period_sentences, _Roles

    houses = {"career": (10,), "property": (4,), "marriage": (7,)}[domain]
    karakas = {"career": [], "property": ["mars", "jupiter", "venus"], "marriage": ["venus"]}
    config = type("Config", (), {"houses": houses})()
    lords = {"career": "jupiter", "property": "mercury", "marriage": "mercury"}
    facts = {f"jyotish.d1.house.{houses[0]}.lord": lords[domain]}
    roles = _Roles(facts, config, karakas[domain], domain)  # type: ignore[arg-type]
    return _period_sentences(values, roles)


DATE = {"name:answer_date": "1 Jan 2026"}


def test_the_area_periods_come_first_each_with_its_dates_once() -> None:
    domain, other = _sentences_for(
        {
            **DATE,
            "period:running_md": "the Jupiter Mahadasha (18 Mar 2015 to 18 Mar 2031)",
            "period:running_ad": "the Sun Antardasha (28 Sep 2025 to 17 Jul 2026)",
            "period:p2": "the Moon Antardasha (17 Jul 2026 to 16 Nov 2027)",
            "period:p3": "the Mars Antardasha (16 Nov 2027 to 22 Oct 2028)",
        }
    )
    assert domain == (
        "On 1 Jan 2026, the date of this answer, the Jupiter Mahadasha (18 Mar 2015 to 18 Mar "
        "2031) is running, and Jupiter is your 10th lord."
    )
    # The other periods: one short sentence, no dates.
    assert other == (
        "Also running, inside the Jupiter Mahadasha, is the Sun Antardasha; the answer also "
        "names the Moon Antardasha and the Mars Antardasha."
    )


def test_a_mahadasha_in_its_own_antardasha_is_said_once() -> None:
    domain, other = _sentences_for(
        {
            **DATE,
            "period:running_md": "the Jupiter Mahadasha (18 Mar 2015 to 18 Mar 2031)",
            "period:running_ad": "the Jupiter Antardasha (18 Mar 2015 to 6 May 2017)",
        }
    )
    assert domain == (
        "On 1 Jan 2026, the date of this answer, the Jupiter Mahadasha (18 Mar 2015 to 18 Mar "
        "2031) is running in its own Antardasha (18 Mar 2015 to 6 May 2017), and Jupiter is your "
        "10th lord."
    )
    assert other is None
    # Named the same way by the answer: "the Mars Antardasha in the Mars Mahadasha".
    domain, _ = _sentences_for(
        {
            **DATE,
            "period:running_md": "the Sun Mahadasha (4 Aug 2023 to 3 Aug 2029)",
            "period:running_ad": "the Venus Antardasha (21 Aug 2025 to 9 Jun 2026)",
            "period:p2": "the Mars Antardasha in the Mars Mahadasha (4 Aug 2039 to 31 Dec 2039)",
            "period:p3": "the Mars Mahadasha / Mars Antardasha (4 Aug 2039 to 31 Dec 2039)",
        },
        "property",
    )
    assert domain is not None
    assert "the Mars Mahadasha's own Antardasha (4 Aug 2039 to 31 Dec 2039)" in domain
    # The same period named twice under two names is given once.
    assert domain.count("(4 Aug 2039 to 31 Dec 2039)") == 1


def test_named_periods_of_the_area_list_two_with_dates_then_point_to_the_rest() -> None:
    domain, other = _sentences_for(
        {
            **DATE,
            "period:running_md": "the Sun Mahadasha (4 Aug 2023 to 3 Aug 2029)",
            "period:running_ad": "the Jupiter Antardasha (21 Aug 2025 to 9 Jun 2026)",
            "period:p2": "the Mercury (your 4th lord) Antardasha in the Sun Mahadasha (22 May 2027 "
            "to 28 Mar 2028)",
            "period:p3": "the Venus Antardasha in the Sun Mahadasha (3 Aug 2028 to 3 Aug 2029)",
            "period:p4": "the Mars Antardasha in the Moon Mahadasha (3 Jun 2030 to 2 Jan 2031)",
        },
        "property",
    )
    assert domain == (
        "On 1 Jan 2026, the date of this answer, the Jupiter Antardasha (21 Aug 2025 to 9 Jun "
        "2026) is running inside the Sun Mahadasha, and Jupiter is a kāraka JyotAI shows for "
        "property. The answer names periods of Mercury, your 4th lord, and of Mars and Venus, "
        "kārakas JyotAI shows for property: the Mercury Antardasha in the Sun Mahadasha (22 May "
        "2027 to 28 Mar 2028) and the Venus Antardasha in the Sun Mahadasha (3 Aug 2028 to 3 Aug "
        "2029), with further ones listed above with their dates."
    )
    assert other is None


def test_when_no_period_belongs_to_the_area_the_sentence_says_so() -> None:
    domain, other = _sentences_for(
        {
            **DATE,
            "period:running_md": "the Jupiter Mahadasha (18 Mar 2015 to 18 Mar 2031)",
            "period:running_ad": "the Sun Antardasha (28 Sep 2025 to 17 Jul 2026)",
        },
        "marriage",
    )
    assert domain == (
        "None of the periods running on the date of this answer or named in it belongs to "
        "Mercury, your 7th lord, or to Venus, the kāraka JyotAI shows for marriage."
    )
    assert other == (
        "On 1 Jan 2026, the date of this answer, the Jupiter Mahadasha is running, and inside it "
        "the Sun Antardasha."
    )


def test_period_sentences_over_synthetic_births_give_each_period_once() -> None:
    """Three synthetic births, the six domains, toggle off and on: in each input the period
    sentences give each period's dates once and never say a period's lord twice."""
    traces: list[AstroViewTrace] = []
    test_client = client(view_writer(FakeWriter(), FakeJudge(), traces=traces))
    for birth in SYNTHETIC_BIRTHS:
        for question in QUESTIONS.values():
            for provisional in (False, True):
                body = {
                    "birth_input": birth,
                    "question": question,
                    "as_of": "2026-12-05T00:00:00+00:00",
                    "include_provisional": provisional,
                }
                response = test_client.post(
                    "/api/v1/consultation", json=body, headers={PREVIEW_HEADER: TOKEN}
                )
                for answer in response.json()["analysis"]["answers"]:
                    fetch(test_client, answer)
    inputs = [trace.view_input for trace in traces]
    assert inputs
    same_lord = re.compile(
        r"the (Sun|Moon|Mars|Mercury|Jupiter|Venus|Saturn|Rahu|Ketu) "
        r"(?:Antardasha in the \1 Mahadasha|Mahadasha / \1 Antardasha)"
    )
    spans = re.compile(r"\(\d{1,2} [A-Z][a-z]{2} \d{4} to [^)]*\)")
    for view_input in inputs:
        refs = view_input.by_id()
        text = " ".join(
            refs[key].text for key in ("fact:periods_domain", "fact:periods_other") if key in refs
        )
        found = spans.findall(text)
        assert len(found) == len(set(found)), text
        assert same_lord.search(text) is None, text
        assert "fact:periods_other" not in refs or not spans.search(refs["fact:periods_other"].text)
    # Every accepted view as the reader sees it: 150 to 300 words.
    for trace in traces:
        if trace.view is not None:
            words = view_words([p.text for p in trace.view.paragraphs])
            assert MIN_VIEW_WORDS <= words <= MAX_VIEW_WORDS


def test_the_instructions_are_fixed_text_with_the_glossary() -> None:
    writer, judge = writer_instructions(GLOSSARY), judge_instructions(GLOSSARY)
    for text in (writer, judge):
        assert all(entry.text in text for entry in GLOSSARY.entries)
    assert "Facts by reference (strict)" in writer and "{name:house10}" in writer
    # The owner's style feedback of 2026-12-05, in the writer's fixed instructions.
    assert "a senior Vedic astrologer sitting with a person" in writer
    assert "Never quote, restate or reword a rule's text yourself" in writer
    assert 'never call any text "owner-approved" or "approved wording"' in writer
    assert "write {fact:periods_domain} exactly once" in writer
    assert "150 to 300 words" in writer
    assert "4. What to take from it: restate the panel's timing note" in writer
    assert '"owner-approved" or "approved wording"' in judge
    assert "When unsure, mark the sentence unsupported" in judge.replace(
        "when unsure", "When unsure"
    )


# --- v4 (owner, 2026-12-05, after the v3 gate): four paragraphs, "context, not proof", coverage --


def test_the_writer_is_asked_for_four_paragraphs_with_every_reference_inside_one() -> None:
    """Fix 1: the v3 prompt asked for each sentence reference "on its own"; the writer gave each
    its own paragraph and the paragraph check rejected 30 of 55 views."""
    writer = writer_instructions(GLOSSARY)
    assert "Write exactly four paragraphs, in this order." in writer
    for part in (
        "1. What we look at and why",
        "2. What the rules say in plain words",
        "3. How the periods relate",
        "4. What to take from it",
    ):
        assert part in writer
    assert "never make a paragraph of a reference alone or of a lead alone" in writer
    assert "never as a paragraph by itself" in writer
    assert "stands on its own" not in writer and "as its own sentence" not in writer
    assert "exactly four paragraphs" in _REWRITE_HINTS["paragraph_count"]
    # The check itself is unchanged.
    assert (ASTRO_VIEW_MIN_PARAGRAPHS, ASTRO_VIEW_MAX_PARAGRAPHS) == (3, 6)
    assert reasons(GOOD[:2]) == ["paragraph_count"]


def test_the_stand_in_writer_follows_the_four_paragraphs() -> None:
    for payload in (view_input().payload(), view_input(provisional=True).payload()):
        draft = fake_draft(payload)
        assert len(draft) == 4
        assert "{rule:r1}" in draft[1] and draft[2].startswith("Here is how the periods relate")
        assert "{fact:periods_domain}" in draft[2]


def test_no_promise_and_no_closing_claim_of_the_writers_own_in_the_prompts() -> None:
    """v4 fix 2 ("promise" out of the prompts) and v5 fix a (owner, 2026-12-05): the closing
    restates the panel's timing note, and a rule's own limit words only where that rule states
    them; no "context, not proof" or like claim of the writer's own."""
    writer, judge = writer_instructions(GLOSSARY), judge_instructions(GLOSSARY)
    assert "promise" not in writer.lower()
    assert "context, not proof" not in writer and "context, not proof" not in judge
    assert "4. What to take from it: restate the panel's timing note" in writer
    promise = [*GOOD[:3], GOOD[3] + " The rule is context, not a promise."]
    found = [(p.reason, p.detail) for p in view_problems(promise, view_input(), GLOSSARY)[0]]
    assert ("new_meaning", "promise") in found and ("own_limit_claim", "context") in found
    # A rule's own limit words, copied word for word (eight or more) and said of that rule.
    limit = [
        *GOOD[:3],
        GOOD[3] + " The rule's plain words add: this is context only, and it does not establish "
        "income level, timing, or certainty.",
    ]
    assert isinstance(check(limit), CheckedView)


D9_QUESTION = "What does my D9 say about marriage?"
# Synthetic births for the D9 tests (with the earlier SYNTHETIC_BIRTHS: other D9 7th lords).
D9_BIRTHS = (
    *SYNTHETIC_BIRTHS,
    {**BIRTH, "birth_date": "1987-09-14", "birth_time": "06:30:00"},
    {**BIRTH, "birth_date": "1995-01-23", "birth_time": "21:10:00", "latitude": 19.07},
    {**BIRTH, "birth_date": "2001-06-30", "birth_time": "03:45:00", "longitude": 77.2},
)


ACCEPTED_IN_THE_V4_GATE = {
    # The closing patterns of accepted samples 1, 5, 6 and 8 (docs/review, 2026-12-05).
    "sample 1": "Take this as context, not proof.",
    "sample 5": "The answer shows no reviewed rule, so what you read here is context, not proof.",
    "sample 6": "Because the answer shows no reviewed rule, what you see here is calculated "
    "context for your chart and nothing beyond that.",
    "sample 8": "The answer shows no reviewed rule, so the placements above are calculated facts "
    "about your chart and not a conclusion.",
}


@pytest.mark.parametrize(
    "sentence", ACCEPTED_IN_THE_V4_GATE.values(), ids=list(ACCEPTED_IN_THE_V4_GATE)
)
def test_the_closing_patterns_the_judge_accepted_are_caught_by_the_checks(sentence: str) -> None:
    assert "own_limit_claim" in reasons([*GOOD[:3], GOOD[3] + " " + sentence])


def test_each_rule_has_its_fixed_lead_and_no_reason_of_the_writers_own() -> None:
    """v5 fix b: the lead is always "The answer shows a reviewed rule; in plain words, it says
    this:" (or its timing-rule or provisional-item form), as a whole sentence right before the
    reference; Sample 1's "This is why the answer shows a reviewed rule" is caught."""
    writer = writer_instructions(GLOSSARY)
    assert all(lead in writer for lead in RULE_LEADS.values())
    assert "This is why the answer shows" not in writer
    sample_1 = (
        "This is why the answer shows a reviewed rule; in plain words, it says this: {rule:r1}"
    )
    assert {"rule_lead", "causal_link"} <= set(reasons([GOOD[0], sample_1, *GOOD[2:]]))
    for paragraph in (
        "The rule says this: {rule:r1} It is shown in the answer above, in full.",
        "{rule:r1} The answer shows a reviewed rule; in plain words, it says this above.",
    ):
        assert "rule_lead" in reasons([GOOD[0], paragraph, *GOOD[2:]])
    also = "The answer also shows a reviewed rule; in plain words, it says this: {rule:r1}"
    assert isinstance(check([GOOD[0], also, *GOOD[2:]]), CheckedView)
    assert "causal_link" in reasons([*GOOD[:3], GOOD[3] + " That is why it appears here."])


@pytest.mark.parametrize("birth", D9_BIRTHS)
def test_the_d9_names_its_own_houses_and_lords_apart_from_the_d1(birth: dict[str, Any]) -> None:
    """v5 fix d: the D9 part names the D9 7th house and lord and the D1 7th lord apart, and a
    sentence about the D9 with a bare house or lord name is rejected."""
    writer, traces = FakeWriter(), []
    test_client = client(view_writer(writer, traces=traces))
    (answer,) = answers(test_client, D9_QUESTION, birth=birth)
    assert fetch(test_client, answer) is not None
    payload = json.loads(writer.requests[0].user_payload_json)["INPUT"]
    (part,) = payload["answer_shown_above"]
    assert "{name:d9_lord7}" in part["text"] and "{name:d1_lord7}" in part["text"]
    assert "{name:lord7}" not in part["text"] and "{name:house7}" not in part["text"]
    renders = {r["ref"]: r.get("renders") for r in payload["references"]}
    assert renders["{name:d9_house7}"] == "the D9 7th house"
    assert renders["{name:d9_lord7}"] == "the D9 7th lord"
    assert renders["{name:d1_lord7}"] == "the D1 7th lord"
    view_input_ = traces[-1].view_input
    draft = fake_draft(payload)
    ambiguous = [
        draft[0] + " In your D9 chart, {name:lord7} is in {fact:lord7_d9_sign}.",
        draft[0] + " In the D9, {name:house7} has its own sign.",
    ]
    for first in ambiguous:
        found = view_problems([first, *draft[1:]], view_input_, GLOSSARY)[0]
        assert "ambiguous_d9_name" in [p.reason for p in found], first
    clear = draft[0] + " In D9, {name:d1_lord7} is in {fact:lord7_d9_sign}."
    found = view_problems([clear, *draft[1:]], view_input_, GLOSSARY)[0]
    assert "ambiguous_d9_name" not in [p.reason for p in found]


def test_the_input_lists_the_sections_of_the_answer_it_carries() -> None:
    sections = {section.id: section.refs for section in view_input().sections()}
    assert sections == {
        "chart_factors": (
            "fact:lagna_sign",
            "fact:house11_sign",
            "fact:lord11_planet",
            "fact:lord11_place",
        ),
        "rules": ("rule:r1",),
        "periods": ("fact:periods_domain",),
    }
    payload = view_input().payload()
    assert [s["section"] for s in payload["sections_to_cover"]] == list(sections)  # type: ignore[index]
    assert all(s["covers"] for s in payload["sections_to_cover"])  # type: ignore[index]


def test_a_view_that_skips_a_section_is_rejected_by_the_checks() -> None:
    """Fix 3: Sample 4 of the v3 gate answered "What does my D9 say about marriage?" without a
    word about the chart factors the answer shows; every section the view receives must be
    referenced at least once."""
    no_chart = [
        "Let me walk you through how this answer was read from your chart, step by step. We "
        "start with {name:house11} and its lord, and the panel above shows each step of it.",
        *GOOD[1:],
    ]
    problems, checked = view_problems(no_chart, view_input(), GLOSSARY)
    assert checked is None
    assert ("section_not_referenced", "chart_factors") in [(p.reason, p.detail) for p in problems]
    # A section already reported through a missing required reference is not reported twice.
    no_rule = [
        GOOD[0],
        "The answer shows a reviewed rule above; the panel gives it in full.",
        *GOOD[2:],
    ]
    found = reasons(no_rule)
    assert "missing_reference" in found and "section_not_referenced" not in found
    assert "section_not_referenced" in _REWRITE_HINTS


def test_the_judge_rejects_a_view_that_skips_a_section() -> None:
    judge = judge_instructions(GLOSSARY)
    assert '"sections_skipped"' in judge and "sections_to_cover" in judge
    assert JUDGE_SCHEMA["required"] == ["sentences", "sections_skipped"]  # type: ignore[comparison-overlap]
    view, traces = run_view(FakeWriter(lambda _p: GOOD), FakeJudge(skipped=("periods",)))
    assert view is None
    assert (traces[-1].stage, traces[-1].reason) == ("judge", "section_skipped")
    assert "skipped: periods" in traces[-1].detail
    # An id that names no section of this input is ignored.
    view, _traces = run_view(FakeWriter(lambda _p: GOOD), FakeJudge(skipped=("d9_factors",)))
    assert view is not None


@pytest.mark.parametrize("birth", D9_BIRTHS)
def test_a_marriage_answer_with_d9_factors_gives_the_view_a_d9_section(
    birth: dict[str, Any],
) -> None:
    """Fix 3 for D9: the view's models read the answer's D9 factors in reference form (no chart
    value), the input lists a d9_factors section, and each D9 value the app renders is the
    answer's own."""
    from astro_view_gate import chart_values

    writer, traces = FakeWriter(), []
    test_client = client(view_writer(writer, traces=traces))
    (answer,) = answers(test_client, D9_QUESTION, birth=birth)
    d9_section = next(
        s["text"] for s in answer["consultation_sections"] if s["kind"] == "d9_factors"
    )
    view = fetch(test_client, answer)
    assert view is not None
    (request,) = writer.requests
    payload = json.loads(request.user_payload_json)["INPUT"]
    assert [p["part"] for p in payload["answer_shown_above"]] == ["d9_factors"]
    sections = {s["section"]: s["refs"] for s in payload["sections_to_cover"]}
    assert "chart_factors" in sections and "d9_factors" in sections
    assert "fact:d9_lagna_sign" in sections["d9_factors"]
    # No chart value in what the models read.
    assert chart_values(request.user_payload_json) == ([], [])
    view_input_ = traces[-1].view_input
    assert view_input_.values_in(json.dumps(payload, ensure_ascii=False)) == ()
    # Each D9 value the app renders is stated in the answer's own D9 section.
    for reference in view_input_.references:
        if reference.id in sections["d9_factors"]:
            for piece in reference.text.split(", "):
                # "the Sun" in the view (the panel's style), "Sun" in the D9 section.
                piece = re.sub(r"^the (Sun|Moon)$", r"\1", piece)
                assert piece in d9_section, (reference.id, piece)
    # The view uses a D9 reference (the stand-in writer cites the first ones).
    cites = {cite for paragraph in view["paragraphs"] for cite in paragraph["cites"]}
    assert cites & set(sections["d9_factors"])
    # A draft without any D9 reference is rejected by the checks.
    draft = fake_draft(payload)
    for ref in sections["d9_factors"]:
        draft[0] = draft[0].replace(f" Here is {{{ref}}}.", "")
    found = view_problems(draft, view_input_, GLOSSARY)[0]
    assert ("section_not_referenced", "d9_factors") in [(p.reason, p.detail) for p in found]


def test_answers_without_d9_factors_get_no_d9_section() -> None:
    writer = FakeWriter()
    test_client = client(view_writer(writer))
    for question in (QUESTIONS["career"], QUESTIONS["wealth"]):
        answers(test_client, question)
    for request in writer.requests:
        payload = json.loads(request.user_payload_json)["INPUT"]
        assert payload["answer_shown_above"] == []
        assert "d9_factors" not in [s["section"] for s in payload["sections_to_cover"]]


def test_each_part_of_a_combined_question_gets_its_own_view_and_sections() -> None:
    """A combined question is answered part by part; each part's answer gets its own view,
    whose sections are that part's own."""
    writer = FakeWriter()
    test_client = client(view_writer(writer))
    parts = answers(test_client, "What about career and wealth?")
    with_tickets = [answer for answer in parts if "astro_view_ticket" in answer]
    assert len(with_tickets) == len(parts) == 2
    for answer in with_tickets:
        assert fetch(test_client, answer) is not None
    areas = [json.loads(r.user_payload_json)["INPUT"]["area"] for r in writer.requests]
    assert sorted(areas) == ["career", "wealth"]
    for request in writer.requests:
        payload = json.loads(request.user_payload_json)["INPUT"]
        assert "chart_factors" in [s["section"] for s in payload["sections_to_cover"]]


# --- the judge, rewrites, failures ------------------------------------------------------------


def run_view(writer: Any, judge: Any, **options: Any) -> tuple[Any, list[AstroViewTrace]]:
    traces: list[AstroViewTrace] = []
    result = view_writer(writer, judge, traces=traces, **options).view(view_input())
    return result, traces


def test_the_judge_accepting_every_sentence_builds_the_view() -> None:
    view, traces = run_view(FakeWriter(lambda _p: GOOD), FakeJudge())
    assert view is not None and traces[-1].outcome == "accepted"
    assert [p.cites for p in view.paragraphs][0] == (
        "name:house11",
        "fact:lagna_sign",
        "name:lord11",
        "fact:lord11_place",
    )
    judged = json.loads(traces[-1].responses[-1].output_json)["sentences"]
    assert len(judged) == len(traces[-1].sentences)
    # The judge read the draft in reference form, never a value.
    judge_request = traces[-1].responses
    assert judge_request and "{fact:lord11_place}" in " ".join(traces[-1].sentences)
    assert "Aquarius" not in " ".join(traces[-1].sentences)


@pytest.mark.parametrize(
    ("judge", "reason"),
    [
        (FakeJudge(unsupported=2), "claim_not_in_input"),
        (FakeJudge(drop_last=True), "judge_incomplete"),
    ],
)
def test_a_judge_rejection_drops_the_whole_view(judge: FakeJudge, reason: str) -> None:
    usage = ExplainerUsage()
    view, traces = run_view(FakeWriter(lambda _p: GOOD), judge, usage=usage)
    assert view is None
    assert (traces[-1].outcome, traces[-1].stage, traces[-1].reason) == (
        "rejected",
        "judge",
        reason,
    )
    assert usage.snapshot()["rejection_reasons"] == {f"judge:{reason}": 1}


def test_a_failed_draft_is_rewritten_with_every_problem_listed() -> None:
    bad = [
        "Your chart has two houses here and Jupiter is more settled in the reading above.",
        *GOOD[1:],
    ]
    writer = FakeWriter(lambda _p: bad, lambda _p: GOOD)
    usage = ExplainerUsage()
    view, traces = run_view(writer, FakeJudge(), usage=usage)
    assert view is not None
    assert traces[-1].draft_rejections == (("literal_number", "two"),)
    rewrite = json.loads(writer.requests[1].user_payload_json)
    problems = " | ".join(rewrite["PROBLEMS"])
    for words in ('"two"', '"Jupiter"', '"more"'):
        assert words in problems
    assert rewrite["YOUR_DRAFT"] == bad
    snapshot = usage.snapshot()
    assert (snapshot["writer_calls"], snapshot["rewrite_calls"], snapshot["judge_calls"]) == (
        1,
        1,
        1,
    )


def test_after_the_last_rewrite_a_failed_draft_drops_the_view() -> None:
    bad = ["Your chart has two houses here, as the panel above shows for this reading.", *GOOD[1:]]
    writer, judge = FakeWriter(lambda _p: bad), FakeJudge()
    view, traces = run_view(writer, judge)
    assert view is None and judge.requests == []
    assert len(writer.requests) == MAX_REWRITES + 1
    assert (traces[-1].stage, traces[-1].reason, traces[-1].detail) == (
        "checks",
        "literal_number",
        "two",
    )


def test_a_provider_failure_or_a_timeout_falls_back_silently_and_is_not_cached() -> None:
    cache = _Cache(8)
    usage = ExplainerUsage()
    failing = Failing()
    view, traces = run_view(failing, FakeJudge(), usage=usage, cache=cache)
    assert view is None and traces[-1].outcome == "provider_failed"
    view, traces = run_view(failing, FakeJudge(), usage=usage, cache=cache)
    assert failing.calls == 2  # not cached
    view, traces = run_view(Slow(), FakeJudge(), usage=usage, cache=cache, deadline=0.1)
    assert view is None and traces[-1].outcome == "timeout"
    snapshot = usage.snapshot()
    assert (snapshot["provider_failures"], snapshot["timeouts"]) == (2, 1)


def test_invalid_output_is_rewritten_then_rejected() -> None:
    class Junk(FakeWriter):
        def complete(self, request: CompositionProviderRequest) -> CompositionProviderResponse:
            self.requests.append(request)
            return CompositionProviderResponse(
                output_json='{"text": 1}', provider_id="fake", model_id="w"
            )

    writer = Junk()
    view, traces = run_view(writer, FakeJudge())
    assert view is None and traces[-1].reason == "invalid_output"
    assert len(writer.requests) == MAX_REWRITES + 1


def test_views_are_cached_by_input_and_a_rejection_is_not_paid_for_again() -> None:
    cache = _Cache(8)
    writer = FakeWriter(lambda _p: GOOD)
    usage = ExplainerUsage()
    first, _ = run_view(writer, FakeJudge(), cache=cache, usage=usage)
    second, traces = run_view(writer, FakeJudge(), cache=cache, usage=usage)
    assert first is not None and second is not None and second.cached is True
    assert traces[-1].outcome == "cache_hit" and len(writer.requests) == 1
    # The cache holds the draft in reference form and renders each answer's own values: a
    # chart whose model input is the same (another Lagna, another placement) costs no call.
    other = view_writer(writer, FakeJudge(), cache=cache, usage=usage).view(
        view_input(lagna="Leo", place="Taurus, your 12th house")
    )
    assert other is not None and other.cached and len(writer.requests) == 1
    assert "Leo" in other.paragraphs[0].text and "Gemini" not in other.paragraphs[0].text
    assert "Taurus, your 12th house" in other.paragraphs[0].text
    judge = FakeJudge(unsupported=1)
    rejected = view_writer(FakeWriter(lambda _p: GOOD), judge, cache=_Cache(8), usage=usage)
    assert rejected.view(view_input(provisional=True)) is None
    assert rejected.view(view_input(provisional=True)) is None
    assert len(judge.requests) == 1
    assert usage.snapshot()["cache_hits"] == 3


def test_rejections_are_logged_by_reason_only(caplog: pytest.LogCaptureFixture) -> None:
    with caplog.at_level(logging.INFO):
        run_view(FakeWriter(lambda _p: GOOD), FakeJudge(unsupported=1))
        run_view(FakeWriter(lambda _p: GOOD), FakeJudge())
    assert "astro_view_rejected reason=judge:claim_not_in_input" in caplog.text
    assert "astro_view_accepted paragraphs=4" in caplog.text
    for text in (STATEMENT, PARAPHRASE, "Gemini", "Aquarius", "walk you through"):
        assert text not in caplog.text


# --- usage, cap, cost -------------------------------------------------------------------------


def test_the_daily_cap_counts_writer_rewrite_and_judge_calls() -> None:
    assert view_writer(usage=ExplainerUsage(daily_call_cap=0)).view(view_input()) is None
    usage = ExplainerUsage(daily_call_cap=4)
    writer = FakeWriter(lambda _p: GOOD)
    assert view_writer(writer, usage=usage).view(view_input()) is not None
    assert usage.capped()  # 2 calls used: no room for another view's 4
    assert view_writer(writer, usage=usage).view(view_input(provisional=True)) is None
    snapshot = usage.snapshot()
    assert (snapshot["model_calls"], snapshot["skipped_at_cap"]) == (2, 1)


def test_cost_uses_each_calls_model_and_the_cache_tokens() -> None:
    assert cost_usd("claude-sonnet-5-5", 1_000_000, 0) == pytest.approx(2.0)
    assert cost_usd("claude-sonnet-5-5", 0, 1_000_000) == pytest.approx(10.0)
    assert cost_usd("claude-sonnet-5-5", 0, 0, 1_000_000, 0) == pytest.approx(2.5)
    assert cost_usd("claude-sonnet-5-5", 0, 0, 0, 1_000_000) == pytest.approx(0.1)
    assert cost_usd("claude-haiku-5-5", 3_000, 400) == pytest.approx(0.0005)
    assert cost_usd("unknown", 1, 1) is None
    usage = ExplainerUsage()
    view_writer(FakeWriter(lambda _p: GOOD), usage=usage).view(view_input())
    snapshot = usage.snapshot()
    # writer 1000/300, judge 1200/100 at Sonnet 5.5 list price
    assert snapshot["estimated_cost_usd"] == pytest.approx((2200 * 2 + 400 * 10) / 1_000_000)
    assert snapshot["acceptance_rate"] == 1.0
    assert set(snapshot["latency_ms"]) == {"writer", "judge", "view"}  # type: ignore[arg-type]


def test_one_line_per_day_and_at_shutdown_without_user_data(
    caplog: pytest.LogCaptureFixture,
) -> None:
    now = [datetime(2026, 12, 5, 23, 59, tzinfo=UTC)]
    usage = ExplainerUsage(clock=lambda: now[0])
    view_writer(FakeWriter(lambda _p: GOOD), usage=usage).view(view_input())
    with caplog.at_level(logging.INFO):
        now[0] += timedelta(minutes=2)
        usage.record_cache_hit()
        usage.flush("shutdown")
    lines = [
        r.getMessage() for r in caplog.records if r.getMessage().startswith("astro_view_daily")
    ]
    assert len(lines) == 2
    assert (
        "date=2026-12-05 views_attempted=1 accepted=1" in lines[0] and "reason=day_end" in lines[0]
    )
    assert "reason=shutdown" in lines[1]
    assert "Gemini" not in caplog.text


# --- health -----------------------------------------------------------------------------------


def test_health_is_hidden_without_the_token() -> None:
    test_client = client(view_writer())
    assert test_client.get("/health/explainer").status_code == 404
    assert (
        test_client.get("/health/explainer", headers={PREVIEW_HEADER: "x" * 40}).status_code == 404
    )


def test_health_shows_the_views_mode_models_counts_latency_and_cost() -> None:
    settings = {"explainer_provider": "anthropic", "explainer_api_key": SecretStr("sk-test")}
    test_client = client(None, **settings)
    app_view = test_client.app.state.astro_view  # type: ignore[attr-defined]
    app_view._writer, app_view._judge = FakeWriter(), FakeJudge()
    app_view._cache = None
    (answer,) = answers(test_client, QUESTIONS["career"])
    assert fetch(test_client, answer) is not None
    health = test_client.get("/health/explainer", headers={PREVIEW_HEADER: TOKEN}).json()
    assert health["mode"] == "preview" and health["astro_view_enabled"] is False
    assert (health["provider"], health["writer_model"], health["judge_model"]) == (
        "anthropic",
        "claude-sonnet-5-5",
        "claude-sonnet-5-5",
    )
    assert health["views_attempted"] == health["views_accepted"] == 1
    assert (health["writer_calls"], health["judge_calls"], health["rewrite_calls"]) == (1, 1, 0)
    assert health["acceptance_rate"] == 1.0
    assert health["latency_ms"]["view"]["n"] == 1
    assert health["estimated_cost_usd"] > 0 and health["cost_per_attempted_view_usd"] > 0
    # NEXT-MATCHING-01: the seven timing readings' plain words are approved too (corpus v6).
    assert health["panel_mode"] == "preview" and health["paraphrases_approved"] == 47
    assert "sk-test" not in json.dumps(health)
    on = client(None, plain_words_enabled=True, astro_view_enabled=True, **settings)
    assert on.get("/health/explainer", headers={PREVIEW_HEADER: TOKEN}).json()["mode"] == "on"
    off = client(None, explainer_provider="anthropic")
    assert off.get("/health/explainer", headers={PREVIEW_HEADER: TOKEN}).json()["mode"] == "off"
    capped = client(None, explainer_daily_call_cap=0, **settings)
    assert (
        capped.get("/health/explainer", headers={PREVIEW_HEADER: TOKEN}).json()["mode"] == "capped"
    )


# --- the answer never waits (owner decision, 2026-12-05) ---------------------------------------


class Blocked(FakeWriter):
    """A writer that waits until the test lets it go."""

    def __init__(self) -> None:
        super().__init__()
        self.go = threading.Event()
        self.called = threading.Event()

    def complete(self, request: CompositionProviderRequest) -> CompositionProviderResponse:
        self.called.set()
        assert self.go.wait(5)
        return super().complete(request)


def test_the_answer_and_the_panel_never_wait_for_the_view() -> None:
    writer = Blocked()
    test_client = client(view_writer(writer, FakeJudge()))
    (answer,) = answers(test_client, QUESTIONS["career"])
    # The answer is back with its panel and a ticket while the writer is still working.
    assert answer["plain_words"]["model_id"] == "none"
    assert re.fullmatch(r"[A-Za-z0-9_-]{32}", answer["astro_view_ticket"])
    assert writer.called.wait(5) and not writer.go.is_set()
    writer.go.set()
    view = fetch(test_client, answer)
    assert view is not None and view["paragraphs"]


def test_a_ticket_is_single_use_and_unknown_tickets_get_nothing() -> None:
    test_client = client(view_writer())
    (answer,) = answers(test_client, QUESTIONS["wealth"])
    assert fetch(test_client, answer) is not None
    assert fetch(test_client, answer) is None  # used
    for ticket in ("a" * 32, "short", "x" * 64):
        assert fetch(test_client, {"astro_view_ticket": ticket}) is None
    too_long = test_client.post(
        "/api/v1/astro-view", json={"ticket": "x" * 65}, headers={PREVIEW_HEADER: TOKEN}
    )
    assert too_long.status_code == 422


def test_a_rejected_or_capped_view_gets_no_ticket_and_a_rejection_fetches_nothing() -> None:
    cache = _Cache(8)
    judge = FakeJudge(unsupported=1)
    test_client = client(view_writer(FakeWriter(), judge, cache=cache))
    (first,) = answers(test_client, QUESTIONS["wealth"])
    assert fetch(test_client, first) is None  # the judge rejected it: quietly nothing
    (again,) = answers(test_client, QUESTIONS["wealth"])
    assert "astro_view_ticket" not in again and len(judge.requests) == 1  # cached rejection
    capped = client(view_writer(usage=ExplainerUsage(daily_call_cap=0)))
    (answer,) = answers(capped, QUESTIONS["wealth"])
    assert "astro_view_ticket" not in answer and "plain_words" in answer


def test_tickets_expire_and_are_bounded() -> None:
    from astrologer.composition.astro_view import PendingView, _Tickets

    expired = _Tickets(ttl_seconds=0.0)
    ticket = expired.issue(PendingView())
    time.sleep(0.01)
    assert expired.take(ticket) is None
    bounded = _Tickets(size=2)
    tickets = [bounded.issue(PendingView()) for _ in range(3)]
    assert len(bounded) == 2 and bounded.take(tickets[0]) is None
    assert bounded.take(tickets[2]) is not None


def test_a_view_past_its_deadline_is_dropped_quietly() -> None:
    writer = Blocked()
    usage = ExplainerUsage()
    test_client = client(view_writer(writer, FakeJudge(), deadline=0.2, usage=usage))
    (answer,) = answers(test_client, QUESTIONS["career"])
    assert fetch(test_client, answer) is None  # waited until the deadline, then nothing
    writer.go.set()
    deadline = time.monotonic() + 5
    while usage.snapshot()["timeouts"] == 0 and time.monotonic() < deadline:
        time.sleep(0.02)
    assert usage.snapshot()["timeouts"] == 1


def test_cors_allows_only_the_preview_header() -> None:
    test_client = client(None, cors_allowed_origins=["https://web.example"])
    response = test_client.options(
        "/api/v1/consultation",
        headers={
            "Origin": "https://web.example",
            "Access-Control-Request-Method": "POST",
            "Access-Control-Request-Headers": "content-type,x-jyotai-preview",
        },
    )
    assert response.status_code == 200
    assert (
        "x-jyotai-preview-explainer"
        not in response.headers.get("access-control-allow-headers", "").lower()
    )


# --- the Anthropic transport ------------------------------------------------------------------


class _Block:
    type = "text"

    def __init__(self, text: str) -> None:
        self.text = text


class _Usage:
    input_tokens = 3100
    output_tokens = 410
    cache_creation_input_tokens = 0
    cache_read_input_tokens = 2900


class _Message:
    def __init__(self, text: str = '{"paragraphs": []}', stop_reason: str = "end_turn") -> None:
        self.content = [_Block(text)]
        self.stop_reason = stop_reason
        self.model = "claude-sonnet-5-5"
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


REQUEST = CompositionProviderRequest(
    system_instructions="explain", user_payload_json="{}", output_json_schema={"type": "object"}
)


def test_the_transport_caches_the_instructions_and_turns_thinking_off_for_sonnet() -> None:
    fake = _Client(_Message())
    transport = AnthropicMessagesTransport(
        api_key=SecretStr("sk-test-not-a-key"),
        timeout_seconds=30,
        cache_system=True,
        client=fake,  # type: ignore[arg-type]
    )
    response = transport.complete(REQUEST)
    (call,) = fake.calls
    assert call["model"] == "claude-sonnet-5-5"
    assert call["system"] == [
        {"type": "text", "text": "explain", "cache_control": {"type": "ephemeral"}}
    ]
    assert call["thinking"] == {"type": "between_tools"}
    assert call["output_config"] == {
        "effort": "low",
        "format": {"type": "json_schema", "schema": {"type": "object"}},
    }
    assert (response.cache_read_input_tokens, response.cache_creation_input_tokens) == (2900, 0)
    assert thinking_off("claude-haiku-5-5") == {"type": "disabled"}
    thinking = AnthropicMessagesTransport(
        api_key=SecretStr("sk-test"),
        timeout_seconds=30,
        thinking=True,
        client=_Client(_Message()),  # type: ignore[arg-type]
    )
    thinking.complete(REQUEST)
    assert thinking._client.calls[0]["thinking"] == {"type": "adaptive"}  # type: ignore[attr-defined]


_HTTP_REQUEST = httpx2.Request("POST", "https://api.anthropic.invalid/v1/messages")


def test_transport_errors_carry_a_category_only() -> None:
    import anthropic

    error = anthropic.APIStatusError(
        "credit too low: echo of sk-test-not-a-key",
        response=httpx2.Response(400, request=_HTTP_REQUEST),
        body=None,
    )
    transport = AnthropicMessagesTransport(
        api_key=SecretStr("sk-test-not-a-key"),
        timeout_seconds=30,
        client=_Client(error),  # type: ignore[arg-type]
    )
    with pytest.raises(LanguageModelTransportError) as raised:
        transport.complete(REQUEST)
    assert (raised.value.category, raised.value.http_status_code) == ("provider_http", 400)
    assert "sk-test" not in str(raised.value) and "credit" not in str(raised.value)


def test_the_web_section_carries_the_briefed_heading_and_label() -> None:
    web = (
        Path(__file__).resolve().parents[3] / "apps/web/src/components/AstrologersView.tsx"
    ).read_text()
    assert f'"{ASTRO_VIEW_HEADING}"' in web
    assert f'"{ASTRO_VIEW_LABEL}"' in web
    assert ASTRO_VIEW_LABEL == (
        "Written by AI from the evidence above; the evidence is the source of truth."
    )
