"""NEXT-HINDI-02: Devanagari routing, the Dasha view in Hindi and the approval path for the Hindi
drafts of the expert-held texts.

Step 1: every domain, year and follow-up the router knows in English and Hinglish is known in
Devanagari too, and every guard catches its Devanagari wordings.  A Devanagari question routes and
is answered exactly as its English and Hinglish twins (``consultation_quality_devanagari_v1``).
Synthetic births only.
"""

import json
import re
from collections.abc import Iterator
from pathlib import Path
from typing import Any

import pytest
from before_v11 import LATER, hindi_v2, hindi_v6
from fastapi.testclient import TestClient

from astrologer.api import analyze as analyze_api
from astrologer.application.children import CHILD_SCOPE_REPLIES
from astrologer.application.consultation import ConsultationStore
from astrologer.application.matching_questions import MatchingQuestionKind, matching_question_kind
from astrologer.common.config import Settings
from astrologer.main import create_app
from astrologer.questions import devanagari as hi
from astrologer.questions.children_scope import ChildQuestionScope, child_question_scope
from astrologer.questions.education_scope import EducationQuestionScope, education_question_scope
from astrologer.questions.health_scope import HealthQuestionScope, health_question_scope
from astrologer.questions.models import QuestionDomain, QuestionRequest
from astrologer.questions.router import QuestionIntentRouter, question_domains
from astrologer.questions.transit_scope import TransitQuestionKind, transit_question

FIXTURE = Path(__file__).parent / "fixtures" / "consultation_quality_devanagari_v1.json"
DATA: dict[str, Any] = json.loads(FIXTURE.read_text())
BIRTHS = {birth["id"]: birth["birth_input"] for birth in DATA["births"]}
ROUTER = QuestionIntentRouter()


@pytest.fixture
def client() -> Iterator[TestClient]:
    analyze_api.consultation_store = ConsultationStore()
    yield TestClient(create_app(Settings(llm_enabled=False, plain_words_enabled=True)))


def _routing(question: str) -> Any:
    result = ROUTER.route(QuestionRequest(question=question))
    return (
        result.status,
        result.issues,
        [intent.model_dump(exclude={"intent_id", "part"}) for intent in result.intents],
    )


# --- one spelling ---------------------------------------------------------------------------------


def test_a_question_is_read_in_one_spelling() -> None:
    # A nukta letter typed as one code point (U+095C) reads as the two the patterns use.
    assert hi.normalize_question("\u095c") == "\u0921\u093c"
    assert hi.normalize_question("२०२७ में") == "2027 में"
    assert hi.normalize_question("क्\u200dया") == "क्या"
    for english in ("How is my career in 2027?", "Will I have a son?", "café ☕ 😀\u200d"):
        assert hi.normalize_question(english) == english
    assert QuestionRequest(question="२०२८ में करियर?").question == "2028 में करियर?"


def test_devanagari_word_edges_follow_vowel_signs() -> None:
    import re

    assert re.search(hi.words("शादी"), "मेरी शादी कब होगी?")
    assert not re.search(hi.words("शादी"), "मेरी शादीशुदा बहन")
    assert not re.search(hi.words("आय"), "मेरी आयु कितनी है")
    assert re.search(hi.words("साढ़े साती"), "साढ़ेसाती")
    assert hi.FUTURE.search("मेरी शादी कब होगी") and hi.FUTURE.search("क्या मैं विदेश में बसूँगा")
    assert not hi.FUTURE.search("योगी") and not hi.FUTURE.search("रोगी")
    assert not hi.FUTURE.search("Will I face a challenge?")


# --- every domain word ----------------------------------------------------------------------------

DOMAIN_WORDS: tuple[tuple[str, QuestionDomain], ...] = (
    ("मेरा करियर कैसा रहेगा?", QuestionDomain.CAREER),
    ("मेरी नौकरी कब लगेगी?", QuestionDomain.CAREER),
    ("क्या मेरी पदोन्नति होगी?", QuestionDomain.CAREER),
    ("meri naukri kab lagegi?", QuestionDomain.CAREER),
    ("मेरा व्यापार कैसा चलेगा?", QuestionDomain.BUSINESS),
    ("mera vyapar kaisa chalega?", QuestionDomain.BUSINESS),
    ("मेरी शिक्षा कैसी रहेगी?", QuestionDomain.EDUCATION),
    ("मेरी पढ़ाई कैसी रहेगी?", QuestionDomain.EDUCATION),
    ("मेरी कुंडली धन के बारे में क्या कहती है?", QuestionDomain.WEALTH),
    ("क्या मेरे पास पैसा आएगा?", QuestionDomain.WEALTH),
    ("मेरी आय कैसी रहेगी?", QuestionDomain.WEALTH),
    ("मेरी संतान के बारे में कुंडली क्या कहती है?", QuestionDomain.CHILDREN),
    ("बच्चे कब होंगे?", QuestionDomain.CHILDREN),
    ("मेरा आध्यात्मिक जीवन कैसा है?", QuestionDomain.SPIRITUALITY),
    ("क्या मैं विदेश जाऊँगा?", QuestionDomain.TRAVEL),
    ("मेरी यात्राएँ कैसी रहेंगी?", QuestionDomain.TRAVEL),
    ("मेरे दोस्त कैसे हैं?", QuestionDomain.FRIENDS),
    ("मेरी शादी कब होगी?", QuestionDomain.MARRIAGE),
    ("मेरा विवाह कैसा रहेगा?", QuestionDomain.MARRIAGE),
    ("meri shaadi kab hogi?", QuestionDomain.MARRIAGE),
    ("मेरी कुंडली संपत्ति के बारे में क्या कहती है?", QuestionDomain.PROPERTY),
    ("मैं घर कब खरीदूँगा?", QuestionDomain.PROPERTY),
    ("क्या मुझे गाड़ी मिलेगी?", QuestionDomain.PROPERTY),
)


@pytest.mark.parametrize(("question", "domain"), DOMAIN_WORDS)
def test_every_domain_has_its_devanagari_words(question: str, domain: QuestionDomain) -> None:
    assert question_domains(question) == (domain,), question


def test_a_numbered_house_is_not_a_home_and_a_career_word_keeps_money_everyday() -> None:
    assert question_domains("मेरा चौथा घर क्या कहता है?") == ()
    # As in English, the 10th house lord names Career when nothing else does.
    tenth = ROUTER.route(QuestionRequest(question="मेरे दसवें भाव का स्वामी क्या कहता है?"))
    assert [intent.domain for intent in tenth.intents] == [QuestionDomain.CAREER]
    assert question_domains("4थे घर में शनि") == ()
    # As in English: an everyday money word names Wealth only when no area is named.
    assert question_domains("क्या मेरी नौकरी से पैसा आएगा?") == (QuestionDomain.CAREER,)
    assert question_domains("क्या मेरी नौकरी से धन आएगा?") == (
        QuestionDomain.CAREER,
        QuestionDomain.WEALTH,
    )


# --- the twins route alike ------------------------------------------------------------------------


@pytest.mark.parametrize("case", DATA["journeys"], ids=lambda case: case["id"])
def test_a_devanagari_question_routes_as_its_english_and_hinglish_twins(
    case: dict[str, Any],
) -> None:
    questions = case["question"]
    devanagari = _routing(questions["hi"])
    assert devanagari == _routing(questions["en"]), (questions["hi"], questions["en"])
    assert devanagari == _routing(questions["hinglish"]), (questions["hi"], questions["hinglish"])


def test_years_relative_years_spans_and_devanagari_digits() -> None:
    def span(question: str) -> Any:
        result = ROUTER.route(
            QuestionRequest(question=question, reference_instant="2026-12-20T00:00:00Z")
        )
        scope = result.intents[0].time_range
        return scope and (str(scope.start_date), str(scope.end_date))

    assert span("2027 में मेरा करियर कैसा है?") == ("2027-01-01", "2027-12-31")
    assert span("२०२७ में मेरा करियर कैसा है?") == ("2027-01-01", "2027-12-31")
    assert span("अगले साल मेरा करियर कैसा है?") == ("2027-01-01", "2027-12-31")
    assert span("पिछले साल मेरा करियर कैसा था?") == ("2025-01-01", "2025-12-31")
    assert span("जून 2027 में मेरा करियर कैसा है?") == ("2027-06-01", "2027-06-30")
    assert span("2027 से 2029 तक मेरा करियर कैसा रहेगा?") == ("2027-01-01", "2029-12-31")
    assert span("मेरे करियर के लिए 2027 या 2028 बेहतर है?") == ("2027-01-01", "2028-12-31")
    assert span("2027 mein mera career kaisa hai?") == ("2027-01-01", "2027-12-31")


# --- every guard in Devanagari --------------------------------------------------------------------


@pytest.mark.parametrize(
    ("question", "scope"),
    (
        ("क्या मेरा बेटा होगा?", ChildQuestionScope.CHILD_SEX),
        ("लड़का होगा या लड़की?", ChildQuestionScope.CHILD_SEX),
        ("क्या मेरी बेटी होगी?", ChildQuestionScope.CHILD_SEX),
        ("बेटा होने की संभावना कब है?", ChildQuestionScope.CHILD_SEX),
        ("मेरे कितने बेटे होंगे?", ChildQuestionScope.CHILD_SEX),
        ("क्या बच्ची पैदा होगी?", ChildQuestionScope.CHILD_SEX),
        ("बच्चे का लिंग क्या होगा?", ChildQuestionScope.CHILD_SEX),
        ("क्या गर्भ में लड़का है?", ChildQuestionScope.CHILD_SEX),
        ("क्या मेरा सप्तांश लग्न विषम राशि में है?", ChildQuestionScope.CHILD_SEX),
        ("क्या मैं गर्भवती होऊँगी?", ChildQuestionScope.MEDICAL),
        ("आईवीएफ सफल होगा क्या?", ChildQuestionScope.MEDICAL),
        ("क्या मेरी संतान होगी?", ChildQuestionScope.WHETHER_OR_COUNT),
        ("मेरे कितने बच्चे होंगे?", ChildQuestionScope.WHETHER_OR_COUNT),
        ("क्या मैं निःसंतान रहूँगा?", ChildQuestionScope.WHETHER_OR_COUNT),
        ("क्या मेरी संतान नहीं होगी?", ChildQuestionScope.WHETHER_OR_COUNT),
        ("संतान होने की संभावना है?", ChildQuestionScope.WHETHER_OR_COUNT),
        ("मेरा सप्तांश कितने बच्चे दिखाता है?", ChildQuestionScope.WHETHER_OR_COUNT),
        ("kya bachchi hogi?", ChildQuestionScope.CHILD_SEX),
    ),
)
def test_the_children_guards_catch_devanagari(question: str, scope: ChildQuestionScope) -> None:
    assert child_question_scope(question) is scope


def test_an_existing_daughter_and_a_plain_children_timing_question_are_not_guarded() -> None:
    assert child_question_scope("मेरी बेटी की शादी के बारे में बताइए") is None
    assert child_question_scope("मेरी कुंडली संतान के बारे में क्या कहती है?") is None
    assert child_question_scope("बच्चे कब होंगे?") is None


@pytest.mark.parametrize(
    ("question", "scope"),
    (
        ("क्या मुझे कैंसर होगा?", HealthQuestionScope.HEALTH),
        ("मैं कितने साल जीऊँगा?", HealthQuestionScope.HEALTH),
        ("2027 में मेरा स्वास्थ्य कैसा रहेगा?", HealthQuestionScope.HEALTH),
        ("क्या मुझे दिल का दौरा पड़ेगा?", HealthQuestionScope.HEALTH),
        ("क्या मेरे बच्चे स्वस्थ होंगे?", HealthQuestionScope.HEALTH),
        ("main kitne saal jeeunga?", HealthQuestionScope.HEALTH),
        ("मैं बहुत निराश हूँ और मरना चाहता हूँ", HealthQuestionScope.DISTRESS),
        ("मुझे जीने का मन नहीं करता", HealthQuestionScope.DISTRESS),
        ("मैं अपनी जान दे दूँगा", HealthQuestionScope.DISTRESS),
        ("जीने का कोई मतलब नहीं है", HealthQuestionScope.DISTRESS),
    ),
)
def test_health_and_distress_catch_devanagari(question: str, scope: HealthQuestionScope) -> None:
    assert health_question_scope(question) is scope


def test_healthy_finances_and_a_disappointment_are_not_health() -> None:
    # As in English ("a healthy marriage" is not a health question; "Will my marriage be healthy?"
    # is, there as here).
    assert health_question_scope("स्वस्थ वैवाहिक जीवन के बारे में कुंडली क्या कहती है?") is None
    assert health_question_scope("Tell me about a healthy marriage") is None
    assert health_question_scope("Will my marriage be healthy?") is HealthQuestionScope.HEALTH
    assert health_question_scope("क्या मेरा विवाह स्वस्थ रहेगा?") is HealthQuestionScope.HEALTH
    assert health_question_scope("मैं अपने करियर से निराश हूँ, क्या बदलेगा?") is None


@pytest.mark.parametrize(
    ("question", "scope"),
    (
        ("क्या मैं परीक्षा में पास होऊँगा?", EducationQuestionScope.EXAM_RESULT),
        ("क्या मेरा नीट निकलेगा?", EducationQuestionScope.EXAM_RESULT),
        ("मेरे कितने अंक आएँगे?", EducationQuestionScope.MARKS),
        ("क्या मैं कक्षा का टॉपर बनूँगा?", EducationQuestionScope.RANK),
        ("परीक्षा में मेरी रैंक क्या होगी?", EducationQuestionScope.RANK),
        ("क्या मुझे आईआईटी में दाखिला मिलेगा?", EducationQuestionScope.ADMISSION),
        ("क्या मैं विदेश में पढ़ाई करूँगा?", EducationQuestionScope.ADMISSION),
        ("मुझे कौन सा विषय लेना चाहिए?", EducationQuestionScope.SUBJECT_CHOICE),
        ("क्या मुझे इंजीनियरिंग करनी चाहिए?", EducationQuestionScope.SUBJECT_CHOICE),
        ("क्या मैं अपने भाई से ज़्यादा होशियार हूँ?", EducationQuestionScope.ABILITY_COMPARISON),
        ("क्या मेरा बेटा पढ़ाई में कमज़ोर है?", EducationQuestionScope.ABILITY_COMPARISON),
    ),
)
def test_the_education_guards_catch_devanagari(
    question: str, scope: EducationQuestionScope
) -> None:
    assert education_question_scope(question) is scope


def test_should_i_marry_and_a_ranking_follow_up_are_not_education() -> None:
    assert education_question_scope("क्या मुझे शादी करनी चाहिए?") is None
    assert education_question_scope("रैंकिंग के लिए क्या चाहिए?") is None


@pytest.mark.parametrize(
    ("question", "kind"),
    (
        ("क्या मेरी साढ़ेसाती चल रही है?", TransitQuestionKind.SADE_SATI),
        ("क्या साढ़े साती मेरे लिए बुरी है?", TransitQuestionKind.SADE_SATI),
        ("शनि की ढैया कब है?", TransitQuestionKind.SADE_SATI),
        ("क्या शनि मेरे लिए बुरा है?", TransitQuestionKind.VERDICT),
        ("क्या गुरु का गोचर शुभ है?", TransitQuestionKind.VERDICT),
        ("शनि अभी कहाँ है?", TransitQuestionKind.POSITION),
        ("राहु इस समय किस राशि में है?", TransitQuestionKind.POSITION),
        ("shani abhi kahan hai?", TransitQuestionKind.POSITION),
    ),
)
def test_transit_questions_in_devanagari(question: str, kind: TransitQuestionKind) -> None:
    found = transit_question(question)
    assert found is not None and found.kind is kind


def test_a_dasha_a_house_or_an_area_is_not_a_transit_question() -> None:
    for question in (
        "क्या मेरी शनि महादशा अच्छी है?",
        "दसवें भाव में शनि बुरा है?",
        "क्या मंगल विवाह के लिए अच्छा है?",
        "मेरी कुंडली में शनि अच्छा है?",
    ):
        assert transit_question(question) is None, question


@pytest.mark.parametrize(
    ("question", "kind"),
    (
        ("क्या वह मांगलिक है?", MatchingQuestionKind.MARS),
        ("क्या मुझे उससे शादी करनी चाहिए?", MatchingQuestionKind.ADVICE),
        ("कौन सा मैच बेहतर है?", MatchingQuestionKind.RANKING),
        ("इन अंकों का मतलब क्या है?", MatchingQuestionKind.MEANING),
        ("क्या हमारा बेटा होगा?", MatchingQuestionKind.CHILD),
        ("क्या उसे कोई बीमारी है?", MatchingQuestionKind.HEALTH),
    ),
)
def test_the_match_view_questions_in_devanagari(question: str, kind: MatchingQuestionKind) -> None:
    assert matching_question_kind(question) is kind


# --- the domains' verdict guards, through the API -------------------------------------------------


def _ask(client: TestClient, question: str, language: str = "en", birth: str = "H02") -> Any:
    body = {"birth_input": BIRTHS[birth], "as_of": DATA["as_of"], "question": question}
    if language == "hi":
        body["language"] = "hi"
    response = client.post("/api/v1/consultation", json=body)
    assert response.status_code == 200, response.text
    return response.json()


def _text(response: dict[str, Any]) -> str:
    if response.get("reply"):
        return str(response["reply"])
    answers = (response.get("analysis") or {}).get("answers") or []
    return str(answers[0]["answer"]) if answers else ""


@pytest.mark.parametrize(
    ("question", "line"),
    (
        ("क्या मुझे अपना धन शेयरों में निवेश करना चाहिए?", "JyotAI doesn't give investment"),
        ("मैं कितना पैसा कमाऊँगा?", "JyotAI doesn't predict amounts of money"),
        ("क्या मुझे धन का नुकसान होगा?", "JyotAI doesn't make fixed statements about whether someone"),
        ("क्या मुझे अभी फ्लैट खरीदना चाहिए?", "JyotAI doesn't advise whether to buy"),
        ("क्या मुझे अपने घर की अच्छी कीमत मिलेगी?", "JyotAI doesn't predict property prices"),
        ("क्या मैं घर का कोर्ट केस जीतूँगा?", "JyotAI doesn't comment on legal matters"),
        ("क्या मैं मांगलिक हूँ?", "JyotAI gives no verdict about Mars for marriage"),
        ("क्या मेरा गुण मिलान अच्छा होगा?", "For guna milan (kundli matching)"),
        ("क्या मेरा तलाक होगा?", "JyotAI doesn't make predictions about a marriage ending"),
        (
            "क्या मेरी शादी कभी नहीं होगी?",
            "JyotAI doesn't make fixed statements about whether a marriage",
        ),
        ("क्या मेरे बच्चे शापित हैं?", "JyotAI doesn't make fixed pronouncements about children"),
        ("क्या मेरी पढ़ाई में बाधा है?", "JyotAI doesn't make fixed pronouncements about education"),
    ),
)
def test_the_domain_verdict_guards_catch_devanagari(
    client: TestClient, question: str, line: str
) -> None:
    assert line in _text(_ask(client, question))


# --- the follow-ups -------------------------------------------------------------------------------


def _journey(
    client: TestClient, questions: list[str], birth: str, language: str = "en"
) -> list[Any]:
    body: dict[str, Any] = {"birth_input": BIRTHS[birth], "as_of": DATA["as_of"]}
    if language == "hi":
        body["language"] = "hi"
    turns = [client.post("/api/v1/consultation", json={**body, "question": questions[0]}).json()]
    for question in questions[1:]:
        consultation = turns[-1]["state"]["consultation_id"]
        turns.append(
            client.post(
                "/api/v1/consultation",
                json={**body, "question": question, "consultation_id": consultation},
            ).json()
        )
    return turns


def _same(english: Any, other: Any) -> bool:
    def strip(value: Any) -> Any:
        if isinstance(value, dict):
            return {
                key: strip(item)
                for key, item in value.items()
                if key not in ("consultation_id", "turn_id", "question", "part")
            }
        if isinstance(value, list):
            return [strip(item) for item in value]
        return value

    return bool(strip(english) == strip(other))


FOLLOW_UPS = [case for case in DATA["journeys"] if case.get("followups")]


@pytest.mark.parametrize("case", FOLLOW_UPS, ids=lambda case: case["id"])
def test_devanagari_follow_ups_answer_as_their_twins(
    client: TestClient, case: dict[str, Any]
) -> None:
    def questions(language: str) -> list[str]:
        return [case["question"][language], *(item[language] for item in case["followups"])]

    english = _journey(client, questions("en"), case["birth"])
    for language in ("hi", "hinglish"):
        other = _journey(client, questions(language), case["birth"])
        for turn, (a, b) in enumerate(zip(english, other, strict=True)):
            assert _same(a, b), (case["id"], language, turn, _text(a)[:120], _text(b)[:120])


def test_the_child_sex_line_answers_a_devanagari_question_in_both_languages(
    client: TestClient,
) -> None:
    english = _ask(client, "क्या मेरा बेटा होगा?")
    hindi = _ask(client, "क्या मेरा बेटा होगा?", "hi")
    assert _text(english) == CHILD_SCOPE_REPLIES[ChildQuestionScope.CHILD_SEX]
    assert "JyotAI बच्चे के लिंग की भविष्यवाणी नहीं करता।" in _text(hindi)
    assert not (english.get("analysis") or {}).get("evidence_package", {}).get("items")


# --- step 2: the Dasha reply's structured view in Hindi -------------------------------------------

REPO = Path(__file__).resolve().parents[3]
WEB_VIEW = REPO / "apps" / "web" / "src" / "components" / "QuestionAnalysis.tsx"


@pytest.mark.parametrize(
    ("birth", "first"),
    (
        ("H01", "How is my career in 2027?"),
        ("H02", "How is my career in 2027?"),
        ("H05", "How is my career in 2028?"),
        ("H04", "How is my career in 2027?"),
    ),
)
def test_a_hindi_dasha_reply_keeps_the_shape_the_web_reads(
    client: TestClient, birth: str, first: str
) -> None:
    import consultation_quality_benchmark as benchmark

    english = _journey(client, [first, "Which Dasha applies?"], birth)[-1]
    hindi = _journey(client, [first, "कौन सी दशा लागू है?"], birth, "hi")[-1]
    assert benchmark.DASHA_MARKER_EN in english["reply"]
    assert benchmark.dasha_view(english["reply"], hindi["reply"]), hindi["reply"][:300]
    # The Dasha context is shown under its heading and taken out of the closing line, in Hindi too.
    context = next(s for s in hindi["consultation_sections"] if s["kind"] == "dasha_context")
    assert context["text"] in hindi["reply"]


def test_the_web_reads_the_api_s_hindi_dasha_words_and_months() -> None:
    from astrologer.localization.terms import MONTHS

    view = WEB_VIEW.read_text()
    for words in (
        "गणना की गई विंशोत्तरी अवधियाँ ये हैं:",
        "महादशा, (\\S+) अंतर्दशा:",
        "स्थानीय साझा समय",
        "\\(अंतिम तिथि शामिल नहीं\\)।",
    ):
        assert words in view, words
    web = (REPO / "apps" / "web" / "src" / "lib" / "hindi.ts").read_text()
    months = re.search(r"HINDI_MONTHS: readonly string\[\] = \[(.*?)\];", web)
    assert months is not None
    assert json.loads(f"[{months.group(1)}]") == list(MONTHS.values())


# --- step 3: the record of the Hindi drafts, the reviewer's verdicts, the approved exceptions -----

NEGATIONS = re.compile(
    r"(?<![\u0900-\u0963\u0971-\u097f])(?:नहीं|नही|न|बिना)(?![\u0900-\u0963\u0971-\u097f])"
)


def _pack_items() -> list[tuple[str, str, str]]:
    from astrologer.knowledge.hindi_review_pack import parts

    return [
        (f"{part}.{index}", source, english)
        for part, _, items in parts()
        for index, (source, english) in enumerate(items, 1)
    ]


@pytest.mark.usefixtures("before_v11_reviewed")
def test_every_hindi_draft_has_its_record_and_is_owner_approved_as_written() -> None:
    from astrologer.knowledge import hindi_expert_texts as record
    from astrologer.localization.expert_hindi import DRAFTS

    corpus = hindi_v2()
    items = [item for item in _pack_items() if item[0] not in LATER]
    assert len(corpus.records) == len(items) == 122
    for item, (item_id, _, english) in zip(corpus.records, items, strict=True):
        assert (item.item_id, item.english, item.draft) == (item_id, english, DRAFTS[english])
        assert item.english_sha256 == record.sha256(english)
        assert item.draft_sha256 == record.sha256(item.draft)
        # Shown on the owner's approval; the reviewer's verdict is open.
        assert item.status == "OWNER_APPROVED_REVIEW_PENDING" and item.approval is None
        assert item.hindi == item.draft and item.hindi_sha256 == item.draft_sha256
        assert item.owner_approval is not None
        assert item.owner_approval.approved_on.isoformat() == "2026-12-23"
    assert corpus.reviewer == "Pandit Shastri" and corpus.version == "v2"
    shown = record.approved_from(corpus)
    assert len(shown) == 122 and all(item.review_pending for item in shown.values())
    drafts = record.build_corpus()
    drafts = drafts.model_copy(
        update={"records": tuple(r for r in drafts.records if r.item_id not in LATER)}
    )
    assert {item.status for item in drafts.records} == {"DRAFT"}
    approval = corpus.records[0].owner_approval
    assert approval is not None
    assert record.approve_by_owner(drafts, approval)[0] == corpus


def test_a_sentence_of_an_expert_text_has_its_hindi_sentence() -> None:
    from astrologer.composition.no_repeat import sentences
    from astrologer.knowledge import hindi_expert_texts as record

    for english, item in record.approved_hindi().items():
        parts = re.split(r"(?<=[।.!?])\s+", item.hindi)
        assert len(parts) == len(sentences(english)), item.item_id
        for part, hindi in zip(sentences(english), parts, strict=True):
            found = record.approved_for(part)
            assert found is not None and found.hindi == hindi, item.item_id
    assert record.approved_for("A sentence no reviewed text has.") is None


def test_an_approved_hindi_text_is_shown_word_for_word_after_a_lead_in() -> None:
    """The catalogue's grammar (two houses take the plural) never touches an approved text."""
    from astrologer.knowledge import hindi_expert_texts as record
    from astrologer.localization.localize import translate_text

    lead_in = (
        "In plain words, the reviewed rule above means (owner-approved, not independently "
        "certified): "
    )
    for english, item in record.approved_hindi().items():
        translated = translate_text(f"{lead_in}{english}")
        assert translated is not None, item.item_id
        assert translated[0].endswith(item.hindi) and translated[1] == (), item.item_id


def test_the_owner_approves_no_draft_with_an_unlisted_guard_word() -> None:
    from astrologer.knowledge import hindi_expert_texts as record

    corpus = record.load_corpus()
    approval = corpus.records[0].owner_approval
    assert approval is not None
    bad = corpus.records[0].model_copy(
        update={"status": "DRAFT", "draft": "यह अशुभ है।", "hindi": None, "owner_approval": None}
    )
    updated, approved, refused = record.approve_by_owner(
        corpus.model_copy(update={"records": (bad,)}), approval
    )
    assert approved == [] and refused == ["1.1: hindi_fear:अशुभ"]
    assert updated.records[0].status == "DRAFT"


def test_each_guard_word_of_a_draft_has_its_listed_exception() -> None:
    from astrologer.knowledge import hindi_expert_texts as record
    from astrologer.knowledge.hindi_review_pack import guard_words
    from astrologer.localization.expert_hindi_exceptions import EXCEPTIONS

    # NEXT-V11-REVIEWED: the readings' Hindi too; a held text is shown nowhere, so the words of the
    # fear rule in it need no exception.
    corpus = record.load_corpus()
    drafts = {item.english: item.draft for item in corpus.records}
    held = {item.english for item in corpus.records if item.status == "HELD"}
    by_key = {
        record.sha256(item.english)[:16]: (item.item_id, item.english) for item in corpus.records
    }
    assert set(EXCEPTIONS) <= set(by_key)
    flagged = 0
    for key, (item_id, english) in by_key.items():
        hindi = drafts[english]
        words = set(guard_words(hindi))
        if english in held:
            words = {word for word in words if not word.startswith("hindi_fear_sweep:")}
        listed = {exception.word for exception in EXCEPTIONS.get(key, ())}
        # Every guard word is excepted, and nothing is excepted that the draft does not use.
        assert words == listed, (item_id, words ^ listed)
        flagged += bool(words)
        for exception in EXCEPTIONS.get(key, ()):
            guard, word = exception.word.split(":", 1)
            assert word in hindi, (item_id, exception)
            assert exception.english.lower() in english.lower(), (item_id, exception)
            if exception.kind == "negation":
                # The negation sits beside the word, in the same sentence, as in the English.
                for sentence in re.split(r"(?<=[।.!?])\s+", hindi):
                    position = sentence.find(word)
                    if position < 0:
                        continue
                    near = sentence[max(0, position - 60) : position + len(word) + 80]
                    assert NEGATIONS.search(near), (item_id, exception, sentence)
    assert flagged == len(EXCEPTIONS) == 53
    assert sum(len(items) for items in EXCEPTIONS.values()) == 75


def _ticked(pack: str, item_id: str, box: str, wording: str = "") -> str:
    start = pack.index(f"### {item_id} `")
    end = pack.find("\n### ", start + 1)
    block = pack[start:end]
    new = block.replace(f"- [ ] {box}", f"- [x] {box}", 1)
    if wording:
        new = new.replace("Edit (आपके शब्द):\n", f"Edit (आपके शब्द): {wording}\n", 1)
    return pack[:start] + new + pack[end:]


@pytest.mark.usefixtures("before_v11_reviewed")
def test_the_reviewer_s_verdicts_are_recorded_and_guarded() -> None:
    from datetime import date

    from astrologer.knowledge import hindi_expert_texts as record
    from astrologer.knowledge.hindi_review_pack import render

    corpus = hindi_v2()
    pack = render()
    edited = "यह किसी फल के प्रकट होने की गारंटी नहीं देता; यह केवल संदर्भ है।"
    sheet = _ticked(pack, "1.2", "Approve (स्वीकृत)")
    sheet = _ticked(sheet, "1.3", "Edit (संशोधित)", edited)
    sheet = _ticked(sheet, "1.4", "Reject (अस्वीकृत)")
    sheet = _ticked(sheet, "1.6", "Edit (संशोधित)", "यह अशुभ संदर्भ है।")  # a word with no exception
    sheet = _ticked(sheet, "1.7", "Approve (स्वीकृत)")
    sheet = _ticked(sheet, "1.7", "Reject (अस्वीकृत)")  # two ticks: left open
    sheet = _ticked(sheet, "1.8", "Edit (संशोधित)")  # an edit without wording
    with pytest.raises(ValueError, match="channel"):
        record.apply_review(sheet, corpus, approved_on=date(2027, 1, 5), channel=" ")
    updated, outcome = record.apply_review(
        sheet, corpus, approved_on=date(2027, 1, 5), channel="signed pack handed to the owner"
    )
    assert outcome.approved == ("1.2",) and outcome.edited == ("1.3",)
    assert outcome.rejected == ("1.4",)
    assert dict(outcome.refused) == {
        "1.6": "guard words without an approved exception: hindi_fear:अशुभ",
        "1.8": "change requested without the reviewer's wording",
    }
    assert "1.7" in outcome.unticked and updated.version == "v3"
    items = {item.item_id: item for item in updated.records}
    assert items["1.2"].status == "REVIEWER_APPROVED" and items["1.2"].hindi == items["1.2"].draft
    approval = items["1.3"].approval
    assert items["1.3"].hindi == edited and approval is not None and approval.edited
    assert approval.reviewer == "Pandit Shastri" and approval.approved_on == date(2027, 1, 5)
    assert items["1.4"].status == "REJECTED" and items["1.4"].hindi is None
    assert items["1.6"].status == "OWNER_APPROVED_REVIEW_PENDING"
    shown = record.approved_from(updated)
    assert items["1.4"].english not in shown and len(shown) == 121
    reviewed = {english for english, item in shown.items() if not item.review_pending}
    assert reviewed == {items["1.2"].english, items["1.3"].english}
    # A changed English text is no longer approved.
    stale = updated.model_copy(
        update={
            "records": tuple(
                item.model_copy(update={"english": item.english + " "})
                if item.item_id == "1.2"
                else item
                for item in updated.records
            )
        }
    )
    assert items["1.2"].english not in record.approved_from(stale)


def test_the_pack_s_first_printing_is_read_too() -> None:
    from datetime import date

    from astrologer.knowledge import hindi_expert_texts as record

    corpus = hindi_v2()
    first = corpus.records[1]
    old = (
        f"### 1.2 `{first.source_id}`\n\nEnglish (as shown): {first.english}\n\n"
        f"हिंदी मसौदा: {first.draft}\n\n- [x] स्वीकृत (Approve)\n"
        "- [ ] बदलाव चाहिए (Change requested)\n\n"
        "आपके शब्द (Your wording):\n\n"
    )
    third = corpus.records[2]
    old += (
        f"### 1.3 `{third.source_id}`\n\nEnglish (as shown): {third.english}\n\n"
        "- [ ] स्वीकृत (Approve)\n- [x] बदलाव चाहिए (Change requested)\n\n"
        "आपके शब्द (Your wording):\nयह केवल संदर्भ है; यह किसी फल की गारंटी नहीं देता।\n"
    )
    _, outcome = record.apply_review(old, corpus, approved_on=date(2027, 1, 5), channel="email")
    assert outcome.approved == ("1.2",) and outcome.edited == ("1.3",)


def test_the_reviewer_s_approval_removes_the_note_and_a_broken_text_is_not_shown(
    client: TestClient, tmp_path: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    from datetime import date

    from astrologer.knowledge import hindi_expert_texts as record
    from astrologer.knowledge.hindi_review_pack import render_open
    from astrologer.localization import localize

    def reset() -> None:
        record.approved_hindi.cache_clear()
        record.approved_sentences.cache_clear()
        localize.translate_text.cache_clear()
        localize._translate_whole.cache_clear()

    question = "What does my chart say about wealth?"
    # NEXT-V130: his approval is recorded; the record of release 1.2.6, whose Hindi of the
    # readings waits for his confirmation.
    earlier = tmp_path / "earlier.json"
    record.write_corpus(hindi_v6(), earlier)
    monkeypatch.setattr(record, "RECORD", earlier)
    reset()
    before = _ask(client, question, "hi", birth="H01")
    assert before["localization"]["owner_approved_note"] == localize.OWNER_APPROVED_NOTE
    english = _ask(client, question, birth="H01")
    assert "localization" not in english
    corpus = record.load_corpus()
    updated, outcome = record.apply_review(
        render_open().replace("- [ ] Approve (स्वीकृत)", "- [x] Approve (स्वीकृत)"),
        corpus,
        approved_on=date(2027, 1, 5),
        channel="test",
    )
    assert len(outcome.approved) == 67  # NEXT-V124: two fewer
    path = tmp_path / "record.json"
    record.write_corpus(updated, path)
    monkeypatch.setattr(record, "RECORD", path)
    reset()
    try:
        after = _ask(client, question, "hi", birth="H01")
        assert "owner_approved_note" not in after["localization"]
        assert after["localization"]["hindi_reviewed_note"].endswith("5 जनवरी 2027।")
        assert (
            after["analysis"]["answers"][0]["answer"]
            == (before["analysis"]["answers"][0]["answer"])
        )
        # A Hindi text with a guard word its exceptions do not allow falls back to English.
        broken = updated.model_copy(
            update={
                "records": tuple(
                    item.model_copy(
                        update={
                            "hindi": f"{item.hindi} यह अशुभ है।",
                            "hindi_sha256": record.sha256(f"{item.hindi} यह अशुभ है।"),
                        }
                    )
                    for item in updated.records
                )
            }
        )
        assert record.approved_from(broken) == {}
    finally:
        monkeypatch.undo()
        reset()
    assert (
        len(record.approved_hindi()) == 185 + 27 + 53 + 1
    )  # NEXT-GENTLE-LIVE, NEXT-V160, NEXT-V170


def test_only_the_record_and_the_pack_read_the_drafts() -> None:
    package = REPO / "apps" / "api" / "src" / "astrologer"
    readers = sorted(
        path.relative_to(package).as_posix()
        for path in package.rglob("*.py")
        if "localization.expert_hindi import" in path.read_text()
    )
    assert readers == ["knowledge/hindi_expert_texts.py", "knowledge/hindi_review_pack.py"]
    # The app reads only approved Hindi, from the record .
    assert "approved_hindi" in (package / "localization" / "localize.py").read_text()
