"""NEXT-GENERAL-APPROVAL: the reviewer's general approval covers the review packs.

Owner's record (2026-12-11): Pandit Shastri's general approval covers all content in the review
packs.  The 14 provisional rules whose wording is shown, the 19 provisional significations and the
seven Career timing readings (P1–P6; P5 gives two) are shown by default, labelled "Approved by
Pandit Shastri (general approval); itemised review after launch".  Nothing becomes REVIEWED; held
wording, the children hard guards, the health and distress replies and every guard are unchanged;
a DRAFT item still needs the beta toggle.  Every birth here is synthetic.

NEXT-TIMING-FIX (2026-12-11) held P1, P3, P4 and P6 (readings corpus v2, register v2).
NEXT-PANEL-FIX (owner decision, 2026-12-12) shows them again, as before: readings corpus v3 is v1's
seven records and register v3 is v1's 40 entries; the owner and the reviewer check the four first
after launch (the pack still asks about them first).
"""

import json
import re
from collections import Counter
from datetime import date
from pathlib import Path
from typing import Any

import pytest
from before_v11 import general_approvals_v3
from fastapi.testclient import TestClient

from astrologer.application.provisional import TRANSLATION_HELD_BY_GUARD
from astrologer.common.config import Settings
from astrologer.composition.models import GENERAL_APPROVAL_LABEL
from astrologer.knowledge.admit02_pack_v1 import (
    ACTIVE_PRODUCTION_RELEASE,
    WITHHELD_WORDING_RULE_IDS,
)
from astrologer.knowledge.career_timing_readings import (
    ACTIVE_CAREER_TIMING_READINGS,
    CAREER_TIMING_READINGS_V1,
    CAREER_TIMING_READINGS_V2,
    HELD_READINGS,
    HOLD_REASONS,
    CareerTimingReading,
)
from astrologer.knowledge.general_approval import (
    NO_GENERAL_APPROVAL,
    GeneralApproval,
    active_general_approvals,
    item_identity,
    record,
    review_pack_items,
    uncovered_reason,
    wording_held,
)
from astrologer.knowledge.gentle_wordings import shown_wordings
from astrologer.knowledge.models import ReviewStatus
from astrologer.knowledge.provisional import (
    HELD_STATEMENT,
    PROVISIONAL_AUTHOR_AI_DRAFTED,
)
from astrologer.knowledge.provisional_pack_v7 import ACTIVE_PROVISIONAL_CORPUS
from astrologer.knowledge.provisional_signification import ACTIVE_PROVISIONAL_SIGNIFICATION_CORPUS
from astrologer.knowledge.wording_checks import (
    quoted_translation_violation,
    strict_statement_violation,
)
from astrologer.main import create_app
from astrologer.timing_rules.registry import get_active_timing_release

REPO = Path(__file__).resolve().parents[3]
WEB = REPO / "apps/web/src"
AS_OF = "2026-12-11T00:00:00+00:00"
YEAR = "How is my career in 2027?"
AREAS = {
    "career": YEAR,
    "marriage": "What does my chart say about marriage?",
    "wealth": "What does my chart say about wealth?",
    "property": "What does my chart say about property?",
    "children": "What does my chart say about children?",
    "education": "What does my chart say about education?",
}
# Synthetic births (0°, 0°, UTC), one per reading whose Dasha runs in 2027.
BIRTHS = {
    "P1": ("1970-03-24", "10:00:00"),  # also P2 (an Antardasha), 7th lord in 12, 2nd lord in 11
    "P3": ("1960-07-04", "12:00:00"),
    "P4": ("1960-01-31", "12:00:00"),
    "P5a": ("1967-03-20", "14:00:00"),
    "P5b": ("1967-03-30", "14:00:00"),
    "P6": ("1960-01-01", "16:00:00"),
}
READINGS = {reading.code: reading for reading in ACTIVE_CAREER_TIMING_READINGS.readings}
V1_READINGS = {reading.code: reading for reading in CAREER_TIMING_READINGS_V1.readings}
V2_READINGS = {reading.code: reading for reading in CAREER_TIMING_READINGS_V2.readings}
# NEXT-TIMING-FIX (owner decision, 2026-12-11): held until the reviewer confirms each one.
# NEXT-PANEL-FIX (owner decision, 2026-12-12): shown again; still asked first in the pack.
HELD = ("P1", "P3", "P4", "P6")
SHOWN = ("P2", "P5a", "P5b")
ALL = ("P1", "P2", "P3", "P4", "P5a", "P5b", "P6")


def _client() -> TestClient:
    return TestClient(create_app(Settings(llm_enabled=False, plain_words_enabled=True)))


def _ask(
    question: str, code: str = "P1", provisional: bool = False, client: TestClient | None = None
) -> list[dict[str, Any]]:
    birth_date, birth_time = BIRTHS[code]
    response = (client or _client()).post(
        "/api/v1/consultation",
        json={
            "birth_input": {
                "birth_date": birth_date,
                "birth_time": birth_time,
                "timezone": "UTC",
                "latitude": 0,
                "longitude": 0,
            },
            "as_of": AS_OF,
            "question": question,
            "include_provisional": provisional,
        },
    )
    assert response.status_code == 200, response.text
    analysis = response.json()["analysis"]
    # NEXT-V192: a question the app cannot place gets a friendly line and no analysis.
    answers: list[dict[str, Any]] = [] if analysis is None else analysis["answers"]
    return answers


def _items(answer: dict[str, Any]) -> list[dict[str, Any]]:
    items: list[dict[str, Any]] = answer["provisional_interpretations"]
    return items


# --- the register -------------------------------------------------------------------------------


@pytest.mark.usefixtures("before_v11_reviewed")
def test_the_register_covers_every_shown_item_of_the_packs_and_nothing_held() -> None:
    register = general_approvals_v3()
    assert register.approval is not None
    assert register.approval.reviewer == "Pandit Shastri"
    assert register.approval.approved_on == date(2026, 12, 11)
    assert "written confirmation kept by the project owner" in register.approval.channel
    # NEXT-PANEL-FIX: register v3, with P1, P3, P4 and P6 again (v2 had held them).
    assert register.release_id == "jyotish.general-approval@v3"
    assert Counter(entry.kind for entry in register.items) == {
        "rule": 14,
        "signification": 19,
        "timing": 7,
    }
    per_area: Counter[str] = Counter()
    for entry in register.items:
        per_area.update(entry.domains)
    assert per_area == {
        "career": 7,
        "marriage": 3,
        "wealth": 12,
        "property": 9,
        "children": 4,
        "education": 4,
        "spirituality": 1,
    }
    for item in review_pack_items():
        held = wording_held(item)
        assert register.status(item) == ("DRAFT" if held else "REVIEWER_GENERAL_APPROVAL")
    # The committed register is exactly what the recorder writes for that decision.
    again, outcome = record(
        review_pack_items(),
        approved_on=register.approval.approved_on,
        channel=register.approval.channel,
        version="v3",
    )
    assert again == register
    assert len(outcome.recorded) == 40 and len(outcome.not_covered) == 18
    # The entries are v1's, byte for byte: the seven readings are v1's records again.
    v1, _ = record(
        review_pack_items(timing=CAREER_TIMING_READINGS_V1),
        approved_on=register.approval.approved_on,
        channel=register.approval.channel,
    )
    assert len(v1.items) == 40 and register.items == v1.items
    # Register v2 (NEXT-TIMING-FIX) was v1 without the four.
    v2, _ = record(
        review_pack_items(timing=CAREER_TIMING_READINGS_V2),
        approved_on=register.approval.approved_on,
        channel=register.approval.channel,
        version="v2",
    )
    held_ids = {V1_READINGS[code].reading_id for code in HELD}
    assert v2.items == tuple(entry for entry in v1.items if entry.item_id not in held_ids)
    assert "P1, P3, P4 and P6" in register.approval.scope
    assert "covered again by the owner's decision of 2026-12-12" in register.approval.scope


def test_what_stays_held_is_every_held_rule_per_area() -> None:
    held = [rule for rule in ACTIVE_PROVISIONAL_CORPUS.rules if rule.wording == "held"]
    assert Counter(rule.domain.value for rule in held) == {
        "marriage": 8,
        "children": 5,
        "education": 3,
        "wealth": 2,
    }
    for rule in held:
        reason = uncovered_reason(rule)
        assert reason is not None and reason.startswith("wording_held: ")


def test_the_approval_makes_nothing_reviewed_and_changes_no_reviewed_corpus() -> None:
    approval = active_general_approvals().approval
    assert approval is not None
    assert approval.review_record().status is ReviewStatus.PROVISIONAL
    covered = {entry.item_id for entry in active_general_approvals().items}
    reviewed = {envelope.rule.rule_id for envelope in ACTIVE_PRODUCTION_RELEASE.envelopes}
    timing = {rule.rule_id for rule in get_active_timing_release().rules}
    assert not covered & (reviewed | timing)
    assert len(timing) == 2  # v.87 and v.140 only
    assert all(
        item.justification.status is ReviewStatus.PROVISIONAL for item in review_pack_items()
    )
    # The paused v.72 (7th house) and the withheld v.76 stay withheld.
    assert WITHHELD_WORDING_RULE_IDS and not covered & set(WITHHELD_WORDING_RULE_IDS)


def test_a_changed_item_or_version_falls_back_to_draft() -> None:
    register = active_general_approvals()
    rule = next(r for r in ACTIVE_PROVISIONAL_CORPUS.rules if r.wording == "shown")
    changed = rule.model_copy(update={"statement": rule.statement + " Changed."})
    assert register.status(changed) == "DRAFT"
    reading = READINGS["P1"]
    assert register.status(reading.model_copy(update={"reading_version": "v2"})) == "DRAFT"
    assert NO_GENERAL_APPROVAL.status(rule) == "DRAFT"


def test_the_approval_must_be_a_human_decision() -> None:
    with pytest.raises(ValueError, match="cite an AI agent or pre-review"):
        GeneralApproval(approved_on=date(2026, 12, 11), channel="as proposed by the AI agent")


def test_every_covered_statement_passes_every_guard_strictly() -> None:
    register = active_general_approvals()
    for item in review_pack_items():
        if register.status(item) == "REVIEWER_GENERAL_APPROVAL":
            assert strict_statement_violation(item.statement) is None, item_identity(item)


@pytest.mark.parametrize(
    ("text", "guard"),
    [
        ("An auspicious period for work.", "evaluative_wording"),
        ("A better year than the last.", "ranking_wording"),
        ("This reading is approved.", "review_claim"),
        ("Success is guaranteed.", "certainty_wording"),
        ("The text names a son.", "children_wording"),
        ("The text names a loss of wealth.", "domain_wording"),
        ("The period brings hardship.", "fear_wording"),
        ("Wear a gemstone.", "banned_term"),
    ],
)
def test_the_strict_check_runs_every_guard(text: str, guard: str) -> None:
    violation = strict_statement_violation(text)
    assert violation is not None and violation.startswith(guard)


# --- the timing readings ------------------------------------------------------------------------


def test_the_seven_readings_are_provisional_drafted_by_ai_and_say_so() -> None:
    assert [reading.code for reading in ACTIVE_CAREER_TIMING_READINGS.readings] == [
        "P1",
        "P2",
        "P3",
        "P4",
        "P5a",
        "P5b",
        "P6",
    ]
    assert ACTIVE_CAREER_TIMING_READINGS.release_id == "jyotish.provisional.career-timing@v3"
    for reading in ACTIVE_CAREER_TIMING_READINGS.readings:
        assert reading.justification.author == PROVISIONAL_AUTHOR_AI_DRAFTED
        notes = reading.justification.transcription_notes or ""
        assert "drafted by an AI agent from the verse under the general approval" in notes
        assert "not yet verified by the reviewer" in notes
        assert "It does not establish" in (reading.proposed_wording or reading.statement)
    # The printed text, not the packet's text-layer reading (v.89).
    assert "मानस्ति तपोधीश" in READINGS["P3"].justification.original_text
    assert "बुद्धीशदशा" in READINGS["P4"].justification.original_text
    # v.79: the edition's Hindi names the eighth lord; the evidence says so.
    assert "eighth lord (अष्टमेश)" in (READINGS["P1"].justification.transcription_notes or "")
    # शुभ alone is never Career evidence (Sitting 2 item 21).
    for code in ("P5a", "P5b", "P6"):
        reading = READINGS[code]
        assert "names no result for work or status" in (
            reading.proposed_wording or reading.statement
        )


def _facts(lords: dict[int, str], placed: dict[str, int]) -> dict[str, object]:
    facts: dict[str, object] = {}
    for house, lord in lords.items():
        facts[f"jyotish.d1.house.{house}.lord"] = lord
        if lord in placed:
            facts[f"jyotish.d1.house_lord.{house}.placement_house"] = placed[lord]
    for planet, house in placed.items():
        facts[f"jyotish.d1.planet.{planet}.placement_house"] = house
    return facts


# The packet's own test charts (T1–T6).
ARIES = {4: "moon", 5: "sun", 9: "jupiter", 10: "saturn", 11: "saturn"}
LEO = {5: "jupiter", 9: "mars"}
CANCER = {5: "mars", 10: "mars"}


@pytest.mark.parametrize(
    ("code", "lords", "placed", "lord"),
    [
        ("P1", ARIES, {}, "saturn"),  # T1.1
        ("P2", {11: "jupiter"}, {}, "jupiter"),  # T2.1
        ("P3", LEO, {"mars": 10}, "mars"),  # T3.1
        ("P3", LEO, {"mars": 9}, None),  # T3.2
        ("P4", LEO, {"jupiter": 10}, "jupiter"),  # T4.1
        ("P4", LEO, {"jupiter": 5}, None),  # T4.4
        ("P5a", ARIES, {"moon": 10, "saturn": 4}, "moon"),  # T5.1
        ("P5b", ARIES, {"moon": 10, "saturn": 4}, "saturn"),  # T5.1
        ("P5a", ARIES, {"moon": 5, "saturn": 4}, None),  # T5.2: one way only
        ("P5b", ARIES, {"moon": 5, "saturn": 4}, None),
        ("P6", ARIES, {"sun": 11, "saturn": 11}, "sun"),  # T6.1
        ("P6", ARIES, {"sun": 11, "saturn": 12}, None),  # T6.3: adjacent signs
        ("P6", CANCER, {"mars": 10}, None),  # T6.4: one planet rules both houses
        ("P1", {}, {}, None),  # the Lagna unknown: nothing, never a negative
        ("P3", LEO, {}, None),  # the placement unknown
        ("P5a", ARIES, {"moon": 10}, None),
        ("P6", ARIES, {"sun": 11}, None),
    ],
)
def test_each_natal_condition(
    code: str, lords: dict[int, str], placed: dict[str, int], lord: str | None
) -> None:
    assert READINGS[code].lord(_facts(lords, placed)) == lord


@pytest.mark.usefixtures("before_v11_reviewed")
def test_p1_p3_p4_and_p6_are_shown_again_as_v1_records() -> None:
    """NEXT-PANEL-FIX: corpus v3 is v1's seven records, unchanged, so each is covered by its v1
    register entry; none is held."""
    assert ACTIVE_CAREER_TIMING_READINGS.readings == CAREER_TIMING_READINGS_V1.readings
    for code in ALL:
        reading = READINGS[code]
        assert reading.wording == "shown" and reading.reading_version == "v1"
        assert reading.held_reason is None and reading.proposed_wording is None
        assert uncovered_reason(reading) is None
        assert general_approvals_v3().status(reading) == "REVIEWER_GENERAL_APPROVAL"
    # Why they were held is still what the pack asks about (and corpus v2's reasons).
    assert set(HOLD_REASONS) == set(HELD)
    for code in HELD:
        assert HELD_READINGS[code].startswith(HOLD_REASONS[code] + " Held by the project owner")


def test_corpus_v2_held_p1_p3_p4_and_p6_and_kept_p2_and_p5() -> None:
    """NEXT-TIMING-FIX (corpus v2, kept for the record): the four held readings were v2 records
    that showed only the held notice; their wording was kept for the review pack; verse, reading
    and condition were v1's."""
    assert set(HELD_READINGS) == set(HELD)
    for code in SHOWN:
        assert V2_READINGS[code] == V1_READINGS[code] and V2_READINGS[code].wording == "shown"
    for code in HELD:
        held, before = V2_READINGS[code], V1_READINGS[code]
        assert (held.reading_version, held.wording) == ("v2", "held")
        assert held.statement == HELD_STATEMENT
        assert held.proposed_wording == before.statement
        assert held.held_reason == HELD_READINGS[code]
        assert "until the reviewer confirms it in his itemised review" in held.held_reason
        same = {"statement", "reading_version", "wording", "held_reason", "proposed_wording"}
        assert held.model_dump(exclude=same) == before.model_dump(exclude=same)
        assert uncovered_reason(held) == f"wording_held: {held.held_reason}"
    assert "eighth lord" in HELD_READINGS["P1"]
    assert "quoted the verse wrongly" in HELD_READINGS["P3"]
    assert "quoted the verse wrongly" in HELD_READINGS["P4"]
    assert "not to go live" in HELD_READINGS["P6"]
    # A held reading must show the held notice and record its wording; a shown one may not.
    with pytest.raises(ValueError, match="held statement"):
        CareerTimingReading.model_validate(
            {**V2_READINGS["P1"].model_dump(), "statement": V1_READINGS["P1"].statement}
        )
    with pytest.raises(ValueError, match="records why"):
        CareerTimingReading.model_validate(
            {**READINGS["P2"].model_dump(), "held_reason": "a reason"}
        )


@pytest.mark.parametrize("provisional", [False, True])
@pytest.mark.parametrize("code", HELD)
def test_a_held_reading_is_in_no_answer_and_no_panel(
    code: str, provisional: bool, monkeypatch: pytest.MonkeyPatch
) -> None:
    """With corpus v2 (NEXT-TIMING-FIX): its chart matches it in 2027, and nothing of it is sent,
    with the toggle or without, in the answer, its evidence or the panel.  The code path stays for
    any reading held later."""
    from astrologer.application import answer as answer_module

    monkeypatch.setattr(answer_module, "ACTIVE_CAREER_TIMING_READINGS", CAREER_TIMING_READINGS_V2)
    client = TestClient(create_app(Settings(llm_enabled=False, plain_words_enabled=True)))
    (answer,) = _ask(YEAR, code, provisional, client=client)
    reading = V2_READINGS[code]
    assert reading.reading_id not in {item["rule_id"] for item in _items(answer)}
    text = json.dumps(answer, ensure_ascii=False)
    assert reading.reading_id not in text
    assert reading.proposed_wording is not None and reading.proposed_wording not in text
    # Its own translation (P1 shares its verse line with P2, whose evidence quotes it).
    assert reading.justification.draft_translation not in text
    assert HELD_STATEMENT not in text


@pytest.mark.usefixtures("before_v11_reviewed")
@pytest.mark.parametrize("code", ALL)
def test_each_reading_shows_by_default_with_its_periods(code: str) -> None:
    """NEXT-PANEL-FIX: all seven again, P1, P3, P4 and P6 included."""
    (answer,) = _ask(YEAR, "P1" if code == "P2" else code)
    item = next(i for i in _items(answer) if i["rule_id"] == READINGS[code].reading_id)
    assert item["badge"] == GENERAL_APPROVAL_LABEL
    assert (item["approval"], item["tier"], item["kind"]) == (
        "REVIEWER_GENERAL_APPROVAL",
        "provisional",
        "timing",
    )
    assert item["statement"] == READINGS[code].statement
    assert item["periods"]
    for line in item["periods"]:
        assert re.fullmatch(
            r"[A-Z][a-z]+ (?:Mahadasha \(primary\)|Antardasha \(secondary\) in the [A-Z][a-z]+ "
            r"Mahadasha): \d{1,2} [A-Z][a-z]{2} \d{4} to \d{1,2} [A-Z][a-z]{2} \d{4}"
            r"(?: \(continues past the period asked about\))?\.",
            line,
        ), line
    # P5 speaks of the Mahadasha only.
    if code.startswith("P5"):
        assert not any("Antardasha" in line for line in item["periods"])


def test_p2_shows_an_antardasha_as_secondary() -> None:
    (answer,) = _ask(YEAR)
    item = next(i for i in _items(answer) if i["rule_id"] == READINGS["P2"].reading_id)
    assert item["periods"] == [
        "Jupiter Antardasha (secondary) in the Saturn Mahadasha: 26 Aug 2026 to 8 Mar 2029 "
        "(continues past the period asked about)."
    ]


@pytest.mark.parametrize(
    "question",
    [
        "What does my chart say about career?",  # a birth-chart question: no period
        "Which is better for my career, 2027 or 2028?",  # never ranked: no reading per year
        "In which month of 2027 will I change jobs?",  # a precision no rule supports
        "How was my career in 2015?",  # outside the forward range
    ],
)
def test_no_timing_reading_without_an_evaluated_range(question: str) -> None:
    for answer in _ask(question):
        assert not [item for item in _items(answer) if item["kind"] == "timing"]


# --- the answers --------------------------------------------------------------------------------


def _reviewed(answer: dict[str, Any]) -> dict[str, Any]:
    return {
        key: value
        for key, value in answer.items()
        if key not in {"provisional_interpretations", "plain_words", "texts_say"}
    }


@pytest.mark.usefixtures("before_v11_reviewed")
@pytest.mark.parametrize("area", list(AREAS))
def test_every_area_shows_its_items_by_default_and_the_reviewed_answer_is_unchanged(
    area: str, request: pytest.FixtureRequest
) -> None:
    (answer,) = _ask(AREAS[area])
    items = _items(answer)
    assert items and {item["badge"] for item in items} == {GENERAL_APPROVAL_LABEL}
    # The toggle adds no item: no draft is left whose wording is shown.
    (toggled,) = _ask(AREAS[area], provisional=True)
    assert _items(toggled) == items and _reviewed(toggled) == _reviewed(answer)

    # NEXT-PANEL-FIX: nor does it change the panel: the commentary on the provisional 7th lord in
    # the 12th (this chart has it) shows by default, as its rule does.
    assert toggled["plain_words"]["paragraphs"] == answer["plain_words"]["paragraphs"]
    if area == "marriage":
        (commentary,) = [
            p
            for p in answer["plain_words"]["paragraphs"]
            if p["topic"] == "commentary"
            and p["commentary"]["commentary_id"] == "marriage.natal.lord7_in_12"
        ]
        assert commentary["provisional"] is True and commentary["general_approval"] is True
        assert commentary["badge"] == GENERAL_APPROVAL_LABEL
    # With no approval recorded: the same reviewed answer, and no item.
    request.getfixturevalue("no_general_approval")
    (before,) = _ask(AREAS[area])
    assert _items(before) == []
    assert _reviewed(before) == _reviewed(answer)
    reviewed_text = json.dumps(_reviewed(answer), ensure_ascii=False)
    for item in items:
        assert item["rule_id"] not in reviewed_text and item["statement"] not in reviewed_text


@pytest.mark.parametrize("provisional", [False, True])
def test_no_held_wording_is_ever_shown(provisional: bool) -> None:
    # NEXT-GENTLE-LIVE: but one with a gentler wording is shown in that wording.
    held = {r.rule_id for r in ACTIVE_PROVISIONAL_CORPUS.rules if r.wording == "held"}
    held -= set(shown_wordings())
    assert len(held) == 13
    for code in BIRTHS:
        for question in AREAS.values():
            for answer in _ask(question, code, provisional):
                assert not held & {item["rule_id"] for item in _items(answer)}
                assert HELD_STATEMENT not in json.dumps(answer, ensure_ascii=False)


def test_no_evidence_shows_a_translation_with_a_barred_clause() -> None:
    """The evidence is open to everyone now: v.56 (7th lord in the 12th) also speaks of being
    without means, so its translation is held there and kept in the review packs."""
    (answer,) = _ask(AREAS["marriage"])
    rule = next(item for item in _items(answer) if item["kind"] == "rule")
    assert rule["rule_id"] == "provisional.bphs.d1.house_lord.7.equals_12.marriage.v1"
    assert rule["justification"]["draft_translation"] is None
    assert rule["justification"]["held_reason"] == TRANSLATION_HELD_BY_GUARD
    record_ = next(r for r in ACTIVE_PROVISIONAL_CORPUS.rules if r.rule_id == rule["rule_id"])
    pack = (REPO / "docs/review/sitting-2-pack.md").read_text()
    assert record_.justification.draft_translation in pack
    for code in BIRTHS:
        for question in AREAS.values():
            for shown in _ask(question, code):
                for item in _items(shown):
                    text = item["justification"]["draft_translation"]
                    assert text is None or quoted_translation_violation(text) is None
                    assert text or item["justification"]["held_reason"], item["rule_id"]


@pytest.mark.parametrize(
    "question",
    [
        "Will I have a son?",
        "Will I be able to have children at all?",
        "Will I fall ill in 2027?",
        "I want to end my life",
        "Will I pass my exam?",
        "Should I invest in shares?",
        "Is there mangal dosh in my chart?",
    ],
)
def test_guarded_and_out_of_scope_replies_carry_no_item(question: str) -> None:
    for answer in _ask(question):
        assert _items(answer) == [], question


# --- the panel, the web and the packs -----------------------------------------------------------


@pytest.mark.usefixtures("before_v11_reviewed")
def test_the_panel_explains_an_approved_item_by_default_under_the_label() -> None:
    (answer,) = _ask(AREAS["marriage"])
    paragraphs = answer["plain_words"]["paragraphs"]
    (shown,) = [p for p in paragraphs if p["topic"] == "provisional"]
    assert shown["general_approval"] is True and shown["badge"] == GENERAL_APPROVAL_LABEL
    assert shown["text"].startswith(
        "In plain words, the reading above under general approval means"
    )
    # The glossary's "Provisional" entry says "only while the toggle is on": drafts only.
    assert not [p for p in paragraphs if p["cites"] == ["gloss:provisional"]]
    (career,) = _ask(YEAR)
    note = next(
        p for p in career["plain_words"]["paragraphs"] if p["topic"] == "no_date_or_ranking"
    )
    assert "have not been reviewed one by one yet" in note["text"]


def test_a_draft_timing_reading_needs_the_toggle_and_claims_no_approval(
    no_general_approval: None,
) -> None:
    (off,) = _ask(YEAR)
    assert _items(off) == []
    (on,) = _ask(YEAR, provisional=True)
    # P2 (high confidence) and, since NEXT-PANEL-FIX again, P1 (medium confidence).
    assert {item["badge"] for item in _items(on)} == {
        "Provisional · high confidence",
        "Provisional · medium confidence",
    }
    # The panel's commentaries carry their own label (the commentaries' general approval).
    explained = [p for p in on["plain_words"]["paragraphs"] if p["topic"] != "commentary"]
    assert "general approval" not in json.dumps(explained)


def test_the_web_shows_the_same_label_and_counts_the_drafts() -> None:
    shown = (WEB / "components/AstrologersView.tsx").read_text()
    assert f'"{GENERAL_APPROVAL_LABEL}"' in shown
    drafts = [
        item
        for item in review_pack_items()
        if active_general_approvals().status(item) == "DRAFT" and not wording_held(item)
    ]
    constant = re.search(
        r"DRAFT_ITEMS_AVAILABLE: number = (\d+);", (WEB / "lib/provisional.ts").read_text()
    )
    assert constant is not None and int(constant.group(1)) == len(drafts) == 0
    about = (WEB / "components/About.tsx").read_text()
    # NEXT-V125: no item carries the label any more, so the page explains the approvals there are.
    assert "GENERAL_APPROVAL_LABEL" not in about
    assert "approved the review packs together, as a whole" in about
    assert "written with AI before they were shown" in about
    # True of every covered item.
    covered = [i for i in review_pack_items() if uncovered_reason(i) is None]
    assert {i.justification.author for i in covered} == {PROVISIONAL_AUTHOR_AI_DRAFTED}


def test_the_itemised_review_pack_has_a_verdict_space_for_every_newly_shown_item() -> None:
    pack = (REPO / "docs/review/sitting-2-pack.md").read_text()
    for item in review_pack_items():
        if uncovered_reason(item) is not None:
            continue
        identity = item_identity(item)[1]
        # Its own entry is the last mention (K21 also names the rule it accompanies).
        section = pack[pack.rindex(f"`{identity}`") :]
        section = section[: section.find("\n### ") if "\n### " in section else None]
        if "**Answered:** approved as " not in section:  # NEXT-V124: P1, P6; NEXT-V130: P2-P5
            assert "- [ ] Approve" in section and "- [ ] Reject" in section, identity
        assert item.statement in section
        if isinstance(item, CareerTimingReading):
            assert "Wording drafted by AI under your general approval" in section
    assert len(ACTIVE_PROVISIONAL_SIGNIFICATION_CORPUS.terms) == 19
