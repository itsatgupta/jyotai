"""NEXT-V192: the questions the owner asked on the live site, and two paraphrases of each.

Every one gets a proper answer or the correct guard, in both languages, on its own and inside a
consultation, with no internal text, no comparison wording out of place, no fact said twice, one
"no dated prediction" line at most, and three sensible questions to ask next.
"""

import random
import re
from collections.abc import Iterator
from typing import Any

import pytest
from fastapi.testclient import TestClient
from owner_questions import CASES, COMPARISON, INTERNAL, NO_DATE, QUESTIONS
from owner_questions import sentences as split
from test_voice import AREAS, CHART_A, CHART_B, ask, text_of, voices

from astrologer.application import friendly
from astrologer.common.config import Settings
from astrologer.composition.hindi_guard import hindi_guard_violations
from astrologer.localization import texts_voice as say
from astrologer.localization.texts_evidence import EVIDENCE_TEXTS, TERMS, reference_hindi
from astrologer.main import create_app


@pytest.fixture(scope="module")
def client() -> Iterator[TestClient]:
    with TestClient(create_app(Settings(llm_enabled=False, plain_words_enabled=True))) as app:
        yield app


def test_there_are_fifteen_questions_and_thirty_paraphrases() -> None:
    assert len(QUESTIONS) == 15 and len(CASES) == 45 == len({q for *_, q in CASES})


def _check(reply: dict[str, Any], want: str, question: str) -> None:
    if want == "friendly":
        assert reply["analysis"] is None and reply["status"] == "clarification"
        assert not INTERNAL.search(reply["reply"])
        assert len(reply["choices"]) == 3
        return
    assert reply["analysis"] is not None, (question, reply["reply"])
    (voice,) = voices(reply)
    text = text_of(voice)
    assert not INTERNAL.search(text), text
    assert not any(line in text for line in COMPARISON), text
    if want == "distress":  # the helplines, and nothing to tap beside them
        assert "14416" in text and voice["follow_ups"] == []
        return
    asks = [f["question"] for f in voice["follow_ups"]]
    assert len(asks) == len(set(asks)) == 3 and question not in asks
    if want == "guard":
        assert voice["paragraphs"][0]["kind"] == "reply"
        assert "Mahadasha" not in text and "महादशा" not in text
        return
    assert voice["paragraphs"][0]["kind"] == "direct"
    (intent,) = reply["analysis"]["routing"]["intents"]
    assert intent["domain"] == ("general" if want in {"dasha", "period"} else want)
    sentences = split(text)
    assert len(sentences) == len(set(sentences)), text
    said = max(sum(text.count(line) for line in lines) for lines in NO_DATE)
    assert said == 1, text


@pytest.mark.parametrize("language", ["en", "hi"])
@pytest.mark.parametrize(("topic", "want", "question"), CASES)
def test_every_question_gets_an_answer_or_its_guard(
    client: TestClient, topic: str, want: str, question: str, language: str
) -> None:
    for birth in (CHART_A, CHART_B):
        fresh = ask(client, question, birth, language)
        _check(fresh, want, question)
        if language == "hi":
            assert fresh["localization"]["untranslated"] == []
            assert fresh["localization"].get("fallback") is None
        # The owner met the technical line inside a consultation, after another answer.
        opened = ask(client, "What does my chart say about property?", birth, language)
        inside = ask(
            client,
            question,
            birth,
            language,
            consultation_id=opened["state"]["consultation_id"],
        )
        _check(inside, want, question)


@pytest.mark.parametrize(
    "follow_up",
    [
        "Why?",
        "Why do you say that?",
        "Explain",
        "Which placement supports this?",
        "What are the limitations?",
        "Which Dasha applies?",
        "Is that better?",
        "Is 2027 better than 2028?",
        "What about next year?",
        "What about the year after that?",
        "What about 2031?",
        "Why did you say that about 2031?",
        "What are my Dasha periods in 2027?",
        "Hello",
        "thanks",
        "क्यों?",
        "धन्यवाद",
        "अगले साल का क्या?",
    ],
)
@pytest.mark.parametrize(
    "first",
    [
        "What does my chart say about family?",
        "What does my chart say about travel?",
        "What does my chart say about career?",
        "What does my chart say about career and marriage?",
        "Which Dasha am I in now?",
        "What are my lucky numbers?",
        "When will I get married?",
    ],
)
def test_no_follow_up_gets_a_technical_line(client: TestClient, first: str, follow_up: str) -> None:
    for language in ("en", "hi"):
        opened = ask(client, first, language=language)
        reply = ask(
            client,
            follow_up,
            language=language,
            consultation_id=opened["state"]["consultation_id"],
        )
        if language == "hi":
            assert reply["localization"]["untranslated"] == [], reply["reply"]
            assert reply["localization"].get("fallback") is None
        shown = reply["reply"] or " ".join(text_of(voice) for voice in voices(reply))
        assert shown and not INTERNAL.search(shown), shown


def test_family_is_read_from_the_fourth_the_second_and_the_moon(client: TestClient) -> None:
    for birth in (CHART_A, CHART_B):
        (voice,) = voices(ask(client, "How is my relationship with my family?", birth))
        text = text_of(voice)
        assert "Your 4th house, the house of home," in text
        assert "Your 2nd house, the house of family and wealth," in text
        assert "the Moon" in text or "The Moon" in text


@pytest.mark.parametrize(
    ("area", "houses"),
    [("business", ("7th", "10th")), ("travel", ("9th", "12th"))],
)
def test_the_natural_houses(client: TestClient, area: str, houses: tuple[str, str]) -> None:
    for birth in (CHART_A, CHART_B):
        (voice,) = voices(ask(client, f"What does my chart say about {area}?", birth))
        for house in houses:
            assert f"your {house} house" in text_of(voice, "chart").lower()


def test_each_planet_has_one_gloss() -> None:
    for planet, (english, hindi) in say.PLANET_WORDS.items():
        named = planet.title()
        for text in say.TEXTS:
            for gloss in re.findall(rf"{named}, the planet of ([^.{{]+?)(?:, sits|\.)", text[0]):
                assert gloss == english, text[0]
        assert hindi in say.RULER[planet].hi


def test_no_hindi_page_says_that_texts_are_in_english(client: TestClient) -> None:
    source = random.Random(192)
    for _ in range(3):
        birth = {
            "birth_date": f"{source.randint(1950, 2005)}-{source.randint(1, 12):02}-"
            f"{source.randint(1, 28):02}",
            "birth_time": f"{source.randint(0, 23):02}:{source.randint(0, 59):02}:00",
        }
        for question in (
            *(f"What does my chart say about {area}?" for area in AREAS),
            "How is my career in 2027?",
            "How was my career in 2015?",
        ):
            block = ask(client, question, birth, "hi", include_provisional=True)["localization"]
            assert block["english_pending_review"] == [] == block["untranslated"], question
            assert block["pending_note"] is None and block["fallback"] is None


def test_the_hindi_of_the_evidence_passes_the_guard() -> None:
    for hindi in (*EVIDENCE_TEXTS.values(), *TERMS.values()):
        assert hindi_guard_violations(hindi) == [], hindi


def test_a_page_reference_is_put_into_hindi() -> None:
    assert reference_hindi("अध्यायः (Dhanesha-phala), verse 9; PDF p. 183 (printed p. 185).") == (
        "अध्यायः, श्लोक 9; PDF पृष्ठ 183 (मुद्रित पृष्ठ 185)."
    )
    assert reference_hindi("verse 9; PDF p. 183") is None
    assert reference_hindi("अध्यायः, an English remark, verse 9") is None


def test_two_years_are_still_compared_as_years(client: TestClient) -> None:
    (voice,) = voices(ask(client, "Is 2027 better than 2028 for marriage?"))
    assert say.BOTH_YEARS.en in text_of(voice)


def test_the_whole_chart_is_a_question_of_its_own(client: TestClient) -> None:
    for question in ("What does my overall chart say about me?", "Tell me about my future"):
        reply = ask(client, question)
        (intent,) = reply["analysis"]["routing"]["intents"]
        assert intent["domain"] == "general", question


@pytest.mark.parametrize("language", ["en", "hi"])
def test_a_salary_question_gets_the_money_guard_and_another_subject_no_year_answer(
    client: TestClient, language: str
) -> None:
    for question in ("What will my exact salary be in 2027?", "मेरा वेतन 2027 में कितना होगा?"):
        reply = ask(client, question, language=language)
        (intent,) = reply["analysis"]["routing"]["intents"]
        assert intent["domain"] == "wealth"
        assert voices(reply)[0]["paragraphs"][0]["kind"] == "reply", question
    for question in ("What will the weather be in 2027?", "2027 में मौसम कैसा रहेगा?"):
        _check(ask(client, question, language=language), "friendly", question)


def test_the_friendly_line_names_the_topics() -> None:
    for topic in ("career", "business", "money", "marriage", "family", "children", "Dasha"):
        assert topic in friendly.UNRECOGNISED
