"""NEXT-PLAINWORDS-02: the owner's Part A approvals (2026-12-03, two rounds: 34 from the ticked
sheet, then the six refused edits from the owner's written instruction), glossary v2 (the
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
    rules_to_paraphrase,
)
from astrologer.knowledge.plain_words_review import ENGINEERING_NOTES, GLOSSARY_NOTES, apply_review
from astrologer.main import create_app

REPO = Path(__file__).resolve().parents[3]
OWNER_SHEET = REPO / "docs" / "review" / "plain-words-review.owner-2026-12-03.md"
# Round 2: the owner's written instruction for the six refused edits, ticked by engineering.
ROUND2_SHEET = REPO / "docs" / "review" / "plain-words-review.owner-2026-12-03-round2.md"
APPROVED_ON = date(2026, 12, 3)
# Round 3 (NEXT-MATCHING-01): the owner's sign-off of 2026-12-12 (A41-A47, C25, C26), ticked by
# engineering from the task brief.
ROUND3_SHEET = REPO / "docs" / "review" / "plain-words-review.owner-2026-12-12.md"
ISO = re.compile(r"\d{4}-\d{2}-\d{2}T\d{2}:\d{2}")
DAY = r"\d{1,2} [A-Z][a-z]{2} \d{4}"

# The owner's decisions of 2026-12-03, by sheet number (A1..A40 in catalogue order).
AS_DRAFTED = {1, 3, 5, 7, 8, 9, 10, 11, 12, 15, 16, 17, 19, 20, 25, 27, 29, 30, 32, 33}
AS_DRAFTED |= {34, 35, 36, 37, 38, 39, 40}
EDITED = {2, 6, 18, 22, 23, 24, 26}
# Round 1: the owner's edits --apply refused, with the check each failed (DRAFT after round 1).
REFUSED = {
    4: "evaluative_wording:good",
    13: "domain_wording:guarantee",
    14: "domain_wording:guarantee",
    21: "ranking_wording:more",
    28: "sentence_count",
    31: "sentence_count",
}
# The smallest change to each refused edit that passes every check (proposed after round 1;
# round 2 recorded exactly these).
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


# Round 2: the owner's own last sentence for A13 and A14, which failed a check; the owner's
# instruction was to use engineering's fix instead (FIXES[13], FIXES[14]).
OWNER_ROUND2_ENDINGS = {
    13: "It does not say whether there will be children, how many, or when.",
    14: "It does not say whether there will be children or when.",
}


def _ids(numbers: set[int]) -> set[str]:
    rules = rules_to_paraphrase()
    return {rules[number - 1].rule_id for number in numbers}


def _owner_edit(number: int, sheet_path: Path = OWNER_SHEET) -> str:
    """The text after ``Edit:`` for rule A<number> in the handed-back sheet (round 1) or in the
    round-2 sheet."""
    sheet = sheet_path.read_text()
    block = sheet.split(f"\n### A{number}. ", 1)[1].split("\n### ", 1)[0]
    match = re.search(r"^Edit: (?P<text>.+)$", block, re.M)
    assert match is not None, number
    return match.group("text")


def _all_drafts() -> ParaphraseCorpus:
    corpus = active_paraphrase_corpus()
    return ParaphraseCorpus.model_validate(
        {
            **corpus.model_dump(),
            "version": "v1",
            "records": [
                {**record.model_dump(), "status": "DRAFT", "owner_approval": None}
                for record in corpus.records
            ],
        }
    )


# --- Part A: the owner's approvals ----------------------------------------------------------


def test_the_owner_approved_all_40_paraphrases_on_2026_12_03() -> None:
    assert len(AS_DRAFTED | EDITED | set(REFUSED)) == 40
    corpus = active_paraphrase_corpus()
    # NEXT-TIMING-FIX: v4 = v3 plus three DRAFT records (the timing readings P2, P5a, P5b);
    # NEXT-PANEL-FIX-2: v5 = v4 plus four more (P1, P3, P4, P6); NEXT-MATCHING-01: v6, the owner
    # approved those seven as written on 2026-12-12.
    assert corpus.release_id == "jyotish.plain-words.paraphrases@v6"
    records = {record.rule_id: record for record in corpus.records}
    assert [r.status for r in corpus.records[40:]] == ["OWNER_APPROVED"] * 7
    assert {
        r.owner_approval.approved_on.isoformat() for r in corpus.records[40:] if r.owner_approval
    } == {"2026-12-12"}
    edited = _ids(EDITED | set(REFUSED))
    for rule_id in _ids(AS_DRAFTED | EDITED | set(REFUSED)):
        record = records[rule_id]
        assert record.status == "OWNER_APPROVED", rule_id
        assert record.owner_approval is not None
        assert record.owner_approval.approved_by == "project owner"
        assert record.owner_approval.approved_on == APPROVED_ON
        assert record.owner_approval.edited is (rule_id in edited)
        assert record.label == OWNER_APPROVED_LABEL == "owner-approved, not independently certified"
    rules = rules_to_paraphrase()
    for record in corpus.records:
        assert record_problem(record, rules) is None, record.rule_id


def test_each_owner_edit_is_recorded_word_for_word() -> None:
    records = {record.rule_id: record for record in active_paraphrase_corpus().records}
    rules = rules_to_paraphrase()
    for number in EDITED:
        assert records[rules[number - 1].rule_id].text == _owner_edit(number), number
    # Round 2: the text ticked into the round-2 sheet, i.e. round 1's edit with the fix.
    for number, (old, new) in FIXES.items():
        text = records[rules[number - 1].rule_id].text
        assert text == _owner_edit(number, ROUND2_SHEET), number
        assert text == _owner_edit(number).replace(old, new), number
    # A26: the draft as written with "JyotishAI" replaced by "The app".
    a26 = records[rules[25].rule_id].text
    assert "The app shows the full Moon/Venus Antardasha period" in a26
    assert "JyotishAI" not in a26


def test_the_refused_edits_fail_their_check_and_the_proposed_fixes_pass() -> None:
    rules = rules_to_paraphrase()
    for number, reason in REFUSED.items():
        rule = rules[number - 1]
        edit = _owner_edit(number)
        assert paraphrase_violation(edit, rule) == reason, number
        old, new = FIXES[number]
        assert edit.count(old) == 1, number
        assert paraphrase_violation(edit.replace(old, new), rule) is None, number
    # The re-rendered sheet notes how each of the six was resolved in round 2, and (NEXT-TIMING-FIX)
    # how the three timing readings' drafts were written.
    readings = {rule.rule_id for rule in rules if rule.kind == "timing_reading"}
    assert set(ENGINEERING_NOTES) == _ids(set(REFUSED)) | readings
    drafted = {r.rule_id for r in active_paraphrase_corpus().records if r.kind == "timing_reading"}
    # NEXT-PANEL-FIX-2: every reading has its draft now (P2 and P5 from NEXT-TIMING-FIX).
    assert drafted == readings and len(readings) == 7
    for rule_id in drafted:
        assert ENGINEERING_NOTES[rule_id].startswith(
            (
                "NEXT-TIMING-FIX (2026-12-11): written by",
                "NEXT-PANEL-FIX-2 (2026-12-12): written by",
            )
        )
        # NEXT-MATCHING-01: approved as written on 2026-12-12.
        assert (
            "Owner-approved as written (2026-12-12, NEXT-MATCHING-01)" in ENGINEERING_NOTES[rule_id]
        )
    # NEXT-PANEL-FIX: P1, P3, P4 and P6, shown again, have no draft.
    for rule_id in readings - drafted:
        assert ENGINEERING_NOTES[rule_id].startswith("NEXT-PANEL-FIX (2026-12-12): P")
        assert "No plain words have been drafted for it" in ENGINEERING_NOTES[rule_id]
    for number, reason in REFUSED.items():
        note = ENGINEERING_NOTES[rules[number - 1].rule_id]
        assert note.startswith("Round 2 (2026-12-03): recorded as the owner's edit"), number
        assert f"`{reason}`" in note, number


def test_the_owner_s_round_2_endings_for_a13_and_a14_fail_so_the_fix_was_used() -> None:
    rules = rules_to_paraphrase()
    for number, ending in OWNER_ROUND2_ENDINGS.items():
        rule = rules[number - 1]
        old, fix = FIXES[number]
        owner_text = _owner_edit(number).replace(old, ending)
        assert paraphrase_violation(owner_text, rule) == "new_meaning:will", number
        # Without "will" the ending still drops a limit of the admitted text.
        without_will = owner_text.replace("there will be", "there are")
        assert paraphrase_violation(without_will, rule) in {
            "limit_dropped:number",
            "limit_dropped:timing",
        }, number
        assert ending not in ROUND2_SHEET.read_text().split("\n## Part A.", 1)[1], number
        assert _owner_edit(number, ROUND2_SHEET).endswith(fix), number
        assert "`new_meaning:will`" in ENGINEERING_NOTES[rule.rule_id], number


def pending_glossary() -> Glossary:
    """The active glossary as it stood before the owner's approval of 2026-12-04."""
    data = active_glossary().model_dump()
    approvals = {**data["approvals"], "project_owner": "pending", "project_owner_on": None}
    return Glossary.model_validate({**data, "approvals": approvals})


def test_the_two_sheets_reproduce_the_recorded_corpus() -> None:
    corpus = _all_drafts()
    active = active_paraphrase_corpus()
    # Round 1: the owner's ticked sheet.
    # The glossary as it stood on 2026-12-03 (pending; the owner approved it on 2026-12-04).
    pending = pending_glossary()
    round1, glossary, outcome = apply_review(OWNER_SHEET.read_text(), corpus, pending, APPROVED_ON)
    assert set(outcome.approved) == _ids(AS_DRAFTED)
    assert set(outcome.edited) == _ids(EDITED)
    assert dict(outcome.refused) == {
        rules_to_paraphrase()[number - 1].rule_id: reason for number, reason in REFUSED.items()
    }
    assert outcome.rejected == outcome.unticked == ()
    assert round1.version == "v2"
    recorded = {record.rule_id: record for record in active.records}
    for record in round1.records:
        if record.rule_id in _ids(set(REFUSED)) or record.kind == "timing_reading":
            # The six refused edits (round 2) and the seven readings (round 3) stay drafts here.
            assert record.status == "DRAFT" and record.owner_approval is None
        else:
            assert record == recorded[record.rule_id], record.rule_id
    assert not outcome.glossary_approved and glossary == pending
    assert len(outcome.glossary_open) == 23
    # Round 2: the six, from the owner's written instruction.
    round2, glossary, outcome = apply_review(ROUND2_SHEET.read_text(), round1, pending, APPROVED_ON)
    assert outcome.approved == outcome.rejected == outcome.refused == outcome.unticked == ()
    assert set(outcome.edited) == _ids(set(REFUSED))
    assert round2.release_id == "jyotish.plain-words.paraphrases@v3"
    # Parts B and C stayed open for the owner (recorded on 2026-12-04, test_astro_view_01).
    assert not outcome.glossary_approved and glossary == pending
    assert len(outcome.glossary_open) == 23
    # NEXT-TIMING-FIX: v4 adds the three timing readings' drafts after them, which neither sheet
    # touches (NEXT-PANEL-FIX-2: v5, the four more drafts likewise).  Round 3 (NEXT-MATCHING-01):
    # the owner's sheet of 2026-12-12 approves all seven as written (v6).
    round3, _, outcome = apply_review(
        ROUND3_SHEET.read_text(), round2, active_glossary(), date(2026, 12, 12)
    )
    readings = [rule.rule_id for rule in rules_to_paraphrase() if rule.kind == "timing_reading"]
    assert set(outcome.approved) == set(readings) and len(readings) == 7
    assert outcome.edited == outcome.rejected == outcome.refused == outcome.unticked == ()
    assert active.release_id == "jyotish.plain-words.paraphrases@v6"
    assert round3.records == active.records


# --- Part B: glossary v2 --------------------------------------------------------------------


def test_glossary_v2_rewords_only_calculated_fact() -> None:
    glossary = active_glossary()
    assert GLOSSARY_FILE == "jyotish-glossary.v2.json"
    assert (glossary.version, glossary.status) == ("v2", "PROVISIONAL")
    # NEXT-ASTRO-VIEW-01: owner-approved on 2026-12-04; the reviewer's approval is still pending.
    assert (glossary.approvals.project_owner, glossary.approvals.reviewer) == (
        "approved",
        "pending",
    )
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
    # Still kept out of the deterministic panel, and the sheet says why and that it is approved.
    assert "calculated_fact" in _NOT_IN_PANEL
    assert "Owner-approved in this v2 wording" in GLOSSARY_NOTES["calculated_fact"]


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
    assert panel["paraphrase_corpus"] == "jyotish.plain-words.paraphrases@v6"
    assert panel["glossary_version"] == "v2"
    (rule,) = [p for p in panel["paragraphs"] if p["topic"] == "rule"]
    record = next(
        r
        for r in active_paraphrase_corpus().records
        if r.rule_id == "bphs.d1.house_lord.11.in_9_or_10.wealth.v1"
    )
    assert rule["text"] == (
        f"In plain words, the reviewed rule above means ({OWNER_APPROVED_LABEL}): {record.text}"
    )
    # The flag off: no panel, the answer unchanged.
    (off,) = _ask(_client(), "What does my chart say about wealth?", _birth())["analysis"][
        "answers"
    ]
    assert "plain_words" not in off
    # NEXT-YOGAS-01: the Dhana yogas' walkthrough follows the same switch; set aside with the panel.
    # NEXT-V150: and "What the texts say for your chart"; NEXT-VOICE: and the voice.
    apart = ("plain_words", "texts_say", "in_short", "voice")
    rest = {k: v for k, v in answer.items() if k not in apart}
    if "yogas" in rest:
        assert "plain_words" in rest["yogas"] and "plain_words" not in off["yogas"]
        rest["yogas"] = {k: v for k, v in rest["yogas"].items() if k != "plain_words"}
    # NEXT-VARGAS-01: the D2's walkthrough too; its reading is shown with or without the switch.
    if "vargas" in rest:
        assert "plain_words" in rest["vargas"] and "plain_words" not in off["vargas"]
        rest["vargas"] = {k: v for k, v in rest["vargas"].items() if k != "plain_words"}
    assert rest == off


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
