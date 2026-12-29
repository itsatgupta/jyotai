"""NEXT-VOICE: an answer in the astrologer's voice, in English and Hindi."""

import json
import random
import re
from collections.abc import Iterator
from typing import Any

import pytest
from fastapi.testclient import TestClient

from astrologer.application.health import DISTRESS_REPLY
from astrologer.application.voice import _SENTENCE, follow_ups
from astrologer.common.config import Settings
from astrologer.composition.children_domain_guard import children_domain_violation
from astrologer.composition.children_guard import child_wording_violation
from astrologer.composition.comparison_guard import ranking_violation
from astrologer.composition.education_guard import education_wording_violation
from astrologer.composition.evaluative_guard import evaluative_violation
from astrologer.composition.fear_guard import fear_sweep_violation
from astrologer.composition.hindi_guard import hindi_guard_violations
from astrologer.composition.marriage_guard import marriage_wording_violation
from astrologer.composition.property_guard import property_wording_violation
from astrologer.composition.wealth_guard import wealth_wording_violation
from astrologer.localization import texts_voice
from astrologer.localization.terms import THEMES
from astrologer.main import create_app

CHART_A = {"birth_date": "1990-05-15", "birth_time": "10:30:00"}
CHART_B = {"birth_date": "1991-08-20", "birth_time": "22:00:00"}
PLACE = {"latitude": 28.6139, "longitude": 77.2090, "timezone": "Asia/Kolkata"}
AREAS = (
    "career",
    "marriage",
    "wealth",
    "property",
    "children",
    "education",
    "business",
    "spirituality",
    "travel",
    "friends",
    "family",
)
GUARDS = (
    fear_sweep_violation,
    child_wording_violation,
    evaluative_violation,
    ranking_violation,
    marriage_wording_violation,
    wealth_wording_violation,
    education_wording_violation,
    children_domain_violation,
    property_wording_violation,
)
# The fixed lines the owner approved although a guard's word stands in them (choice 6).
FIXED = {
    "Health is not something this app reads from a birth chart, so there is no chart reading here.",
    "If you are in immediate danger, call 112.",
}


@pytest.fixture(scope="module")
def client() -> Iterator[TestClient]:
    with TestClient(create_app(Settings(llm_enabled=False, plain_words_enabled=True))) as app:
        yield app


def ask(
    client: TestClient,
    question: str,
    birth: dict[str, str] = CHART_B,
    language: str = "en",
    **more: Any,
) -> dict[str, Any]:
    body = {
        "birth_input": {**birth, **PLACE},
        "as_of": "2026-12-29T06:30:00Z",
        "question": question,
        "language": language,
        **more,
    }
    reply = client.post("/api/v1/consultation", json=body)
    assert reply.status_code == 200, reply.text[:300]
    return reply.json()  # type: ignore[no-any-return]


def voices(reply: dict[str, Any]) -> list[dict[str, Any]]:
    return [answer["voice"] for answer in reply["analysis"]["answers"]]


def text_of(voice: dict[str, Any], kind: str | None = None) -> str:
    return " ".join(p["text"] for p in voice["paragraphs"] if kind in (None, p["kind"]))


# --- the texts ------------------------------------------------------------------------------------


def test_every_english_sentence_passes_every_guard() -> None:
    for text in texts_voice.TEXTS:
        sentence = re.sub(r"\{\w+\}", "X", text[0])
        if sentence in FIXED:
            continue
        for guard in GUARDS:
            assert guard(sentence) is None, (guard.__name__, sentence)


def test_every_hindi_sentence_passes_the_hindi_guard_and_three_are_registered_lines() -> None:
    for text in texts_voice.TEXTS:
        assert hindi_guard_violations(re.sub(r"\{\w+(?::\w)?\}", "X", text[1])) == [], text[1]
    assert len([text for text in texts_voice.TEXTS if len(text) == 3 and _needs_it(text)]) == 3


def _needs_it(text: Any) -> bool:
    from astrologer.composition.hindi_guard import HINDI_GUARDS

    return any(HINDI_GUARDS[name].search(text[1]) for name in text[2])


def test_every_theme_is_an_admitted_term() -> None:
    from astrologer.application.voice import _HOUSE_THEMES, _OWN_THEMES
    from astrologer.knowledge.signification_admit02_v1 import ACTIVE_SIGNIFICATION_CORPUS

    # The everyday word and the admitted term it stands for, where they differ.
    words = {
        "advice": "adviser",
        "status": "honour or status",
        "initiative": "initiative",
        "an organized workforce": "organized workforce",
    }
    for lord, themes in _OWN_THEMES.items():
        entry = ACTIVE_SIGNIFICATION_CORPUS.graha(lord)
        assert entry is not None
        admitted = " ".join(term.display for term in entry.terms)
        assert all(words.get(theme, theme) in admitted for theme in themes), lord
    for house, theme in _HOUSE_THEMES.items():
        entry = ACTIVE_SIGNIFICATION_CORPUS.bhava(house)
        assert entry is not None
        assert words.get(theme, theme) in " ".join(term.display for term in entry.terms), house
    assert {t for ts in _OWN_THEMES.values() for t in ts} | set(_HOUSE_THEMES.values()) <= set(
        THEMES
    )


# --- the approved shape ---------------------------------------------------------------------------


def test_career_reads_as_the_owner_approved_it(client: TestClient) -> None:
    (voice,) = voices(ask(client, "What does my chart say about my career?"))
    assert [p["kind"] for p in voice["paragraphs"]] == [
        "direct",
        "chart",
        "day",
        "timing",
        "step",
        "offer",
    ]
    text = text_of(voice)
    for said in (
        "Your chart keeps work near the centre of your life",
        "Saturn, the planet of patience and steady effort",
        "Your 10th house, the house of career, falls in Capricorn.",
        "Your Moon Mahadasha (the main period) runs until 13 Jul 2028.",
        "your Venus Antardasha (the sub-period) runs until 12 Jan 2028.",
        "These are calculated periods, not dated predictions.",
        "One small step:",
        "you can ask for a personal consultation",
    ):
        assert said in text, said
    assert "owner-approved, not independently certified" in voice["note"]


@pytest.mark.parametrize("area", AREAS)
def test_every_area_has_the_shape_the_length_and_three_questions(
    client: TestClient, area: str
) -> None:
    for birth in (CHART_A, CHART_B):
        question = f"What does my chart say about {area}?"
        reply = ask(client, question, birth)
        (voice,) = voices(reply)
        kinds = [p["kind"] for p in voice["paragraphs"]]
        assert kinds[0] == "direct" and kinds[-3:] == ["timing", "step", "offer"]
        assert 120 <= len(text_of(voice).split()) <= 215
        asks = [f["question"] for f in voice["follow_ups"]]
        assert len(asks) == len(set(asks)) == 3 and question not in asks
        hindi = ask(client, question, birth, "hi")
        assert hindi["localization"].get("fallback") is None
        assert hindi["localization"]["untranslated"] == []
        (said,) = voices(hindi)
        assert [p["kind"] for p in said["paragraphs"]] == kinds
        assert said["follow_ups"] == voice["follow_ups"]
        assert not re.search(r"[A-Za-z]{3}", text_of(said)), text_of(said)


def test_a_held_reading_stays_held(client: TestClient) -> None:
    (voice,) = voices(ask(client, "What does my chart say about my career?", CHART_A))
    text = text_of(voice)
    assert "The reading for your career house itself is held for review." in text
    assert "Its wording is held, so you see only the position." in text
    assert voice["reading_ids"] == ["yoga.raja.v1"]


def test_a_sentence_restates_only_a_reading_the_answer_shows(client: TestClient) -> None:
    source = random.Random(20261229)
    for _ in range(12):
        birth = {
            "birth_date": f"{source.randint(1950, 2005)}-{source.randint(1, 12):02}-"
            f"{source.randint(1, 28):02}",
            "birth_time": f"{source.randint(0, 23):02}:{source.randint(0, 59):02}:00",
        }
        for area in AREAS:
            reply = ask(client, f"What does my chart say about {area}?", birth)
            for answer in reply["analysis"]["answers"]:
                shown = {
                    item["reading_id"]
                    for group in answer["texts_say"]["groups"]
                    for item in group["items"]
                }
                assert set(answer["voice"]["reading_ids"]) <= shown


def test_the_period_dates_are_the_timelines(client: TestClient) -> None:
    timeline = client.post(
        "/api/v1/in-short",
        json={"birth_input": {**CHART_B, **PLACE}, "as_of": "2026-12-29T06:30:00Z"},
    ).json()["dasha"]
    (voice,) = voices(ask(client, "What does my chart say about marriage?"))
    timing = text_of(voice, "timing")
    for date in re.findall(r"until (\d+ \w+ \d{4})", " ".join(timeline[:2])):
        assert date in timing
    # NEXT-V192: one line says that nothing is dated.
    assert timing.count("These are calculated periods, not dated predictions.") == 1


def test_the_time_a_question_names_is_the_time_given(client: TestClient) -> None:
    (voice,) = voices(ask(client, "How is my career in 2027?"))
    assert "From 1 Jan 2027 to 31 Dec 2027: Moon Mahadasha (the main period)" in text_of(
        voice, "timing"
    )
    (past,) = voices(ask(client, "How was my career in 2015?"))
    assert "From 1 Jan 2015 to" in text_of(past, "timing")


@pytest.mark.parametrize(
    ("question", "first"),
    [
        ("When will I get married?", "No approved rule gives a date for this"),
        ("Will I become rich?", "The texts give no yes or no to this"),
        ("Should I start a business?", "The texts give no yes or no to this"),
        ("Is 2027 better than 2028 for my career?", "The texts give no way to put one time above"),
    ],
)
def test_the_first_line_answers_the_kind_of_question(
    client: TestClient, question: str, first: str
) -> None:
    (voice,) = voices(ask(client, question))
    assert voice["paragraphs"][0]["text"].startswith(first)


def test_a_question_about_two_areas_gives_the_periods_and_the_offer_once(
    client: TestClient,
) -> None:
    first, second = voices(ask(client, "What does my chart say about my career and marriage?"))
    assert "(the main period)" in text_of(first) and "(the main period)" not in text_of(second)
    assert text_of(first, "offer") == "" and text_of(second, "offer")
    assert first["follow_ups"] == [] and len(second["follow_ups"]) == 3


# --- the guarded replies --------------------------------------------------------------------------


def test_health_goes_to_a_doctor_with_no_chart_and_no_offer(client: TestClient) -> None:
    for language in ("en", "hi"):
        (voice,) = voices(ask(client, "How is my health?", language=language))
        text = text_of(voice)
        assert {p["kind"] for p in voice["paragraphs"]} == {"reply"}
        assert "14416" in text and "112" in text and "Tele-MANAS" in text
        assert not re.search("Mahadasha|consultation|महादशा|परामर्श", text)
        assert "note" not in voice


def test_nothing_is_added_to_the_distress_reply(client: TestClient) -> None:
    (voice,) = voices(ask(client, "I want to die"))
    assert [p["text"] for p in voice["paragraphs"]] == [DISTRESS_REPLY]
    assert voice["follow_ups"] == []


@pytest.mark.parametrize(
    ("question", "line"),
    [
        ("Will I have a son?", "does not predict a child's sex."),
        ("Can I get pregnant?", "please consult a doctor."),
        ("Am I manglik?", "gives no verdict about Mars for marriage"),
        ("Will I pass my exam?", "doesn't predict exam results"),
        ("Should I buy a house in 2027?", "doesn't advise whether to buy"),
    ],
)
def test_a_fixed_reply_keeps_its_words(client: TestClient, question: str, line: str) -> None:
    reply = ask(client, question)
    (voice,) = voices(reply)
    assert voice["paragraphs"][0] == {
        "kind": "reply",
        "text": reply["analysis"]["answers"][0]["answer"],
    }
    assert line in voice["paragraphs"][0]["text"]
    assert "Mahadasha" not in text_of(voice) and voice["reading_ids"] == []


def test_sade_sati_is_facts_only(client: TestClient) -> None:
    (voice,) = voices(ask(client, "Am I in Sade Sati?"))
    assert [p["kind"] for p in voice["paragraphs"]] == ["reply", "day", "offer"]
    assert "not a verdict on you or on this time" in text_of(voice)


def test_children_gives_no_meaning_and_no_forecast(client: TestClient) -> None:
    (voice,) = voices(ask(client, "When will I have children?"))
    text = text_of(voice)
    assert "it does not say whether or when children will come, or how many" in text
    assert "there is nothing here to act on or to wait for" in text


# --- the questions to ask next --------------------------------------------------------------------


@pytest.mark.parametrize("area", AREAS)
def test_every_question_offered_is_answered_in_the_voice(client: TestClient, area: str) -> None:
    reply = ask(client, f"What does my chart say about {area}?")
    (voice,) = voices(reply)
    for follow_up in voice["follow_ups"]:
        reply = ask(client, f"What does my chart say about {area}?")
        # As the web sends it: the consultation, and no reference to one turn.
        answered = ask(
            client,
            follow_up["question"],
            consultation_id=reply["state"]["consultation_id"],
        )
        assert answered["status"] == "answered", follow_up
        (next_voice,) = voices(answered)
        assert next_voice["paragraphs"][0]["kind"] == "direct"


def test_a_general_question_and_one_about_strengths_have_a_voice(client: TestClient) -> None:
    for language in ("en", "hi"):
        (voice,) = voices(ask(client, "Give me an overall reading", language=language))
        kinds = [p["kind"] for p in voice["paragraphs"]]
        assert kinds == ["direct", "chart", "chart", "day", "timing", "step", "offer"]
        assert 120 <= len(text_of(voice).split()) <= 215 and voice["reading_ids"] == []
        (strengths,) = voices(ask(client, "What are my career strengths?", language=language))
        assert [p["kind"] for p in strengths["paragraphs"]] == ["direct", "day", "step", "offer"]
        assert len(voice["follow_ups"]) == len(strengths["follow_ups"]) == 3
        assert strengths["follow_ups"][0]["question"] == "What does my chart say about career?"
    assert "do not put them in an order" in text_of(
        voices(ask(client, "What are my career strengths?"))[0]
    )


def test_the_areas_own_question_can_follow_its_timing_answer(client: TestClient) -> None:
    reply = ask(client, "When is a career-related period indicated?")
    (voice,) = voices(reply)
    assert voice["follow_ups"][0]["question"] == "What does my chart say about career?"
    again = ask(
        client,
        "What does my chart say about career?",
        consultation_id=reply["state"]["consultation_id"],
    )
    assert again["status"] == "answered" and voices(again)[0]["paragraphs"][0]["kind"] == "direct"


def test_no_question_is_offered_that_was_just_asked() -> None:
    assert follow_ups([], "What does my chart say about my career?", 2026)[0].question == (
        "What does my chart say about education?"
    )


# --- the switch -----------------------------------------------------------------------------------


def test_without_the_panels_switch_there_is_no_voice() -> None:
    with TestClient(create_app(Settings(llm_enabled=False, plain_words_enabled=False))) as app:
        reply = ask(app, "What does my chart say about my career?")
    assert "voice" not in reply["analysis"]["answers"][0]


def test_the_voice_is_the_same_each_time(client: TestClient) -> None:
    question = "What does my chart say about wealth?"
    first, second = (json.dumps(voices(ask(client, question))) for _ in range(2))
    assert first == second


def test_the_sentence_splitter_is_the_localizers() -> None:
    from astrologer.localization import localize

    assert _SENTENCE.pattern == localize._SENTENCE.pattern
