"""NEXT-GENTLE-LIVE: the gentler wordings of the held readings: the record, what the app shows, the
reviewer's sheet and ``--apply``."""

import json
from collections.abc import Iterator
from datetime import date
from pathlib import Path
from typing import Any

import pytest
from fastapi.testclient import TestClient

from astrologer.common.config import Settings
from astrologer.composition.fear_guard import fear_sweep_violation
from astrologer.knowledge import gentle_wordings as g
from astrologer.knowledge import hindi_expert_texts
from astrologer.knowledge.fear_sweep import HOLDS
from astrologer.knowledge.owner_approval import OWNER_FINAL, OWNER_FINAL_LABEL, REVIEWER_LABEL
from astrologer.knowledge.provisional import HELD_STATEMENT
from astrologer.knowledge.provisional_pack_v7 import ACTIVE_PROVISIONAL_CORPUS
from astrologer.localization import localize
from astrologer.main import create_app

REPO = Path(__file__).resolve().parents[3]
SHEET = REPO / "docs" / "review" / "gentle-wording-sheet.md"
FIXTURE = json.loads(
    (Path(__file__).parent / "fixtures" / "consultation_quality_gentle_v1.json").read_text()
)
ON = date(2027, 1, 5)
SPENDING = "provisional.bphs.d1.house_lord.2.equals_12.wealth.v1"
SATURN = "transit.saturn.moon_12.v1"
RECORDS = {record.item_id: record for record in g.active_gentle_wordings().records}
WORDED = [record for record in RECORDS.values() if record.english is not None]


# --- the record ----------------------------------------------------------------------------------


def test_every_held_reading_has_one_record_bound_to_its_text() -> None:
    held = {rule.rule_id for rule in ACTIVE_PROVISIONAL_CORPUS.rules if rule.wording == "held"}
    assert set(RECORDS) == set(HOLDS) | held == set(g.originals())
    assert (len(HOLDS), len(held), len(RECORDS)) == (24, 18, 42)
    for record in RECORDS.values():
        assert record.original_sha256 == g.sha256(g.originals()[record.item_id].reading)
        assert record.held_by == ("fear_rule" if record.item_id in HOLDS else "held_wording")
    assert (len(WORDED), sum(r.held_by == "fear_rule" for r in WORDED)) == (27, 22)


@pytest.mark.parametrize("record", WORDED, ids=lambda record: record.item_id)
def test_each_wording_passes_every_guard_in_both_languages_and_is_the_owners(record: Any) -> None:
    assert g.problem_with(record) is None
    assert record.hindi is not None
    assert fear_sweep_violation(record.english) is None
    assert record.status == OWNER_FINAL and record.reviewer_approval is None
    assert record.owner_approval.approved_on == date(2026, 12, 26)
    assert record.keeps and record.left_out


def test_an_item_with_no_honest_wording_says_why_and_stays_held() -> None:
    held = [record for record in RECORDS.values() if record.english is None]
    assert len(held) == 15
    assert all(record.status == "HELD" and record.why_held for record in held)
    assert not set(g.shown_wordings()) & {record.item_id for record in held}


@pytest.mark.parametrize(
    "text",
    [
        "The text speaks of loss of wealth.",
        "The text speaks of an illness that passes.",
        "The text speaks of danger from thieves.",
        "The text speaks of a separation in the family.",
    ],
)
@pytest.mark.parametrize("item", [SPENDING, SATURN, "yoga.sasa.v1", "matching.koota.nadi.v1"])
def test_a_wording_that_predicts_misfortune_is_never_shown(
    text: str, item: str, monkeypatch: pytest.MonkeyPatch
) -> None:
    corpus = g.active_gentle_wordings()
    bad = tuple(
        record.model_copy(update={"english": text}) if record.item_id == item else record
        for record in corpus.records
    )
    monkeypatch.setattr(
        g, "active_gentle_wordings", lambda: corpus.model_copy(update={"records": bad})
    )
    assert g.shown_wording(item) is None
    assert len(g.shown_wordings()) == 26


def test_a_wording_whose_held_text_changed_is_not_shown() -> None:
    record = RECORDS[SPENDING].model_copy(update={"original_sha256": "0" * 64})
    assert g.problem_with(record) == "stale: the held text has changed"


# --- what the app shows --------------------------------------------------------------------------


@pytest.fixture
def shown_as(monkeypatch: pytest.MonkeyPatch) -> Iterator[Any]:
    """Sets the record the app reads, with every cache cleared."""
    caches = (
        hindi_expert_texts.approved_hindi,
        hindi_expert_texts.approved_sentences,
        localize.translate_text,
        localize._translate_whole,
    )

    def clear() -> None:
        for cached in caches:
            cached.cache_clear()

    def use(corpus: g.GentleCorpus) -> None:
        monkeypatch.setattr(g, "active_gentle_wordings", lambda: corpus)
        clear()

    yield use
    monkeypatch.undo()
    clear()


def _ask(item: str, language: str) -> dict[str, Any]:
    (case,) = [case for case in FIXTURE["journeys"] if case["item"] == item]
    births = {birth["id"]: birth["birth_input"] for birth in FIXTURE["births"]}
    client = TestClient(create_app(Settings(llm_enabled=False, plain_words_enabled=True)))
    body: dict[str, Any] = {"birth_input": births[case["birth"]], "language": language}
    if case["surface"] == "question":
        body |= {"as_of": "2026-12-20T00:00:00Z", "question": case["question"]}
        reply = client.post("/api/v1/analyze", json=body)
    else:
        reply = client.post("/api/v1/transits", json={**body, "date": FIXTURE["as_of"]})
    assert reply.status_code == 200, reply.text
    data: dict[str, Any] = reply.json()
    return data


def _rule_item(reply: dict[str, Any]) -> dict[str, Any] | None:
    items = reply["answers"][0]["provisional_interpretations"]
    return next((item for item in items if item["rule_id"] == SPENDING), None)


@pytest.mark.parametrize("language", ["en", "hi"])
def test_a_held_rule_is_shown_in_its_gentler_wording_with_its_evidence(language: str) -> None:
    item = _rule_item(_ask(SPENDING, language))
    record = RECORDS[SPENDING]
    assert item is not None
    assert item["statement"] == (record.english if language == "en" else record.hindi)
    assert item["approval"] == OWNER_FINAL
    assert "reviewed_on" not in item or item["reviewed_on"] is None
    assert item["wording_release"] == g.active_gentle_wordings().release_id
    assert "26 " in item["justification"]["author"]
    if language == "en":
        assert item["badge"] == OWNER_FINAL_LABEL
        assert item["justification"]["interpretive_reasoning"] == g.RULE_NOTES[OWNER_FINAL]
    # Nothing of the wording that is held, nor of the verse it translates.
    (rule,) = [r for r in ACTIVE_PROVISIONAL_CORPUS.rules if r.rule_id == SPENDING]
    sent = json.dumps(item, ensure_ascii=False)
    for held in (
        HELD_STATEMENT,
        rule.justification.draft_translation,
        rule.justification.original_text,
        rule.justification.interpretive_reasoning,
        rule.held_reason,
    ):
        assert held not in sent


def test_the_reviewers_verdicts_change_what_is_shown(shown_as: Any) -> None:
    corpus = g.active_gentle_wordings()
    approved, _ = g.apply_review(
        _ticked(corpus, {SPENDING: "Approve", SATURN: "Reject"}),
        corpus,
        approved_on=ON,
        channel="test",
    )
    shown_as(approved)
    item = _rule_item(_ask(SPENDING, "en"))
    assert item is not None
    assert (item["badge"], item["approval"]) == (REVIEWER_LABEL, "REVIEWER_APPROVED")
    assert item["reviewed_on"] == "5 Jan 2027" and item["review_scope"] == "individual"
    assert item["justification"]["interpretive_reasoning"] == g.RULE_NOTES["REVIEWER_APPROVED"]
    hindi = _rule_item(_ask(SPENDING, "hi"))
    assert hindi is not None and hindi["statement"] == RECORDS[SPENDING].hindi
    assert SATURN not in {reading["reading_id"] for reading in _ask(SATURN, "en")["readings"]}


# --- the sheet and --apply -----------------------------------------------------------------------


def _ticked(corpus: g.GentleCorpus, choices: dict[str, str], edits: dict[str, str] = {}) -> str:  # noqa: B006
    """The sheet with one box ticked for each item of ``choices``; ``edits``: the English."""
    sheet = g.render(corpus)
    for item, choice in choices.items():
        start = sheet.index(f"`{item}`\n")
        block = sheet[start:]
        marked = block.replace(f"- [ ] {choice}", f"- [x] {choice}", 1)
        if item in edits:
            marked = marked.replace("Edit (English):", f"Edit (English): {edits[item]}", 1)
        assert marked != block
        sheet = sheet[:start] + marked
    return sheet


def _apply(
    choices: dict[str, str],
    edits: dict[str, str] = {},  # noqa: B006
) -> tuple[dict[str, g.GentleWording], g.Outcome, g.GentleCorpus]:
    corpus = g.active_gentle_wordings()
    updated, outcome = g.apply_review(
        _ticked(corpus, choices, edits), corpus, approved_on=ON, channel="test"
    )
    return {record.item_id: record for record in updated.records}, outcome, updated


def test_the_sheet_is_current_and_has_each_item_with_its_boxes() -> None:
    sheet = SHEET.read_text("utf-8")
    assert sheet == g.render(g.active_gentle_wordings())
    assert sheet.count("- [ ] Approve\n") == sheet.count("- [ ] Reject") == 27
    assert sheet.count("- [ ] Keep held\n") == 15
    assert sheet.count("- [ ] Edit") == sheet.count("Edit (हिंदी):\n") == 42
    for record in RECORDS.values():
        held = g.originals()[record.item_id]
        assert f"`{record.item_id}`" in sheet and held.reading in sheet
        assert held.reference in sheet
        assert (record.english or record.why_held) in sheet
    for question in ("Q3", "Q10", "Q14"):
        assert f"### {question}. " in sheet
    # NEXT-V142: kept as a record, with the owner's decision and its date.
    assert "Kept as a record; nothing here waits for a tick.** On 2026-12-26" in sheet
    assert SHEET.with_suffix(".pdf").read_bytes().startswith(b"%PDF")


def test_approve_edit_and_reject_are_recorded_and_the_rest_waits() -> None:
    edit = (
        "With the D1 second-house lord in the sixth house, the text speaks of money and of rivals: "
        "a theme to be mindful of."
    )
    six = "provisional.bphs.d1.house_lord.2.equals_6.wealth.v1"
    records, outcome, updated = _apply(
        {SPENDING: "Approve", six: "Edit", SATURN: "Reject"},
        {six: edit.replace("rivals", "service")},
    )
    assert outcome.approved == (SPENDING,) and outcome.edited == (six,)
    assert outcome.rejected == (SATURN,) and outcome.refused == ()
    assert outcome.hindi_needed == (six,)  # the draft's Hindi does not say what the edit says
    assert len(outcome.unticked) == 42 - 3
    assert updated.version == "v4"
    assert records[SPENDING].status == "REVIEWER_APPROVED"
    assert records[SPENDING].reviewer_approval is not None
    assert records[six].english == edit.replace("rivals", "service")
    assert records[six].hindi is None
    assert records[SATURN].status == "REJECTED"
    # A second run on the same sheet changes nothing.
    again, repeated = g.apply_review(
        _ticked(g.active_gentle_wordings(), {SPENDING: "Approve"}),
        updated,
        approved_on=ON,
        channel="test",
    )
    assert again == updated and repeated.approved == ()


def test_an_edit_a_guard_refuses_changes_nothing() -> None:
    records, outcome, updated = _apply(
        {SPENDING: "Edit"}, {SPENDING: "The native loses all wealth and falls ill."}
    )
    assert outcome.edited == () and len(outcome.refused) == 1
    assert outcome.refused[0].startswith(SPENDING)
    assert records[SPENDING] == RECORDS[SPENDING] and updated == g.active_gentle_wordings()


def test_an_edit_with_no_text_a_stale_sheet_and_two_ticks_change_nothing() -> None:
    corpus = g.active_gentle_wordings()
    _, outcome, updated = _apply({SPENDING: "Edit"})
    assert "no wording is written" in outcome.refused[0] and updated == corpus
    stale = _ticked(corpus, {SPENDING: "Approve"}).replace(RECORDS[SPENDING].english, "Other.")
    same, outcome = g.apply_review(stale, corpus, approved_on=ON, channel="test")
    assert "stale" in outcome.refused[0] and same == corpus
    both = _ticked(corpus, {SPENDING: "Approve"})
    start = both.index(f"`{SPENDING}`\n")
    both = both[:start] + both[start:].replace("- [ ] Reject", "- [x] Reject", 1)
    same, outcome = g.apply_review(both, corpus, approved_on=ON, channel="test")
    assert SPENDING in outcome.unticked and same == corpus
    with pytest.raises(ValueError, match="--channel"):
        g.apply_review(both, corpus, approved_on=ON, channel=" ")


def test_he_can_word_an_item_that_has_no_wording_or_keep_it_held() -> None:
    item = "provisional.bphs.d1.house_lord.7.equals_2.marriage.v1"
    records, outcome, updated = _apply({item: "Keep held"})
    assert updated == g.active_gentle_wordings() and item not in outcome.unticked
    text = "With the D1 seventh-house lord in the second house, the text speaks of undertakings."
    records, outcome, _ = _apply({item: "Edit"}, {item: text})
    assert outcome.edited == (item,) and records[item].english == text
    assert records[item].status == "REVIEWER_APPROVED"


def test_the_command_applies_a_sheet_to_the_record_it_is_given(tmp_path: Path) -> None:
    corpus = g.active_gentle_wordings()
    record, sheet, out = tmp_path / "r.json", tmp_path / "s.md", tmp_path / "o.md"
    g.write_corpus(corpus, record)
    assert record.read_bytes() == g.RECORD.read_bytes()
    sheet.write_text(_ticked(corpus, {SPENDING: "Approve"}), "utf-8")
    arguments = ["--record", str(record), "--apply", str(sheet), "--write", str(out)]
    with pytest.raises(SystemExit):
        g.main(arguments)
    assert g.main([*arguments, "--approved-on", "2027-01-05", "--channel", "test"]) == 0
    saved = {r["item_id"]: r["status"] for r in json.loads(record.read_text())["records"]}
    assert saved[SPENDING] == "REVIEWER_APPROVED"
    assert f"Status: {REVIEWER_LABEL}, 2027-01-05 (test)." in out.read_text("utf-8")


def test_the_packs_say_where_a_gentler_wording_is_shown() -> None:
    def pack(path: str) -> str:
        return (REPO / path).read_text("utf-8")

    line = f'A gentler wording is shown in its place, labelled "{OWNER_FINAL_LABEL}"'
    assert pack("docs/review/transit-review-pack.md").count(line) == 17
    assert pack("docs/review/yoga-review-pack.md").count(line) == 2
    assert pack("docs/review/matching-review-pack.md").count(line) == 1
    assert pack("docs/review/commentary-review.md").count(line) == 1
    final = pack("research/final-review/review-pack.md")
    assert final.count(line) == 6
    assert final.count("Since 2026-12-26:") == 3
