"""NEXT-PLAINWORDS-02: the owner's Part A approvals (2026-12-03), glossary v2 (the
``calculated_fact`` rewording, still pending) and follow-up replies that write dates, not ISO
timestamps."""

import re
from datetime import UTC, date, datetime
from pathlib import Path
from typing import Any
from zoneinfo import ZoneInfo

from fastapi.testclient import TestClient

import astrologer.api.analyze as analyze_api
from astrologer.application.consultation import ConsultationStore, _day
from astrologer.application.plain_words_panel import _NOT_IN_PANEL
from astrologer.common.config import Settings
from astrologer.knowledge.glossary import GLOSSARY_FILE, Glossary, active_glossary
from astrologer.knowledge.plain_words_paraphrases import (
    OWNER_APPROVED_LABEL,
    ParaphraseCorpus,
    active_paraphrase_corpus,
    paraphrase_violation,
    record_problem,
    rule_catalogue,
)
from astrologer.knowledge.plain_words_review import ENGINEERING_NOTES, GLOSSARY_NOTES, apply_review
from astrologer.main import create_app

REPO = Path(__file__).resolve().parents[3]
OWNER_SHEET = REPO / "docs" / "review" / "plain-words-review.owner-2026-12-03.md"
APPROVED_ON = date(2026, 12, 3)
ISO = re.compile(r"\d{4}-\d{2}-\d{2}T\d{2}:\d{2}")
DAY = r"\d{1,2} [A-Z][a-z]{2} \d{4}"

# The owner's decisions of 2026-12-03, by sheet number (A1..A40 in catalogue order).
AS_DRAFTED = {1, 3, 5, 7, 8, 9, 10, 11, 12, 15, 16, 17, 19, 20, 25, 27, 29, 30, 32, 33}
AS_DRAFTED |= {34, 35, 36, 37, 38, 39, 40}
EDITED = {2, 6, 18, 22, 23, 24, 26}
# The owner's edits --apply refused, with the check each failed; each stays DRAFT.
REFUSED = {
    4: "evaluative_wording:good",
    13: "domain_wording:guarantee",
    14: "domain_wording:guarantee",
    21: "ranking_wording:more",
    28: "sentence_count",
    31: "sentence_count",
}
# The smallest change to each refused edit that passes every check (proposed, not applied).
FIXES = {
    4: ("good companions or friends", "companions or friends"),
    13: (
        "It does not guarantee children, establish their number, or give timing.",
        "It does not establish children or their number, or give timing.",
    ),
    14: (
        "It does not guarantee children or establish timing.",
        "It does not establish children or timing.",
    ),
    21: ("more comfort", "greater comfort"),
    28: ("(धन).", "(धन). This is what the text says."),
    31: ("through children.", "through children. This is what the text says."),
}


def _ids(numbers: set[int]) -> set[str]:
    rules = rule_catalogue()
    return {rules[number - 1].rule_id for number in numbers}


def _owner_edit(number: int) -> str:
    """The text the owner wrote after ``Edit:`` for rule A<number> in the handed-back sheet."""
    sheet = OWNER_SHEET.read_text()
    block = sheet.split(f"\n### A{number}. ", 1)[1].split("\n### ", 1)[0]
    match = re.search(r"^Edit: (?P<text>.+)$", block, re.M)
    assert match is not None, number
    return match.group("text")


def _all_drafts() -> ParaphraseCorpus:
    corpus = active_paraphrase_corpus()
    return ParaphraseCorpus.model_validate(
        {
            **corpus.model_dump(),
            "records": [
                {**record.model_dump(), "status": "DRAFT", "owner_approval": None}
                for record in corpus.records
            ],
        }
    )


# --- Part A: the owner's approvals ----------------------------------------------------------


def test_the_owner_approved_34_paraphrases_on_2026_12_03_and_six_stay_drafts() -> None:
    assert len(AS_DRAFTED | EDITED | set(REFUSED)) == 40
    corpus = active_paraphrase_corpus()
    assert corpus.release_id == "jyotish.plain-words.paraphrases@v2"
    records = {record.rule_id: record for record in corpus.records}
    for rule_id in _ids(AS_DRAFTED | EDITED):
        record = records[rule_id]
        assert record.status == "OWNER_APPROVED", rule_id
        assert record.owner_approval is not None
        assert record.owner_approval.approved_by == "project owner"
        assert record.owner_approval.approved_on == APPROVED_ON
        assert record.owner_approval.edited is (rule_id in _ids(EDITED))
        assert record.label == OWNER_APPROVED_LABEL == "owner-approved, not independently certified"
    for rule_id in _ids(set(REFUSED)):
        assert records[rule_id].status == "DRAFT" and records[rule_id].owner_approval is None
    rules = rule_catalogue()
    for record in corpus.records:
        assert record_problem(record, rules) is None, record.rule_id


def test_each_owner_edit_is_recorded_word_for_word() -> None:
    records = {record.rule_id: record for record in active_paraphrase_corpus().records}
    rules = rule_catalogue()
    for number in EDITED:
        assert records[rules[number - 1].rule_id].text == _owner_edit(number), number
    # A26: the draft as written with "JyotishAI" replaced by "The app".
    a26 = records[rules[25].rule_id].text
    assert "The app shows the full Moon/Venus Antardasha period" in a26
    assert "JyotishAI" not in a26


def test_the_refused_edits_fail_their_check_and_the_proposed_fixes_pass() -> None:
    rules = rule_catalogue()
    for number, reason in REFUSED.items():
        rule = rules[number - 1]
        edit = _owner_edit(number)
        assert paraphrase_violation(edit, rule) == reason, number
        old, new = FIXES[number]
        assert edit.count(old) == 1, number
        assert paraphrase_violation(edit.replace(old, new), rule) is None, number
    # The re-rendered sheet carries a note for each open record, and only for those.
    assert set(ENGINEERING_NOTES) == _ids(set(REFUSED))
    for number, reason in REFUSED.items():
        assert f"`{reason}`" in ENGINEERING_NOTES[rules[number - 1].rule_id]


def test_the_handed_back_sheet_reproduces_the_recorded_corpus() -> None:
    corpus = _all_drafts()
    updated, glossary, outcome = apply_review(
        OWNER_SHEET.read_text(), corpus, active_glossary(), APPROVED_ON
    )
    assert set(outcome.approved) == _ids(AS_DRAFTED)
    assert set(outcome.edited) == _ids(EDITED)
    assert dict(outcome.refused) == {
        rule_catalogue()[number - 1].rule_id: reason for number, reason in REFUSED.items()
    }
    assert outcome.rejected == outcome.unticked == ()
    assert updated.records == active_paraphrase_corpus().records
    # Parts B and C stay open for the owner.
    assert not outcome.glossary_approved and glossary == active_glossary()
    assert len(outcome.glossary_open) == 23


# --- Part B: glossary v2 --------------------------------------------------------------------


def test_glossary_v2_rewords_only_calculated_fact_and_stays_pending() -> None:
    glossary = active_glossary()
    assert GLOSSARY_FILE == "jyotish-glossary.v2.json"
    assert (glossary.version, glossary.status) == ("v2", "PROVISIONAL")
    assert glossary.approvals.project_owner == glossary.approvals.reviewer == "pending"
    v1 = Glossary.model_validate_json(
        (REPO / "docs" / "glossary" / "jyotish-glossary.v1.json").read_text()
    )
    assert v1.version == "v1"
    entries = {entry.id: entry for entry in glossary.entries}
    for old in v1.entries:
        if old.id != "calculated_fact":
            assert entries[old.id] == old, old.id
    old_text = next(entry for entry in v1.entries if entry.id == "calculated_fact").text
    new_text = entries["calculated_fact"].text
    assert old_text.endswith(
        "The AI that writes this explanation never calculates them; it only explains the facts "
        "shown above."
    )
    assert new_text == old_text.replace(
        "The AI that writes this explanation never calculates",
        "The panel that explains them never calculates",
    )
    assert "AI" not in new_text.replace("JyotAI", "")
    # Still kept out of the deterministic panel, and the sheet says why and that it is pending.
    assert "calculated_fact" in _NOT_IN_PANEL
    assert "Pending the owner's approval" in GLOSSARY_NOTES["calculated_fact"]


# --- the panel with the approved corpus -----------------------------------------------------


def _client(**values: Any) -> TestClient:
    analyze_api.consultation_store = ConsultationStore()
    return TestClient(create_app(Settings(_env_file=None, llm_enabled=False, **values)))  # type: ignore[call-arg]


def _birth(day: str = "1960-04-01", zone: str = "UTC") -> dict[str, object]:
    return {
        "birth_date": day,
        "birth_time": "12:00:00",
        "timezone": zone,
        "latitude": 0,
        "longitude": 0,
    }


def _ask(
    client: TestClient, question: str, birth: dict[str, object], consultation_id: str = ""
) -> dict[str, Any]:
    body: dict[str, object] = {
        "birth_input": birth,
        "question": question,
        "as_of": "2026-12-03T00:00:00+00:00",
    }
    if consultation_id:
        body["consultation_id"] = consultation_id
    response = client.post("/api/v1/consultation", json=body)
    assert response.status_code == 200
    data: dict[str, Any] = response.json()
    return data


def test_the_live_panel_shows_an_approved_paraphrase_under_its_rule() -> None:
    client = _client(plain_words_enabled=True)
    (answer,) = _ask(client, "What does my chart say about wealth?", _birth())["analysis"][
        "answers"
    ]
    panel = answer["plain_words"]
    assert panel["paraphrase_corpus"] == "jyotish.plain-words.paraphrases@v2"
    assert panel["glossary_version"] == "v2"
    (rule,) = [p for p in panel["paragraphs"] if p["topic"] == "rule"]
    record = next(
        r
        for r in active_paraphrase_corpus().records
        if r.rule_id == "bphs.d1.house_lord.11.in_9_or_10.wealth.v1"
    )
    assert rule["text"].endswith(f"In plain words ({OWNER_APPROVED_LABEL}): {record.text}")
    # The flag off: no panel, the answer unchanged.
    (off,) = _ask(_client(), "What does my chart say about wealth?", _birth())["analysis"][
        "answers"
    ]
    assert "plain_words" not in off
    assert {k: v for k, v in answer.items() if k != "plain_words"} == off


# --- follow-up replies: dates, not ISO timestamps -------------------------------------------


def test_a_bound_is_written_as_the_date_in_its_own_zone() -> None:
    assert _day(datetime(2027, 1, 1, tzinfo=UTC)) == "1 Jan 2027"
    late = datetime(2026, 9, 7, 23, 30, 22, 312380, tzinfo=UTC)
    assert _day(late) == "7 Sep 2026"
    assert _day(late.astimezone(ZoneInfo("Asia/Kolkata"))) == "8 Sep 2026"


def test_career_follow_up_replies_write_dates_and_no_iso_timestamp() -> None:
    client = _client()
    birth = _birth("1978-01-01")
    first = _ask(client, "How is my career in 2027?", birth)
    assert first["analysis"]["answers"][0]["timing"]["status"] == "MATCH"
    consultation_id = first["state"]["consultation_id"]
    replies = {
        question: _ask(client, question, birth, consultation_id)["reply"]
        for question in ("Which Dasha applies?", "Why did you say that about 2027?")
    }
    # As journey J07: "Which Dasha supports it?" after a question about favourable periods.
    periods = _ask(client, "When are the favorable career periods?", birth)
    replies["Which Dasha supports it?"] = _ask(
        client, "Which Dasha supports it?", birth, periods["state"]["consultation_id"]
    )["reply"]
    for question, reply in replies.items():
        assert reply and not ISO.search(reply), question
    dasha = replies["Which Dasha applies?"]
    assert re.search(rf"local overlap {DAY} to {DAY} \(end exclusive\)\.", dasha)
    assert re.search(rf"Source period {DAY} to {DAY} UTC; requested intersection {DAY}", dasha)
    assert re.search(
        rf"\), {DAY} to {DAY} \(end exclusive\)\. The requested-date intersection is {DAY} to "
        rf"{DAY} \(end exclusive\)\.",
        replies["Which Dasha supports it?"],
    )
    assert re.search(
        rf"The authorized intersection is 1 Jan 2027 to 1 Jan 2028 \(end exclusive\); the "
        rf"complete source period is {DAY} to {DAY} \(end exclusive\)\.",
        replies["Why did you say that about 2027?"],
    )


def test_the_local_bounds_follow_the_birth_zone() -> None:
    """Each UTC bound and each local bound is the date of the answer's own segment bound in
    that zone.  (For this chart the UTC and local dates coincide; a bound late in the UTC day,
    whose local date is the next day, is covered by the test above.)"""
    client = _client()
    birth = _birth("1978-01-01", "Asia/Kolkata")
    first = _ask(client, "How is my career in 2027?", birth)
    reply = _ask(client, "Which Dasha applies?", birth, first["state"]["consultation_id"])["reply"]
    assert not ISO.search(reply)
    pairs = re.findall(
        rf"overlap with 2027 ({DAY}) to ({DAY}) UTC \(end exclusive\); local overlap ({DAY}) to "
        rf"({DAY}) \(end exclusive\)\.",
        reply,
    )
    assert pairs
    segments = first["analysis"]["answers"][0]["career_answer_plan"]["dasha_segments"]
    zone = ZoneInfo("Asia/Kolkata")
    expected = [
        tuple(
            _day(when)
            for when in (
                start,
                end,
                start.astimezone(zone),
                end.astimezone(zone),
            )
        )
        for start, end in (
            (
                datetime.fromisoformat(segment["effective_start"]),
                datetime.fromisoformat(segment["effective_end"]),
            )
            for segment in segments
        )
    ]
    assert pairs == expected
