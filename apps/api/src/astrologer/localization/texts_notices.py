"""NEXT-V123: the Hindi of the evidence notices: the fixed lines that stand in place of a held
source verse, note or translation, and the reasons a verse's full translation is not shown.

The rest of a reading's evidence (its source, reasoning and conventions) is expert-held and stays
in English.  These lines are JyotAI's own and say nothing about the chart, so a Hindi page shows
them in Hindi (owner-approved, 2026-12-24, Part H section H2).  Each passes the Hindi wording
guard: the source term the English quotes in the gloss of ``children_guard`` is संतान here, for
the guard bars any word of a child's sex.  Every reason the evidence can show has an entry
(``tests/test_v123.py``).
"""

from typing import Final

from astrologer.composition.children_guard import CHILD_HELD_NOTICE, SOURCE_HELD_NOTICE
from astrologer.composition.fear_guard import NOTE_HELD_BY_GUARD, TRANSLATION_HELD_BY_GUARD
from astrologer.localization.patterns import Text

_CHILDREN: Final = "children (पुत्र; the text says 'son')"
_KEPT: Final = "the full translation is kept for the expert review"
_KEPT_HI: Final = "पूरा अनुवाद विशेषज्ञ समीक्षा के लिए रखा गया है"


def _clauses(clauses: str, area: str, hindi: str, area_hindi: str) -> Text:
    """A rule whose verse has other clauses than the one shown."""
    return (
        f"The verse's other clauses{clauses} are not {area} themes; only the {area} clause is "
        f"shown, and {_KEPT}.",
        f"श्लोक के अन्य अंश ({hindi}) {area_hindi} के विषय नहीं हैं; केवल {area_hindi} वाला अंश दिखाया "
        f"गया है, और {_KEPT_HI}।",
    )


def _matters(matters: str, area: str, hindi: str, area_hindi: str) -> Text:
    """A signification whose verse names other matters too."""
    article = "an" if area[0] in "aeiou" else "a"
    return (
        f"The verse's other matters are not {area} terms (they include {matters}); {_KEPT} and "
        f"is not shown in {article} {area} answer.",
        f"श्लोक की अन्य बातें {area_hindi} से जुड़े शब्द नहीं हैं (इनमें {hindi} शामिल हैं); {_KEPT_HI} और "
        f"{area_hindi} के उत्तर में नहीं दिखाया जाता।",
    )


TEXTS: Final[tuple[Text, ...]] = (
    (
        SOURCE_HELD_NOTICE,
        "मूल श्लोक विशेषज्ञ समीक्षा के लिए रोका गया है; पूरा श्लोक अंतिम समीक्षा संग्रह में है।",
    ),
    (CHILD_HELD_NOTICE, "यह पाठ विशेषज्ञ समीक्षा के लिए रोका गया है।"),
    (
        TRANSLATION_HELD_BY_GUARD,
        f"श्लोक के अन्य अंश ऐसे हैं जिन्हें JyotAI नहीं दिखाता; केवल ऊपर वाला अंश दिखाया गया है, और {_KEPT_HI}।",
    ),
    (
        NOTE_HELD_BY_GUARD,
        "इस टिप्पणी में श्लोक के ऐसे अंशों का उल्लेख है जिन्हें JyotAI नहीं दिखाता; इसे विशेषज्ञ समीक्षा के "
        "लिए रखा गया है।",
    ),
    _clauses(
        f", about {_CHILDREN}, the family and conduct,", "wealth", "संतान, परिवार और आचरण", "धन"
    ),
    _clauses(f", about conduct, wives and {_CHILDREN},", "wealth", "आचरण, पत्नियाँ और संतान", "धन"),
    _clauses(f", about pride, wives and {_CHILDREN},", "wealth", "गर्व, पत्नियाँ और संतान", "धन"),
    _clauses(" (the wife, an elder brother)", "wealth", "पत्नी, बड़ा भाई", "धन"),
    _clauses(
        " (honour, daring, trickery, the family, pleasures)",
        "property",
        "सम्मान, साहस, छल, परिवार, भोग",
        "संपत्ति",
    ),
    (
        "The verse's second line (an author, renown and an epithet that can hint at a child's "
        f"sex) is not displayed; {_KEPT}.",
        "श्लोक की दूसरी पंक्ति (ग्रंथकार, कीर्ति और एक ऐसा विशेषण जिससे बच्चे के लिंग का संकेत मिल सकता है) "
        f"नहीं दिखाई गई है; {_KEPT_HI}।",
    ),
    (
        "Every Wealth item keeps its full translation in the review pack (NEXT-PROPERTY-01). The "
        "statement shown already names each clause of the verse.",
        "धन से जुड़े हर पाठ का पूरा अनुवाद समीक्षा संग्रह में रखा जाता है (NEXT-PROPERTY-01)। दिखाए गए "
        "कथन में श्लोक के हर अंश का उल्लेख पहले से है।",
    ),
    _matters(f"{_CHILDREN}, the wife and livestock", "wealth", "संतान, पत्नी और पशुधन", "धन"),
    _matters(f"one's own work, {_CHILDREN} and friends", "wealth", "अपना कर्म, संतान और मित्र", "धन"),
    _matters(
        "relatives, the mother's happiness and treasure",
        "property",
        "संबंधी, माता का सुख और निधि",
        "संपत्ति",
    ),
    _matters(
        f"one's own work, wealth, {_CHILDREN} and friends",
        "property",
        "अपना कर्म, धन, संतान और मित्र",
        "संपत्ति",
    ),
    _matters(
        "the wife, happiness, music and ornaments",
        "property",
        "पत्नी, सुख, संगीत और आभूषण",
        "संपत्ति",
    ),
    _matters(
        "kingship, gems, the king and the father", "property", "राजत्व, मणि, राजा और पिता", "संपत्ति"
    ),
    _matters(
        "the maternal uncle, dance, medicine, humour and fortune",
        "education",
        "मामा, नृत्य, वैद्यक, हास्य और भाग्य",
        "शिक्षा",
    ),
)

GENTLE_TEXTS: Final[tuple[Text, ...]] = (
    (
        "The statement gives this verse's theme in gentler words. It was drafted by an AI agent "
        "from the verse, and JyotAI's owner approved it; Pandit Shastri's review is pending.",
        "यह कथन श्लोक के विषय को अधिक सौम्य शब्दों में बताता है। इसका मसौदा एक AI एजेंट ने श्लोक से तैयार "
        "किया, और JyotAI के संचालक ने इसे स्वीकृत किया; पंडित शास्त्री की समीक्षा लंबित है।",
    ),
    (
        "The statement gives this verse's theme in gentler words. It was drafted by an AI agent "
        "from the verse, and JyotAI's owner approved it; it is not independently certified.",
        "यह कथन श्लोक के विषय को अधिक सौम्य शब्दों में बताता है। इसका मसौदा एक AI एजेंट ने श्लोक से तैयार "
        "किया, और JyotAI के संचालक ने इसे स्वीकृत किया; यह स्वतंत्र रूप से प्रमाणित नहीं है।",
    ),
    (
        "The statement gives this verse's theme in gentler words. It was drafted by an AI agent "
        "from the verse, and Pandit Shastri approved it.",
        "यह कथन श्लोक के विषय को अधिक सौम्य शब्दों में बताता है। इसका मसौदा एक AI एजेंट ने श्लोक से तैयार "
        "किया, और पंडित शास्त्री ने इसे स्वीकृत किया।",
    ),
)
"""NEXT-GENTLE-LIVE: the note in the evidence of a gentler wording
(``gentle_wordings.RULE_NOTES``)."""

EVIDENCE_NOTICES: Final[dict[str, str]] = {item[0]: item[1] for item in (*TEXTS, *GENTLE_TEXTS)}
"""Each evidence notice and its Hindi."""

REVIEW_NOTE_TEXTS: Final[tuple[Text, ...]] = (
    (
        "Pandit Shastri was asked which house lord's Dasha the verse speaks of, because the "
        "edition's Hindi differs from its Sanskrit.",
        "पंडित शास्त्री से पूछा गया था कि श्लोक किस भाव के स्वामी की दशा की बात करता है, क्योंकि इस "
        "संस्करण की हिंदी इसके संस्कृत पाठ से अलग है।",
    ),
    (
        "On {D} he approved the reading as written, with the tenth-house lord.",
        "{D1} को उन्होंने यह पाठ, दसवें भाव के स्वामी के साथ, जैसा लिखा है वैसा ही स्वीकृत किया।",
    ),
    (
        "Pandit Shastri was asked how to divide the printed words that describe this period.",
        "पंडित शास्त्री से पूछा गया था कि इस अवधि का वर्णन करने वाले मुद्रित शब्दों को कैसे अलग किया जाए।",
    ),
    (
        "On {D} he approved the reading as written, with the word division it uses.",
        "{D1} को उन्होंने यह पाठ, इसमें किए गए शब्द-विभाजन के साथ, जैसा लिखा है वैसा ही स्वीकृत किया।",
    ),
)
"""NEXT-V125: what the reviewer was asked and decided on a reading he approved individually
(``knowledge.review_status``)."""

AUTHOR_PREFIX: Final = "drafted_by: AI agent;"
AUTHOR_TEXTS: Final[tuple[Text, ...]] = (
    (
        f"{AUTHOR_PREFIX} adopted_by: project owner ({{D}})",
        "मसौदा: AI एजेंट; अपनाया: JyotAI के संचालक ({D1})",
    ),
    (
        f"{AUTHOR_PREFIX} adopted_by: project owner (pending)",
        "मसौदा: AI एजेंट; अपनाया: JyotAI के संचालक (लंबित)",
    ),
)
"""NEXT-V126: a reading's author line: the owner's adoption with its date, or that it is pending."""
