"""NEXT-V150: the fixed texts of "Download my horoscope (PDF)" (Hindi owner-approved; the
English ones: docs/review/plain-words-review.md, Part I).  The readings, yoga facts and notes in
the PDF are the app's own existing texts."""

from typing import Final

from astrologer.localization.patterns import Text

TEXTS: Final[tuple[Text, ...]] = (
    ("Your horoscope", "आपकी जन्मपत्री"),
    ("Calculated by JyotAI; no AI is used", "गणना JyotAI द्वारा; किसी AI का उपयोग नहीं"),
    ("Birth details", "जन्म-विवरण"),
    ("Date of birth", "जन्म तिथि"),
    ("Time of birth", "जन्म समय"),
    ("Place of birth", "जन्मस्थान"),
    ("Time zone", "समय-क्षेत्र"),
    ("Latitude, longitude", "अक्षांश, देशांतर"),
    ("Periods and transits as of", "दशा और गोचर की तिथि"),
    ("This name uses letters this PDF cannot show.", "इस नाम के अक्षर इस PDF में नहीं दिखाए जा सकते।"),
    (
        "Method: Vedic (Jyotish), sidereal zodiac, Lahiri ayanamsa, whole-sign houses, Vimshottari "
        "Dasha. Positions are from the Swiss Ephemeris.",
        "पद्धति: वैदिक ज्योतिष, निरयण राशिचक्र, लाहिरी अयनांश, पूर्ण-राशि भाव, विंशोत्तरी दशा। "
        "स्थितियाँ Swiss Ephemeris से हैं।",
    ),
    ("Your birth chart (D1)", "आपकी जन्म कुंडली (D1)"),
    ("Retrograde, combust", "वक्री, अस्त"),
    (
        "In the charts, a number is the sign's number (Aries is 1) and (R) marks a retrograde "
        "planet.",
        "कुंडलियों में अंक राशि की संख्या है (मेष 1 है) और (व) वक्री ग्रह का चिह्न है।",
    ),
    (
        "Combust means within the classical distance of the Sun; both are calculated facts.",
        "अस्त का अर्थ है सूर्य से शास्त्रीय दूरी के भीतर; दोनों गणना से प्राप्त तथ्य हैं।",
    ),
    ("Divisional charts", "वर्ग कुंडलियाँ"),
    ("The sign each point falls in", "हर बिंदु किस राशि में है"),
    ("Your full Dasha timeline", "आपकी पूरी दशा समय-रेखा"),
    (
        "The nine Mahadashas of the Vimshottari sequence, from the one running at your birth, each "
        "with its nine Antardashas.",
        "विंशोत्तरी क्रम की नौ महादशाएँ, आपके जन्म के समय चल रही महादशा से, हर एक अपनी नौ अंतर्दशाओं के साथ।",
    ),
    (
        "Each period ends on the day the next one begins; a Dasha alone does not predict an "
        "outcome.",
        "हर अवधि उस दिन समाप्त होती है जिस दिन अगली शुरू होती है; "
        "केवल दशा किसी परिणाम की भविष्यवाणी नहीं करती।",
    ),
    (
        "The first Mahadasha was already running at your birth: it began on {D} and is shown from "
        "your birth.",
        "पहली महादशा आपके जन्म के समय चल रही थी: इसका आरंभ {D1} को हुआ था और यह आपके जन्म से दिखाई गई है।",
    ),
    ("{P} Mahadasha", "{P1} महादशा"),
    ("Yogas in your chart", "आपकी कुंडली के योग"),
    ("The condition:", "शर्त:"),
    ("Current transits", "वर्तमान गोचर"),
    ("House from Lagna", "लग्न से भाव"),
    ("Sign from Moon", "चंद्रमा से राशि"),
    ("Entered the sign", "राशि में प्रवेश"),
    ("Leaves the sign", "राशि से निकास"),
    ("What the texts say for your chart", "आपकी कुंडली के लिए ग्रंथ क्या कहते हैं"),
    ("Please note", "कृपया ध्यान दें"),
    (
        "Astrology is an interpretive tradition, not a science. JyotAI's chart positions are "
        "calculated; what they mean is interpretation, and no answer is a prediction or a "
        "certainty.",
        "ज्योतिष व्याख्या की एक परंपरा है, विज्ञान नहीं। JyotAI की कुंडली-स्थितियाँ गणना से आती हैं; उनका अर्थ "
        "व्याख्या है, और कोई उत्तर भविष्यवाणी या निश्चितता नहीं है।",
    ),
    (
        "This PDF was made for you on request and sent only to your browser; JyotAI keeps no copy.",
        "यह PDF आपके अनुरोध पर बनाया गया और केवल आपके ब्राउज़र को भेजा गया; "
        "JyotAI इसकी कोई प्रति नहीं रखता।",
    ),
)

# NEXT-V180, owner-approved 2026-12-29 (docs/review/in-short-sheet.md): the cover and
# the last page, in the web's own wording.
V180_TEXTS: Final[tuple[Text, ...]] = (
    (
        "Your chart, calculated exactly and explained simply",
        "आपकी कुंडली, सटीक गणना और सरल व्याख्या के साथ",
    ),
    ("Personal consultation", "व्यक्तिगत परामर्श"),
    (
        "An astro consultant speaks with you directly and answers your questions. This is a human "
        "service.",
        "ज्योतिष परामर्शदाता आपसे स्वयं बात करते हैं और आपके प्रश्नों के उत्तर देते हैं। यह एक मानवीय सेवा है।",
    ),
    (
        "It is separate from the answers in this app. Those are calculated from your birth details "
        "and approved texts, and they keep their limits.",
        "यह इस ऐप के उत्तरों से अलग है। ऐप के उत्तर आपके जन्म विवरण और स्वीकृत पाठों से बनते हैं, और उनकी अपनी "
        "सीमाएँ हैं।",
    ),
    ("Contact details are not available here yet.", "संपर्क विवरण अभी यहाँ उपलब्ध नहीं हैं।"),
    (
        "Personal consultations are arranged directly and are not part of the app.",
        "व्यक्तिगत परामर्श सीधे तय किए जाते हैं और इस ऐप का हिस्सा नहीं हैं।",
    ),
)

# The disclaimer's lines, in the web's own approved wording.
DISCLAIMER_LINES: Final[dict[str, str]] = {
    "JyotAI does not give medical, mental-health, legal, financial or investment advice. For "
    "health questions please consult a doctor; for legal or money decisions, a qualified "
    "professional.": (
        "JyotAI कोई चिकित्सा, मानसिक स्वास्थ्य, क़ानूनी, वित्तीय या निवेश सलाह नहीं देता। स्वास्थ्य के प्रश्नों के "
        "लिए कृपया डॉक्टर से परामर्श करें; क़ानूनी या धन संबंधी निर्णयों के लिए किसी योग्य पेशेवर से।"
    ),
    "JyotAI does not predict, and will not hint at, the sex of a child.": (
        "JyotAI बच्चे के लिंग की भविष्यवाणी नहीं करता, और उसका संकेत भी नहीं देता।"
    ),
    "Decisions you make remain your own. Please do not rely on JyotAI alone for anything "
    "important.": ("आपके निर्णय आपके अपने हैं। कृपया किसी भी महत्वपूर्ण बात के लिए केवल JyotAI पर निर्भर न रहें।"),
}

# The one line that must name what JyotAI declines (health advice): exempt from the wording guards
# as a whole line only.
ADVICE_LINE: Final = next(line for line in DISCLAIMER_LINES if "medical" in line)
DISCLAIMER_TEXTS: Final[tuple[Text, ...]] = tuple(
    (english, hindi, ("fear_sweep", "health")) if english == ADVICE_LINE else (english, hindi)
    for english, hindi in DISCLAIMER_LINES.items()
)

# Single words and short names, put in place as the document is built.
WORDS: Final[dict[str, str]] = {
    "Contents": "विषय-सूची",
    "Email": "ईमेल",
    "Name": "नाम",
    "Planet": "ग्रह",
    "Sign": "राशि",
    "Degree": "अंश",
    "House": "भाव",
    "Lagna": "लग्न",
    "Retrograde": "वक्री",
    "Combust": "अस्त",
    "Completed": "पूर्ण",
    "Current": "वर्तमान",
    "Upcoming": "आगामी",
    "Below": "नीचे",
    "Before birth": "जन्म से पहले",
    "(R)": "(व)",
    "Nakshatra (pada)": "नक्षत्र (चरण)",
    "D9 (Navamsa)": "D9 (नवांश)",
    "D10 (Dasamsa)": "D10 (दशमांश)",
    "D2 (Hora)": "D2 (होरा)",
    "D4 (Chaturthamsha)": "D4 (चतुर्थांश)",
    "D7 (Saptamsha)": "D7 (सप्तांश)",
    "D24 (Chaturvimshamsha)": "D24 (चतुर्विंशांश)",
}
ABBREVIATIONS: Final[dict[str, tuple[str, str]]] = {
    "sun": ("Su", "सू"),
    "moon": ("Mo", "चं"),
    "mars": ("Ma", "मं"),
    "mercury": ("Me", "बु"),
    "jupiter": ("Ju", "गु"),
    "venus": ("Ve", "शु"),
    "saturn": ("Sa", "श"),
    "rahu": ("Ra", "रा"),
    "ketu": ("Ke", "के"),
}
