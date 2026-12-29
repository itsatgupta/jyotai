"""NEXT-HINDI-01: the Hindi names the localization layer puts in place of the English ones.

Fixed tables only (no language model): planets, signs, nakshatras, months, the areas of an
answer, and ordinals written with Western digits ("10वाँ", "10वें", "10वीं") as the owner asked
("numbers in Western digits").  Astrology terms keep their usual Hindi/Sanskrit form (लग्न,
महादशा, भाव).  The Hindi texts built from these tables are owner-approved
(``docs/review/hindi-texts-review.md``, Part H, 2026-12-23).
"""

from typing import Final, Literal

PLANETS: Final[dict[str, str]] = {
    "Sun": "सूर्य",
    "Moon": "चंद्रमा",
    "Mars": "मंगल",
    "Mercury": "बुध",
    "Jupiter": "बृहस्पति",
    "Venus": "शुक्र",
    "Saturn": "शनि",
    "Rahu": "राहु",
    "Ketu": "केतु",
}

SIGNS: Final[dict[str, str]] = {
    "Aries": "मेष",
    "Taurus": "वृषभ",
    "Gemini": "मिथुन",
    "Cancer": "कर्क",
    "Leo": "सिंह",
    "Virgo": "कन्या",
    "Libra": "तुला",
    "Scorpio": "वृश्चिक",
    "Sagittarius": "धनु",
    "Capricorn": "मकर",
    "Aquarius": "कुंभ",
    "Pisces": "मीन",
}

NAKSHATRAS: Final[dict[str, str]] = {
    "Ashwini": "अश्विनी",
    "Bharani": "भरणी",
    "Krittika": "कृत्तिका",
    "Rohini": "रोहिणी",
    "Mrigashirsha": "मृगशिरा",
    "Ardra": "आर्द्रा",
    "Punarvasu": "पुनर्वसु",
    "Pushya": "पुष्य",
    "Ashlesha": "आश्लेषा",
    "Magha": "मघा",
    "Purva Phalguni": "पूर्व फाल्गुनी",
    "Uttara Phalguni": "उत्तर फाल्गुनी",
    "Hasta": "हस्त",
    "Chitra": "चित्रा",
    "Swati": "स्वाति",
    "Vishakha": "विशाखा",
    "Anuradha": "अनुराधा",
    "Jyeshtha": "ज्येष्ठा",
    "Mula": "मूल",
    "Purva Ashadha": "पूर्वाषाढ़ा",
    "Uttara Ashadha": "उत्तराषाढ़ा",
    "Shravana": "श्रवण",
    "Dhanishtha": "धनिष्ठा",
    "Shatabhisha": "शतभिषा",
    "Purva Bhadrapada": "पूर्व भाद्रपद",
    "Uttara Bhadrapada": "उत्तर भाद्रपद",
    "Revati": "रेवती",
}

# Short and long English month names, as the answers print them ("9 Mar 2010", "Jan 1").
MONTHS: Final[dict[str, str]] = {
    "Jan": "जनवरी",
    "Feb": "फ़रवरी",
    "Mar": "मार्च",
    "Apr": "अप्रैल",
    "May": "मई",
    "Jun": "जून",
    "Jul": "जुलाई",
    "Aug": "अगस्त",
    "Sep": "सितंबर",
    "Oct": "अक्टूबर",
    "Nov": "नवंबर",
    "Dec": "दिसंबर",
}
MONTH_NUMBERS: Final[tuple[str, ...]] = tuple(MONTHS.values())

# The areas an answer can be about, in their capitalised and lower-case English forms.
DOMAINS: Final[dict[str, str]] = {
    "career": "करियर",
    "marriage": "विवाह",
    "wealth": "धन",
    "property": "संपत्ति",
    "children": "संतान",
    "education": "शिक्षा",
    "business": "व्यवसाय",
    "travel": "जन्मस्थान से दूर निवास",
    "residence away from birthplace": "जन्मस्थान से दूर निवास",
    "residence away from the birthplace": "जन्मस्थान से दूर निवास",
    "friends": "मित्र",
    "spirituality": "आध्यात्मिकता",
    "general": "सामान्य",
    "family": "परिवार",
    "health": "स्वास्थ्य",
}

# NEXT-V180: the subjects an "In short" summary may name (``application.in_short``).
TOPICS: Final[dict[str, str]] = {
    "work": "काम",
    "wealth": "धन",
    "gains": "लाभ",
    "honour": "मान-सम्मान",
    "authority": "अधिकार",
    "learning": "विद्या",
    "intelligence": "बुद्धि",
    "happiness": "सुख",
    "courage": "साहस",
    "virtue": "सदाचार",
    "devotion": "भक्ति",
    "dharma": "धर्म",
    "patience": "धैर्य",
    "speech": "वाणी",
    "the arts": "कला",
    "marriage": "विवाह",
    "partnership": "साझेदारी",
    "children": "संतान",
    "family": "परिवार",
    "friendship": "मित्रता",
    "home": "घर",
    "land": "भूमि",
    "business": "व्यापार",
    "travel": "यात्रा",
    "fortune": "भाग्य",
}

# NEXT-VOICE: a period's approved themes, one everyday word for each admitted term
# (``application.voice``).
THEMES: Final[dict[str, str]] = {
    "authority": "अधिकार",
    "courage": "साहस",
    "speech": "वाणी",
    "knowledge": "ज्ञान",
    "advice": "सलाह",
    "service": "सेवा",
    "an organized workforce": "संगठित कार्यबल",
    "wealth": "धन",
    "initiative": "पहल",
    "learning": "विद्या",
    "trade": "व्यापार",
    "dharma": "धर्म",
    "status": "प्रतिष्ठा",
    "gain": "लाभ",
}

# NEXT-V184: the names in the match tables: the groups of a sign or nakshatra, and the kootas.
KOOTA_GROUPS: Final[dict[str, str]] = {
    "Brahmin": "ब्राह्मण",
    "Kshatriya": "क्षत्रिय",
    "Vaishya": "वैश्य",
    "Shudra": "शूद्र",
    "Chatushpada": "चतुष्पद",
    "Nara": "मानव",
    "Jalachara": "जलचर",
    "Vanachara": "वनचर",
    "Keeta": "कीट",
    "four-footed": "चौपाया",
    "human": "मनुष्य",
    "water": "जलीय",
    "wild": "वन्य",
    "insect": "कीड़ा",
    "horse": "अश्व",
    "elephant": "गज",
    "sheep": "भेड़",
    "serpent": "सर्प",
    "dog": "श्वान",
    "cat": "मार्जार",
    "rat": "मूषक",
    "cow": "गौ",
    "buffalo": "महिष",
    "tiger": "व्याघ्र",
    "deer": "मृग",
    "monkey": "वानर",
    "mongoose": "नकुल",
    "lion": "सिंह",
    "Deva": "देव",
    "Manushya": "मनुष्य",
    "Rakshasa": "राक्षस",
    "Adi": "आदि",
    "Madhya": "मध्य",
    "Antya": "अंत्य",
}
KOOTAS: Final[dict[str, str]] = {
    "Varna": "वर्ण",
    "Vashya": "वश्य",
    "Tara": "तारा",
    "Dina": "दिन",
    "Yoni": "योनि",
    "Graha Maitri": "ग्रह मैत्री",
    "Gana": "गण",
    "Rasi": "राशि",
    "Nadi": "नाड़ी",
}

ORDINAL_WORDS: Final[dict[str, int]] = {
    "first": 1,
    "second": 2,
    "third": 3,
    "fourth": 4,
    "fifth": 5,
    "sixth": 6,
    "seventh": 7,
    "eighth": 8,
    "ninth": 9,
    "tenth": 10,
    "eleventh": 11,
    "twelfth": 12,
}

# Hindi ordinal suffixes with Western digits: masculine direct ("10वाँ भाव"), masculine oblique or
# plural ("10वें भाव में", "9वें और 10वें भावों"), feminine ("7वीं राशि").
_IRREGULAR: Final[dict[int, tuple[str, str, str]]] = {
    1: ("ला", "ले", "ली"),
    2: ("रा", "रे", "री"),
    3: ("रा", "रे", "री"),
    4: ("था", "थे", "थी"),
    6: ("ठा", "ठे", "ठी"),
}
OrdinalForm = Literal["", "e", "i"]


def ordinal(number: int, form: OrdinalForm = "") -> str:
    """``10`` → "10वाँ" (``form`` "" masculine), "10वें" ("e", oblique or plural), "10वीं" ("i")."""
    direct, oblique, feminine = _IRREGULAR.get(number, ("वाँ", "वें", "वीं"))
    suffix = oblique if form == "e" else feminine if form == "i" else direct
    return f"{number}{suffix}"


def hindi_list(items: list[str], conjunction: str = "और") -> str:
    """ "शनि", "बुध" → "शनि और बुध"; three or more: "शनि, बुध और शुक्र"."""
    if len(items) <= 1:
        return "".join(items)
    return f"{', '.join(items[:-1])} {conjunction} {items[-1]}"
