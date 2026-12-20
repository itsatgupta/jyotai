"""NEXT-TRANSITS-01: transit questions JyotAI answers with one line of calculated fact.

* **Sade Sati** ("Am I in Sade Sati?", "sade saati", "साढ़े साती", "Shani ki dhaiya", "ashtama
  shani", "kantaka shani", "panoti"): Saturn's sign from the Moon, with its dates (the line names
  both Sade Sati and Dhaiya neutrally).
* **Verdict** ("Is Saturn bad for me?", "Is Jupiter's transit good?", "Is Rahu malefic for me?",
  "Shani bhari hai?"): no verdict; the planet's calculated transit.
* **Position** ("Where is Saturn now?", "Jupiter transit", "Shani gochar", "current transit of
  Rahu"): the planet's calculated transit.

A question names its planet (English, Hindi or Sanskrit names); a Sade Sati question is about
Saturn, and a verdict or position question with none named ("Is my transit bad?", "What are my
transits now?") is answered for Saturn.  A question about a Dasha ("Is my Saturn Mahadasha
good?") or a natal placement ("Saturn in my 10th house", "my Saturn's house") is not a transit
question, and nor is a question naming a domain ("Is Mars good for marriage?") unless it says
"transit" or "gochar" outright.  The router sends a transit question to the General domain
only; health, distress and the children guards still win, as everywhere.
:func:`transit_question` reads the question's language only, never a chart.
"""

import re
from dataclasses import dataclass
from enum import StrEnum
from typing import Final

from astrologer.astrology.ephemeris import CelestialBody


class TransitQuestionKind(StrEnum):
    SADE_SATI = "sade_sati"
    VERDICT = "verdict"
    POSITION = "position"


@dataclass(frozen=True)
class TransitQuestion:
    kind: TransitQuestionKind
    body: CelestialBody


_PLANETS: Final[tuple[tuple[CelestialBody, re.Pattern[str]], ...]] = (
    (CelestialBody.SATURN, re.compile(r"\b(?:saturn\w*|shani\w*|sani)\b|शनि")),
    (
        CelestialBody.JUPITER,
        re.compile(r"\b(?:jupiter\w*|guru|brihaspati|brahaspati|vrihaspati)\b|गुरु|बृहस्पति"),
    ),
    (CelestialBody.RAHU, re.compile(r"\brahu\w*\b|राहु")),
    (CelestialBody.KETU, re.compile(r"\bketu\w*\b|केतु")),
    (CelestialBody.MARS, re.compile(r"\b(?:mars|mangal)\b(?!\s*dosh)|मंगल")),
    (CelestialBody.VENUS, re.compile(r"\b(?:venus|shukra|sukra)\b|शुक्र")),
    (CelestialBody.MERCURY, re.compile(r"\b(?:mercury|budh|budha)\b|बुध")),
    (CelestialBody.SUN, re.compile(r"\b(?:sun|surya)\b|सूर्य")),
    (CelestialBody.MOON, re.compile(r"\b(?:moon|chandra|chandrama)\b|चन्द्र|चंद्र")),
)
_SADE_SATI: Final = re.compile(
    r"\bsa+d[eh]?\s*-?\s*sa+th?i\b|\bsadhe\s*sati\b|\bsade\s*saati\b|साढ़े\s*साती|साढे\s*साती|"
    r"साढ़ेसाती|\bdhai+y+a\b|\bdhaiyy?a\b|\bashtama\s+shani\b|\bardh?ashtama\b|"
    r"\bkantaka\s+shani\b|\bpano?ti\b|ढैय्या"
)
_TRANSIT_WORDS: Final = re.compile(
    r"\b(?:transit\w*|gochar\w*|gocara|moving|now|currently|current|right\s+now|at\s+present|"
    r"these\s+days|today|this\s+(?:week|month|year)|abhi|aajkal)\b|गोचर"
)
_VERDICT_WORDS: Final = re.compile(
    r"\b(?:bad|good|malefic|benefic|harmful|dangerous|lucky|unlucky|favou?rable|"
    r"unfavou?rable|auspicious|inauspicious|kharab|bhari|bura|accha|achha|shubh|ashubh|"
    r"afflict\w*|trouble\w*|negative|positive)\b"
)
_NOT_TRANSIT: Final = re.compile(
    r"\b(?:dasha|dasa|mahadasha|mahadasa|antardasha|antardasa|bhukti|period|"
    r"lord|lords|house|houses|bhava|placement|placed|aspect\w*|natal|birth\s+chart|"
    r"navamsa|navamsha|d9|d10|yoga|yogas|nakshatra|retrograde\s+in\s+my|"
    r"exalt\w*|debilitat\w*|in\s+my\s+(?:chart|kundli|kundali))\b|"
    r"\b(?:\d{1,2}(?:st|nd|rd|th)|first|second|third|fourth|fifth|sixth|seventh|eighth|ninth|"
    r"tenth|eleventh|twelfth)\b"
)


_EXPLICIT_TRANSIT: Final = re.compile(r"\b(?:transit\w*|gochar\w*)\b|गोचर")
_DOMAIN_WORDS: Final = re.compile(
    r"\b(?:marri\w*|marry|wedding|spouse|wife|husband|partner|relationship\w*|love|career\w*|"
    r"jobs?|work|business\w*|money|wealth|financ\w*|income|property|children|child|kids?|"
    r"education|studies|study|exams?|travel\w*|friends?|health)\b"
)


def _planet(text: str) -> CelestialBody | None:
    for body, pattern in _PLANETS:
        if pattern.search(text):
            return body
    return None


def transit_question(question: str) -> TransitQuestion | None:
    """The transit question ``question`` asks, or None (language only)."""
    text = " ".join(question.lower().split())
    if _SADE_SATI.search(text):
        return TransitQuestion(TransitQuestionKind.SADE_SATI, CelestialBody.SATURN)
    body = _planet(text)
    transit = _TRANSIT_WORDS.search(text) is not None
    verdict = _VERDICT_WORDS.search(text) is not None
    explicit = _EXPLICIT_TRANSIT.search(text) is not None
    if not explicit and (_NOT_TRANSIT.search(text) or _DOMAIN_WORDS.search(text)):
        # A Dasha, a natal placement, a house, a yoga or a domain ("Is Mars good for marriage?")
        # is not about where a planet is moving, unless the question says "transit" outright.
        return None
    if body is None:
        if explicit:
            kind = TransitQuestionKind.VERDICT if verdict else TransitQuestionKind.POSITION
            return TransitQuestion(kind, CelestialBody.SATURN)
        return None
    if verdict:
        return TransitQuestion(TransitQuestionKind.VERDICT, body)
    if explicit or (transit and re.search(r"\b(?:where|which)\b|कहां|कहाँ", text)):
        return TransitQuestion(TransitQuestionKind.POSITION, body)
    return None
