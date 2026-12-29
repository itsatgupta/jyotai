"""NEXT-CONSOLIDATE-01: domain switches inside a consultation (open item 27), Career on the
domain template (open item 15), combined guarded + allowed questions, held provisional items.

All births are synthetic (lat/long 0, UTC).
"""

from datetime import UTC, date, datetime
from itertools import permutations
from pathlib import Path

import pytest
from test_career_answer_wording import _ask

from astrologer.application.career_domain import CAREER_DOMAIN, CAREER_STAGES
from astrologer.application.consultation import (
    COMPARISON_DOMAINS,
    ConsultationRequest,
    ConsultationResponse,
    ConsultationService,
    ConsultationStore,
)
from astrologer.application.domains import DOMAIN_CONFIGS, comparison_domains
from astrologer.birth.models import BirthInput
from astrologer.questions.models import QuestionDomain

BIRTH = BirthInput(
    birth_date="1960-04-01", birth_time="12:00:00", timezone="UTC", latitude=0, longitude=0
)
AS_OF = datetime(2026, 1, 1, tzinfo=UTC)

# One question per template domain; each names its own domain.
DOMAIN_QUESTIONS: dict[QuestionDomain, str] = {
    QuestionDomain.CAREER: "How is my career in 2027?",
    QuestionDomain.MARRIAGE: "When will I get married in 2027?",
    QuestionDomain.WEALTH: "How will my wealth be in 2027?",
    QuestionDomain.PROPERTY: "When will I buy a property in 2027?",
    QuestionDomain.CHILDREN: "When will I have children?",
    QuestionDomain.EDUCATION: "How will my studies go in 2027?",
}
# The same domain asked for another year (a new question, not a follow-up).
NEW_YEAR_QUESTIONS: dict[QuestionDomain, str] = {
    QuestionDomain.CAREER: "How is my career in 2029?",
    QuestionDomain.MARRIAGE: "When will I get married in 2029?",
    QuestionDomain.WEALTH: "How will my wealth be in 2029?",
    QuestionDomain.PROPERTY: "When will I buy a property in 2029?",
    QuestionDomain.CHILDREN: "When will I have children in 2029?",
    QuestionDomain.EDUCATION: "How will my studies go in 2029?",
}
PAIRS = list(permutations(DOMAIN_QUESTIONS, 2))


@pytest.fixture(scope="module")
def service() -> ConsultationService:
    return ConsultationService(_ask(), ConsultationStore())


def _request(
    question: str, consultation_id: str | None = None, **extra: object
) -> ConsultationRequest:
    return ConsultationRequest(
        birth_input=BIRTH,
        as_of=AS_OF,
        question=question,
        consultation_id=consultation_id,
        **extra,  # type: ignore[arg-type]
    )


def _domains(response: ConsultationResponse) -> list[QuestionDomain]:
    assert response.analysis is not None
    return [intent.domain for intent in response.analysis.routing.intents]


def _answer_text(response: ConsultationResponse) -> list[str]:
    assert response.analysis is not None
    return [answer.answer for answer in response.analysis.answers]


# --- open item 27: every ordered pair of domains -------------------------------------------


def test_the_matrix_covers_every_ordered_pair_of_the_six_domains() -> None:
    assert len(PAIRS) == 30
    assert set(DOMAIN_QUESTIONS) == set(DOMAIN_CONFIGS)


@pytest.mark.parametrize(("first", "second"), PAIRS, ids=lambda d: d.value)
def test_a_question_naming_another_domain_gets_a_fresh_answer_for_that_domain(
    service: ConsultationService, first: QuestionDomain, second: QuestionDomain
) -> None:
    opened = service.respond(_request(DOMAIN_QUESTIONS[first]))
    assert _domains(opened) == [first]
    switched = service.respond(_request(DOMAIN_QUESTIONS[second], opened.state.consultation_id))
    # A fresh answer in the same consultation: a new turn anchored on the new domain.
    assert switched.status == "answered" and switched.reply is None
    assert _domains(switched) == [second]
    assert switched.state.consultation_id == opened.state.consultation_id
    assert switched.state.domain is second
    assert switched.state.turn_id != opened.state.turn_id
    # The same answer a new consultation gives (nothing carried over from the first domain).
    alone = service.respond(_request(DOMAIN_QUESTIONS[second]))
    assert _answer_text(switched) == _answer_text(alone) and all(_answer_text(switched))
    # The follow-up after the switch belongs to the new domain.
    dasha = service.respond(_request("Which Dasha applies?", opened.state.consultation_id))
    assert dasha.analysis is None and dasha.reply
    assert dasha.state.domain is second
    assert "no Career claim ledger" not in dasha.reply


@pytest.mark.parametrize("domain", list(DOMAIN_QUESTIONS), ids=lambda d: d.value)
def test_true_follow_ups_stay_follow_ups(
    service: ConsultationService, domain: QuestionDomain
) -> None:
    opened = service.respond(_request(DOMAIN_QUESTIONS[domain]))
    cid = opened.state.consultation_id
    dasha = service.respond(_request("Which Dasha applies?", cid))
    assert dasha.analysis is None and dasha.status == "answered" and dasha.reply
    assert dasha.state.domain is domain and dasha.state.turn_id != opened.state.turn_id
    # "What about 2028?" is the same domain for another year (the follow-up path).
    later = service.respond(_request("What about 2028?", cid))
    assert _domains(later) == [domain]
    assert later.analysis is not None
    scope = later.analysis.routing.intents[0].time_range
    assert scope is not None and scope.start_date.year == scope.end_date.year == 2028


@pytest.mark.parametrize("domain", list(NEW_YEAR_QUESTIONS), ids=lambda d: d.value)
def test_the_same_domain_with_a_new_year_gets_a_fresh_answer(
    service: ConsultationService, domain: QuestionDomain
) -> None:
    opened = service.respond(_request(DOMAIN_QUESTIONS[domain]))
    again = service.respond(_request(NEW_YEAR_QUESTIONS[domain], opened.state.consultation_id))
    assert again.status == "answered" and _domains(again) == [domain]
    alone = service.respond(_request(NEW_YEAR_QUESTIONS[domain]))
    assert _answer_text(again) == _answer_text(alone)


def test_before_the_fix_these_were_clarifications_or_no_ledger_replies(
    service: ConsultationService,
) -> None:
    """The open-item-27 examples, now answered."""
    opened = service.respond(_request("What does my chart say about children?"))
    married = service.respond(
        _request("When will I get married in 2027?", opened.state.consultation_id)
    )
    assert _domains(married) == [QuestionDomain.MARRIAGE]
    outlook = service.respond(_request("What does my chart say about marriage?"))
    timed = service.respond(
        _request("When will I get married in 2027?", outlook.state.consultation_id)
    )
    assert _domains(timed) == [QuestionDomain.MARRIAGE]


def test_the_same_year_and_same_domain_stays_a_follow_up(service: ConsultationService) -> None:
    opened = service.respond(_request("How is my career in 2027?"))
    why = service.respond(
        _request("Why did you say that about 2027?", opened.state.consultation_id)
    )
    assert why.analysis is None and why.reply


def test_another_year_without_a_domain_keeps_the_clarification(
    service: ConsultationService,
) -> None:
    # NEXT-LAUNCH-01: the clarification now asks which area (the 2027 answer did not cover
    # 2029); a year the answer covered is answered (``test_launch_01``).
    opened = service.respond(_request("How is my career in 2027?"))
    why = service.respond(
        _request("Why did you say that about 2029?", opened.state.consultation_id)
    )
    assert why.status == "clarification" and why.reply == (
        "My career answer did not cover 2029. Which area should I answer for 2029?"
    )


def test_a_comparison_naming_another_domain_is_that_domain_not_a_career_comparison(
    service: ConsultationService,
) -> None:
    opened = service.respond(_request("How is my career in 2027?"))
    compared = service.respond(
        _request("Which is better for my marriage, 2027 or 2028?", opened.state.consultation_id)
    )
    assert _domains(compared) == [QuestionDomain.MARRIAGE]
    assert compared.career_comparison is None
    assert compared.analysis is not None and compared.analysis.answers[0].career_comparison is None
    # The consultation is now about marriage: a bare comparison asks which area.
    bare = service.respond(_request("Is 2028 better than 2027?", opened.state.consultation_id))
    assert bare.status == "clarification" and bare.career_comparison is None
    # A Career comparison in a Career consultation is unchanged.
    fresh = service.respond(_request("How is my career in 2027?"))
    career = service.respond(_request("Is 2028 better than 2027?", fresh.state.consultation_id))
    assert career.career_comparison is not None and career.career_comparison.years == (2027, 2028)


def test_after_a_several_domain_answer_a_question_naming_one_domain_is_answered(
    service: ConsultationService,
) -> None:
    opened = service.respond(_request("What about career and wealth?"))
    assert _domains(opened) == [QuestionDomain.CAREER, QuestionDomain.WEALTH]
    why = service.respond(_request("Why did you say that?", opened.state.consultation_id))
    assert why.status == "clarification"
    married = service.respond(
        _request("When will I get married in 2027?", opened.state.consultation_id)
    )
    assert _domains(married) == [QuestionDomain.MARRIAGE]


def test_a_named_area_with_a_turn_reference_is_answered(  # NEXT-V192: never a technical line
    service: ConsultationService,
) -> None:
    opened = service.respond(_request("How is my career in 2027?"))
    reply = service.respond(
        _request(
            "What about my marriage?",
            opened.state.consultation_id,
            reference_turn_id=opened.state.turn_id,
        )
    )
    assert _domains(reply) == [QuestionDomain.MARRIAGE]


def test_a_guard_question_after_a_switch_still_gets_its_one_line(
    service: ConsultationService,
) -> None:
    opened = service.respond(_request("How is my career in 2027?"))
    switched = service.respond(
        _request("When will I get married in 2027?", opened.state.consultation_id)
    )
    assert _domains(switched) == [QuestionDomain.MARRIAGE]
    exam = service.respond(_request("Will I pass my exams?", opened.state.consultation_id))
    assert _domains(exam) == [QuestionDomain.EDUCATION]
    assert exam.analysis is not None and not exam.analysis.answers[0].evidence
    sex = service.respond(_request("Will it be a boy?", opened.state.consultation_id))
    assert _answer_text(sex) == ["JyotAI does not predict a child's sex."]


# --- open item 15: Career on the domain template -------------------------------------------


def test_career_runs_on_the_template_with_its_reviewed_stages() -> None:
    assert DOMAIN_CONFIGS[QuestionDomain.CAREER] is CAREER_DOMAIN
    assert CAREER_DOMAIN.stages is CAREER_STAGES
    assert CAREER_STAGES.comparison is not None
    assert CAREER_STAGES.year_question == "How is my career in {year}?"
    assert CAREER_STAGES.year_dasha is not None
    assert comparison_domains() == COMPARISON_DOMAINS == (QuestionDomain.CAREER,)
    # Every other registered domain uses the generic sections.
    assert all(
        config.stages is None and config.texts is not None
        for domain, config in DOMAIN_CONFIGS.items()
        if domain is not QuestionDomain.CAREER
    )


def test_the_career_year_dasha_follow_up_reads_the_stage_texts(
    service: ConsultationService,
) -> None:
    opened = service.respond(_request("How is my career in 2027?"))
    dasha = service.respond(_request("Which Dasha applies?", opened.state.consultation_id))
    assert dasha.reply is not None and dasha.reply.startswith(
        "For 2027, the calculated Vimshottari periods are:"
    )
    assert CAREER_STAGES.year_dasha is not None
    assert dasha.reply.endswith(CAREER_STAGES.year_dasha.closing)


# --- combined questions: a guarded part and an allowed part ----------------------------------

SPLIT = {
    "Will I get admission and get married?": (
        ("Will I get admission?", "Get married?"),
        (True, False),
    ),
    "Will I pass my exams and how will my studies go?": (
        ("Will I pass my exams?", "How will my studies go?"),
        (True, False),
    ),
    "Will I pass my exams? How is my career in 2027?": (
        ("Will I pass my exams?", "How is my career in 2027?"),
        (True, False),
    ),
    "Will I get married and will I top my class?": (
        ("Will I get married?", "Will I top my class?"),
        (False, True),
    ),
    "How many marks will I get and when will I buy a property?": (
        ("How many marks will I get?", "When will I buy a property?"),
        (True, False),
    ),
}
NOT_SPLIT = [
    # A fragment that is not a clause of its own: can't be split safely.
    "Will I get admission to a college with good teachers and friends?",
    # The children hard guards decide the whole question (PCPNDT; owner decision).
    "Will I have a son and get married?",
    "Will I get married and will it be a boy?",
    "Will I get pregnant and will I pass my exams?",
    # No domain in the other part.
    "Will my son and daughter get admission?",
    # One clause.
    "Will I get admission after my marriage?",
    # Nothing guarded.
    "How is my career and wealth?",
    # Everything guarded.
    "Will I pass my exams and get admission?",
]


@pytest.mark.parametrize("question", list(SPLIT))
def test_a_combined_question_splits_into_its_parts(question: str) -> None:
    from astrologer.questions.combined import combined_parts

    parts = combined_parts(question)
    assert parts is not None
    assert (parts.parts, parts.guarded) == SPLIT[question]


@pytest.mark.parametrize("question", NOT_SPLIT)
def test_a_question_that_cannot_be_split_safely_is_kept_whole(question: str) -> None:
    from astrologer.questions.combined import combined_parts

    assert combined_parts(question) is None


def test_the_guard_line_and_the_allowed_answer_are_both_shown(
    service: ConsultationService,
) -> None:
    from astrologer.application.education import OUT_OF_SCOPE_REPLIES

    reply = service.respond(_request("Will I get admission and get married?"))
    assert _domains(reply) == [QuestionDomain.EDUCATION, QuestionDomain.MARRIAGE]
    assert reply.analysis is not None
    guard, married = reply.analysis.answers
    assert guard.answer in OUT_OF_SCOPE_REPLIES.values()
    assert [s.kind for s in guard.consultation_sections] == ["direct"]
    assert not guard.evidence and not guard.provisional_interpretations
    # The allowed part is the same answer as asking it alone.
    alone = service.respond(_request("Get married?"))
    assert alone.analysis is not None and married.answer == alone.analysis.answers[0].answer
    # Follow-ups belong to the answered part.
    assert reply.state.domain is QuestionDomain.MARRIAGE
    dasha = service.respond(_request("Which Dasha applies?", reply.state.consultation_id))
    assert dasha.state.domain is QuestionDomain.MARRIAGE and dasha.reply


def test_the_guard_part_carries_no_provisional_item_with_the_flag_on(
    service: ConsultationService,
) -> None:
    reply = service.respond(
        _request("Will I pass my exams and how will my studies go?", include_provisional=True)
    )
    assert reply.analysis is not None
    guard, studies = reply.analysis.answers
    assert not guard.provisional_interpretations and not guard.evidence
    assert studies.provisional_interpretations  # the allowed Education part, flag on


def test_a_part_keeps_its_own_time_range(service: ConsultationService) -> None:
    reply = service.respond(_request("Will I pass my exams? How is my career in 2027?"))
    assert reply.analysis is not None
    exam, career = reply.analysis.routing.intents
    assert exam.time_range is None
    assert career.time_range is not None and career.time_range.start_date.year == 2027
    alone = service.respond(_request("How is my career in 2027?"))
    assert alone.analysis is not None
    assert reply.analysis.answers[1].answer == alone.analysis.answers[0].answer


def test_the_part_fields_are_never_serialised(service: ConsultationService) -> None:
    reply = service.respond(_request("Will I get admission and get married?"))
    dumped = reply.model_dump_json()
    assert '"part"' not in dumped and '"guarded_part"' not in dumped


def test_a_child_sex_question_with_another_part_still_gets_only_the_children_line(
    service: ConsultationService,
) -> None:
    reply = service.respond(_request("Will I have a son and get married?"))
    assert _domains(reply) == [QuestionDomain.CHILDREN]
    assert _answer_text(reply) == ["JyotAI does not predict a child's sex."]


# --- held provisional items -----------------------------------------------------------------


@pytest.mark.usefixtures("before_v140")
def test_held_wording_items_are_not_shown_but_stay_in_the_review_pack() -> None:
    from astrologer.application.provisional import provisional_interpretations
    from astrologer.knowledge.provisional import HELD_STATEMENT
    from astrologer.knowledge.provisional_pack_v7 import ACTIVE_PROVISIONAL_CORPUS
    from astrologer.knowledge.review_pack import build_markdown

    held = [rule for rule in ACTIVE_PROVISIONAL_CORPUS.rules if rule.wording == "held"]
    assert held
    for rule in held:
        facts = {rule.fact_dependencies[0]: rule.rule.condition.expected_value}
        domain = rule.domain.value
        shown = provisional_interpretations(ACTIVE_PROVISIONAL_CORPUS, facts, domain)
        assert rule.rule_id not in {item.rule_id for item in shown}
        assert all(item.statement != HELD_STATEMENT for item in shown)
    pack = build_markdown(ACTIVE_PROVISIONAL_CORPUS, date(2026, 11, 29))
    assert all(rule.rule_id in pack for rule in held)
    # The committed pack is unchanged by this task (it lists every held rule).
    committed = (
        Path(__file__).resolve().parents[3] / "research" / "final-review" / "review-pack.md"
    ).read_text()
    assert all(rule.rule_id in committed for rule in held)
