"""NEXT-HINDI-02: the Hindi (Devanagari) words the router, the guards and the follow-ups know.

Routing reads the question's language only and never depends on the reply's language: a
question in Devanagari, in Hinglish (Latin script) or in English routes alike.  This module holds
the Devanagari vocabulary in one place (each word an explicit, tested entry, no language model):

* :func:`normalize_question`: Unicode NFC (a nukta letter typed as one code point, "ड़" U+095C,
  reads as the two the patterns use), Devanagari digits as Western digits ("२०२७" is 2027), and
  zero-width joiners next to Devanagari removed.  Applied to every question an endpoint receives,
  so every pattern sees one spelling; English text is unchanged by it.
* :func:`words`: an alternation with Devanagari word edges.  Python's ``\\b`` does not work for
  Hindi: a vowel sign ("ी" in "शादी") is not a word character, so ``\\bशादी\\b`` never matches.
  An edge here is "no Devanagari letter or sign on that side".
* The shared pieces: years ("2027 में"), relative years and months ("अगले साल"), the question
  words (कब, क्यों, चाहिए, कैसा), future verbs ("होगा", "रहेगी", "बसूँगा"), comparisons ("बेहतर",
  "या"), ordinals and numbered houses ("चौथे घर" is a house of the chart, not a home).

Every list says which English or Hinglish word it mirrors; the modules that use them keep their
own English patterns unchanged.
"""

import re
import unicodedata
from typing import Final

DEV: Final = "\u0900-\u097f"
"""The Devanagari block (letters, vowel signs, virama, nukta, digits, danda)."""
LETTERS: Final = "\u0900-\u0963\u0971-\u097f"
"""Its letters and signs: the block without the danda (।, ॥), the digits and the abbreviation
sign, so a word just before a danda ("कब होगी।") is a whole word."""
B: Final = rf"(?<![{LETTERS}])"
"""A Devanagari word's start: no Devanagari letter or sign before it."""
E: Final = rf"(?![{LETTERS}])"
"""A Devanagari word's end: no Devanagari letter or sign after it."""
DEVANAGARI: Final = re.compile(rf"[{DEV}]")

_DIGITS: Final = str.maketrans("०१२३४५६७८९", "0123456789")
_JOINERS: Final = re.compile(rf"(?<=[{DEV}])[\u200c\u200d]|[\u200c\u200d](?=[{DEV}])")


def normalize_question(text: str) -> str:
    """NFC, Western digits for Devanagari ones, no zero-width joiner beside Devanagari."""
    return _JOINERS.sub("", unicodedata.normalize("NFC", text).translate(_DIGITS))


def nfc(text: str) -> str:
    return unicodedata.normalize("NFC", text)


def alternation(*items: str) -> str:
    """The items as one regex alternation, longest first (escaped), in NFC."""
    unique = sorted({nfc(item) for item in items}, key=len, reverse=True)
    return "|".join(re.escape(item).replace(r"\ ", r"\s*") for item in unique)


def words(*items: str) -> str:
    """A regex matching any of ``items`` as a whole Devanagari word or phrase (a space inside a
    phrase may be any run of spaces, or none: "साढ़े साती" and "साढ़ेसाती")."""
    return f"{B}(?:{alternation(*items)}){E}"


def phrase_pattern(phrase: str) -> str:
    """The router's pattern for one domain phrase: ``\\b`` edges for Latin script, Devanagari
    edges for a Devanagari phrase."""
    if DEVANAGARI.search(phrase):
        return words(phrase)
    return rf"\b{re.escape(phrase)}\b"


# --- years and months ----------------------------------------------------------------------------

YEAR: Final = r"(?:19|20)\d{2}"
# "in 2027": "2027 में" (also "सन 2027 में", "वर्ष 2027 में"); Hinglish "2027 mein / me / mai".
IN_YEAR: Final = re.compile(rf"(?<!\d)(\d{{4}})\s*(?:{words('में', 'मे')}|\b(?:mein|me|mai|men)\b)")
HINDI_MONTHS: Final[tuple[tuple[str, ...], ...]] = (
    ("जनवरी",),
    ("फ़रवरी", "फरवरी"),
    ("मार्च",),
    ("अप्रैल", "अप्रेल"),
    ("मई",),
    ("जून",),
    ("जुलाई",),
    ("अगस्त",),
    ("सितंबर", "सितम्बर"),
    ("अक्टूबर", "अक्तूबर"),
    ("नवंबर", "नवम्बर"),
    ("दिसंबर", "दिसम्बर"),
)
_MONTH_WORDS: Final = alternation(*(name for names in HINDI_MONTHS for name in names))
_ENGLISH_MONTHS: Final = (
    "january|february|march|april|may|june|july|august|september|october|november|december"
)
# "in June 2027": "जून 2027 में"; Hinglish "june 2027 mein".
IN_MONTH: Final = re.compile(
    rf"{B}({_MONTH_WORDS})\s*(\d{{4}})\s*{words('में', 'मे')}"
    rf"|\b({_ENGLISH_MONTHS}) (\d{{4}}) (?:mein|me|mai|men)\b"
)


def month_number(name: str) -> int:
    """1 to 12 for a Hindi or English month name."""
    for index, names in enumerate(HINDI_MONTHS, start=1):
        if nfc(name) in {nfc(n) for n in names}:
            return index
    return _ENGLISH_MONTHS.split("|").index(name) + 1


# "between 2027 and 2029", "from 2027 to 2029": "2027 से 2029 तक", "2027 और 2029 के बीच",
# Hinglish "2027 se 2029 tak", "2027 aur 2029 ke beech".
YEAR_SPAN: Final = re.compile(
    r"(?<!\d)(\d{4})\s*(?:"
    + words("से", "और")
    + r")\s*(\d{4})\s*(?:"
    + words("तक", "के बीच", "के दरमियान")
    + r")|\b(\d{4}) (?:se|aur) (\d{4}) (?:tak|ke beech|ke bich)\b"
)
DATE_SPAN: Final = re.compile(
    r"(\d{4}-\d{2}-\d{2})\s*(?:"
    + words("से", "और")
    + r")\s*(\d{4}-\d{2}-\d{2})\s*(?:"
    + words("तक", "के बीच")
    + r")|(\d{4}-\d{2}-\d{2}) (?:se|aur) (\d{4}-\d{2}-\d{2}) (?:tak|ke beech|ke bich)\b"
)
# The relative years and months ("this year", "next year", "last year", ...).
THIS_YEAR: Final = re.compile(
    words("इस साल", "इस वर्ष", "इस बरस", "इसी साल", "इसी वर्ष") + r"|\b(?:is|iss|isi) saal\b"
)
NEXT_YEAR: Final = re.compile(
    words("अगले साल", "अगले वर्ष", "अगला साल", "अगला वर्ष", "अगले बरस")
    + r"|\b(?:agle|agla) (?:saal|sal|varsh)\b"
)
LAST_YEAR: Final = re.compile(
    words("पिछले साल", "पिछले वर्ष", "पिछला साल", "पिछला वर्ष", "गत वर्ष", "बीते साल")
    + r"|\b(?:pichhle|pichle|pichhla|pichla) (?:saal|sal|varsh)\b"
)
THIS_MONTH: Final = re.compile(
    words("इस महीने", "इस माह", "इसी महीने") + r"|\b(?:is|iss|isi) (?:mahine|mahina)\b"
)
NEXT_MONTH: Final = re.compile(
    words("अगले महीने", "अगले माह", "अगला महीना") + r"|\b(?:agle|agla) (?:mahine|mahina)\b"
)
LAST_MONTH: Final = re.compile(
    words("पिछले महीने", "पिछले माह", "पिछला महीना")
    + r"|\b(?:pichhle|pichle|pichhla|pichla) (?:mahine|mahina)\b"
)

# --- question words -----------------------------------------------------------------------------

# "when", "which month", "what date" (Hinglish "kab" is already the router's).
WHEN: Final = re.compile(
    words(
        "कब",
        "किस महीने",
        "कौन से महीने",
        "कौनसे महीने",
        "कौन सा महीना",
        "किस माह",
        "किस तारीख",
        "किस तारीख़",
        "किस तिथि",
        "कौन सी तारीख",
        "किस दिन",
        "किस साल",
        "किस वर्ष",
        "कौन से साल",
        "कौन से वर्ष",
    )
    + r"|\b(?:kis|kaun se|kaunse) (?:mahine|mahina|tareekh|tarikh|saal)\b"
)
WHICH_MONTH: Final = re.compile(
    words("किस महीने", "कौन से महीने", "कौनसे महीने", "कौन सा महीना", "किस माह")
    + r"|\b(?:kis|kaun se|kaunse) (?:mahine|mahina)\b"
)
EXACT_DATE: Final = re.compile(
    words("सटीक", "ठीक-ठीक", "निश्चित", "पक्की", "एकदम सही")
    + r"\s*"
    + words("दिन", "तारीख", "तारीख़", "तिथि", "दिनांक")
)
EXACT_MONTH: Final = re.compile(
    words("सटीक", "ठीक-ठीक", "निश्चित", "एकदम सही") + r"\s*" + words("महीना", "महीने", "माह")
)
# "should": चाहिए (Hinglish chahiye).
SHOULD: Final = re.compile(words("चाहिए", "चाहिये") + r"|\b(?:chahiye|chahie)\b")
# "why": क्यों (Hinglish kyon, kyun, kyu).
WHY: Final = re.compile(words("क्यों", "क्यूँ", "क्यूं", "किसलिए") + r"|\b(?:kyon|kyun|kyu|kyo)\b")
# "what happened": क्या हुआ (Hinglish kya hua).
WHAT_HAPPENED: Final = re.compile(words("क्या हुआ", "क्या हुआ था") + r"|\bkya hua\b")
# "compare", "versus", "better" (Hinglish behtar, tulna).
COMPARE: Final = re.compile(
    words("तुलना", "बनाम", "बेहतर", "ज़्यादा अच्छा", "ज्यादा अच्छा", "अधिक अच्छा")
    + r"|\b(?:behtar|tulna)\b"
)
# "or" between two years ("2027 या 2028"; Hinglish "2027 ya 2028") and "and" ("2027 और 2028").
OR: Final = re.compile(words("या", "अथवा") + r"|\bya\b")
YEARS_AND: Final = re.compile(rf"(?<!\d){YEAR}\s*(?:{words('और', 'एवं', 'तथा')}|\baur\b)\s*{YEAR}")
# "how" (कैसा, कैसी, कैसे; Hinglish kaisa, kaisi, kaise): a "how will" question is descriptive.
HOW: Final = re.compile(words("कैसा", "कैसी", "कैसे", "किस तरह") + r"|\b(?:kaisa|kaisi|kaise)\b")
# "can": सकता, सकती, सकते.  (A question starting "क्या" is any yes/no question, as "Is", "Am",
# "Do" are in English, so it alone gives no shape.)
CAN: Final = re.compile(
    words("सकता", "सकती", "सकते", "सकूँगा", "सकूंगा", "सकूँगी", "सकूंगी")
    + r"|\b(?:sakta|sakti|sakte|sakunga|sakungi)\b"
)
# The future of a verb ("will"): होगा, होगी, होंगे, रहेगा, मिलेगी, बसूँगा, जाएगा … (a word ending
# so, except the nouns and adjectives that end alike: योगी, रोगी, उपयोगी …).  Hinglish: a closed
# list (a suffix rule would catch English words such as "challenge").
_FUTURE_ENDINGS: Final = (
    "ेगा",
    "ेगी",
    "ेंगे",
    "ेगें",
    "ेगे",
    "ूँगा",
    "ूंगा",
    "ूँगी",
    "ूंगी",
    "ोगा",
    "ोगी",
    "ोगे",
    "ोंगे",
    "एगा",
    "एगी",
    "एँगे",
    "एंगे",
    "ऊँगा",
    "ऊंगा",
    "ऊँगी",
    "ऊंगी",
    "ओगे",
    "ओगी",
)
_NOT_FUTURE: Final = ("योगी", "रोगी", "उपयोगी", "सहयोगी", "भोगी", "प्रयोगी", "वियोगी", "निरोगी")
_HINGLISH_FUTURE: Final = (
    "hoga hogi honge hogaa hongi rahega rahegi rahenge milega milegi milenge badhega badhegi "
    "badhenge banega banegi banenge chalega chalegi aayega aayegi ayega ayegi aaega aaegi jayega "
    "jayegi jaega jaegi jaayega jaayegi hoyega karunga karungi karega karegi karenge basunga "
    "basungi jaunga jaungi paunga paungi payega payegi sakunga sakungi sakega sakegi lagega "
    "lagegi badlega badlegi sudhrega sudhregi niklega niklegi jeetunga jeetungi milungi milunga "
    "hounga houngi rahunga rahungi banunga banungi kamaunga kamaungi aayenge ayenge aaenge "
    "padhunga padhungi kharidunga kharidungi bechunga bechungi lunga lungi dunga dungi "
    "jeeunga jiunga jiyunga jeeungi jiungi dekhunga dekhungi"
).split()
FUTURE: Final = re.compile(
    rf"{B}(?!(?:{alternation(*_NOT_FUTURE)}){E})[{LETTERS}]+(?:{alternation(*_FUTURE_ENDINGS)}){E}"
    rf"|\b(?:{'|'.join(_HINGLISH_FUTURE)})\b|{words('भविष्य', 'आगे चलकर')}|\bbhavishya\b"
)
# "currently", "now", "at present" (Hinglish abhi, aajkal, filhaal).
NOW: Final = re.compile(
    words("अभी", "वर्तमान", "इस समय", "आजकल", "फ़िलहाल", "फिलहाल", "इन दिनों", "आज")
    + r"|\b(?:abhi|aajkal|ajkal|filhaal|filhal)\b"
)
# "happened", "previously", "past".
PAST: Final = re.compile(
    words("हुआ था", "हुई थी", "हुए थे", "अतीत", "बीते समय", "पहले क्या हुआ")
    + r"|\b(?:hua tha|hui thi|hue the)\b"
)

# --- ordinals and the chart's houses -------------------------------------------------------------

ORDINAL_WORDS: Final = (
    "पहला",
    "पहले",
    "प्रथम",
    "दूसरा",
    "दूसरे",
    "द्वितीय",
    "तीसरा",
    "तीसरे",
    "तृतीय",
    "चौथा",
    "चौथे",
    "चतुर्थ",
    "पाँचवाँ",
    "पांचवां",
    "पाँचवें",
    "पांचवें",
    "पंचम",
    "छठा",
    "छठे",
    "षष्ठ",
    "सातवाँ",
    "सातवां",
    "सातवें",
    "सप्तम",
    "आठवाँ",
    "आठवां",
    "आठवें",
    "अष्टम",
    "नौवाँ",
    "नौवां",
    "नौवें",
    "नवम",
    "दसवाँ",
    "दसवां",
    "दसवें",
    "दशम",
    "ग्यारहवाँ",
    "ग्यारहवां",
    "ग्यारहवें",
    "एकादश",
    "बारहवाँ",
    "बारहवां",
    "बारहवें",
    "द्वादश",
)
# "4th", "10th": 4था, 10वाँ, 10वें (Western digits, Hindi suffixes).
_ORDINAL_SUFFIXES: Final = ("वाँ", "वां", "वें", "वे", "वीं", "ला", "ले", "रा", "रे", "था", "थे", "ठा", "ठे")
NUMERIC_ORDINAL: Final = rf"\d{{1,2}}(?:{alternation(*_ORDINAL_SUFFIXES)}){E}"
ORDINAL: Final = rf"(?:{words(*ORDINAL_WORDS)}|{NUMERIC_ORDINAL})"
# "the 4th house" (घर, भाव, स्थान): a house of the chart, so घर is not a Property word there.
NUMBERED_HOUSE: Final = re.compile(rf"{ORDINAL}\s*{words('घर', 'भाव', 'स्थान')}")
# "the 4th house lord": "चौथे घर/भाव का स्वामी", "चतुर्थेश".
HOUSE_LORD: Final = re.compile(
    rf"{ORDINAL}\s*{words('घर', 'भाव', 'स्थान')}\s*{words('का', 'के')}\s*{words('स्वामी', 'मालिक')}"
)
# "the 10th house lord", which names Career when nothing else does.
TENTH_LORD: Final = re.compile(
    rf"(?:{words('दसवें', 'दसवाँ', 'दसवां', 'दशम')}|10(?:वें|वाँ|वां){E})\s*"
    rf"{words('घर', 'भाव', 'स्थान')}\s*{words('का', 'के')}\s*{words('स्वामी', 'मालिक')}"
    rf"|{words('दशमेश')}"
)
