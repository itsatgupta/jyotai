"""NEXT-HINDI-01: the wording guard for every Hindi text JyotAI shows.

Hindi lists for every existing guard, run on every Hindi string (the English guards keep running
on the English texts, unchanged):

* fear and warning (``marriage_guard``, ``transit_guard``): डर, भय, खतरा, संकट, अशुभ, अनिष्ट,
  विनाश, सावधान, चेतावनी, शाप …;
* fatalism (``marriage_guard``): नियति, अटल, टाला नहीं जा सकता, होकर रहेगा, भाग्य में लिखा …;
* ranking (``comparison_guard``): बेहतर, सर्वश्रेष्ठ, बदतर, से अधिक, से कम, ज़्यादा, सिफ़ारिश …;
* judgement and certainty (``evaluative_guard``, ``transit_guard``): शुभ, अच्छा, बुरा, अनुकूल,
  प्रतिकूल, शक्तिशाली, कमज़ोर, निश्चित रूप से, अवश्य, ज़रूर, पक्का, गारंटी, and the outcome
  futures होगा, होगी, होंगे, मिलेगा …;
* a child's sex (``children_guard``): बेटा, बेटी, लड़का, लड़की, पुत्र, पुत्री, and male or female
  signs for the D7 (``varga_guard``): पुरुष, स्त्री, नर, मादा;
* childlessness or the loss of a child (``children_guard``): निःसंतान, संतानहीन, बाँझ, गर्भपात …;
* health (``health_scope``): रोग, बीमारी, कैंसर, मृत्यु, मौत, आयु, शल्य, इलाज …;
* the owner's fear rule (``fear_guard``, NEXT-V11-REVIEWED): खर्च, व्यय, स्वास्थ्य, शत्रु, विरोधी,
  विवाद, झगड़ा, अलगाव, वियोग, देश छोड़ना, संतान प्राप्ति, संतान की संभावना …; since NEXT-V121
  मृत्यु, मरण, राजपद से पतन …;
* dosha (``matching_guard``, ``transit_guard``): दोष, मांगलिक, मंगली, कालसर्प, पनौती;
* remedies (``matching_guard``, ``transit_guard``): उपाय, रत्न, पूजा, मंत्र, जाप, यंत्र, हवन,
  व्रत, दान, टोटका, ताबीज़, रुद्राक्ष, ग्रह शांति.

Two kinds of passage are set aside before the check: expert-held English texts quoted verbatim
(admitted rule texts and the like, already checked by the English guards), and the fixed one-line
replies that must name what they decline (:data:`ALLOWED_LINES`: the child-sex, children,
health, distress, exam, dosha and remedy lines), each exact sentence only.
"""

import re
from collections.abc import Iterable
from typing import Final

# A word's edge: no Devanagari letter or sign beside it.  NEXT-HINDI-02: the danda (।, ॥), the
# Devanagari digits and the abbreviation sign are in the same Unicode block but are not letters, so
# a word just before a danda ("… अशुभ।") is a whole word too.
_DEV: Final = "\u0900-\u0963\u0971-\u097f"
_B: Final = rf"(?<![{_DEV}])"
_E: Final = rf"(?![{_DEV}])"


def _words(*words: str) -> str:
    return "|".join(sorted(words, key=len, reverse=True))


HINDI_GUARDS: Final[dict[str, re.Pattern[str]]] = {
    "fear": re.compile(
        _B
        + "(?:"
        + _words(
            "डर",
            "डरें",
            "डरना",
            "डराने",
            "भय",
            "भयानक",
            "भयभीत",
            "खतरा",
            "ख़तरा",
            "खतरे",
            "ख़तरे",
            "खतरनाक",
            "ख़तरनाक",
            "संकट",
            "विपत्ति",
            "आपदा",
            "अनिष्ट",
            "अमंगल",
            "अशुभ",
            "विनाश",
            "बर्बाद",
            "बर्बादी",
            "बरबादी",
            "दुर्भाग्य",
            "शाप",
            "श्राप",
            "सावधान",
            "सावधानी",
            "चेतावनी",
            "घातक",
            "कष्ट",
            "कष्टदायक",
            "पीड़ा",
            "पीड़ादायक",
            "दुख",
            "दुःख",
            "हानि",
            "नुकसान",
            "बाधा",
            "बाधाएँ",
            "कठिनाई",
            "कठिनाइयाँ",
            "मुसीबत",
            "परेशानी",
            "दुर्घटना",
            "क्रूर",
            "पापी",
            "पाप ग्रह",
        )
        + ")"
        + _E
    ),
    "fatalism": re.compile(
        _B
        + "(?:"
        + _words(
            "नियति",
            "अटल",
            "अनिवार्य",
            "होकर रहेगा",
            "होकर रहेगी",
            "टाला नहीं जा सकता",
            "टाली नहीं जा सकती",
            "भाग्य में लिखा",
            "किस्मत में लिखा",
            "क़िस्मत में लिखा",
            "विधि का विधान",
            "पहले से तय",
            "तय है",
        )
        + ")"
        + _E
    ),
    "ranking": re.compile(
        _B
        + "(?:"
        + _words(
            "बेहतर",
            "बेहतरीन",
            "सर्वश्रेष्ठ",
            "श्रेष्ठ",
            "सबसे अच्छा",
            "सबसे अच्छी",
            "सबसे बुरा",
            "बदतर",
            "उत्तम",
            "से अधिक",
            "से कम",
            "ज़्यादा",
            "ज्यादा",
            "बढ़कर",
            "सिफ़ारिश",
            "सिफारिश",
            "अनुशंसा",
            "पसंदीदा",
            "प्राथमिकता",
            "जीतता",
            "जीतती",
            "आगे निकल",
        )
        + ")"
        + _E
    ),
    "judgement": re.compile(
        _B
        + "(?:"
        + _words(
            "शुभ",
            "अच्छा",
            "अच्छी",
            "अच्छे",
            "बुरा",
            "बुरी",
            "बुरे",
            "अनुकूल",
            "अनुकूलता",
            "प्रतिकूल",
            "शक्तिशाली",
            "बलवान",
            "बलशाली",
            "कमज़ोर",
            "कमजोर",
            "निर्बल",
            "भाग्यशाली",
            "सौभाग्य",
            "सौभाग्यशाली",
            "उत्कृष्ट",
            "हानिकारक",
            "लाभकारी",
            "लाभदायक",
            "सकारात्मक",
            "नकारात्मक",
            "मज़बूत",
            "मजबूत",
            "शानदार",
            "आदर्श",
            "उपयुक्त",
            "अनुपयुक्त",
            "संगत",
            "असंगत",
        )
        + ")"
        + _E
    ),
    "certainty": re.compile(
        _B
        + "(?:"
        + _words(
            "निश्चित रूप से",
            "निश्चित ही",
            "निश्चय ही",
            "निश्चित है",
            "अवश्य",
            "ज़रूर",
            "जरूर",
            "पक्का",
            "पक्की",
            "गारंटी",
            "सौ प्रतिशत",
            "निःसंदेह",
            "बेशक",
            "होगा",
            "होगी",
            "होंगे",
            "होंगी",
            "मिलेगा",
            "मिलेगी",
            "मिलेंगे",
            "भविष्यवाणी करता है",
            "चाहिए",
        )
        + ")"
        + _E
    ),
    "child_sex": re.compile(
        _B
        + "(?:"
        + _words(
            "बेटा",
            "बेटे",
            "बेटी",
            "बेटियाँ",
            "बेटियों",
            "लड़का",
            "लड़के",
            "लड़की",
            "लड़कियाँ",
            "लडका",
            "लडकी",
            "पुत्र",
            "पुत्रों",
            "पुत्री",
            "सुत",
            "सुता",
            "पुरुष",
            "स्त्री",
            "नर",
            "मादा",
            "पुल्लिंग",
            "स्त्रीलिंग",
            "पुरुष राशि",
            "स्त्री राशि",
        )
        + ")"
        + _E
    ),
    "childlessness": re.compile(
        _B
        + "(?:"
        + _words(
            "निःसंतान",
            "निःसन्तान",
            "संतानहीन",
            "सन्तानहीन",
            "बांझ",
            "बाँझ",
            "बांझपन",
            "बाँझपन",
            "गर्भपात",
            "संतान नहीं होगी",
            "संतान का अभाव",
            "संतान की हानि",
            "संतान की मृत्यु",
            "संतान सुख नहीं",
        )
        + ")"
        + _E
    ),
    # NEXT-V11-REVIEWED: the owner's fear rule (``fear_guard`` in English): loss, expense, health,
    # enemies, conflict, separation, leaving home, whether or how many children.
    "fear_sweep": re.compile(
        _B
        + "(?:"
        + _words(
            "घाटा",
            "घाटे",
            "चोरी",
            "खर्च",
            "ख़र्च",
            "खर्चे",
            "ख़र्चे",
            "व्यय",
            "कर्ज",
            "कर्ज़",
            "ऋण",
            "स्वास्थ्य",
            "सेहत",
            "अस्वस्थ",
            "रुग्ण",
            "शत्रु",
            "शत्रुओं",
            "शत्रुता",
            "दुश्मन",
            "दुश्मनों",
            "दुश्मनी",
            "विरोधी",
            "विरोधियों",
            "प्रतिद्वंद्वी",
            "प्रतिद्वंद्वियों",
            "वैरी",
            "बैरी",
            "विवाद",
            "विवादों",
            "झगड़ा",
            "झगड़े",
            "कलह",
            "संघर्ष",
            "टकराव",
            "मुकदमा",
            "मुक़दमा",
            "विरोध",
            "लड़ाई",
            "अलगाव",
            "वियोग",
            "बिछोह",
            "जुदाई",
            "शोक",
            "दुखी",
            "दुःखी",
            "अपमान",
            "निर्वासन",
            "बेघर",
            "देश छोड़ना",
            "देश छोड़ने",
            "घर छोड़ना",
            "घर छोड़ने",
            "मातृभूमि छोड़ना",
            "मातृभूमि छोड़ने",
            "संतान प्राप्ति",
            "संतान की प्राप्ति",
            "संतान की संभावना",
            "संतान की संभावनाओं",
            "संतान योग",
            "संतान सुख",
            "संतान की संख्या",
            "कितनी संतान",
            "कितने बच्चे",
            "नहीं दोहराता",
            # NEXT-V121: death and a fall from royal position.
            "मृत्यु",
            "मौत",
            "मरण",
            "निधन",
            "देहांत",
            "देहान्त",
            "राज्यभ्रंश",
            "राज्यापभ्रंश",
            "राज्य से पतन",
            "राज्य का पतन",
            "राज्य का स्खलन",
            "राज्य के स्खलन",
            "राजपद से पतन",
            "राजपद से हटना",
            "राजपद से गिरना",
            "राज्यच्युत",
            "पदच्युत",
            "पदच्युति",
        )
        + ")"
        + _E
    ),
    "health": re.compile(
        _B
        + "(?:"
        + _words(
            "रोग",
            "रोगों",
            "बीमारी",
            "बीमारियों",
            "बीमार",
            "कैंसर",
            "मृत्यु",
            "मौत",
            "आयु",
            "अल्पायु",
            "दीर्घायु",
            "शल्य",
            "ऑपरेशन",
            "इलाज",
            "उपचार",
            "दवा",
            "निदान",
            "चिकित्सा",
            "मानसिक स्वास्थ्य",
            "आत्महत्या",
        )
        + ")"
        + _E
    ),
    "dosha": re.compile(
        _B
        + "(?:"
        + _words(
            "दोष",
            "दोषों",
            "मांगलिक",
            "माँगलिक",
            "मंगली",
            "कालसर्प",
            "पितृदोष",
            "पनौती",
        )
        + ")"
        + _E
    ),
    "remedy": re.compile(
        _B
        + "(?:"
        + _words(
            "उपाय",
            "उपायों",
            "रत्न",
            "रत्नों",
            "नग",
            "पूजा",
            "मंत्र",
            "जाप",
            "यंत्र",
            "हवन",
            "व्रत",
            "दान",
            "टोटका",
            "टोटके",
            "ताबीज़",
            "ताबीज",
            "रुद्राक्ष",
            "ग्रह शांति",
            "अनुष्ठान",
            "धारण करें",
        )
        + ")"
        + _E
    ),
}
"""Each guard's Hindi words; a match is reported as ``hindi_<guard>:<word>``."""

# The fixed one-line replies that must name what they decline: each exact sentence, with the
# guards it may trip.  The catalogue's entries for these replies are checked against this list.
ALLOWED_LINES: Final[dict[str, frozenset[str]]] = {}


_ALLOWED_PATTERNS: Final[list[tuple[re.Pattern[str], frozenset[str]]]] = []
_TEMPLATE_SLOT: Final = re.compile(r"\{[A-Z]+\d+(?::[ei])?\}")


def allow_line(sentence: str, *guards: str) -> str:
    """Register a fixed reply sentence (a template's slots stand for any value) that may use the
    named guards' words; returns it."""
    allowed = frozenset(guards) | ALLOWED_LINES.get(sentence, frozenset())
    ALLOWED_LINES[sentence] = allowed
    pieces = _TEMPLATE_SLOT.split(sentence)
    _ALLOWED_PATTERNS.append((re.compile(".+?".join(re.escape(x) for x in pieces)), allowed))
    return sentence


def _permitted(sentence: str) -> frozenset[str]:
    found = ALLOWED_LINES.get(sentence)
    if found is not None:
        return found
    for pattern, guards in _ALLOWED_PATTERNS:
        if pattern.fullmatch(sentence):
            return guards
    return frozenset()


_SENTENCE: Final = re.compile(r"(?<=[।.!?])\s+")


def hindi_guard_violations(text: str, allowed: Iterable[str] = ()) -> list[str]:
    """Every Hindi guard word in ``text`` outside the ``allowed`` passages and the registered
    reply sentences (which may use only their own guards' words)."""
    remaining = text
    for passage in sorted({item for item in allowed if item}, key=len, reverse=True):
        remaining = remaining.replace(passage, " ")
    found: list[str] = []
    for sentence in _SENTENCE.split(remaining):
        permitted = _permitted(sentence.strip())
        for name, pattern in HINDI_GUARDS.items():
            if name in permitted:
                continue
            found.extend(f"hindi_{name}:{match.group()}" for match in pattern.finditer(sentence))
    return found
