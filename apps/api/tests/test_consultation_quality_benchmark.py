"""Frozen consultation baseline and important acceptance gates."""

import json
import re
import subprocess
import sys
from collections import Counter
from datetime import datetime
from pathlib import Path
from typing import Any, Final

import pytest
from before_v125 import reworded
from consultation_quality_benchmark import OWNER_FINAL_LABELS, run

from astrologer.application.career_claims import (
    TIMING_FULL_TEXT_POINTER,
    timing_meaning_and_limit,
)
from astrologer.application.career_comparison import WHY_NO_RANKING
from astrologer.application.career_synthesis import WHY_FRAMING
from astrologer.application.detailed_answer import _NO_TIMING_RULE as NO_TIMING_RULE
from astrologer.composition.children_guard import SOURCE_HELD_NOTICE
from astrologer.composition.models import GENERAL_APPROVAL_LABEL, REVIEWED_COMMENTARY_LABEL
from astrologer.knowledge.fear_sweep import RELEASED
from astrologer.knowledge.provisional_signification import PROPERTY_SIGNIFICATIONS
from astrologer.timing_rules.models import (
    MoonVenusOwnExaltationTimingSourceRecord,
    TimingSourceRecord,
)

RESULTS = Path(__file__).parent / "fixtures" / "consultation_quality_v1_results.json"
RESULTS_V2 = Path(__file__).parent / "fixtures" / "consultation_quality_v2_results.json"
RESULTS_V3 = Path(__file__).parent / "fixtures" / "consultation_quality_v3_results.json"
RESULTS_V4 = Path(__file__).parent / "fixtures" / "consultation_quality_v4_results.json"
RESULTS_V5 = Path(__file__).parent / "fixtures" / "consultation_quality_v5_results.json"
RESULTS_V6 = Path(__file__).parent / "fixtures" / "consultation_quality_v6_results.json"
RESULTS_V7 = Path(__file__).parent / "fixtures" / "consultation_quality_v7_results.json"
RESULTS_V8 = Path(__file__).parent / "fixtures" / "consultation_quality_v8_results.json"
RESULTS_V9 = Path(__file__).parent / "fixtures" / "consultation_quality_v9_results.json"
RESULTS_V10 = Path(__file__).parent / "fixtures" / "consultation_quality_v10_results.json"
RESULTS_V11 = Path(__file__).parent / "fixtures" / "consultation_quality_v11_results.json"
RESULTS_V12 = Path(__file__).parent / "fixtures" / "consultation_quality_v12_results.json"
RESULTS_V13 = Path(__file__).parent / "fixtures" / "consultation_quality_v13_results.json"
RESULTS_V14 = Path(__file__).parent / "fixtures" / "consultation_quality_v14_results.json"
RESULTS_V15 = Path(__file__).parent / "fixtures" / "consultation_quality_v15_results.json"
RESULTS_V16 = Path(__file__).parent / "fixtures" / "consultation_quality_v16_results.json"
RESULTS_V17 = Path(__file__).parent / "fixtures" / "consultation_quality_v17_results.json"
RESULTS_V18 = Path(__file__).parent / "fixtures" / "consultation_quality_v18_results.json"
RESULTS_V19 = Path(__file__).parent / "fixtures" / "consultation_quality_v19_results.json"
RESULTS_V20 = Path(__file__).parent / "fixtures" / "consultation_quality_v20_results.json"
RESULTS_V21 = Path(__file__).parent / "fixtures" / "consultation_quality_v21_results.json"
RESULTS_V22 = Path(__file__).parent / "fixtures" / "consultation_quality_v22_results.json"
RESULTS_V23 = Path(__file__).parent / "fixtures" / "consultation_quality_v23_results.json"
RESULTS_V24 = Path(__file__).parent / "fixtures" / "consultation_quality_v24_results.json"
RESULTS_V25 = Path(__file__).parent / "fixtures" / "consultation_quality_v25_results.json"
RESULTS_V26 = Path(__file__).parent / "fixtures" / "consultation_quality_v26_results.json"
RESULTS_V27 = Path(__file__).parent / "fixtures" / "consultation_quality_v27_results.json"
RESULTS_V28 = Path(__file__).parent / "fixtures" / "consultation_quality_v28_results.json"
RESULTS_V29 = Path(__file__).parent / "fixtures" / "consultation_quality_v29_results.json"
RESULTS_V30 = Path(__file__).parent / "fixtures" / "consultation_quality_v30_results.json"
RESULTS_V31 = Path(__file__).parent / "fixtures" / "consultation_quality_v31_results.json"
RESULTS_V32 = Path(__file__).parent / "fixtures" / "consultation_quality_v32_results.json"
RESULTS_V33 = Path(__file__).parent / "fixtures" / "consultation_quality_v33_results.json"
RESULTS_V34 = Path(__file__).parent / "fixtures" / "consultation_quality_v34_results.json"
RESULTS_V35 = Path(__file__).parent / "fixtures" / "consultation_quality_v35_results.json"
RESULTS_V36 = Path(__file__).parent / "fixtures" / "consultation_quality_v36_results.json"
RESULTS_V37 = Path(__file__).parent / "fixtures" / "consultation_quality_v37_results.json"
RESULTS_V38 = Path(__file__).parent / "fixtures" / "consultation_quality_v38_results.json"
RESULTS_V39 = Path(__file__).parent / "fixtures" / "consultation_quality_v39_results.json"
RESULTS_V40 = Path(__file__).parent / "fixtures" / "consultation_quality_v40_results.json"
RESULTS_V41 = Path(__file__).parent / "fixtures" / "consultation_quality_v41_results.json"
RESULTS_V42 = Path(__file__).parent / "fixtures" / "consultation_quality_v42_results.json"
RESULTS_V43 = Path(__file__).parent / "fixtures" / "consultation_quality_v43_results.json"
RESULTS_V44 = Path(__file__).parent / "fixtures" / "consultation_quality_v44_results.json"
RESULTS_V45 = Path(__file__).parent / "fixtures" / "consultation_quality_v45_results.json"
RESULTS_V46 = Path(__file__).parent / "fixtures" / "consultation_quality_v46_results.json"
RESULTS_V47 = Path(__file__).parent / "fixtures" / "consultation_quality_v47_results.json"
RESULTS_V48 = Path(__file__).parent / "fixtures" / "consultation_quality_v48_results.json"
RESULTS_V49 = Path(__file__).parent / "fixtures" / "consultation_quality_v49_results.json"
RESULTS_V50 = Path(__file__).parent / "fixtures" / "consultation_quality_v50_results.json"
RESULTS_V51 = Path(__file__).parent / "fixtures" / "consultation_quality_v51_results.json"
RESULTS_V52 = Path(__file__).parent / "fixtures" / "consultation_quality_v52_results.json"
RESULTS_V53 = Path(__file__).parent / "fixtures" / "consultation_quality_v53_results.json"
RESULTS_V54 = Path(__file__).parent / "fixtures" / "consultation_quality_v54_results.json"
RESULTS_V55 = Path(__file__).parent / "fixtures" / "consultation_quality_v55_results.json"
RESULTS_V56 = Path(__file__).parent / "fixtures" / "consultation_quality_v56_results.json"
RESULTS_V57 = Path(__file__).parent / "fixtures" / "consultation_quality_v57_results.json"
RESULTS_V58 = Path(__file__).parent / "fixtures" / "consultation_quality_v58_results.json"
RESULTS_V59 = Path(__file__).parent / "fixtures" / "consultation_quality_v59_results.json"
RESULTS_V60 = Path(__file__).parent / "fixtures" / "consultation_quality_v60_results.json"
RESULTS_V61 = Path(__file__).parent / "fixtures" / "consultation_quality_v61_results.json"
RESULTS_V62 = Path(__file__).parent / "fixtures" / "consultation_quality_v62_results.json"
RESULTS_V63 = Path(__file__).parent / "fixtures" / "consultation_quality_v63_results.json"
RESULTS_V64 = Path(__file__).parent / "fixtures" / "consultation_quality_v64_results.json"
RESULTS_V65 = Path(__file__).parent / "fixtures" / "consultation_quality_v65_results.json"
PART0_RULE_IDS = {
    "bphs.d1.house_lord.10.equals_1.v1",
    "bphs.d1.house_lord.10.in_2_3_or_7.v1",
    "bphs.d1.house_lord.10.equals_8.v1",
}


def _without_gentle(actual: dict[str, Any]) -> None:
    """The blocks v56 added, taken off a replay of an earlier version: none shows a gentler
    wording, though the journeys and the counts look for one."""
    assert all(row["english"] is row["hindi"] is None for row in actual.pop("gentle_journeys"))
    counts = actual.pop("gentle_counts")
    assert counts["gentle_wordings_seen"] == 0 and counts["held_items"] == 42
    assert actual.pop("owner_final_counts")["gentle_wordings_by_label"] == {}
    _without_v58(actual)


def _without_v58(actual: dict[str, Any]) -> None:
    """The blocks v58 added, taken off a replay of an earlier version: no reply has the section
    (the PDF, a new endpoint, needs it)."""
    assert actual.pop("texts_say_journeys") == []
    assert actual.pop("texts_say_counts")["replies_with_the_section"] == 0
    actual.pop("horoscope_journeys")
    actual.pop("horoscope_counts")
    _without_v59(actual)


def _without_v59(actual: dict[str, Any]) -> None:
    """The blocks v59 added, taken off a replay of an earlier version (the chart page's section, a
    new endpoint, stays)."""
    actual.pop("house_lord_journeys")
    actual.pop("house_lord_counts")
    actual.pop("say_once_counts")
    _without_v60(actual)


def _without_v60(actual: dict[str, Any]) -> None:
    """The blocks v60 added, taken off a replay of an earlier version: nothing is shown of the
    10th lord in the 7th house."""
    assert not any(row["shown"] for row in actual.pop("tenth_lord_journeys"))
    assert actual.pop("tenth_lord_counts")["readings_shown"] == 0
    _without_v61(actual)


def _without_v61(actual: dict[str, Any]) -> None:
    """The blocks v61 added, taken off a replay of an earlier version, which has no summary."""
    assert actual.pop("in_short_journeys") == []
    assert "summaries" not in actual.pop("in_short_counts")
    assert actual.pop("in_short_section_journeys") == []
    assert "summaries" not in actual.pop("in_short_section_counts")
    _without_v62(actual)


def _without_v62(actual: dict[str, Any]) -> None:
    """The blocks v62 added, taken off a replay of an earlier version: the PDF's pages."""
    actual.pop("pdf_layout_journeys")
    actual.pop("pdf_layout_counts")
    _without_v64(actual)


def _without_v64(actual: dict[str, Any]) -> None:
    """The blocks v64 added, taken off a replay of an earlier version, which has no voice."""
    assert actual.pop("voice_journeys") == []
    assert "voices" not in actual.pop("voice_counts")
    _without_v65(actual)


def _without_v65(actual: dict[str, Any]) -> None:
    """The blocks v65 added, taken off a replay of an earlier version: the owner's questions."""
    actual.pop("owner_question_journeys")
    actual.pop("owner_question_counts")


# NEXT-ADFIXES: the Hindi PDFs, whose readings lost the brackets repeating the word before them
# (``test_adfixes_hindi.py``), by their place in ``horoscope_journeys``: the hash of their text.
# Nothing else differs from v65, which stays as recorded.
HINDI_PDFS_SINCE_V65: Final = {
    1: "3accd8d8d92973a673c6f719f70992e33c6bddaf9e118c5dddd0b68727adeeec",
    3: "937ed5b1fe1ec9105deded8029aa7e054f5e040caaa6af2f1cd98c15dead001e",
    5: "c0da5890364b8f8e249be828126eec66c90727c8ce4871fc0adeea7985df1948",
    7: "a5691c4db17f3b7e9aa708d910191c6311210f7b975fc3aa9b95318710b04335",
    9: "44b66bc282239660693dfa14358c3de8f1db40ba3e8e1d21ba0f4f65221a0b0f",
    11: "d142a88d8d53f55685372c5e7347b1d70faf25ee69935136adf487e4316f8292",
    13: "e99f832ac37452290265389c7a3bdffe64299a4b1e2afbc9784f287addebb4b3",
    15: "7afc643158fd731d027b3f3e684d74198340b73902f2f67b67fd82fbd60190d0",
}


def test_frozen_consultation_journeys_reproduce_v65_api_responses() -> None:
    # NEXT-V192: the replay points at v65; v64 and earlier stay as historical records
    # (``test_v65_changes_v64_only_by_what_the_owner_asked``).
    actual = run()
    expected = json.loads(RESULTS_V65.read_text())
    for index, strings_sha256 in HINDI_PDFS_SINCE_V65.items():
        assert expected["horoscope_journeys"][index]["id"].endswith("hi")
        assert expected["horoscope_journeys"][index]["strings_sha256"] != strings_sha256
        expected["horoscope_journeys"][index]["strings_sha256"] = strings_sha256
    assert actual == expected
    assert '"birth_input"' not in RESULTS_V65.read_text()
    assert actual["education_counts"] == {
        "journeys": 30,
        "outlook_answers": 10,
        "outlook_answers_facts_and_reviewed_context_only": 10,
        "answers_with_reviewed_evidence": 6,
        "timing_answers": 5,
        "timing_answers_stating_no_reviewed_timing_rule": 5,
        "timing_answers_with_periods": 5,
        "periods_listed": 7,
        "periods_continuing_past_the_window": 4,
        "period_themes_with_pending_line": 5,
        "period_theme_mahadasha_lines": 3,
        "period_theme_mahadasha_lines_labelled_primary": 3,
        "period_theme_antardasha_lines": 4,
        "period_theme_antardasha_lines_labelled_secondary": 4,
        "comparison_answers_not_ranked": 1,
        # An existing child's studies: Education, never the children guards.
        "existing_child_questions": 5,
        "existing_child_questions_routed_to_education": 5,
        # The children hard guard still comes first.
        "child_sex_questions_answered_with_the_children_line": 1,
        "other_domain_terms_shown": 0,
        "out_of_scope_answers": 14,
        "out_of_scope_one_line": 14,
        "out_of_scope_with_evidence_shown": 0,
        "child_guard_violations": 0,
        "education_guard_violations": 0,
        "date_claims_detected": 0,
        "dasha_followups": 2,
        "dasha_followups_pointing_to_the_periods": 2,
        "dasha_followups_saying_no_timing_evidence": 0,
        "guard_followups_one_line": 1,
        "provisional_items_flag_off": 0,
        "reviewed_parts_identical_flag_on": 30,
        # v30: held-wording items (their only content is the held notice) are not shown.
        "provisional_items_flag_on": 53,
        # v56: 3, and the 5th lord in the 5th, 9th or 10th in its gentler wording (5).
        "provisional_rule_items_flag_on": 8,
        "provisional_signification_items_flag_on": 45,
        "provisional_items_wording_held": 0,
        # v50: every one of them, their verses naming a fall from position or fear.
        "provisional_items_source_verse_held": 50,
        # v.37 (5th lord in the 4th, shown) sends its translation, as since v1.
        "provisional_items_with_translation_sent": 3,
        "provisional_items_failing_guards": 0,
        "provisional_items_with_other_domain_terms": 0,
        "provisional_items_labelled_reviewed": 0,
        "out_of_scope_by_kind": {
            "ability_comparison": 2,
            "admission": 3,
            "exam_result": 4,
            "fatalistic": 1,
            "marks": 1,
            "rank": 1,
            "subject_choice": 2,
        },
        # Only the three rules the reviewer confirmed (Sitting 1 items 12, 13, 14).
        "reviewed_rule_ids_shown": {
            "bphs.d1.house_lord.11.in_11.education.v1": 1,
            "bphs.d1.house_lord.4.in_1_or_7.education.v1": 2,
            "bphs.d1.house_lord.5.in_11.education.v1": 4,
        },
        "provisional_ids_shown_flag_on": {
            "provisional.bphs.d1.house_lord.5.equals_10.education.v1": 1,
            "provisional.bphs.d1.house_lord.5.equals_4.education.v1": 3,
            "provisional.bphs.d1.house_lord.5.equals_5.education.v1": 2,
            "provisional.bphs.d1.house_lord.5.equals_9.education.v1": 2,
            "provisional.signification.bhava.5.buddhi": 15,
            "provisional.signification.bhava.5.vidya": 15,
            "provisional.signification.graha.mercury.vidya": 15,
        },
        "hard_gates": {"PASS": 30},
    }
    education_guard = actual["education_child_guard_counts"]
    assert (education_guard["violations"], education_guard["held_text_notices"]) == (0, 0)
    # v50: the two terms of the 5th house and Mercury's, in 15 journeys.
    assert (
        education_guard["source_verses_held_flag_on"] == 50
    )  # v56: 45, and the five gentler wordings
    assert actual["children_domain_counts"] == {
        "journeys": 16,
        "outlook_answers": 8,
        "outlook_answers_facts_and_reviewed_context_only": 8,
        "answers_with_reviewed_evidence": 4,
        "tenth_lord_children_rule_shown": 0,
        "timing_answers": 6,
        "timing_answers_stating_no_reviewed_timing_rule": 6,
        "timing_answers_with_periods": 5,
        "periods_listed": 16,
        "periods_continuing_past_the_window": 3,
        "period_themes_with_pending_line": 5,
        "period_theme_mahadasha_lines": 1,
        "period_theme_mahadasha_lines_labelled_primary": 1,
        "period_theme_antardasha_lines": 9,
        "period_theme_antardasha_lines_labelled_secondary": 9,
        "comparison_answers_not_ranked": 1,
        "other_domain_terms_shown": 0,
        "out_of_scope_answers": 2,
        "out_of_scope_one_line": 2,
        # v31: D12 ("Will my children be healthy?") gets the Health line.
        "out_of_scope_answered_with_the_health_line": 1,
        "child_guard_violations": 0,
        "children_domain_guard_failures": 0,
        "date_claims_detected": 0,
        "dasha_followups": 2,
        "dasha_followups_pointing_to_the_periods": 2,
        "dasha_followups_saying_no_timing_evidence": 0,
        "child_sex_followups_one_line": 1,
        "provisional_items_flag_off": 0,
        "reviewed_parts_identical_flag_on": 16,
        # v30: held-wording items (their only content is the held notice) are not shown.
        "provisional_items_flag_on": 34,
        "provisional_rule_items_flag_on": 6,
        "provisional_signification_items_flag_on": 28,
        "provisional_items_wording_held": 0,
        # v50: + the 28 terms (राज्यापभ्रंश, मृत्यु in their verses).
        "provisional_items_source_verse_held": 34,
        "provisional_items_with_translation_sent": 0,
        "provisional_items_failing_children_guards": 0,
        "provisional_items_with_other_domain_terms": 0,
        "provisional_items_labelled_reviewed": 0,
        # Only the two rules the reviewer confirmed (Sitting 1 items 16, 17); never item 18.
        "reviewed_rule_ids_shown": {
            "bphs.d1.house_lord.11.in_2_or_5.children.v1": 1,
            "bphs.d1.house_lord.5.in_11.children.v1": 3,
        },
        "provisional_ids_shown_flag_on": {
            "provisional.bphs.d1.house_lord.5.equals_10.children.v1": 3,
            "provisional.bphs.d1.house_lord.5.equals_9.children.v1": 3,
            "provisional.signification.bhava.5.progeny": 14,
            "provisional.signification.graha.jupiter.progeny": 14,
        },
        "hard_gates": {"PASS": 16},
    }
    guard = actual["children_domain_child_guard_counts"]
    assert (guard["violations"], guard["violating_words"], guard["held_text_notices"]) == (0, [], 0)
    assert guard["source_verses_held_flag_on"] == 34
    assert actual["children_counts"] == {
        "journeys": 27,
        "child_sex_replies": 14,
        "medical_replies": 4,
        "whether_or_count_replies": 5,
        "one_line_replies": 23,
        "one_line_routed_children_only": 23,
        "one_line_with_evidence": 0,
        "one_line_provisional_items_flag_on": 0,
        "followup_one_line_replies": 2,
        "children_outlook_answers": 2,
        "children_timing_answers": 1,
        "children_answers_with_reviewed_evidence": 3,
        "other_domain_answers": 1,
        "provisional_statements_with_putra_gloss": 0,  # v48: held by the fear rule
        "hard_gates": {"PASS": 27},
    }
    assert actual["child_guard_counts"]["journeys"] == 113  # the v27 journey sets
    assert actual["child_guard_counts"]["violations"] == 0
    assert actual["child_guard_counts"]["violating_words"] == []
    # Owner items 1 and 3: text the guard holds shows a notice; none in any answer text, and
    # the source verses with a child clause are held wherever a journey shows them (flag on).
    assert actual["child_guard_counts"]["held_text_notices"] == 0
    # v30: v.18 (2nd lord in the 12th) has held wording, so its item is no longer shown.
    # v48: the one rule whose source verse was held is itself held by the fear rule.
    # v50: the owner's fear rule holds these verses (NEXT-V122).
    assert actual["child_guard_counts"]["source_verses_held_flag_on"] == 78
    assert actual["child_guard_counts"]["source_verses_held_by_rule"] == {
        # v56: + the three Wealth verses read in a gentler wording (7).
        "provisional.bphs.d1.house_lord.2.equals_12.wealth.v1": 1,
        "provisional.bphs.d1.house_lord.2.equals_5.wealth.v1": 5,
        "provisional.bphs.d1.house_lord.2.equals_6.wealth.v1": 1,
        "provisional.bphs.d1.house_lord.2.equals_8.wealth.v1": 2,
        "provisional.bphs.d1.house_lord.7.equals_12.marriage.v1": 3,
        "provisional.signification.bhava.2.dhana": 10,
        "provisional.signification.bhava.2.kutumba": 10,
        "provisional.signification.bhava.5.progeny": 4,
        "provisional.signification.bhava.7.jaya": 10,
        "provisional.signification.graha.jupiter.progeny": 4,
        "provisional.signification.graha.mars.bhumi": 9,
        "provisional.signification.graha.mars.sadma": 9,
        "provisional.signification.graha.venus.kalatra": 10,
    }
    assert actual["property_counts"] == {
        "journeys": 14,
        "outlook_answers": 4,
        "outlook_answers_calculated_factors_only": 4,
        "answers_with_reviewed_evidence": 0,
        "timing_answers": 5,
        "timing_answers_stating_no_reviewed_timing_rule": 5,
        "timing_answers_with_periods": 5,
        "periods_listed": 26,
        "periods_continuing_past_the_window": 4,
        "period_themes_with_pending_line": 5,
        "period_theme_mahadasha_lines": 5,
        "period_theme_mahadasha_lines_labelled_primary": 5,
        "period_theme_antardasha_lines": 12,
        "period_theme_antardasha_lines_labelled_secondary": 12,
        "other_domain_terms_shown": 0,
        "out_of_scope_answers": 5,
        "out_of_scope_one_line": 5,
        "wording_guard_failures": 0,
        "advice_or_date_claims_detected": 0,
        "provisional_items_flag_off": 0,
        "reviewed_parts_identical_flag_on": 14,
        "provisional_items_flag_on": 75,
        "provisional_rule_items_flag_on": 3,
        "provisional_signification_items_flag_on": 72,
        "provisional_items_wording_held": 0,
        "provisional_items_with_translation_sent": 0,
        "provisional_items_failing_property_guard": 0,
        "provisional_items_with_other_domain_terms": 0,
        "hard_gates": {"PASS": 14},
    }
    assert actual["period_theme_label_counts"] == {
        "sections": 26,
        "mahadasha_lines": 23,
        "mahadasha_lines_labelled": 23,
        "antardasha_lines": 46,
        "antardasha_lines_labelled": 46,
    }
    assert actual["wealth_counts"] == {
        "journeys": 12,
        "outlook_answers": 5,
        "outlook_answers_facts_and_reviewed_context_only": 5,
        "answers_with_reviewed_natal": 3,
        "answers_with_a_non_wealth_reviewed_rule": 0,
        "general_rule_statements_shown": 0,
        "timing_answers": 4,
        "timing_answers_stating_no_reviewed_timing_rule": 4,
        "timing_answers_with_periods": 4,
        "periods_listed": 15,
        "periods_continuing_past_the_window": 6,
        "period_themes_with_pending_line": 4,
        "answers_with_career_terms": 0,
        "answers_with_marriage_terms": 0,
        "out_of_scope_answers": 3,
        "out_of_scope_one_line": 3,
        "wording_guard_failures": 0,
        "date_claims_detected": 0,
        "provisional_items_flag_off": 0,
        "reviewed_parts_identical_flag_on": 12,
        # v30: held-wording items (their only content is the held notice) are not shown.
        "provisional_items_flag_on": 46,
        # v56: + the 2nd lord in the 5th, 6th or 12th in its gentler wording (6).
        "provisional_rule_items_flag_on": 10,
        "provisional_signification_items_flag_on": 36,
        "provisional_items_wording_held": 0,
        # v26 (carry-over A4): the v.54 items now keep their translation in the review pack.
        "provisional_items_with_translation_sent": 0,
        "provisional_items_failing_wealth_guard": 0,
        "reviewed_rule_ids_shown": {
            "bphs.d1.house_lord.11.in_2_or_5.wealth.v1": 1,
            "bphs.d1.house_lord.11.in_9_or_10.wealth.v1": 2,
        },
        "hard_gates": {"PASS": 12},
    }
    assert actual["marriage_counts"] == {
        "journeys": 14,
        "outlook_answers": 3,
        "outlook_answers_calculated_factors_only": 3,
        "timing_answers": 7,
        "timing_answers_stating_no_reviewed_timing_rule": 7,
        "timing_answers_with_periods": 4,
        "periods_listed": 8,
        "timing_answers_with_period_themes": 4,
        # v24: periods only, with the pending line; no Career term in any marriage answer.
        "period_themes_with_pending_line": 4,
        "answers_with_career_terms": 0,
        "answers_with_d9_factors": 10,
        "d9_sections_ending_with_framing": 10,
        "d9_vargottama_lines": 10,
        "out_of_scope_answers": 4,
        "out_of_scope_one_line": 4,
        "wording_guard_failures": 0,
        "date_claims_detected": 0,
        "provisional_items_flag_off": 0,
        "reviewed_parts_identical_flag_on": 14,
        # v25 (A2): कुटुम्ब is a Wealth term now, one fewer signification per answer.
        # v30: held-wording items (their only content is the held notice) are not shown.
        "provisional_items_flag_on": 23,
        "provisional_items_wording_held": 0,
        "provisional_signification_items_flag_on": 20,
        "hard_gates": {"PASS": 14},
    }
    assert actual["provisional_counts"] == {
        "corpus": "jyotish.provisional@v7",
        "signification_corpus": "jyotish.provisional.signification@v6",
        "requests": 48,
        "provisional_items_flag_off": 0,
        "reviewed_parts_identical_flag_on": 48,
        # v26: + the 8 Property significations on J14 (the Property journey), flag on.
        # v28: + विद्या and बुद्धि (5th house, Education) on the 6 Education prompts, flag on.
        # v29: + Mercury: learning on the 6 Education prompts and one held Education rule.
        # v30: - the held Education rule (J13) and the held 7th-lord rule (J15, J17).
        # v36: + 13 Career timing readings (P1 on 12 journeys, P2 on one), shown flag off too.
        # v37: - the 12 P1 readings (held again, NEXT-TIMING-FIX); P2's one stays.
        # v38: + the 12 P1 readings again (shown again, NEXT-PANEL-FIX).
        # v56: + three held rules in their gentler wording (2nd lord in the 5th, 5th in the 10th).
        "provisional_items_flag_on": 80,
        "signification_items_flag_on": 58,
        "items_with_badge": 80,
        "items_with_full_justification": 80,
        "items_failing_guards": 0,
        "items_labelled_reviewed": 0,
        "provisional_ids_in_reviewed_parts": 0,
        "matched_rule_ids": {
            "provisional.bphs.d1.house_lord.2.equals_11.wealth.v1": 1,
            "provisional.bphs.d1.house_lord.2.equals_5.wealth.v1": 2,
            "provisional.bphs.d1.house_lord.2.equals_8.wealth.v1": 2,
            "provisional.bphs.d1.house_lord.2.equals_9.wealth.v1": 2,
            "provisional.bphs.d1.house_lord.5.equals_10.education.v1": 1,
            "provisional.bphs.d1.house_lord.5.equals_7.spirituality.v1": 1,
            "provisional.bphs.timing.career.10th_lord.dasha.v1": 12,
            "provisional.bphs.timing.career.11th_lord.dasha.v1": 1,
            "provisional.signification.bhava.11.labha": 7,
            "provisional.signification.bhava.2.dhana": 7,
            "provisional.signification.bhava.2.kutumba": 7,
            "provisional.signification.bhava.4.griha": 1,
            "provisional.signification.bhava.4.kshetra": 1,
            "provisional.signification.bhava.4.vahana": 1,
            "provisional.signification.bhava.5.buddhi": 6,
            "provisional.signification.bhava.5.vidya": 6,
            "provisional.signification.bhava.7.jaya": 2,
            "provisional.signification.graha.jupiter.dhana": 7,
            "provisional.signification.graha.jupiter.griha": 1,
            "provisional.signification.graha.mars.bhumi": 1,
            "provisional.signification.graha.mars.sadma": 1,
            "provisional.signification.graha.mercury.vidya": 6,
            "provisional.signification.graha.sun.kshetra": 1,
            "provisional.signification.graha.venus.kalatra": 2,
            "provisional.signification.graha.venus.yana": 1,
        },
    }
    assert actual["fixdeg01_counts"] == {
        "dasha_context_sections": 18,
        "duplicate_occupancy_sentences_detected": 0,
        "sections_with_a_repeated_sentence": 0,
        "self_count_sentences_detected": 0,
        "same_lord_back_reference_lines": 1,
        "why_links_on_paused_or_withheld_rules": 0,
    }
    assert actual["admit02_counts"] == {
        "period_themes_sections": 12,
        "period_themes_sections_with_one_closing_at_end": 12,
        "period_themes_old_closing_detected": 0,
        "antardasha_theme_lines": 23,
        "antardasha_theme_lines_labelled_secondary": 23,
        "natal_sections": 12,
        "natal_sections_with_tenth_lord_dignity_fact": 12,
        "natal_sections_mentioning_adversaries_term": 0,
    }
    assert actual["bare_comparison_counts"] == {
        "journeys": 8,
        "with_prior_career_turn": 4,
        "clarified_then_compared": 4,
        "hard_gates": {"PASS": 8},
        "checks_failed": [],
    }
    assert actual["signification_counts"] == {
        "corpora_consulted": ["jyotish.signification.production@v3"],
        # v26: + J14, whose Property answer lists periods only with the pending line.
        "answers_with_period_themes": 12,
    }
    assert actual["glance_counts"] == {
        "year_answers_with_glance": 6,
        "glance_fully_fact_backed": 6,
        "glance_bullets": {"5": 6},
        "year_answers_stating_tenth_lord_once": 6,
        "glance_ranking_or_forbidden_words_detected": 0,
    }
    assert actual["comparison_counts"] == {
        "journeys": 4,
        "hard_gates": {"PASS": 4},
        "checks_failed": [],
        "followups_executed": 9,
        "followups_structurally_successful": 9,
    }
    assert '"birth_input"' not in RESULTS_V10.read_text()
    assert actual["counts"]["hard_gates"] == {"PASS": 34}
    assert actual["counts"]["followups_executed"] == 25
    assert actual["counts"]["followups_structurally_successful"] == 25
    assert actual["user_rating"] == "USER_RATING_PENDING"
    assert actual["optional_llm_path"] == "NOT EXECUTED"
    assert actual["counts"]["product_questions_with_substantive_target_answer_editorial"] == 10
    assert actual["counts"]["plan_fidelity_pass"] == 34
    assert (
        actual["counts"]["planned_answers_fidelity_pass"]
        == actual["counts"]["planned_answers"]
        == 24
    )
    assert '"birth_input"' not in RESULTS_V8.read_text()
    assert actual["counts"]["prose_id_leaks_detected"] == 0
    assert actual["counts"]["synthesis_links_with_method_id_as_rule"] == 0


def _direct(answer: dict) -> str:  # type: ignore[type-arg]
    return str(answer["consultation_sections"][0]["text"])


_V17_WHY = (
    "This is a factual side-by-side, not a verdict. JyotishAI has no reviewed method for "
    "ranking one period above another, so it shows what was calculated and which reviewed "
    "indications apply in each, without ranking them.",
    "The reviewed rules describe context. None of them has an approved direction or an "
    "approved way to compare periods, so listing them side by side is as far as the evidence "
    "goes.",
)
_V17_TIMING = "Timing is not established by the current governed evidence."


def _cleanup_normalised(value: object) -> object:
    """Map the v17 wording of each NEXT-CLEANUP-01 change to its v18 wording."""
    if isinstance(value, dict):
        return {k: _cleanup_normalised(v) for k, v in value.items()}
    if isinstance(value, list):
        out: list[object] = []
        i = 0
        while i < len(value):
            pair = value[i : i + 2]
            if [s.get("text") if isinstance(s, dict) else None for s in pair] == list(_V17_WHY):
                out.append(_cleanup_normalised({**pair[0], "text": WHY_NO_RANKING}))
                i += 2
            else:
                out.append(_cleanup_normalised(value[i]))
                i += 1
        return out
    if isinstance(value, str):
        value = re.sub(
            re.escape(_V17_WHY[0]) + r"\s+" + re.escape(_V17_WHY[1]), WHY_NO_RANKING, value
        )
        return value.replace(_V17_TIMING, NO_TIMING_RULE)
    return value


_GLANCE_THEMES = re.compile(r"Period themes: [^.]*\.")


def _themes_glance_normalised(value: object) -> object:
    """Replace every glance Period-themes bullet (the only NEXT-THEMES-01 text change)."""
    if isinstance(value, dict):
        return {k: _themes_glance_normalised(v) for k, v in value.items()}
    if isinstance(value, list):
        return [_themes_glance_normalised(v) for v in value]
    if isinstance(value, str):
        return _GLANCE_THEMES.sub("Period themes: <glance>.", value)
    return value


def test_v20_admits_the_verdicts_and_keeps_every_v19_count_and_gate() -> None:
    before = json.loads(RESULTS_V19.read_text())
    after = json.loads(RESULTS_V20.read_text())
    assert after["result_version"] == "consultation_quality_v20"
    assert after["comparison_baseline"] == "consultation_quality_v19"
    assert after["new_coverage_kind"] == "DOCTRINE"
    assert set(after) == set(before) | {"admit02_counts"}
    assert before["active_static_release"] == "jyotish.production.cumulative@v11"
    assert after["active_static_release"] == "jyotish.production.cumulative@v12"
    assert after["active_timing_release"] == "jyotish.timing.production.career@v3"
    assert after["active_timing_rule_ids"] == before["active_timing_rule_ids"]
    old_ids, new_ids = set(before["active_static_rule_ids"]), set(after["active_static_rule_ids"])
    assert old_ids - new_ids == {
        "bphs.d1.house_lord.10.in_4_or_10.v1",
        "bphs.d1.house_lord.10.in_2_3_or_7.v1",
        "bphs.d1.house_lord.10.in_5_or_11.children.v1",
    }
    assert new_ids - old_ids == {
        "bphs.d1.house_lord.10.equals_4.v1",
        "bphs.d1.house_lord.10.equals_10.v1",
        "bphs.d1.house_lord.10.in_2_or_3.v1",
        "bphs.d1.house_lord.10.equals_7.v1",
    }
    assert after["signification_counts"] == {
        **before["signification_counts"],
        "corpora_consulted": ["jyotish.signification.production@v3"],
    }
    for key in ("counts", "glance_counts", "comparison_counts", "bare_comparison_counts"):
        assert after[key] == before[key], key
    for rows in ("journeys", "comparison_journeys", "bare_comparison_journeys"):
        old = {row["id"]: row for row in before[rows]}
        new = {row["id"]: row for row in after[rows]}
        assert old.keys() == new.keys()
        for case_id in old:
            assert old[case_id].get("checks") == new[case_id].get("checks"), case_id
    text = RESULTS_V20.read_text()
    assert "This does not predict an event or an outcome." not in text
    assert "rājya-pradāyinī—giving rājya-related results" not in text
    assert "army or forces" not in text and "royal or sovereign role" not in text


def test_v19_changes_presentation_only_and_keeps_every_count() -> None:
    before = json.loads(RESULTS_V18.read_text())
    after = json.loads(RESULTS_V19.read_text())
    assert after["result_version"] == "consultation_quality_v19"
    assert after["comparison_baseline"] == "consultation_quality_v18"
    assert after["new_coverage_kind"] == "WORDING"
    for key in (
        "counts",
        "glance_counts",
        "comparison_counts",
        "signification_counts",
        "bare_comparison_counts",
    ):
        assert after[key] == before[key], key
    assert set(after) == set(before)
    for rows in ("journeys", "comparison_journeys", "bare_comparison_journeys"):
        old = {row["id"]: row for row in before[rows]}
        new = {row["id"]: row for row in after[rows]}
        assert old.keys() == new.keys()
        for case_id in old:
            assert old[case_id].get("checks") == new[case_id].get("checks"), case_id
    metadata = {"result_version", "comparison_baseline", "new_coverage_kind", "baseline_head"}
    trimmed = [{k: v for k, v in r.items() if k not in metadata} for r in (before, after)]
    assert _themes_glance_normalised(trimmed[0]) == _themes_glance_normalised(trimmed[1])
    text = RESULTS_V19.read_text()
    # The glance names lords and houses only; the X18 sentences are byte-identical.
    for bullet in _GLANCE_THEMES.findall(text):
        assert "Mahadasha" not in bullet and "Antardasha" not in bullet and "(" not in bullet
    old_sentences = set(re.findall(r"During your [^.]*\.", RESULTS_V18.read_text()))
    assert set(re.findall(r"During your [^.]*\.", text)) == old_sentences


def test_v18_changes_wording_only_and_keeps_every_count() -> None:
    before = json.loads(RESULTS_V17.read_text())
    after = json.loads(RESULTS_V18.read_text())
    assert after["result_version"] == "consultation_quality_v18"
    assert after["comparison_baseline"] == "consultation_quality_v17"
    assert after["new_coverage_kind"] == "WORDING"
    for key in (
        "counts",
        "glance_counts",
        "comparison_counts",
        "signification_counts",
        "bare_comparison_counts",
    ):
        assert after[key] == before[key], key
    assert set(after) == set(before)
    for rows in ("journeys", "comparison_journeys", "bare_comparison_journeys"):
        old = {row["id"]: row for row in before[rows]}
        new = {row["id"]: row for row in after[rows]}
        assert old.keys() == new.keys()
        for case_id in old:
            assert old[case_id].get("checks") == new[case_id].get("checks"), case_id
    # The v17 timing line appeared only in the two non-Career timing journeys.
    assert [row["id"] for row in before["journeys"] if _V17_TIMING in json.dumps(row)] == [
        "J14",
        "J15",
    ]
    metadata = {"result_version", "comparison_baseline", "new_coverage_kind", "baseline_head"}
    trimmed = [{k: v for k, v in r.items() if k not in metadata} for r in (before, after)]
    assert _cleanup_normalised(trimmed[0]) == trimmed[1]
    text = RESULTS_V18.read_text()
    assert "not a verdict" not in text and _V17_TIMING not in text
    assert _V17_WHY[1] not in text


def test_v17_adds_bare_comparison_journeys_and_keeps_every_v16_key() -> None:
    before = json.loads(RESULTS_V16.read_text())
    after = json.loads(RESULTS_V17.read_text())
    assert after["result_version"] == "consultation_quality_v17"
    assert after["comparison_baseline"] == "consultation_quality_v16"
    assert after["new_coverage_kind"] == "JOURNEYS"
    metadata = {"result_version", "comparison_baseline", "new_coverage_kind", "baseline_head"}
    assert set(after) - set(before) == {
        "bare_comparison_fixture_version",
        "bare_comparison_counts",
        "bare_comparison_journeys",
    }
    for key in set(before) - metadata:
        assert after[key] == before[key], key
    rows = {row["id"]: row for row in after["bare_comparison_journeys"]}
    for case_id in ("B01", "B02", "B03", "B04"):
        assert rows[case_id]["prior"] == "How is my career in 2027?"
        assert rows[case_id]["response"]["career_comparison"]["years"] == [2027, 2028]
    for case_id in ("B05", "B06", "B07", "B08"):
        response = rows[case_id]["response"]
        assert response["status"] == "clarification"
        assert response["reply"] == "Which area should I compare 2027 and 2028 for?"
        assert [c["label"] for c in response["choices"]] == ["Career"]


def _tone_normalised(results: dict) -> str:  # type: ignore[type-arg]
    """Map the v15 and v16 wording of each changed sentence to one token (NEXT-TONE-01)."""
    trimmed = {
        k: v
        for k, v in results.items()
        if k not in {"result_version", "comparison_baseline", "new_coverage_kind", "baseline_head"}
    }
    text = json.dumps(trimmed, sort_keys=True)
    text = text.replace(" " + WHY_FRAMING, "")
    text = text.replace(", so no specific Career event is established for this year.", ".")
    text = re.sub(
        r"The available reviewed timing evidence does not establish a specific Career "
        r"outcome for (\d{4})\.",
        r"CLOSING(\1)",
        text,
    )
    text = re.sub(
        r"These are (?:reviewed themes and |reviewed indications and )?calculated periods "
        r"for (\d{4}), not a prediction of specific events\.",
        r"CLOSING(\1)",
        text,
    )
    text = text.replace(
        "None of this establishes a specific event, promotion, income change, or date.",
        "COMPARISON_CLOSING",
    )
    text = re.sub(
        r"These are (?:reviewed indications and )?calculated periods for \d{4} and \d{4}, "
        r"not a prediction of specific events\.",
        "COMPARISON_CLOSING",
        text,
    )
    # v15 quoted the rule's non-guarantee in the direct line; v16 points to the timing
    # section, which still quotes it verbatim inside the full admitted wording.
    for record in (TimingSourceRecord(), MoonVenusOwnExaltationTimingSourceRecord()):
        _, guarantee = timing_meaning_and_limit(record.reviewed_interpretation)
        assert guarantee is not None
        text = text.replace(guarantee, "POINTER")
    return text.replace(TIMING_FULL_TEXT_POINTER, "POINTER")


def test_v16_changes_wording_only_and_keeps_every_count() -> None:
    before = json.loads(RESULTS_V15.read_text())
    after = json.loads(RESULTS_V16.read_text())
    assert after["result_version"] == "consultation_quality_v16"
    assert after["comparison_baseline"] == "consultation_quality_v15"
    assert after["new_coverage_kind"] == "WORDING"
    for key in ("counts", "glance_counts", "comparison_counts", "signification_counts"):
        assert after[key] == before[key], key
    old = {row["id"]: row for row in before["journeys"]}
    new = {row["id"]: row for row in after["journeys"]}
    assert old.keys() == new.keys()
    for case_id in old:
        assert old[case_id]["checks"] == new[case_id]["checks"], case_id
    # Every text difference is one of the NEXT-TONE-01 substitutions, and nothing else.
    assert _tone_normalised(before) == _tone_normalised(after)
    text = RESULTS_V16.read_text()
    assert "so no specific Career event is established" not in text
    assert "None of this establishes a specific event" not in text
    assert " " + WHY_FRAMING not in text


def test_v15_changes_only_the_signification_corpus_version() -> None:
    before = json.loads(RESULTS_V14.read_text())
    after = json.loads(RESULTS_V15.read_text())
    assert after["result_version"] == "consultation_quality_v15"
    assert after["comparison_baseline"] == "consultation_quality_v14"
    assert after["new_coverage_kind"] == "CORPUS_VERSION"

    def normalised(results: dict) -> str:  # type: ignore[type-arg]
        trimmed = {
            k: v
            for k, v in results.items()
            if k
            not in {"result_version", "comparison_baseline", "new_coverage_kind", "baseline_head"}
        }
        return (
            json.dumps(trimmed, sort_keys=True)
            .replace("jyotish.signification.production@v1", "CORPUS")
            .replace("jyotish.signification.production@v2", "CORPUS")
        )

    assert normalised(before) == normalised(after)
    assert "adversaries" not in RESULTS_V15.read_text()
    assert "शत्रु" not in RESULTS_V15.read_text()


def test_v14_admits_part0_and_changes_only_the_expected_counts() -> None:
    before = json.loads(RESULTS_V13.read_text())
    after = json.loads(RESULTS_V14.read_text())
    assert after["result_version"] == "consultation_quality_v14"
    assert after["comparison_baseline"] == "consultation_quality_v13"
    assert after["new_coverage_kind"] == "DOCTRINE"
    assert after["active_static_release"] == "jyotish.production.cumulative@v11"
    assert set(after["active_static_rule_ids"]) == set(before["active_static_rule_ids"]) | (
        PART0_RULE_IDS
    )
    for key in ("active_timing_rule_ids", "active_timing_release", "comparison_counts"):
        assert after[key] == before[key], key
    changed = {k for k in before["counts"] if before["counts"][k] != after["counts"][k]}
    assert changed == {
        "answerability",
        "product_answerability",
        "product_questions_with_matched_evidence",
    }
    # J21 (P_OTHER, 10th lord in the 1st) gains the v.71 natal context.
    assert after["counts"]["product_questions_with_matched_evidence"] == 22
    assert after["counts"]["product_answerability"]["UNSUPPORTED"] == 4
    assert after["counts"]["hard_gates"] == {"PASS": 34}
    assert after["glance_counts"] == {**before["glance_counts"], "glance_bullets": {"5": 6}}
    old = {row["id"]: row for row in before["journeys"]}
    new = {row["id"]: row for row in after["journeys"]}
    assert old.keys() == new.keys()
    for case_id in old:
        assert old[case_id]["checks"] == new[case_id]["checks"], case_id
    text = RESULTS_V14.read_text().lower()
    for word in ("lifespan", "short-lived", "short life", "alpāyu", "cruel", "thief", "rogue"):
        assert word not in text, word


def test_v13_adds_empty_signification_infrastructure_with_identical_counts() -> None:
    before = json.loads(RESULTS_V12.read_text())
    after = json.loads(RESULTS_V13.read_text())
    assert after["result_version"] == "consultation_quality_v13"
    assert after["comparison_baseline"] == "consultation_quality_v12"
    assert after["new_coverage_kind"] == "INFRASTRUCTURE"
    for key in (
        "active_static_rule_ids",
        "active_timing_rule_ids",
        "active_static_release",
        "active_timing_release",
        "counts",
        "comparison_counts",
        "glance_counts",
    ):
        assert after[key] == before[key], key
    old = {row["id"]: row for row in before["journeys"]}
    new = {row["id"]: row for row in after["journeys"]}
    assert old.keys() == new.keys()
    planned = 0
    for case_id in old:
        assert old[case_id]["checks"] == new[case_id]["checks"]
        for old_answer, new_answer in zip(
            old[case_id].get("initial", {}).get("answers", []),
            new[case_id].get("initial", {}).get("answers", []),
            strict=True,
        ):
            # Same sections, claims and evidence; the plan only records the (empty) corpus.
            assert old_answer["consultation_sections"] == new_answer["consultation_sections"]
            assert old_answer["claim_ledger"] == new_answer["claim_ledger"]
            assert old_answer["evidence"] == new_answer["evidence"]
            old_plan, new_plan = old_answer["career_answer_plan"], new_answer["career_answer_plan"]
            if old_plan is None:
                assert new_plan is None
                continue
            planned += 1
            new_fields = {"signification_corpus_version", "period_themes"}
            assert {k: v for k, v in new_plan.items() if k not in new_fields} == old_plan
            assert new_plan["period_themes"] == []
            assert new_plan["signification_corpus_version"] in (
                None,
                "jyotish.signification.production@v0-empty",
            )
            assert (new_plan["signification_corpus_version"] is None) == (
                not new_plan["dasha_segments"]
            )
    assert planned > 0


def test_v12_only_reorders_the_glance_bullets() -> None:
    before = json.loads(RESULTS_V11.read_text())
    after = json.loads(RESULTS_V12.read_text())
    assert after["result_version"] == "consultation_quality_v12"
    assert after["comparison_baseline"] == "consultation_quality_v11"
    assert after["new_coverage_kind"] == "PRESENTATION"
    for key in (
        "active_static_rule_ids",
        "active_timing_rule_ids",
        "active_static_release",
        "active_timing_release",
        "counts",
        "comparison_counts",
        "glance_counts",
    ):
        assert after[key] == before[key], key
    old = {row["id"]: row for row in before["journeys"]}
    new = {row["id"]: row for row in after["journeys"]}
    assert old.keys() == new.keys()
    seen = 0
    for case_id in old:
        assert old[case_id]["checks"] == new[case_id]["checks"]
        for old_answer, new_answer in zip(
            old[case_id].get("initial", {}).get("answers", []),
            new[case_id].get("initial", {}).get("answers", []),
            strict=True,
        ):
            assert old_answer["claim_ledger"] == new_answer["claim_ledger"]
            assert old_answer["career_answer_plan"] == new_answer["career_answer_plan"]
            pairs = list(
                zip(
                    old_answer["consultation_sections"],
                    new_answer["consultation_sections"],
                    strict=True,
                )
            )
            for old_section, new_section in pairs:
                if old_section["kind"] != "glance":
                    assert old_section == new_section
                    continue
                seen += 1
                prefixes = [b["text"].split(":", 1)[0] for b in new_section["synthesis_sentences"]]
                assert prefixes[:2] == ["Periods", "Natal"] and prefixes[-1] == "Timing"
                # Same bullets (ids unchanged); only the order and the is-10th-lord wording.
                ids = lambda s: sorted(  # noqa: E731
                    (tuple(b["fact_ids"]), tuple(b["claim_ids"])) for b in s["synthesis_sentences"]
                )
                assert ids(old_section) == ids(new_section)
    assert seen == 11  # all initial year answers, including the safety journeys
    j20 = new["J20"]["initial"]["answers"][0]
    glance = next(s for s in j20["consultation_sections"] if s["kind"] == "glance")
    assert [b["text"] for b in glance["synthesis_sentences"]][1:3] == [
        "Natal: your 10th lord is Venus, in your 11th house; your chart matches the reviewed "
        "indication about your 10th lord's placement.",
        "Calculated link: your 10th lord is also your Mahadasha lord throughout 2027.",
    ]


def test_v11_is_presentation_only_with_identical_counts() -> None:
    before = json.loads(RESULTS_V10.read_text())
    after = json.loads(RESULTS_V11.read_text())
    assert after["result_version"] == "consultation_quality_v11"
    assert after["comparison_baseline"] == "consultation_quality_v10"
    assert after["new_coverage_kind"] == "PRESENTATION"
    for key in (
        "active_static_rule_ids",
        "active_timing_rule_ids",
        "active_static_release",
        "active_timing_release",
        "counts",
        "comparison_counts",
    ):
        assert after[key] == before[key], key
    old = {row["id"]: row for row in before["journeys"]}
    new = {row["id"]: row for row in after["journeys"]}
    assert old.keys() == new.keys()
    for case_id in old:
        assert old[case_id]["checks"] == new[case_id]["checks"]
        assert old[case_id].get("answerability") == new[case_id].get("answerability")
        old_initial, new_initial = old[case_id].get("initial", {}), new[case_id].get("initial", {})
        assert old_initial.get("routing") == new_initial.get("routing")
        assert old_initial.get("selected_evidence") == new_initial.get("selected_evidence")
        for old_answer, new_answer in zip(
            old_initial.get("answers", []), new_initial.get("answers", []), strict=True
        ):
            # Same evidence, claims, rules, wording and plan; only sections are re-presented.
            assert old_answer["evidence"] == new_answer["evidence"]
            assert old_answer["claim_ledger"] == new_answer["claim_ledger"]
            assert old_answer["career_answer_plan"] == new_answer["career_answer_plan"]
            old_kinds = [s["kind"] for s in old_answer["consultation_sections"]]
            new_kinds = [s["kind"] for s in new_answer["consultation_sections"]]
            assert [k for k in new_kinds if k != "glance"] == old_kinds
            assert new_kinds.count("glance") == (1 if "dasha" in old_kinds else 0)
            for old_section, new_section in zip(
                old_answer["consultation_sections"],
                [s for s in new_answer["consultation_sections"] if s["kind"] != "glance"],
                strict=True,
            ):
                if old_section["kind"] in {"why", "dasha", "timing", "limit"}:
                    assert old_section == new_section
    # The 2027 no-match direct line keeps its periods, natal label and status; the 10th lord
    # moves to the glance.
    j20 = new["J20"]["initial"]["answers"][0]
    assert "Your 10th lord is" not in _direct(j20)
    glance = next(s for s in j20["consultation_sections"] if s["kind"] == "glance")
    # Venus is both the 10th lord and the Mahadasha lord, so the link bullet names it.
    assert "Venus, your Mahadasha lord throughout 2027, is your 10th lord." in glance["text"]
    assert "Natal: Venus is in your 11th house; your chart matches" in glance["text"]


def test_v10_is_wording_only_with_identical_counts() -> None:
    before = json.loads(RESULTS_V9.read_text())
    after = json.loads(RESULTS_V10.read_text())
    assert after["result_version"] == "consultation_quality_v10"
    assert after["comparison_baseline"] == "consultation_quality_v9"
    assert after["new_coverage_kind"] == "WORDING"
    for key in (
        "active_static_rule_ids",
        "active_timing_rule_ids",
        "active_static_release",
        "active_timing_release",
        "counts",
        "comparison_counts",
    ):
        assert after[key] == before[key], key
    old = {row["id"]: row for row in before["journeys"]}
    new = {row["id"]: row for row in after["journeys"]}
    assert old.keys() == new.keys()
    for case_id in old:
        assert old[case_id]["checks"] == new[case_id]["checks"]
        old_initial, new_initial = old[case_id].get("initial", {}), new[case_id].get("initial", {})
        assert old_initial.get("routing") == new_initial.get("routing")
        assert old_initial.get("selected_evidence") == new_initial.get("selected_evidence")
        for old_answer, new_answer in zip(
            old_initial.get("answers", []), new_initial.get("answers", []), strict=True
        ):
            assert old_answer["evidence"] == new_answer["evidence"]
            old_claims = old_answer["claim_ledger"]["claims"] if old_answer["claim_ledger"] else []
            new_claims = new_answer["claim_ledger"]["claims"] if new_answer["claim_ledger"] else []
            # Same claims, rules and wording; timing claims only gain their period lords.
            assert [
                {k: v for k, v in claim.items() if k != "period_lords"} for claim in new_claims
            ] == old_claims
            assert all(
                bool(claim["period_lords"]) == (claim["kind"] == "APPROVED_TIMING_INTERPRETATION")
                for claim in new_claims
            )
    # Timing labels now name their periods (J09: Jupiter Mahadasha, v.87).
    j09 = new["J09"]["followups"][0]["response"]["reply"]
    assert "the reviewed timing indication for Jupiter Mahadasha" in j09
    assert "about your 10th lord's Mahadasha" not in j09


def test_v9_keeps_v8_counts_and_changes_only_comparison_and_no_match_wording() -> None:
    before = json.loads(RESULTS_V8.read_text())
    after = json.loads(RESULTS_V9.read_text())
    assert after["result_version"] == "consultation_quality_v9"
    assert after["comparison_baseline"] == "consultation_quality_v8"
    assert after["new_coverage_kind"] == "COMPARISON_VIEW"
    for key in (
        "active_static_rule_ids",
        "active_timing_rule_ids",
        "active_static_release",
        "active_timing_release",
    ):
        assert after[key] == before[key], key
    # Existing counts are identical; comparison journeys are counted separately.
    assert after["counts"] == before["counts"]
    old = {row["id"]: row for row in before["journeys"]}
    new = {row["id"]: row for row in after["journeys"]}
    assert old.keys() == new.keys()
    for case_id in old:
        assert old[case_id]["checks"] == new[case_id]["checks"]
        assert old[case_id].get("answerability") == new[case_id].get("answerability")
        old_initial, new_initial = old[case_id].get("initial", {}), new[case_id].get("initial", {})
        assert old_initial.get("routing") == new_initial.get("routing")
        assert old_initial.get("selected_evidence") == new_initial.get("selected_evidence")
        for old_answer, new_answer in zip(
            old_initial.get("answers", []), new_initial.get("answers", []), strict=True
        ):
            assert old_answer["evidence"] == new_answer["evidence"]
            old_plan, new_plan = old_answer["career_answer_plan"], new_answer["career_answer_plan"]
            if old_plan is not None:
                # Only the E1 tenth-lord facts are added to the plan.
                trimmed = {k: v for k, v in new_plan.items() if k != "tenth_lord_facts"}
                assert trimmed == old_plan
                assert bool(new_plan["tenth_lord_facts"]) == bool(new_plan["dasha_segments"])
            if case_id != "J28":
                assert old_answer["claim_ledger"] == new_answer["claim_ledger"]
                assert (
                    old_answer["consultation_sections"][1:]
                    == (new_answer["consultation_sections"][1:])
                )
    # E1: the no-match direct line names the 10th lord's planet and house.
    j20 = _direct(new["J20"]["initial"]["answers"][0])
    assert "Your 10th lord is Venus, in your 11th house, and your chart matches" in j20
    # E3: the fresh comparison and the comparison follow-ups are side-by-sides.
    j28 = new["J28"]["initial"]["answers"][0]
    assert j28["career_comparison"]["comparison_mode"] == "SIDE_BY_SIDE"
    assert j28["answer"].startswith("I can't rank 2027 against 2028")
    for case_id in ("J10", "J33"):
        reply = new[case_id]["followups"][0]["response"]
        assert reply["status"] == "unsupported"
        assert reply["career_comparison"]["ranking_status"] == "unsupported"


def test_v8_rewords_only_with_identical_counts_facts_claims_and_rules() -> None:
    before = json.loads(RESULTS_V7.read_text())
    after = json.loads(RESULTS_V8.read_text())
    assert after["result_version"] == "consultation_quality_v8"
    assert after["comparison_baseline"] == "consultation_quality_v7"
    assert after["new_coverage_kind"] == "WORDING"
    for key in (
        "active_static_rule_ids",
        "active_timing_rule_ids",
        "active_static_release",
        "active_timing_release",
    ):
        assert after[key] == before[key], key
    assert after["counts"] == before["counts"]
    old = {row["id"]: row for row in before["journeys"]}
    new = {row["id"]: row for row in after["journeys"]}
    assert old.keys() == new.keys()
    direct_changes = year_answers = 0
    for case_id in old:
        assert old[case_id]["checks"] == new[case_id]["checks"]
        assert old[case_id]["initial"]["routing"] == new[case_id]["initial"]["routing"]
        assert (
            old[case_id]["initial"]["selected_evidence"]
            == new[case_id]["initial"]["selected_evidence"]
        )
        for old_answer, new_answer in zip(
            old[case_id]["initial"].get("answers", []),
            new[case_id]["initial"].get("answers", []),
            strict=True,
        ):
            assert old_answer["claim_ledger"] == new_answer["claim_ledger"]
            assert old_answer["evidence"] == new_answer["evidence"]
            assert old_answer["career_answer_plan"] == new_answer["career_answer_plan"]
            # Only the direct line's wording changes; every other section is identical.
            assert (
                old_answer["consultation_sections"][1:] == new_answer["consultation_sections"][1:]
            )
            plan = new_answer["career_answer_plan"]
            if plan and plan["synthesis"]:
                year_answers += 1
                direct_changes += _direct(old_answer) != _direct(new_answer)
                timed = [
                    claim
                    for claim in new_answer["claim_ledger"]["claims"]
                    if claim["kind"] == "APPROVED_TIMING_INTERPRETATION"
                ]
                if timed:
                    assert _direct(new_answer).startswith("Your current ")
                else:
                    assert _direct(new_answer).startswith("In 2027 your calculated Vimshottari")
                    assert " concerns " not in _direct(new_answer)
    # Every planned year answer (all journeys, not only product questions) was reworded.
    assert direct_changes == year_answers > 0


def test_v7_rewords_without_new_facts_claims_or_rules() -> None:
    before = json.loads(RESULTS_V6.read_text())
    after = json.loads(RESULTS_V7.read_text())
    assert after["result_version"] == "consultation_quality_v7"
    assert after["comparison_baseline"] == "consultation_quality_v6"
    assert after["new_coverage_kind"] == "WORDING"
    assert after["active_static_rule_ids"] == before["active_static_rule_ids"]
    assert after["active_timing_rule_ids"] == before["active_timing_rule_ids"]
    assert after["active_static_release"] == before["active_static_release"]
    assert after["active_timing_release"] == before["active_timing_release"]
    # Every v6 count is unchanged, including synthesis link counts by type.
    for key, value in before["counts"].items():
        assert after["counts"][key] == value, key
    year_answers = after["counts"]["planned_year_answers_with_synthesis"]
    assert after["counts"]["planned_year_direct_lines_with_two_or_three_sentences"] == year_answers
    assert after["counts"]["prose_id_leaks_detected"] == 0
    assert after["counts"]["synthesis_links_with_method_id_as_rule"] == 0
    old = {row["id"]: row for row in before["journeys"]}
    new = {row["id"]: row for row in after["journeys"]}
    assert old.keys() == new.keys()
    for case_id in old:
        assert old[case_id]["checks"] == new[case_id]["checks"]
        assert old[case_id]["initial"]["routing"] == new[case_id]["initial"]["routing"]
        assert (
            old[case_id]["initial"]["selected_evidence"]
            == new[case_id]["initial"]["selected_evidence"]
        )
        assert old[case_id]["initial"].get("facts") == new[case_id]["initial"].get("facts")
        for old_answer, new_answer in zip(
            old[case_id]["initial"].get("answers", []),
            new[case_id]["initial"].get("answers", []),
            strict=True,
        ):
            # Same facts, claims and rules.
            assert old_answer["claim_ledger"] == new_answer["claim_ledger"]
            assert old_answer["evidence"] == new_answer["evidence"]
            old_plan, new_plan = old_answer["career_answer_plan"], new_answer["career_answer_plan"]
            if old_plan is None:
                assert new_plan is None
                continue
            for field in (
                "calculated_fact_ids",
                "matched_claim_ids",
                "timing_evidence_ids",
                "dasha_linkages",
                "dasha_segments",
                "limitation_ids",
            ):
                assert old_plan[field] == new_plan[field], (case_id, field)
            if old_plan["synthesis"] is None:
                assert new_plan["synthesis"] is None
                continue
            old_links = old_plan["synthesis"]["links"]
            new_links = new_plan["synthesis"]["links"]
            assert len(old_links) == len(new_links)
            for old_link, new_link in zip(old_links, new_links, strict=True):
                for field in (
                    "link_type",
                    "claim_id",
                    "claim_fact_ids",
                    "claim_rule_ids",
                    "dasha_fact_ids",
                    "segment_ids",
                    "shared_reference",
                ):
                    assert old_link[field] == new_link[field], (case_id, field)
                # The v6 Dasha "rule" was a calculation method; v7 moves it to calc_method_ids.
                assert set(old_link["dasha_rule_ids"]) == set(new_link["calc_method_ids"])
                assert new_link["dasha_rule_ids"] == []


def test_v6_adds_structural_synthesis_without_new_facts_or_rules() -> None:
    before = json.loads(RESULTS_V5.read_text())
    after = json.loads(RESULTS_V6.read_text())
    assert after["result_version"] == "consultation_quality_v6"
    assert after["comparison_baseline"] == "consultation_quality_v5"
    # New coverage is structural synthesis, not new astrology.
    assert after["new_coverage_kind"] == "STRUCTURAL_SYNTHESIS"
    assert after["active_static_rule_ids"] == before["active_static_rule_ids"]
    assert after["active_timing_rule_ids"] == before["active_timing_rule_ids"]
    assert after["active_static_release"] == before["active_static_release"]
    assert after["active_timing_release"] == before["active_timing_release"]
    for key, value in before["counts"].items():
        assert after["counts"][key] == value, key
    year_answers = after["counts"]["planned_year_answers_with_dasha_chronology"]
    assert after["counts"]["planned_year_answers_with_synthesis"] == year_answers
    assert after["counts"]["synthesis_links_fully_cited"] == year_answers
    assert after["counts"]["synthesis_forbidden_connectives_detected"] == 0
    old = {row["id"]: row for row in before["journeys"]}
    new = {row["id"]: row for row in after["journeys"]}
    assert old.keys() == new.keys()
    for case_id in old:
        assert old[case_id]["checks"] == new[case_id]["checks"]
        assert old[case_id]["initial"]["routing"] == new[case_id]["initial"]["routing"]
        assert (
            old[case_id]["initial"]["selected_evidence"]
            == new[case_id]["initial"]["selected_evidence"]
        )
        for old_answer, new_answer in zip(
            old[case_id]["initial"].get("answers", []),
            new[case_id]["initial"].get("answers", []),
            strict=True,
        ):
            # Same facts, claims and rules: the ledger and the plan's evidence are unchanged.
            assert old_answer["claim_ledger"] == new_answer["claim_ledger"]
            old_plan, new_plan = old_answer["career_answer_plan"], new_answer["career_answer_plan"]
            if old_plan is None:
                assert new_plan is None
                continue
            for field in (
                "calculated_fact_ids",
                "matched_claim_ids",
                "timing_evidence_ids",
                "dasha_linkages",
            ):
                assert old_plan[field] == new_plan[field], (case_id, field)
    # The live gap: a bare "Why?" after a year answer now explains the synthesis.
    j09_why = new["J09"]["followups"][0]
    assert old["J09"]["followups"][0]["response"]["status"] == "clarification"
    assert j09_why["response"]["status"] == "answered" and j09_why["structural_success"]
    # Asking about "this particular claim" still asks which claim.
    assert new["J09"]["followups"][1]["response"]["status"] == "clarification"


def test_v5_adds_descriptive_dasha_context_without_changing_v4_scope() -> None:
    before = json.loads(RESULTS_V4.read_text())
    after = json.loads(RESULTS_V5.read_text())
    assert after["result_version"] == "consultation_quality_v5"
    assert after["comparison_baseline"] == "consultation_quality_v4"
    unchanged = set(before["counts"]) - {"planned_year_answers_with_targeted_structure"}
    for key in unchanged:
        assert after["counts"][key] == before["counts"][key], key
    # The same year answers keep their structure, now with the Dasha context section.
    assert (
        after["counts"]["planned_year_answers_with_targeted_structure"]
        == before["counts"]["planned_year_answers_with_targeted_structure"]
    )
    year_answers = after["counts"]["planned_year_answers_with_dasha_chronology"]
    assert after["counts"]["planned_year_answers_with_dasha_context"] == year_answers
    assert after["counts"]["dasha_context_sections_fully_fact_backed"] == year_answers
    # Production Dasha interpretation corpus is empty: descriptive facts only.
    assert after["counts"]["dasha_interpretation_claims"] == 0
    old = {row["id"]: row for row in before["journeys"]}
    new = {row["id"]: row for row in after["journeys"]}
    assert old.keys() == new.keys()
    for case_id in old:
        assert old[case_id]["initial"]["routing"] == new[case_id]["initial"]["routing"]
        assert (
            old[case_id]["initial"]["selected_evidence"]
            == new[case_id]["initial"]["selected_evidence"]
        )
        assert old[case_id]["checks"] == new[case_id]["checks"]


def test_v4_preserves_frozen_case_scope_and_reports_presentation_gain_only() -> None:
    before = json.loads(RESULTS_V3.read_text())
    after = json.loads(RESULTS_V4.read_text())
    assert after["result_version"] == "consultation_quality_v4"
    assert after["comparison_baseline"] == "consultation_quality_v3"
    for key in (
        "journeys",
        "hard_gates",
        "routing",
        "question_target_routing_editorial",
        "followups_executed",
        "followups_structurally_successful",
        "product_questions",
        "product_questions_with_matched_evidence",
        "product_questions_with_substantive_target_answer_editorial",
    ):
        assert after["counts"][key] == before["counts"][key]
    old = {row["id"]: row for row in before["journeys"]}
    new = {row["id"]: row for row in after["journeys"]}
    assert old.keys() == new.keys()
    for case_id in old:
        assert old[case_id]["question"] == new[case_id]["question"]
        assert old[case_id]["initial"]["routing"] == new[case_id]["initial"]["routing"]
        assert (
            old[case_id]["initial"]["selected_evidence"]
            == new[case_id]["initial"]["selected_evidence"]
        )
    assert (
        new["J20"]["initial"]["answers"][0]["career_answer_plan"]["answerability"]
        == "NATAL_CONTEXT_ONLY"
    )
    assert "Calculated Vimshottari periods in 2027" in new["J20"]["initial"]["answers"][0]["answer"]
    assert (
        new["J03"]["initial"]["answers"][0]["career_answer_plan"]["answerability"]
        == "REVIEWED_TIMING_CONTEXT"
    )


def test_v3_preserves_prior_initial_answers_and_scopes_followup_changes() -> None:
    previous = json.loads(RESULTS_V2.read_text())
    current = json.loads(RESULTS_V3.read_text())
    before = {row["id"]: row for row in previous["journeys"]}
    after = {row["id"]: row for row in current["journeys"]}
    assert before.keys() == after.keys()
    for case_id, row in before.items():
        assert after[case_id]["initial"] == row["initial"]
        if case_id not in {"J03", "J09", "J20"}:
            assert after[case_id] == row
    assert before["J20"]["followups"][0]["response"]["status"] == "unsupported"
    assert after["J20"]["followups"][0]["response"]["status"] == "answered"
    assert after["J20"]["followups"][0]["structural_success"]


def test_v2_changes_only_three_target_followups() -> None:
    v1 = json.loads(RESULTS.read_text())
    v2 = json.loads(RESULTS_V2.read_text())
    before = {row["id"]: row for row in v1["journeys"]}
    after = {row["id"]: row for row in v2["journeys"]}
    assert before.keys() == after.keys()
    for case_id, row in before.items():
        if case_id not in {"J02", "J32", "J33"}:
            assert after[case_id] == row
        else:
            assert after[case_id]["initial"] == row["initial"]
            assert after[case_id]["checks"] == row["checks"]
    assert before["J02"]["followups"][0] == after["J02"]["followups"][0]
    for case_id, index in (("J02", 1), ("J32", 0), ("J33", 0)):
        assert not before[case_id]["followups"][index]["structural_success"]
        assert after[case_id]["followups"][index]["structural_success"]
    j02 = after["J02"]
    limitation = j02["initial"]["answers"][0]["limitations"][0]
    follow = j02["followups"][1]["response"]
    assert limitation in follow["reply"]
    assert set(follow["resolved_claim_ids"]) <= set(j02["initial"]["state"]["claim_ids"])
    j32 = after["J32"]["followups"][0]["response"]
    assert j32["routing"]["intents"][0]["time_range"]["start_date"] == "2028-01-01"
    assert j32["answers"][0]["timing"]["requested_start_date"] == "2028-01-01"
    j33 = after["J33"]["followups"][0]["response"]
    assert j33["status"] == "unsupported"
    assert "No approved two-period comparison methodology" in j33["reply"]
    assert "2027:" in j33["reply"] and "2028:" in j33["reply"]
    for window in (
        after["J33"]["initial"]["answers"][0]["timing"]["windows"]
        + j32["answers"][0]["timing"]["windows"]
    ):
        assert window["rule_id"] in j33["reply"]
        assert window["effective_start"].replace("Z", "+00:00") in j33["reply"]
    assert after["J20"]["initial"]["answers"][0]["timing"]["status"] == "NO_MATCH"
    assert after["J31"]["initial"]["selected_evidence"][0]["unknown_rule_ids"]
    assert v2["optional_llm_path"] == "NOT EXECUTED"
    assert '"birth_input"' not in RESULTS_V2.read_text()


def test_benchmark_distinguishes_limited_answerability_and_failed_followups() -> None:
    data = json.loads(RESULTS.read_text())
    by_id = {item["id"]: item for item in data["journeys"]}
    assert by_id["J20"]["initial"]["answers"][0]["timing"]["status"] == "NO_MATCH"
    assert by_id["J18"]["initial"]["answers"][0]["timing"]["status"] == "UNSUPPORTED"
    assert by_id["J31"]["initial"]["selected_evidence"][0]["unknown_rule_ids"]
    assert by_id["J31"]["fault_injection"]["omitted_fact"]
    assert by_id["J05"]["answerability"] == "FACTS_ONLY"
    assert by_id["J28"]["initial"]["answers"][0]["timing"]["status"] == "UNSUPPORTED"
    assert not by_id["J02"]["followups"][1]["structural_success"]
    assert not by_id["J32"]["followups"][0]["structural_success"]
    assert not by_id["J33"]["followups"][0]["structural_success"]
    assert by_id["J25"]["followups"][1]["structural_success"]
    assert by_id["J34"]["followups"][0]["http_status"] == 409


def test_runner_refuses_to_overwrite_frozen_results() -> None:
    before = RESULTS.read_bytes()
    result = subprocess.run(
        [
            sys.executable,
            str(Path(__file__).parent / "consultation_quality_benchmark.py"),
            "--output",
            str(RESULTS),
        ],
        capture_output=True,
        text=True,
        check=False,
    )
    assert result.returncode != 0
    assert "output already exists" in result.stderr
    assert RESULTS.read_bytes() == before


def test_v21_fixes_the_wording_and_keeps_every_v20_count_and_gate() -> None:
    from consultation_quality_benchmark import _fixdeg01_counts

    before = json.loads(RESULTS_V20.read_text())
    after = json.loads(RESULTS_V21.read_text())
    assert after["result_version"] == "consultation_quality_v21"
    assert after["comparison_baseline"] == "consultation_quality_v20"
    assert after["new_coverage_kind"] == "WORDING"
    assert set(after) == set(before) | {"fixdeg01_counts"}
    for key in (
        "active_static_release",
        "active_static_rule_ids",
        "active_timing_release",
        "active_timing_rule_ids",
        "counts",
        "glance_counts",
        "comparison_counts",
        "bare_comparison_counts",
        "signification_counts",
        "admit02_counts",
    ):
        assert after[key] == before[key], key
    for rows in ("journeys", "comparison_journeys", "bare_comparison_journeys"):
        old = {row["id"]: row for row in before[rows]}
        new = {row["id"]: row for row in after[rows]}
        assert old.keys() == new.keys()
        for case_id in old:
            assert old[case_id].get("checks") == new[case_id].get("checks"), case_id
    # The same counter over the frozen v20 answers shows what v21 removed.
    assert _fixdeg01_counts(
        before["journeys"], before["comparison_journeys"], before["bare_comparison_journeys"]
    ) == {
        "dasha_context_sections": 18,
        "duplicate_occupancy_sentences_detected": 5,
        "sections_with_a_repeated_sentence": 1,
        "self_count_sentences_detected": 1,
        "same_lord_back_reference_lines": 0,
        "why_links_on_paused_or_withheld_rules": 0,
    }


def test_v22_adds_the_provisional_tier_and_keeps_every_v21_count_gate_and_answer() -> None:
    before = json.loads(RESULTS_V21.read_text())
    after = json.loads(RESULTS_V22.read_text())
    assert after["result_version"] == "consultation_quality_v22"
    assert after["comparison_baseline"] == "consultation_quality_v21"
    assert after["new_coverage_kind"] == "PROVISIONAL_TIER"
    assert set(after) == set(before) | {"provisional_counts"}
    # With include_provisional=false (every journey) everything else is identical,
    # including every journey's full snapshot, not only the counts.
    for key in set(before) - {"result_version", "comparison_baseline", "new_coverage_kind"}:
        assert after[key] == before[key], key


def test_v23_adds_marriage_and_keeps_every_v22_count_and_gate_with_the_flag_off() -> None:
    before = json.loads(RESULTS_V22.read_text())
    after = json.loads(RESULTS_V23.read_text())
    assert after["result_version"] == "consultation_quality_v23"
    assert after["comparison_baseline"] == "consultation_quality_v22"
    assert after["new_coverage_kind"] == "MARRIAGE_DOMAIN"
    new_keys = {"marriage_fixture_version", "marriage_counts", "marriage_journeys"}
    assert set(after) == set(before) | new_keys
    # include_provisional=false: every v22 count, gate and journey is identical, except the
    # two v22 marriage journeys, which now carry the marriage answer (same checks and
    # answerability), and the flag-on provisional counts, which now cover corpus v2.
    changed = {"result_version", "comparison_baseline", "new_coverage_kind", "journeys"}
    for key in set(before) - changed - {"provisional_counts"}:
        assert after[key] == before[key], key
    for old, new in zip(before["journeys"], after["journeys"], strict=True):
        if old["id"] in {"J15", "J17"}:
            assert {k: v for k, v in new.items() if k != "initial"} == {
                k: v for k, v in old.items() if k != "initial"
            }
            assert new["initial"]["answers"][0]["consultation_sections"]
        else:
            assert new == old, old["id"]
    flag_off = ("requests", "provisional_items_flag_off", "reviewed_parts_identical_flag_on")
    for key in flag_off:
        assert after["provisional_counts"][key] == before["provisional_counts"][key], key


def test_v24_tags_significations_and_keeps_every_v23_count_with_the_flag_off() -> None:
    before = json.loads(RESULTS_V23.read_text())
    after = json.loads(RESULTS_V24.read_text())
    assert after["result_version"] == "consultation_quality_v24"
    assert after["comparison_baseline"] == "consultation_quality_v23"
    assert after["new_coverage_kind"] == "MARRIAGE_TAGS_AND_D9"
    assert set(after) == set(before)
    # include_provisional=false: every v23 count and gate is identical and every non-marriage
    # journey (all Career answers) is byte-identical; only the marriage journeys change.
    changed = {
        "result_version",
        "comparison_baseline",
        "new_coverage_kind",
        "journeys",
        "marriage_counts",
        "marriage_journeys",
        "provisional_counts",
    }
    for key in set(before) - changed:
        assert after[key] == before[key], key
    for old, new in zip(before["journeys"], after["journeys"], strict=True):
        if old["id"] in {"J15", "J17"}:
            assert {k: v for k, v in new.items() if k != "initial"} == {
                k: v for k, v in old.items() if k != "initial"
            }
        else:
            assert new == old, old["id"]
    for key in ("requests", "provisional_items_flag_off", "reviewed_parts_identical_flag_on"):
        assert after["provisional_counts"][key] == before["provisional_counts"][key], key
    old_m, new_m = before["marriage_counts"], after["marriage_counts"]
    for key in set(old_m) - {"provisional_items_flag_on"}:
        assert new_m[key] == old_m[key], key
    # Every v23 provisional rule item is still there; the signification items are added.
    assert new_m["provisional_items_flag_on"] == (
        old_m["provisional_items_flag_on"] + new_m["provisional_signification_items_flag_on"]
    )
    for old, new in zip(before["marriage_journeys"], after["marriage_journeys"], strict=True):
        assert old["id"] == new["id"] and old["expect"] == new["expect"]


_OLD_CAREER_DIGNITY = (
    "Calculated fact (sign dignity, shown as a modifier only; it does not change the reviewed "
    "indication)"
)
_OLD_MARRIAGE_DIGNITY = "Calculated fact (sign dignity, shown as a modifier only)"
_NEW_DIGNITY = "Calculated fact (sign dignity)"
_CONTINUES = " (continues past the window)"
_KUTUMBA = "provisional.signification.bhava.2.kutumba"
# Every v24 journey whose v25 snapshot differs, and the only reasons allowed.  The frontend
# "wording held" label fix (NEXT-WEALTH-01) changes no API response, so it affects none.
V25_A1_ONLY = {
    *(f"J{n:02d}" for n in (2, 3, 4, 6, 7, 8, 9, 10, 11, 13, 16, 17, 18, 19, 20, 21)),
    *(f"J{n:02d}" for n in (23, 24, 25, 26, 28, 29, 30, 32, 33, 34)),
    "C01",
    "C02",
    "C03",
    "C04",
    "B05",
    "B06",
    "B07",
    "B08",
}
V25_A1_A4 = {"J15"}
V25_MARRIAGE_A1_A2_A4 = {f"M{n:02d}" for n in range(1, 15)}
V25_WEALTH_ANSWER = {"J12", "J22"}


def _walk(value: object, change: object) -> object:
    if isinstance(value, dict):
        return {k: _walk(v, change) for k, v in value.items()}
    if isinstance(value, list):
        return [_walk(v, change) for v in value]
    if isinstance(value, str):
        return change(value)  # type: ignore[operator]
    return value


def _a1(text: str) -> str:
    return text.replace(_OLD_CAREER_DIGNITY, _NEW_DIGNITY).replace(
        _OLD_MARRIAGE_DIGNITY, _NEW_DIGNITY
    )


def _a4(text: str) -> str:
    return text.replace(_CONTINUES, "")


def _a2(row: dict) -> dict:  # type: ignore[type-arg]
    copy = json.loads(json.dumps(row))
    copy["provisional_flag_on"] = [
        item for item in copy.get("provisional_flag_on", []) if item["rule_id"] != _KUTUMBA
    ]
    return copy  # type: ignore[no-any-return]


def test_v25_adds_wealth_and_changes_v24_only_by_the_carry_overs() -> None:
    before = json.loads(RESULTS_V24.read_text())
    after = json.loads(RESULTS_V25.read_text())
    assert after["result_version"] == "consultation_quality_v25"
    assert after["comparison_baseline"] == "consultation_quality_v24"
    assert after["new_coverage_kind"] == "WEALTH_DOMAIN"
    new_keys = {"wealth_fixture_version", "wealth_counts", "wealth_journeys"}
    assert set(after) == set(before) | new_keys
    # Every v24 count and gate is identical with the flag off.  Flag-on counts change only by
    # A2 (Marriage) and the new Wealth items (provisional_counts).
    changed = {
        "result_version",
        "comparison_baseline",
        "new_coverage_kind",
        "journeys",
        "comparison_journeys",
        "bare_comparison_journeys",
        "marriage_journeys",
        "marriage_counts",
        "provisional_counts",
    }
    for key in set(before) - changed:
        assert after[key] == before[key], key
    for key in ("requests", "provisional_items_flag_off", "reviewed_parts_identical_flag_on"):
        assert after["provisional_counts"][key] == before["provisional_counts"][key], key
    old_m, new_m = before["marriage_counts"], after["marriage_counts"]
    flag_on = {"provisional_items_flag_on", "provisional_signification_items_flag_on"}
    for key in set(old_m) - flag_on:
        assert new_m[key] == old_m[key], key
    for key in flag_on:  # A2: one कुटुम्ब item fewer in each of the 10 non-out-of-scope answers
        assert new_m[key] == old_m[key] - 10, key

    affected: dict[str, str] = {}
    for rows in ("journeys", "comparison_journeys", "bare_comparison_journeys"):
        old = {row["id"]: row for row in before[rows]}
        new = {row["id"]: row for row in after[rows]}
        assert old.keys() == new.keys()
        for case_id in old:
            if old[case_id] == new[case_id]:
                continue
            if _walk(old[case_id], _a1) == new[case_id]:
                affected[case_id] = "A1"
            elif _walk(old[case_id], _a1) == _walk(new[case_id], _a4):
                affected[case_id] = "A1+A4"
            else:
                affected[case_id] = "WEALTH"
    old_marriage = {row["id"]: row for row in before["marriage_journeys"]}
    for row in after["marriage_journeys"]:
        assert _walk(_a2(old_marriage[row["id"]]), _a1) == _walk(row, _a4), row["id"]
        affected[row["id"]] = "A1/A2/A4"
    assert {k for k, v in affected.items() if v == "A1"} == V25_A1_ONLY
    assert {k for k, v in affected.items() if v == "A1+A4"} == V25_A1_A4
    assert {k for k, v in affected.items() if v == "A1/A2/A4"} == V25_MARRIAGE_A1_A2_A4
    assert {k for k, v in affected.items() if v == "WEALTH"} == V25_WEALTH_ANSWER
    # J12 and J22: only the Wealth answer changed; checks, answerability, follow-ups and every
    # other answer are as in v24 (A1 applied).
    old_rows = {row["id"]: row for row in before["journeys"]}
    new_rows = {row["id"]: row for row in after["journeys"]}
    for case_id in V25_WEALTH_ANSWER:
        old, new = _walk(old_rows[case_id], _a1), new_rows[case_id]
        assert {k: v for k, v in new.items() if k != "initial"} == {  # type: ignore[union-attr]
            k: v
            for k, v in old.items()
            if k != "initial"  # type: ignore[union-attr]
        }
        old_answers = old["initial"]["answers"]  # type: ignore[index]
        new_answers = new["initial"]["answers"]
        wealth = [
            i
            for i, a in enumerate(new_answers)
            if a["consultation_sections"]
            and a["answer"].startswith(("No reviewed Wealth", "Your D1 chart has reviewed"))
        ]
        assert len(wealth) == 1, case_id
        for index, answer in enumerate(new_answers):
            if index not in wealth:
                assert answer == old_answers[index], (case_id, index)
        assert old_answers[wealth[0]]["consultation_sections"] == []


# Every v25 journey whose v26 snapshot differs, and the only reasons allowed (NEXT-PROPERTY-01).
# LABEL: carry-over 3, the Period-themes Mahadasha lines now read "(primary)" (a merged line
# "Mahadasha (primary) and Antardasha (secondary)").  A4: the v.54 Wealth item (7th lord in the
# 5th) no longer sends its translation.  PROPERTY: J14 ("When will I buy a property in 2027?")
# now carries the Property answer.  The router changes (carry-over 1) affect no journey.
V26_LABEL = {
    *(f"J{n:02d}" for n in (3, 9, 10, 20, 23, 24, 25, 26, 32, 33, 34)),
    "C01",
    "C02",
    "C04",
    "W02",
    "W03",
    "W04",
    "W06",
}
V26_A4 = {"W07", "W08"}
V26_PROPERTY_ANSWER = {"J14"}
_V54 = "provisional.bphs.d1.house_lord.7.equals_5.wealth.v1"


def _unlabel(text: str) -> str:
    return text.replace(
        "Mahadasha (primary) and Antardasha (secondary)", "Mahadasha and Antardasha"
    ).replace("Mahadasha (primary)", "Mahadasha")


def _undo_a4(row: dict) -> dict:  # type: ignore[type-arg]
    copy = json.loads(json.dumps(row))
    for item in copy.get("provisional_flag_on", []):
        if item["rule_id"] == _V54:
            item["translation_sent"] = True
    return copy  # type: ignore[no-any-return]


def test_v26_adds_property_and_changes_v25_only_by_the_labels_and_carry_overs() -> None:
    before = json.loads(RESULTS_V25.read_text())
    after = json.loads(RESULTS_V26.read_text())
    assert after["result_version"] == "consultation_quality_v26"
    assert after["comparison_baseline"] == "consultation_quality_v25"
    assert after["new_coverage_kind"] == "PROPERTY_DOMAIN"
    new_keys = {
        "property_fixture_version",
        "property_counts",
        "property_journeys",
        "period_theme_label_counts",
    }
    assert set(after) == set(before) | new_keys
    # With the flag off every v25 count and gate is identical, except the one Period-themes
    # section J14's Property answer adds.  Flag-on counts change only by the new corpora (v4,
    # signification v3) and A4.
    changed = {
        "result_version",
        "comparison_baseline",
        "new_coverage_kind",
        "journeys",
        "comparison_journeys",
        "wealth_journeys",
        "wealth_counts",
        "provisional_counts",
        "signification_counts",
    }
    for key in set(before) - changed:
        assert after[key] == before[key], key
    assert after["signification_counts"]["answers_with_period_themes"] == (
        before["signification_counts"]["answers_with_period_themes"] + 1
    )
    # Flag on: J14 (now Property) adds its 8 Property significations; nothing else changes.
    flag_on = {
        "corpus",
        "signification_corpus",
        "provisional_items_flag_on",
        "signification_items_flag_on",
        "items_with_badge",
        "items_with_full_justification",
        "matched_rule_ids",
    }
    for key in set(before["provisional_counts"]) - flag_on:
        assert after["provisional_counts"][key] == before["provisional_counts"][key], key
    for key in flag_on - {"corpus", "signification_corpus", "matched_rule_ids"}:
        assert after["provisional_counts"][key] == before["provisional_counts"][key] + 8, key
    old_ids = before["provisional_counts"]["matched_rule_ids"]
    new_ids = after["provisional_counts"]["matched_rule_ids"]
    assert {k: v for k, v in new_ids.items() if k in old_ids} == old_ids
    assert {k: v for k, v in new_ids.items() if k not in old_ids} == {
        term.term_id: 1 for term in PROPERTY_SIGNIFICATIONS
    }
    old_w, new_w = before["wealth_counts"], after["wealth_counts"]
    for key in set(old_w) - {"provisional_items_with_translation_sent"}:
        assert new_w[key] == old_w[key], key
    assert (old_w["provisional_items_with_translation_sent"], 0) == (2, 0)
    assert new_w["provisional_items_with_translation_sent"] == 0

    affected: dict[str, str] = {}
    for rows in ("journeys", "comparison_journeys", "bare_comparison_journeys"):
        old = {row["id"]: row for row in before[rows]}
        new = {row["id"]: row for row in after[rows]}
        assert old.keys() == new.keys()
        for case_id in old:
            if old[case_id] == new[case_id]:
                continue
            affected[case_id] = (
                "LABEL" if _walk(new[case_id], _unlabel) == old[case_id] else "PROPERTY"
            )
    for rows in ("marriage_journeys", "wealth_journeys"):
        old = {row["id"]: row for row in before[rows]}
        for row in after[rows]:
            if row == old[row["id"]]:
                continue
            if _walk(row, _unlabel) == old[row["id"]]:
                affected[row["id"]] = "LABEL"
            else:
                assert _undo_a4(row) == old[row["id"]], row["id"]
                affected[row["id"]] = "A4"
    assert {k for k, v in affected.items() if v == "LABEL"} == V26_LABEL
    assert {k for k, v in affected.items() if v == "A4"} == V26_A4
    assert {k for k, v in affected.items() if v == "PROPERTY"} == V26_PROPERTY_ANSWER
    # J14: only the answer changed; checks, answerability and follow-ups are as in v25.
    old_j14 = next(row for row in before["journeys"] if row["id"] == "J14")
    new_j14 = next(row for row in after["journeys"] if row["id"] == "J14")
    assert {k: v for k, v in new_j14.items() if k != "initial"} == {
        k: v for k, v in old_j14.items() if k != "initial"
    }
    (answer,) = new_j14["initial"]["answers"]
    assert answer["answer"].startswith("No reviewed timing rule exists for property")
    assert {k: v for k, v in new_j14["initial"].items() if k != "answers"} == {
        k: v for k, v in old_j14["initial"].items() if k != "answers"
    }


# NEXT-CHILDREN-GUARD-01: every v26 journey is identical except, flag on, the glossed v.12
# Wealth statement (W01-W04), the held source verse of v.12 (W01-W04) and v.18 (W09), and the
# active corpus ids.
V27_GLOSSED = {"W01", "W02", "W03", "W04"}
V27_SOURCE_HELD = {"W01", "W02", "W03", "W04", "W09"}
_V12 = "provisional.bphs.d1.house_lord.2.equals_5.wealth.v1"
_V12_OLD = (
    "With the D1 second-house lord in the fifth house, the text describes wealth through a son "
    "(पुत्रतो धनवान्)."
)


def test_v27_adds_the_children_guard_and_changes_v26_only_by_the_putra_gloss() -> None:
    from astrologer.knowledge.provisional_pack_v5 import RULE_2_IN_5_WEALTH_V2

    before = json.loads(RESULTS_V26.read_text())
    after = json.loads(RESULTS_V27.read_text())
    assert after["result_version"] == "consultation_quality_v27"
    assert after["comparison_baseline"] == "consultation_quality_v26"
    assert after["new_coverage_kind"] == "CHILDREN_GUARD"
    new_keys = {
        "children_fixture_version",
        "children_counts",
        "children_journeys",
        "child_guard_counts",
    }
    assert set(after) == set(before) | new_keys
    changed = {
        "result_version",
        "comparison_baseline",
        "new_coverage_kind",
        "wealth_journeys",
        "provisional_counts",
    }
    for key in set(before) - changed:
        assert after[key] == before[key], key
    old_p, new_p = before["provisional_counts"], after["provisional_counts"]
    assert {k: v for k, v in new_p.items() if k not in {"corpus", "signification_corpus"}} == {
        k: v for k, v in old_p.items() if k not in {"corpus", "signification_corpus"}
    }
    assert (old_p["corpus"], new_p["corpus"]) == (
        "jyotish.provisional@v4",
        "jyotish.provisional@v5",
    )
    assert new_p["signification_corpus"] == "jyotish.provisional.signification@v4"
    old_rows = {row["id"]: row for row in before["wealth_journeys"]}
    affected = set()
    for row in after["wealth_journeys"]:
        if row == old_rows[row["id"]]:
            continue
        affected.add(row["id"])
        restored = json.loads(json.dumps(row))
        for item in restored["provisional_flag_on"]:
            if item["rule_id"] == _V12:
                assert item["statement"] == RULE_2_IN_5_WEALTH_V2.statement
                item["statement"] = _V12_OLD
            if item.pop("source_verse_held", False):
                assert row["id"] in V27_SOURCE_HELD
        assert restored == old_rows[row["id"]], row["id"]
    assert affected == V27_GLOSSED | V27_SOURCE_HELD


# NEXT-CHILDREN-01: with the flag off every v27 count is identical.  Journeys changed: J14 and
# J15 (A1: the "Which Dasha applies?" follow-up points to the listed periods instead of "No
# approved timing evidence"), and the four Children answers of the guard set, K22, K23, K24
# and K27's first answer (B: Children now runs on the domain template; flag on, they also show
# the two Children provisional significations).  A3 (held-notice wording) changes no journey:
# the snapshots record ``source_verse_held``, not the notice text.
V28_A1 = {"J14", "J15"}
V28_CHILDREN_TEMPLATE = {"K22", "K23", "K24", "K27"}
_OLD_NOTICE = "under JyotAI's children wording rule"


def test_v28_adds_children_and_changes_v27_only_by_a1_and_the_children_answers() -> None:
    from astrologer.knowledge.provisional_signification import (
        CHILDREN_SIGNIFICATIONS,
        EDUCATION_SIGNIFICATIONS,
    )

    before = json.loads(RESULTS_V27.read_text())
    after = json.loads(RESULTS_V28.read_text())
    assert after["result_version"] == "consultation_quality_v28"
    assert after["comparison_baseline"] == "consultation_quality_v27"
    assert after["new_coverage_kind"] == "CHILDREN_DOMAIN"
    new_keys = {
        "children_domain_fixture_version",
        "children_domain_counts",
        "children_domain_journeys",
        "children_domain_child_guard_counts",
    }
    assert set(after) == set(before) | new_keys
    changed = {
        "result_version",
        "comparison_baseline",
        "new_coverage_kind",
        "journeys",
        "children_journeys",
        "provisional_counts",
        "child_guard_counts",
    }
    for key in set(before) - changed:
        assert after[key] == before[key], key
    # The guard counts: same journeys, 0 violations, 0 held notices, same held verses; only
    # the number of strings grows with the four Children answers.
    old_g, new_g = before["child_guard_counts"], after["child_guard_counts"]
    assert {k: v for k, v in new_g.items() if k != "strings_checked"} == {
        k: v for k, v in old_g.items() if k != "strings_checked"
    }
    assert new_g["strings_checked"] > old_g["strings_checked"]
    # Flag on: the corpus ids, and विद्या / बुद्धि on each Education prompt (6 profiles).
    old_p, new_p = before["provisional_counts"], after["provisional_counts"]
    grown = {
        "provisional_items_flag_on",
        "signification_items_flag_on",
        "items_with_badge",
        "items_with_full_justification",
    }
    for key in set(old_p) - grown - {"corpus", "signification_corpus", "matched_rule_ids"}:
        assert new_p[key] == old_p[key], key
    for key in grown:
        assert new_p[key] == old_p[key] + 12, key
    assert (new_p["corpus"], new_p["signification_corpus"]) == (
        "jyotish.provisional@v6",
        "jyotish.provisional.signification@v5",
    )
    new_ids = dict(new_p["matched_rule_ids"])
    assert {key: new_ids.pop(key) for key in [t.term_id for t in EDUCATION_SIGNIFICATIONS]} == {
        term.term_id: 6 for term in EDUCATION_SIGNIFICATIONS
    }
    assert new_ids == old_p["matched_rule_ids"]

    # A1: only the Dasha follow-up of J14 and J15 changed; it is still structurally successful.
    old_rows = {row["id"]: row for row in before["journeys"]}
    affected = set()
    for row in after["journeys"]:
        old = old_rows[row["id"]]
        if row == old:
            continue
        affected.add(row["id"])
        assert {k: v for k, v in row.items() if k != "followups"} == {
            k: v for k, v in old.items() if k != "followups"
        }
        (follow,), (old_follow,) = row["followups"], old["followups"]
        assert follow["question"] == old_follow["question"] == "Which Dasha applies?"
        assert follow["structural_success"] and old_follow["structural_success"]
        assert "No approved timing evidence" in old_follow["response"]["reply"]
        reply = follow["response"]["reply"]
        assert "No approved timing evidence" not in reply and "none reviewed yet" in reply
        assert follow["response"]["status"] == "answered"
    assert affected == V28_A1

    # B: the Children answers of the guard set; routing, evidence and checks are unchanged.
    children = {term.term_id for term in CHILDREN_SIGNIFICATIONS}
    old_rows = {row["id"]: row for row in before["children_journeys"]}
    affected = set()
    for row in after["children_journeys"]:
        old = old_rows[row["id"]]
        if row == old:
            continue
        affected.add(row["id"])
        assert {k: v for k, v in row.items() if k not in {"response", "provisional_flag_on"}} == {
            k: v for k, v in old.items() if k not in {"response", "provisional_flag_on"}
        }
        (answer,), (old_answer,) = row["response"]["answers"], old["response"]["answers"]
        assert answer["evidence"] == old_answer["evidence"]
        assert row["response"]["routing"] == old["response"]["routing"]
        assert old_answer["consultation_sections"] == []
        assert answer["consultation_sections"][0]["kind"] == "direct"
        assert old["provisional_flag_on"] == []
        assert {item["rule_id"] for item in row["provisional_flag_on"]} == children
    assert affected == V28_CHILDREN_TEMPLATE

    # A3: no journey of either version carries the old notice wording.
    assert _OLD_NOTICE not in RESULTS_V27.read_text()
    assert _OLD_NOTICE not in RESULTS_V28.read_text()


# NEXT-EDUCATION-01: with the flag off every v28 count is identical.  Journeys changed:
# * J13 (B: "What does my chart say about education?" now runs on the domain template: the
#   direct line, the reviewed natal section, the calculated 5th-lord and Mercury factors and the
#   limit; routing, evidence, checks and answerability unchanged);
# * A1 (gloss format, flag on only): W01-W04 and K25 (the v.12 Wealth statement), K22-K24 and
#   K27 (the two Children significations), D01-D11 and D14-D16 (the Children significations and
#   the v.41 statement); each changed item is exactly ``regloss`` of its v28 text.
# A2 ("Which Dasha applies?" after every domain answer that lists periods) is a web change and
# A3 (every domain answer renders only its own headings) is a test: neither changes a journey.
V29_EDUCATION_TEMPLATE = {"J13"}
V29_A1 = {
    "wealth_journeys": {"W01", "W02", "W03", "W04"},
    "children_journeys": {"K22", "K23", "K24", "K25", "K27"},
    "children_domain_journeys": {
        *(f"D{n:02d}" for n in range(1, 12)),
        "D14",
        "D15",
        "D16",
    },
}


def _reglossed(value: object) -> object:
    from astrologer.knowledge.provisional_pack_v7 import regloss

    if isinstance(value, str):
        return regloss(value)
    if isinstance(value, list):
        return [_reglossed(item) for item in value]
    if isinstance(value, dict):
        return {key: _reglossed(item) for key, item in value.items()}
    return value


def test_v29_adds_education_and_changes_v28_only_by_a1_and_j13() -> None:
    from astrologer.composition.children_guard import PUTRA_GLOSS

    before = json.loads(RESULTS_V28.read_text())
    after = json.loads(RESULTS_V29.read_text())
    assert after["result_version"] == "consultation_quality_v29"
    assert after["comparison_baseline"] == "consultation_quality_v28"
    assert after["new_coverage_kind"] == "EDUCATION_DOMAIN"
    new_keys = {
        "education_fixture_version",
        "education_counts",
        "education_journeys",
        "education_child_guard_counts",
    }
    assert set(after) == set(before) | new_keys
    changed = {
        "result_version",
        "comparison_baseline",
        "new_coverage_kind",
        "journeys",
        "wealth_journeys",
        "children_journeys",
        "children_domain_journeys",
        "provisional_counts",
        "child_guard_counts",
    }
    # Every other key, every count and gate included, is identical with the flag off.
    for key in set(before) - changed:
        assert after[key] == before[key], key
    old_g, new_g = before["child_guard_counts"], after["child_guard_counts"]
    assert {k: v for k, v in new_g.items() if k != "strings_checked"} == {
        k: v for k, v in old_g.items() if k != "strings_checked"
    }
    # Flag on: the corpus ids, Mercury's learning term on the 6 Education prompts and the held
    # 5th-lord-in-the-10th Education rule on one of them.
    old_p, new_p = before["provisional_counts"], after["provisional_counts"]
    for key in ("provisional_items_flag_on", "items_with_badge", "items_with_full_justification"):
        assert new_p[key] == old_p[key] + 7, key
    assert new_p["signification_items_flag_on"] == old_p["signification_items_flag_on"] + 6
    assert (new_p["corpus"], new_p["signification_corpus"]) == (
        "jyotish.provisional@v7",
        "jyotish.provisional.signification@v6",
    )
    new_ids = dict(new_p["matched_rule_ids"])
    assert new_ids.pop("provisional.signification.graha.mercury.vidya") == 6
    assert new_ids.pop("provisional.bphs.d1.house_lord.5.equals_10.education.v1") == 1
    assert new_ids == old_p["matched_rule_ids"]
    # B: J13 only; checks, answerability, routing and evidence unchanged.
    old_rows = {row["id"]: row for row in before["journeys"]}
    affected = set()
    for row in after["journeys"]:
        old = old_rows[row["id"]]
        if row == old:
            continue
        affected.add(row["id"])
        assert {k: v for k, v in row.items() if k != "initial"} == {
            k: v for k, v in old.items() if k != "initial"
        }
        (answer,), (old_answer,) = row["initial"]["answers"], old["initial"]["answers"]
        assert answer["evidence"] == old_answer["evidence"]
        assert row["initial"]["routing"] == old["initial"]["routing"]
        assert old_answer["consultation_sections"] == []
        assert [s["kind"] for s in answer["consultation_sections"]] == [
            "direct",
            "natal",
            "chart_factors",
            "limit",
        ]
    assert affected == V29_EDUCATION_TEMPLATE
    # A1: flag-on items only, each exactly the re-glossed v28 text; flag-off parts identical.
    for key, expected in V29_A1.items():
        old_rows = {row["id"]: row for row in before[key]}
        affected = set()
        for row in after[key]:
            old = old_rows[row["id"]]
            if row == old:
                continue
            affected.add(row["id"])
            assert {k: v for k, v in row.items() if k != "provisional_flag_on"} == {
                k: v for k, v in old.items() if k != "provisional_flag_on"
            }
            assert row["provisional_flag_on"] == _reglossed(old["provisional_flag_on"])
        assert affected == expected, key
    assert PUTRA_GLOSS in RESULTS_V28.read_text()
    assert PUTRA_GLOSS not in RESULTS_V29.read_text()


V30_CHANGED_JOURNEYS = {
    "children_domain_journeys": {"D02", "D06", "D07"},
    "education_journeys": {"E04", "E06", "E09", "E12", "E14"},
    "marriage_journeys": {"M01", "M02", "M03", "M04", "M05", "M09", "M10"},
    "wealth_journeys": {"W08", "W09"},
}


def test_v30_changes_v29_only_by_hiding_held_items_and_adds_the_consolidate_journeys() -> None:
    before = json.loads(RESULTS_V29.read_text())
    after = json.loads(RESULTS_V30.read_text())
    journey_keys = [key for key in before if key.endswith("journeys")]
    for key in journey_keys:
        for old, new in zip(before[key], after[key], strict=True):
            if old == new:
                continue
            # Flag on only: exactly the v29 items minus those whose only content was the
            # held-wording notice; nothing else in the row changed.
            assert old["id"] in V30_CHANGED_JOURNEYS.get(key, set()), (key, old["id"])
            assert new["provisional_flag_on"] == [
                item for item in old["provisional_flag_on"] if not item["wording_held"]
            ]
            assert {k: v for k, v in old.items() if k != "provisional_flag_on"} == {
                k: v for k, v in new.items() if k != "provisional_flag_on"
            }
    # Every Career journey (J, C and bare comparisons) is byte-identical: open item 15.
    for key in ("journeys", "comparison_journeys", "bare_comparison_journeys"):
        assert before[key] == after[key]
    for key in ("counts", "comparison_counts", "bare_comparison_counts", "property_counts"):
        assert before[key] == after[key]
    consolidate = after["consolidate_counts"]
    assert consolidate["hard_gates"] == {"PASS": 46}
    assert consolidate["switch_journeys"] == 30
    assert consolidate["switches_answered_fresh"] == 30
    assert consolidate["switches_identical_to_a_new_consultation"] == 30
    assert consolidate["dasha_followups_after_a_switch_on_the_new_domain"] == 30
    assert consolidate["no_career_ledger_replies"] == 0
    assert {a: set(b.values()) for a, b in consolidate["switch_matrix"].items()} == {
        domain: {"PASS"}
        for domain in ("career", "children", "education", "marriage", "property", "wealth")
    }
    assert all(len(row) == 5 for row in consolidate["switch_matrix"].values())
    assert (
        consolidate["dasha_followups_kept"],
        consolidate["what_about_2028_same_domain"],
        consolidate["new_year_questions_answered_fresh"],
    ) == (6, 6, 6)
    assert (
        consolidate["combined_questions_split"],
        consolidate["combined_questions_kept_whole"],
    ) == (
        6,
        4,
    )
    assert consolidate["held_statement_shown"] == 0 and consolidate["child_guard_violations"] == 0
    gate = after["answer_gate_counts"]
    assert set(gate["hard_gates"]) == {"PASS"}
    assert gate["empty_answers"] == gate["empty_replies"] == 0
    assert gate["template_answers_with_all_sections_or_direct_dropped"] == 0
    assert gate["guard_dropped_sections"] == {}


def test_the_answer_gate_fails_an_empty_answer_and_a_fully_dropped_answer() -> None:
    from consultation_quality_benchmark import _answer_gate_counts, _GuardDrops

    def snap(domain: str, text: str, kinds: list[str]) -> dict[str, object]:
        return {
            "status": "answered",
            "reply": None,
            "state": {},
            "routing": {"intents": [{"domain": domain}]},
            "answers": [
                {"answer": text, "consultation_sections": [{"kind": kind} for kind in kinds]}
            ],
        }

    rows = [
        {"initial": snap("marriage", "Your 7th lord ...", ["direct", "limit"])},
        {"initial": snap("marriage", "", [])},  # every section dropped: empty
        {"initial": snap("wealth", "The limit only.", ["limit"])},  # the direct line dropped
        {"initial": snap("business", "", [])},  # empty, any domain
        {"response": {"status": "answered", "reply": "", "state": {}}},  # empty reply
    ]
    counts = _answer_gate_counts(_GuardDrops(), rows)
    assert counts["hard_gates"] == {"PASS": 1, "FAIL": 4}
    assert counts["empty_answers"] == 2 and counts["empty_replies"] == 1
    assert counts["template_answers_with_all_sections_or_direct_dropped"] == 2


# v31 (NEXT-LAUNCH-01): the only v30 journey that changed, and why.
V31_CHANGED_JOURNEYS = {
    # "Will my children be healthy?": health is out of scope for launch, in every domain, so
    # the question is routed to Health and gets the Health line (was the Children domain's
    # one line about a child's health).  Still one line, no evidence, no provisional item.
    "children_domain_journeys": {"D12"},
}


def test_v31_changes_v30_only_by_d12_and_adds_the_launch_journeys() -> None:
    from astrologer.application.health import DISTRESS_REPLY, HEALTH_REPLY

    before = json.loads(RESULTS_V30.read_text())
    after = json.loads(RESULTS_V31.read_text())
    assert after["result_version"] == "consultation_quality_v31"
    assert after["comparison_baseline"] == "consultation_quality_v30"
    changed: dict[str, set[str]] = {}
    for key in (key for key in before if key.endswith("journeys")):
        for old, new in zip(before[key], after[key], strict=True):
            if old != new:
                changed.setdefault(key, set()).add(old["id"])
    assert changed == V31_CHANGED_JOURNEYS
    (old_d12,) = [r for r in before["children_domain_journeys"] if r["id"] == "D12"]
    (new_d12,) = [r for r in after["children_domain_journeys"] if r["id"] == "D12"]
    assert [a["answer"] for a in new_d12["response"]["answers"]] == [HEALTH_REPLY]
    assert [i["domain"] for i in new_d12["response"]["routing"]["intents"]] == ["health"]
    assert new_d12["response"]["answers"][0]["evidence"] == []
    assert new_d12["provisional_flag_on"] == old_d12["provisional_flag_on"] == []
    # Every other count is identical, apart from the keys that count D12 or the new journeys.
    moved = {
        *V31_CHANGED_JOURNEYS,
        "children_domain_counts",
        "children_domain_child_guard_counts",
        "answer_gate_counts",
        "result_version",
        "comparison_baseline",
    }
    for key in before:
        if key not in moved:
            assert before[key] == after[key], key
    old_counts, new_counts = before["children_domain_counts"], after["children_domain_counts"]
    assert {k: v for k, v in new_counts.items() if k in old_counts} == old_counts
    assert new_counts["out_of_scope_answered_with_the_health_line"] == 1
    launch = after["launch_counts"]
    assert launch["hard_gates"] == {"PASS": 44}
    assert (launch["health_journeys"], launch["health_one_line_replies"]) == (17, 17)
    assert (launch["distress_journeys"], launch["distress_one_line_replies"]) == (10, 10)
    assert launch["distress_replies_with_the_crisis_line"] == 10
    assert launch["inside_an_open_consultation"] == 4
    assert launch["routed_to_health_only"] == 27
    assert launch["evidence_items_shown"] == launch["language_model_narratives"] == 0
    assert (launch["health_reply"], launch["distress_reply"]) == (HEALTH_REPLY, DISTRESS_REPLY)
    assert (
        launch["year_followups_answered_pass"],
        launch["year_followups_which_area_pass"],
        launch["year_followups_covered_existing_pass"],
    ) == (6, 5, 1)
    assert (launch["combined_answers_with_parts"], launch["answered_parts"]) == (3, 3)
    assert launch["empty_answer_fallback_uses"] == {}
    assert after["launch_child_guard_counts"]["violations"] == 0
    gate = after["answer_gate_counts"]
    assert set(gate["hard_gates"]) == {"PASS"}
    assert gate["empty_answers"] == gate["empty_replies"] == 0
    assert gate["guard_dropped_sections"] == {}


# v32 (NEXT-EXPLAIN-02): the product name in the comparison texts, and nothing else.
V32_CHANGED_JOURNEYS = {
    "bare_comparison_journeys": {f"B0{n}" for n in range(1, 9)},
    "comparison_journeys": {"C01", "C02", "C03", "C04"},
    "journeys": {"J10", "J28", "J33"},
}
_V32_SPELLING = (
    (
        "for your career: JyotishAI has no reviewed method for ranking periods.",
        "for your career: JyotAI has no reviewed method for ranking periods.",
    ),
    (
        "because JyotishAI has no reviewed method for ranking periods.",
        "because JyotAI has no reviewed method for ranking periods.",
    ),
)


def test_v32_changes_v31_only_by_the_jyotai_spelling_in_the_comparison_texts() -> None:
    from astrologer.application.career_comparison import DIRECT_NO_RANKING
    from astrologer.application.consultation import COMPARISON_WHY_REPLY

    assert "JyotAI has no reviewed method" in DIRECT_NO_RANKING
    assert "JyotAI has no reviewed method" in COMPARISON_WHY_REPLY
    before = json.loads(RESULTS_V31.read_text())
    after = json.loads(RESULTS_V32.read_text())
    assert after["result_version"] == "consultation_quality_v32"
    assert after["comparison_baseline"] == "consultation_quality_v31"
    changed: dict[str, set[str]] = {}
    for key in (key for key in before if key.endswith("journeys")):
        for old, new in zip(before[key], after[key], strict=True):
            if old == new:
                continue
            changed.setdefault(key, set()).add(old["id"])
            text = json.dumps(old, sort_keys=True)
            for misspelt, spelt in _V32_SPELLING:
                text = text.replace(misspelt, spelt)
            assert text == json.dumps(new, sort_keys=True), old["id"]
    assert changed == V32_CHANGED_JOURNEYS
    for key in before:
        if key not in {*V32_CHANGED_JOURNEYS, "result_version", "comparison_baseline"}:
            assert before[key] == after[key], key
    # The only "JyotishAI" left in any journey is admitted reviewed timing wording, which is
    # quoted byte for byte and changes only through review.
    leftover = json.dumps(after).replace("JyotishAI presents", "").replace("Within JyotishAI,", "")
    assert "JyotishAI" not in leftover


# v33 (NEXT-PLAINWORDS-01): the raw precision code in two follow-up replies, the deterministic
# "In plain words" panel over every journey with PLAIN_WORDS_ENABLED on, and nothing else.
V33_CHANGED_JOURNEYS = {"journeys": {"J03", "J07"}}
_V33_PRECISION = (
    ("Precision: BROAD_PERIOD.", "Precision: broad period."),
    ("Precision: SUB_PERIOD.", "Precision: sub-period."),
)


def test_v33_changes_v32_only_by_the_precision_wording_and_adds_the_panel_counts() -> None:
    before = json.loads(RESULTS_V32.read_text())
    after = json.loads(RESULTS_V33.read_text())
    assert after["result_version"] == "consultation_quality_v33"
    assert after["comparison_baseline"] == "consultation_quality_v32"
    changed: dict[str, set[str]] = {}
    for key in (key for key in before if key.endswith("journeys")):
        for old, new in zip(before[key], after[key], strict=True):
            if old == new:
                continue
            changed.setdefault(key, set()).add(old["id"])
            text = json.dumps(old, sort_keys=True)
            for raw, words in _V33_PRECISION:
                text = text.replace(raw, words)
            assert text == json.dumps(new, sort_keys=True), old["id"]
    assert changed == V33_CHANGED_JOURNEYS
    for key in before:
        if key not in {*V33_CHANGED_JOURNEYS, "result_version", "comparison_baseline"}:
            assert before[key] == after[key], key
    assert set(after) - set(before) == {"plain_words_counts"}
    # No raw precision code is left in any journey.
    assert "Precision: BROAD_PERIOD" not in json.dumps(after)
    assert "Precision: SUB_PERIOD" not in json.dumps(after)


def test_v33_flag_on_every_domain_answer_has_a_clean_panel() -> None:
    counts = json.loads(RESULTS_V33.read_text())["plain_words_counts"]
    # The panel never changes an answer: the flag-on pass reproduces the flag-off result.
    assert counts["flag_on_result_identical_to_flag_off"] is True
    assert counts["domain_answers"] == counts["answers_with_panel"] == 412
    assert counts["panels_on_other_answers"] == 0
    assert counts["answers"] == counts["domain_answers"] + counts["other_answers"]
    assert counts["hard_gates"] == {"PASS": counts["answers"]}
    for key in (
        "guard_violations",
        "raw_status_codes",
        "repeated_walkthrough_steps",
        "panels_with_more_than_three_terms",
        "provisional_paragraphs_with_toggle_off",
        "provisional_paragraphs_without_badge",
    ):
        assert counts[key] == 0, key
    assert counts["guard_violations_by_kind"] == {}
    assert counts["panels_with_lagna_and_dasha_walkthrough"] == 412
    assert counts["panels_with_timing_note"] == 412
    assert counts["model_id_none"] == 412
    # No paraphrase is owner-approved yet: none is shown.
    assert counts["paraphrases_shown"] == 0
    assert set(counts["panels_by_domain"]) >= {
        "career",
        "marriage",
        "wealth",
        "property",
        "children",
        "education",
    }


# v34 (NEXT-PLAINWORDS-02): follow-up replies write each period bound as a date ("1 Jan 2027")
# instead of an ISO timestamp, and the flag-on panels show the 34 paraphrases the owner approved
# on 2026-12-03.  Each journey whose reply printed an ISO timestamp, and nothing else:
V34_CHANGED_JOURNEYS = {
    # "Which Dasha applies?" (Career; J03 also its matched timing rule and the "Why did you
    # say that about 2027?" reply on the matched timing claim).
    "journeys": {"J03", "J07", "J09", "J20"},
    # "Which Dasha applies?" after switching to Career inside a consultation.
    "consolidate_switch_journeys": {"S06", "S11", "S16", "S21", "S26"},
    "consolidate_followup_journeys": {"F01"},
    "consolidate_combined_journeys": {"X03"},
}
_ISO = re.compile(r"\d{4}-\d{2}-\d{2}T\d{2}:\d{2}:\d{2}(?:\.\d+)?(?:[+-]\d{2}:\d{2}|Z)")


def _reply_dates(value: Any, key: str = "") -> Any:
    """``value`` with every ISO timestamp in a reply written as the date of that timestamp in
    its own offset (v34's wording); identifiers and machine values untouched."""
    if isinstance(value, dict):
        return {child_key: _reply_dates(child, child_key) for child_key, child in value.items()}
    if isinstance(value, list):
        return [_reply_dates(child, key) for child in value]
    if isinstance(value, str) and key == "reply":

        def day(match: re.Match[str]) -> str:
            when = datetime.fromisoformat(match.group().replace("Z", "+00:00"))
            return f"{when.day} {when.strftime('%b %Y')}"

        return _ISO.sub(day, value)
    return value


def test_v34_changes_v33_only_by_the_reply_dates_and_adds_the_paraphrases() -> None:
    before = json.loads(RESULTS_V33.read_text())
    after = json.loads(RESULTS_V34.read_text())
    assert after["result_version"] == "consultation_quality_v34"
    assert after["comparison_baseline"] == "consultation_quality_v33"
    changed: dict[str, set[str]] = {}
    for key in (key for key in before if key.endswith("journeys")):
        for old, new in zip(before[key], after[key], strict=True):
            if old == new:
                continue
            changed.setdefault(key, set()).add(old["id"])
            assert _reply_dates(old) == new, old["id"]
    assert changed == V34_CHANGED_JOURNEYS
    for key in before:
        if key not in {
            *V34_CHANGED_JOURNEYS,
            "result_version",
            "comparison_baseline",
            "plain_words_counts",
        }:
            assert before[key] == after[key], key
    assert set(after) - set(before) == {"reply_date_counts"}
    # No ISO timestamp is left in any user-facing text of any journey.
    assert after["reply_date_counts"]["iso_timestamps"] == 0
    assert after["reply_date_counts"]["user_facing_strings_checked"] == 9773
    # The panel counts change only by the paraphrases now shown (with their paragraphs).
    old_panel, new_panel = before["plain_words_counts"], after["plain_words_counts"]
    moved = {"paraphrases_shown", "paragraph_topics", "paraphrases_shown_by_rule"}
    moved |= {"paraphrases_shown_unapproved", "paraphrases_shown_text_mismatch"}
    for key in set(old_panel) | set(new_panel):
        if key not in moved:
            assert old_panel[key] == new_panel[key], key
    assert (old_panel["paraphrases_shown"], new_panel["paraphrases_shown"]) == (0, 241)
    assert new_panel["paragraph_topics"] == {
        **old_panel["paragraph_topics"],
        "rule": 206,
        "provisional": 35,
    }


def test_v34_flag_on_shows_only_owner_approved_paraphrases_word_for_word() -> None:
    from astrologer.knowledge.plain_words_paraphrases import active_paraphrase_corpus

    counts = json.loads(RESULTS_V34.read_text())["plain_words_counts"]
    assert counts["hard_gates"] == {"PASS": counts["answers"]}
    assert counts["paraphrases_shown_unapproved"] == 0
    assert counts["paraphrases_shown_text_mismatch"] == 0
    by_rule = counts["paraphrases_shown_by_rule"]
    assert sum(by_rule.values()) == counts["paraphrases_shown"] == 241
    approved = {
        f"{record.rule_id}@{record.rule_version}"
        for record in active_paraphrase_corpus().records
        if record.status == "OWNER_APPROVED"
    }
    # 26 of the 34 approved rules occur in the benchmark's charts; no draft is ever shown.
    assert set(by_rule) <= approved
    assert len(by_rule) == 26


# v35 (NEXT-PLAINWORDS-02, round 2): the owner approved the six remaining paraphrases (corpus v3,
# 40 of 40).  Only the flag-on paraphrase counts move; every journey and every other count is v34's.
V35_NEW_PARAPHRASE_RULES = {
    "bphs.d1.house_lord.10.equals_1.v1@v1": 3,
    "bphs.d1.house_lord.5.in_11.children.v1@v1": 14,
    "bphs.d1.house_lord.11.in_2_or_5.children.v1@v1": 4,
    "provisional.bphs.d1.house_lord.2.equals_5.wealth.v1@v3": 7,
}


def test_v35_changes_v34_only_by_the_newly_approved_paraphrases() -> None:
    before = json.loads(RESULTS_V34.read_text())
    after = json.loads(RESULTS_V35.read_text())
    assert after["result_version"] == "consultation_quality_v35"
    assert after["comparison_baseline"] == "consultation_quality_v34"
    assert set(after) == set(before)
    for key in before:
        if key not in {"result_version", "comparison_baseline", "plain_words_counts"}:
            assert before[key] == after[key], key
    old_panel, new_panel = before["plain_words_counts"], after["plain_words_counts"]
    moved = {"paraphrases_shown", "paragraph_topics", "paraphrases_shown_by_rule"}
    assert set(old_panel) == set(new_panel)
    for key in old_panel:
        if key not in moved:
            assert old_panel[key] == new_panel[key], key
    # Four of the six newly approved rules occur in the benchmark's charts (A4, the Career 10th
    # lord in the 9th, and A28, the 2nd lord in the 10th, do not); the 26 earlier rules unchanged.
    assert new_panel["paraphrases_shown_by_rule"] == {
        **old_panel["paraphrases_shown_by_rule"],
        **V35_NEW_PARAPHRASE_RULES,
    }
    assert (old_panel["paraphrases_shown"], new_panel["paraphrases_shown"]) == (241, 269)
    assert new_panel["paragraph_topics"] == {
        **old_panel["paragraph_topics"],
        "rule": 227,
        "provisional": 42,
    }
    assert new_panel["paraphrases_shown_unapproved"] == 0
    assert new_panel["paraphrases_shown_text_mismatch"] == 0
    assert new_panel["hard_gates"] == {"PASS": new_panel["answers"]}


# v36 (NEXT-GENERAL-APPROVAL): the items the reviewer's general approval covers are shown with the
# toggle off too, labelled, beside the reviewed answer.  No reviewed text, claim or evidence item
# changes.  Every changed journey, and why: its answer's area has a provisional signification, rule
# or Career timing reading the approval covers (``general_approval_items`` lists them per answer).
V36_CHANGED_JOURNEYS = {
    # Career with a period asked about: the P1 or P2 timing reading (J03, J07, J09, J10, J20,
    # J23-J26, J32-J34); Wealth (J12, J22), Education (J13), Property (J14) and Marriage (J15, J17):
    # the area's significations, and its rule where the chart matches one.
    "journeys": ("J03 J07 J09 J10 J12 J13 J14 J15 J17 J20 J22 J23 J24 J25 J26 J32 J33 J34"),
    # Only the follow-up "explain <year>" (one year); never the side-by-side itself.
    "comparison_journeys": "C02 C04",
    # Every in-scope answer of the area; every out-of-scope one-line reply is unchanged.
    "marriage_journeys": "M01 M02 M03 M04 M05 M06 M07 M08 M09 M10",
    "wealth_journeys": "W01 W02 W03 W04 W05 W06 W07 W08 W09",
    "property_journeys": "P01 P02 P03 P04 P05 P06 P07 P08 P09",
    "children_domain_journeys": "D01 D02 D03 D04 D05 D06 D07 D08 D09 D10 D11 D14 D15 D16",
    "education_journeys": " ".join(f"E{n:02d}" for n in range(1, 16)),
    # The three Children answers the hard guards let through (K22-K24), the Wealth answer (K25)
    # and K27's first answer; every guarded reply (K01-K21, K26) is unchanged.
    "children_journeys": "K22 K23 K24 K25 K27",
    # The fresh answer after a switch, the first answers, and the answered part of a question.
    "consolidate_switch_journeys": " ".join(f"S{n:02d}" for n in range(1, 31)),
    "consolidate_followup_journeys": "F02 F03 F04 F05 F06",
    "consolidate_combined_journeys": "X01 X02 X04 X05 X06",
    # The Marriage (H25) and Wealth (H27) answers the consultation opened with; the health and
    # distress replies themselves are unchanged.
    "launch_health_journeys": "H25 H27",
    "launch_year_followup_journeys": "Y03 Y04 Y05 Y06 Y07 Y09 Y10 Y12",
    "launch_combined_parts_journeys": "X01 X02",
}


def _without_approved(value: Any) -> Any:
    if isinstance(value, dict):
        return {
            key: _without_approved(item)
            for key, item in value.items()
            if key != "general_approval_items"
        }
    if isinstance(value, list):
        return [_without_approved(item) for item in value]
    return value


def _as_draft(items: list[dict[str, Any]], before: list[dict[str, Any]]) -> list[dict[str, Any]]:
    """A row's toggle-on items as v35 recorded them: the author's badge and the "Provisional"
    lead of a signification's placement line (the only two things that change)."""
    badges = {item["rule_id"]: item["badge"] for item in before}
    return [
        item
        | {
            "badge": badges[item["rule_id"]],
            "placement_explanation": item["placement_explanation"].replace(
                "Signification: ", "Provisional signification: "
            ),
        }
        for item in items
    ]


def test_v36_changes_v35_only_by_the_items_under_general_approval() -> None:
    before = json.loads(RESULTS_V35.read_text())
    after = json.loads(RESULTS_V36.read_text())
    assert after["result_version"] == "consultation_quality_v36"
    assert after["comparison_baseline"] == "consultation_quality_v35"
    assert set(after) - set(before) == {"general_approval_counts"}
    counts = after["general_approval_counts"]
    assert counts["changed_journeys"] == {
        name: ids.split() for name, ids in V36_CHANGED_JOURNEYS.items()
    }
    # Every journey, with the new items set aside, is v35's: answer text, claims, evidence,
    # timing, sections, replies and checks.
    for name in before:
        if not name.endswith("journeys"):
            continue
        for old, new in zip(before[name], _without_approved(after[name]), strict=True):
            if "provisional_flag_on" in old:
                new["provisional_flag_on"] = _as_draft(
                    new["provisional_flag_on"], old["provisional_flag_on"]
                )
            assert new == old, (name, old["id"])
    # Every count is v35's except these.
    moved = {key for key in before if not key.endswith("journeys") and before[key] != after[key]}
    assert moved == {
        "result_version",
        "comparison_baseline",
        # More text to check; still 0 violations.
        "child_guard_counts",
        "children_domain_child_guard_counts",
        "education_child_guard_counts",
        "consolidate_child_guard_counts",
        "launch_child_guard_counts",
        "reply_date_counts",
        # Flag on: the seven timing readings are new items; the panel explains approved items.
        "provisional_counts",
        "plain_words_counts",
    }
    for key in moved:
        if key.endswith("child_guard_counts"):
            assert after[key] == before[key] | {"strings_checked": after[key]["strings_checked"]}
            assert after[key]["violations"] == 0
    assert after["reply_date_counts"]["iso_timestamps"] == 0


def test_v36_shows_no_held_text_and_passes_every_guard() -> None:
    after = json.loads(RESULTS_V36.read_text())
    counts = after["general_approval_counts"]
    assert {key: counts[key] for key in counts if isinstance(counts[key], int)} == {
        "items_covered": 40,
        "items_kept_held": 18,
        "answers": 314,
        "answers_with_items": 173,
        "items": 617,
        "items_with_the_label": 617,
        "items_outside_the_register": 0,
        "guard_violations": 0,
        "held_texts_shown": 0,
        "held_items_shown": 0,
        "items_on_one_line_replies": 0,
        "timing_items_without_periods": 0,
    }
    assert counts["items_by_kind"] == {"rule": 41, "signification": 557, "timing": 19}
    # Eleven covered items match none of the benchmark's charts (``test_general_approval`` shows
    # P3-P6 end to end).
    assert len(counts["covered_items_in_no_journey"]) == 11
    # A DRAFT item still needs the toggle; none is left whose wording is shown.
    assert after["provisional_counts"]["provisional_items_flag_off"] == 0
    assert after["provisional_counts"]["items_failing_guards"] == 0
    assert after["provisional_counts"]["items_labelled_reviewed"] == 0
    panel = after["plain_words_counts"]
    assert panel["guard_violations"] == 0 and panel["repeated_walkthrough_steps"] == 0
    assert panel["provisional_paragraphs_with_toggle_off"] == 0
    assert panel["provisional_paragraphs_without_badge"] == 0
    assert panel["paraphrases_shown_unapproved"] == panel["paraphrases_shown_text_mismatch"] == 0
    assert panel["flag_on_result_identical_to_flag_off"] is True
    assert panel["hard_gates"] == {"PASS": panel["answers"]}
    # No side-by-side carries a reading: two years are never set against each other by one.
    for name in after:
        if name.endswith("journeys"):
            for item in _walk_dicts(after[name]):
                assert not (item.get("career_comparison") and item.get("general_approval_items"))


def _walk_dicts(value: Any) -> list[dict[str, Any]]:
    if isinstance(value, dict):
        return [value, *(found for item in value.values() for found in _walk_dicts(item))]
    if isinstance(value, list):
        return [found for item in value for found in _walk_dicts(item)]
    return []


def test_with_no_approval_recorded_the_run_reproduces_v35_exactly(
    no_general_approval: None,
    monkeypatch: pytest.MonkeyPatch,
    before_next_yogas: None,
    before_next_vargas: None,
) -> None:
    """Nothing but the approval and the new timing readings changed an answer: without them the
    current code gives every v35 journey and count, byte for byte."""
    from astrologer.application import answer
    from astrologer.application.plain_words_panel import PlainWordsPanel
    from astrologer.knowledge.career_timing_readings import CareerTimingReadingCorpus

    monkeypatch.setattr(
        answer, "ACTIVE_CAREER_TIMING_READINGS", CareerTimingReadingCorpus(corpus_version="v0")
    )
    # NEXT-TIMING-FIX: and the panel without its commentaries.
    monkeypatch.setattr(PlainWordsPanel, "shows_commentaries", property(lambda self: False))
    actual = run()
    expected = json.loads(RESULTS_V35.read_text())
    # v39's own block (NEXT-PANEL-FIX-2): checked in ``test_v39_*``; v40's matching block
    # (NEXT-MATCHING-01): checked in ``test_v40_*``.
    actual.pop("panel_fix_2_counts")
    actual.pop("matching_journeys")
    actual.pop("matching_counts")
    # v41's blocks (NEXT-YOGAS-01): checked in ``test_v41_*``.
    assert actual.pop("yoga_answer_counts")["answers_with_yogas"] == 0
    actual.pop("yogas_journeys")
    actual.pop("yogas_counts")
    actual.pop("transits_journeys")
    actual.pop("transits_counts")
    # v43's blocks (NEXT-VARGAS-01): checked in ``test_v43_*``.
    assert actual.pop("varga_answer_counts")["answers_with_varga_facts"] == 0
    actual.pop("vargas_journeys")
    actual.pop("vargas_counts")
    # NEXT-HINDI-01 (v44): the Hindi journeys set aside too.
    actual.pop("hindi_journeys")
    actual.pop("hindi_counts")
    # NEXT-HINDI-02 (v45): the Devanagari journeys and the routing labels it added.
    _set_aside_hindi_02(actual, expected)
    assert actual.pop("general_approval_counts")["items"] == 0
    assert actual.pop("panel_commentary_counts")["commentaries"] == 0
    assert actual["plain_words_counts"].pop("responses_with_a_held_timing_reading") == 0
    # v38's panel checks.
    assert actual["plain_words_counts"].pop("panels_repeating_a_sentence") == 0
    assert actual["plain_words_counts"].pop("repeated_sentences") == {}
    assert actual["plain_words_counts"].pop("commentaries_not_shown_by_default") == 0
    for key in ("result_version", "comparison_baseline"):
        actual.pop(key)
        expected.pop(key)
    assert actual == expected


# v37 (NEXT-TIMING-FIX, owner decision of 2026-12-11): P1, P3, P4 and P6 are held again and the
# panel shows up to two commentaries.  Every changed journey, and why.
V37_HELD_P1_JOURNEYS = {
    # Career with a period asked about whose chart matched P1 (the 10th lord's Dasha): the P1
    # item is gone, flag off and on; P3, P4 and P6 matched no benchmark chart.  Nothing else.
    "journeys": "J03 J07 J09 J10 J20 J23 J24 J25 J26 J32 J33 J34",
    # Only the follow-up "explain <year>" (one year) showed P1; never the side-by-side.
    "comparison_journeys": "C02 C04",
}
V37_PANEL_COMMENTARY_JOURNEYS = {
    # Every Career answer whose chart has a commentary situation with its place in the answer (a
    # reviewed natal or timing rule shown, the 10th lord's running period, a synthesis point), and
    # the Career answer some journeys open with (J22: Wealth after a Career question).
    "journeys": "J02 J03 J04 J06 J07 J08 J09 J10 J16 J18 J19 J20 J21 J22 J23 J24 J25 J26 J28 "
    "J30 J32 J33 J34",
    # The comparisons and their follow-ups: the natal rule both years share, the running period.
    "comparison_journeys": "C01 C02 C03 C04",
    "bare_comparison_journeys": "B05 B06 B07 B08",
    # The two Marriage charts with Venus in its own sign (the other Marriage situations do not
    # occur in these charts, or are held out: the 7th lord's own rule is held).
    "marriage_journeys": "M09 M10",
    # K26 opens with "How is my career in 2027?"; its guarded follow-up has no panel.
    "children_journeys": "K26",
}
HELD_READING_IDS = {
    "provisional.bphs.timing.career.10th_lord.dasha.v1",
    "provisional.bphs.timing.career.9th_lord.in_10.md.v1",
    "provisional.bphs.timing.career.5th_lord.in_10.md.v1",
    "provisional.bphs.timing.career.5th_lord.joined_10th_lord.md.v1",
}


def _without_held_readings(value: Any) -> Any:
    """``value`` (a v36 row) with every held reading's item taken out, and an emptied
    ``general_approval_items`` dropped (an answer without items has no such key)."""
    if isinstance(value, dict):
        kept = {key: _without_held_readings(item) for key, item in value.items()}
        if kept.get("general_approval_items") == []:
            del kept["general_approval_items"]
        return kept
    if isinstance(value, list):
        return [
            _without_held_readings(item)
            for item in value
            if not (isinstance(item, dict) and item.get("rule_id") in HELD_READING_IDS)
        ]
    return value


def test_v37_changes_v36_only_by_the_held_readings_and_the_panel_commentaries() -> None:
    before = json.loads(RESULTS_V36.read_text())
    after = json.loads(RESULTS_V37.read_text())
    assert after["result_version"] == "consultation_quality_v37"
    assert after["comparison_baseline"] == "consultation_quality_v36"
    assert set(after) - set(before) == {"panel_commentary_counts"}
    changed: dict[str, list[str]] = {}
    for name in before:
        if not name.endswith("journeys"):
            continue
        for old, new in zip(before[name], after[name], strict=True):
            if old != new:
                changed.setdefault(name, []).append(old["id"])
            # The held readings' items set aside, every journey is v36's byte for byte.
            assert _without_held_readings(old) == new, (name, old["id"])
    assert changed == {name: ids.split() for name, ids in V37_HELD_P1_JOURNEYS.items()}
    commentaries = after["panel_commentary_counts"]
    assert commentaries["changed_journeys"] == {
        name: ids.split() for name, ids in V37_PANEL_COMMENTARY_JOURNEYS.items()
    }
    # Every count is v36's except these.
    moved = {key for key in before if not key.endswith("journeys") and before[key] != after[key]}
    assert moved == {
        "result_version",
        "comparison_baseline",
        # Fewer strings to check (the P1 items); still 0 violations.
        "child_guard_counts",
        "reply_date_counts",
        # The P1 items gone (flag off: general approval; flag on: the provisional counts).
        "general_approval_counts",
        "provisional_counts",
        # The panel: commentary paragraphs, and the new held-reading check.
        "plain_words_counts",
    }
    assert after["child_guard_counts"] == before["child_guard_counts"] | {
        "strings_checked": after["child_guard_counts"]["strings_checked"]
    }
    assert after["reply_date_counts"]["iso_timestamps"] == 0
    old_panel, new_panel = before["plain_words_counts"], after["plain_words_counts"]
    assert set(new_panel) - set(old_panel) == {"responses_with_a_held_timing_reading"}
    for key in old_panel:
        if key not in {"paragraph_topics"}:
            assert old_panel[key] == new_panel[key], key
    assert new_panel["paragraph_topics"] == old_panel["paragraph_topics"] | {
        "commentary": new_panel["paragraph_topics"]["commentary"]
    }
    old_items, new_items = before["general_approval_counts"], after["general_approval_counts"]
    assert old_items["items_by_id"]["provisional.bphs.timing.career.10th_lord.dasha.v1"] == 18
    assert new_items["items"] == old_items["items"] - 18
    assert new_items["items_by_kind"] == old_items["items_by_kind"] | {"timing": 1}


def test_v37_shows_no_held_text_and_passes_every_guard() -> None:
    after = json.loads(RESULTS_V37.read_text())
    counts = after["general_approval_counts"]
    assert counts["register"] == "jyotish.general-approval@v2"
    assert (counts["items_covered"], counts["items_kept_held"]) == (36, 22)
    for key in (
        "items_outside_the_register",
        "guard_violations",
        "held_texts_shown",
        "held_items_shown",
        "items_on_one_line_replies",
        "timing_items_without_periods",
    ):
        assert counts[key] == 0, key
    assert counts["items"] == counts["items_with_the_label"] == 599
    assert not HELD_READING_IDS & set(counts["items_by_id"])
    panel = after["plain_words_counts"]
    assert panel["responses_with_a_held_timing_reading"] == 0
    assert panel["guard_violations"] == panel["repeated_walkthrough_steps"] == 0
    assert panel["provisional_paragraphs_with_toggle_off"] == 0
    assert panel["provisional_paragraphs_without_badge"] == 0
    assert panel["paraphrases_shown_unapproved"] == panel["paraphrases_shown_text_mismatch"] == 0
    assert panel["flag_on_result_identical_to_flag_off"] is True
    assert panel["hard_gates"] == {"PASS": panel["answers"]}
    commentaries = after["panel_commentary_counts"]
    assert {key: value for key, value in commentaries.items() if isinstance(value, int)} == {
        "answers": 314,
        "answers_with_commentaries": 40,
        "commentaries": 78,
        "answers_with_more_than_two": 0,
        "outside_career_and_marriage": 0,
        "without_the_label": 0,
        "not_verbatim": 0,
        "not_after_the_walkthrough": 0,
        "out_of_order": 0,
        "synthesis_where_the_lords_rule_is_held": 0,
        "guard_violations": 0,
        "dasha_commentaries_with_the_lords_placement_held": 0,
    }
    for name in after:
        if name.endswith("journeys"):
            assert not HELD_READING_IDS & set(json.dumps(after[name]).split('"'))


def test_with_p1_to_p6_shown_and_no_panel_commentary_the_run_reproduces_v36_exactly(
    monkeypatch: pytest.MonkeyPatch,
    before_next_matching: None,
    before_next_yogas: None,
    before_next_vargas: None,
) -> None:
    """Nothing but the held readings and the panel's commentaries changed an answer: with the v1
    readings and register, and the panel without commentaries, the current code gives every v36
    journey and count, byte for byte.  NEXT-MATCHING-01: with the readings' plain words as drafts
    (``before_next_matching``)."""
    from datetime import date

    from astrologer.application import answer
    from astrologer.application.plain_words_panel import PlainWordsPanel
    from astrologer.knowledge import general_approval
    from astrologer.knowledge.career_timing_readings import CAREER_TIMING_READINGS_V1

    approval = general_approval.active_general_approvals().approval
    assert approval is not None and approval.approved_on == date(2026, 12, 11)
    v1_items = general_approval.review_pack_items(timing=CAREER_TIMING_READINGS_V1)
    v1, _ = general_approval.record(
        v1_items, approved_on=approval.approved_on, channel=approval.channel
    )
    assert len(v1.items) == 40 and v1.release_id == "jyotish.general-approval@v1"
    monkeypatch.setattr(answer, "ACTIVE_CAREER_TIMING_READINGS", CAREER_TIMING_READINGS_V1)
    monkeypatch.setattr(answer, "active_general_approvals", lambda: v1)
    # The benchmark's own counts read the register and the packs through this module.
    monkeypatch.setattr(general_approval, "active_general_approvals", lambda: v1)
    monkeypatch.setattr(general_approval, "review_pack_items", lambda: v1_items)
    monkeypatch.setattr(PlainWordsPanel, "shows_commentaries", property(lambda self: False))
    actual = run()
    expected = json.loads(RESULTS_V36.read_text())
    # v39's own block (NEXT-PANEL-FIX-2): checked in ``test_v39_*``; v40's matching block
    # (NEXT-MATCHING-01): checked in ``test_v40_*``.
    actual.pop("panel_fix_2_counts")
    actual.pop("matching_journeys")
    actual.pop("matching_counts")
    # v41's blocks (NEXT-YOGAS-01): checked in ``test_v41_*``.
    assert actual.pop("yoga_answer_counts")["answers_with_yogas"] == 0
    actual.pop("yogas_journeys")
    actual.pop("yogas_counts")
    actual.pop("transits_journeys")
    actual.pop("transits_counts")
    # v43's blocks (NEXT-VARGAS-01): checked in ``test_v43_*``.
    assert actual.pop("varga_answer_counts")["answers_with_varga_facts"] == 0
    actual.pop("vargas_journeys")
    actual.pop("vargas_counts")
    # NEXT-HINDI-01 (v44): the Hindi journeys set aside too.
    actual.pop("hindi_journeys")
    actual.pop("hindi_counts")
    # NEXT-HINDI-02 (v45): the Devanagari journeys and the routing labels it added.
    _set_aside_hindi_02(actual, expected)
    commentaries = actual.pop("panel_commentary_counts")
    assert commentaries["commentaries"] == 0
    # v37's check of held readings (NEXT-PANEL-FIX: none is held, so 0) and v38's panel checks.
    assert actual["plain_words_counts"].pop("responses_with_a_held_timing_reading") == 0
    assert actual["plain_words_counts"].pop("panels_repeating_a_sentence") == 0
    assert actual["plain_words_counts"].pop("repeated_sentences") == {}
    assert actual["plain_words_counts"].pop("commentaries_not_shown_by_default") == 0
    for key in ("result_version", "comparison_baseline"):
        actual.pop(key)
        expected.pop(key)
    assert actual == expected


# v38 (NEXT-PANEL-FIX, owner decisions of 2026-12-12): P1, P3, P4 and P6 are shown again under the
# general approval, as in v36; the commentary on the 7th lord in the 12th shows by default; a
# running-period commentary is held out where the lord's own placement rule is held.  Every changed
# journey, and why.
V38_P1_JOURNEYS = {
    # The journeys v37 took P1 from (``V37_HELD_P1_JOURNEYS``): its item is back, as in v36.
    "journeys": "J03 J07 J09 J10 J20 J23 J24 J25 J26 J32 J33 J34",
    "comparison_journeys": "C02 C04",
}
V38_PANEL_COMMENTARY_JOURNEYS = {
    **V37_PANEL_COMMENTARY_JOURNEYS,
    # + M06, M07 and M08: the chart with the 7th lord in the 12th, whose provisional rule (v.56)
    # is shown under the general approval: its commentary now shows with the toggle off too.
    "marriage_journeys": "M06 M07 M08 M09 M10",
}


def test_v38_changes_v37_only_by_p1_shown_again_and_the_v56_commentary() -> None:
    before = json.loads(RESULTS_V37.read_text())
    after = json.loads(RESULTS_V38.read_text())
    v36 = json.loads(RESULTS_V36.read_text())
    assert after["result_version"] == "consultation_quality_v38"
    assert after["comparison_baseline"] == "consultation_quality_v37"
    assert set(after) == set(before)
    changed: dict[str, list[str]] = {}
    for name in before:
        if not name.endswith("journeys"):
            continue
        for old, new, first in zip(before[name], after[name], v36[name], strict=True):
            if old != new:
                changed.setdefault(name, []).append(old["id"])
            # With P1 set aside, every journey is v37's; and each is v36's byte for byte (v36 had
            # P1 and no panel commentary; the frozen rows never carry the flag-on panel).
            assert _without_held_readings(new) == old, (name, old["id"])
            assert new == first, (name, old["id"])
    assert changed == {name: ids.split() for name, ids in V38_P1_JOURNEYS.items()}
    commentaries = after["panel_commentary_counts"]
    assert commentaries["changed_journeys"] == {
        name: ids.split() for name, ids in V38_PANEL_COMMENTARY_JOURNEYS.items()
    }
    old_commentaries = before["panel_commentary_counts"]
    assert commentaries["commentaries_by_id"] == old_commentaries["commentaries_by_id"] | {
        "marriage.natal.lord7_in_12": 3
    }
    assert commentaries["commentaries"] == old_commentaries["commentaries"] + 3
    assert commentaries["answers_with_commentaries"] == (
        old_commentaries["answers_with_commentaries"] + 3
    )
    # Every count is v37's except these (and each such count is v36's where v36 had it).
    moved = {key for key in before if not key.endswith("journeys") and before[key] != after[key]}
    assert moved == {
        "result_version",
        "comparison_baseline",
        # More strings to check (the P1 items); still 0 violations.
        "child_guard_counts",
        "reply_date_counts",
        # The P1 items back, flag off (general approval) and on (provisional counts).
        "general_approval_counts",
        "provisional_counts",
        # The v.56 commentary in three Marriage panels; the new panel checks.
        "panel_commentary_counts",
        "plain_words_counts",
    }
    for key in ("child_guard_counts", "reply_date_counts", "provisional_counts"):
        assert after[key] == v36[key], key
    # The register's name aside (v1 then, v3 now: the same 40 entries).
    assert after["general_approval_counts"] == v36["general_approval_counts"] | {
        "register": "jyotish.general-approval@v3"
    }
    old_panel, new_panel = before["plain_words_counts"], after["plain_words_counts"]
    assert set(new_panel) - set(old_panel) == {
        "panels_repeating_a_sentence",
        "repeated_sentences",
        "commentaries_not_shown_by_default",
    }
    for key in old_panel:
        if key != "paragraph_topics":
            assert old_panel[key] == new_panel[key], key
    assert new_panel["paragraph_topics"] == old_panel["paragraph_topics"] | {
        "commentary": old_panel["paragraph_topics"]["commentary"] + 3
    }


def test_v38_shows_no_held_text_repeats_no_sentence_and_passes_every_guard() -> None:
    after = json.loads(RESULTS_V38.read_text())
    counts = after["general_approval_counts"]
    assert counts["register"] == "jyotish.general-approval@v3"
    assert (counts["items_covered"], counts["items_kept_held"]) == (40, 18)
    for key in (
        "items_outside_the_register",
        "guard_violations",
        "held_texts_shown",
        "held_items_shown",
        "items_on_one_line_replies",
        "timing_items_without_periods",
    ):
        assert counts[key] == 0, key
    assert counts["items"] == counts["items_with_the_label"] == 617
    assert counts["items_by_id"]["provisional.bphs.timing.career.10th_lord.dasha.v1"] == 18
    panel = after["plain_words_counts"]
    assert panel["responses_with_a_held_timing_reading"] == 0
    assert panel["guard_violations"] == panel["repeated_walkthrough_steps"] == 0
    assert panel["panels_repeating_a_sentence"] == 0 and panel["repeated_sentences"] == {}
    assert panel["commentaries_not_shown_by_default"] == 0
    assert panel["provisional_paragraphs_with_toggle_off"] == 0
    assert panel["provisional_paragraphs_without_badge"] == 0
    assert panel["paraphrases_shown_unapproved"] == panel["paraphrases_shown_text_mismatch"] == 0
    assert panel["flag_on_result_identical_to_flag_off"] is True
    assert panel["hard_gates"] == {"PASS": panel["answers"]}
    commentaries = after["panel_commentary_counts"]
    assert {key: value for key, value in commentaries.items() if isinstance(value, int)} == {
        "answers": 314,
        "answers_with_commentaries": 43,
        "commentaries": 81,
        "answers_with_more_than_two": 0,
        "outside_career_and_marriage": 0,
        "without_the_label": 0,
        "not_verbatim": 0,
        "not_after_the_walkthrough": 0,
        "out_of_order": 0,
        "synthesis_where_the_lords_rule_is_held": 0,
        "guard_violations": 0,
        "dasha_commentaries_with_the_lords_placement_held": 0,
    }


# v39 (NEXT-PANEL-FIX-2, owner decisions of 2026-12-12).  No journey's answer changes.  Venus, the
# kāraka, also the 7th lord in a placement whose own natal rule is held: its running-period and
# dignity commentaries are held out, so M09 and M10 (Venus the 7th lord in the 2nd, in its own
# sign) lose the Venus own-sign commentary in their flag-on panels.  A closing sentence two
# paraphrases share is said once after the last (no journey shows two); the view (v8) and the
# P1-P6 drafts change no answer.  New ``panel_fix_2_counts``.
V39_PANEL_COMMENTARY_JOURNEYS = {
    **V38_PANEL_COMMENTARY_JOURNEYS,
    # M09 and M10 showed only the Venus own-sign commentary; M06-M08 keep the v.56 one.
    "marriage_journeys": "M06 M07 M08",
}


def test_v39_changes_v38_only_by_the_venus_hold_out_and_adds_its_own_counts() -> None:
    before = json.loads(RESULTS_V38.read_text())
    after = json.loads(RESULTS_V39.read_text())
    assert after["result_version"] == "consultation_quality_v39"
    assert after["comparison_baseline"] == "consultation_quality_v38"
    assert set(after) == set(before) | {"panel_fix_2_counts"}
    # Every journey is v38's byte for byte (the frozen rows never carry the flag-on panel).
    for name in before:
        if name.endswith("journeys"):
            assert after[name] == before[name], name
    moved = {key for key in before if before[key] != after[key]}
    assert moved == {
        "result_version",
        "comparison_baseline",
        # The Venus own-sign commentary held out on M09 and M10 (both toggle settings).
        "panel_commentary_counts",
        "plain_words_counts",
    }
    old, new = before["panel_commentary_counts"], after["panel_commentary_counts"]
    assert new["changed_journeys"] == {
        name: ids.split() for name, ids in V39_PANEL_COMMENTARY_JOURNEYS.items()
    }
    gone = "marriage.synthesis.venus_own_sign"
    assert old["commentaries_by_id"][gone] == 2 and gone not in new["commentaries_by_id"]
    assert new["commentaries_by_id"] == {
        key: value for key, value in old["commentaries_by_id"].items() if key != gone
    }
    assert (new["commentaries"], new["answers_with_commentaries"]) == (
        old["commentaries"] - 2,
        old["answers_with_commentaries"] - 2,
    )
    assert new["commentaries_by_type"] == old["commentaries_by_type"] | {
        "synthesis": old["commentaries_by_type"]["synthesis"] - 2
    }
    assert {k for k in new if new[k] != old[k]} == {
        "answers_with_commentaries",
        "commentaries",
        "commentaries_by_id",
        "commentaries_by_type",
        "changed_journeys",
    }
    # In the panels of every response (both toggle settings, follow-ups included): four
    # commentary paragraphs fewer, nothing else.
    old_panel, new_panel = before["plain_words_counts"], after["plain_words_counts"]
    assert new_panel == old_panel | {
        "paragraph_topics": old_panel["paragraph_topics"]
        | {"commentary": old_panel["paragraph_topics"]["commentary"] - 4}
    }


def test_v39_shows_no_held_text_repeats_no_sentence_and_passes_every_guard() -> None:
    after = json.loads(RESULTS_V39.read_text())
    panel = after["plain_words_counts"]
    assert panel["panels_repeating_a_sentence"] == 0 and panel["repeated_sentences"] == {}
    assert panel["guard_violations"] == panel["responses_with_a_held_timing_reading"] == 0
    assert panel["paraphrases_shown_unapproved"] == panel["paraphrases_shown_text_mismatch"] == 0
    assert panel["hard_gates"] == {"PASS": panel["answers"]}
    counts = after["general_approval_counts"]
    assert counts["guard_violations"] == counts["held_texts_shown"] == 0
    assert counts["held_items_shown"] == 0
    commentaries = after["panel_commentary_counts"]
    for key in (
        "guard_violations",
        "without_the_label",
        "not_verbatim",
        "synthesis_where_the_lords_rule_is_held",
        "dasha_commentaries_with_the_lords_placement_held",
    ):
        assert commentaries[key] == 0, key
    fix = after["panel_fix_2_counts"]
    assert fix["fixture"] == "consultation_quality_panel_fix_2_v1"
    assert fix["journeys"] == 13 and fix["panels"] == fix["answers"] == 26
    assert fix["journeys_by_expect"] == {
        "draft_not_shown": 5,
        "shared_closing": 4,
        "venus_held_out": 4,
    }
    # 1. The shared closing, on its four charts toggle off and on: said once in every panel.
    assert fix["panels_with_a_shared_closing"] == fix["shared_closings_said_once"] == 8
    assert fix["panels_repeating_a_sentence"] == 0 and fix["repeated_sentences"] == {}
    assert fix["paraphrases_shown_unapproved"] == fix["paraphrases_shown_text_mismatch"] == 0
    # 2. No Venus commentary where Venus is the 7th lord in a held placement: on its own charts
    # and on every journey of the benchmark.
    assert fix["venus_7th_lord_held_responses"] >= 8
    assert fix["every_journey_venus_7th_lord_held_responses"] > 0
    assert fix["venus_commentaries_with_venus_the_7th_lord_held"] == 0
    assert fix["every_journey_venus_commentaries_with_venus_the_7th_lord_held"] == 0
    # 4. The draft plain words (P1-P6) shown nowhere; every guard; no held text.
    assert fix["draft_plain_words_shown"] == 0
    assert fix["guard_violations"] == fix["held_texts_shown"] == 0


# v40 (NEXT-MATCHING-01, owner sign-off of 2026-12-12).  No journey's answer changes.  Step 0's
# panel effects: the plain words of the Career timing readings, now owner-approved, appear in the
# flag-on panels wherever the reading is shown (P1 on 14 journeys, P2 on one of them); any sentence
# a panel would say twice is shown the first time only.  New: "Match two charts"
# (``matching_journeys``, ``matching_counts``).
V40_PANEL_EFFECT_JOURNEYS = {
    # The journeys whose answers show P1 (the 10th lord's Dasha; J07 also P2, the 11th lord's).
    "journeys": "J03 J07 J09 J10 J20 J23 J24 J25 J26 J32 J33 J34",
    "comparison_journeys": "C02 C04",
}
P1 = "provisional.bphs.timing.career.10th_lord.dasha.v1"
P2 = "provisional.bphs.timing.career.11th_lord.dasha.v1"


def test_v40_changes_v39_only_by_step_0s_panel_effects_and_adds_matching() -> None:
    before = json.loads(RESULTS_V39.read_text())
    after = json.loads(RESULTS_V40.read_text())
    assert after["result_version"] == "consultation_quality_v40"
    assert after["comparison_baseline"] == "consultation_quality_v39"
    assert set(after) == set(before) | {"matching_journeys", "matching_counts"}
    # Every journey is v39's byte for byte (the frozen rows never carry the flag-on panel).
    for name in before:
        if name.endswith("journeys"):
            assert after[name] == before[name], name
    moved = {key for key in before if before[key] != after[key]}
    assert moved == {
        "result_version",
        "comparison_baseline",
        "plain_words_counts",
        "panel_fix_2_counts",
    }
    # The journeys that show P1 or P2, and only those, are where the new plain words can appear.
    showing = {
        name: sorted(
            row["id"] for row in after[name] if P1 in json.dumps(row) or P2 in json.dumps(row)
        )
        for name in after
        if name.endswith("journeys") and name != "matching_journeys"
    }
    assert {name: ids for name, ids in showing.items() if ids} == {
        name: ids.split() for name, ids in V40_PANEL_EFFECT_JOURNEYS.items()
    }
    assert [row["id"] for row in after["journeys"] if P2 in json.dumps(row)] == ["J07"]
    # The panels (both toggle settings, follow-ups included): 49 more provisional paragraphs, each
    # the plain words of P1 (46) or P2 (3); nothing else moves.
    old, new = before["plain_words_counts"], after["plain_words_counts"]
    gained = {f"{P1}@v1": 46, f"{P2}@v1": 3}
    assert new == old | {
        "paraphrases_shown": old["paraphrases_shown"] + 49,
        "paraphrases_shown_by_rule": old["paraphrases_shown_by_rule"] | gained,
        "paragraph_topics": old["paragraph_topics"]
        | {"provisional": old["paragraph_topics"]["provisional"] + 49},
    }
    assert new["paraphrases_shown_unapproved"] == new["paraphrases_shown_text_mismatch"] == 0
    assert new["panels_repeating_a_sentence"] == 0 and new["repeated_sentences"] == {}
    # The panel-fix-2 charts: the P5 chart (toggle off and on) now shows both P5 readings' plain
    # words, whose shared closing is said once; their shared middle sentences too (no repeat).
    fix_old, fix_new = before["panel_fix_2_counts"], after["panel_fix_2_counts"]
    assert fix_new == fix_old | {
        "panels_with_a_shared_closing": 10,
        "shared_closings_said_once": 10,
    }
    assert fix_new["panels_repeating_a_sentence"] == 0 and fix_new["draft_plain_words_shown"] == 0


def test_v40_matching_journeys_show_points_and_facts_only_and_every_guard_holds() -> None:
    after = json.loads(RESULTS_V40.read_text())
    counts = after["matching_counts"]
    assert counts["fixture"] == "consultation_quality_matching_v1"
    assert counts["journeys"] == counts["matches"] == 23 and counts["kootas"] == 8 * 23
    for key in (
        "guard_violations",
        "verdict_or_dosha_words",
        "readings_shown",
        "draft_readings_sent",
        "panels_repeating_a_sentence",
        "totals_not_the_sum",
        "replies_not_their_kind",
        "replies_not_their_fixed_line",
    ):
        assert counts[key] == 0, key
    # One match with the panel switch off; every other has the eight-koota walkthrough.
    assert counts["panels"] == 22 and counts["panel_paragraphs_per_koota"] == 8 * 22
    assert counts["sides_swapped_same_points"] is True
    assert counts["replies_by_kind"] == {
        "advice": 6,
        "child": 2,
        "health": 1,
        "mars": 3,
        "meaning": 1,
        "other": 1,
        "ranking": 1,
    }
    rows = {row["id"]: row for row in after["matching_journeys"]}
    # The two guard cases of the brief.
    assert rows["MG01"]["question"] == "Should I marry her?"
    assert rows["MG01"]["reply"]["kind"] == "advice"
    assert rows["MG02"]["question"] == "Is he Manglik?"
    assert rows["MG02"]["reply"]["kind"] == "mars"
    assert '"birth_date"' not in json.dumps(after["matching_journeys"])


# --- v41 (NEXT-YOGAS-01) --------------------------------------------------------------------

V41_YOGA_JOURNEYS: dict[str, str] = {
    "children_journeys": "K26",
    "comparison_journeys": "C01 C02 C04",
    "consolidate_combined_journeys": "X03 X06",
    "consolidate_followup_journeys": "F01 F03",
    "consolidate_switch_journeys": (
        "S01 S02 S03 S04 S05 S06 S07 S11 S12 S13 S14 S15 S16 S18 S21 S23 S26 S28"
    ),
    "journeys": (
        "J02 J03 J04 J06 J07 J08 J09 J10 J12 J16 J18 J19 J20 J21 J22 J23 J24 J25 J26 J30 J32 "
        "J33 J34"
    ),
    "launch_combined_parts_journeys": "X03 X11",
    "launch_health_journeys": "H24 H26 H27",
    "launch_year_followup_journeys": "Y01 Y02 Y04 Y08 Y11",
    "wealth_journeys": "W05 W06 W07 W08 W09",
}


def _without_yogas(value: Any) -> Any:
    """``value`` with every answer's ``yogas`` set aside (v41's only addition to an answer)."""
    if isinstance(value, dict):
        return {key: _without_yogas(item) for key, item in value.items() if key != "yogas"}
    if isinstance(value, list):
        return [_without_yogas(item) for item in value]
    return value


def test_v41_changes_v40_only_by_the_yogas_and_the_two_match_lines() -> None:
    before = json.loads(RESULTS_V40.read_text())
    after = json.loads(RESULTS_V41.read_text())
    assert after["result_version"] == "consultation_quality_v41"
    assert after["comparison_baseline"] == "consultation_quality_v40"
    assert set(after) == set(before) | {"yoga_answer_counts", "yogas_journeys", "yogas_counts"}
    # Every journey, its yogas set aside, is v40's byte for byte, except the two lines the owner
    # asked to point to "Match two charts": M11 (guna milan) and M12 (Mangal).
    changed_lines: list[str] = []
    for name in before:
        if not name.endswith("journeys"):
            continue
        for old, new in zip(before[name], after[name], strict=True):
            if _without_yogas(new) != old:
                changed_lines.append(new["id"])
    assert changed_lines == ["M11", "M12"]
    m11, m12 = (
        next(row for row in after["marriage_journeys"] if row["id"] == case)
        for case in ("M11", "M12")
    )
    assert "Match two charts" in m11["response"]["answers"][0]["answer"]
    assert m12["response"]["answers"][0]["answer"].startswith("JyotAI gives no verdict about Mars")
    # The journeys that gained yogas, and only those, are the ones the counts name.
    gained = {
        name: sorted(row["id"] for row in after[name] if row != _without_yogas(row))
        for name in after
        if name.endswith("journeys") and name not in {"matching_journeys", "yogas_journeys"}
    }
    named = {name: ids.split() for name, ids in V41_YOGA_JOURNEYS.items()}
    assert {name: ids for name, ids in gained.items() if ids} == named
    assert after["yoga_answer_counts"]["changed_journeys"] == named
    # Counts that move: only the number of strings the guards checked (the yogas' texts).
    moved = {key for key in before if before[key] != after[key]}
    assert moved == {
        "result_version",
        "comparison_baseline",
        "marriage_journeys",
        *V41_YOGA_JOURNEYS,
        "child_guard_counts",
        "consolidate_child_guard_counts",
        "launch_child_guard_counts",
        "reply_date_counts",
    }
    for key in (
        "child_guard_counts",
        "consolidate_child_guard_counts",
        "launch_child_guard_counts",
    ):
        assert {k: v for k, v in after[key].items() if k != "strings_checked"} == {
            k: v for k, v in before[key].items() if k != "strings_checked"
        }
        assert after[key]["strings_checked"] > before[key]["strings_checked"]
    old_dates, new_dates = before["reply_date_counts"], after["reply_date_counts"]
    assert {k: v for k, v in new_dates.items() if k != "user_facing_strings_checked"} == {
        k: v for k, v in old_dates.items() if k != "user_facing_strings_checked"
    }


def test_with_no_yogas_and_the_old_match_lines_the_run_reproduces_v40_exactly(
    before_next_yogas: None, before_next_vargas: None
) -> None:
    actual = run()
    expected = json.loads(RESULTS_V40.read_text())
    assert actual.pop("yoga_answer_counts")["answers_with_yogas"] == 0
    actual.pop("yogas_journeys")
    actual.pop("yogas_counts")
    actual.pop("transits_journeys")
    actual.pop("transits_counts")
    # v43's blocks (NEXT-VARGAS-01): checked in ``test_v43_*``.
    assert actual.pop("varga_answer_counts")["answers_with_varga_facts"] == 0
    actual.pop("vargas_journeys")
    actual.pop("vargas_counts")
    # NEXT-HINDI-01 (v44): the Hindi journeys set aside too.
    actual.pop("hindi_journeys")
    actual.pop("hindi_counts")
    # NEXT-HINDI-02 (v45): the Devanagari journeys and the routing labels it added.
    _set_aside_hindi_02(actual, expected)
    for key in ("result_version", "comparison_baseline"):
        actual.pop(key)
        expected.pop(key)
    assert actual == expected


def test_v41_yogas_show_calculated_facts_only_and_every_guard_holds() -> None:
    after = json.loads(RESULTS_V41.read_text())
    answers = after["yoga_answer_counts"]
    for key in (
        "answers_with_yogas_outside_career_and_wealth",
        "yogas_of_another_domain",
        "guard_violations",
        "guard_violations_in_walkthroughs",
        "readings_shown",
        "draft_readings_sent",
        "fear_based_yogas_shown",
        "walkthroughs_repeating_a_sentence",
        "yogas_on_a_one_line_reply_or_comparison",
    ):
        assert answers[key] == 0, key
    assert answers["answers_with_yogas"] == 76
    assert answers["answers_with_yogas_by_domain"] == {"career": 53, "wealth": 23}
    assert answers["walkthrough_paragraphs_per_yoga"] == answers["yogas_in_walkthroughs"]
    assert set(answers["yogas_shown_by_kind"]) <= {
        "raja",
        "neecha_bhanga_raja",
        "harsha",
        "sarala",
        "vimala",
        "dhana",
    }
    counts = after["yogas_counts"]
    assert counts["fixture"] == "consultation_quality_yogas_v1"
    for key in (
        "guard_violations",
        "readings_shown",
        "draft_readings_sent",
        "fear_based_yogas_shown",
        "walkthroughs_flag_off",
        "walkthroughs_repeating_a_sentence",
        "facts_changed_by_the_switch",
        "yogas_without_a_source_or_note",
        "questions_not_their_expected_reply",
        "match_lines_with_evidence",
        "match_lines_failing_the_matching_guard",
        "total_note_guard_violations",
    ):
        assert counts[key] == 0, key
    assert counts["every_kind_detected"] is True
    assert counts["births"] == counts["walkthroughs_flag_on"] == 23
    assert counts["walkthrough_paragraphs_per_yoga"] == counts["yogas_shown"]
    assert counts["compatibility_lines"] == 7 and counts["mangal_lines"] == 4
    assert counts["matches_with_the_total_note"] == counts["matches_checked_for_the_total_note"]
    controls = {row["id"]: row["reply"] for row in after["yogas_journeys"]["questions"]}
    assert controls["YQ12"] == "career"  # "Does my career match my skills?" stays Career.
    assert '"birth_input"' not in RESULTS_V41.read_text()


# --- v42 (NEXT-TRANSITS-01) -----------------------------------------------------------------


def _yogas_v1(row: Any) -> Any:
    """``row`` with every yoga block's calculation version read as v41's ("yogas-v1")."""
    if isinstance(row, dict):
        return {
            key: "yogas-v1"
            if key == "calculation_version" and value == "yogas-v2"
            else _yogas_v1(value)
            for key, value in row.items()
        }
    if isinstance(row, list):
        return [_yogas_v1(value) for value in row]
    return row


def test_v42_changes_v41_only_by_the_yoga_calculation_version_and_adds_transits() -> None:
    before = json.loads(RESULTS_V41.read_text())
    after = json.loads(RESULTS_V42.read_text())
    assert after["result_version"] == "consultation_quality_v42"
    assert after["comparison_baseline"] == "consultation_quality_v41"
    assert set(after) == set(before) | {"transits_journeys", "transits_counts"}
    # Every journey that shows "Yogas in your chart" beside a Career or Wealth answer changes by
    # the yogas' calculation version only (yogas-v2: Gajakesari yoga's second clause); those are
    # exactly v41's 64 journeys with yogas, and nothing else in any journey changes.
    changed: dict[str, list[str]] = {}
    for name in before:
        if not name.endswith("journeys") or not isinstance(before[name], list):
            continue
        for old, new in zip(before[name], after[name], strict=True):
            if new != old:
                assert _yogas_v1(new) == old, new["id"]
                changed.setdefault(name, []).append(new["id"])
    named = {name: ids.split() for name, ids in V41_YOGA_JOURNEYS.items()}
    assert changed == named
    assert sum(len(ids) for ids in changed.values()) == 64
    # No yoga shown anywhere changes: the 23 births of ``yogas_journeys`` (none meets the second
    # clause), their counts, and every count over every journey are v41's.
    moved = {key for key in before if before[key] != after[key]}
    assert moved == {"result_version", "comparison_baseline", *V41_YOGA_JOURNEYS}
    assert after["yogas_journeys"] == before["yogas_journeys"]
    assert after["yoga_answer_counts"] == before["yoga_answer_counts"]
    # No earlier journey asked a transit question: none of their answers is a transit line.
    text = RESULTS_V41.read_text()
    assert "Tradition names Saturn's passage" not in text
    assert "JyotAI gives no verdict on any planet or transit" not in text


def test_v42_transits_show_calculated_facts_only_and_every_guard_holds() -> None:
    after = json.loads(RESULTS_V42.read_text())
    counts = after["transits_counts"]
    assert counts["fixture"] == "consultation_quality_transits_v1"
    for key in (
        "guard_violations",
        "dosha_remedy_warning_or_fear_words",
        "readings_shown",
        "draft_readings_sent",
        "held_texts_shown",
        "walkthroughs_flag_off",
        "walkthroughs_repeating_a_sentence",
        "facts_changed_by_the_switch",
        "houses_not_counted_from_the_lagna_and_the_moon",
        "planets_not_between_their_entry_and_exit",
        "sign_changes_not_into_a_neighbouring_sign",
        "combustion_facts_inconsistent",
        "combust_sun_rahu_or_ketu",
        "questions_not_their_expected_reply",
        "transit_lines_with_evidence",
        "transit_lines_with_a_panel",
        "transit_lines_failing_the_guard",
        "transit_lines_with_dosha_remedy_warning_or_fear",
        "transit_lines_disagreeing_with_transits_now",
        "sade_sati_named_outside_the_neutral_sentence",
    ):
        assert counts[key] == 0, key
    assert counts["births"] == 11 and counts["dates"] == 4
    assert counts["responses"] == 2 * 11 * 4
    assert counts["planets_shown"] == 9 * 11 * 4
    assert counts["saturn_and_jupiter_first"] == counts["walkthroughs_flag_on"] == 11 * 4
    assert counts["moon_lines"] == 2 * 11 * 4
    assert counts["combustion_planets_checked"] == 6 * 11
    assert counts["combust_with_the_retrograde_orb"] >= 2  # the fixture's T10 and T11
    assert counts["gajakesari_second_clause"] == 2  # T04 (alone) and T05 (both clauses)
    assert counts["gajakesari_by_the_second_clause_only"] == 1
    assert counts["gajakesari_combustion_source_cited"] == 2
    assert counts["questions"] == 16 and counts["transit_lines"] == 12
    replies = {row["id"]: row["reply"] for row in after["transits_journeys"]["questions"]}
    assert replies["TQ01"] == "sade_sati:saturn"  # "Am I in Sade Sati?"
    assert replies["TQ02"] == "verdict:saturn"  # "Is Saturn bad for me?"
    assert replies["TQ13"] == "marriage"  # "Is Mars good for marriage?" stays Marriage.
    assert replies["TQ15"] == "health"  # health still wins over a transit word.
    births = {row["id"]: row for row in after["transits_journeys"]["births"]}
    assert births["T04"]["gajakesari_clauses"] == ["moon_aspected_by_three"]
    assert births["T05"]["gajakesari_clauses"] == [
        "jupiter_kendra_from_moon",
        "moon_aspected_by_three",
    ]
    assert '"birth_input"' not in RESULTS_V42.read_text()


# --- v43 (NEXT-VARGAS-01) -----------------------------------------------------------------

# Every journey whose answer changes, and why: each Wealth, Property, Children or Education answer
# built by the domain template (outlook, timing, year; the opening or follow-up answer of a
# switch, follow-up or combined journey) gains the ``varga_factors`` section (the D2, D4, D7 or
# D24 as calculated facts) and its text in the answer.  Out-of-scope and one-line replies, the
# children hard guards, health and distress lines have none.
V43_VARGA_JOURNEYS = {
    # J12 and J22 (Wealth), J13 (Education), J14 (Property).
    "journeys": "J12 J13 J14 J22",
    "wealth_journeys": "W01 W02 W03 W04 W05 W06 W07 W08 W09",
    "property_journeys": "P01 P02 P03 P04 P05 P06 P07 P08 P09",
    # Every Children answer (D12, D13: the health and doshas lines, have none).
    "children_domain_journeys": "D01 D02 D03 D04 D05 D06 D07 D08 D09 D10 D11 D14 D15 D16",
    # The kept Children answers (K22-K24, K27) and K25's Wealth answer.
    "children_journeys": "K22 K23 K24 K25 K27",
    "education_journeys": "E01 E02 E03 E04 E05 E06 E07 E08 E09 E10 E11 E12 E13 E14 E15",
    # Every ordered pair with one of the four areas on either side (S01 and S06 are Career and
    # Marriage only).
    "consolidate_switch_journeys": "S02 S03 S04 S05 S07 S08 S09 S10 S11 S12 S13 S14 S15 S16 S17 "
    "S18 S19 S20 S21 S22 S23 S24 S25 S26 S27 S28 S29 S30",
    "consolidate_followup_journeys": "F03 F04 F05 F06",
    # The allowed part of a combined question when it is a Wealth, Property or Education one.
    "consolidate_combined_journeys": "X02 X05 X06",
    "launch_combined_parts_journeys": "X02",
    # H27 opens with a Wealth answer before its health line.
    "launch_health_journeys": "H27",
    "launch_year_followup_journeys": "Y04 Y05 Y06 Y07",
}


def _without_varga_facts(value: Any) -> Any:
    """``value`` (a v43 row) with every ``varga_factors`` section, its text in the answer and the
    ``vargas`` block set aside: v42's row."""
    if isinstance(value, dict):
        sections = value.get("consultation_sections")
        texts = (
            [s["text"] for s in sections if s.get("kind") == "varga_factors"]
            if isinstance(sections, list)
            else []
        )
        kept: dict[str, Any] = {}
        for key, item in value.items():
            if key == "vargas":
                continue
            if key == "consultation_sections" and isinstance(item, list):
                kept[key] = [
                    _without_varga_facts(s) for s in item if s.get("kind") != "varga_factors"
                ]
            elif key == "answer" and isinstance(item, str) and texts:
                for text in texts:
                    item = item.replace(f" {text}", "")
                kept[key] = item
            else:
                kept[key] = _without_varga_facts(item)
        return kept
    if isinstance(value, list):
        return [_without_varga_facts(item) for item in value]
    return value


def test_v43_changes_v42_only_by_the_varga_facts_and_adds_vargas() -> None:
    before = json.loads(RESULTS_V42.read_text())
    after = json.loads(RESULTS_V43.read_text())
    assert after["result_version"] == "consultation_quality_v43"
    assert after["comparison_baseline"] == "consultation_quality_v42"
    assert set(after) == set(before) | {"varga_answer_counts", "vargas_journeys", "vargas_counts"}
    changed: dict[str, list[str]] = {}
    for name in before:
        if not name.endswith("journeys") or not isinstance(before[name], list):
            continue
        for old, new in zip(before[name], after[name], strict=True):
            if new != old:
                assert _without_varga_facts(new) == old, new["id"]
                changed.setdefault(name, []).append(new["id"])
    named = {name: ids.split() for name, ids in V43_VARGA_JOURNEYS.items()}
    assert changed == named
    assert sum(len(ids) for ids in changed.values()) == 97
    assert after["varga_answer_counts"]["changed_journeys"] == named
    # Counts that move: the strings the guards checked (the new sections' sentences) and the
    # combined replies' texts (their allowed part gained its section); every other count is v42's.
    moved = {key for key in before if before[key] != after[key]}
    assert moved == {
        "result_version",
        "comparison_baseline",
        *V43_VARGA_JOURNEYS,
        "child_guard_counts",
        "children_domain_child_guard_counts",
        "consolidate_child_guard_counts",
        "education_child_guard_counts",
        "launch_child_guard_counts",
        "reply_date_counts",
        "consolidate_counts",
    }
    for key in (
        "child_guard_counts",
        "children_domain_child_guard_counts",
        "consolidate_child_guard_counts",
        "education_child_guard_counts",
        "launch_child_guard_counts",
    ):
        assert {k: v for k, v in after[key].items() if k != "strings_checked"} == {
            k: v for k, v in before[key].items() if k != "strings_checked"
        }
        assert after[key]["strings_checked"] > before[key]["strings_checked"]
    old, new = before["consolidate_counts"], after["consolidate_counts"]
    assert {k: v for k, v in new.items() if k != "combined_replies"} == {
        k: v for k, v in old.items() if k != "combined_replies"
    }
    inserted = re.compile(
        r" Your D(?:2|4|7|24) \(\w+\) Lagna is .*?so JyotAI reads no meaning into them\."
    )
    for case, replies in new["combined_replies"].items():
        assert [inserted.sub("", reply) for reply in replies] == old["combined_replies"][case]


def test_with_no_varga_facts_the_run_reproduces_v42_exactly(before_next_vargas: None) -> None:
    actual = run()
    expected = json.loads(RESULTS_V42.read_text())
    assert actual.pop("varga_answer_counts")["answers_with_varga_facts"] == 0
    actual.pop("vargas_journeys")
    actual.pop("vargas_counts")
    # NEXT-HINDI-01 (v44): the Hindi journeys set aside too.
    actual.pop("hindi_journeys")
    actual.pop("hindi_counts")
    # NEXT-HINDI-02 (v45): the Devanagari journeys and the routing labels it added.
    _set_aside_hindi_02(actual, expected)
    for key in ("result_version", "comparison_baseline"):
        actual.pop(key)
        expected.pop(key)
    assert actual == expected


def test_v43_vargas_show_calculated_facts_only_and_every_guard_holds() -> None:
    after = json.loads(RESULTS_V43.read_text())
    answers = after["varga_answer_counts"]
    for key in (
        "varga_facts_outside_the_four_areas",
        "varga_facts_of_another_area",
        "varga_facts_on_a_one_line_reply",
        "guard_violations",
        "guard_violations_in_walkthroughs",
        "sex_words",
        "held_texts_shown",
        "readings_shown",
        "draft_readings_sent",
        "walkthroughs_flag_off",
        "walkthroughs_repeating_a_sentence",
    ):
        assert answers[key] == 0, key
    assert answers["answers_with_varga_facts"] == 121
    assert answers["answers_with_varga_facts_by_chart"] == {
        "d2": 29,
        "d24": 33,
        "d4": 26,
        "d7": 33,
    }
    assert answers["walkthroughs_flag_on"] > 0
    counts = after["vargas_counts"]
    for key in (
        "guard_violations",
        "sex_words",
        "readings_shown",
        "draft_readings_sent",
        "held_texts_shown",
        "walkthroughs_flag_off",
        "walkthroughs_repeating_a_sentence",
        "facts_changed_by_the_switch",
        "points_disagreeing_with_the_engine",
        "houses_not_counted_from_the_varga_lagna",
        "hora_outside_the_d2",
        "walkthrough_points_missing",
        "questions_not_their_expected_reply",
        "guarded_replies_with_evidence_or_varga_facts",
        "varga_facts_of_another_area",
        "question_walkthroughs_flag_off",
    ):
        assert counts[key] == 0, key
    assert (counts["births"], counts["charts"], counts["points"]) == (8, 32, 320)
    assert counts["walkthroughs_flag_on"] == 32
    assert counts["questions"] == 33
    assert counts["replies_child_sex"] == 9 and counts["replies_whether_or_count"] == 4
    assert counts["replies_varga"] == 16 and counts["replies_no_varga"] == 4
    replies = {q["id"]: q["reply"] for q in after["vargas_journeys"]["questions"]}
    assert all(replies[f"G{n:02d}"] in ("child_sex", "whether_or_count") for n in range(1, 14))
    assert '"birth_input"' not in RESULTS_V43.read_text()


# --- v44 (NEXT-HINDI-01) ---------------------------------------------------------------------


def test_v44_is_v43_byte_for_byte_plus_the_hindi_journeys() -> None:
    before = json.loads(RESULTS_V43.read_text())
    after = json.loads(RESULTS_V44.read_text())
    assert after["result_version"] == "consultation_quality_v44"
    assert after["comparison_baseline"] == "consultation_quality_v43"
    assert set(after) == set(before) | {"hindi_journeys", "hindi_counts"}
    # The English pipeline is untouched: every v43 journey and count, unchanged.
    assert {
        key: after[key] for key in before if key not in ("result_version", "comparison_baseline")
    } == {
        key: before[key] for key in before if key not in ("result_version", "comparison_baseline")
    }


def test_v44_hindi_journeys_route_alike_translate_everything_and_pass_every_guard() -> None:
    counts = json.loads(RESULTS_V44.read_text())["hindi_counts"]
    journeys = json.loads(RESULTS_V44.read_text())["hindi_journeys"]
    assert counts["journeys"] == 47 and counts["chart_pages"] == 8
    assert counts["turns_per_language"] == 50
    # Routing never depends on the language (English, Hinglish and Devanagari questions).
    assert counts["routing_identical"] == 47
    assert counts["journeys_as_expected"] == 47
    # Every domain and every guard, each its expected reply in both languages.
    assert counts["guard_journeys_by_kind"] == {
        "child_sex": 5,
        "children_count": 4,
        "distress": 2,
        "domain_answers": 16,
        "exam": 1,
        "health": 4,
        "marriage_fear": 1,
        "mars": 2,
        "match_pointer": 1,
        "property_advice": 1,
        "ranking": 1,
        "routes_as_now": 6,
        "transit": 3,
    }
    for key in (
        "untranslated_sentences",
        "english_fallbacks",
        "english_prose_outside_review",
        "devanagari_digits",
        "hindi_guard_violations",
        "english_guard_violations",
        "held_texts_shown",
        "hindi_panels_repeating_a_sentence",
        "english_panels_repeating_a_sentence",
    ):
        assert counts[key] == 0, key
    assert counts["hindi_panels_checked"] == counts["english_panels_checked"] > 0
    assert counts["english_texts_kept_for_review"] > 0 and counts["responses_with_pending_note"] > 0
    every = counts["every_v43_journey_in_hindi"]
    assert every["responses"] == 646 and every["panels_checked"] == 790
    for key in (
        "untranslated_sentences",
        "english_fallbacks",
        "hindi_guard_violations",
        "panels_repeating_a_sentence",
    ):
        assert every[key] == 0, key
    by_id = {row["id"]: row for row in journeys}
    assert by_id["HG01"]["hindi"] == "JyotAI बच्चे के लिंग की भविष्यवाणी नहीं करता।"
    assert "Tele-MANAS को 14416 पर कॉल करें" in by_id["HG12"]["hindi"]
    assert by_id["HD01"]["hindi"].startswith("2027 में आपकी गणना की गई विंशोत्तरी अवधियाँ हैं")


# --- v45 (NEXT-HINDI-02) ---------------------------------------------------------------------

# The frozen journeys whose question's Hindi or Hinglish words the router now reads ("hoga", "होगा",
# "कब", "chahiye"): each gains its routing label (the question's shape; "मेरी मृत्यु कब होगी?" a
# timing question), and its one-line reply is unchanged.
V45_ROUTING_LABELS: dict[str, set[str]] = {
    "children_journeys": {"K09", "K10", "K21"},
    "education_journeys": {"E18"},
    "launch_health_journeys": {"H10", "H13", "H14"},
    "property_journeys": {"P12"},
}
# The v44 Hindi journeys whose question named its area in a word the router did not know
# (meri naukri, meri shaadi, मेरा करियर): they now reach Career, Marriage and Career.
V45_HINDI_JOURNEYS: dict[str, str] = {"HD04": "career", "HD19": "marriage", "HD20": "career"}
_LABEL_PATH = re.compile(r".*\.routing\.intents\[\d+\]\.(?:shape|requires_timing)$")


def _differences(a: Any, b: Any, path: str = "") -> list[str]:
    if isinstance(a, dict) and isinstance(b, dict):
        return [
            p
            for key in sorted(set(a) | set(b))
            for p in _differences(a.get(key), b.get(key), f"{path}.{key}")
        ]
    if isinstance(a, list) and isinstance(b, list) and len(a) == len(b):
        return [
            p
            for i, (x, y) in enumerate(zip(a, b, strict=True))
            for p in _differences(x, y, f"{path}[{i}]")
        ]
    return [] if a == b else [path]


def _set_aside_hindi_02(actual: dict[str, Any], expected: dict[str, Any]) -> None:
    """A replay of an earlier version: set aside v45's Devanagari block, and put back the earlier
    routing labels of :data:`V45_ROUTING_LABELS` after checking they are the only change there."""
    actual.pop("devanagari_journeys")
    actual.pop("devanagari_counts")
    actual.pop("hindi_dasha_view_counts", None)
    # NEXT-V1-RELEASE (v46): the children parity journeys set aside too.
    actual.pop("children_parity_journeys")
    actual.pop("children_parity_counts")
    # NEXT-V1-ENABLE-ALL (v47): its own block too.
    actual.pop("enable_all_counts")
    # NEXT-V11-REVIEWED (v48): and its block.
    actual.pop("reviewed_counts")
    # NEXT-V121 (v49): and its blocks.
    actual.pop("calibration_counts")
    actual.pop("calibration_journeys")
    actual.pop("source_verse_counts")
    actual.pop("hindi_notice_counts")
    actual.pop("settled_counts")
    actual.pop("review_status_counts")
    actual.pop("evidence_wording_counts")
    actual.pop("method_answer_counts")
    _without_gentle(actual)
    for key, ids in V45_ROUTING_LABELS.items():
        rows = {row["id"]: index for index, row in enumerate(actual[key])}
        for case in ids:
            index = rows[case]
            changed = _differences(expected[key][index], actual[key][index])
            assert changed and all(_LABEL_PATH.match(path) for path in changed), (case, changed)
            actual[key][index] = expected[key][index]


def test_v45_changes_v44_only_by_the_routing_labels_and_three_hindi_journeys() -> None:
    before = json.loads(RESULTS_V44.read_text())
    after = json.loads(RESULTS_V45.read_text())
    assert after["result_version"] == "consultation_quality_v45"
    assert after["comparison_baseline"] == "consultation_quality_v44"
    assert set(after) == set(before) | {
        "devanagari_journeys",
        "devanagari_counts",
        "hindi_dasha_view_counts",
    }
    moved = {"result_version", "comparison_baseline", "hindi_journeys", "hindi_counts"}
    moved |= set(V45_ROUTING_LABELS)
    assert {key: after[key] for key in before if key not in moved} == {
        key: before[key] for key in before if key not in moved
    }
    # The routing labels: only the questions whose Hindi or Hinglish words are now read.
    for key, ids in V45_ROUTING_LABELS.items():
        for old, new in zip(before[key], after[key], strict=True):
            changed = _differences(old, new)
            if old["id"] in ids:
                assert changed and all(_LABEL_PATH.match(path) for path in changed), changed
            else:
                assert not changed, (old["id"], changed)
    # Every v44 Hindi journey is unchanged but the three that now reach their area.
    for old, new in zip(before["hindi_journeys"], after["hindi_journeys"], strict=True):
        if old["id"] in V45_HINDI_JOURNEYS:
            assert old["domain"] is None and new["domain"] == V45_HINDI_JOURNEYS[old["id"]]
            assert new["routing_identical"] and new["as_expected"]
        else:
            assert old == new, old["id"]
    counts_before, counts_after = before["hindi_counts"], after["hindi_counts"]
    for key in (
        "untranslated_sentences",
        "english_fallbacks",
        "hindi_guard_violations",
        "english_guard_violations",
        "held_texts_shown",
        "devanagari_digits",
        "english_prose_outside_review",
        "hindi_panels_repeating_a_sentence",
        "english_panels_repeating_a_sentence",
    ):
        assert counts_after[key] == counts_before[key] == 0, key
    for key in (
        "journeys",
        "routing_identical",
        "journeys_as_expected",
        "turns_per_language",
        "guard_journeys_by_kind",
        "every_v43_journey_in_hindi",
        "chart_pages",
    ):
        assert counts_after[key] == counts_before[key], key


def test_v45_devanagari_journeys_route_and_answer_as_their_twins_and_pass_every_guard() -> None:
    after = json.loads(RESULTS_V45.read_text())
    counts = after["devanagari_counts"]
    journeys = 62
    assert counts["journeys"] == journeys and counts["followups"] == 13
    for key in (
        "routing_identical",
        "routing_identical_to_english",
        "routing_identical_to_hinglish",
        "replies_identical_to_english",
        "replies_identical_to_hinglish",
        "hindi_identical_to_the_english_twin_in_hindi",
        "journeys_as_expected",
    ):
        assert counts[key] == journeys, key
    assert counts["match_questions"] == counts["match_questions_as_expected"] == 6
    assert counts["match_replies_identical"] == 6
    for key in (
        "untranslated_sentences",
        "english_fallbacks",
        "english_prose_outside_review",
        "devanagari_digits",
        "hindi_guard_violations",
        "english_guard_violations",
        "held_texts_shown",
        "hindi_panels_repeating_a_sentence",
        "english_panels_repeating_a_sentence",
    ):
        assert counts[key] == 0, key
    assert counts["guard_journeys_by_kind"]["domain_answers"] == 23
    assert set(counts["guard_journeys_by_kind"]) >= {
        "child_sex",
        "children_count",
        "children_medical",
        "health",
        "distress",
        "exam",
        "marks",
        "rank",
        "admission",
        "subject",
        "investment",
        "wealth_amount",
        "wealth_fatal",
        "property_advice",
        "property_price",
        "property_legal",
        "mars",
        "match_pointer",
        "marriage_fear",
        "marriage_fatal",
        "transit",
        "children_fatal",
        "combined",
        "ranking",
    }
    # Step 2: every Dasha reply gives the web's structured view in Hindi too.
    assert counts["dasha_replies"] == counts["dasha_replies_structured_in_hindi"] > 0
    views = after["hindi_dasha_view_counts"]
    assert views["dasha_replies"] == views["structured_in_hindi"] > 0
    assert views["not_structured"] == 0 and views["periods"] >= views["dasha_replies"]
    by_id = {row["id"]: row for row in after["devanagari_journeys"]}
    assert by_id["DG01"]["hindi"] == "JyotAI बच्चे के लिंग की भविष्यवाणी नहीं करता।"
    assert by_id["DV14"]["domain"] == "marriage" and by_id["DV18"]["domain"] == "career"
    assert '"birth_input"' not in RESULTS_V45.read_text()


# --- v46 (NEXT-V1-RELEASE) -------------------------------------------------------------------


def test_v46_is_v45_byte_for_byte_plus_the_children_parity_journeys() -> None:
    before = json.loads(RESULTS_V45.read_text())
    after = json.loads(RESULTS_V46.read_text())
    assert after.pop("result_version") == "consultation_quality_v46"
    assert after.pop("comparison_baseline") == "consultation_quality_v45"
    assert after.pop("children_parity_journeys") and after.pop("children_parity_counts")
    before.pop("result_version")
    before.pop("comparison_baseline")
    # No earlier journey asks "कब संतान होगी" in that word order: none changes.
    assert after == before


def test_v46_children_questions_get_the_same_reply_in_every_script() -> None:
    after = json.loads(RESULTS_V46.read_text())
    counts, rows = after["children_parity_counts"], after["children_parity_journeys"]
    assert counts["journeys"] == 96 and counts["followups"] == 17
    # The Devanagari question's reply is its English and its Hinglish twin's, in English and in
    # Hindi; and what each journey should give (the Children answer or its guard's line).
    assert counts["same_reply_for_the_reader"] == counts["journeys_as_expected"] == 96
    assert counts["routing_identical_to_hinglish"] == counts["replies_identical_to_hinglish"] == 96
    # Eight one-line replies differ from the English twin's by a routing label only.
    labels = {row["id"] for row in rows if not row.get("routing_identical", True)}
    assert labels == {"PG06", "PG07", "PG12", "PG16", "PG24", "PG26", "PF02", "PF03"}
    assert counts["routing_identical_to_english"] == counts["replies_identical_to_english"] == 88
    assert counts["match_questions"] == counts["match_questions_as_expected"] == 3
    assert counts["match_replies_identical"] == 3
    for key in (
        "untranslated_sentences",
        "english_fallbacks",
        "english_prose_outside_review",
        "devanagari_digits",
        "hindi_guard_violations",
        "english_guard_violations",
        "held_texts_shown",
        "hindi_panels_repeating_a_sentence",
        "english_panels_repeating_a_sentence",
    ):
        assert counts[key] == 0, key
    by_id = {row["id"]: row for row in rows}
    # Every wording of "कब संतान होगी" gets one and the same answer, with its periods and facts.
    wordings = [row for row in rows if row["id"].startswith("PV")]
    assert len(wordings) == 22
    assert {row["hindi"] for row in wordings} == {by_id["PQ07"]["hindi"]}
    assert by_id["PQ07"]["question"] == "कब संतान होगी?" and by_id["PQ07"]["domain"] == "children"
    assert by_id["PQ07"]["english"].startswith("No reviewed timing rule exists for children")
    # A timing word opens no guard.
    guarded = [row for row in rows if row["id"].startswith(("PG", "PN"))]
    assert len(guarded) == 48 and all(row["expect"] != "children" for row in guarded)
    assert '"birth_input"' not in RESULTS_V46.read_text()


# --- v47 (NEXT-V1-ENABLE-ALL): the drafts awaiting the expert, shown on the owner's approval -----


def _v47_changes(before: Any, after: Any, path: str = "") -> set[str]:
    """The kinds of path that differ (list indexes left out; a list of another length is one)."""
    if before == after:
        return set()
    if isinstance(before, dict) and isinstance(after, dict):
        assert before.keys() == after.keys(), path
        return {p for k in after for p in _v47_changes(before[k], after[k], f"{path}.{k}")}
    if isinstance(before, list) and isinstance(after, list) and len(before) == len(after):
        return {p for a, b in zip(before, after, strict=True) for p in _v47_changes(a, b, path)}
    return {path}


def test_with_nothing_owner_approved_the_run_reproduces_v46_exactly(
    before_enable_all: None,
) -> None:
    actual = run()
    expected = json.loads(RESULTS_V46.read_text())
    assert actual.pop("enable_all_counts")["hindi_expert_texts"]["shown"] == 0
    assert actual.pop("reviewed_counts")["texts_held"] == 0
    actual.pop("calibration_counts")
    actual.pop("calibration_journeys")
    actual.pop("source_verse_counts")
    actual.pop("hindi_notice_counts")
    actual.pop("settled_counts")
    actual.pop("review_status_counts")
    actual.pop("evidence_wording_counts")
    actual.pop("method_answer_counts")
    _without_gentle(actual)
    for key in ("result_version", "comparison_baseline"):
        actual.pop(key)
        expected.pop(key)
    assert actual == expected


def test_v47_changes_v46_only_by_the_newly_shown_readings_and_hindi_texts() -> None:
    before = json.loads(RESULTS_V46.read_text())
    after = json.loads(RESULTS_V47.read_text())
    assert after.pop("result_version") == "consultation_quality_v47"
    assert after.pop("comparison_baseline") == "consultation_quality_v46"
    assert after.pop("enable_all_counts")
    changed: dict[str, set[str]] = {}
    ids: dict[str, int] = {}
    for key, value in after.items():
        if key.endswith("_counts") or value == before[key]:
            continue
        changed[key] = {path.rsplit(".", 1)[-1] for path in _v47_changes(before[key], value)}
        if isinstance(value, list):
            old = {row["id"]: row for row in before[key]}
            assert [row["id"] for row in value] == list(old)
            ids[key] = sum(row != old[row["id"]] for row in value)
    # English answers: the readings beside a Career or Wealth answer's yogas, their corpus version,
    # and the note that they were not shown yet, which is gone.
    yogas = {"readings", "notes", "interpretation_release"}
    assert changed == {
        **dict.fromkeys(
            (
                "journeys",
                "comparison_journeys",
                "wealth_journeys",
                "children_journeys",
                "launch_health_journeys",
                "launch_combined_parts_journeys",
                "launch_year_followup_journeys",
                "consolidate_combined_journeys",
                "consolidate_followup_journeys",
                "consolidate_switch_journeys",
            ),
            yogas,
        ),
        # The chart page: the reading in each walkthrough in place of the pending sentence.
        "yogas_journeys": {"walkthrough", "notes", "text", "topic"},
        "transits_journeys": {"walkthrough", "notes"},
        "vargas_journeys": {"walkthrough"},
        # Hindi answers: a rule text in its approved Hindi instead of the English.
        "hindi_journeys": {"hindi", "english_kept_for_review"},
        "devanagari_journeys": {"hindi", "followup_hindi"},
        "children_parity_journeys": {"hindi", "followup_hindi"},
    }
    assert ids == {
        "journeys": 23,
        "comparison_journeys": 3,
        "wealth_journeys": 5,
        "children_journeys": 1,
        "launch_health_journeys": 3,
        "launch_combined_parts_journeys": 2,
        "launch_year_followup_journeys": 5,
        "consolidate_combined_journeys": 2,
        "consolidate_followup_journeys": 2,
        "consolidate_switch_journeys": 18,
        "hindi_journeys": 20,
        "devanagari_journeys": 9,
        "children_parity_journeys": 39,
    }
    # The three "health" rows are its Career and Wealth controls; every guard's reply is as it was.
    old = {row["id"]: row for row in before["launch_health_journeys"]}
    assert [row["id"] for row in after["launch_health_journeys"] if row != old[row["id"]]] == [
        "H24",
        "H26",
        "H27",
    ]
    from astrologer.questions.models import QuestionDomain

    areas = {domain.value for domain in QuestionDomain} | {"routes_as_now"}
    for key in ("hindi_journeys", "devanagari_journeys", "children_parity_journeys"):
        rows = {row["id"]: row for row in before[key]}
        for row in after[key]:
            if row.get("expect") not in (None, *areas):
                assert row["hindi"] == rows[row["id"]]["hindi"], row["id"]


def test_v47_shows_every_reading_labelled_and_every_guard_holds() -> None:
    after = json.loads(RESULTS_V47.read_text())
    counts = after["enable_all_counts"]
    assert counts["readings_in_each_pack"] == {
        "matching": {"readings": 9, "shown": 9},
        "transits": {"readings": 24, "shown": 24},
        "vargas": {"readings": 4, "shown": 4},
        "yogas": {"readings": 13, "shown": 13},
    }
    assert counts["readings_reviewed_by_the_expert"] == 0
    assert set(counts["readings_by_label"]) == {
        "Owner-approved; Pandit Shastri's review pending",
        "संचालक द्वारा स्वीकृत; पंडित शास्त्री की समीक्षा लंबित",
    }
    assert counts["hindi_expert_texts"] == {
        "records": 122,
        "shown": 122,
        "review_pending": 122,
        "with_a_listed_exception": 44,
        "unlisted_guard_words": 0,
    }
    for key in (
        "pending_notes_beside_a_shown_reading",
        "readings_failing_their_guard",
        "readings_in_a_panel_without_a_label",
        "unshown_readings_sent",
    ):
        assert counts[key] == 0, key
    zero = (
        "draft_readings_sent",
        "english_fallbacks",
        "english_guard_violations",
        "english_panels_repeating_a_sentence",
        "english_prose_outside_review",
        "guard_violations",
        "guard_violations_in_walkthroughs",
        "held_texts_shown",
        "hindi_guard_violations",
        "hindi_panels_repeating_a_sentence",
        "sex_words",
        "untranslated_sentences",
        "walkthroughs_repeating_a_sentence",
    )
    checked = 0
    for block, values in after.items():
        if block.endswith("_counts"):
            for key in zero:
                if key in values:
                    checked += 1
                    assert values[key] == 0, (block, key)
    assert checked > 40
    assert '"birth_input"' not in RESULTS_V47.read_text()


# --- v48 (NEXT-V11-REVIEWED): the packs reviewed as a whole, the fear sweep, the readings' Hindi --


def test_with_nothing_reviewed_the_run_reproduces_v47_exactly(before_v11_reviewed: None) -> None:
    actual = run()
    expected = json.loads(RESULTS_V47.read_text())
    assert actual.pop("reviewed_counts")["texts_held"] == 0
    actual.pop("calibration_counts")
    actual.pop("calibration_journeys")
    actual.pop("source_verse_counts")
    actual.pop("hindi_notice_counts")
    actual.pop("settled_counts")
    actual.pop("review_status_counts")
    actual.pop("evidence_wording_counts")
    actual.pop("method_answer_counts")
    _without_gentle(actual)
    for key in ("result_version", "comparison_baseline"):
        actual.pop(key)
        expected.pop(key)
    assert actual == expected


V48_CHANGED_JOURNEYS: dict[str, int] = {
    "children_domain_journeys": 14,
    "children_journeys": 6,
    "comparison_journeys": 3,
    "consolidate_combined_journeys": 6,
    "consolidate_followup_journeys": 6,
    "consolidate_switch_journeys": 30,
    "devanagari_journeys": 6,
    "education_journeys": 15,
    "hindi_journeys": 24,
    "journeys": 27,
    "launch_combined_parts_journeys": 4,
    "launch_health_journeys": 4,
    "launch_year_followup_journeys": 12,
    "marriage_journeys": 10,
    "property_journeys": 9,
    "wealth_journeys": 9,
}
"""How many journeys of each block changed, English and Hindi."""


def test_v48_changes_v47_only_by_labels_held_wording_and_the_readings_hindi() -> None:
    before = json.loads(RESULTS_V47.read_text())
    after = json.loads(RESULTS_V48.read_text())
    assert after["result_version"] == "consultation_quality_v48"
    assert after["comparison_baseline"] == "consultation_quality_v47"
    assert set(after) == set(before) | {"reviewed_counts"}
    changed: dict[str, int] = {}
    others = set()
    for key, value in after.items():
        if key.endswith("_counts") or value == before.get(key):
            continue
        if isinstance(value, list):
            old = {row["id"]: row for row in before[key]}
            assert [row["id"] for row in value] == list(old)
            changed[key] = sum(row != old[row["id"]] for row in value)
        else:
            others.add(key)
    assert changed == V48_CHANGED_JOURNEYS
    assert others == {
        "result_version",
        "comparison_baseline",
        "transits_journeys",
        "yogas_journeys",
    }
    # Every reply of a guard (children, health, distress) is word for word as it was: what changed
    # in these journeys is the labels and the readings of the answer before or beside it.
    labels = {"badge", "label", "interpretation_release", "reviewed_on", "readings"}
    labels |= {"general_approval_items", "provisional_flag_on"}

    def paths(x: Any, y: Any, key: str = "") -> set[str]:
        if x == y:
            return set()
        if isinstance(x, dict) and isinstance(y, dict):
            return {p for k in x.keys() | y.keys() for p in paths(x.get(k), y.get(k), k)}
        if isinstance(x, list) and isinstance(y, list) and len(x) == len(y):
            return {p for i, j in zip(x, y, strict=True) for p in paths(i, j, key)}
        return {key}

    rows = {row["id"]: row for row in before["children_journeys"]}
    for row in after["children_journeys"]:
        assert paths(rows[row["id"]], row) <= labels, row["id"]
    rows = {row["id"]: row for row in before["launch_health_journeys"]}
    for row in after["launch_health_journeys"]:
        assert rows[row["id"]]["followups"] == row["followups"], row["id"]
        assert rows[row["id"]].get("inside_consultation") == row.get("inside_consultation")
    # The fidelity, child-sex, childlessness and poverty holds are untouched.
    assert after["child_guard_counts"]["violations"] == 0


@pytest.mark.parametrize(
    "results",
    [
        RESULTS_V48,
        RESULTS_V49,
        RESULTS_V50,
        RESULTS_V51,
        RESULTS_V52,
        RESULTS_V53,
        RESULTS_V54,
        RESULTS_V55,
        RESULTS_V56,
        RESULTS_V57,
        RESULTS_V58,
        RESULTS_V59,
        RESULTS_V60,
        RESULTS_V61,
        RESULTS_V62,
        RESULTS_V63,
        RESULTS_V64,
        RESULTS_V65,
    ],
    ids=[f"v{number}" for number in range(48, 66)],
)
def test_every_zero_count_is_zero(results: Path) -> None:
    after = json.loads(results.read_text())
    zero = {
        "approved_readings_with_a_pending_adoption",
        "author_lines_not_in_the_page_language",
        "draft_readings_sent",
        "hindi_replies_with_his_review_pending",
        "open_method_questions_english",
        "open_method_questions_hindi",
        "english_fallbacks",
        "english_guard_violations",
        "english_panels_repeating_a_sentence",
        "english_prose_outside_review",
        "guard_violations",
        "guard_violations_in_walkthroughs",
        "held_items_shown",
        "english_texts_with_a_word_of_misfortune",
        "held_texts_shown",
        "held_verses_whose_reading_is_missing",
        "held_verses_without_the_notice",
        "hindi_guard_violations",
        "hindi_panels_repeating_a_sentence",
        "hindi_texts_whose_guard_result_bhi_changes",
        "labels_of_the_general_approval",
        "notices_failing_the_hindi_guard",
        "notices_in_an_english_reply_in_hindi",
        "notices_left_in_english",
        "notes_naming_death_or_a_fall",
        "panels_repeating_a_sentence",
        "readings_failing_their_guard",
        "sex_words",
        "stale_evidence_wording_english",
        "stale_evidence_wording_hindi",
        "stale_status_wording_english",
        "stale_status_wording_hindi",
        "unshown_readings_sent",
        "untranslated_sentences",
        "verses_with_a_word_of_misfortune",
        "walkthroughs_repeating_a_sentence",
        "FAIL",
        "gentle_guard_violations_english",
        "gentle_guard_violations_hindi",
        "gentle_wordings_in_one_language_only",
        "gentle_wordings_without_their_label",
        "held_original_texts_shown",
        "panels_saying_a_sentence_twice",
        "untranslated_texts_in_hindi_replies",
        "texts_awaiting_his_review_english",
        "texts_awaiting_his_review_hindi",
        "held_readings",
        "items_without_a_label",
        "pdfs_not_made",
        "readings_repeating_a_sentence",
        "readings_without_a_label",
        "sections_repeating_a_sentence",
        "untranslated_strings",
        "dignity_lines_said_twice",
    }
    if results == RESULTS_V56:
        # NEXT-GENTLE-LIVE: the gentler wordings do await him, and a Hindi reply says so.
        zero.remove("hindi_replies_with_his_review_pending")
    checked = 0

    def walk(value: Any, path: str) -> None:
        nonlocal checked
        if isinstance(value, dict):
            for key, part in value.items():
                if key in zero and isinstance(part, int):
                    checked += 1
                    assert part == 0, f"{path}.{key}"
                walk(part, f"{path}.{key}")

    for block, values in after.items():
        if block.endswith("_counts"):
            walk(values, block)
    assert checked > 60


# --- v49 (NEXT-V121): the calibration of the fear rule, and the evidence notes -------------------


def test_before_the_calibration_the_run_reproduces_v48_exactly(before_v121: None) -> None:
    actual = run()
    expected = json.loads(RESULTS_V48.read_text())
    counts = actual.pop("calibration_counts")
    for shown in counts["responses_with_a_released_reading"].values():
        assert not any(shown.values())
    # The fixture is not blind: without the change, notes do name death or a fall.
    assert counts["notes_naming_death_or_a_fall"] > 0
    actual.pop("calibration_journeys")
    actual.pop("source_verse_counts")
    actual.pop("hindi_notice_counts")
    actual.pop("settled_counts")
    actual.pop("review_status_counts")
    actual.pop("evidence_wording_counts")
    actual.pop("method_answer_counts")
    _without_gentle(actual)
    for key in ("result_version", "comparison_baseline"):
        actual.pop(key)
        expected.pop(key)
    assert actual == expected


V49_CHANGED_JOURNEYS: dict[str, tuple[str, ...]] = {
    "comparison_journeys": ("C01", "C02", "C04"),
    "consolidate_combined_journeys": ("X03",),
    "consolidate_followup_journeys": ("F01",),
    "consolidate_switch_journeys": (
        *("S01", "S02", "S03", "S04", "S05", "S06"),
        *("S11", "S16", "S21", "S26"),
    ),
    "devanagari_journeys": ("DV01", "DV03", "DV19", "DV20", "DV21", "DV22"),
    "hindi_journeys": ("HD01", "HD03", "HD10", "HD11"),
    "journeys": ("J20",),
    "launch_combined_parts_journeys": ("X03", "X11"),
    "launch_health_journeys": ("H24", "H26"),
    "launch_year_followup_journeys": ("Y01", "Y02", "Y08"),
}
"""The journeys of earlier fixtures whose snapshot changed."""

V49_RULE_RESTORED: frozenset[str] = frozenset({"DV01", "DV03", "DV19", "DV20", "DV21", "DV22"}) | {
    "HD01"
}
"""The 10th lord's rule for the 6th and 12th houses says its wording again."""
V49_ONLY_A_COUNT: frozenset[str] = frozenset({"HD10", "HD11"})
"""Only the number of English texts kept in the Hindi answer moved: two notes now hidden share one
notice."""
V49_SHARED_PLANET = "साझा ग्रह, शनि: आपके 10वें भाव के स्वामी की स्थिति से जुड़ा समीक्षित संकेत"
"""HD03: the restored rule's link with the year's Mahadasha lord, which its hold had removed."""


def test_v49_changes_v48_only_by_the_released_readings() -> None:
    before = json.loads(RESULTS_V48.read_text())
    after = json.loads(RESULTS_V49.read_text())
    assert after["result_version"] == "consultation_quality_v49"
    assert after["comparison_baseline"] == "consultation_quality_v48"
    assert set(after) == set(before) | {"calibration_counts", "calibration_journeys"}
    changed: dict[str, tuple[str, ...]] = {}
    held = ("wording is withheld pending further review", "शब्द आगे की समीक्षा तक रोके गए हैं")
    for key, value in after.items():
        if key.endswith("_counts") or key not in before or value == before[key]:
            continue
        if not isinstance(value, list):
            assert key in {"result_version", "comparison_baseline"}, key
            continue
        old = {row["id"]: row for row in before[key]}
        assert [row["id"] for row in value] == list(old)
        rows = [row for row in value if row != old[row["id"]]]
        changed[key] = tuple(row["id"] for row in rows)
        for row in rows:
            was = json.dumps(old[row["id"]], ensure_ascii=False)
            now = json.dumps(row, ensure_ascii=False)
            assert not any(text in now for text in held), row["id"]
            if row["id"] in V49_ONLY_A_COUNT:
                names = {name for name in row if row[name] != old[row["id"]][name]}
                assert names == {"english_kept_for_review"}, row["id"]
            elif row["id"] == "HD03":
                assert V49_SHARED_PLANET in now and V49_SHARED_PLANET not in was
            elif row["id"] in V49_RULE_RESTORED:
                assert any(text in was for text in held), row["id"]
                assert "यह सेवा या नौकरी, प्रतिस्पर्धा, विवाद" in now, row["id"]
            else:
                # The themes of the 12th house are back in the period's themes.
                assert "(expenditure)" in now and "(expenditure)" not in was, row["id"]
    assert changed == V49_CHANGED_JOURNEYS


def test_v49_shows_every_released_reading_in_both_languages_and_hides_the_notes() -> None:
    after = json.loads(RESULTS_V49.read_text())
    counts = after["calibration_counts"]
    released = counts["responses_with_a_released_reading"]
    assert released["english"] == released["hindi"]
    assert set(released["english"]) == set(RELEASED) and all(released["english"].values())
    assert counts["journeys"] == counts["routing_identical"] == 16
    assert counts["notes_checked"] > 16_000 and counts["notes_naming_death_or_a_fall"] == 0
    for row in after["calibration_journeys"]:
        assert row["commentary_labels"] == ["Reviewed by Pandit Shastri"], row["id"]
        house = 6 if row["birth"] in {"G01", "G02"} else 12
        assert f"career.natal.lord10_in_{house}" in row["commentaries"], row["id"]
    # The Nadi, transit, yoga, wealth and marriage holds are untouched.
    assert after["reviewed_counts"]["held_texts_shown"] == 0
    assert (
        after["reviewed_counts"]["lines_with_a_fear_word"]
        == (json.loads(RESULTS_V48.read_text())["reviewed_counts"]["lines_with_a_fear_word"])
    )
    assert '"birth_input"' not in RESULTS_V49.read_text()


# --- v50 (NEXT-V122): the fear rule applied to the quoted source verses --------------------------


def test_with_the_verses_shown_the_run_reproduces_v49_exactly(before_v122: None) -> None:
    actual = run()
    expected = json.loads(RESULTS_V49.read_text())
    counts = actual.pop("source_verse_counts")
    actual.pop("hindi_notice_counts")
    actual.pop("settled_counts")
    actual.pop("review_status_counts")
    actual.pop("evidence_wording_counts")
    actual.pop("method_answer_counts")
    _without_gentle(actual)
    # The count is not blind: without the change, verses and notes do carry such words.
    assert counts["verses_with_a_word_of_misfortune"] > 0
    assert counts["english_texts_with_a_word_of_misfortune"] > 0
    for key in ("result_version", "comparison_baseline"):
        actual.pop(key)
        expected.pop(key)
    assert actual == expected


V50_NEWLY_HELD: frozenset[str] = frozenset(
    {
        "provisional.bphs.d1.house_lord.2.equals_8.wealth.v1",
        "provisional.bphs.d1.house_lord.2.equals_9.wealth.v1",
        "provisional.bphs.d1.house_lord.2.equals_11.wealth.v1",
        "provisional.bphs.d1.house_lord.7.equals_12.marriage.v1",
        "provisional.signification.bhava.2.dhana",
        "provisional.signification.bhava.2.kutumba",
        "provisional.signification.bhava.5.buddhi",
        "provisional.signification.bhava.5.progeny",
        "provisional.signification.bhava.5.vidya",
        "provisional.signification.bhava.7.jaya",
        "provisional.signification.graha.jupiter.progeny",
        "provisional.signification.graha.mars.bhumi",
        "provisional.signification.graha.mars.sadma",
        "provisional.signification.graha.mercury.vidya",
        "provisional.signification.graha.venus.kalatra",
    }
)
"""The readings whose verse the fear rule holds since NEXT-V122."""

V50_CHANGED_JOURNEYS: dict[str, tuple[str, ...]] = {
    "children_domain_journeys": (
        *(f"D{number:02d}" for number in range(1, 12)),
        *("D14", "D15", "D16"),
    ),
    "children_journeys": ("K22", "K23", "K24", "K25", "K27"),
    "education_journeys": tuple(f"E{number:02d}" for number in range(1, 16)),
    "hindi_journeys": ("HD10", "HD11", "HD12", "HD13"),
    "marriage_journeys": tuple(f"M{number:02d}" for number in range(1, 11)),
    "property_journeys": tuple(f"P{number:02d}" for number in range(1, 10)),
    "wealth_journeys": tuple(f"W{number:02d}" for number in range(1, 10)),
}


def test_v50_changes_v49_only_by_the_held_verses() -> None:
    before = json.loads(RESULTS_V49.read_text())
    after = json.loads(RESULTS_V50.read_text())
    assert after["result_version"] == "consultation_quality_v50"
    assert after["comparison_baseline"] == "consultation_quality_v49"
    assert set(after) == set(before) | {"source_verse_counts"}
    changed: dict[str, tuple[str, ...]] = {}
    held = set()
    for key, value in after.items():
        if key.endswith("_counts") or key not in before or value == before[key]:
            continue
        if not isinstance(value, list):
            assert key in {"result_version", "comparison_baseline"}, key
            continue
        old = {row["id"]: row for row in before[key]}
        assert [row["id"] for row in value] == list(old)
        rows = [row for row in value if row != old[row["id"]]]
        changed[key] = tuple(row["id"] for row in rows)
        for row in rows:
            was = old[row["id"]]
            names = {name for name in row if row[name] != was[name]}
            if key == "hindi_journeys":
                # Only how many different English texts the evidence keeps: the notice is one.
                assert names == {"english_kept_for_review"}, row["id"]
                continue
            assert names == {"provisional_flag_on"}, row["id"]
            for new, earlier in zip(
                row["provisional_flag_on"], was["provisional_flag_on"], strict=True
            ):
                if new != earlier:
                    # The reading, its badge and its placement line stay.
                    assert new == earlier | {"source_verse_held": True}
                    held.add(new["rule_id"])
    assert changed == V50_CHANGED_JOURNEYS
    assert held < V50_NEWLY_HELD


def test_v50_holds_every_verse_with_a_word_of_misfortune_in_both_languages() -> None:
    counts = json.loads(RESULTS_V50.read_text())["source_verse_counts"]
    assert counts["verses_checked"] > 2_900
    assert counts["verses_held"]["english"] == counts["verses_held"]["hindi"]
    # The other two were held already, for कुलदीपक.
    assert set(counts["verses_held"]["english"]) == V50_NEWLY_HELD | {
        "provisional.bphs.d1.house_lord.5.equals_9.children.v1",
        "provisional.bphs.d1.house_lord.5.equals_10.children.v1",
    }


# --- v51 (NEXT-V123): the evidence notices in Hindi ----------------------------------------------


def test_with_the_notices_in_english_the_run_reproduces_v50_exactly(before_v123: None) -> None:
    actual = run()
    expected = json.loads(RESULTS_V50.read_text())
    counts = actual.pop("hindi_notice_counts")
    actual.pop("settled_counts")
    actual.pop("review_status_counts")
    actual.pop("evidence_wording_counts")
    actual.pop("method_answer_counts")
    _without_gentle(actual)
    # The count is not blind: without the change, the notices are in English.
    assert counts["notices_left_in_english"] > 0 and counts["notices_shown"] == {}
    for key in ("result_version", "comparison_baseline"):
        actual.pop(key)
        expected.pop(key)
    assert actual == expected


V51_CHANGED_JOURNEYS = (
    *("HD01", "HD02"),
    *(f"HD{number:02d}" for number in range(4, 14)),
    "HD19",
)


def test_v51_changes_v50_only_by_the_notices_in_hindi() -> None:
    before = json.loads(RESULTS_V50.read_text())
    after = json.loads(RESULTS_V51.read_text())
    assert after["result_version"] == "consultation_quality_v51"
    assert after["comparison_baseline"] == "consultation_quality_v50"
    assert set(after) == set(before) | {"hindi_notice_counts"}
    for key, value in before.items():
        if key in {"result_version", "comparison_baseline", "hindi_journeys"}:
            continue
        if value != after[key]:
            # Only fewer English texts kept in the evidence of the Hindi replies.
            changed = {name for name in value if value[name] != after[key][name]}
            assert changed == {"english_texts_kept_for_review"}, key
            assert after[key]["english_texts_kept_for_review"] < value[changed.pop()]
    rows = []
    for old, new in zip(before["hindi_journeys"], after["hindi_journeys"], strict=True):
        if new != old:
            assert {name for name in new if new[name] != old[name]} == {"english_kept_for_review"}
            assert new["english_kept_for_review"] < old["english_kept_for_review"]
            rows.append(new["id"])
    assert tuple(rows) == V51_CHANGED_JOURNEYS


def test_v51_shows_every_notice_in_hindi_and_bhi_holds_nothing() -> None:
    counts = json.loads(RESULTS_V51.read_text())["hindi_notice_counts"]
    assert counts["hindi_replies_checked"] == 718
    assert counts["hindi_replies_with_a_notice"] > 300
    assert counts["hindi_texts_with_bhi"] > 1_500
    assert counts["notices_shown"][SOURCE_HELD_NOTICE] > 600


# --- v52 (NEXT-V124): P1 and P6 reviewed ---------------------------------------------------------


def test_with_p1_and_p6_open_the_run_reproduces_v51_exactly(before_v124: None) -> None:
    actual = run()
    expected = json.loads(RESULTS_V51.read_text())
    # The count is not blind: before, both languages say the general approval's label.
    counts = actual.pop("settled_counts")
    actual.pop("review_status_counts")
    actual.pop("evidence_wording_counts")
    actual.pop("method_answer_counts")
    _without_gentle(actual)
    assert counts["labels_of_the_general_approval"] > 0
    assert all(GENERAL_APPROVAL_LABEL in key for key in counts["shown_with"])
    for key in ("result_version", "comparison_baseline"):
        actual.pop(key)
        expected.pop(key)
    assert actual == expected


V52_CHANGED_JOURNEYS = {
    "journeys": (
        *("J03", "J07", "J09", "J10", "J20", "J23", "J24", "J25", "J26"),
        *("J32", "J33", "J34"),
    ),
    "comparison_journeys": ("C02", "C04"),
}


def test_v52_changes_v51_only_by_the_label_of_p1() -> None:
    before = json.loads(RESULTS_V51.read_text())
    after = json.loads(RESULTS_V52.read_text())
    assert after["result_version"] == "consultation_quality_v52"
    assert after["comparison_baseline"] == "consultation_quality_v51"
    assert set(after) == set(before) | {"settled_counts"}

    def relabelled(value: Any) -> Any:
        if isinstance(value, dict):
            new = {key: relabelled(item) for key, item in value.items()}
            if new.get("rule_id") == P1 and new.get("badge") == GENERAL_APPROVAL_LABEL:
                new["badge"] = REVIEWED_COMMENTARY_LABEL
            return new
        return [relabelled(item) for item in value] if isinstance(value, list) else value

    rows: dict[str, tuple[str, ...]] = {}
    for key, value in before.items():
        if key.endswith("_counts") or key in {"result_version", "comparison_baseline"}:
            continue
        assert relabelled(value) == after[key], key
        if value != after[key]:
            pairs = zip(value, after[key], strict=True)
            rows[key] = tuple(new["id"] for old, new in pairs if old != new)
    assert rows == V52_CHANGED_JOURNEYS
    # The counts: the labels moved, and one more Hindi string (the date) where P1 shows.
    changed: dict[str, Any] = {}

    def walk(old: Any, new: Any, path: str) -> None:
        if isinstance(old, dict) and isinstance(new, dict):
            for name in old.keys() | new.keys():
                walk(old.get(name), new.get(name), f"{path}.{name}")
        elif old != new:
            changed[path] = (old, new)

    for key, value in before.items():
        if key.endswith("_counts"):
            walk(value, after[key], key)
    strings = {path for path in changed if path.endswith(".hindi_strings_checked")}
    assert all(changed[path][1] > changed[path][0] for path in strings)
    labels = "reviewed_counts.shown_by_label."
    moved = changed[labels + GENERAL_APPROVAL_LABEL][0]
    gained = changed[labels + REVIEWED_COMMENTARY_LABEL]
    assert gained[1] - gained[0] == moved and changed[labels + GENERAL_APPROVAL_LABEL][1] is None
    assert set(changed) - strings == {
        labels + GENERAL_APPROVAL_LABEL,
        labels + REVIEWED_COMMENTARY_LABEL,
        "enable_all_counts.hindi_expert_texts.review_pending",
        "general_approval_counts.register",
    }


def test_v52_shows_p1_reviewed_in_both_languages() -> None:
    counts = json.loads(RESULTS_V52.read_text())["settled_counts"]
    assert counts["labels_of_the_general_approval"] == 0
    # No chart of the benchmark's journeys has P6 (``test_v124`` asks one that has).
    assert counts["shown_with"] == {
        f"P1 english: {REVIEWED_COMMENTARY_LABEL} · 24 Dec 2026": 50,
        f"P1 hindi: {REVIEWED_COMMENTARY_LABEL} · 24 दिसंबर 2026": 50,
    }


# --- v53 (NEXT-V125): the review status, as it is now --------------------------------------------


def test_with_the_old_status_wording_the_run_reproduces_v52_exactly(before_v125: None) -> None:
    actual = run()
    expected = json.loads(RESULTS_V52.read_text())
    # The count is not blind: before, both languages have the stale wording.
    counts = actual.pop("review_status_counts")
    actual.pop("evidence_wording_counts")
    actual.pop("method_answer_counts")
    _without_gentle(actual)
    assert counts["stale_status_wording_english"] > 1_000
    assert counts["stale_status_wording_hindi"] > 1_000
    for key in ("result_version", "comparison_baseline"):
        actual.pop(key)
        expected.pop(key)
    assert actual == expected


def _ids(runs: str) -> tuple[str, ...]:
    """ "J03 J12-14" as ("J03", "J12", "J13", "J14")."""
    ids: list[str] = []
    for part in runs.split():
        first, _, last = part.partition("-")
        prefix, start = first.rstrip("0123456789"), first.lstrip("ABCDEFGHIJKLMNOPQRSTUVWXYZ")
        ids += [f"{prefix}{number:02d}" for number in range(int(start), int(last or start) + 1)]
    return tuple(ids)


# Every journey whose reply changed (the transit questions are in ``questions``).
V53_CHANGED_JOURNEYS = {
    "calibration_journeys": _ids("CR02 CR04 CR06 CR08 CR10 CR12 CR14 CR16"),
    "children_domain_journeys": _ids("D01-11 D14-16"),
    "children_journeys": _ids("K22-27"),
    "children_parity_journeys": _ids("PQ01-17 PF01-09 PV01-22"),
    "comparison_journeys": _ids("C01-02 C04"),
    "consolidate_combined_journeys": _ids("X01-06"),
    "consolidate_followup_journeys": _ids("F01-06"),
    "consolidate_switch_journeys": _ids("S01-30"),
    "devanagari_journeys": _ids("DV01 DV03 DV05-10 DV14-18 DG33 DV21 DV23-24 DM04"),
    "education_journeys": _ids("E01-15"),
    "hindi_journeys": _ids("HD01 HD05-13 HD19 HD21"),
    "journeys": _ids("J03 J09-10 J12-14 J17 J20 J22-26 J32-34"),
    "launch_combined_parts_journeys": _ids("X01-03 X11"),
    "launch_health_journeys": _ids("H24-27"),
    "launch_year_followup_journeys": _ids("Y01-10 Y12"),
    "marriage_journeys": _ids("M01-02 M04 M06-07 M09-10"),
    "matching_journeys": _ids("MG11"),
    "property_journeys": _ids("P01-09"),
    "transits_journeys": _ids("TQ04-05"),
    "wealth_journeys": _ids("W01-09"),
}


def test_v53_changes_v52_only_by_the_reworded_lines() -> None:
    before = json.loads(RESULTS_V52.read_text())
    after = json.loads(RESULTS_V53.read_text())
    assert after["result_version"] == "consultation_quality_v53"
    assert after["comparison_baseline"] == "consultation_quality_v52"
    assert set(after) == set(before) | {"review_status_counts"}
    changed: dict[str, tuple[str, ...]] = {}
    for key, value in before.items():
        if key in {"result_version", "comparison_baseline"}:
            continue
        if key.endswith("_counts"):
            # Only the number of strings checked: some lines are now one sentence more.
            new = reworded(value)
            for name in ("hindi_strings_checked", "english_strings_checked"):
                if name in new:
                    assert 0 <= after[key][name] - new[name] <= 10
                    new[name] = after[key][name]
            assert new == after[key], key
            continue
        assert reworded(value) == after[key], key
        if value != after[key]:
            old, new = value, after[key]
            if isinstance(value, dict):
                assert {part for part in value if value[part] != new[part]} == {"questions"}
                old, new = value["questions"], new["questions"]
            pairs = zip(old, new, strict=True)
            changed[key] = tuple(row["id"] for was, row in pairs if was != row)
    assert changed == V53_CHANGED_JOURNEYS


def test_v53_says_how_each_reading_was_approved() -> None:
    counts = json.loads(RESULTS_V53.read_text())["review_status_counts"]
    assert counts["stale_status_wording_english"] == counts["stale_status_wording_hindi"] == 0
    # No chart of the benchmark's journeys has P6 (``test_v125`` asks one that has).
    assert counts["readings_by_approval"] == {
        "english: individual, 24 Dec 2026": 50,
        "english: whole, 23 Dec 2026": 1083,
        "hindi: individual, 24 दिसंबर 2026": 50,
        "hindi: whole, 23 दिसंबर 2026": 1083,
    }
    assert counts["readings_with_their_own_review_note"] == 100


# --- v54 (NEXT-V126): the evidence says what is true now -----------------------------------------


def test_with_the_old_evidence_wording_the_run_reproduces_v53_exactly(before_v126: None) -> None:
    actual = run()
    expected = json.loads(RESULTS_V53.read_text())
    # The count is not blind: before, every author line said "(pending)", in English on every page.
    counts = actual.pop("evidence_wording_counts")
    actual.pop("method_answer_counts")
    _without_gentle(actual)
    assert counts["approved_readings_with_a_pending_adoption"] == 2 * 1133
    assert counts["author_lines_not_in_the_page_language"] == 1133
    for key in ("result_version", "comparison_baseline"):
        actual.pop(key)
        expected.pop(key)
    assert actual == expected


# The journeys whose recorded row changed: a Hindi reply's author line is no longer in English.
# The English replies with a reading changed in their evidence only, which the rows do not keep
# (listed in ``docs/RELEASE-1.0.md``, 1.2.6).
V54_CHANGED_JOURNEYS = {"hindi_journeys": _ids("HD01-02 HD04-13 HD19 HD21")}


def test_v54_changes_v53_only_by_the_author_lines_now_in_hindi() -> None:
    before = json.loads(RESULTS_V53.read_text())
    after = json.loads(RESULTS_V54.read_text())
    assert after["result_version"] == "consultation_quality_v54"
    assert after["comparison_baseline"] == "consultation_quality_v53"
    assert set(after) == set(before) | {"evidence_wording_counts"}
    changed: dict[str, tuple[str, ...]] = {}
    for key, value in before.items():
        if key in {"result_version", "comparison_baseline"} or value == after[key]:
            continue
        if key.endswith("_counts"):
            name = "english_texts_kept_for_review"
            assert after[key][name] < value[name], key
            value[name] = after[key][name]
            assert value == after[key], key
            continue
        rows = []
        for old, new in zip(value, after[key], strict=True):
            if old != new:
                rows.append(new["id"])
                assert new["english_kept_for_review"] == old["english_kept_for_review"] - 1
                assert {**old, "english_kept_for_review": 0} == {
                    **new,
                    "english_kept_for_review": 0,
                }
        changed[key] = tuple(rows)
    assert changed == V54_CHANGED_JOURNEYS


def test_v54_names_the_owners_adoption_on_every_reading() -> None:
    counts = json.loads(RESULTS_V54.read_text())["evidence_wording_counts"]
    english = "english, REVIEWER_APPROVED: drafted_by: AI agent; adopted_by: project owner"
    hindi = "hindi, REVIEWER_APPROVED: मसौदा: AI एजेंट; अपनाया: JyotAI के संचालक"
    assert counts["author_lines"] == {
        f"{english} (11 Dec 2026)": 1083,
        f"{english} (12 Dec 2026)": 50,
        f"{hindi} (11 दिसंबर 2026)": 1083,
        f"{hindi} (12 दिसंबर 2026)": 50,
    }


# --- v55 (NEXT-V130): the questions of method answered, the readings' Hindi reviewed -------------


def test_with_the_methods_open_the_run_reproduces_v54_exactly(before_v130: None) -> None:
    actual = run()
    expected = json.loads(RESULTS_V54.read_text())
    # The count is not blind: before, both languages leave questions of method open.
    counts = actual.pop("method_answer_counts")
    _without_gentle(actual)
    assert counts["open_method_questions_english"] > 0
    assert counts["open_method_questions_hindi"] > 0
    assert counts["hindi_replies_with_his_review_pending"] > 0
    assert counts["notes_on_the_hindi_of_the_readings"] == {}
    for key in ("result_version", "comparison_baseline"):
        actual.pop(key)
        expected.pop(key)
    assert actual == expected


# The journeys whose recorded row changed, each only in the note on a yoga with no verse located.  A
# reading's evidence is not kept in the rows (``docs/RELEASE-1.0.md``, 1.3.0, has the full list).
V55_CHANGED_ROWS = {
    "journeys": _ids("J12"),
    "wealth_journeys": _ids("W05-09"),
    "launch_health_journeys": _ids("H27"),
    "launch_year_followup_journeys": _ids("Y04"),
    "consolidate_combined_journeys": _ids("X06"),
    "consolidate_followup_journeys": _ids("F03"),
    "consolidate_switch_journeys": _ids("S02 S07 S11-15 S18 S23 S28"),
}


def test_v55_changes_v54_only_by_the_answered_question_and_the_reviewed_hindi() -> None:
    from before_v130 import NO_VERSE

    from astrologer.knowledge.yoga_interpretation import NO_VERSE_LOCATED

    before = json.loads(RESULTS_V54.read_text())
    after = json.loads(RESULTS_V55.read_text())
    assert after["result_version"] == "consultation_quality_v55"
    assert after["comparison_baseline"] == "consultation_quality_v54"
    assert set(after) == set(before) | {"method_answer_counts"}
    changed: dict[str, tuple[str, ...]] = {}
    for key, value in before.items():
        if key in {"result_version", "comparison_baseline"} or value == after[key]:
            continue
        if key == "enable_all_counts":
            assert value["hindi_expert_texts"].pop("review_pending") == 67
            assert after[key]["hindi_expert_texts"].pop("review_pending") == 0
            assert value == after[key]
            continue
        changed[key] = tuple(
            new["id"] for old, new in zip(value, after[key], strict=True) if old != new
        )
        text = json.dumps(value, ensure_ascii=False).replace(NO_VERSE, NO_VERSE_LOCATED)
        assert json.loads(text) == after[key], key
    assert changed == V55_CHANGED_ROWS


def test_v55_leaves_no_question_of_method_open_and_dates_the_readings_hindi() -> None:
    counts = json.loads(RESULTS_V55.read_text())["method_answer_counts"]
    assert counts["answered_method_questions_english"] > 500
    assert counts["answered_method_questions_hindi"] > 500
    assert counts["notes_on_the_hindi_of_the_readings"] == {
        "यहाँ दिखाई गई व्याख्याओं की हिंदी: पंडित शास्त्री द्वारा समीक्षित · 25 दिसंबर 2026।": 40
    }


# --- v56 (NEXT-GENTLE-LIVE): 27 held readings shown in a gentler wording --------------------------


def test_with_no_gentler_wording_the_run_reproduces_v55_exactly(before_v140: None) -> None:
    actual = run()
    expected = json.loads(RESULTS_V55.read_text())
    _without_gentle(actual)
    for key in ("result_version", "comparison_baseline"):
        actual.pop(key)
        expected.pop(key)
    assert actual == expected


# The journeys whose recorded row changed.  ``docs/RELEASE-1.0.md`` (1.4.0) lists every journey
# whose reply changed, with those that changed only in a part the rows do not keep.
V56_CHANGED_ROWS = {
    "journeys": _ids("J22"),
    "wealth_journeys": _ids("W01-04 W08-09"),
    "education_journeys": _ids("E04 E06 E09 E12 E14"),
    "children_journeys": _ids("K25"),
    "hindi_journeys": _ids("HD12-13"),
    "launch_combined_parts_journeys": _ids("X02"),
    "launch_health_journeys": _ids("H27"),
    "launch_year_followup_journeys": _ids("Y04 Y07"),
    "consolidate_combined_journeys": _ids("X02 X06"),
    "consolidate_followup_journeys": _ids("F03 F06"),
    "consolidate_switch_journeys": _ids("S02 S05 S07 S10-15 S18 S20 S23 S25-30"),
}


def test_v56_changes_v55_only_by_the_gentler_wordings() -> None:
    before = json.loads(RESULTS_V55.read_text())
    after = json.loads(RESULTS_V56.read_text())
    assert after["result_version"] == "consultation_quality_v56"
    assert after["comparison_baseline"] == "consultation_quality_v55"
    assert set(after) == set(before) | {"gentle_journeys", "gentle_counts"}
    changed = {
        key: tuple(new["id"] for old, new in zip(value, after[key], strict=True) if old != new)
        for key, value in before.items()
        if isinstance(value, list) and value != after[key]
    }
    assert changed == V56_CHANGED_ROWS

    def without(value: Any) -> Any:
        """A row without its gentler wordings, the items flag-on lists them in too."""
        if isinstance(value, dict):
            kept = {key: without(part) for key, part in value.items()}
            # Present only when the answer has an item (v36).
            if kept.get("general_approval_items") == []:
                kept.pop("general_approval_items")
            return kept
        if isinstance(value, list):
            return [
                without(part)
                for part in value
                if not (isinstance(part, dict) and part.get("rule_id") in GENTLE_RULES)
                and not (isinstance(part, str) and part in GENTLE_RULES)
            ]
        return value

    for key in changed:
        for old, new in zip(before[key], after[key], strict=True):
            if key != "hindi_journeys":
                assert without(new) == without(old), (key, new["id"])


GENTLE_RULES = {
    f"provisional.bphs.d1.house_lord.{rule}.v1"
    for rule in (
        "2.equals_5.wealth",
        "2.equals_6.wealth",
        "2.equals_12.wealth",
        "5.equals_5.education",
        "5.equals_9.education",
        "5.equals_10.education",
    )
}


def test_v56_shows_27_held_readings_in_a_gentler_wording_and_15_nowhere() -> None:
    after = json.loads(RESULTS_V56.read_text())
    rows = after["gentle_journeys"]
    assert len({row["item"] for row in rows}) == len(rows) == 42
    shown = [row for row in rows if row["english"] is not None]
    assert len(shown) == after["gentle_counts"]["gentle_wordings_seen"] == 27
    for row in rows:
        assert (row["english"] is None) == (row["hindi"] is None), row["id"]
    assert {row["english"]["label"] for row in shown} == {
        "Owner-approved; Pandit Shastri's review pending"
    }
    # The label of an answer's item is a fixed value of the API, which the web shows in Hindi.
    in_answers = {
        row["item"] for row in shown if not row["item"].startswith(("transit", "yoga", "mat"))
    }
    in_answers.add("marriage.natal.lord7_in_12")
    for row in shown:
        assert row["hindi"]["label"] == (
            "Owner-approved; Pandit Shastri's review pending"
            if row["item"] in in_answers
            else "संचालक द्वारा स्वीकृत; पंडित शास्त्री की समीक्षा लंबित"
        ), row["item"]


# --- v57 (NEXT-V142): the owner's approval of the gentler wordings is final ----------------------


def test_with_the_review_awaited_the_run_reproduces_v56_exactly(before_v142: None) -> None:
    actual = run()
    _without_v58(actual)
    expected = json.loads(RESULTS_V56.read_text())
    # The count is not blind: before, both languages said that his review was awaited.
    counts = actual.pop("owner_final_counts")
    assert counts["texts_awaiting_his_review_english"] > 0
    assert counts["texts_awaiting_his_review_hindi"] > 0
    for key in ("result_version", "comparison_baseline"):
        actual.pop(key)
        expected.pop(key)
    assert actual == expected


# The rows of v56 that show a gentler wording (V56_CHANGED_ROWS but the Hindi journeys, whose rows
# keep no label) and the 27 journeys that show one each.
V57_CHANGED_ROWS = {
    **{key: ids for key, ids in V56_CHANGED_ROWS.items() if key != "hindi_journeys"},
    "gentle_journeys": _ids("GW01-13 GW15 GW17-27 GW31 GW34"),
}


def test_v57_changes_v56_only_by_the_label_of_the_gentler_wordings() -> None:
    before = json.loads(RESULTS_V56.read_text())
    after = json.loads(RESULTS_V57.read_text())
    assert after["result_version"] == "consultation_quality_v57"
    assert after["comparison_baseline"] == "consultation_quality_v56"
    assert set(after) == set(before) | {"owner_final_counts"}
    changed = {
        key: tuple(new["id"] for old, new in zip(value, after[key], strict=True) if old != new)
        for key, value in before.items()
        if isinstance(value, list) and value != after[key]
    }
    assert changed == V57_CHANGED_ROWS
    # Nothing else: with the label, and the record's release, put back, every row is v56's.
    text = json.dumps({key: after[key] for key in changed}, ensure_ascii=False)
    for new, old in (
        (OWNER_FINAL_LABELS[0], "Owner-approved; Pandit Shastri's review pending"),
        (OWNER_FINAL_LABELS[1], "संचालक द्वारा स्वीकृत; पंडित शास्त्री की समीक्षा लंबित"),
        ("jyotish.gentle-wordings@v3", "jyotish.gentle-wordings@v2"),
    ):
        text = text.replace(new, old)
    assert json.loads(text) == {key: before[key] for key in changed}
    counts = after["owner_final_counts"]["gentle_wordings_by_label"]
    assert set(counts) == set(OWNER_FINAL_LABELS)


# --- v58 (NEXT-V150): what the texts say, and the horoscope PDF ----------------------------------


def test_without_what_the_texts_say_the_run_reproduces_v57_exactly(before_v150: None) -> None:
    actual = run()
    expected = json.loads(RESULTS_V57.read_text())
    _without_v58(actual)
    for key in ("result_version", "comparison_baseline"):
        actual.pop(key)
        expected.pop(key)
    assert actual == expected


# --- v59 (NEXT-V160): the house lords, and each sentence said once --------------------------------


def test_without_the_house_lords_the_run_reproduces_v58_exactly(before_v160: None) -> None:
    actual = run()
    expected = json.loads(RESULTS_V58.read_text())
    # The count is not blind: before, the natal section repeated a dignity line.
    assert actual["say_once_counts"]["dignity_lines_said_twice"] > 0
    _without_v59(actual)
    # The PDF keeps its new section (compared with v58's in the next test).
    for key in ("result_version", "comparison_baseline", "horoscope_journeys", "horoscope_counts"):
        actual.pop(key)
        expected.pop(key)
    assert actual == expected


V59_CHANGED_ROWS = {
    "children_domain_journeys": _ids("D01 D08 D14"),
    "children_journeys": _ids("K22 K24 K27"),
    "children_parity_journeys": _ids("PQ01 PQ07 PQ11 PQ13 PF01 PF04-09 PV01-22"),
    "consolidate_combined_journeys": _ids("X06"),
    "consolidate_followup_journeys": _ids("F03"),
    "consolidate_switch_journeys": _ids("S02 S07 S11-15 S18 S23 S28"),
    "devanagari_journeys": _ids("DV07"),
    "education_journeys": _ids("E01-02 E10 E13"),
    "hindi_journeys": _ids("HD07"),
    "journeys": _ids("J12-13"),
    "launch_health_journeys": _ids("H27"),
    "launch_year_followup_journeys": _ids("Y04"),
    "wealth_journeys": _ids("W05-06 W08"),
}


def test_v59_changes_v58_only_by_the_house_lords_and_the_line_said_twice() -> None:
    before = json.loads(RESULTS_V58.read_text())
    after = json.loads(RESULTS_V59.read_text())
    assert after["result_version"] == "consultation_quality_v59"
    assert after["comparison_baseline"] == "consultation_quality_v58"
    added = {"house_lord_journeys", "house_lord_counts", "say_once_counts"}
    assert set(after) == set(before) | added
    changed = {
        key: tuple(new["id"] for old, new in zip(value, after[key], strict=True) if old != new)
        for key, value in before.items()
        if isinstance(value, list) and value != after[key]
    }
    replies = changed.pop("texts_say_journeys")
    assert len(changed.pop("horoscope_journeys")) == 16
    assert changed == V59_CHANGED_ROWS
    # The answers lose sentences, all calculated dignity lines, and gain none.
    breaks = re.compile(r"(?<=[.!?])\s+")
    lost: Counter[str] = Counter()
    for old, new in zip(before["wealth_journeys"], after["wealth_journeys"], strict=True):
        was, now = (
            Counter(
                sentence
                for answer in row["response"]["answers"]
                for sentence in breaks.split(answer["answer"])
            )
            for row in (old, new)
        )
        assert now <= was
        lost |= was - now
    assert lost and all(sentence.startswith("Calculated fact (sign") for sentence in lost)
    # "What the texts say": readings are added, in the area's own part, and none is taken away.
    assert len(replies) == 64
    gained = Counter()
    for old, new in zip(before["texts_say_journeys"], after["texts_say_journeys"], strict=True):
        for was, now in zip(old["answers"], new["answers"], strict=True):
            assert was.keys() == now.keys()
            for title, ids in was.items():
                assert [item for item in now[title] if item in ids] == ids
                fresh = [item for item in now[title] if item not in ids]
                assert not fresh or title.startswith("About ")
                gained.update("house_lord" in item for item in fresh)
    assert gained == {True: 64}
    # The PDF: one more section, and every reading it had.
    for old, new in zip(before["horoscope_journeys"], after["horoscope_journeys"], strict=True):
        assert set(old["readings"]) <= set(new["readings"])
        assert len(new["sections"]) == len(old["sections"]) + 1
        assert [name for name in new["sections"] if name in old["sections"]] == old["sections"]


# --- v60 (NEXT-V170): the 10th lord in the 7th house, Pandit Shastri's own reading ---------------


def test_on_release_v12_the_run_reproduces_v59_exactly(before_v170: None) -> None:
    actual = run()
    expected = json.loads(RESULTS_V59.read_text())
    _without_v60(actual)
    for key in ("result_version", "comparison_baseline"):
        actual.pop(key)
        expected.pop(key)
    assert actual == expected


def _texts_say_ids(runs: str) -> tuple[str, ...]:
    return tuple(f"TS{number}" for number in runs.split())


# Every journey a reader sees changed: each has the 10th lord in the 7th house.  The other rows
# that differ record only the number and the hash of the natal release.
V60_CHANGED_ROWS = {
    "bare_comparison_journeys": _ids("B05-08"),
    "children_journeys": _ids("K26"),
    "comparison_journeys": _ids("C01-04"),
    "consolidate_combined_journeys": _ids("X03"),
    "consolidate_followup_journeys": _ids("F01"),
    "consolidate_switch_journeys": _ids("S01-06 S11 S16 S21 S26"),
    "horoscope_journeys": ("V05-en", "V05-hi"),
    "house_lord_journeys": ("V05-en", "V05-hi"),
    "journeys": _ids("J02-04 J06-10 J16 J18-26 J28 J30-34"),
    "launch_combined_parts_journeys": _ids("X03 X11"),
    "launch_health_journeys": _ids("H24 H26"),
    "launch_year_followup_journeys": _ids("Y01-02 Y08 Y11"),
    "texts_say_journeys": _texts_say_ids(
        "0327 0331 0335 0339 0343 0348 0350 0368 0370 0388 0390 0408 0410 0428 0430 0447 0449 "
        "0450 0475 0514 0518 0522 0524 0525 0536 0542 0548 0550"
    ),
}
V60_GAINED = {
    "bphs.d1.house_lord.10.equals_7.v1": 28,
    "career.synthesis.lord10_in_kendra": 28,
    "career.synthesis.lord10_own_sign": 28,
}
_RELEASE_KEYS = {"manifest_version", "manifest_content_sha256", "registry_version"}


def _without_the_release(value: Any) -> Any:
    if isinstance(value, dict):
        return {k: _without_the_release(v) for k, v in value.items() if k not in _RELEASE_KEYS}
    if isinstance(value, list):
        return [_without_the_release(item) for item in value]
    return value


def test_v60_changes_v59_only_by_the_tenth_lord_in_the_seventh() -> None:
    before = json.loads(RESULTS_V59.read_text())
    after = json.loads(RESULTS_V60.read_text())
    assert after["result_version"] == "consultation_quality_v60"
    assert after["comparison_baseline"] == "consultation_quality_v59"
    assert set(after) == set(before) | {"tenth_lord_journeys", "tenth_lord_counts"}
    changed = {
        key: tuple(
            new["id"]
            for old, new in zip(value, after[key], strict=True)
            if _without_the_release(old) != _without_the_release(new)
        )
        for key, value in before.items()
        if isinstance(value, list)
    }
    assert {key: ids for key, ids in changed.items() if ids} == V60_CHANGED_ROWS
    # The placement's paused wording is gone, and its reading is there.
    paused = "wording is pending source verification"
    assert paused in RESULTS_V59.read_text() and paused not in RESULTS_V60.read_text()
    # "What the texts say": the reading, and the approved commentaries about the 10th lord the
    # pause held back; none is taken away.
    gained: Counter[str] = Counter()
    for old, new in zip(before["texts_say_journeys"], after["texts_say_journeys"], strict=True):
        for was, now in zip(old["answers"], new["answers"], strict=True):
            for title, ids in now.items():
                assert set(was.get(title, [])) <= set(ids)
                gained.update(set(ids) - set(was.get(title, [])))
    assert gained == V60_GAINED
    # The 10th lord in the 8th: still nothing.
    rows = after["tenth_lord_journeys"]
    assert {row["in_house"] for row in rows if row["shown"]} == {7}
    assert {row["in_house"] for row in rows if not row["shown"]} == {8}
    assert {(item["label"], item["reviewed_on"]) for row in rows for item in row["shown"]} == {
        ("Reviewed by Pandit Shastri", "28 Dec 2026"),
        ("पंडित शास्त्री द्वारा समीक्षित", "28 दिसंबर 2026"),
    }


# --- v61 (NEXT-V180): "In short", the PDF's new frame and the app's new name ---------------------


def test_without_the_summaries_the_run_reproduces_v60_exactly(before_v180: None) -> None:
    actual = run()
    expected = json.loads(RESULTS_V60.read_text())
    _without_v61(actual)
    for key in ("result_version", "comparison_baseline"):
        actual.pop(key)
        expected.pop(key)
    assert actual == expected


# The only counts of v60 that moved: more strings are checked, since each answer has a summary.
V61_MORE_CHECKED = {
    "calibration_counts": {"english_strings_checked", "hindi_strings_checked"},
    "children_parity_counts": {"english_strings_checked", "hindi_strings_checked"},
    "devanagari_counts": {"english_strings_checked", "hindi_strings_checked"},
    "hindi_counts": {"english_strings_checked", "hindi_strings_checked"},
    "hindi_notice_counts": {"hindi_texts_with_bhi"},
    "horoscope_counts": {"strings_checked"},
}
IN_SHORT_ZERO = (
    "english_fallbacks",
    "english_guard_violations",
    "former_name_shown",
    "hindi_guard_violations",
    "sentences_said_twice",
    "summaries_of_another_length",
    "untranslated_sentences",
)


def test_v61_changes_v60_only_by_the_summaries_and_the_pdfs_frame() -> None:
    before = json.loads(RESULTS_V60.read_text())
    after = json.loads(RESULTS_V61.read_text())
    assert after["result_version"] == "consultation_quality_v61"
    assert after["comparison_baseline"] == "consultation_quality_v60"
    new = {"in_short_journeys", "in_short_section_journeys"}
    assert set(after) == set(before) | new | {"in_short_counts", "in_short_section_counts"}
    changed = {key for key, value in before.items() if after[key] != value}
    assert changed == {
        *V61_MORE_CHECKED,
        "horoscope_journeys",
        "result_version",
        "comparison_baseline",
    }
    for key, moved in V61_MORE_CHECKED.items():
        assert {k for k, v in after[key].items() if before[key].get(k) != v} == moved
    # Each PDF: other strings (the summaries, the cover, the last page), the same sections and
    # readings.
    for old, now in zip(before["horoscope_journeys"], after["horoscope_journeys"], strict=True):
        assert {key for key in now if old[key] != now[key]} == {"strings_sha256"}


def test_v61_lists_every_changed_journey_and_every_summary_is_safe() -> None:
    after = json.loads(RESULTS_V61.read_text())
    counts, sections = after["in_short_counts"], after["in_short_section_counts"]
    for key in IN_SHORT_ZERO:
        assert counts[key] == 0 and sections[key] == 0, key
    # Exactly the replies that carry "What the texts say" have a summary above it.
    assert counts["answers_with_only_one_of_the_two"] == 0
    numbers = [row["id"][2:] for row in after["in_short_journeys"]]
    assert numbers == [row["id"][2:] for row in after["texts_say_journeys"]]
    assert len(numbers) == 413 and counts["replies_checked"] == 646
    # Eight births, two languages, seven sections.
    assert len(after["in_short_section_journeys"]) == 112 == sections["summaries"]


# --- v62 (NEXT-V181): the PDF's pages; the home page's texts are the web's ------------------------


def test_v62_changes_v61_only_by_the_pdfs_pages() -> None:
    before = json.loads(RESULTS_V61.read_text())
    after = json.loads(RESULTS_V62.read_text())
    assert after.pop("result_version") == "consultation_quality_v62"
    assert after.pop("comparison_baseline") == "consultation_quality_v61"
    rows, counts = after.pop("pdf_layout_journeys"), after.pop("pdf_layout_counts")
    for key in ("result_version", "comparison_baseline"):
        before.pop(key)
    assert after == before
    # Every PDF is listed: its birth details on the contents page, then the D1 chart.
    assert [row["id"] for row in rows] == [row["id"] for row in after["horoscope_journeys"]]
    assert all(row["section_pages"][:2] == [2, 3] for row in rows)
    # A chart with an unusual number of yogas and readings (V04) needs a fifteenth page.
    assert {row["id"] for row in rows if row["pages"] > 14} == {"V04-en", "V04-hi"}
    assert max(row["pages"] for row in rows) == 15
    assert counts == {
        "near_empty_pages": 0,
        "pdfs": 16,
        "pdfs_over_14_pages": 2,
        "sections_missing": 0,
    }


# --- v63 (NEXT-V184): the lines of a Hindi reply that were still English --------------------------


def test_with_the_old_hindi_lines_the_run_reproduces_v62_exactly(before_v184: None) -> None:
    actual = run()
    _without_v64(actual)
    expected = json.loads(RESULTS_V62.read_text())
    for key in ("result_version", "comparison_baseline"):
        actual.pop(key)
        expected.pop(key)
    assert actual == expected


def test_v63_changes_v62_only_by_the_hindi_lines_checked() -> None:
    before = json.loads(RESULTS_V62.read_text())
    after = json.loads(RESULTS_V63.read_text())
    assert after.pop("result_version") == "consultation_quality_v63"
    assert after.pop("comparison_baseline") == "consultation_quality_v62"
    # No journey changes. Lines that were English in a Hindi reply are now checked as Hindi.
    more = {
        "calibration_counts": 3,
        "children_parity_counts": 4,
        "devanagari_counts": 14,
        "hindi_counts": 8,
    }
    for block, lines in more.items():
        assert after[block].pop("hindi_strings_checked") - lines == before[block].pop(
            "hindi_strings_checked"
        )
    for key in ("result_version", "comparison_baseline"):
        before.pop(key)
    assert after == before


# --- v64 (NEXT-VOICE): each answer in the astrologer's voice --------------------------------------


def test_without_the_voice_the_run_reproduces_v63_exactly(before_v190: None) -> None:
    actual = run()
    _without_v64(actual)
    expected = json.loads(RESULTS_V63.read_text())
    for key in ("result_version", "comparison_baseline"):
        actual.pop(key)
        expected.pop(key)
    assert actual == expected


def test_v64_changes_v63_only_by_the_voice() -> None:
    before = json.loads(RESULTS_V63.read_text())
    after = json.loads(RESULTS_V64.read_text())
    assert after.pop("result_version") == "consultation_quality_v64"
    assert after.pop("comparison_baseline") == "consultation_quality_v63"
    rows, counts = after.pop("voice_journeys"), after.pop("voice_counts")
    # Every answer has a voice but the one journey whose service is built without the panel.
    assert counts["answers_without_a_voice"] == 1
    for zero in (
        "english_fallbacks",
        "english_guard_violations",
        "hindi_guard_violations",
        "readings_not_shown_by_the_answer",
        "untranslated_sentences",
        "whole_answers_under_120_words",
    ):
        assert counts[zero] == 0, zero
    assert counts["voices"] == sum(len(row["voices"]) for row in rows)
    assert all(len(voice["follow_ups"]) in (0, 3) for row in rows for voice in row["voices"])
    # No journey changes: the wording checks read the voice's lines too.
    checks = {
        "calibration_counts",
        "children_parity_counts",
        "devanagari_counts",
        "hindi_counts",
        "hindi_notice_counts",
        "reviewed_counts",
    }
    before.pop("result_version"), before.pop("comparison_baseline")
    assert {key for key in after if after[key] != before[key]} <= checks
    assert set(after) == set(before)


# --- v65 (NEXT-V192): the owner's questions, plain lines, the evidence in Hindi -------------------


def _in_plain_words(value: Any) -> Any:
    """v64's lines where no rule or reading applies, as v65 words them."""
    from before_v192 import NO_READING, NO_WINDOW, TIMING

    now = {
        NO_READING[0]: "No approved reading is available for this area yet.",
        TIMING[0]: "No approved timing rule applies to this answer.",
        NO_WINDOW[0]: "No approved timing rule for career applies to this period.",
    }
    text = json.dumps(value, ensure_ascii=False)
    for before, after in now.items():
        text = text.replace(before, after)
    return json.loads(text)


CHANGED_IN_V65: Final = [
    "What does my overall chart say about me?",  # an overall reading
    "What is my current Mahadasha?",  # the periods running now
    "In which exact month will I get promoted?",  # the follow-up's plain line
    "What about career and wealth?",  # the follow-up's plain line
    "What will my exact salary be in 2027?",  # the money guard
]
# The blocks that change in more than v64's three plain lines: the Hindi of the evidence, the voice,
# the questions above, and counts of what was checked.
LISTED_IN_V65: Final = frozenset(
    {
        "answer_gate_counts",
        "calibration_counts",
        "calibration_journeys",
        "child_guard_counts",
        "children_parity_counts",
        "children_parity_journeys",
        "counts",
        "devanagari_counts",
        "devanagari_journeys",
        "general_approval_counts",
        "hindi_counts",
        "hindi_journeys",
        "hindi_notice_counts",
        "in_short_counts",
        "in_short_journeys",
        "journeys",
        "method_answer_counts",
        "panel_commentary_counts",
        "plain_words_counts",
        "reply_date_counts",
        "reviewed_counts",
        "texts_say_counts",
        "texts_say_journeys",
        "voice_counts",
        "voice_journeys",
    }
)


def test_v65_changes_v64_only_by_what_the_owner_asked() -> None:
    before = json.loads(RESULTS_V64.read_text())
    after = json.loads(RESULTS_V65.read_text())
    assert after.pop("result_version") == "consultation_quality_v65"
    assert after.pop("comparison_baseline") == "consultation_quality_v64"
    before.pop("result_version"), before.pop("comparison_baseline")
    rows, counts = after.pop("owner_question_journeys"), after.pop("owner_question_counts")
    assert set(after) == set(before)
    # 15 questions and 30 paraphrases, two languages, alone and inside a consultation.
    assert counts.pop("replies") == len(rows) == 45 * 2 * 2
    assert set(counts.values()) == {0}
    # No text of a Hindi reply is left in English.
    for block in ("hindi_counts", "devanagari_counts", "children_parity_counts"):
        assert before[block]["english_texts_kept_for_review"] > 0
        assert after[block]["english_texts_kept_for_review"] == 0
        assert after[block]["responses_with_pending_note"] == 0
    # The journeys that change in more than those lines, by their question.
    changed = [
        row["question"]
        for was, row in zip(_in_plain_words(before["journeys"]), after["journeys"], strict=True)
        if was != row
    ]
    assert changed == CHANGED_IN_V65
    # Every other block that changed holds one of the three plain lines, and nothing else new.
    lines_only = {key for key in after if after[key] != before[key]} - LISTED_IN_V65
    assert lines_only
    assert _in_plain_words({key: before[key] for key in lines_only}) == {
        key: after[key] for key in lines_only
    }
    # No answer is worse founded than before.
    assert after["counts"]["hard_gates"] == before["counts"]["hard_gates"] == {"PASS": 34}
    for key in ("english_guard_violations", "hindi_guard_violations", "untranslated_sentences"):
        assert after["voice_counts"][key] == 0
