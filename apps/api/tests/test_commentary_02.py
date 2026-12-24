"""NEXT-COMMENTARY-02: the reviewer's general approval of the 35 commentaries and the owner's
decisions of 2026-12-06, with the stand-in writer only (no model; no API call).

* The reviewer (Pandit Shastri) gave **general approval** of all 35 commentaries for launch and
  reviews each in detail after launch: status ``REVIEWER_GENERAL_APPROVAL`` (not REVIEWED),
  labelled "Approved by Pandit Shastri (general approval); itemised review after launch"
  wherever a commentary is used.  It unlocks the commentaries for the view; it promotes no
  provisional rule, releases no held or paused verse and changes no guard.
* Owner decisions: (1) a commentary may stand in for its rule's plain words, the rule still
  named (``test_commentary_01.test_v7_checks_free_leads_placement_and_length``); (2) at most two
  commentaries per view, timing rule, natal rule, Dasha, synthesis, and 400 words in all; (3) a
  synthesis point never fires where that house's own natal rule is held or paused; (4) the label
  everywhere and the About page; (5) a provider failure (no credit) shows no view and no error,
  with at most one attempt per answer.

Synthetic births only."""

import json
import re
import sys
from collections import Counter
from datetime import date
from pathlib import Path
from typing import Any

import anthropic
import httpx2
import pytest
from before_v11 import commentary_v2
from pydantic import SecretStr, ValidationError

from astrologer.composition.anthropic_messages import AnthropicMessagesTransport
from astrologer.composition.astro_view import (
    CHECKS_VERSION_V8,
    INPUT_VERSION,
    INPUT_VERSION_V8,
    JUDGE_PROMPT_VERSION_V8,
    MAX_VIEW_WORDS_WITH_COMMENTARIES,
    WRITER_PROMPT_VERSION_V8,
    AstroViewTrace,
    view_words,
)
from astrologer.composition.models import GENERAL_APPROVAL_LABEL, REVIEWED_COMMENTARY_LABEL
from astrologer.knowledge.admit02_pack_v1 import WITHHELD_WORDING_RULE_IDS
from astrologer.knowledge.commentary import (
    MAX_COMMENTARIES_PER_VIEW,
    SELECTION_PRIORITY,
    CommentaryContext,
    CommentaryCorpus,
    CommentaryLibrary,
    CommentaryRecord,
    CommentaryReviewerGeneralApproval,
    active_commentary_corpus,
    held_or_paused_placements,
    record_problem,
    situation_catalogue,
)
from astrologer.knowledge.commentary_review import (
    apply_review,
    record_general_approval,
    render,
)
from astrologer.knowledge.models import ReviewStatus
from astrologer.knowledge.provisional_pack_v7 import ACTIVE_PROVISIONAL_CORPUS
from astrologer.main import create_app

sys.path.insert(0, str(Path(__file__).resolve().parent))

from test_astro_view_01 import (  # noqa: E402
    QUESTIONS,
    TOKEN,
    FakeJudge,
    FakeWriter,
    answers,
    client,
    fetch,
    view_writer,
)
from test_commentary_01 import RICH, _tick, draft_corpus  # noqa: E402

from astrologer.api.explainer import PREVIEW_HEADER  # noqa: E402

REPO = Path(__file__).resolve().parents[3]
CHANNEL = (
    "written confirmation of 2026-12-06, kept by the project owner (Atul); relayed to engineering "
    "in the NEXT-COMMENTARY-02 brief"
)
# Synthetic births where a synthesis condition holds but the lord sits where that house's own
# natal rule is held or paused (found by scanning synthetic births, 28.6 N 77.2 E, UTC).
HELD_OUT_BIRTHS = [
    {
        "birth_date": "1953-09-11",
        "birth_time": "15:00:00",
        "timezone": "UTC",
        "latitude": 28.6,
        "longitude": 77.2,
    },
    {
        "birth_date": "1968-09-11",
        "birth_time": "15:00:00",
        "timezone": "UTC",
        "latitude": 28.6,
        "longitude": 77.2,
    },
    {
        "birth_date": "1953-05-11",
        "birth_time": "09:00:00",
        "timezone": "UTC",
        "latitude": 28.6,
        "longitude": 77.2,
    },
]


# --- the general approval, as recorded ------------------------------------------------------------


@pytest.mark.usefixtures("before_v11_reviewed")
def test_the_shipped_corpus_carries_the_reviewers_general_approval_of_all_35() -> None:
    corpus = commentary_v2()
    assert corpus.release_id == "jyotish.commentary@v2"
    assert len(corpus.records) == 35
    assert Counter(r.status for r in corpus.records) == {"REVIEWER_GENERAL_APPROVAL": 35}
    for record in corpus.records:
        approval = record.general_approval
        assert approval is not None
        assert (approval.reviewer, approval.qualification) == ("Pandit Shastri", "Acharya")
        assert approval.approved_on == date(2026, 12, 6)
        assert approval.channel == CHANNEL
        assert "itemised review after launch" in approval.scope
        assert "does not promote any provisional rule" in approval.scope
        assert "does not release any held or paused verse" in approval.scope
        assert "does not change any guard" in approval.scope
        # Not an item-by-item approval: nothing is REVIEWED by it.
        assert record.reviewer_approval is None and record.owner_approval is None
        assert approval.review_record().status is ReviewStatus.PROVISIONAL
        assert record.unlocked and record.label == GENERAL_APPROVAL_LABEL
        # The texts are the drafts, unchanged, still passing every check.
        assert record_problem(record, situation_catalogue()) is None
    assert GENERAL_APPROVAL_LABEL == (
        "Approved by Pandit Shastri (general approval); itemised review after launch"
    )
    library = CommentaryLibrary()
    assert library.active and library.approved_count == 35
    assert create_app().state.commentary_library.approved_count == 35


@pytest.mark.usefixtures("before_v11_reviewed")
def test_the_recorder_reproduces_the_shipped_corpus_from_the_drafts() -> None:
    """The corpus before NEXT-V11-REVIEWED is what ``--general-approval`` writes from the drafts."""
    updated, outcome = record_general_approval(
        draft_corpus(), approved_on=date(2026, 12, 6), channel=CHANNEL
    )
    assert len(outcome.recorded) == 35 and outcome.refused == ()
    assert updated == commentary_v2()
    # A record that could not be shown anyway is refused and named, never approved.
    broken = draft_corpus()
    records = [r.model_dump() for r in broken.records]
    records[0]["binding_sha256"] = "0" * 64
    stale = CommentaryCorpus.model_validate({**broken.model_dump(), "records": records})
    again, outcome = record_general_approval(stale, approved_on=date(2026, 12, 6), channel=CHANNEL)
    assert outcome.refused == ((records[0]["commentary_id"], "stale_binding"),)
    assert again.records[0].status == "DRAFT"


def test_the_general_approval_is_a_human_decision_with_its_own_status() -> None:
    with pytest.raises(ValidationError):  # an AI agent or a pre-review is never the reviewer
        CommentaryReviewerGeneralApproval(
            approved_on=date(2026, 12, 6), channel="relayed by Claude"
        )
    with pytest.raises(ValidationError):
        CommentaryReviewerGeneralApproval(approved_on=date(2026, 12, 6), channel="the pre-review")
    record = draft_corpus().records[0]
    with pytest.raises(ValidationError):  # the status needs its record
        CommentaryRecord.model_validate(
            {**record.model_dump(), "status": "REVIEWER_GENERAL_APPROVAL"}
        )
    # The owner's approval alone still unlocks nothing.
    owner = CommentaryCorpus.model_validate(
        {
            **draft_corpus().model_dump(),
            "records": [
                {
                    **r.model_dump(),
                    "status": "OWNER_APPROVED",
                    "owner_approval": {"approved_on": "2026-12-06"},
                }
                for r in draft_corpus().records
            ],
        }
    )
    assert not CommentaryLibrary(corpus=owner).active


@pytest.mark.usefixtures("before_v11_reviewed")
def test_the_general_approval_promotes_no_rule_releases_no_held_verse_changes_no_guard() -> None:
    # No provisional rule is promoted: the provisional corpus is the one before, every rule in it
    # provisional, the eight Marriage 7th-lord rules still held.
    assert ACTIVE_PROVISIONAL_CORPUS.release_id == "jyotish.provisional@v7"
    held_marriage = sorted(
        rule.rule.condition.expected_value
        for rule in ACTIVE_PROVISIONAL_CORPUS.rules
        if rule.wording == "held"
        and rule.rule.condition.fact_id == "jyotish.d1.house_lord.7.placement_house"
    )
    assert held_marriage == [1, 2, 4, 6, 7, 8, 9, 10]
    # The paused and withheld Career wording stays paused and withheld.
    assert WITHHELD_WORDING_RULE_IDS == {
        "bphs.d1.house_lord.10.equals_7.v1",
        "bphs.d1.house_lord.10.equals_8.v1",
    }
    # No commentary exists for a held or paused natal placement.
    natal = {s.situation_id for s in situation_catalogue() if s.type == "natal_rule"}
    assert "career.natal.lord10_in_7" not in natal and "career.natal.lord10_in_8" not in natal
    assert {s for s in natal if s.startswith("marriage.")} == {"marriage.natal.lord7_in_12"}
    # The guards still apply in full: an edit in the itemised review that fails one is refused.
    corpus = commentary_v2()
    pack = _tick(
        render(corpus), "career.natal.lord10_in_4", "Edit", edit="It will rise. Surely. Soon."
    )
    updated, outcome = apply_review(
        pack, corpus, approved_by="reviewer", approved_on=date(2027, 1, 10), channel=CHANNEL
    )
    assert outcome.refused and outcome.refused[0][0] == "career.natal.lord10_in_4"
    assert updated == corpus


@pytest.mark.usefixtures("before_v11_reviewed")
def test_the_itemised_review_after_launch_moves_each_record_on() -> None:
    corpus = commentary_v2()
    pack = render(corpus)
    assert pack.count("- [ ] Approve\n- [ ] Edit\n- [ ] Reject") == 35  # all open
    pack = _tick(pack, "career.natal.lord10_in_4", "Approve", notes="verse 73 fits")
    pack = _tick(pack, "career.synthesis.lord10_debilitation_sign", "Reject")
    updated, outcome = apply_review(
        pack, corpus, approved_by="reviewer", approved_on=date(2027, 1, 10), channel=CHANNEL
    )
    assert outcome.approved == ("career.natal.lord10_in_4",)
    assert outcome.rejected == ("career.synthesis.lord10_debilitation_sign",)
    assert updated.version == "v3"
    records = {r.commentary_id: r for r in updated.records}
    approved = records["career.natal.lord10_in_4"]
    assert approved.status == "REVIEWER_APPROVED" and approved.label == REVIEWED_COMMENTARY_LABEL
    assert approved.general_approval is not None  # kept as history
    rejected = records["career.synthesis.lord10_debilitation_sign"]
    assert rejected.status == "REJECTED" and not rejected.unlocked
    assert CommentaryLibrary(corpus=updated).approved_count == 34
    # The owner cannot tick a generally approved record either way.
    owner_pack = _tick(render(corpus), "career.natal.lord10_in_5", "Approve")
    same, _ = apply_review(owner_pack, corpus, approved_by="owner", approved_on=date(2027, 1, 10))
    assert same == corpus


# --- owner decision 3: synthesis points never fire where the house's own rule is held ------------


def test_held_or_paused_placements_are_read_from_the_corpora() -> None:
    held = held_or_paused_placements()
    # v.72 मद paused, v.76 withheld; the 6th and 12th released again (NEXT-V121).
    assert held[10] == frozenset({7, 8})
    assert held[7] == frozenset({1, 2, 4, 6, 7, 8, 9, 10})  # the eight held Marriage rules
    lords = {s.situation_id: s.lord_of for s in situation_catalogue() if s.type == "synthesis"}
    assert lords == {
        "career.synthesis.lord10_rules_lagna": 10,
        "career.synthesis.lord10_own_sign": 10,
        "career.synthesis.lord10_exaltation_sign": 10,
        "career.synthesis.lord10_debilitation_sign": 10,
        "career.synthesis.lord10_in_kendra": 10,
        "career.synthesis.lord10_in_trikona": 10,
        "marriage.synthesis.lord7_own_sign": 7,
        "marriage.synthesis.lord7_exaltation_sign": 7,
        "marriage.synthesis.lord7_debilitation_sign": 7,
        "marriage.synthesis.lord7_in_kendra": 7,
        "marriage.synthesis.lord7_in_trikona": 7,
        "marriage.synthesis.venus_rules_7th": 7,
        # About Venus's own sign, not a house lord's placement (NEXT-PANEL-FIX-2: held out only
        # where Venus is also the 7th lord in a held placement, ``karaka_lord_of``).
        "marriage.synthesis.venus_own_sign": None,
        "marriage.synthesis.venus_exaltation_sign": None,
        "marriage.synthesis.venus_debilitation_sign": None,
        "marriage.synthesis.lord7_vargottama": 7,
    }
    assert {s.situation_id for s in situation_catalogue() if s.karaka_lord_of == 7} == {
        "marriage.dasha.mahadasha_of_venus",
        "marriage.dasha.antardasha_of_venus",
        "marriage.synthesis.venus_own_sign",
        "marriage.synthesis.venus_exaltation_sign",
        "marriage.synthesis.venus_debilitation_sign",
    }


def _everything_true(placement: int) -> dict[str, object]:
    """Facts under which every synthesis condition holds, with the 10th and 7th lords placed in
    ``placement`` (a test fixture: one planet rules the 1st, 7th and 10th)."""
    facts: dict[str, object] = {
        "jyotish.d1.house_lord.10.placement_house": placement,
        "jyotish.d1.house_lord.7.placement_house": placement,
        "jyotish.d9.planet.venus.sign": "taurus",
    }
    for house in range(1, 13):
        facts[f"jyotish.d1.house.{house}.lord"] = "venus"
        facts[f"jyotish.d1.house.{house}.kendra"] = True
        facts[f"jyotish.d1.house.{house}.trikona"] = True
        facts[f"jyotish.d1.house.{house}.sign"] = "taurus"
    for dignity in ("own_sign", "exaltation_sign", "debilitation_sign"):
        facts[f"jyotish.d1.planet.venus.{dignity}"] = True
    return facts


def test_no_synthesis_point_fires_where_its_houses_own_rule_is_held_or_paused() -> None:
    held = held_or_paused_placements()
    for situation in situation_catalogue():
        if situation.type != "synthesis":
            continue
        for placement in range(1, 13):
            context = CommentaryContext(domain=situation.domain, facts=_everything_true(placement))
            assert situation.condition.holds(context), situation.situation_id
            # NEXT-PANEL-FIX-2: a Venus dignity point too, where Venus (every lord here) is the
            # 7th lord in a held placement.
            house = situation.lord_of or situation.karaka_lord_of
            expected = house is None or placement not in held[house]
            assert situation.holds(context) is expected, (situation.situation_id, placement)
    # The placement unknown: never fires (UNKNOWN is not a match).
    kendra = next(s for s in situation_catalogue() if s.situation_id.endswith("lord10_in_kendra"))
    facts = _everything_true(4)
    del facts["jyotish.d1.house_lord.10.placement_house"]
    assert not kendra.holds(CommentaryContext(domain="career", facts=facts))
    # Consequence: every kendra of the 7th lord is held, so its kendra point never fires.
    marriage_kendra = next(
        s for s in situation_catalogue() if s.situation_id == "marriage.synthesis.lord7_in_kendra"
    )
    for placement in range(1, 13):
        facts = _everything_true(placement)
        for house in range(1, 13):
            facts[f"jyotish.d1.house.{house}.kendra"] = house in (1, 4, 7, 10)
        assert not marriage_kendra.holds(CommentaryContext(domain="marriage", facts=facts))


class _Spy(CommentaryLibrary):
    """The shipped library, recording what each answer's conditions read."""

    def __init__(self) -> None:
        super().__init__()
        self.contexts: list[CommentaryContext] = []

    def select(self, context: CommentaryContext, limit: int | None = 2) -> Any:
        self.contexts.append(context)
        return super().select(context, limit)


def test_synthetic_charts_with_a_held_or_paused_placement_get_no_synthesis_point_for_it() -> None:
    spy = _Spy()
    traces: list[AstroViewTrace] = []
    test_client = client(view_writer(FakeWriter(), FakeJudge(), traces=traces), commentary=spy)
    held_out_seen: Counter[str] = Counter()
    for birth in HELD_OUT_BIRTHS:
        for domain in ("career", "marriage"):
            for provisional in (False, True):
                (answer,) = answers(
                    test_client, QUESTIONS[domain], birth=birth, provisional=provisional
                )
                assert fetch(test_client, answer) is not None
    synthesis = [s for s in situation_catalogue() if s.type == "synthesis"]
    # A snapshot, read through the base class: the spy's own select records (and would grow the
    # list being read).
    for context in tuple(spy.contexts):
        chosen = {
            item.situation.situation_id
            for item in CommentaryLibrary.select(spy, context, limit=None)
        }
        for situation in synthesis:
            if situation.domain == context.domain and situation.condition.holds(context):
                if situation.held_out(context):
                    held_out_seen[situation.situation_id] += 1
                    assert situation.situation_id not in chosen
    # The charts exercise the rule for both areas (the paused Career kendra; Marriage dignity,
    # kendra, vargottama and Venus as the 7th lord).
    assert held_out_seen["career.synthesis.lord10_in_kendra"] > 0
    assert held_out_seen["marriage.synthesis.lord7_in_kendra"] > 0
    assert held_out_seen["marriage.synthesis.lord7_debilitation_sign"] > 0
    assert held_out_seen["marriage.synthesis.lord7_vargottama"] > 0
    assert held_out_seen["marriage.synthesis.venus_rules_7th"] > 0
    shown = {
        commentary.commentary_id for trace in traces for commentary in trace.view_input.commentaries
    }
    assert "career.synthesis.lord10_in_kendra" not in shown
    assert "marriage.synthesis.lord7_in_kendra" not in shown


# --- owner decisions 2 and 4: two at most, 400 words, the label everywhere -----------------------


@pytest.mark.usefixtures("before_v11_reviewed")
def test_the_shipped_corpus_runs_the_preview_view_at_v8_with_the_general_approval_label() -> None:
    writer, judge = FakeWriter(), FakeJudge()
    test_client = client(view_writer(writer, judge), commentary=CommentaryLibrary())
    (answer,) = answers(test_client, QUESTIONS["career"], birth=RICH)
    view = fetch(test_client, answer)
    assert view is not None
    # NEXT-PANEL-FIX-2: v8 (v7 with the readings under general approval labelled).
    assert (view["input_version"], view["writer_prompt_version"]) == (
        INPUT_VERSION_V8,
        WRITER_PROMPT_VERSION_V8,
    )
    assert (view["judge_prompt_version"], view["checks_version"]) == (
        JUDGE_PROMPT_VERSION_V8,
        CHECKS_VERSION_V8,
    )
    assert view["commentary_release"] == "jyotish.commentary@v2"
    ids = [shown["commentary_id"] for shown in view["commentaries"]]
    assert ids == ["career.timing.v87_lord10_in_4_md", "career.natal.lord10_in_4"]
    assert {shown["label"] for shown in view["commentaries"]} == {GENERAL_APPROVAL_LABEL}
    words = view_words([paragraph["text"] for paragraph in view["paragraphs"]])
    assert words <= MAX_VIEW_WORDS_WITH_COMMENTARIES == 400
    # The label is not sent to the models (they never see who approved what).
    for request in (*writer.requests, *judge.requests):
        assert GENERAL_APPROVAL_LABEL not in request.user_payload_json
        assert "Pandit Shastri" not in request.user_payload_json


@pytest.mark.usefixtures("before_v11_reviewed")
def test_every_career_and_marriage_view_has_at_most_two_commentaries_in_the_owners_order() -> None:
    from test_commentary_01 import BASELINE_BIRTHS

    traces: list[AstroViewTrace] = []
    test_client = client(
        view_writer(FakeWriter(), FakeJudge(), traces=traces), commentary=CommentaryLibrary()
    )
    views = []
    for birth in (*BASELINE_BIRTHS, RICH, *HELD_OUT_BIRTHS):
        for domain in ("career", "marriage"):
            for provisional in (False, True):
                (answer,) = answers(
                    test_client, QUESTIONS[domain], birth=birth, provisional=provisional
                )
                views.append(fetch(test_client, answer))
    assert all(view is not None for view in views), [t.reason for t in traces]
    rank = {kind: index for index, kind in enumerate(SELECTION_PRIORITY)}
    counted = 0
    for trace in traces:
        commentaries = trace.view_input.commentaries
        assert len(commentaries) <= MAX_COMMENTARIES_PER_VIEW == 2
        assert [rank[c.type] for c in commentaries] == sorted(rank[c.type] for c in commentaries)
        counted += len(commentaries)
    assert counted >= 8
    for view in views:
        assert view is not None
        words = view_words([paragraph["text"] for paragraph in view["paragraphs"]])
        assert words <= (400 if view.get("commentaries") else 300)
        for shown in view.get("commentaries", ()):
            assert shown["label"] == GENERAL_APPROVAL_LABEL


def test_the_label_is_the_same_wherever_a_commentary_is_used() -> None:
    web = REPO / "apps/web/src"
    component = (web / "components/AstrologersView.tsx").read_text()
    contracts = (web / "lib/contracts.ts").read_text()
    about = (web / "components/About.tsx").read_text()
    reading = (web / "components/Reading.tsx").read_text()
    for label, shown_by in (
        (GENERAL_APPROVAL_LABEL, component),
        (REVIEWED_COMMENTARY_LABEL, reading),
    ):
        assert f'"{label}"' in shown_by and f'"{label}"' in contracts
    # The About page explains the reviewed label; no item carries the other (NEXT-V125).
    assert "REVIEWED_COMMENTARY_LABEL" in about and "GENERAL_APPROVAL_LABEL" not in about
    assert "itemised review" in component
    # The review pack and the printable pack carry it.
    for pack in ("commentary-review.md", "sitting-2-pack.md"):
        assert REVIEWED_COMMENTARY_LABEL in (REPO / "docs/review" / pack).read_text()


@pytest.mark.usefixtures("before_v11_reviewed")
def test_the_health_page_reports_the_view_version_the_preview_runs() -> None:
    unlocked = client(view_writer(FakeWriter(), FakeJudge()), commentary=CommentaryLibrary())
    health = unlocked.get("/health/explainer", headers={PREVIEW_HEADER: TOKEN}).json()
    assert (health["input_version"], health["checks_version"]) == (
        INPUT_VERSION_V8,
        CHECKS_VERSION_V8,
    )
    assert health["commentaries_unlocked"] == 35
    assert health["commentary_release"] == "jyotish.commentary@v2"
    locked = client(view_writer(FakeWriter(), FakeJudge()))
    health = locked.get("/health/explainer", headers={PREVIEW_HEADER: TOKEN}).json()
    assert health["input_version"] == INPUT_VERSION and health["commentaries_unlocked"] == 0


# --- owner decision 5: a provider failure (no credit) -----------------------------------------


class _NoCredit:
    """An Anthropic SDK client whose every call fails as an account without credit does
    (HTTP 400); counts the calls."""

    def __init__(self) -> None:
        self.calls = 0
        self.messages = self

    def create(self, **_kwargs: Any) -> Any:
        self.calls += 1
        raise anthropic.APIStatusError(
            "Your credit balance is too low to access the Anthropic API.",
            response=httpx2.Response(
                400, request=httpx2.Request("POST", "https://api.anthropic.invalid/v1/messages")
            ),
            body=None,
        )


def test_without_credit_the_preview_shows_no_view_no_error_and_tries_once_per_answer(
    caplog: pytest.LogCaptureFixture,
) -> None:
    test_client = client(
        None,
        commentary=CommentaryLibrary(),
        explainer_provider="anthropic",
        explainer_api_key=SecretStr("sk-test-not-a-key"),
        # Any unexpected wait fails fast (the fake client fails at once; nothing reaches a
        # network).
        astro_view_timeout_seconds=5,
    )
    writer = test_client.app.state.astro_view  # type: ignore[attr-defined]
    # The app's own transports, as built for production: the SDK never retries.
    assert isinstance(writer._writer, AnthropicMessagesTransport)
    assert writer._writer._client.max_retries == 0 and writer._judge._client.max_retries == 0
    writer_client, judge_client = _NoCredit(), _NoCredit()
    writer._writer._client = writer_client
    writer._judge._client = judge_client
    shown = []
    for attempt, (domain, birth) in enumerate(
        [("career", RICH), ("career", RICH), ("marriage", RICH)], 1
    ):
        response = test_client.post(
            "/api/v1/consultation",
            json={
                "birth_input": birth,
                "question": QUESTIONS[domain],
                "as_of": "2026-12-05T00:00:00+00:00",
            },
            headers={PREVIEW_HEADER: TOKEN},
        )
        assert response.status_code == 200
        (answer,) = response.json()["analysis"]["answers"]
        # The answer and the deterministic panel arrive as always.
        assert answer["plain_words"]["model_id"] == "none"
        ticket = answer["astro_view_ticket"]
        for _ in range(2):  # the web fetches once; a second exchange changes nothing
            view = test_client.post(
                "/api/v1/astro-view", json={"ticket": ticket}, headers={PREVIEW_HEADER: TOKEN}
            )
            assert view.status_code == 200
            assert view.json() == {"status": "unavailable"}
            shown.append(view.json())
        # One writer call per answer, never a rewrite or a judge call after a provider error.
        assert writer_client.calls == attempt
        assert judge_client.calls == 0
    assert all(item == {"status": "unavailable"} for item in shown)
    health = test_client.get("/health/explainer", headers={PREVIEW_HEADER: TOKEN}).json()
    assert health["provider_failures"] == 3 and health["views_accepted"] == 0
    assert "astro_view_provider_failed stage=writer reason=provider_http:400" in caplog.text
    assert "credit" not in caplog.text and "sk-test" not in caplog.text
    assert not re.search(r"Traceback", caplog.text)


def test_the_example_view_is_not_written_without_commentaries() -> None:
    """With nothing unlocked the preview stays v5, exactly as before NEXT-COMMENTARY-01."""
    writer = FakeWriter()
    test_client = client(view_writer(writer, FakeJudge()))
    (answer,) = answers(test_client, QUESTIONS["career"], birth=RICH)
    view = fetch(test_client, answer)
    assert view is not None and view["input_version"] == INPUT_VERSION
    assert (
        "commentaries_for_this_chart"
        not in json.loads(writer.requests[0].user_payload_json)["INPUT"]
    )


# --- the printable pack for the post-launch sitting ---------------------------------------------


def test_the_sitting_2_pack_is_current_complete_and_a4() -> None:
    from astrologer.knowledge.career_timing_readings import (
        ACTIVE_CAREER_TIMING_READINGS,
        CAREER_TIMING_READINGS_V1,
        HOLD_REASONS,
    )
    from astrologer.knowledge.sitting2_pack import (
        FIRST_TIMING_QUESTIONS,
        TIMING_QUESTIONS,
        build_sections,
        to_html,
        to_markdown,
    )

    sections = build_sections()
    markdown = to_markdown(sections)
    assert (REPO / "docs/review/sitting-2-pack.md").read_text() == markdown, (
        "regenerate: python -m astrologer.knowledge.sitting2_pack --pdf"
    )
    corpus = active_commentary_corpus()
    # NEXT-TIMING-FIX, first ("Start here"): the four readings held on 2026-12-11, each with its
    # question first, the earlier pack's quote beside the verse as printed and the Hindi.
    # NEXT-PANEL-FIX: shown again since 2026-12-12 and still asked first, each with the wording
    # the app shows (v1's) and why it was held.
    assert sections[0].title.startswith("Start here. Four Career timing readings to check first")
    assert "2026-12-12" in sections[0].intro[0] and "show them again" in sections[0].intro[0]
    held = sections[0].items
    codes = ["P1", "P3", "P4", "P6"]
    assert [item.heading.split(".", 1)[0] for item in held] == codes
    assert [question.code for question in FIRST_TIMING_QUESTIONS] == codes
    readings = {r.code: r for r in ACTIVE_CAREER_TIMING_READINGS.readings}
    before = {r.code: r for r in CAREER_TIMING_READINGS_V1.readings}
    for item, question in zip(held, FIRST_TIMING_QUESTIONS, strict=True):
        reading = readings[question.code]
        assert item.fields[0].label == "The question" and item.fields[0].text.endswith("?")
        labels = {f.label: f.text for f in item.fields}
        assert labels["The earlier pack quoted"] == question.earlier_quote
        assert question.earlier_quote != item.quote == reading.justification.original_text
        assert labels["The edition's Hindi"] == question.hindi
        assert labels["Why it was held (2026-12-11)"] == HOLD_REASONS[question.code]
        assert item.shown == reading.statement == before[question.code].statement
        assert not item.proposed
        # NEXT-V124: P1 and P6 are answered (``test_v124``).
        answered = question.code in {"P1", "P6"}
        assert item.choices == (() if answered else ("Approve", "Edit", "Hold", "Reject"))
        assert re.search(r"[ऀ-ॿ]", item.quote) and re.search(r"[ऀ-ॿ]", question.hindi)
    assert "मानस्ति तपोधीश" in held[1].quote and "बुद्धीशदशा" in held[2].quote
    assert "दशाशुभास्यात्" in held[3].quote and "अष्टमेश" in held[0].fields[5].text
    assert markdown.index("### P1.") < markdown.index("### K1.") < markdown.index("### P2.")
    # Part 1: the 35 commentaries, each with its condition, source, text and the verdict boxes.
    commentaries = sections[1].items
    assert len(commentaries) == 35
    for item, situation in zip(
        commentaries,
        [
            s
            for domain in ("career", "marriage")
            for kind in ("natal_rule", "timing_rule", "dasha_role", "synthesis")
            for s in situation_catalogue()
            if s.domain == domain and s.type == kind
        ],
        strict=True,
    ):
        assert item.heading.endswith(situation.situation_id)
        record = next(r for r in corpus.records if r.commentary_id == situation.situation_id)
        assert item.quote == record.text
        labels = {f.label: f.text for f in item.fields}
        assert labels["Condition (calculated by code)"] == situation.condition.describe()
        assert labels["Source cited"] == " · ".join(record.sources)
        assert item.choices == ("Approve", "Edit", "Reject")
    flagged = {item.heading.split(".", 1)[0] for item in commentaries if item.flag}
    assert flagged == {f"K{n}" for n in (16, 17, 18, 19, 26, 27, 28, 29, 32, 33, 34, 35)}
    nica = [item for item in commentaries if item.flag.startswith("Debilitation (nīca)")]
    assert [item.heading.split(".", 1)[0] for item in nica] == ["K18", "K28", "K34"]
    # Part 2: the readings still shown (P2, P5a, P5b) with their verses in Devanagari, then the
    # X18 reading.  Each is shown under the general approval and open for the itemised verdict.
    timing = sections[2].items
    codes = ["P2", "P5a", "P5b"]
    assert [item.heading.split(".", 1)[0] for item in timing] == codes
    assert [question.code for question in TIMING_QUESTIONS] == codes
    assert all(item.choices == ("Approve", "Edit", "Reject") and item.shown for item in timing)
    assert all(re.search(r"[ऀ-ॿ]", item.quote) for item in timing)
    x18 = sections[2].subsections[0].items
    assert [item.heading.split(" (")[0] for item in x18] == [
        "The X18 reading",
    ]
    # P5: the edition prints प्राहुज्योतिः; the record, as approved, is kept and the pack says so.
    assert "प्राहुज्योतिः" in " ".join(f.text for f in timing[1].fields)
    # Part 3: the eight held Marriage rules of the 7th lord, each verse in Devanagari.
    marriage = sections[3].items
    assert len(marriage) == 8
    assert [item.heading.split("in the ")[1] for item in marriage] == [
        f"{n} house" for n in ("1st", "2nd", "4th", "6th", "7th", "8th", "9th", "10th")
    ]
    assert all(re.search(r"[ऀ-ॿ]", item.quote) for item in marriage)
    # NEXT-GENERAL-APPROVAL, Parts 4 and 5: the 14 rules and 19 significations now shown by
    # default, each with its verse, the statement the app shows and the verdict boxes.
    rules, terms = sections[4].items, sections[5].items
    assert (len(rules), len(terms)) == (14, 19)
    for item in (*rules, *terms):
        assert item.choices == ("Approve", "Edit", "Reject") and item.shown
        assert re.search(r"[ऀ-ॿ]", item.quote)
    # Printed on A4 at 11.5 pt; the PDF exists and is A4.
    page = to_html(sections)
    assert "size: A4" in page and "html { font-size: 11.5pt; }" in page
    pdf = (REPO / "docs/review/sitting-2-pack.pdf").read_bytes()
    boxes = set(re.findall(rb"/MediaBox\s*\[([^\]]+)\]", pdf))
    assert boxes and all(
        abs(float(w) - 595.0) < 1 and abs(float(h) - 842.0) < 1
        for w, h in (box.split()[2:] for box in boxes)
    )
