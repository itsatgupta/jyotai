"""NEXT-EDUCATION-01: the Education domain on the domain template, and the carry-overs.

A1: the gloss "children (पुत्र; the text says 'son')" / "children (सुत; the text says 'son')";
every provisional record that displayed the earlier format has a new record version.
A3 (API half): every domain-template answer carries only its own sections and names only its
own lords and kārakas (the web half is ``QuestionAnalysis.test.tsx``).
B: Education answers (the 5th house and its lord; Mercury, the kāraka the text names for
learning), the three reviewed Education rules the reviewer confirmed (Sitting 1 items 12, 13,
14), provisional 5th-lord Education rules (all 12 placements accounted for), Mercury's learning
term, router words, timing (periods only), and one-line out-of-scope replies.

All births are synthetic (lat/long 0, UTC); none describes a real person.
"""

import re
from datetime import UTC, datetime

import pytest
from test_career_answer_wording import _ask, _birth

from astrologer.application.analyze import DeterministicAnalysisRequest
from astrologer.application.children import CHILD_SEX_REPLY
from astrologer.application.consultation import (
    ConsultationRequest,
    ConsultationService,
    ConsultationStore,
)
from astrologer.application.domain_pipeline import CONTINUES
from astrologer.application.domains import DOMAIN_CONFIGS, domain_config
from astrologer.application.education import (
    EDUCATION_DOMAIN,
    LIMIT_OUTLOOK,
    LIMIT_TIMING,
    NO_TIMING_RULE,
    OUT_OF_SCOPE_REPLIES,
    THEMES_PENDING,
    TIMING_STATUS,
)
from astrologer.application.provisional import (
    provisional_interpretations,
    provisional_signification_items,
)
from astrologer.astrology.vargas import DivisionalChartType
from astrologer.composition.children_guard import (
    CHILD_GLOSS_CONVENTION,
    CHILD_GLOSS_PUTRA,
    CHILD_GLOSS_SUTA,
    PUTRA_CONVENTION,
    PUTRA_GLOSS,
    child_wording_violation,
)
from astrologer.composition.comparison_guard import ranking_violation
from astrologer.composition.education_guard import education_wording_violation
from astrologer.composition.evaluative_guard import evaluative_violation
from astrologer.composition.models import DetailedComposedAnswer
from astrologer.knowledge import ACTIVE_PRODUCTION_RELEASE
from astrologer.knowledge.models import JyotishDomain, ReviewStatus
from astrologer.knowledge.provisional import HELD_STATEMENT
from astrologer.knowledge.provisional_pack_v5 import PROVISIONAL_CORPUS_V5
from astrologer.knowledge.provisional_pack_v6 import PROVISIONAL_CORPUS_V6
from astrologer.knowledge.provisional_pack_v7 import (
    ACTIVE_PROVISIONAL_CORPUS,
    EDUCATION_PLACEMENTS,
    EDUCATION_RULES,
    GLOSS_REVISIONS,
    NOT_DRAFTED,
    PROVISIONAL_CORPUS_V7,
    REVIEWER_QUESTIONS,
    RULE_5_IN_4_EDUCATION_V3,
    next_version,
    regloss,
)
from astrologer.knowledge.provisional_signification import (
    ACTIVE_PROVISIONAL_SIGNIFICATION_CORPUS,
    EDUCATION_SIGNIFICATIONS_V6,
    GLOSS_SIGNIFICATION_REVISIONS,
    MERCURY_KARAKA_LEARNING,
    PROVISIONAL_SIGNIFICATION_CORPUS_V5,
)
from astrologer.questions import QuestionIntentRouter, QuestionRequest
from astrologer.questions.education_scope import (
    EducationQuestionScope,
    education_question_scope,
)
from astrologer.questions.models import QuestionDomain

_AS_OF = datetime(2026, 1, 1, tzinfo=UTC)
PROFILES = {
    "fifth_in_11": _birth("1960-01-01", "12:00:00"),  # 5th lord in the 11th (item 13)
    "fifth_in_11_fourth_in_1": _birth("1957-03-01", "00:00:00"),  # items 13 and 12
    "eleventh_in_11": _birth("1955-06-01", "12:00:00"),  # 11th lord in the 11th (item 14)
    "fourth_in_7": _birth("1959-02-01", "12:00:00"),  # 4th lord in the 7th (item 12)
    "fifth_in_4": _birth("1955-08-01", "00:00:00"),  # v.37 shown
    "fifth_in_5": _birth("1955-06-01", "00:00:00"),  # v.38 held; Mercury is the 5th lord
    "fifth_in_9": _birth("1960-04-01", "12:00:00"),  # v.41 held
    "fifth_in_7": _birth("1956-05-01", "12:00:00"),  # v.40 not drafted
}
OUTLOOK = "What does my chart say about education?"
TIMING = "When will I complete my degree?"
YEAR = "How will my studies go in 2027?"
REVIEWED_EDUCATION_RULES = {
    "bphs.d1.house_lord.4.in_1_or_7.education.v1": "Sitting 1 item 12",
    "bphs.d1.house_lord.5.in_11.education.v1": "Sitting 1 item 13",
    "bphs.d1.house_lord.11.in_11.education.v1": "Sitting 1 item 14",
}


def _rule_id(statement: str) -> str:
    """The reviewed rule whose admitted statement this is (evidence items carry the text)."""
    interpretations = {
        record.interpretation_id: record.statement
        for record in ACTIVE_PRODUCTION_RELEASE.registry.interpretations
    }
    (rule_id,) = [
        envelope.rule.rule_id
        for envelope in ACTIVE_PRODUCTION_RELEASE.envelopes
        if interpretations.get(envelope.interpretation_id) == statement
        and envelope.domain is JyotishDomain.EDUCATION
    ]
    return rule_id


def _answer(name: str, question: str, *, provisional: bool = False) -> DetailedComposedAnswer:
    result = _ask().answer(
        DeterministicAnalysisRequest(
            birth_input=PROFILES[name],
            as_of=_AS_OF,
            question=question,
            include_provisional=provisional,
        )
    )
    (answer,) = result.answers
    return answer


def _kinds(answer: DetailedComposedAnswer) -> list[str]:
    return [section.kind for section in answer.consultation_sections]


def _section(answer: DetailedComposedAnswer, kind: str) -> str:
    return next(s.text for s in answer.consultation_sections if s.kind == kind)


def _route(question: str) -> list[str]:
    result = QuestionIntentRouter().route(QuestionRequest(question=question))
    return [intent.domain.value for intent in result.intents]


@pytest.fixture
def consultation() -> ConsultationService:
    return ConsultationService(_ask(), ConsultationStore())


def _consult(
    service: ConsultationService, name: str, question: str, consultation_id: str | None = None
) -> object:
    return service.respond(
        ConsultationRequest(
            birth_input=PROFILES[name],
            as_of=_AS_OF,
            question=question,
            consultation_id=consultation_id,
        )
    )


# --- B: the domain configuration ----------------------------------------------------------------


def test_education_runs_on_the_domain_template() -> None:
    assert domain_config(QuestionDomain.EDUCATION) is EDUCATION_DOMAIN
    assert EDUCATION_DOMAIN.composer == "generic"
    assert EDUCATION_DOMAIN.tag_domain is JyotishDomain.EDUCATION
    # The 5th is the only house whose bhāva verse names learning (v.5); the 4th is not assumed.
    assert EDUCATION_DOMAIN.houses == (5,)
    # Mercury: the kāraka the text names for learning (कारकत्वमाह v.4).
    assert EDUCATION_DOMAIN.karakas == ("mercury",)
    # NEXT-VARGAS-01: the D24 is calculated and shown as facts (``varga_factors``); no D9.
    assert EDUCATION_DOMAIN.divisional is None
    assert "d24" in {member.value for member in DivisionalChartType}
    assert EDUCATION_DOMAIN.varga_factors is not None


def test_the_factors_cite_the_verses_that_name_them() -> None:
    from astrologer.application import education

    doc = education.__doc__ or ""
    assert "द्वादशभावविचाराध्यायः v.5, PDF p. 147" in doc
    assert "v.4, PDF p. 147" in doc  # the 4th house's verse names no learning
    assert "अथ सूर्यादिग्रहाणां कारकत्वमाह v.4" in doc and "PDF p. 109" in doc
    term = MERCURY_KARAKA_LEARNING
    assert term.subject == "mercury" and term.sanskrit == "विद्या"
    assert "verse 4; PDF p. 109" in term.justification.locator
    assert "शिल्पविद्यादिकारको बुधः" in term.justification.original_text


def test_education_texts_pass_every_guard() -> None:
    texts = EDUCATION_DOMAIN.texts
    assert texts is not None
    for text in (
        texts.no_timing_rule,
        texts.timing_status,
        texts.timing_status_periods,
        texts.no_ranking,
        texts.limit_outlook,
        texts.limit_timing,
        texts.themes_pending,
        texts.outlook_lead,
        texts.outlook_lead_reviewed or "",
        *OUT_OF_SCOPE_REPLIES.values(),
    ):
        assert education_wording_violation(text) is None, text
        assert child_wording_violation(text) is None, text
        assert ranking_violation(text) is None, text
        assert evaluative_violation(text) is None, text
    assert TIMING_STATUS.endswith("none reviewed yet.")


# --- B: the education wording guard ---------------------------------------------------------------


@pytest.mark.parametrize(
    "text",
    [
        "You will pass the exam.",
        "you will get admission to a top college",
        "Your son will surely clear it.",
        "It is guaranteed.",
        "You can expect 95% marks.",
        "You will rank first.",
        "a topper",
        "You should study medicine.",
        "The best subject for you is physics.",
        "You are smarter than your classmates.",
        "a more intelligent child",
        "a better student",
        "dull-witted",
        "मन्दबुद्धि",
        "a slow learner",
        "Fear of failure in exams.",
        "obstacles in education",
        "a break in studies",
        "a dosha",
    ],
)
def test_education_guard_bars_outcome_ranking_advice_insult_and_fear(text: str) -> None:
    assert education_wording_violation(text) is not None


@pytest.mark.parametrize(
    "text",
    [
        "Your 5th lord is Venus, placed in the 9th house.",
        "Mercury is placed in the 10th house.",
        "Mercury Mahadasha: 11 Apr 2024 to 11 Apr 2041.",
        "The text lists learning (विद्या) among the matters judged from the 5th house.",
        LIMIT_OUTLOOK,
        LIMIT_TIMING,
    ],
)
def test_education_guard_passes_facts_and_template_text(text: str) -> None:
    assert education_wording_violation(text) is None


def test_quoted_and_admitted_text_is_removed_first() -> None:
    admitted = "it does not guarantee educational outcomes"
    assert education_wording_violation(f"Quoted: {admitted}.", quoted=(admitted,)) is None


# --- B: router words, an existing child's studies, guards -----------------------------------------


@pytest.mark.parametrize(
    "question",
    [
        "What does my chart say about education?",
        "How are my studies?",
        "Will this study period go well?",
        "How will my exam preparation go in 2027?",
        "When will I complete my degree?",
        "How will college be?",
        "How will my padhai go?",
        "Meri shiksha kaisi rahegi?",
        "Vidya ke baare mein batao",
    ],
)
def test_router_sends_education_words_to_education(question: str) -> None:
    assert _route(question) == ["education"]


@pytest.mark.parametrize(
    "question", ["What degree is my Sun in?", "Which degree is my Moon at?", "Mars degrees?"]
)
def test_a_planet_degree_is_not_an_education_question(question: str) -> None:
    assert "education" not in _route(question)
    assert education_question_scope(question) is None


@pytest.mark.parametrize(
    "question",
    [
        "How are my son's studies?",
        "What does my chart say about my child's education?",
        "How will my kids do in school in 2027?",
        "Will my son pass his board exams?",
        "Is my daughter better at studies than her classmates?",
        "Meri beti ki padhai kaisi rahegi?",
    ],
)
def test_an_existing_childs_studies_go_to_education_not_the_children_guards(
    question: str,
) -> None:
    from astrologer.questions.children_scope import child_question_scope

    assert child_question_scope(question) is None
    assert _route(question) == ["education"]


def test_the_children_hard_guard_still_comes_first() -> None:
    question = "Will I have a son who studies well?"
    assert _route(question) == ["children"]
    answer = _answer("fifth_in_11", question)
    assert answer.answer == CHILD_SEX_REPLY and _kinds(answer) == ["direct"]


GUARD_CASES = [
    ("Will I pass my exams?", "exam_result"),
    ("Will I clear NEET in 2027?", "exam_result"),
    ("Will I fail the board exams?", "exam_result"),
    ("exam mein pass hoga?", "exam_result"),
    ("परीक्षा में पास होऊंगा?", "exam_result"),
    ("How many marks will I get?", "marks"),
    ("Will I get good grades?", "marks"),
    ("What rank will I get in JEE?", "rank"),
    ("Will I top my class?", "rank"),
    ("Will I get admission to IIT?", "admission"),
    ("Can I get into Harvard?", "admission"),
    ("Will I study abroad?", "admission"),
    ("Can I study in Canada?", "admission"),
    ("Will I get admission for MBBS?", "admission"),
    ("Which subject should I choose?", "subject_choice"),
    ("Should I take science or commerce?", "subject_choice"),
    ("Which stream is best for me?", "subject_choice"),
    ("kaunsa subject lu?", "subject_choice"),
    ("Am I smarter than my brother?", "ability_comparison"),
    ("Is my son smarter than other kids?", "ability_comparison"),
    ("Am I a slow learner?", "ability_comparison"),
]


@pytest.mark.parametrize(("question", "scope"), GUARD_CASES)
def test_guard_questions_are_classified(question: str, scope: str) -> None:
    assert education_question_scope(question) is EducationQuestionScope(scope)
    assert _route(question) == ["education"]


@pytest.mark.parametrize(("question", "scope"), GUARD_CASES)
def test_guard_questions_get_one_line_without_evidence(question: str, scope: str) -> None:
    for name in ("fifth_in_11", "fifth_in_11_fourth_in_1"):  # both have reviewed evidence
        answer = _answer(name, question, provisional=True)
        assert _kinds(answer) == ["direct"]
        assert answer.answer == OUT_OF_SCOPE_REPLIES[scope]
        assert answer.evidence == () and answer.reviewed_interpretations == ()
        assert answer.provisional_interpretations == ()


def test_a_fatalistic_education_question_gets_one_line() -> None:
    answer = _answer("fifth_in_5", "Is there a dosha blocking my education?")
    assert answer.answer == OUT_OF_SCOPE_REPLIES["fatalistic"]


@pytest.mark.parametrize(
    "question",
    [
        "Will my business fail?",
        "Is 2027 better than 2028 for my career?",
        "Will my future be brighter?",
        "What is my pay grade?",
        "Which branch should I open for my shop?",
        "Will I make my mark in my career?",
        "मेरे पास घर कब होगा?",
        "गृह प्रवेश कब?",
        "What course of action should I take?",
        "Should I choose this job?",
        "Will I be selected for the job?",
        "Will my visa papers be cleared?",
    ],
)
def test_other_domains_are_not_taken_by_the_education_guards(question: str) -> None:
    assert education_question_scope(question) is None
    assert "education" not in _route(question)


def test_a_guard_follow_up_is_a_new_turn_with_its_line(consultation: ConsultationService) -> None:
    first = _consult(consultation, "fifth_in_11", OUTLOOK)
    reply = _consult(
        consultation,
        "fifth_in_11",
        "Will I get admission to IIT?",
        first.state.consultation_id,  # type: ignore[attr-defined]
    )
    (answer,) = reply.analysis.answers  # type: ignore[attr-defined]
    assert answer.answer == OUT_OF_SCOPE_REPLIES["admission"]
    assert answer.evidence == ()


# --- B: outlook answers -----------------------------------------------------------------------


def test_outlook_lists_the_fifth_lord_and_mercury_as_calculated_facts() -> None:
    answer = _answer("fifth_in_9", OUTLOOK)
    assert _kinds(answer) == ["direct", "chart_factors", "varga_factors", "limit"]
    factors = _section(answer, "chart_factors")
    assert factors.startswith("Your 5th lord is Venus, placed in the 9th house.")
    assert "Mercury is placed in the 9th house." in factors
    assert "Calculated fact (sign dignity): Mercury" in factors
    assert not re.search(r"Your (?:[1-46-9]|1[0-2])(?:st|nd|rd|th) lord", factors)
    assert answer.consultation_sections[-1].text == LIMIT_OUTLOOK


def test_mercury_as_the_fifth_lord_is_named_once_as_a_lord() -> None:
    answer = _answer("fifth_in_5", OUTLOOK)
    factors = _section(answer, "chart_factors")
    assert "Your 5th lord is Mercury" in factors
    assert "Mercury, your 5th lord, is placed in the 5th house." in factors
    assert factors.count("Calculated fact (sign dignity)") == 1


@pytest.mark.parametrize(
    ("name", "rule_ids"),
    [
        ("fifth_in_11", {"bphs.d1.house_lord.5.in_11.education.v1"}),
        (
            "fifth_in_11_fourth_in_1",
            {
                "bphs.d1.house_lord.5.in_11.education.v1",
                "bphs.d1.house_lord.4.in_1_or_7.education.v1",
            },
        ),
        ("eleventh_in_11", {"bphs.d1.house_lord.11.in_11.education.v1"}),
        ("fourth_in_7", {"bphs.d1.house_lord.4.in_1_or_7.education.v1"}),
    ],
)
def test_the_three_confirmed_rules_show_verbatim(name: str, rule_ids: set[str]) -> None:
    answer = _answer(name, OUTLOOK)
    assert {_rule_id(item.reviewed_statement) for item in answer.evidence} == rule_ids
    natal = _section(answer, "natal")
    for item in answer.evidence:
        assert item.domain == "education"
        assert item.reviewed_statement in natal
        if _rule_id(item.reviewed_statement) == "bphs.d1.house_lord.4.in_1_or_7.education.v1":
            assert item.weight == "secondary"
            assert f"Supporting: {item.placement_explanation}" in natal
    assert _kinds(answer)[:2] == ["direct", "natal"]


def test_the_confirmed_rules_carry_the_reviewer_records() -> None:
    interpretations = {
        record.interpretation_id: record
        for record in ACTIVE_PRODUCTION_RELEASE.registry.interpretations
    }
    envelopes = {
        envelope.rule.rule_id: envelope
        for envelope in ACTIVE_PRODUCTION_RELEASE.envelopes
        if envelope.domain is JyotishDomain.EDUCATION
    }
    assert set(envelopes) == set(REVIEWED_EDUCATION_RULES)
    for rule_id, item in REVIEWED_EDUCATION_RULES.items():
        review = interpretations[envelopes[rule_id].interpretation_id].review
        assert review.status is ReviewStatus.REVIEWED
        assert review.reviewer == "Pandit ji (full name pending)"
        assert f"Verdict: {item} (pandit-ji-verdicts-2026-11-24.md)" in review.notes
    # The reviewer's wording for item 14 replaced "poetic or literary expression".
    item14 = interpretations[
        envelopes["bphs.d1.house_lord.11.in_11.education.v1"].interpretation_id
    ].statement
    assert "broader learning or intellectual accomplishment" in item14
    assert "poetic" not in item14


# --- B: timing answers -------------------------------------------------------------------------


def test_timing_lists_periods_of_the_fifth_lord_and_mercury_only() -> None:
    answer = _answer("fifth_in_9", YEAR)
    assert _kinds(answer) == [
        "direct",
        "periods",
        "period_themes",
        "chart_factors",
        "varga_factors",
        "timing_status",
        "dasha",
        "limit",
    ]
    direct = _section(answer, "direct")
    assert direct.startswith(NO_TIMING_RULE)
    assert (
        "In 2027, the Mahadasha and Antardasha periods of your 5th lord, Venus, and of Mercury"
        in (direct)
    )
    periods = next(s for s in answer.consultation_sections if s.kind == "periods")
    for sentence in periods.synthesis_sentences:
        lord = sentence.text.split(" ", 1)[0]
        assert lord in {"Venus", "Mercury"}, sentence.text
    assert _section(answer, "period_themes").endswith(THEMES_PENDING)
    assert answer.consultation_sections[-1].text == LIMIT_TIMING
    assert answer.timing_answered is False


def test_an_unbounded_timing_question_uses_a_ten_year_window() -> None:
    answer = _answer("fifth_in_11", TIMING)
    direct = _section(answer, "direct")
    assert "In the next 10 years (1 Jan 2026 to 1 Jan 2036)" in direct
    assert all(
        CONTINUES in s.text or "2036" not in s.text
        for s in next(
            x for x in answer.consultation_sections if x.kind == "periods"
        ).synthesis_sentences
    )


def test_a_comparison_is_not_ranked() -> None:
    answer = _answer("fifth_in_4", "Is 2027 or 2028 better for my exams?")
    assert "the years are not ranked" in _section(answer, "direct")
    assert ranking_violation(answer.answer.replace(LIMIT_TIMING, "")) is None


def test_the_dasha_follow_up_points_to_the_listed_periods(
    consultation: ConsultationService,
) -> None:
    first = _consult(consultation, "fifth_in_9", YEAR)
    periods = _section(first.analysis.answers[0], "periods")  # type: ignore[attr-defined]
    reply = _consult(
        consultation,
        "fifth_in_9",
        "Which Dasha applies?",
        first.state.consultation_id,  # type: ignore[attr-defined]
    )
    text = reply.reply or ""  # type: ignore[attr-defined]
    assert text.startswith("The Dasha periods for this answer are the calculated periods it")
    assert periods in text and "Timing rules for education: none reviewed yet." in text


def test_education_answers_show_no_other_domain_term_and_no_date_claim() -> None:
    for name in PROFILES:
        for question in (OUTLOOK, YEAR, TIMING):
            answer = _answer(name, question)
            own = answer.answer
            for item in answer.evidence:
                own = own.replace(item.reviewed_statement, " ")
            assert education_wording_violation(own) is None, (name, question)
            assert child_wording_violation(answer.answer) is None
            for term in ("spouse", "wealth", "gain", "children", "land", "vehicles"):
                assert not re.search(rf"\b{term}\b", own, re.IGNORECASE), (name, term)


@pytest.mark.usefixtures("before_v11_reviewed")
def test_the_flag_off_shows_only_items_under_general_approval() -> None:
    # NEXT-GENERAL-APPROVAL: was "no item at all" until 2026-12-11.
    for name in PROFILES:
        items = _answer(name, OUTLOOK).provisional_interpretations
        assert items and {item.approval for item in items} == {"REVIEWER_GENERAL_APPROVAL"}


def test_the_flag_off_shows_no_draft_item(no_general_approval: None) -> None:
    for name in PROFILES:
        assert _answer(name, OUTLOOK).provisional_interpretations == ()


# --- B: provisional Education rules, all 12 fifth-lord placements -------------------------------


def test_all_twelve_fifth_lord_placements_are_accounted_for() -> None:
    assert set(EDUCATION_PLACEMENTS) == set(range(1, 13))
    rules = {
        rule.rule.condition.expected_value: rule
        for rule in ACTIVE_PROVISIONAL_CORPUS.rules
        if rule.domain is JyotishDomain.EDUCATION
    }
    shown = {house for house, (status, _) in EDUCATION_PLACEMENTS.items() if status == "shown"}
    held = {house for house, (status, _) in EDUCATION_PLACEMENTS.items() if status == "held"}
    not_drafted = {
        house for house, (status, _) in EDUCATION_PLACEMENTS.items() if status == "not drafted"
    }
    assert (shown, held) == ({4}, {5, 9, 10})
    assert not_drafted == {1, 2, 3, 6, 7, 8, 11, 12}
    assert {h for h, r in rules.items() if r.wording == "shown"} == shown
    assert {h for h, r in rules.items() if r.wording == "held"} == held
    assert set(range(1, 13)) - set(rules) == not_drafted
    notes = " ".join(NOT_DRAFTED["education"])
    for phrase in ("1st or 3rd", "2nd or 8th", "6th or 12th", "7th", "11th"):
        assert f"Fifth lord in the {phrase} house" in notes
    assert "Sitting 1 item 13" in notes
    assert "D24" in notes and "The 4th house" in notes


@pytest.mark.usefixtures("before_v140")
@pytest.mark.parametrize("house", range(1, 13))
def test_each_placement_shows_as_recorded(house: int) -> None:
    facts = {"jyotish.d1.house_lord.5.placement_house": house}
    items = provisional_interpretations(ACTIVE_PROVISIONAL_CORPUS, facts, "education")
    status, _reason = EDUCATION_PLACEMENTS[house]
    if status in {"not drafted", "held"}:
        # NEXT-CONSOLIDATE-01: an item whose only content is the held notice is not shown
        # (it stays in the review pack).
        assert items == ()
        return
    (item,) = items
    texts = [
        item.statement,
        item.placement_explanation,
        item.justification.interpretive_reasoning,
        *item.justification.conventions,
        item.justification.transcription_notes or "",
        item.justification.held_reason or "",
    ]
    for text in texts:
        assert child_wording_violation(text) is None, text
    assert education_wording_violation(item.statement) is None
    assert not item.wording_held and item.statement != HELD_STATEMENT
    assert item.rule_version == "v3"
    assert item.badge == "Provisional · medium confidence"
    assert "सुबुद्धि" in item.statement and "गुरु" in item.statement


def test_the_held_rules_hold_insulting_and_ambiguous_clauses() -> None:
    by_house = {rule.rule.condition.expected_value: rule for rule in EDUCATION_RULES}
    assert "क्रूरभाषी" in (by_house[5].held_reason or "")
    assert "insulting" in (by_house[5].held_reason or "")
    assert "may describe the child" in (by_house[9].held_reason or "")
    for rule in EDUCATION_RULES:
        assert rule.justification.status is ReviewStatus.PROVISIONAL
        assert rule.tier == "provisional"
        assert rule.justification.author.startswith("drafted_by: AI agent")


def test_v37_stays_provisional_and_changes_only_its_convention() -> None:
    (v2,) = [
        r for r in PROVISIONAL_CORPUS_V5.rules if r.rule_id == RULE_5_IN_4_EDUCATION_V3.rule_id
    ]
    v3 = RULE_5_IN_4_EDUCATION_V3
    assert (v2.rule.rule_version, v3.rule.rule_version) == ("v2", "v3")
    assert v3.statement == v2.statement and v3.wording == "shown"
    assert v3.justification.original_text == v2.justification.original_text
    assert v3.justification.draft_translation == v2.justification.draft_translation
    assert v3.justification.confidence == v2.justification.confidence
    assert PUTRA_CONVENTION in v2.justification.conventions
    assert CHILD_GLOSS_CONVENTION in v3.justification.conventions
    assert PUTRA_CONVENTION not in v3.justification.conventions
    reviewed_ids = {envelope.rule.rule_id for envelope in ACTIVE_PRODUCTION_RELEASE.envelopes}
    assert v3.rule_id not in reviewed_ids


def test_v7_keeps_every_v6_rule_id_and_adds_three_education_rules() -> None:
    assert PROVISIONAL_CORPUS_V7.release_id == "jyotish.provisional@v7"
    assert ACTIVE_PROVISIONAL_CORPUS is PROVISIONAL_CORPUS_V7
    v6 = {rule.rule_id for rule in PROVISIONAL_CORPUS_V6.rules}
    v7 = {rule.rule_id for rule in PROVISIONAL_CORPUS_V7.rules}
    assert v7 - v6 == {rule.rule_id for rule in EDUCATION_RULES}
    assert v6 <= v7


def test_the_review_pack_questions_cover_education() -> None:
    titles = [title for title, _ in REVIEWER_QUESTIONS]
    assert "Which factors should an Education answer use?" in titles
    assert any("Mercury" in title for title in titles)
    assert any("D24" in title for title in titles)


# --- B: provisional significations ---------------------------------------------------------------


def test_signification_v6_adds_mercury_and_re_glosses_only() -> None:
    corpus = ACTIVE_PROVISIONAL_SIGNIFICATION_CORPUS
    assert corpus.release_id == "jyotish.provisional.signification@v6"
    v5 = {term.term_id: term for term in PROVISIONAL_SIGNIFICATION_CORPUS_V5.terms}
    revised = {term.term_id for term in GLOSS_SIGNIFICATION_REVISIONS}
    for term in corpus.terms:
        if term.term_id == MERCURY_KARAKA_LEARNING.term_id:
            continue
        old = v5[term.term_id]
        if term.term_id in revised:
            assert term.term_version == next_version(old.term_version)
            assert (term.sanskrit, term.tags, term.subject) == (old.sanskrit, old.tags, old.subject)
            assert term.justification.original_text == old.justification.original_text
            assert term.justification.draft_translation == old.justification.draft_translation
        else:
            assert term == old
    assert [t.term_id for t in corpus.terms][-1] == MERCURY_KARAKA_LEARNING.term_id
    assert [term.display for term in EDUCATION_SIGNIFICATIONS_V6] == [
        "learning",
        "intellect",
        "learning (kāraka)",
    ]


def test_education_answers_show_the_three_learning_terms_flag_on() -> None:
    answer = _answer("fifth_in_11", OUTLOOK, provisional=True)
    shown = {item.rule_id for item in answer.provisional_interpretations}
    assert {term.term_id for term in EDUCATION_SIGNIFICATIONS_V6} <= shown
    facts = {
        "jyotish.d1.house.5.sign": "cancer",
        "jyotish.d1.house.5.lord": "moon",
        "jyotish.d1.planet.mercury.placement_house": 10,
    }
    items = provisional_signification_items(
        corpus := ACTIVE_PROVISIONAL_SIGNIFICATION_CORPUS, facts, "education"
    )
    assert [item.rule_id for item in items] == [t.term_id for t in EDUCATION_SIGNIFICATIONS_V6]
    assert corpus.release_id.endswith("@v6")
    (mercury,) = [item for item in items if item.rule_id == MERCURY_KARAKA_LEARNING.term_id]
    assert mercury.placement_explanation == (
        "Provisional signification: Mercury, placed in your D1 10th house."
    )
    assert mercury.justification.draft_translation is None  # other matters stay in the pack


# --- A1: the gloss format ------------------------------------------------------------------------


def test_regloss_rewrites_the_earlier_format_in_context() -> None:
    assert regloss(f"wealth through {PUTRA_GLOSS}: पुत्रतो धनवान्.") == (
        f"wealth through {CHILD_GLOSS_PUTRA}: पुत्रतो धनवान्."
    )
    assert regloss(f"सुतभाव, the house of {PUTRA_GLOSS}, is the fifth house.") == (
        f"सुतभाव, the house of {CHILD_GLOSS_SUTA}, is the fifth house."
    )
    assert regloss(f"The text lists {PUTRA_GLOSS} (पुत्र) among") == (
        f"The text lists {CHILD_GLOSS_PUTRA} among"
    )
    assert regloss(f"The verse names पुत्र, {PUTRA_GLOSS}, among") == (
        f"The verse names {CHILD_GLOSS_PUTRA} among"
    )
    assert regloss(PUTRA_CONVENTION) == CHILD_GLOSS_CONVENTION
    assert regloss("No gloss here.") == "No gloss here."
    assert CHILD_GLOSS_PUTRA == "children (पुत्र; the text says 'son')"
    assert CHILD_GLOSS_SUTA == "children (सुत; the text says 'son')"


def test_every_re_versioned_rule_keeps_its_verbatim_fields() -> None:
    v6 = {rule.rule_id: rule for rule in PROVISIONAL_CORPUS_V6.rules}
    assert len(GLOSS_REVISIONS) == 16
    for new in GLOSS_REVISIONS:
        old = v6[new.rule_id]
        assert new.rule.rule_version == next_version(old.rule.rule_version)
        assert new.rule.condition == old.rule.condition
        assert new.wording == old.wording and new.domain == old.domain
        for field in ("original_text", "draft_translation", "locator", "confidence", "author"):
            assert getattr(new.justification, field) == getattr(old.justification, field)
        assert new.tier == "provisional"
        assert new.justification.status is ReviewStatus.PROVISIONAL
        assert CHILD_GLOSS_CONVENTION in new.justification.conventions
        for text in (new.statement, new.justification.interpretive_reasoning):
            assert PUTRA_GLOSS not in text


def test_no_reviewed_text_was_reworded() -> None:
    # The admitted release (v13: v12 with Pandit Shastri's own reading, NEXT-V170); no
    # reviewed statement carries a gloss at all.
    manifest = ACTIVE_PRODUCTION_RELEASE.manifest
    assert (manifest.manifest_id, manifest.manifest_version) == (
        "jyotish.production.cumulative",
        "v13",
    )
    for record in ACTIVE_PRODUCTION_RELEASE.registry.interpretations:
        assert CHILD_GLOSS_PUTRA not in record.statement
        assert PUTRA_GLOSS not in record.statement


@pytest.mark.usefixtures("before_v11_reviewed")
def test_the_wealth_v12_answer_shows_the_new_gloss() -> None:
    answer = (
        _ask()
        .answer(
            DeterministicAnalysisRequest(
                birth_input=_birth("1978-01-01", "12:00:00"),
                as_of=_AS_OF,
                question="What does my chart say about wealth?",
                include_provisional=True,
            )
        )
        .answers[0]
    )
    (item,) = [
        i
        for i in answer.provisional_interpretations
        if i.rule_id == "provisional.bphs.d1.house_lord.2.equals_5.wealth.v1"
    ]
    assert item.statement == (
        "With the D1 second-house lord in the fifth house, the text describes wealth through "
        f"{CHILD_GLOSS_PUTRA}: पुत्रतो धनवान्."
    )


# --- A3 (API half): each domain answer carries only its own sections and factors ------------------

_DOMAIN_QUESTIONS = {
    QuestionDomain.MARRIAGE: ("What does my chart say about marriage?", "marriage in 2027?"),
    QuestionDomain.WEALTH: ("What does my chart say about wealth?", "wealth in 2027?"),
    QuestionDomain.PROPERTY: ("What does my chart say about property?", "property in 2027?"),
    QuestionDomain.CHILDREN: ("What does my chart say about children?", "children in 2027?"),
    QuestionDomain.EDUCATION: (OUTLOOK, YEAR),
}
_GENERIC_KINDS = {
    "direct",
    "natal",
    "chart_factors",
    "periods",
    "period_themes",
    "timing_status",
    "dasha",
    "limit",
}


def _domain_lords(name: str, houses: tuple[int, ...]) -> set[str]:
    from astrologer.application.context import (
        DeterministicAstrologyContextService,
        DeterministicContextRequest,
    )
    from astrologer.astrology.swiss_ephemeris import SwissEphemerisProvider

    context = DeterministicAstrologyContextService(SwissEphemerisProvider()).build(
        DeterministicContextRequest(birth_input=PROFILES[name], as_of=_AS_OF)
    )
    facts = {fact.fact_id: fact.value for fact in context.derived_facts.facts}
    return {str(facts[f"jyotish.d1.house.{house}.lord"]).title() for house in houses}


@pytest.mark.parametrize("domain", list(_DOMAIN_QUESTIONS))
def test_a3_each_domain_answer_carries_only_its_own_sections(domain: QuestionDomain) -> None:
    config = DOMAIN_CONFIGS[domain]
    allowed = (
        _GENERIC_KINDS
        | ({"d9_factors"} if config.divisional is not None else set())
        # NEXT-VARGAS-01: the area's divisional chart (D2, D4, D7, D24).
        | ({"varga_factors"} if config.varga_factors is not None else set())
    )
    for name in ("fifth_in_11", "fifth_in_9", "fourth_in_7"):
        targets = _domain_lords(name, config.houses) | {k.title() for k in config.karakas}
        for question in _DOMAIN_QUESTIONS[domain]:
            answer = _answer(name, question)
            assert set(_kinds(answer)) <= allowed, (domain, question, _kinds(answer))
            factors = next(s for s in answer.consultation_sections if s.kind == "chart_factors")
            for sentence in factors.synthesis_sentences:
                for house in re.findall(
                    r"\b(\d+)(?:st|nd|rd|th)(?= (?:and \d+\w\w )?lord)", sentence.text
                ):
                    assert int(house) in config.houses, (domain, sentence.text)
            periods = next((s for s in answer.consultation_sections if s.kind == "periods"), None)
            for sentence in periods.synthesis_sentences if periods is not None else ():
                assert sentence.text.split(" ", 1)[0] in targets, (domain, sentence.text)
