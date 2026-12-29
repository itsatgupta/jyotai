"""NEXT-V192: questions the domain words alone do not decide (language only, no chart).

* **"X or Y"** ("business or a job?", "work or study abroad?") is one question about one topic, so
  it gets one answer: :func:`either_or` names the areas it weighs.  Two calendar years are a
  comparison of periods and are handled by the router as before.
* **The Dasha running now** ("Which Dasha am I in?") and **a year or month as a whole** ("How will
  next year be for me?") name no area of life: both are answered from the calculated periods.
"""

import re
from typing import Final

from astrologer.questions import devanagari as hi
from astrologer.questions.models import QuestionDomain

_EITHER: Final = re.compile(
    r"\b(?:or|versus|vs\.?|ya|better than)\b|" + hi.words("या", "अथवा", "बनाम")
)
_ABROAD_WITH: Final = frozenset(
    {
        QuestionDomain.TRAVEL,
        QuestionDomain.CAREER,
        QuestionDomain.BUSINESS,
        QuestionDomain.EDUCATION,
    }
)
# Children and health questions have their own fixed answers and are never folded into another.
_ALONE: Final = frozenset({QuestionDomain.CHILDREN, QuestionDomain.HEALTH})


def either_or(
    question: str, domains: tuple[QuestionDomain, ...], left: tuple[QuestionDomain, ...]
) -> tuple[QuestionDomain, ...]:
    """The areas an "X or Y" question weighs, the one its answer is about first; empty when it is
    not such a question.  ``left``: the areas named before the "or"."""
    if len(domains) < 2 or _EITHER.search(question) is None or _ALONE & set(domains):
        return ()
    if QuestionDomain.TRAVEL in domains and set(domains) <= _ABROAD_WITH:
        return (QuestionDomain.TRAVEL,)
    if len(domains) != 2 or not left or set(left) == set(domains):
        return ()
    if set(domains) == {QuestionDomain.BUSINESS, QuestionDomain.CAREER}:
        return (QuestionDomain.BUSINESS, QuestionDomain.CAREER)
    return domains


def before_or(question: str) -> str:
    """The question's words before its first "or"."""
    return _EITHER.split(question, maxsplit=1)[0]


# --- the Dasha running now ------------------------------------------------------------------------

_DASHA: Final = re.compile(
    r"\b(?:maha|antar)?da(?:sh|s)as?\b|"
    + hi.words("दशा", "दशाएँ", "दशाएं", "महादशा", "अंतर्दशा", "अन्तर्दशा")
)
_RUNNING: Final = re.compile(
    r"\b(?:now|current|currently|running|going on|at present|today|am i in|chal|abhi|vartaman)\b|"
    + hi.words(
        "अभी",
        "वर्तमान",
        "इस समय",
        "आजकल",
        "आज",
        "चल",
        "चल रही",
        "चल रहा",
        "फ़िलहाल",
        "फिलहाल",
    )
)


def names_dasha(question: str) -> bool:
    return _DASHA.search(question) is not None


def current_dasha_question(question: str) -> bool:
    """A question that asks which period runs now: complete in itself inside a consultation too."""
    return names_dasha(question) and _RUNNING.search(question) is not None


# --- a year or a month as a whole -----------------------------------------------------------------

_OUTLOOK: Final = re.compile(
    r"\bhow (?:will|is|was|does|do|would)\b|\bhow['’]s\b|"
    r"\bwhat (?:will|does|is|do)\b|\btell me about\b|"
    r"\bfor me\b|\bwill\b.*\b(?:be|go)\b|"
    r"\b(?:kaisa|kaisi|kaise|mere liye|kya hoga|batao|bataiye)\b|"
    + hi.words(
        "कैसा",
        "कैसी",
        "कैसे",
        "मेरे लिए",
        "क्या होगा",
        "क्या रहेगा",
        "बताइए",
        "बताओ",
        "बताएँ",
        "बताएं",
    )
)
_PERIOD: Final = re.compile(
    r"\b(?:this|next|last|coming|upcoming) (?:year|month)\b|\b(?:19|20)\d{2}\b|"
    + "|".join(
        pattern.pattern
        for pattern in (
            hi.THIS_YEAR,
            hi.NEXT_YEAR,
            hi.LAST_YEAR,
            hi.THIS_MONTH,
            hi.NEXT_MONTH,
            hi.LAST_MONTH,
        )
    )
)
_ABOUT_AN_ANSWER: Final = re.compile(
    r"\b(?:why|explain|you|said|mean|compare|better|worse|favou?rable|rank\w*|claim|kyon|kyun)\b|"
    + hi.words("क्यों", "क्यूँ", "क्यूं", "समझाइए", "समझाओ", "कहा", "मतलब", "तुलना", "बेहतर")
)


# The words of a question whose subject is the year itself.  Any other word ("What will the
# weather be in 2027?") names a subject the period cannot answer.
_YEAR_WORDS: Final = frozenset(
    """
    how s what will is was are does do did would can could should may might shall the a an it its be
    been go going look looking like for me my mine myself i we us our in on of and to at with from
    this next last coming upcoming whole entire full year years month months overall general
    generally turn out happen happens hold holds bring brings have has store life future tell say
    says show shows about good great nice big special please chart kundli horoscope there expect
    kaisa kaisi kaise rahega rahegi rahenge hoga hogi honge jayega jaega jayegi jaegi bitega
    beetega mera meri mere mujhe liye saal sal varsh agla agle agli is iss aane aanewala wala wale
    ka ke ki ko mein men me kya batao bataiye mahina mahine poora pura accha achha hai rahne
    कैसा कैसी कैसे रहेगा रहेगी रहेंगे होगा होगी होंगे जाएगा जायेगा जाएगी बीतेगा बीतेगी मेरा मेरी मेरे मुझे लिए
    लिये साल वर्ष सन अगला अगले अगली इस यह ये आने वाला वाले वाली आगामी का के की को में से क्या
    बताइए बताओ बताएँ बताएं बारे महीना महीने पूरा पूरे अच्छा भविष्य जीवन कुंडली है हैं रहने वर्तमान चालू पिछला पिछले
    """.split()
)
_WORD: Final = re.compile(r"[a-z]+|[\u0900-\u0963\u0970-\u097f]+")


def _only_the_year(question: str) -> bool:
    return all(word in _YEAR_WORDS for word in _WORD.findall(question))


_WHAT_ABOUT: Final = re.compile(
    r"(?:and )?(?:what|how) about (?:the )?(?:in )?"
    r"(?:(?:19|20)\d{2}|(?:this|next|coming|upcoming) (?:year|month))\s*\??"
)


def opening_period_question(question: str) -> bool:
    """The same, where no earlier answer gives "What about 2028?" its subject."""
    return period_question(question) or _WHAT_ABOUT.fullmatch(question.strip()) is not None


def period_question(question: str) -> bool:
    """A question about one year or month that names no area ("How will next year be for me?").
    The caller has checked that no area is named."""
    years = set(re.findall(r"\b(?:19|20)\d{2}\b", question))
    return (
        len(years) <= 1
        and _PERIOD.search(question) is not None
        and _OUTLOOK.search(question) is not None
        and _ABOUT_AN_ANSWER.search(question) is None
        and _only_the_year(question)
    )
