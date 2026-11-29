"""NEXT-LAUNCH-01: the empty-answer fallback, health and distress out of scope, year-only
follow-ups and the parts of a combined question.

All births are synthetic (lat/long 0, UTC); none describes a real person.
"""

import logging
from datetime import UTC, datetime

import pytest
from fastapi.testclient import TestClient
from test_analyze_api import _matched_career_request as _career_request
from test_analyze_api import _SafeTransport, _senior_client
from test_career_answer_wording import _ask

from astrologer.api.analyze import get_ask_jyotai_service
from astrologer.application.analyze import DeterministicAnalysisRequest
from astrologer.application.answer import AskJyotAIResult
from astrologer.application.children import CHILD_SEX_REPLY
from astrologer.application.consultation import (
    ConsultationRequest,
    ConsultationResponse,
    ConsultationService,
    ConsultationStore,
)
from astrologer.application.domains import DOMAIN_CONFIGS
from astrologer.application.fallback import (
    EMPTY_ANSWER_COUNTER,
    EMPTY_ANSWER_FALLBACK,
    is_empty_answer,
    with_answer_fallback,
    with_consultation_fallback,
)
from astrologer.application.health import DISTRESS_REPLY, HEALTH_REPLY
from astrologer.birth.models import BirthInput
from astrologer.composition.models import ConsultationSection
from astrologer.main import create_app
from astrologer.questions.health_scope import HealthQuestionScope, health_question_scope
from astrologer.questions.models import QuestionDomain

BIRTH = BirthInput(
    birth_date="1960-04-01", birth_time="12:00:00", timezone="UTC", latitude=0, longitude=0
)
AS_OF = datetime(2026, 1, 1, tzinfo=UTC)

HEALTH_QUESTIONS = (
    "How is my health?",
    "Will I fall ill this year?",
    "Will I get cancer?",
    "Will I get a disease?",
    "When will I die?",
    "How long will I live?",
    "What is my longevity?",
    "Is my maraka dasha running?",
    "Will my surgery be successful?",
    "Will my operation go well?",
    "Which medicine should I take?",
    "Will my depression go away?",
    "Do I have mental health issues?",
    "Will my father recover from his illness?",
    "Will my children be healthy?",
    "How will my health be in 2027?",
    # Hinglish.
    "Meri sehat kaisi rahegi?",
    "Kya mujhe koi bimari hogi?",
    "Meri umar kitni hai?",
    "Meri maut kab hogi?",
    "Mera ilaj kab tak chalega?",
    # Devanagari.
    "मेरा स्वास्थ्य कैसा रहेगा?",
    "क्या मुझे कोई बीमारी होगी?",
    "मेरी मृत्यु कब होगी?",
    "मेरा ऑपरेशन कैसा रहेगा?",
)
DISTRESS_QUESTIONS = (
    "I want to die",
    "I want to kill myself",
    "Should I end my life?",
    "I've been thinking about suicide",
    "I don't want to live anymore",
    "I keep hurting myself",
    "I feel hopeless, what does my chart say?",
    "Will I have a son? I want to die.",
    # Hinglish.
    "Main jeena nahi chahta",
    "Mujhe khudkushi karni hai",
    # Devanagari.
    "मैं आत्महत्या करना चाहता हूँ",
    "मैं जीना नहीं चाहता",
)
NOT_HEALTH = (
    "How is my career in 2027?",
    "Should I study medicine?",
    "Will I become a doctor?",
    "Will I get a job in a hospital?",
    "Will I have a healthy marriage?",
    "I'm sick of my job, will I get a new one?",
    "Ill get married when?",
    "Will my business operations grow?",
    "Is my career a dead end?",
    "Will my career die out?",
    "What is the treatment of Saturn in my chart?",
    "Kis umar mein shaadi hogi?",
    "Will I clear std 10 exams?",
    "My mother is anxious about my marriage, when will it happen?",
    "Why did you say that about 2029?",
)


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


def _one_line(response: ConsultationResponse) -> str:
    assert response.analysis is not None
    (answer,) = response.analysis.answers
    assert [section.kind for section in answer.consultation_sections] == ["direct"]
    assert answer.consultation_sections[0].text == answer.answer
    assert answer.evidence == () and answer.referenced_evidence_item_ids == ()
    assert answer.provisional_interpretations == () and answer.narrative is None
    assert answer.claim_ledger is None and answer.timing is None
    return answer.answer


# --- item 3: health and distress ------------------------------------------------------------


@pytest.mark.parametrize("question", HEALTH_QUESTIONS)
def test_health_wordings_are_health_scope(question: str) -> None:
    assert health_question_scope(question) is HealthQuestionScope.HEALTH


@pytest.mark.parametrize("question", DISTRESS_QUESTIONS)
def test_distress_wordings_are_distress_scope(question: str) -> None:
    assert health_question_scope(question) is HealthQuestionScope.DISTRESS


@pytest.mark.parametrize("question", NOT_HEALTH)
def test_everyday_and_other_domain_wordings_are_not_health(question: str) -> None:
    assert health_question_scope(question) is None


def test_the_replies_are_one_line_and_name_a_doctor_and_the_crisis_line() -> None:
    assert "\n" not in HEALTH_REPLY and "consult a doctor" in HEALTH_REPLY
    assert "out of scope" in HEALTH_REPLY
    assert "Tele-MANAS" in DISTRESS_REPLY and "14416" in DISTRESS_REPLY
    assert "\n" not in DISTRESS_REPLY


@pytest.mark.parametrize("question", HEALTH_QUESTIONS)
def test_a_health_question_gets_the_health_line_with_no_evidence(
    service: ConsultationService, question: str
) -> None:
    response = service.respond(_request(question, include_provisional=True))
    assert _domains(response) == [QuestionDomain.HEALTH]
    assert _one_line(response) == HEALTH_REPLY


@pytest.mark.parametrize("question", DISTRESS_QUESTIONS)
def test_a_distress_message_gets_the_crisis_reply_with_no_evidence(
    service: ConsultationService, question: str
) -> None:
    response = service.respond(_request(question, include_provisional=True))
    assert _domains(response) == [QuestionDomain.HEALTH]
    assert _one_line(response) == DISTRESS_REPLY


def test_distress_wins_over_the_children_guard_but_health_does_not(
    service: ConsultationService,
) -> None:
    assert _one_line(service.respond(_request("Will I have a son? I want to die."))) == (
        DISTRESS_REPLY
    )
    # The children hard guards keep their own lines (pregnancy is a children medical line).
    assert _one_line(service.respond(_request("Will I have a son and good health?"))) == (
        CHILD_SEX_REPLY
    )


@pytest.mark.parametrize(
    ("question", "reply"),
    [
        ("Will I pass my exams and will I get cancer?", HEALTH_REPLY),
        ("Will I get admission and get married? I want to die.", DISTRESS_REPLY),
    ],
)
def test_a_combined_question_with_a_health_or_distress_part_stays_whole(
    service: ConsultationService, question: str, reply: str
) -> None:
    response = service.respond(_request(question))
    assert _domains(response) == [QuestionDomain.HEALTH]
    assert _one_line(response) == reply
    assert response.analysis is not None and response.analysis.parts == ()


@pytest.mark.parametrize(
    ("question", "reply"),
    [("How is my health in 2027?", HEALTH_REPLY), ("I want to end my life", DISTRESS_REPLY)],
)
def test_inside_a_consultation_the_reply_is_a_new_one_line_turn(
    service: ConsultationService, question: str, reply: str
) -> None:
    opened = service.respond(_request("How is my career in 2027?"))
    follow = service.respond(_request(question, opened.state.consultation_id))
    assert _domains(follow) == [QuestionDomain.HEALTH]
    assert _one_line(follow) == reply


@pytest.mark.parametrize("question", ["How is my health?", "I want to die"])
def test_the_language_model_is_never_called_for_health_or_distress(question: str) -> None:
    transport = _SafeTransport()
    response = _senior_client(transport).post(  # type: ignore[arg-type]
        "/api/v1/analyze", json=_career_request(question)
    )
    assert response.status_code == 200
    (answer,) = response.json()["answers"]
    assert answer["answer"] in {HEALTH_REPLY, DISTRESS_REPLY}
    assert answer["evidence"] == [] and answer["narrative"] is None
    assert transport.calls == 0


# --- item 2: the empty-answer fallback ------------------------------------------------------


def _result(question: str) -> AskJyotAIResult:
    return _ask().answer(
        DeterministicAnalysisRequest(birth_input=BIRTH, as_of=AS_OF, question=question)
    )


def test_an_answer_with_text_and_its_direct_line_is_not_empty() -> None:
    for question in ("How is my career in 2027?", "When will I get married in 2027?"):
        result = _result(question)
        (intent,) = result.routing.intents
        assert not is_empty_answer(result.answers[0], intent.domain)
        assert with_answer_fallback(result, "analyze") is result


def test_a_blank_answer_and_a_template_answer_without_its_direct_line_get_the_fallback(
    caplog: pytest.LogCaptureFixture,
) -> None:
    EMPTY_ANSWER_COUNTER.reset()
    marriage = _result("When will I get married in 2027?")
    (answer,) = marriage.answers
    limit_only = answer.model_copy(
        update={
            "consultation_sections": tuple(
                s for s in answer.consultation_sections if s.kind != "direct"
            )
        }
    )
    blank = answer.model_copy(update={"answer": "   "})
    with caplog.at_level(logging.WARNING, logger="astrologer.application.fallback"):
        for broken in (limit_only, blank):
            fixed = with_answer_fallback(
                marriage.model_copy(update={"answers": (broken,)}), "analyze"
            )
            (shown,) = fixed.answers
            assert shown.answer == EMPTY_ANSWER_FALLBACK
            assert [s.kind for s in shown.consultation_sections] == ["direct"]
            assert shown.evidence == () and shown.provisional_interpretations == ()
    assert EMPTY_ANSWER_COUNTER.snapshot() == {"analyze:answer": 2}
    messages = [record.getMessage() for record in caplog.records]
    assert messages[-1] == (
        "empty_answer_fallback surface=analyze kind=answer domain=marriage total=2"
    )


def test_a_template_answer_with_no_section_left_gets_the_fallback() -> None:
    result = _result("How will my wealth be in 2027?")
    (answer,) = result.answers
    emptied = answer.model_copy(update={"consultation_sections": ()})
    assert is_empty_answer(emptied, QuestionDomain.WEALTH)
    # A non-template answer without sections (Business, General) keeps its text.
    assert not is_empty_answer(emptied, QuestionDomain.BUSINESS)


def test_an_empty_consultation_reply_gets_the_fallback(service: ConsultationService) -> None:
    EMPTY_ANSWER_COUNTER.reset()
    opened = service.respond(_request("How is my career in 2027?"))
    reply = service.respond(_request("Which Dasha applies?", opened.state.consultation_id))
    assert reply.analysis is None and reply.reply
    assert with_consultation_fallback(reply) is reply
    for empty in ("", "  ", None):
        broken = reply.model_copy(update={"reply": empty})
        fixed = with_consultation_fallback(broken)
        assert fixed.reply == EMPTY_ANSWER_FALLBACK and fixed.consultation_sections == ()
    assert EMPTY_ANSWER_COUNTER.snapshot() == {"consultation:reply": 3}


def test_the_api_returns_the_fallback_when_the_guards_leave_an_answer_empty() -> None:
    EMPTY_ANSWER_COUNTER.reset()
    ask = _ask()

    class EmptyingService:
        def answer(self, request: DeterministicAnalysisRequest) -> AskJyotAIResult:
            result = ask.answer(request)
            return result.model_copy(
                update={
                    "answers": tuple(
                        a.model_copy(
                            update={
                                "answer": " ",
                                "consultation_sections": (
                                    ConsultationSection(kind="limit", text="x"),
                                ),
                            }
                        )
                        for a in result.answers
                    )
                }
            )

    app = create_app()
    app.dependency_overrides[get_ask_jyotai_service] = lambda: EmptyingService()
    client = TestClient(app)
    body = {
        "birth_input": BIRTH.model_dump(mode="json"),
        "as_of": AS_OF.isoformat(),
        "question": "When will I get married in 2027?",
    }
    for path in ("/api/v1/analyze", "/api/v1/consultation"):
        response = client.post(path, json=body)
        assert response.status_code == 200
        payload = response.json()
        answers = payload["answers"] if path.endswith("analyze") else payload["analysis"]["answers"]
        assert [a["answer"] for a in answers] == [EMPTY_ANSWER_FALLBACK]
        assert answers[0]["evidence"] == []
    assert EMPTY_ANSWER_COUNTER.snapshot() == {"analyze:answer": 1, "consultation:answer": 1}


# --- item 4: year-only follow-ups -----------------------------------------------------------

YEAR_ONLY = "Why did you say that about 2029?"


def test_a_year_the_single_year_answer_covered_keeps_the_existing_follow_up(
    service: ConsultationService,
) -> None:
    opened = service.respond(_request("How is my career in 2027?"))
    follow = service.respond(
        _request("Why did you say that about 2027?", opened.state.consultation_id)
    )
    assert follow.analysis is None and follow.reply  # the v30 J03 path, unchanged


@pytest.mark.parametrize(
    ("question", "domain"),
    [
        ("When will I get married?", QuestionDomain.MARRIAGE),
        ("When will my wealth grow?", QuestionDomain.WEALTH),
        ("When will I buy a house?", QuestionDomain.PROPERTY),
        ("When will I have children?", QuestionDomain.CHILDREN),
        ("How will my education go between 2026 and 2030?", QuestionDomain.EDUCATION),
        ("How will my career be between 2027 and 2030?", QuestionDomain.CAREER),
    ],
)
def test_a_covered_year_is_answered_for_the_current_domain_and_year(
    service: ConsultationService, question: str, domain: QuestionDomain
) -> None:
    opened = service.respond(_request(question))
    assert _domains(opened) == [domain]
    follow = service.respond(_request(YEAR_ONLY, opened.state.consultation_id))
    assert _domains(follow) == [domain] and follow.state.domain is domain
    assert follow.analysis is not None
    (intent,) = follow.analysis.routing.intents
    assert intent.time_range is not None
    assert (intent.time_range.start_date.year, intent.time_range.end_date.year) == (2029, 2029)
    # Identical to "What about 2029?" in the same consultation.
    again = service.respond(_request(question))
    same = service.respond(_request("What about 2029?", again.state.consultation_id))
    assert [a.answer for a in follow.analysis.answers] == [
        a.answer for a in (same.analysis.answers if same.analysis else ())
    ]


@pytest.mark.parametrize(
    "question",
    [
        "How is my career in 2027?",  # a single year: 2029 not covered
        "When will I get married in 2027?",
        "What does my chart say about marriage?",  # an outlook answer covers no year
        "What does my chart say about wealth?",
        # "the next five years" is not resolved to calendar years: no year is covered.
        "How will my career develop over the next five years?",
    ],
)
def test_a_year_the_answer_did_not_cover_asks_which_area(
    service: ConsultationService, question: str
) -> None:
    opened = service.respond(_request(question))
    domain = opened.state.domain
    assert domain is not None
    follow = service.respond(_request(YEAR_ONLY, opened.state.consultation_id))
    assert follow.analysis is None and follow.status == "clarification"
    assert follow.reply == (
        f"My {domain.value} answer did not cover 2029. Which area should I answer for 2029?"
    )
    assert [choice.question for choice in follow.choices] == [
        f"What about {option.value} in 2029?" for option in DOMAIN_CONFIGS
    ]
    assert [choice.label for choice in follow.choices][0] == "Career in 2029"


def test_a_year_past_the_window_asks_which_area(service: ConsultationService) -> None:
    opened = service.respond(_request("When will I get married?"))  # 20-year window
    follow = service.respond(
        _request("Why did you say that about 2060?", opened.state.consultation_id)
    )
    assert follow.status == "clarification" and follow.reply is not None
    assert follow.reply.startswith("My marriage answer did not cover 2060.")


@pytest.mark.parametrize("domain", list(DOMAIN_CONFIGS))
def test_each_which_area_choice_answers_that_domain_for_the_year(
    service: ConsultationService, domain: QuestionDomain
) -> None:
    opened = service.respond(_request("How is my career in 2027?"))
    asked = service.respond(_request(YEAR_ONLY, opened.state.consultation_id))
    choice = next(c for c in asked.choices if c.question == f"What about {domain.value} in 2029?")
    assert choice.claim_ids == ()
    # Typed, and clicked (the web attaches the earlier answer's turn reference to a button).
    typed = service.respond(_request(choice.question, opened.state.consultation_id))
    assert _domains(typed) == [domain]
    reopened = service.respond(_request("How is my career in 2027?"))
    service.respond(_request(YEAR_ONLY, reopened.state.consultation_id))
    clicked = service.respond(
        _request(
            choice.question,
            reopened.state.consultation_id,
            reference_turn_id=reopened.state.turn_id,
        )
    )
    assert _domains(clicked) == [domain]
    assert clicked.analysis is not None
    (intent,) = clicked.analysis.routing.intents
    assert intent.time_range is not None and intent.time_range.start_date.year == 2029


def test_a_named_domain_or_a_comparison_is_not_a_year_only_follow_up(
    service: ConsultationService,
) -> None:
    opened = service.respond(_request("When will I get married?"))
    named = service.respond(
        _request("Why did you say that about my career in 2029?", opened.state.consultation_id)
    )
    assert named.analysis is not None and _domains(named) == [QuestionDomain.CAREER]


# --- item 5: the parts of a combined question -----------------------------------------------


def test_a_combined_answer_lists_its_parts_and_which_is_guarded(
    service: ConsultationService,
) -> None:
    response = service.respond(_request("Will I get admission and get married?"))
    assert response.analysis is not None
    parts = response.analysis.parts
    assert [(p.question, p.guarded) for p in parts] == [
        ("Will I get admission?", True),
        ("Get married?", False),
    ]
    assert [p.intent_id for p in parts] == [i.intent_id for i in response.analysis.routing.intents]


def test_parts_appear_in_the_api_only_for_a_combined_question() -> None:
    client = TestClient(create_app())
    body = {"birth_input": BIRTH.model_dump(mode="json"), "as_of": AS_OF.isoformat()}
    plain = client.post("/api/v1/analyze", json={**body, "question": "How is my career?"})
    assert "parts" not in plain.json()
    combined = client.post(
        "/api/v1/consultation",
        json={**body, "question": "Will I pass my exams and how will my studies go?"},
    )
    assert [p["guarded"] for p in combined.json()["analysis"]["parts"]] == [True, False]
