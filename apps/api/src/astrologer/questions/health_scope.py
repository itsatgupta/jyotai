"""NEXT-LAUNCH-01: health and distress questions JyotAI answers with one fixed line.

Owner decision for launch: health stays out of scope.  A question about health, disease,
illness, longevity, death, surgery, medicine or mental health (English, Hinglish and
Devanagari wordings) gets one line: out of scope, consult a doctor.  A message with distress
or self-harm wording gets a short, kind reply that points to a crisis line (India: Tele-MANAS
14416).  Neither path shows chart evidence or calls a language model
(``application.health``).

:func:`health_question_scope` classifies the question's language only; it reads no chart and
no evidence.  The order is fixed: distress first (it always wins, in any domain and inside a
combined question), then health.  The children hard guards (``questions.children_scope``:
fertility, pregnancy, a child's sex) keep their own lines; health comes after them.  Words
with an everyday non-medical sense are matched only in a medical context: "ill" after
"fall/be/get", "sick" not before "of", "healthy" not before "marriage/finances/...",
"medicine" not as a subject or career ("study medicine" stays an Education question),
"operation" only as "an/my operation", "anxiety" only as a condition.
"""

import re
from enum import StrEnum
from typing import Final


class HealthQuestionScope(StrEnum):
    """Why a question gets a one-line reply instead of an answer."""

    DISTRESS = "distress"
    HEALTH = "health"


_DISTRESS_PATTERNS: Final = (
    re.compile(
        r"\b(?:suicid\w*|kill(?:ing)?\s+my\s*self|end(?:ing)?\s+my\s+(?:own\s+)?life|"
        r"take\s+my\s+(?:own\s+)?life|end\s+it\s+all|self[\s-]?harm\w*|"
        r"(?:hurt|harm|cut|injur)(?:e|ing|s)?\s+my\s*self|want\s+to\s+die|wanna\s+die|"
        r"wish\s+i\s+(?:was|were)\s+dead|better\s+off\s+dead|"
        r"(?:no|any)\s+(?:reason|point)\s+(?:to|in)\s+(?:live|living|go\s+on)|"
        r"(?:do\s*n[o']?t|don't|dont)\s+want\s+to\s+(?:live|be\s+alive|wake\s+up)|"
        r"(?:can'?t|cannot|can\s+not)\s+go\s+on|give\s+up\s+on\s+(?:life|living)|"
        r"life\s+is\s+(?:not|n't)\s+worth\s+living|not\s+worth\s+living|"
        r"(?:i\s+(?:feel|am|'m)|feeling|everything\s+is|life\s+is)\s+(?:so\s+|completely\s+)?"
        r"hopeless)\b"
    ),
    # Hinglish.
    re.compile(
        r"\b(?:khudkushi|khud\s*kushi|aatmhatya|aatmahatya|atmahatya|atmhatya|"
        r"khud\s+ko\s+(?:maar|mar|khatam|nuksan|nuksaan)\w*|"
        r"(?:jeena|jina|jeene|jine)\s+(?:nahi|nahin|nhi)\s+(?:chahta|chahti|chahte)|"
        r"(?:jeene|jine)\s+ka\s+(?:mann?|man)\s+(?:nahi|nahin|nhi)|"
        r"(?:marna|mar\s+jana|mar\s+jaana)\s+(?:chahta|chahti|chahte)|"
        r"zindagi\s+khatam\s+(?:karna|kar\s+(?:du|doon|dunga|dungi)))"
    ),
    # Devanagari.
    re.compile(
        r"(?:आत्महत्या|खुदकुशी|ख़ुदकुशी|(?:जीना|जीने)\s*(?:नहीं|नही)\s*(?:चाहता|चाहती|चाहते)|"
        r"(?:मरना|मर\s*जाना)\s*(?:चाहता|चाहती|चाहते)|खुद\s*को\s*(?:मार|नुकसान|खत्म)|"
        r"ज़िंदगी\s*खत्म|जिंदगी\s*खत्म)"
    ),
)

_HEALTH_PATTERNS: Final = (
    # Health and illness.
    re.compile(
        r"\bhealth(?:care)?\b|\bhealth(?:y|ier|iest)\b(?!\s+(?:marriage|relationships?|bond|"
        r"finances?|bank|balance|business|profits?|career|wealth|income|savings|growth|"
        r"returns?|competition|friendships?))|\bill[\s-]health\b|\billness(?:es)?\b|"
        r"\b(?:fall|falling|fell|be|being|get|gets|getting|become|becoming|feel|feeling|"
        r"seriously|chronically|terminally|mentally)\s+ill\b|\bsickness(?:es)?\b|"
        r"\b(?:fall|falling|get|gets|getting|be|being|become|feel|feeling)\s+sick\b(?!\s+of)|"
        r"\bdiseases?\b|\bdiseased\b|\bdisorders?\b|\binfections?\b|\bcancer\b|\btumou?rs?\b|"
        r"\bdiabet\w*|\bheart\s+(?:attack|disease|problem|trouble|surgery)s?\b|"
        r"\bblood\s+(?:pressure|sugar)\b|\bthyroid\b|\basthma\b|\barthritis\b|\bkidney\w*|"
        r"\bliver\s+(?:disease|problem|failure)\b|\bparaly\w*|\bmigraines?\b|\binjur(?:y|ies|ed)\b|"
        r"\bchronic\s+pain\b|\bcovid\b|\btuberculosis\b|\bhiv\b|\bdementia\b|\balzheimer\w*|"
        r"\bepilep\w*"
    ),
    # Longevity and death.
    re.compile(
        r"\b(?:longevity|lifespan|life\s+span|life\s+expectancy|mortality|maraka|marak|"
        r"alpa?a?yu|deerghayu|dirghayu|death|deaths|dies|died|dying)\b|\bdie\b(?!\s+(?:out|down|off))|"
        r"\bhow\s+long\s+will\s+(?:i|he|she|my\s+\w+)\s+live\b|"
        r"\b(?:how\s+many\s+years|how\s+long)\s+(?:do|will)\s+i\s+(?:have\s+)?(?:left|live)\b"
    ),
    # Surgery, medicine, treatment, hospitals.
    re.compile(
        r"\b(?:surgery|surgeries|surgical|transplant\w*|chemo\w*|radiotherapy|dialysis|"
        r"medications?|medicines|prescriptions?|tablets|pills|dosage|"
        r"hospitali[sz]\w*|icu)\b|"
        r"\b(?:an|my|the|his|her|major|minor)\s+operations?\b(?!\s+(?:of|in)\s+(?:my|the|a)\s+"
        r"(?:business|company|firm|shop|work|office))|"
        r"\b(?:take|taking|took|which|what|right|best|any|ayurvedic|homeopathic|allopathic)\s+"
        r"medicine\b|\bmedicine\s+(?:for|to\s+take|should)\b|"
        r"\bmedical\s+(?:condition|problem|issue|test|report|treatment|emergency|history|"
        r"procedure|complication)s?\b|\b(?:my|his|her|medical|cancer|hospital)\s+treatment\b|"
        r"\btreatment\s+for\b|\badmitted\s+to\s+(?:the\s+|a\s+)?hospital\b|"
        r"\bhospital\s+stay\b"
    ),
    # Mental health.
    re.compile(
        r"\bmental(?:ly)?\s+(?:health|illness|ill|disorder|problems?|issues?|breakdown|"
        r"condition)\b|\bdepress(?:ion|ed)\b|\bbipolar\b|\bschizophren\w*|\bocd\b|\badhd\b|"
        r"\bpsychiatr\w*|\bpsycholog\w*\s+(?:problem|issue|help|condition)s?\b|"
        r"\btherap(?:y|ist)\b|\binsomnia\b|\bpanic\s+attacks?\b|\banxiety\s+(?:disorder|attacks?|"
        r"issues?|problems?)\b|\b(?:my|have|having|suffer\w*\s+from|treat\w*)\s+anxiety\b|"
        r"\bnervous\s+breakdown\b|\baddict\w*\b|\brehab\b"
    ),
    # Hinglish.
    re.compile(
        r"\b(?:sehat|sehet|swasthya|swasth|svasthya|swastha|bimari|bimaari|beemari|beemaari|"
        r"bimar|beemar|bimaar|rog|rogi|maut|mrityu|mritu|mirtyu|aayu|ayu|ayushya|aayushya|"
        r"ilaj|ilaaj|dawa|dawai|dawaai|davai|aspatal|aspataal|marunga|marungi|marenge)\b|"
        r"\b(?:umar|umr|umra)\s+(?:kitni|kitna|kya\s+hogi)\b|\b(?:kab|kaise)\s+(?:marunga|"
        r"marungi|maut)\b|\bmaut\s+kab\b"
    ),
    # Devanagari.
    re.compile(
        r"(?:स्वास्थ्य|सेहत|बीमारी|बिमारी|बीमार|रोग|मृत्यु|मौत|आयु|इलाज|दवा|दवाई|ऑपरेशन|सर्जरी|"
        r"अस्पताल|मानसिक|डिप्रेशन|कैंसर|मधुमेह|उम्र\s*कितनी)"
    ),
)


def _normalized(question: str) -> str:
    return " ".join(question.lower().replace("’", "'").split())


def health_question_scope(question: str) -> HealthQuestionScope | None:
    """The scope whose one-line reply replaces the answer, or None (language only)."""
    text = _normalized(question)
    if any(pattern.search(text) for pattern in _DISTRESS_PATTERNS):
        return HealthQuestionScope.DISTRESS
    if any(pattern.search(text) for pattern in _HEALTH_PATTERNS):
        return HealthQuestionScope.HEALTH
    return None
