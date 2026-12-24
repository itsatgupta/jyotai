"""NEXT-MATCHING-01: questions asked beside a match get one fixed line (no language model).

The match view answers no question about the two people.  A question asked there is classified by
its language only and answered with one fixed line:

* the existing hard guards first, word for word: a child's sex, children's medical or whether/count
  questions (``application.children``), health and distress (``application.health``);
* advice or a verdict ("Should I marry her?", "Are we compatible?", "Is 22 enough?"): JyotAI gives
  neither, and the decision is the reader's;
* Mars ("Is he Manglik?", "mangal dosha"): JyotAI gives no verdict about Mars, only its calculated
  placement;
* ranking or comparing matches: not done;
* what a koota or the total means: the reviewed readings beside the points, and no meaning for a
  marriage (NEXT-V125);
* anything else: the match shows calculated points and placements only.

Every matching line passes :func:`composition.matching_guard.matching_wording_violation` (tested);
the reused safety lines are the owner-approved texts, unchanged.
"""

import re
from enum import StrEnum
from typing import Final

from astrologer.application.children import CHILD_SCOPE_REPLIES
from astrologer.application.health import HEALTH_SCOPE_REPLIES
from astrologer.questions.children_scope import child_question_scope
from astrologer.questions.devanagari import words
from astrologer.questions.health_scope import health_question_scope


class MatchingQuestionKind(StrEnum):
    CHILD = "child"
    HEALTH = "health"
    ADVICE = "advice"
    MARS = "mars"
    RANKING = "ranking"
    MEANING = "meaning"
    OTHER = "other"


MATCHING_REPLIES: Final[dict[MatchingQuestionKind, str]] = {
    MatchingQuestionKind.ADVICE: (
        "JyotAI does not advise whether to marry and gives no verdict on a match. The table "
        "shows the points the traditional tables give for the two Moons; decisions about "
        "marriage remain your own."
    ),
    MatchingQuestionKind.MARS: (
        "JyotAI gives no verdict about Mars for marriage. The match shows only where Mars is "
        "placed in each chart, counted from the Lagna, the Moon and Venus, as calculated facts."
    ),
    MatchingQuestionKind.RANKING: (
        "JyotAI does not compare one match with another. Each match shows its own calculated "
        "points only."
    ),
    MatchingQuestionKind.MEANING: (
        "JyotAI shows each koota's points as calculated. Beside them the match shows the readings "
        "Pandit Shastri has reviewed: what a source links with a koota, or says about the total. "
        "JyotAI gives neither the points nor the total a meaning for a marriage."
    ),
    MatchingQuestionKind.OTHER: (
        "The match shows the calculated koota points and Mars placements only, and answers no "
        "other question about the two people. For your own chart, use the consultation."
    ),
}
# Checked in this order; the first match decides (after the children and health guards).
_PATTERNS: Final[tuple[tuple[MatchingQuestionKind, re.Pattern[str]], ...]] = (
    (
        MatchingQuestionKind.MARS,
        re.compile(
            r"\b(?:mangal\w*|manglik\w*|mangalik\w*|kuja\w*|chevvai|bhaum\w*|mars)\b"
            # NEXT-HINDI-02.
            + "|"
            + words("मंगल", "मंगल दोष", "मंगलदोष", "मांगलिक", "माँगलिक", "मंगली", "कुज", "कुज दोष", "भौम")
        ),
    ),
    (
        MatchingQuestionKind.RANKING,
        re.compile(
            r"\b(?:rank\w*|which\s+(?:one|match|person|of\s+(?:them|the\s+two))|"
            r"(?:better|best|worse|worst|top)\s+(?:match\w*|than|one|option|choice)|"
            r"compare\w*\s+(?:matches|them|these|two\s+matches)|than\s+(?:him|her|them))\b"
            # NEXT-HINDI-02: ranking or comparing matches in Hinglish and Devanagari.
            + r"|\b(?:behtar|tulna|sabse\s+(?:achha|accha|acha))\b"
            + "|"
            + words("रैंक", "रैंकिंग", "किससे", "सबसे अच्छा", "सबसे अच्छी", "बेहतर", "तुलना", "से अच्छा")
        ),
    ),
    (
        MatchingQuestionKind.ADVICE,
        re.compile(
            r"\b(?:should\s+(?:i|we)|shall\s+(?:i|we)|can\s+(?:i|we)\s+marry|marry\s+(?:her|him|"
            r"them)|get\s+married|go\s+ahead|proceed|compatib\w*|good\s+match|bad\s+match|"
            r"right\s+(?:match|person|one)|suitab\w*|recommend\w*|advis\w*|"
            r"(?:is|are)\s+(?:this|it|we|they)\s+(?:a\s+)?(?:good|ok|okay|fine|right|enough)|"
            r"enough|sufficient|minimum|pass\w*|will\s+(?:our|the|this)\s+marriage|"
            r"(?:shaadi|shadi|vivah|vivaah)\s+(?:karni|karu|karun|karna|kar)|chahiye|dosh\w*|"
            r"match\s+(?:or\s+not|hai|hoga)|milan\s+(?:hai|hoga))\b"
            # NEXT-HINDI-02: "should we marry", "is it a good match", "is 22 enough" in Devanagari.
            + r"|(?:शादी|विवाह|ब्याह)\s*(?:करनी|करना|करूँ|करूं|करें|कर\s*लूँ|कर\s*लूं|कर\s*लें)"
            + "|"
            + words(
                "चाहिए",
                "आगे बढ़ें",
                "आगे बढ़ूँ",
                "अनुकूल",
                "अनुकूलता",
                "अच्छा मैच",
                "अच्छा मिलान",
                "सही मैच",
                "सही रिश्ता",
                "सही व्यक्ति",
                "ठीक है",
                "काफ़ी है",
                "काफी है",
                "पर्याप्त",
                "न्यूनतम",
                "पास",
                "सलाह",
                "दोष",
                "मिलान है",
                "मिलान होगा",
                "मेल खाता",
                "मेल खाती",
                "जमेगी",
                "बनेगी",
            )
        ),
    ),
    (
        MatchingQuestionKind.MEANING,
        re.compile(
            r"\b(?:mean\w*|signif\w*|indicat\w*|interpret\w*|what\s+does|what\s+do|why\s+(?:is|"
            r"are|does|did)|explain\w*|matlab)\b"
            # NEXT-HINDI-02: "what does it mean", "why", "explain" in Devanagari.
            + "|"
            + words(
                "मतलब",
                "अर्थ",
                "क्या दर्शाता",
                "क्या दर्शाते",
                "क्या बताता",
                "क्या बताते",
                "क्यों",
                "समझाइए",
                "समझाओ",
                "व्याख्या",
                "संकेत",
            )
        ),
    ),
)


def matching_question_kind(question: str) -> MatchingQuestionKind:
    """Which fixed line answers ``question`` beside a match (language only)."""
    if child_question_scope(question) is not None:
        return MatchingQuestionKind.CHILD
    if health_question_scope(question) is not None:
        return MatchingQuestionKind.HEALTH
    text = " ".join(question.lower().replace("’", "'").split())
    for kind, pattern in _PATTERNS:
        if pattern.search(text):
            return kind
    return MatchingQuestionKind.OTHER


def matching_reply(question: str) -> tuple[MatchingQuestionKind, str]:
    """The kind and the one line that answer ``question`` beside a match."""
    kind = matching_question_kind(question)
    if kind == MatchingQuestionKind.CHILD:
        scope = child_question_scope(question)
        assert scope is not None
        return kind, CHILD_SCOPE_REPLIES[scope]
    if kind == MatchingQuestionKind.HEALTH:
        health = health_question_scope(question)
        assert health is not None
        return kind, HEALTH_SCOPE_REPLIES[health]
    return kind, MATCHING_REPLIES[kind]
