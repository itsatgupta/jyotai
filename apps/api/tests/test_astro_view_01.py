"""NEXT-ASTRO-VIEW-01: the Astrologer's view (writer, deterministic checks, judge), its switches,
input, usage and health, with fake transports (no model).  The real-model gate is
``tests/astro_view_gate.py``."""

import json
import logging
import threading
import time
from collections.abc import Callable
from datetime import UTC, datetime, timedelta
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
from astrologer.application.consultation import ConsultationStore
from astrologer.common.config import Settings
from astrologer.composition.anthropic_messages import (
    AnthropicMessagesTransport,
    cost_usd,
    thinking_off,
)
from astrologer.composition.astro_view import (
    ASTRO_VIEW_HEADING,
    ASTRO_VIEW_LABEL,
    MAX_REWRITES,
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
    writer_instructions,
)
from astrologer.composition.children_guard import CHILD_HELD_NOTICE, SOURCE_HELD_NOTICE
from astrologer.composition.explainer_usage import ExplainerUsage
from astrologer.composition.models import (
    CompositionProviderRequest,
    CompositionProviderResponse,
)
from astrologer.composition.openai_compatible import LanguageModelTransportError
from astrologer.knowledge.glossary import active_glossary
from astrologer.knowledge.provisional import HELD_STATEMENT
from astrologer.main import create_app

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
    """A draft that passes every check: references and plain connecting words."""
    refs = [item["ref"] for item in payload["INPUT"]["references"]]
    facts = [ref for ref in refs if ref.startswith("{fact:")][:3]
    return [
        "Let me walk you through how this answer was read from your chart. "
        + " ".join(f"Here, {ref}." for ref in facts),
        "The answer above quotes its rules exactly as recorded, and the panel above explains "
        "them in plain words.",
        "The Dasha dates shown are calculated periods, not dates of events, and no reviewed "
        "method for comparing or ranking periods has been approved.",
    ]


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

    def __init__(self, unsupported: int | None = None, drop_last: bool = False) -> None:
        self.unsupported = unsupported
        self.drop_last = drop_last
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
            output_json=json.dumps({"sentences": verdicts}),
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


def client(view: AstroViewWriter | None = None, **values: Any) -> TestClient:
    analyze_api.consultation_store = ConsultationStore()
    values.setdefault("explainer_preview_token", SecretStr(TOKEN))
    app = create_app(Settings(_env_file=None, llm_enabled=False, **values))  # type: ignore[call-arg]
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
) -> list[dict[str, Any]]:
    body = {
        "birth_input": BIRTH,
        "question": question,
        "as_of": "2026-12-05T00:00:00+00:00",
        "include_provisional": provisional,
    }
    sent = {**({PREVIEW_HEADER: TOKEN} if token else {}), **(headers or {})}
    response = test_client.post("/api/v1/consultation", json=body, headers=sent)
    assert response.status_code == 200, response.text
    result: list[dict[str, Any]] = response.json()["analysis"]["answers"]
    return result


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
            assert "plain_words" not in answer and "astrologers_view" not in answer
    assert writer.requests == [] and judge.requests == []


def test_the_token_gets_the_panel_and_the_view_in_every_domain() -> None:
    writer, judge = FakeWriter(), FakeJudge()
    test_client = client(view_writer(writer, judge))
    for domain, question in QUESTIONS.items():
        (answer,) = answers(test_client, question)
        assert answer["plain_words"]["model_id"] == "none", domain
        view = answer["astrologers_view"]
        assert view["view_version"] == "astro-view-v1"
        assert (view["writer_model"], view["judge_model"]) == ("claude-sonnet-5-5",) * 2
        assert view["writer_prompt_version"] == "astro-view-writer-v1"
        assert view["judge_prompt_version"] == "astro-view-judge-v1"
        assert view["checks_version"] == "astro-view-checks-v1"
        assert 3 <= len(view["paragraphs"]) <= 6
        assert "{" not in " ".join(p["text"] for p in view["paragraphs"])
    assert len(writer.requests) == len(judge.requests) == len(QUESTIONS)


def test_the_flags_open_the_view_for_everyone_who_gets_the_panel(
    caplog: pytest.LogCaptureFixture,
) -> None:
    writer = FakeWriter()
    test_client = client(view_writer(writer), plain_words_enabled=True, astro_view_enabled=True)
    (answer,) = answers(test_client, QUESTIONS["wealth"], token=False)
    assert "astrologers_view" in answer
    with caplog.at_level(logging.WARNING):
        test_client = client(view_writer(FakeWriter()), astro_view_enabled=True)
    assert "astro_view_enabled_without_panel view=preview_only" in caplog.text
    (answer,) = answers(test_client, QUESTIONS["wealth"], token=False)
    assert "plain_words" not in answer and "astrologers_view" not in answer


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
    assert "plain_words" not in answer and "astrologers_view" not in answer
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


def test_the_input_holds_the_panel_rules_plain_words_and_references() -> None:
    writer = FakeWriter()
    (answer,) = answers(client(view_writer(writer)), QUESTIONS["wealth"])
    payload = json.loads(writer.requests[0].user_payload_json)["INPUT"]
    assert payload["area"] == "wealth"
    assert payload["provisional_items_included"] is False
    panel_texts = [p["text"] for p in answer["plain_words"]["paragraphs"]]
    assert [p["text"] for p in payload["panel_shown_above"]] == panel_texts
    (rule,) = payload["rules_shown_in_the_answer"]
    assert rule["statement"] == answer["evidence"][0]["reviewed_statement"]
    assert rule["owner_approved_plain_words"].startswith("The text says that when the lord")
    refs = {item["ref"]: item for item in payload["references"]}
    assert refs["{fact:area_houses}"]["renders"] == (
        "JyotAI reads wealth from your 2nd and 11th houses and their lords"
    )
    assert refs["{fact:lord11_in}"]["reads_as"] == "clause"
    assert refs["{period:running_md}"]["renders"].startswith("the Mercury Mahadasha (")
    assert refs["{name:answer_date}"]["renders"] == "5 Dec 2026"
    assert refs["{name:house11}"]["renders"] == "the 11th house"
    assert refs["{name:lord2}"]["renders"] == "the 2nd lord"
    assert refs["{name:moon}"]["renders"] == "the Moon"
    assert refs["{rule:r1}"]["reads_as"] == "sentence"
    # The glossary is in the fixed instructions, not in the input.
    assert "GLOSSARY" in writer.requests[0].system_instructions
    assert "glossary" not in payload


def test_provisional_items_only_with_the_toggle() -> None:
    writer = FakeWriter()
    test_client = client(view_writer(writer))
    # On this synthetic chart the Children answer shows a provisional rule (toggle on).
    (off,) = answers(test_client, QUESTIONS["children"])
    (on,) = answers(test_client, QUESTIONS["children"], provisional=True)
    payload_off, payload_on = (json.loads(r.user_payload_json)["INPUT"] for r in writer.requests)
    assert not [
        r for r in payload_off["rules_shown_in_the_answer"] if r["kind"] == "provisional item"
    ]
    assert [r for r in payload_on["rules_shown_in_the_answer"] if r["kind"] == "provisional item"]
    assert on["astrologers_view"]["mentions_provisional"] is True
    assert off["astrologers_view"]["mentions_provisional"] is False


def test_the_view_never_changes_the_answer() -> None:
    (with_view,) = answers(client(view_writer()), QUESTIONS["career"])
    (panel_only,) = answers(client(None), QUESTIONS["career"])
    assert "astrologers_view" not in panel_only
    assert {k: v for k, v in with_view.items() if k != "astrologers_view"} == panel_only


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
        assert "astrologers_view" not in answer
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


def view_input(provisional: bool = False, domain: str = "wealth") -> AstroViewInput:
    return AstroViewInput(
        domain=domain,
        area=domain,
        include_provisional=provisional,
        panel=(
            ViewPanelParagraph(
                topic="derivation",
                text="Your 11th house is Aries. Aries is ruled by Mars, so Mars is your 11th lord.",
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
                id="fact:lord11_in",
                kind="fact",
                form="clause",
                text="your 11th lord is in Aquarius, your 9th house",
            ),
            ViewReference(id="fact:lagna", kind="fact", form="clause", text="your Lagna is Gemini"),
            ViewReference(
                id="name:house11", kind="name", form="noun phrase", text="the 11th house"
            ),
            ViewReference(id="name:mars", kind="name", form="noun phrase", text="Mars"),
            ViewReference(
                id="period:p1",
                kind="period",
                form="noun phrase",
                text="the Venus Antardasha (5 Sep 2027 to 6 Jul 2030)",
            ),
            ViewReference(id="rule:r1", kind="rule", form="sentence", text=STATEMENT),
        ),
        timing_note="This answer reads your birth chart, not a period of time, so it gives no "
        "date. No reviewed timing rule exists for wealth yet.",
    )


GOOD = [
    "Let me walk you through how this answer was read from your chart, step by step. "
    "Here, {fact:lagna}, and {fact:lord11_in}.",
    "{rule:r1} In the owner-approved plain words, this is context only for the reading above.",
    "This answer reads your birth chart, not a period of time, so it gives no date for an event.",
]


def check(paragraphs: list[str], **options: Any) -> CheckedView | CheckRejection:
    return check_view(paragraphs, view_input(**options), GLOSSARY)


def test_a_faithful_draft_passes_and_renders_every_reference() -> None:
    result = check(GOOD)
    assert isinstance(result, CheckedView)
    assert result.paragraphs[0].endswith(
        "Here, your Lagna is Gemini, and your 11th lord is in Aquarius, your 9th house."
    )
    assert result.paragraphs[1].startswith(STATEMENT + " In the owner-approved")
    assert result.cites[0] == ("fact:lagna", "fact:lord11_in")


def test_render_capitalises_at_a_sentence_start_and_drops_a_doubled_full_stop() -> None:
    refs = view_input().by_id()
    text, pieces = render("{fact:lagna}. {rule:r1}. Then {name:mars} rules it.", refs)
    assert text.startswith("Your Lagna is Gemini. With the D1")
    assert "certainty.. " not in text and text.endswith("Then Mars rules it.")
    assert pieces[0] == "Your Lagna is Gemini"
    assert split_sentences([text])[0] == "Your Lagna is Gemini."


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
        "The D1 is the birth chart itself, and the D9 is shown as calculated facts only.",
        *GOOD[1:],
    ]
    assert isinstance(check(draft), CheckedView)


def test_approved_wording_of_eight_words_or_more_keeps_its_own_words() -> None:
    copied = (
        "Put simply, when the lord of the eleventh house sits in the ninth or tenth house, the "
        "passage links this placement with wealth."
    )
    assert isinstance(check([GOOD[0], copied, GOOD[2]]), CheckedView)
    short = "Put simply, the lord of the eleventh house sits there for the reading in your chart."
    assert check([GOOD[0], short, GOOD[2]]) == CheckRejection(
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


def test_the_instructions_are_fixed_text_with_the_glossary() -> None:
    writer, judge = writer_instructions(GLOSSARY), judge_instructions(GLOSSARY)
    for text in (writer, judge):
        assert all(entry.text in text for entry in GLOSSARY.entries)
    assert "Facts by reference (strict)" in writer and "{name:house10}" in writer
    assert "When unsure, mark the sentence unsupported" in judge.replace(
        "when unsure", "When unsure"
    )


# --- the judge, rewrites, failures ------------------------------------------------------------


def run_view(writer: Any, judge: Any, **options: Any) -> tuple[Any, list[AstroViewTrace]]:
    traces: list[AstroViewTrace] = []
    result = view_writer(writer, judge, traces=traces, **options).view(view_input())
    return result, traces


def test_the_judge_accepting_every_sentence_builds_the_view() -> None:
    view, traces = run_view(FakeWriter(lambda _p: GOOD), FakeJudge())
    assert view is not None and traces[-1].outcome == "accepted"
    assert [p.cites for p in view.paragraphs][0] == ("fact:lagna", "fact:lord11_in")
    judged = json.loads(traces[-1].responses[-1].output_json)["sentences"]
    assert len(judged) == len(traces[-1].sentences)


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
    judge = FakeJudge(unsupported=1)
    rejected = view_writer(FakeWriter(lambda _p: GOOD), judge, cache=_Cache(8), usage=usage)
    assert rejected.view(view_input(provisional=True)) is None
    assert rejected.view(view_input(provisional=True)) is None
    assert len(judge.requests) == 1
    assert usage.snapshot()["cache_hits"] == 2


def test_rejections_are_logged_by_reason_only(caplog: pytest.LogCaptureFixture) -> None:
    with caplog.at_level(logging.INFO):
        run_view(FakeWriter(lambda _p: GOOD), FakeJudge(unsupported=1))
        run_view(FakeWriter(lambda _p: GOOD), FakeJudge())
    assert "astro_view_rejected reason=judge:claim_not_in_input" in caplog.text
    assert "astro_view_accepted paragraphs=3" in caplog.text
    for text in (STATEMENT, PARAPHRASE, "Gemini", "Lagna", "walk you through"):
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
    answers(test_client, QUESTIONS["career"])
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
    assert health["panel_mode"] == "preview" and health["paraphrases_approved"] == 40
    assert "sk-test" not in json.dumps(health)
    on = client(None, plain_words_enabled=True, astro_view_enabled=True, **settings)
    assert on.get("/health/explainer", headers={PREVIEW_HEADER: TOKEN}).json()["mode"] == "on"
    off = client(None, explainer_provider="anthropic")
    assert off.get("/health/explainer", headers={PREVIEW_HEADER: TOKEN}).json()["mode"] == "off"
    capped = client(None, explainer_daily_call_cap=0, **settings)
    assert (
        capped.get("/health/explainer", headers={PREVIEW_HEADER: TOKEN}).json()["mode"] == "capped"
    )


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
    from pathlib import Path

    web = (
        Path(__file__).resolve().parents[3] / "apps/web/src/components/AstrologersView.tsx"
    ).read_text()
    assert f'"{ASTRO_VIEW_HEADING}"' in web
    assert f'"{ASTRO_VIEW_LABEL}"' in web
    assert ASTRO_VIEW_LABEL == (
        "Written by AI from the evidence above; the evidence is the source of truth."
    )
