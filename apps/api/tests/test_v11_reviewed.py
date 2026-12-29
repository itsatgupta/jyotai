"""NEXT-V11-REVIEWED: Pandit Shastri's approval of the six packs as a whole, the owner's fear
sweep over every reading whoever approved it, and the Hindi of the readings still shown."""

import json
import re
from collections import Counter
from datetime import date
from pathlib import Path

import pytest
from test_adfixes_hindi import without_repeats

from astrologer.application.matching import active_matching_interpretation
from astrologer.composition.fear_guard import fear_sweep_violation, transit_children_violation
from astrologer.composition.hindi_guard import HINDI_GUARDS, hindi_guard_violations
from astrologer.composition.models import GENERAL_APPROVAL_LABEL, REVIEWED_COMMENTARY_LABEL
from astrologer.knowledge import general_approval, hindi_expert_texts, whole_approval
from astrologer.knowledge.commentary import CommentaryLibrary, active_commentary_corpus
from astrologer.knowledge.fear_sweep import (
    HOLDS,
    held_rule_ids,
    is_held,
    shown_rule_statement,
)
from astrologer.knowledge.hindi_review_pack import render_open
from astrologer.knowledge.owner_approval import OWNER_FINAL_LABEL
from astrologer.knowledge.transit_interpretation import active_transit_interpretation
from astrologer.knowledge.varga_interpretation import active_varga_interpretation
from astrologer.knowledge.yoga_interpretation import active_yoga_interpretation
from astrologer.localization.localize import translate_text
from astrologer.localization.reading_hindi import READING_DRAFTS

REPO = Path(__file__).resolve().parents[3]
ON = date(2026, 12, 23)
P1 = "provisional.bphs.timing.career.10th_lord.dasha.v1"
P6 = "provisional.bphs.timing.career.5th_lord.joined_10th_lord.md.v1"

PACKS = {
    "matching": (active_matching_interpretation, 8, 1),
    "yogas": (active_yoga_interpretation, 11, 2),
    "transits": (active_transit_interpretation, 5, 19),
    "vargas": (active_varga_interpretation, 4, 0),
}


# --- the approval as a whole ---------------------------------------------------------------------


@pytest.mark.parametrize("pack", sorted(PACKS))
def test_each_reading_pack_is_reviewed_or_held(pack: str) -> None:
    load, reviewed, held = PACKS[pack]
    corpus = load()
    assert Counter(r.status for r in corpus.readings) == Counter(
        {"REVIEWER_APPROVED": reviewed, "HELD": held}
    )
    shown = corpus.shown()
    ids = {r.reading_id for r in (shown.values() if isinstance(shown, dict) else shown)}
    assert len(ids) == reviewed and not any(is_held(reading_id) for reading_id in ids)
    for reading in corpus.readings:
        # The reviewer approved every item; the owner's rule holds some of them all the same.
        assert reading.reviewer_approval is not None
        assert reading.reviewer_approval.reviewer == "Pandit Shastri"
        assert reading.reviewer_approval.approved_on == ON
        assert "approved as a whole" in reading.reviewer_approval.channel
        assert (reading.status == "HELD") == is_held(reading.reading_id)


@pytest.mark.usefixtures("before_v124")
def test_the_sitting_2_readings_are_reviewed_but_p1_and_p6() -> None:
    register = general_approval.active_general_approvals()
    assert register.review is not None and register.review.approved_on == ON
    status = Counter(item.status for item in register.items)
    assert status == {"REVIEWER_APPROVED": 38, "REVIEWER_GENERAL_APPROVAL": 2}
    kept = {i.item_id for i in register.items if i.status == "REVIEWER_GENERAL_APPROVAL"}
    assert kept == {P1, P6} == set(whole_approval.UNSETTLED)
    held = [i.item_id for i in register.items if is_held(i.item_id)]
    assert held == ["provisional.bphs.d1.house_lord.2.equals_5.wealth.v1"]


def test_the_commentaries_are_reviewed_and_one_is_held() -> None:
    corpus = active_commentary_corpus()
    assert {r.status for r in corpus.records} == {"REVIEWER_APPROVED"}
    assert {r.label for r in corpus.records} == {REVIEWED_COMMENTARY_LABEL}
    # NEXT-V121: two released; NEXT-GENTLE-LIVE: the held one is shown in a gentler wording.
    assert CommentaryLibrary().approved_count == 35
    (gentle,) = [r for r in CommentaryLibrary()._approved.values() if is_held(r.commentary_id)]
    assert gentle.label == OWNER_FINAL_LABEL and gentle.reviewed_on is None


def test_the_approval_is_recorded_once(capsys: pytest.CaptureFixture[str]) -> None:
    with pytest.raises(SystemExit):
        whole_approval.main(["--approved-on", "2026-12-23", "--channel", "again"])
    assert "already recorded" in capsys.readouterr().err


# --- the owner's fear rule -----------------------------------------------------------------------


@pytest.mark.parametrize(
    ("text", "kind"),
    [
        ("It links the transit with heavy expense.", "expense"),
        ("It speaks of leaving one's country.", "leaving_home"),
        ("It compares constitution and the prospects of children.", "health"),
        ("It speaks of the prospects of children.", "children"),
        ("The verse describes wealth through children.", "children"),
        ("Money may be lost in this period.", "loss"),
        ("It is read for health.", "health"),
        ("The text names danger on journeys.", "danger"),
        ("The person is victorious over opponents.", "enemies"),
        ("It names competition and disputes.", "conflict"),
        ("The marriage is touched by distance.", "separation"),
        ("JyotAI does not restate the verse's result.", "undisclosed"),
    ],
)
def test_the_english_guard_names_what_the_owner_bars(text: str, kind: str) -> None:
    found = fear_sweep_violation(text)
    assert found is not None and found.startswith(f"fear_sweep_{kind}:"), found


@pytest.mark.parametrize(
    "text",
    [
        "This does not establish profit or loss.",
        "It does not say whether, when or how many children there will be.",
        "Here it relates to temperament rather than to health.",
        "Work connected with service and learning.",
        "The lord of the fifth house of children is in the ninth house.",
    ],
)
def test_a_limit_or_a_plain_house_name_is_not_barred(text: str) -> None:
    assert fear_sweep_violation(text) is None


def test_any_word_of_children_is_barred_in_a_transit_reading() -> None:
    assert transit_children_violation("It links this transit with children.")
    assert transit_children_violation("It links this transit with learning.") is None


@pytest.mark.parametrize(
    "text",
    [
        "इस गोचर में खर्च बढ़ता है।",
        "यह स्वास्थ्य से जुड़ा है।",
        "शत्रु सामने आते हैं।",
        "विवाद का समय है।",
        "घाटा होता है।",
    ],
)
def test_the_hindi_guard_names_them_too(text: str) -> None:
    assert any(v.startswith("hindi_fear_sweep:") for v in hindi_guard_violations(text)), text


def test_no_shown_reading_breaks_the_fear_rule() -> None:
    for load, _, _ in PACKS.values():
        shown = load().shown()
        for reading in shown.values() if isinstance(shown, dict) else shown:
            assert fear_sweep_violation(reading.text) is None, reading.reading_id
    for commentary_id, record in CommentaryLibrary()._approved.items():
        assert fear_sweep_violation(record.text) is None, commentary_id
    pattern = HINDI_GUARDS["fear_sweep"]
    for english, item in hindi_expert_texts.approved_hindi().items():
        assert fear_sweep_violation(english) is None, item.item_id
        words = {f"hindi_fear_sweep:{found.group()}" for found in pattern.finditer(item.hindi)}
        assert words <= set(item.allowed), item.item_id


def test_every_hold_states_its_kind_and_reason() -> None:
    # 1 matching, 2 yogas, 19 transits; 1 wealth reading, 1 commentary.  NEXT-V121 released the
    # other five of the 29 (``test_v121.py``).
    assert len(HOLDS) == 24
    for item_id, hold in HOLDS.items():
        assert hold.kind and len(hold.why) > 20, item_id
    assert "matching.koota.nadi.v1" in HOLDS and "transit.jupiter.moon_1.v1" in HOLDS


@pytest.mark.usefixtures("before_v121")
def test_the_held_career_rule_says_its_wording_is_withheld() -> None:
    (rule_id,) = held_rule_ids()
    said = shown_rule_statement(rule_id, "competition, disputes and expenditure")
    assert "wording is withheld pending further review" in said
    assert "competition" not in said and fear_sweep_violation(said) is None
    assert shown_rule_statement("another.rule", "as it was") == "as it was"
    hindi = translate_text(said)
    assert hindi is not None and re.search(r"[\u0900-\u097f]", hindi[0])


# --- the Hindi ------------------------------------------------------------------------------------


def test_every_shown_reading_has_its_hindi_and_the_pack_lists_it() -> None:
    corpus = hindi_expert_texts.load_corpus()
    status = Counter(r.status for r in corpus.records)
    assert status == {"REVIEWER_APPROVED": 118 + 67 + 1, "HELD": 4}  # NEXT-V130: 67; NEXT-V170: 1
    shown = hindi_expert_texts.approved_hindi()
    for load, _, _ in PACKS.values():
        readings = load().shown()
        for reading in readings.values() if isinstance(readings, dict) else readings:
            assert shown[reading.text].hindi == without_repeats(READING_DRAFTS[reading.reading_id])
    pack = (REPO / "docs/review/hindi-readings-pack.md").read_text()
    assert pack == render_open()
    assert "- [ ]" not in pack and pack.count("Reviewed by Pandit Shastri, 2026-12-25") == 67
    for item_id, text in READING_DRAFTS.items():
        assert without_repeats(text) in pack  # NEXT-ADFIXES: as shown
        assert not is_held(item_id)  # no Hindi is drafted for a held reading


@pytest.mark.parametrize("label", [REVIEWED_COMMENTARY_LABEL, GENERAL_APPROVAL_LABEL])
def test_the_labels_have_their_hindi(label: str) -> None:
    hindi = translate_text(label)
    assert hindi is not None and "पंडित शास्त्री" in hindi[0]


# --- the benchmark -------------------------------------------------------------------------------


def test_v48_shows_no_held_text_and_only_fixed_limits_hold_a_fear_word() -> None:
    path = Path(__file__).parent / "fixtures" / "consultation_quality_v48_results.json"
    counts = json.loads(path.read_text())["reviewed_counts"]
    assert counts["held_texts_shown"] == 0 and counts["texts_held"] > 29
    assert counts["responses"] > 500
    assert set(counts["shown_by_label"]) == {
        GENERAL_APPROVAL_LABEL,
        REVIEWED_COMMENTARY_LABEL,
        "पंडित शास्त्री द्वारा समीक्षित",
    }
    lines = counts["lines_with_a_fear_word"]["english"]
    assert lines
    for line in lines:
        assert re.search(r"out of scope|doctor|danger, call|does not|sorry", line), line
