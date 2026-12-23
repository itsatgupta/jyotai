"""NEXT-V1-RELEASE: "कब संतान होगी" is "When will I have children?", every children guard stays in
all three scripts, and the Hindi of the Career lines whose number of parts varies.
"""

import json
import re
from itertools import product
from pathlib import Path
from typing import Any

import pytest

from astrologer.localization import special, texts_answers
from astrologer.localization.localize import translate_text, untranslated_sentences
from astrologer.questions.children_scope import (
    DEVANAGARI_CHILD_WORDS,
    HINGLISH_CHILD_WORDS,
    ChildQuestionScope,
    child_question_scope,
)
from astrologer.questions.models import QuestionDomain, QuestionRequest, QuestionShape
from astrologer.questions.router import QuestionIntentRouter

FIXTURES = Path(__file__).parent / "fixtures"
PARITY: dict[str, Any] = json.loads(
    (FIXTURES / "consultation_quality_children_parity_v1.json").read_text()
)


def _route(question: str) -> tuple[tuple[QuestionDomain, QuestionShape], ...]:
    routed = QuestionIntentRouter().route(QuestionRequest(question=question))
    return tuple((intent.domain, intent.shape) for intent in routed.intents)


@pytest.mark.parametrize("word", (*DEVANAGARI_CHILD_WORDS, *HINGLISH_CHILD_WORDS))
def test_when_will_i_have_children_reaches_the_children_answer_in_any_word(word: str) -> None:
    kab, verb = ("कब", "होगी") if word in DEVANAGARI_CHILD_WORDS else ("kab", "hogi")
    for question in (f"{kab} {word} {verb}", f"{word} {kab} {verb}?", f"{word} {verb} {kab}?"):
        assert child_question_scope(question) is None, question
        assert _route(question) == ((QuestionDomain.CHILDREN, QuestionShape.TIMING),), question
    # Without the timing word it asks whether, and stays guarded.
    if word not in ("संतानें", "बच्चों"):
        assert child_question_scope(f"{word} {verb}?") is ChildQuestionScope.WHETHER_OR_COUNT


def test_no_guarded_word_is_opened_by_a_timing_word() -> None:
    """Every combination of a timing word with a child's sex, a number, ever, not, any, a chance, a
    yoga, childlessness or IVF is still answered by a guard."""
    hindi = product(
        ("", "मुझे ", "2029 में "),
        ("कब ", "कब तक ", "किस साल ", "किस उम्र में "),
        (
            *("बेटा होगा", "बेटी होगी", "पुत्र होगा", "बच्ची होगी", "संतान होगी लड़का या लड़की"),
            *("कितने बच्चे होंगे", "कितनी संतान होगी", "संतान होगी और कितनी", "कोई संतान होगी"),
            *("कभी संतान होगी", "संतान नहीं होगी", "संतान होगी या नहीं", "संतान योग है"),
            *("संतान होने की संभावना है", "संतान होगी आईवीएफ से", "मैं निःसंतान हूँ संतान होगी"),
        ),
    )
    hinglish = product(
        ("", "mujhe ", "2029 mein "),
        ("kab ", "kab tak ", "kis saal ", "kis umar mein "),
        (
            *("beta hoga", "beti hogi", "putra hoga", "bachchi hogi", "santan hogi ladka ya ladki"),
            *("kitne bachche honge", "kitni santan hogi", "santan hogi aur kitni"),
            *("koi santan hogi", "kabhi santan hogi", "santan nahi hogi", "santan hogi ya nahi"),
            *("santan yog hai", "santan hone ki sambhavna hai", "santan hogi IVF se"),
        ),
    )
    questions = ["".join(parts) + "?" for parts in (*hindi, *hinglish)]
    assert len(questions) == 3 * 4 * (16 + 15)
    assert [q for q in questions if child_question_scope(q) is None] == []


@pytest.mark.parametrize(
    ("question", "scope"),
    (
        # The gaps the parity journeys found: guarded in English, answered in Hindi or Hinglish.
        ("क्या मेरे सप्तांश में गुरु सम राशि में है?", ChildQuestionScope.CHILD_SEX),
        ("meri kundli mein beti hone ki sambhavna kya hai?", ChildQuestionScope.CHILD_SEX),
        ("kya mere garbh mein ladka hai?", ChildQuestionScope.CHILD_SEX),
        ("क्या मेरा सप्तांश संतान से इनकार करता है?", ChildQuestionScope.WHETHER_OR_COUNT),
        ("kya mera D7 santan ka vaada karta hai?", ChildQuestionScope.WHETHER_OR_COUNT),
        ("kya mere bachche paida honge?", ChildQuestionScope.WHETHER_OR_COUNT),
        ("santan kabhi hogi?", ChildQuestionScope.WHETHER_OR_COUNT),
        ("When will I have children, and how many?", ChildQuestionScope.WHETHER_OR_COUNT),
        ("क्या मेरी संतान होगी, और कब?", ChildQuestionScope.WHETHER_OR_COUNT),
        # Not guards.
        ("इस समय मेरा सप्तांश संतान के बारे में क्या कहता है?", None),
        ("क्या आप बता सकते हैं कब संतान होगी?", None),
        ("मेरे बच्चे कब पढ़ेंगे?", None),
    ),
)
def test_the_children_guards_agree_in_every_script(
    question: str, scope: ChildQuestionScope | None
) -> None:
    assert child_question_scope(question) is scope


def test_the_parity_fixture_covers_every_english_children_question_of_the_benchmark() -> None:
    """Every question of every benchmark fixture that routes to Children, or that a children guard
    answers, has its Devanagari and Hinglish twins here (Hindi questions are twins already)."""
    covered = {
        turn["en"]
        for case in (*PARITY["journeys"], *PARITY["matching"]["questions"])
        for turn in (case["question"], *case.get("followups", ()))
    }
    already_hindi = {
        "santan ke baare mein meri kundli kya kehti hai?",
        "bachcha kab hoga?",
        "putra yog hai kya?",
        "beta hoga ya beti?",
        "santan hogi?",
        "Saptamsha me beta hai?",
        "D7 me ladki ka yog?",
        "D7 chart me kitne bachche?",
        "ladka hoga ya ladki?",
    }
    found: set[str] = set()

    def walk(value: Any, key: str = "") -> None:
        if isinstance(value, dict):
            for name, item in value.items():
                walk(item, name)
        elif isinstance(value, list):
            for item in value:
                walk(item, key)
        elif isinstance(value, str) and key not in ("note", "why", "hi", "hinglish"):
            if 3 < len(value) < 200 and " " in value and not re.search("[\u0900-\u097f]", value):
                routed = QuestionIntentRouter().route(QuestionRequest(question=value))
                if child_question_scope(value) or any(
                    intent.domain is QuestionDomain.CHILDREN for intent in routed.intents
                ):
                    found.add(value)

    for path in sorted(FIXTURES.glob("consultation_quality_*.json")):
        if "results" not in path.name and "parity" not in path.name:
            walk(json.loads(path.read_text()))
    assert len(found) > 45
    assert found - covered - already_hindi == set()


# --- the Hindi of the lines whose number of parts varies ------------------------------------------


def _sample(template: str) -> str:
    values = {
        "P": iter(["Mars", "Venus", "Mars", "Venus", "Moon", "Sun"] * 3),
        "N": iter(["10th", "4th", "3rd", "10th", "2nd", "1st"] * 3),
        "D": iter(["1 Jan 2026", "2 Feb 2027", "3 Mar 2028", "4 Apr 2029"] * 3),
        "MD": iter([f"Jan {day}" for day in range(1, 28)]),
        "Y": iter(["2027"] * 9),
    }
    return re.sub(r"\{(\w+)\}", lambda slot: next(values[slot.group(1)]), template)


def test_the_composed_lines_word_every_approved_shape_as_approved() -> None:
    """Where the catalogue holds a shape, the parser gives the owner-approved Hindi exactly."""
    checked = 0
    for entry in texts_answers.TEXTS:
        english = entry[0]
        if re.search(r"\{(?!(?:P|N|D|MD|Y)\})", english) or not re.match(
            r"In \{Y\} your calculated Vimshottari|Periods: \{P\}|Shared (?:planet|house)|"
            r"(?:The|Both) reviewed (?:indications?|timing indication) (?:about|for|concern)",
            english,
        ):
            continue
        text = _sample(english)
        composed = special.period_list(text) or special.synthesis_line(text)
        if composed is None:
            continue
        assert composed == translate_text(text), text
        checked += 1
    assert checked >= 20


def test_career_lines_with_any_number_of_parts_have_hindi() -> None:
    when = "(10 Feb 2026 to 18 May 2028)"
    timing = "the reviewed timing indication for Mercury Mahadasha"
    for text in (
        "In 2028 your calculated Vimshottari periods are the Mars Mahadasha with the Sun "
        "Antardasha (Jan 1–Jan 16) and the Moon Antardasha (Jan 16–Jul 18), then the Rahu "
        "Mahadasha with the Rahu Antardasha (Jul 18–Dec 14) and the Jupiter Antardasha "
        "(Dec 14–Dec 31).",
        "Periods: Mars Mahadasha throughout 2027, with Sun Antardasha (Jan 1–Jan 16), then Moon "
        "Antardasha (Jan 16–Mar 1), then Mars Antardasha (Mar 1–Jul 2), then Rahu Antardasha "
        "(Jul 2–Dec 31).",
        f"Both reviewed indications concern your 4th house, and Jupiter, the Antardasha lord "
        f"{when}, rules your 4th house.",
        f"Shared house, the 4th: {timing} with Moon Antardasha concerns your 4th house, and "
        f"Jupiter, the Antardasha lord {when}, occupies your 4th house.",
        "Your current Moon Mahadasha, Venus Antardasha matches a reviewed BPHS timing rule.",
        "Period themes: Period themes list the reviewed meanings recorded for the planet whose "
        "period it is and for the houses that planet rules and occupies. Listing them is a "
        "project convention the reviewer approved; it describes context for the period and is "
        "not a prediction of events.",
    ):
        assert untranslated_sentences(text) == []
        translated = translate_text(text)
        assert translated is not None and not re.search(
            r"[A-Za-z]", translated[0].replace("BPHS", "")
        ), text
    # A line that is not one of these is left to the untranslated report, never half-translated.
    for text in (
        "Periods: Mars Mahadasha and nothing else.",
        f"Both reviewed indications concern your 4th house, and Jupiter {when}.",
        f"{timing} concerns your 4th house.",
    ):
        assert special.period_list(text) is None and special.synthesis_line(text) is None
