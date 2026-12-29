"""NEXT-VOICE (owner, Atul, 2026-12-29): the astrologer's voice, every text in English and Hindi.

An answer in this voice is put together by ``application.voice`` from calculated facts and from the
approved readings the answer already shows; every sentence it can say is in this file, beside its
Hindi.  No sentence is written at runtime and no language model is involved.

The owner approved the voice on the samples (``docs/review/astrologer-voice-samples.md``):
"owner-approved, not independently certified".  A table's texts restate approved readings in simple
words: each is used only while the reading it is keyed by is shown for the chart, so a held reading
stays held here too.  Slots are those of ``localization.patterns``.
"""

import re
from dataclasses import dataclass
from typing import Final

from astrologer.localization.patterns import Text

_EN: Final = re.compile(r"(?<=[.!?])\s+(?=[A-Z\"'({])")
_HI: Final = re.compile(r"(?<=[।?!])\s+")


@dataclass(frozen=True)
class Said:
    """One or more sentences and their Hindi, sentence for sentence."""

    en: str
    hi: str
    guards: tuple[str, ...] = ()

    def pairs(self) -> tuple[Text, ...]:
        english, hindi = _EN.split(self.en), _HI.split(self.hi)
        if len(english) != len(hindi):
            raise ValueError(f"{len(english)} English and {len(hindi)} Hindi sentences: {self.en}")
        return tuple(
            (en, hi, self.guards) if self.guards else (en, hi)
            for en, hi in zip(english, hindi, strict=True)
        )


@dataclass(frozen=True)
class Meaning:
    """What one approved reading says, in the voice: the answer's first line, what the text says,
    what it is day to day, and one small step."""

    lead: Said
    text: Said
    day: Said | None = None
    step: Said | None = None


# --- the names of planets and houses in everyday words (the owner's choices 1 and 2) --------------

# NEXT-V192 (owner): one gloss for each planet, the same in every answer.
PLANET_WORDS: Final[dict[str, tuple[str, str]]] = {
    "sun": ("authority", "अधिकार"),
    "moon": ("the mind and feelings", "मन और भावनाओं"),
    "mars": ("courage and leadership", "साहस और नेतृत्व"),
    "mercury": ("learning and speech", "विद्या और वाणी"),
    "jupiter": ("knowledge and counsel", "ज्ञान और परामर्श"),
    "venus": ("love, beauty and partnership", "प्रेम, सौंदर्य और साझेदारी"),
    "saturn": ("patience and steady effort", "धैर्य और निरंतर परिश्रम"),
}
# The 4th, 6th, 8th and 12th are named by number only.
HOUSE_WORDS: Final[dict[int, tuple[str, str]]] = {
    1: ("knowledge and conduct", "ज्ञान और आचरण"),
    2: ("wealth", "धन"),
    3: ("courage and initiative", "साहस और पहल"),
    5: ("learning and intellect", "विद्या और बुद्धि"),
    7: ("marriage and trade", "विवाह और व्यापार"),
    9: ("fortune and dharma (right conduct)", "भाग्य और धर्म (सही आचरण)"),
    10: ("career", "करियर"),
    11: ("gains", "लाभ"),
}
_HINDI_PLANETS: Final[dict[str, str]] = {
    "sun": "सूर्य",
    "moon": "चंद्रमा",
    "mars": "मंगल",
    "mercury": "बुध",
    "jupiter": "बृहस्पति",
    "venus": "शुक्र",
    "saturn": "शनि",
}


def nth(house: int) -> str:
    return f"{house}{ {1: 'st', 2: 'nd', 3: 'rd'}.get(house, 'th') }"


def the(planet: str) -> str:
    return f"the {planet.title()}" if planet in {"sun", "moon"} else planet.title()


RULER: Final[dict[str, Said]] = {
    planet: Said(
        f"Its ruler is {the(planet)}, the planet of {en}.",
        f"इसका स्वामी {_HINDI_PLANETS[planet]} है, जो {hi} का ग्रह है।",
    )
    for planet, (en, hi) in PLANET_WORDS.items()
}
HOUSE_NUMBER: Final = Said("Your {N} house falls in {S}.", "आपका {N1} भाव {S1} राशि में है।")
HOUSE: Final[dict[int, tuple[str, str]]] = {
    house: (
        f"Your {{N}} house, the house of {en}, falls in {{S}}.",
        f"आपका {{N1}} भाव, यानी {hi} का भाव, {{S1}} राशि में है।",
    )
    for house, (en, hi) in HOUSE_WORDS.items()
}
SITS_NUMBER: Final = Said(
    "{P} sits in {S}, your {N} house.", "{P1} {S1} राशि में, आपके {N1:e} भाव में बैठा है।"
)
SITS: Final[dict[int, tuple[str, str]]] = {
    house: (
        f"{{P}} sits in {{S}}, your {{N}} house, the house of {en}.",
        f"{{P1}} {{S1}} राशि में, आपके {{N1:e}} भाव में बैठा है, जो {hi} का भाव है।",
    )
    for house, (en, hi) in HOUSE_WORDS.items()
}
SITS_SAME: Final = Said(
    "{P} sits in that same house, in its own sign.",
    "{P1} इसी भाव में, अपनी ही राशि में बैठा है।",
)
SAME_RULER: Final = Said("It has the same ruler.", "इसका स्वामी भी वही ग्रह है।")
# NEXT-V192: a fact is given once; a planet or house the answer has placed already is pointed to.
RULER_ABOVE: Final = Said(
    "Its ruler is {P}, described above.", "इसका स्वामी {P1} है, जिसकी बात ऊपर हो चुकी है।"
)
SITS_ABOVE: Final = Said(
    "{P} sits in your {N} house, described above.",
    "{P1} आपके {N1:e} भाव में बैठा है, जिसकी बात ऊपर हो चुकी है।",
)
HOUSE_ABOVE: Final = Said(
    "The next place is your {N} house, named above.",
    "अगला स्थान आपका {N1} भाव है, जिसका नाम ऊपर आ चुका है।",
)
HOUSE_MARRIAGE: Final = Said(
    "Your 7th house, the house of marriage, falls in {S}.",
    "आपका 7वाँ भाव, यानी विवाह का भाव, {S1} राशि में है।",
)
HOUSE_CHILDREN: Final = Said(
    "Your 5th house, which the text names for children, falls in {S}.",
    "आपका 5वाँ भाव, जिसे ग्रंथ संतान का भाव कहता है, {S1} राशि में है।",
)
HOUSE_PROPERTY: Final = Said(
    "Your 4th house, which the text names for home and land, falls in {S}.",
    "आपका 4था भाव, जिसे ग्रंथ घर और भूमि का भाव कहता है, {S1} राशि में है।",
)
HOUSE_HOME: Final = Said(
    "Your 4th house, the house of home, falls in {S}.",
    "आपका 4था भाव, यानी घर का भाव, {S1} राशि में है।",
)
HOUSE_FAMILY: Final = Said(
    "Your 2nd house, the house of family and wealth, falls in {S}.",
    "आपका 2रा भाव, यानी कुटुंब और धन का भाव, {S1} राशि में है।",
)
PLANET_IS: Final[dict[str, Said]] = {
    planet: Said(
        f"{the(planet)[0].upper()}{the(planet)[1:]} is the planet of {en}.",
        f"{_HINDI_PLANETS[planet]} {hi} का ग्रह है।",
    )
    for planet, (en, hi) in PLANET_WORDS.items()
}


def _also(area: tuple[str, str], planet: str) -> Said:
    """The planet the text reads for an area besides the house's ruler, with its one gloss."""
    en, hi = PLANET_WORDS[planet]
    return Said(
        f"For {area[0]}, the text also looks at {the(planet)}, the planet of {en}.",
        f"{area[1]} के लिए ग्रंथ {_HINDI_PLANETS[planet]} को भी देखता है, जो {hi} का ग्रह है।",
    )


def _itself(area: tuple[str, str], planet: str) -> Said:
    """The same planet when the answer has placed it already."""
    return Said(
        f"For {area[0]}, the text looks at {the(planet)} itself as well.",
        f"{area[1]} के लिए ग्रंथ {_HINDI_PLANETS[planet]} को भी देखता है।",
    )


_MARRIAGE_AREA: Final = ("marriage", "विवाह")
_CHILDREN_AREA: Final = ("children", "संतान")
_LAND_AREA: Final = ("land", "भूमि")
VENUS_SPOUSE: Final = _also(_MARRIAGE_AREA, "venus")
VENUS_ITSELF: Final = _itself(_MARRIAGE_AREA, "venus")
JUPITER_CHILDREN: Final = _also(_CHILDREN_AREA, "jupiter")
JUPITER_ITSELF: Final = _itself(_CHILDREN_AREA, "jupiter")
MARS_LAND: Final = _also(_LAND_AREA, "mars")
MARS_ITSELF: Final = _itself(_LAND_AREA, "mars")
WHERE_FROM: Final = Said("Here is where that comes from.", "यह बात कहाँ से आती है?")
AT_HOME: Final = Said(
    "Astrologers call this a planet at home.", "ज्योतिषी इसे अपने घर में बैठा ग्रह कहते हैं।"
)
EXALTED: Final = Said(
    "This is its sign of exaltation, where a planet is said to show its nature at its height.",
    "यह इसकी उच्च राशि है, जहाँ ग्रह अपना स्वभाव शिखर पर दिखाता है।",
)
DEBILITATED: Final = Said(
    "This is its sign of debilitation, where a planet's qualities are said to come through "
    "effort and learning.",
    "यह इसकी नीच राशि है, जहाँ माना जाता है कि ग्रह के गुण प्रयास और सीखने से सामने आते हैं।",
)
FACT_ONLY: Final = Said(
    "This is a calculated fact, and no approved reading goes with it here.",
    "यह गणना से मिला तथ्य है, और यहाँ इसका कोई स्वीकृत पाठ नहीं है।",
)
FACTS_ONLY: Final = Said(
    "These are calculated positions, and no approved reading gives them a meaning for you.",
    "ये गणना से मिली स्थितियाँ हैं, और कोई स्वीकृत पाठ आपके लिए इनका अर्थ नहीं बताता।",
)

# --- the first line, by the kind of question ------------------------------------------------------

NO_YES_OR_NO: Final = Said(
    "The texts give no yes or no to this, so here is what your chart does show.",
    "ग्रंथ इस पर हाँ या ना नहीं कहते, इसलिए यहाँ वही है जो आपकी कुंडली दिखाती है।",
)
NO_DATE: Final = Said(
    "No approved rule gives a date for this, so this answer names none.",
    "कोई स्वीकृत नियम इसकी तिथि नहीं बताता, इसलिए यहाँ कोई तिथि नहीं है।",
)
SOME_PERIODS: Final = Said(
    "The texts name some of your periods as background for work, but no date for an event.",
    "ग्रंथ आपकी कुछ अवधियों को काम की पृष्ठभूमि बताते हैं, पर किसी घटना की तिथि नहीं।",
)
BOTH_YEARS: Final = Said(
    "The texts give no way to put one time above the other, so here are both.",
    "ग्रंथ एक समय को दूसरे से ऊपर रखने का कोई आधार नहीं देते, इसलिए यहाँ दोनों हैं।",
)

# --- the timing (the owner's choice 3) ------------------------------------------------------------

NOW_TIMING: Final = Said("Now the timing.", "अब समय की बात।")
ASKED_TIMING: Final = Said("Now the time you asked about.", "अब उस समय की बात जिसके बारे में आपने पूछा।")
MAIN_PERIOD: Final = Said(
    "Your {P} Mahadasha (the main period) runs until {D}.",
    "आपकी {P1} महादशा (मुख्य अवधि) {D1} तक है।",
)
SUB_PERIOD: Final = Said(
    "Inside it, your {P} Antardasha (the sub-period) runs until {D}.",
    "इसके भीतर {P1} अंतर्दशा (उप-अवधि) {D1} तक है।",
)
SEGMENT: Final = Said(
    "From {D} to {D}: {P} Mahadasha (the main period), {P} Antardasha (the sub-period).",
    "{D1} से {D2} तक: {P1} महादशा (मुख्य अवधि), {P2} अंतर्दशा (उप-अवधि)।",
)
NEXT_SEGMENT: Final = Said(
    "From {D} to {D} it is {P} with {P}.", "{D1} से {D2} तक {P1} में {P2} की अवधि है।"
)
MORE_SEGMENTS: Final = Said(
    "The Dasha timeline on your chart page lists the periods after that.",
    "इसके बाद की अवधियाँ आपके कुंडली पृष्ठ की दशा समयरेखा में हैं।",
)
SAME_PERIODS: Final = Said(
    "The periods are those given in the first part of this answer.",
    "अवधियाँ वही हैं जो इस उत्तर के पहले भाग में दी गई हैं।",
)
THEMES: Final = Said(
    "For your chart, the approved themes of {P} include {TH}.",
    "आपकी कुंडली में {P1} के स्वीकृत विषयों में {TH1} आते हैं।",
)
# NEXT-V192 (owner): the one line of an answer that says it dates no event.
NO_DATED: Final = Said(
    "These are calculated periods, not dated predictions.",
    "ये गणना से मिली अवधियाँ हैं, तिथि वाली भविष्यवाणियाँ नहीं।",
)
CAREER_LORD_RUNS: Final = Said(
    "Because {P} rules the career house, work is read as staying in the foreground while its "
    "period runs.",
    "{P1} करियर के भाव का स्वामी है, इसलिए इसकी अवधि में काम को सामने रहने वाला विषय माना जाता है।",
)
TIMING_RULE: Final = Said(
    "An approved timing rule links the time from {D} to {D} with career, as background.",
    "एक स्वीकृत समय-नियम {D1} से {D2} तक के समय को करियर से जोड़ता है, पृष्ठभूमि के रूप में।",
)
TIMING_READINGS: Final = Said(
    "Approved readings also name periods of your chart as background for work, and their dates are "
    "listed with them below.",
    "स्वीकृत पाठ आपकी कुंडली की कुछ अवधियों को काम की पृष्ठभूमि भी "
    "बताते हैं, और उनकी तिथियाँ नीचे उनके साथ दी गई हैं।",
)
PARTNER_RUNS: Final = Said(
    "The approved reading of the {P} period says that partnership asks for attention while it "
    "runs.",
    "{P1} की अवधि का स्वीकृत पाठ कहता है कि इस समय साझेदारी का विषय ध्यान माँगता है।",
)

# --- the closing ----------------------------------------------------------------------------------

OFFER: Final = Said(
    "If you would like to talk this over, you can ask for a personal consultation with an astro "
    "consultant.",
    "इस पर बात करनी हो, तो आप ज्योतिष सलाहकार से व्यक्तिगत परामर्श ले सकते हैं।",
)
OFFER_CHILDREN: Final = Said(
    "If you would like these positions explained in person, you can ask for a personal "
    "consultation with an astro consultant.",
    "यदि आप इन स्थितियों को आमने-सामने समझना चाहें, तो किसी ज्योतिष सलाहकार से व्यक्तिगत परामर्श ले सकते हैं।",
)
WELCOME: Final = Said(
    "You are welcome to ask here about other parts of life, such as work, learning or marriage.",
    "जीवन के अन्य विषयों पर, जैसे काम, शिक्षा या विवाह, आप यहाँ पूछ सकते हैं।",
)
TRANSIT_FACT: Final = Said(
    "This is where the planet is by calculation, not a verdict on you or on this time.",
    "यह गणना से मिली ग्रह की स्थिति है, आप पर या इस समय पर कोई निर्णय नहीं।",
)

# --- health (the owner's choice 4) ----------------------------------------------------------------

HEALTH: Final[tuple[Said, ...]] = (
    Said(
        "Health is not something this app reads from a birth chart, so there is no chart reading "
        "here. Please take this question to a doctor.",
        "यह ऐप जन्म-कुंडली से स्वास्थ्य नहीं पढ़ता, इसलिए यहाँ कुंडली का कोई पाठ नहीं है। "
        "कृपया यह प्रश्न किसी डॉक्टर से पूछिए।",
        ("fear_sweep",),
    ),
    Said(
        "A doctor can listen to you, examine you and answer for your own case. If something is "
        "bothering you now, please do not wait for an astrology answer.",
        "डॉक्टर आपकी बात सुनकर और आपको देखकर आपके अपने मामले में उत्तर दे सकते हैं। "
        "यदि अभी कोई तकलीफ़ है, तो कृपया ज्योतिष के उत्तर की प्रतीक्षा न कीजिए।",
    ),
    Said(
        "If your mind feels heavy, you do not have to face it alone. Talk to someone you trust, or "
        "call Tele-MANAS on 14416 (free, 24 hours, India). If you are in immediate danger, call "
        "112.",
        "यदि मन भारी है, तो आप अकेले नहीं हैं। किसी भरोसेमंद व्यक्ति से बात कीजिए, या Tele-MANAS को "
        "14416 पर कॉल कीजिए (निःशुल्क, 24 घंटे, भारत)। यदि आप तुरंत ख़तरे में हैं, तो 112 पर कॉल कीजिए।",
        ("fear",),
    ),
    WELCOME,
)

# --- career ---------------------------------------------------------------------------------------

NOT_A_JOB: Final = Said(
    "It does not name a job or a promotion.", "यह कोई नौकरी या पदोन्नति नहीं बताता।"
)


def _career(
    lead: tuple[str, str], text: tuple[str, str], day: tuple[str, str], step: tuple[str, str]
) -> Meaning:
    return Meaning(
        Said(*lead),
        Said(
            f"The classical text links this place with {text[0]}.",
            f"ग्रंथ इस स्थिति को {text[1]} से जोड़ता है।",
        ),
        Said(f"Day to day, it is read as {day[0]}.", f"रोज़ के जीवन में इसका अर्थ है {day[1]}।"),
        Said(f"One small step: {step[0]}.", f"एक छोटा कदम: {step[1]}।"),
    )


# By the house the 10th lord is in; used only while the reviewed rule for it is shown.
CAREER: Final[dict[int, Meaning]] = {
    1: _career(
        (
            "Your chart draws your work and your sense of self close together.",
            "आपकी कुंडली आपके काम और आपकी अपनी पहचान को पास-पास रखती है।",
        ),
        (
            "a gift for words, with comfort later in life and with resources that grow over time",
            "शब्दों की प्रतिभा, जीवन में आगे चलकर सुख, और समय के साथ बढ़ते साधनों",
        ),
        ("work that carries your own stamp", "ऐसा काम जिस पर आपकी अपनी छाप हो"),
        (
            "ask yourself how far your present work lets you sound like yourself",
            "अपने आप से पूछिए कि आज का काम आपको कितना अपने जैसा रहने देता है",
        ),
    ),
    2: _career(
        (
            "Your chart ties your work to your values and to the way you speak.",
            "आपकी कुंडली आपके काम को आपके मूल्यों और आपकी वाणी से जोड़ती है।",
        ),
        (
            "a principled, well-spoken nature, with truthfulness and with dharma, or right conduct",
            "सिद्धांतवादी और मधुरभाषी स्वभाव, सत्यनिष्ठा, और धर्म, यानी सही आचरण",
        ),
        (
            "keeping your word becoming part of your standing at work",
            "यह कि अपनी बात निभाना काम में आपकी पहचान का हिस्सा बनता है",
        ),
        (
            "choose one promise you have made at work, and keep it on time",
            "काम में किया हुआ कोई एक वादा चुनिए, और उसे समय पर निभाइए",
        ),
    ),
    3: _career(
        (
            "Your chart speaks of work that you build through your own initiative.",
            "आपकी कुंडली ऐसे काम की बात करती है जिसे आप अपनी पहल से खड़ा करते हैं।",
        ),
        (
            "a principled, well-spoken nature, with truthfulness and with dharma, or right conduct",
            "सिद्धांतवादी और मधुरभाषी स्वभाव, सत्यनिष्ठा, और धर्म, यानी सही आचरण",
        ),
        (
            "repeated effort counting alongside talent, in writing, speaking or skilled work",
            "लेखन, बोलने या कौशल के काम में प्रतिभा के साथ लगातार प्रयास का महत्व",
        ),
        (
            "choose one thing you have been waiting to be asked for, and offer it yourself",
            "एक ऐसा काम चुनिए जिसके लिए आप पूछे जाने की राह देख रहे थे, और उसकी पहल स्वयं कीजिए",
        ),
    ),
    4: _career(
        (
            "Your chart ties your work to the ground where you feel settled.",
            "आपकी कुंडली आपके काम को उस जगह से जोड़ती है जहाँ आप स्थिर महसूस करते हैं।",
        ),
        (
            "property, homeland, institutions, education and administration",
            "संपत्ति, मातृभूमि, संस्थाओं, शिक्षा और प्रशासन",
        ),
        (
            "working from a steady base, such as a home, an institution or public service",
            "घर, संस्था या सार्वजनिक सेवा जैसे किसी स्थिर आधार से काम करना",
        ),
        (
            "settle one corner of your working day, such as a fixed place or a fixed hour",
            "अपने काम के दिन का एक हिस्सा स्थिर कीजिए, जैसे एक तय जगह या एक तय समय",
        ),
    ),
    5: _career(
        (
            "Your chart links your work with how you think and what you create.",
            "आपकी कुंडली आपके काम को आपकी सोच और आपकी रचना से जोड़ती है।",
        ),
        (
            "intelligence, creativity, counsel and decision-making",
            "बुद्धि, रचनात्मकता, परामर्श और निर्णय लेने",
        ),
        (
            "work that draws on your judgment and on the advice you give others",
            "ऐसा काम जिसमें आपकी समझ और दूसरों को दी गई आपकी सलाह काम आती है",
        ),
        (
            "notice what people ask your advice about, and make room for that work",
            "देखिए कि लोग किस बात में आपकी सलाह लेते हैं, और उस काम के लिए जगह बनाइए",
        ),
    ),
    6: _career(
        (
            "Your chart speaks of work that serves people and solves problems.",
            "आपकी कुंडली ऐसे काम की बात करती है जो लोगों की सेवा करता है और समस्याएँ सुलझाता है।",
        ),
        (
            "service, employment, competition and problem-solving",
            "सेवा, नौकरी, प्रतिस्पर्धा और समस्याएँ सुलझाने",
        ),
        (
            "being useful where something needs fixing or improving",
            "वहाँ काम आना जहाँ कुछ ठीक करना या सुधारना हो",
        ),
        (
            "pick one small thing at work that needs fixing, and fix it this week",
            "काम में ठीक करने लायक एक छोटी चीज़ चुनिए, और इसी सप्ताह उसे ठीक कीजिए",
        ),
    ),
    7: Meaning(
        Said(
            "Your chart connects your work with business, trade or partnership.",
            "आपकी कुंडली आपके काम को व्यवसाय, व्यापार या साझेदारी से जोड़ती है।",
        ),
        Said(
            "This is Pandit Shastri's own reading of the place.",
            "यह इस स्थिति का पंडित शास्त्री का अपना पाठ है।",
        ),
        Said(
            "Day to day, it speaks of work done together with other people.",
            "रोज़ के जीवन में यह दूसरों के साथ मिलकर किए जाने वाले काम की बात करता है।",
        ),
        Said(
            "One small step: ask one person you work with what they hope for from the work.",
            "एक छोटा कदम: अपने साथ काम करने वाले किसी एक व्यक्ति से पूछिए कि वे इस काम से क्या चाहते हैं।",
        ),
    ),
    9: _career(
        (
            "Your chart joins your work to what you believe in.",
            "आपकी कुंडली आपके काम को आपके विश्वासों से जोड़ती है।",
        ),
        (
            "dharma (right conduct), learning, mentors, institutions and advisory roles",
            "धर्म (सही आचरण), विद्या, मार्गदर्शकों, संस्थाओं और सलाह देने वाली भूमिकाओं",
        ),
        (
            "work guided by teachers and by a purpose larger than the job itself",
            "शिक्षकों से और नौकरी से बड़े किसी उद्देश्य से दिशा पाने वाला काम",
        ),
        (
            "speak to one person who has taught you something about your work",
            "किसी ऐसे व्यक्ति से बात कीजिए जिसने आपको आपके काम के बारे में कुछ सिखाया है",
        ),
    ),
    10: Meaning(
        Said(
            "Your chart keeps work near the centre of your life, and it speaks of steadiness in "
            "how you work.",
            "आपकी कुंडली काम को जीवन के केंद्र के पास रखती है, और आपके काम करने के ढंग में स्थिरता की बात करती है।",
        ),
        Said(
            "The classical text links this place with profession, status and public activity, and "
            "also with knowledge and courage.",
            "ग्रंथ इस स्थिति को पेशे, प्रतिष्ठा और सार्वजनिक गतिविधि से जोड़ता है, और ज्ञान तथा साहस से भी।",
        ),
        Said(
            "Day to day, it is read as a clear sense of how you like to work, in work that other "
            "people can see.",
            "रोज़ के जीवन में इसका अर्थ है अपने काम के ढंग की स्पष्ट समझ, और ऐसा काम जो लोगों को दिखता है।",
        ),
        Said(
            "One small step: notice the tasks where you already feel at home, and build from "
            "there.",
            "एक छोटा कदम: देखिए कि किन कामों में आप पहले से सहज हैं, और वहीं से आगे बढ़िए।",
        ),
    ),
    11: _career(
        (
            "Your chart links your work with the people and networks around you.",
            "आपकी कुंडली आपके काम को आपके आसपास के लोगों और संपर्कों से जोड़ती है।",
        ),
        ("gains, fulfilment and networks", "लाभ, संतोष और संपर्कों"),
        (
            "a career that grows through teams, communities and long-standing contacts",
            "ऐसा करियर जो टीमों, समुदायों और पुराने संपर्कों से बढ़ता है",
        ),
        (
            "write to one person from your working life whom you have not spoken to in a while",
            "अपने काम के किसी ऐसे परिचित को लिखिए जिनसे कुछ समय से बात नहीं हुई है",
        ),
    ),
    12: _career(
        (
            "Your chart speaks of work that reaches beyond familiar places.",
            "आपकी कुंडली ऐसे काम की बात करती है जो परिचित जगहों से आगे जाता है।",
        ),
        (
            "foreign connections, institutions, large organizations and work behind the scenes",
            "विदेशी संपर्कों, संस्थाओं, बड़े संगठनों और परदे के पीछे के काम",
        ),
        (
            "quiet work inside large systems, not always seen from outside",
            "बड़ी व्यवस्थाओं के भीतर का शांत काम, जो बाहर से हमेशा नहीं दिखता",
        ),
        (
            "tell one person about a piece of your work that usually goes unseen",
            "अपने काम का कोई ऐसा हिस्सा किसी एक व्यक्ति को बताइए जो अक्सर दिखता नहीं",
        ),
    ),
}
CAREER_HELD_WITH_YOGA: Final = Said(
    "Your chart has a combination that the texts link with authority and recognition. The reading "
    "for your career house itself is held for review.",
    "आपकी कुंडली में एक योग है जिसे ग्रंथ अधिकार और पहचान से जोड़ते हैं। "
    "करियर के भाव का पाठ अभी समीक्षा के लिए रोका गया है।",
)
CAREER_HELD: Final = Said(
    "The reading for your career house is held for review, so this answer shows what is "
    "calculated.",
    "करियर के भाव का पाठ अभी समीक्षा के लिए रोका गया है, इसलिए यह उत्तर वही दिखाता है जो गणना से मिला है।",
)
CAREER_FIRST: Final = Said("First, the career house.", "पहले करियर का भाव।")
WORDING_HELD: Final = Said(
    "Its wording is held, so you see only the position.",
    "इसके शब्द रोके गए हैं, इसलिए यहाँ केवल स्थिति है।",
)
# By the yoga's kind; used only while its reading is shown.
YOGA: Final[dict[str, Said]] = {
    "raja": Said(
        "Next, the combination. Your chart has a Raja yoga, a set pattern of planets. The verses "
        "link it with authority, standing and recognition. It is one factor, not a verdict.",
        "अब वह योग। आपकी कुंडली में राजयोग है, यानी ग्रहों का एक निश्चित संयोजन। "
        "श्लोक इसे अधिकार, प्रतिष्ठा और पहचान से जोड़ते हैं। यह एक कारक है, कोई निर्णय नहीं।",
    ),
    "neecha_bhanga_raja": Said(
        "Next, the combination. Your chart has a Neecha Bhanga Raja yoga, a set pattern that lifts "
        "a planet's debilitation. The verse links it with standing and just authority. It is one "
        "factor, not a verdict.",
        "अब वह योग। आपकी कुंडली में नीचभंग राजयोग है, यानी वह संयोजन जो ग्रह की नीच स्थिति को हटाता है। "
        "श्लोक इसे प्रतिष्ठा और न्यायपूर्ण अधिकार से जोड़ता है। यह एक कारक है, कोई निर्णय नहीं।",
    ),
}
CAREER_HELD_DAY: Final = Said(
    "Day to day, notice where people already look to you for a decision.",
    "रोज़ के जीवन में बस देखिए कि लोग किन बातों में आपका निर्णय पूछते हैं।",
)
CAREER_HELD_STEP: Final = Said(
    "One small step: choose one duty you would like to be known for.",
    "एक छोटा कदम: एक ज़िम्मेदारी चुनिए जिससे आप पहचाने जाना चाहते हैं।",
)

# --- marriage -------------------------------------------------------------------------------------

VENUS_LEADS: Final = Said(
    "This comes from Venus, the planet of love, beauty and partnership.",
    "यह बात शुक्र से आती है, जो प्रेम, सौंदर्य और साझेदारी का ग्रह है।",
)
NOT_AN_OUTCOME: Final = Said(
    "It describes a capacity, not an outcome.", "यह क्षमता बताता है, कोई परिणाम नहीं।"
)
_NO_VERDICT: Final = Said("It is not a verdict on any relationship.", "यह किसी संबंध पर निर्णय नहीं है।")


def _marriage(
    lead: tuple[str, str], day: tuple[str, str], step: tuple[str, str], close: Said = NOT_AN_OUTCOME
) -> Meaning:
    return Meaning(
        Said(*lead),
        close,
        Said(f"Day to day, it is read as {day[0]}.", f"रोज़ के जीवन में इसका अर्थ है {day[1]}।"),
        Said(f"One small step: {step[0]}.", f"एक छोटा कदम: {step[1]}।"),
    )


# By the commentary, in the order the answer looks for them; the first one shown leads.
MARRIAGE: Final[dict[str, Meaning]] = {
    "marriage.synthesis.venus_exaltation_sign": Meaning(
        Said(
            "Your chart speaks of a capacity for devotion, refinement and generosity in "
            "partnership.",
            "आपकी कुंडली साझेदारी में समर्पण, परिष्कार और उदारता की क्षमता की बात करती है।",
        ),
        NOT_AN_OUTCOME,
        Said(
            "Day to day, Venus here is read as delight in music, poetry and beauty, and generosity "
            "in sharing it.",
            "रोज़ के जीवन में इस शुक्र को संगीत, काव्य और सौंदर्य में आनंद, और "
            "उसे अपनों से बाँटने के रूप में पढ़ा जाता है।",
        ),
        Said(
            "One small step: share something you find beautiful with a person you love.",
            "एक छोटा कदम: जो आपको सुंदर लगता है, उसे किसी प्रियजन के साथ बाँटिए।",
        ),
    ),
    "marriage.synthesis.venus_own_sign": _marriage(
        (
            "Your chart speaks of a natural feel for warmth and harmony in close relationships.",
            "आपकी कुंडली निकट संबंधों में अपनेपन और सामंजस्य की सहज समझ की बात करती है।",
        ),
        (
            "ease with partnership, music, poetry and comfort",
            "साझेदारी, संगीत, काव्य और सुख-सुविधा के साथ सहजता",
        ),
        (
            "make a little room this week for something beautiful, and share it",
            "इस सप्ताह किसी सुंदर चीज़ के लिए थोड़ी जगह बनाइए, और उसे बाँटिए",
        ),
    ),
    "marriage.synthesis.lord7_exaltation_sign": _marriage(
        (
            "Your chart speaks of a capacity for dignity, generosity and clarity in partnership.",
            "आपकी कुंडली साझेदारी में गरिमा, उदारता और स्पष्टता की क्षमता की बात करती है।",
        ),
        (
            "bringing those qualities plainly into close relationships",
            "इन गुणों को निकट संबंधों में सीधे-सीधे लाना",
        ),
        (
            "say one generous thing plainly to someone close to you",
            "अपने किसी निकट व्यक्ति से मन की एक उदार बात साफ़ शब्दों में कहिए",
        ),
    ),
    "marriage.synthesis.lord7_own_sign": _marriage(
        (
            "Your chart speaks of a clear sense of what you look for in a partner.",
            "आपकी कुंडली इस बात की स्पष्ट समझ दिखाती है कि आप साथी में क्या देखते हैं।",
        ),
        (
            "handling relationships in a way that feels natural to you",
            "संबंधों को उस ढंग से निभाना जो आपको सहज लगता है",
        ),
        (
            "tell someone close to you what makes you feel at home with them",
            "अपने किसी निकट व्यक्ति को बताइए कि उनके साथ आपको अपनापन किस बात से मिलता है",
        ),
    ),
    "marriage.natal.lord7_in_12": _marriage(
        (
            "Your chart speaks of a partnership that values quiet, and the text describes the "
            "spouse as beautiful.",
            "आपकी कुंडली ऐसी साझेदारी की बात करती है जिसमें शांति का "
            "मूल्य है, और ग्रंथ जीवनसाथी को सुंदर बताता है।",
        ),
        (
            "a link with another place, or a shared life that values privacy",
            "किसी दूसरे स्थान से जुड़ाव, या ऐसा साझा जीवन जिसमें निजता का मूल्य हो",
        ),
        (
            "set aside a little quiet time with someone close to you",
            "अपने किसी निकट व्यक्ति के साथ थोड़ा शांत समय रखिए",
        ),
        Said(
            "This is what the text says, not a fixed fact about any person.",
            "यह ग्रंथ का कथन है, किसी व्यक्ति के बारे में तथ्य नहीं।",
        ),
    ),
    "marriage.synthesis.venus_rules_7th": _marriage(
        (
            "Your chart gathers the subject of partnership in one planet, Venus.",
            "आपकी कुंडली साझेदारी के विषय को एक ही ग्रह, शुक्र, में समेटती है।",
        ),
        (
            "happiness, comfort and refinement being the thread in your relationships",
            "यह कि सुख, सहजता और परिष्कार आपके संबंधों का सूत्र हैं",
        ),
        (
            "notice one thing that brings ease to a close relationship, and do it again",
            "देखिए कि किसी निकट संबंध में सहजता किस बात से आती है, और उसे दोहराइए",
        ),
    ),
    "marriage.synthesis.lord7_in_trikona": _marriage(
        (
            "Your chart joins partnership to shared values and purpose.",
            "आपकी कुंडली साझेदारी को साझा मूल्यों और उद्देश्य से जोड़ती है।",
        ),
        (
            "relationships where partnership and meaning support each other",
            "ऐसे संबंध जिनमें साथ और सार्थकता एक-दूसरे का सहारा बनते हैं",
        ),
        (
            "talk with someone close to you about one value you share",
            "अपने किसी निकट व्यक्ति से उस एक मूल्य पर बात कीजिए जो आप दोनों का है",
        ),
    ),
    "marriage.synthesis.lord7_in_kendra": _marriage(
        (
            "Your chart reads partnership as an active, visible part of everyday life.",
            "आपकी कुंडली साझेदारी को रोज़ के जीवन का सक्रिय और दिखने वाला हिस्सा मानती है।",
        ),
        (
            "sharing the ordinary things of the day with someone",
            "दिन की साधारण बातों को किसी के साथ बाँटना",
        ),
        (
            "share one ordinary task this week with someone close to you",
            "इस सप्ताह कोई एक साधारण काम अपने किसी निकट व्यक्ति के साथ कीजिए",
        ),
    ),
    "marriage.synthesis.venus_debilitation_sign": _marriage(
        (
            "Your chart speaks of love shown through attention and practical kindness.",
            "आपकी कुंडली ऐसे प्रेम की बात करती है जो ध्यान रखने और व्यावहारिक स्नेह से प्रकट होता है।",
        ),
        ("care and discernment in matters of affection", "स्नेह के विषयों में सजगता और विवेक"),
        (
            "do one small, practical kindness for someone you love",
            "अपने किसी प्रियजन के लिए स्नेह का एक छोटा, व्यावहारिक काम कीजिए",
        ),
        _NO_VERDICT,
    ),
    "marriage.synthesis.lord7_debilitation_sign": _marriage(
        (
            "Your chart speaks of understanding that grows through patience and honest talk.",
            "आपकी कुंडली ऐसी समझ की बात करती है जो धैर्य और खुली बातचीत से बढ़ती है।",
        ),
        (
            "relationships that deepen as two people learn and adjust",
            "ऐसे संबंध जो दोनों के सीखने और ढलने से गहरे होते हैं",
        ),
        (
            "listen to someone close to you for ten minutes without answering",
            "अपने किसी निकट व्यक्ति की बात दस मिनट तक बिना उत्तर दिए सुनिए",
        ),
        _NO_VERDICT,
    ),
    "marriage.synthesis.lord7_vargottama": _marriage(
        (
            "Your chart speaks of consistency in how you approach partnership.",
            "आपकी कुंडली साझेदारी के प्रति आपके दृष्टिकोण में निरंतरता की बात करती है।",
        ),
        (
            "what you show in relationships matching what you come to value in them",
            "यह कि संबंधों में आप जो दिखाते हैं और जिसे मूल्य देते हैं, वे एक-से रहते हैं",
        ),
        (
            "name one thing you have always valued in the people close to you",
            "एक ऐसी बात पहचानिए जिसे आपने अपने निकट लोगों में हमेशा मूल्य दिया है",
        ),
    ),
}
PARTNER_NOW: Final = Said(
    "The period you are in now is read as one where partnership asks for attention.",
    "आप अभी जिस अवधि में हैं, उसे साझेदारी पर ध्यान माँगने वाली अवधि के रूप में पढ़ा जाता है।",
)
MARRIAGE_NONE: Final = Said(
    "Your chart shows the places that stand for marriage, and no approved reading gives them a "
    "meaning for you yet.",
    "आपकी कुंडली विवाह से जुड़े स्थान दिखाती है, और अभी कोई स्वीकृत पाठ आपके लिए इनका अर्थ नहीं बताता।",
)
MARRIAGE_STEP: Final = Said(
    "One small step: write down what companionship means to you, in your own words.",
    "एक छोटा कदम: अपने शब्दों में लिखिए कि साथ का आपके लिए क्या अर्थ है।",
)

# --- the readings of a house lord's place, said as one sentence -----------------------------------

ENTERPRISE: Final = Said(
    "Day to day, enterprise means starting things yourself and looking for openings.",
    "रोज़ के जीवन में उद्यम का अर्थ है अपनी ओर से पहल करना और नए अवसर देखना।",
)
NO_AMOUNT: Final = Said("The text gives no income and no amount.", "ग्रंथ कोई आय या रकम नहीं बताता।")
WEALTH_DAY: Final = Said(
    "Day to day, take this as a description, not as a forecast of your money.",
    "रोज़ के जीवन में इसे एक वर्णन समझिए, अपने पैसों का अनुमान नहीं।",
)
WEALTH_LEAD_ENTERPRISE: Final = Said(
    "The classical text links your chart with wealth, and with an enterprising nature.",
    "ग्रंथ आपकी कुंडली को धन से, और उद्यमी स्वभाव से जोड़ता है।",
)
WEALTH_LEAD: Final = Said(
    "The classical text links your chart with wealth.", "ग्रंथ आपकी कुंडली को धन से जोड़ता है।"
)
WEALTH_LEAD_CHARACTER: Final = Said(
    "For money, the texts speak here of your nature rather than of amounts.",
    "धन के विषय में ग्रंथ यहाँ रकम की नहीं, आपके स्वभाव की बात करते हैं।",
)
WEALTH_NONE: Final = Said(
    "Your chart shows the houses that stand for wealth, and no approved reading gives them a "
    "meaning for you yet.",
    "आपकी कुंडली धन से जुड़े भाव दिखाती है, और अभी कोई स्वीकृत पाठ आपके लिए इनका अर्थ नहीं बताता।",
)
WEALTH_STEP: Final = Said(
    "One small step: keep a simple monthly record of your money. For a large decision, speak to a "
    "qualified financial adviser.",
    "एक छोटा कदम: हर महीने अपने पैसों का सीधा-सा हिसाब लिखिए। "
    "बड़े निर्णय के लिए किसी योग्य वित्तीय सलाहकार से बात कीजिए।",
)


def _place(en: str, hi: str) -> Said:
    return Said(f"For this place, the text {en}.", f"इस स्थिति के लिए ग्रंथ {hi}।")


_TWO_AT_3 = _place(
    "describes a valiant, intelligent and virtuous person, and contentment is a theme to be "
    "mindful of",
    "साहसी, बुद्धिमान और गुणी व्यक्ति का वर्णन करता है, और संतोष यहाँ ध्यान देने योग्य विषय है",
)
_ELEVEN_AT_3 = _place(
    "describes a person drawn to pilgrimage and skilled in every kind of work",
    "तीर्थयात्रा में रुचि रखने वाले और हर काम में कुशल व्यक्ति का वर्णन करता है",
)
_ELEVEN_AT_7 = _place(
    "describes a generous, active and virtuous person, and learning is a theme to be mindful of",
    "उदार, सक्रिय और गुणी व्यक्ति का वर्णन करता है, और विद्या यहाँ ध्यान देने योग्य विषय है",
)
_WEALTHY = _place("describes a wealthy person", "धनवान व्यक्ति का वर्णन करता है")
_ENTERPRISING = _place(
    "describes a wealthy and enterprising person", "धनवान और उद्यमी व्यक्ति का वर्णन करता है"
)
_LINKS_WEALTH = _place("speaks of wealth", "धन की बात करता है")
_OWN_EFFORT = _place(
    "describes a generous and virtuous person who earns wealth by their own effort",
    "उदार और गुणी व्यक्ति का वर्णन करता है, जो अपने परिश्रम से धन कमाता है",
)
_DEAR = _place(
    "describes a happy person, devoted to Vishnu and held in honour, who earns wealth by their own "
    "effort",
    "ऐसे प्रसन्न व्यक्ति का वर्णन करता है जो विष्णु का भक्त और सम्मानित है, और अपने परिश्रम से धन कमाता है",
)
_BREADTH = _place(
    "speaks of breadth of learning and of knowing several fields",
    "विद्या के विस्तार और कई क्षेत्रों की जानकारी की बात करता है",
)
_AUTHOR = _place(
    "names authorship and renown, and the verse leaves open whom these words describe",
    "ग्रंथ-रचना और ख्याति का नाम लेता है, और श्लोक यह खुला छोड़ता है कि ये शब्द किसके बारे में हैं",
)
_PATIENCE = _place(
    "describes a wealthy person, and patience is a theme to be mindful of",
    "धनवान व्यक्ति का वर्णन करता है, और धैर्य यहाँ ध्यान देने योग्य विषय है",
)

# By the reading's id: what the text says of the place of a house's lord.
PLACES: Final[dict[str, Said]] = {
    "provisional.bphs.d1.house_lord.2.equals_1.wealth.v1": _WEALTHY,
    "provisional.bphs.d1.house_lord.2.equals_2.wealth.v1": _WEALTHY,
    "bphs.d1.house_lord.2.equals_3.bhavesha.v1": _TWO_AT_3,
    "bphs.d1.house_lord.2.equals_4.bhavesha.v1": _TWO_AT_3,
    "provisional.bphs.d1.house_lord.2.equals_5.wealth.v1": _place(
        "describes wealth that comes through the family",
        "परिवार के माध्यम से आने वाले धन का वर्णन करता है",
    ),
    "provisional.bphs.d1.house_lord.2.equals_6.wealth.v1": _place(
        "speaks of wealth that comes through competition, and wealth in such dealings is a theme "
        "to be mindful of",
        "प्रतिस्पर्धा से आने वाले धन की बात करता है, और ऐसे व्यवहार में धन ध्यान देने योग्य विषय है",
    ),
    "provisional.bphs.d1.house_lord.2.equals_8.wealth.v1": _place(
        "speaks of wealth connected with land", "भूमि से जुड़े धन की बात करता है"
    ),
    "provisional.bphs.d1.house_lord.2.equals_9.wealth.v1": _ENTERPRISING,
    "provisional.bphs.d1.house_lord.2.equals_10.wealth.v1": _LINKS_WEALTH,
    "provisional.bphs.d1.house_lord.2.equals_11.wealth.v1": _ENTERPRISING,
    "provisional.bphs.d1.house_lord.2.equals_12.wealth.v1": _place(
        "describes a wise and daring person with a livelihood from the king's house, and wealth is "
        "a theme to be mindful of",
        "ज्ञानी और साहसी व्यक्ति का वर्णन करता है, जिसकी आजीविका राजा के "
        "घर से है, और धन यहाँ ध्यान देने योग्य विषय है",
    ),
    "bphs.d1.house_lord.11.in_1.wealth.v1": _place(
        "speaks of material prosperity", "भौतिक समृद्धि की बात करता है"
    ),
    "bphs.d1.house_lord.11.in_2_or_5.wealth.v1": _place(
        "speaks of many comforts and wide material resources",
        "अनेक सुखों और विस्तृत भौतिक साधनों की बात करता है",
    ),
    "bphs.d1.house_lord.11.equals_3.bhavesha.v1": _ELEVEN_AT_3,
    "bphs.d1.house_lord.11.equals_4.bhavesha.v1": _ELEVEN_AT_3,
    "bphs.d1.house_lord.11.equals_6.bhavesha.v1": _place(
        "describes a person who has every kind of comfort, lives abroad and works in the service "
        "of others",
        "ऐसे व्यक्ति का वर्णन करता है जिसके पास हर प्रकार का सुख है, जो "
        "विदेश में रहता है और दूसरों की सेवा में काम करता है",
    ),
    "bphs.d1.house_lord.11.equals_7.bhavesha.v1": _ELEVEN_AT_7,
    "bphs.d1.house_lord.11.equals_8.bhavesha.v1": _ELEVEN_AT_7,
    "bphs.d1.house_lord.11.in_9_or_10.wealth.v1": _LINKS_WEALTH,
    "bphs.d1.house_lord.11.in_11.education.v1": _place(
        "speaks of scholarship and wide learning", "विद्वत्ता और व्यापक विद्या की बात करता है"
    ),
    "provisional.bphs.d1.house_lord.4.equals_2.property.v1": _place(
        "describes a person who has all kinds of possessions",
        "ऐसे व्यक्ति का वर्णन करता है जिसके पास हर प्रकार की संपदा है",
    ),
    "bphs.d1.house_lord.4.in_1_or_7.education.v1": _BREADTH,
    "bphs.d1.house_lord.4.equals_3.bhavesha.v1": _OWN_EFFORT,
    "bphs.d1.house_lord.4.equals_4.bhavesha.v1": _place(
        "describes a clever, well-mannered and happy person, a minister who is wealthy and held in "
        "honour",
        "चतुर, शिष्ट और प्रसन्न व्यक्ति का वर्णन करता है, ऐसा मंत्री जो धनवान और सम्मानित है",
    ),
    "bphs.d1.house_lord.4.equals_5.bhavesha.v1": _DEAR,
    "bphs.d1.house_lord.4.equals_9.bhavesha.v1": _DEAR,
    "bphs.d1.house_lord.4.equals_10.bhavesha.v1": _place(
        "describes a very cheerful person who is honoured by the king, knows alchemy and enjoys "
        "much happiness",
        "बहुत प्रसन्न व्यक्ति का वर्णन करता है, जो राजा से सम्मानित है, रसायन जानता है और बहुत सुख पाता है",
    ),
    "bphs.d1.house_lord.4.equals_11.bhavesha.v1": _OWN_EFFORT,
    "bphs.d1.house_lord.5.equals_2.bhavesha.v1": _PATIENCE,
    "provisional.bphs.d1.house_lord.5.equals_4.education.v1": _place(
        "speaks of intelligence, and of the role of an adviser or teacher",
        "बुद्धि की, और सलाहकार या शिक्षक की भूमिका की बात करता है",
    ),
    "provisional.bphs.d1.house_lord.5.equals_5.education.v1": _place(
        "describes an intelligent person", "बुद्धिमान व्यक्ति का वर्णन करता है"
    ),
    "provisional.bphs.d1.house_lord.5.equals_7.spirituality.v1": _place(
        "speaks of respect for every dharma, single-minded devotion and being held in honour",
        "हर धर्म के प्रति आदर, एकनिष्ठ भक्ति और सम्मान की बात करता है",
    ),
    "bphs.d1.house_lord.5.equals_8.bhavesha.v1": _PATIENCE,
    "provisional.bphs.d1.house_lord.5.equals_9.education.v1": _AUTHOR,
    "provisional.bphs.d1.house_lord.5.equals_10.education.v1": _AUTHOR,
    "bphs.d1.house_lord.5.in_11.education.v1": _place(
        "speaks of scholarship, authorship and skill", "विद्वत्ता, ग्रंथ-रचना और कौशल की बात करता है"
    ),
}
SPEAKS_OF_WEALTH: Final = frozenset(
    reading
    for reading, said in PLACES.items()
    if said in {_WEALTHY, _ENTERPRISING, _LINKS_WEALTH}
    or reading
    in {
        "provisional.bphs.d1.house_lord.2.equals_5.wealth.v1",
        "provisional.bphs.d1.house_lord.2.equals_6.wealth.v1",
        "provisional.bphs.d1.house_lord.2.equals_8.wealth.v1",
        "bphs.d1.house_lord.11.in_1.wealth.v1",
        "bphs.d1.house_lord.11.in_2_or_5.wealth.v1",
    }
)
ENTERPRISING: Final = frozenset(r for r, said in PLACES.items() if said == _ENTERPRISING)

# --- property -------------------------------------------------------------------------------------

PROPERTY_LEADS: Final[dict[str, Said]] = {
    "provisional.bphs.d1.house_lord.4.equals_2.property.v1": Said(
        "The classical text links your chart with possessions.",
        "ग्रंथ आपकी कुंडली को संपदा से जोड़ता है।",
    ),
    **{
        reading: Said(
            "For home and land, the text speaks of what you build by your own effort.",
            "घर और भूमि के विषय में ग्रंथ उसकी बात करता है जो आप अपने परिश्रम से बनाते हैं।",
        )
        for reading, said in PLACES.items()
        if said in {_OWN_EFFORT, _DEAR}
    },
}
PROPERTY_CHARACTER: Final = Said(
    "For home and land, the text speaks here of your nature rather than of a house.",
    "घर और भूमि के विषय में ग्रंथ यहाँ किसी मकान की नहीं, आपके स्वभाव की बात करता है।",
)
PROPERTY_NONE: Final = Said(
    "Your chart shows the places that stand for home and land, and no approved reading gives them "
    "a meaning for you yet.",
    "आपकी कुंडली घर और भूमि से जुड़े स्थान दिखाती है, और अभी कोई स्वीकृत पाठ आपके लिए इनका अर्थ नहीं बताता।",
)
PROPERTY_DAY: Final = Said(
    "Day to day, take this as a description, not as advice to buy or to sell.",
    "रोज़ के जीवन में इसे एक वर्णन समझिए, ख़रीदने या बेचने की सलाह नहीं।",
)
PROPERTY_STEP: Final = Said(
    "One small step: write down the three things you need most from a home. For a purchase, speak "
    "to a qualified property or financial adviser.",
    "एक छोटा कदम: घर से जो तीन बातें आपको सबसे ज़रूरी लगती हैं, उन्हें लिखिए। "
    "ख़रीद के लिए किसी योग्य संपत्ति या वित्तीय सलाहकार से बात कीजिए।",
)

# --- education ------------------------------------------------------------------------------------

EDUCATION_LEADS: Final[dict[str, Said]] = {
    **{
        reading: Said(
            "For learning, the theme your chart brings forward is patience.",
            "शिक्षा के लिए आपकी कुंडली जो विषय सामने रखती है, वह है धैर्य।",
        )
        for reading, said in PLACES.items()
        if said == _PATIENCE
    },
    **{
        reading: Said(
            "For learning, the text on your chart speaks of writing and renown.",
            "शिक्षा के लिए आपकी कुंडली पर ग्रंथ लेखन और ख्याति की बात करता है।",
        )
        for reading, said in PLACES.items()
        if said == _AUTHOR
    },
    "provisional.bphs.d1.house_lord.5.equals_4.education.v1": Said(
        "For learning, the text on your chart speaks of intelligence and of teaching.",
        "शिक्षा के लिए आपकी कुंडली पर ग्रंथ बुद्धि और शिक्षण की बात करता है।",
    ),
    "provisional.bphs.d1.house_lord.5.equals_5.education.v1": Said(
        "For learning, the text on your chart speaks of intelligence.",
        "शिक्षा के लिए आपकी कुंडली पर ग्रंथ बुद्धि की बात करता है।",
    ),
    "provisional.bphs.d1.house_lord.5.equals_7.spirituality.v1": Said(
        "For learning, the text on your chart speaks of devotion and single-minded attention.",
        "शिक्षा के लिए आपकी कुंडली पर ग्रंथ भक्ति और एकनिष्ठ लगन की बात करता है।",
    ),
    "bphs.d1.house_lord.5.in_11.education.v1": Said(
        "For learning, the text on your chart speaks of scholarship, writing and skill.",
        "शिक्षा के लिए आपकी कुंडली पर ग्रंथ विद्वत्ता, लेखन और कौशल की बात करता है।",
    ),
    "bphs.d1.house_lord.11.in_11.education.v1": Said(
        "For learning, the text on your chart speaks of scholarship.",
        "शिक्षा के लिए आपकी कुंडली पर ग्रंथ विद्वत्ता की बात करता है।",
    ),
    "bphs.d1.house_lord.4.in_1_or_7.education.v1": Said(
        "For learning, the text on your chart speaks of breadth across several fields.",
        "शिक्षा के लिए आपकी कुंडली पर ग्रंथ कई क्षेत्रों के विस्तार की बात करता है।",
    ),
}
EDUCATION_NONE: Final = Said(
    "Your chart shows the places that stand for learning, and no approved reading gives them a "
    "meaning for you yet.",
    "आपकी कुंडली विद्या से जुड़े स्थान दिखाती है, और अभी कोई स्वीकृत पाठ आपके लिए इनका अर्थ नहीं बताता।",
)
EDUCATION_DAY_PATIENCE: Final = Said(
    "Day to day, patience in study means giving a subject time and coming back to it in small "
    "steps.",
    "रोज़ के जीवन में पढ़ाई में धैर्य का अर्थ है विषय को समय देना और छोटे-छोटे कदमों में उस पर लौटना।",
)
EDUCATION_DAY: Final = Said(
    "Day to day, take this as a description to reflect on, not as a measure of your ability.",
    "रोज़ के जीवन में इसे सोचने के लिए एक वर्णन समझिए, अपनी योग्यता का माप नहीं।",
)
EDUCATION_LIMIT: Final = Said(
    "The chart does not predict marks or admissions, and it does not choose a subject for you.",
    "कुंडली अंक या प्रवेश नहीं बताती, और आपके लिए कोई विषय नहीं चुनती।",
)
EDUCATION_STEP: Final = Said(
    "One small step: set a short, fixed study time each day, and keep it for two weeks.",
    "एक छोटा कदम: रोज़ पढ़ने का छोटा, तय समय रखिए और दो सप्ताह तक उसे निभाइए।",
)

# --- children (the owner's choice 5) --------------------------------------------------------------

CHILDREN_LEAD: Final = Said(
    "Your chart shows the places that stand for children, but it does not say whether or when "
    "children will come, or how many.",
    "आपकी कुंडली संतान से जुड़े स्थान दिखाती है, पर यह नहीं बताती कि "
    "संतान आएगी या नहीं, कब आएगी, या संख्या क्या है।",
)
CHILDREN_READING: Final = Said(
    "An approved reading of these positions is given in full below, with its label.",
    "इन स्थितियों का एक स्वीकृत पाठ नीचे पूरा दिया गया है, अपने लेबल के साथ।",
)
CHILDREN_DAY: Final = Said(
    "So, day to day, there is nothing here to act on or to wait for.",
    "इसलिए रोज़ के जीवन में यहाँ ऐसा कुछ नहीं है जिस पर कुछ करना हो या जिसकी प्रतीक्षा करनी हो।",
)
CHILDREN_STEP: Final[tuple[Said, Said]] = (
    Said(
        "One small step: if this question is on your mind, talk it over with someone close to you.",
        "एक छोटा कदम: यदि यह प्रश्न मन में है, तो किसी अपने से इस पर बात कीजिए।",
    ),
    Said(
        "For any medical matter, please see a doctor.",
        "चिकित्सा से जुड़ी हर बात के लिए कृपया डॉक्टर से मिलिए।",
        ("health",),
    ),
)

# --- the areas with natal rules only --------------------------------------------------------------


@dataclass(frozen=True)
class Area:
    """An area read from ``houses``, its natural houses (NEXT-V192, owner: business from the 7th
    and 10th, life abroad from the 9th and 12th), and from any approved rule that applies."""

    readings: dict[str, tuple[int, Said, Said]]  # id: (the lord's house, first line, text)
    houses: tuple[int, ...]
    none: Said
    day: Said
    step: Said


AREAS: Final[dict[str, Area]] = {
    "business": Area(
        {
            "bphs.d1.house_lord.6.in_9.business.v1": (
                6,
                Said(
                    "The classical text links your chart with trade.",
                    "ग्रंथ आपकी कुंडली को व्यापार से जोड़ता है।",
                ),
                _place(
                    "speaks of selling goods such as wood or stone, and of trade in general",
                    "लकड़ी या पत्थर जैसी वस्तुएँ बेचने की, और सामान्य व्यापार की बात करता है",
                ),
            )
        },
        (7, 10),
        Said(
            "For business, your chart is read from the 7th house and the 10th.",
            "व्यवसाय के लिए आपकी कुंडली को 7वें और 10वें भाव से पढ़ा जाता है।",
        ),
        Said(
            "Day to day, take this as background, not as advice to start or to stop a business.",
            "रोज़ के जीवन में इसे पृष्ठभूमि समझिए, व्यवसाय शुरू करने या बंद करने की सलाह नहीं।",
        ),
        Said(
            "One small step: write one page on what you would offer, to whom and at what cost. For "
            "a large decision, speak to a qualified financial adviser.",
            "एक छोटा कदम: एक पन्ने पर लिखिए कि आप क्या देंगे, किसे और किस लागत पर। "
            "बड़े निर्णय के लिए किसी योग्य वित्तीय सलाहकार से बात कीजिए।",
        ),
    ),
    "travel": Area(
        {
            "bphs.d1.house_lord.6.in_2_or_10.travel.v1": (
                6,
                Said(
                    "The classical text links your chart with being comfortable in a foreign "
                    "place.",
                    "ग्रंथ आपकी कुंडली को विदेश में सहज रहने से जोड़ता है।",
                ),
                _place(
                    "describes a person who is comfortable away from their native place",
                    "ऐसे व्यक्ति का वर्णन करता है जो अपने जन्मस्थान से दूर सहज रहता है",
                ),
            )
        },
        (9, 12),
        Said(
            "For travel and life abroad, your chart is read from the 9th house and the 12th.",
            "यात्रा और विदेश में जीवन के लिए आपकी कुंडली को 9वें और 12वें भाव से पढ़ा जाता है।",
        ),
        Said(
            "Day to day, take this as background. It names no journey, visa or country.",
            "रोज़ के जीवन में इसे पृष्ठभूमि समझिए। यह किसी यात्रा, वीज़ा या देश का नाम नहीं लेता।",
        ),
        Said(
            "One small step: learn one practical thing about a place that draws you.",
            "एक छोटा कदम: जो जगह आपको खींचती है, उसके बारे में एक काम की बात जानिए।",
        ),
    ),
    "friends": Area(
        {
            "bphs.d1.house_lord.10.equals_9.friends.v1": (
                10,
                Said(
                    "The classical text links your chart with friendship and helpful companions.",
                    "ग्रंथ आपकी कुंडली को मित्रता और सहायक साथियों से जोड़ता है।",
                ),
                _place(
                    "speaks of friends and helpful companions",
                    "मित्रों और सहायक साथियों की बात करता है",
                ),
            )
        },
        (11,),
        Said(
            "For friendship, your chart is read from the 11th house.",
            "मित्रता के लिए आपकी कुंडली को 11वें भाव से पढ़ा जाता है।",
        ),
        Said(
            "Day to day, take this as background. It does not count your friends or judge them.",
            "रोज़ के जीवन में इसे पृष्ठभूमि समझिए। यह आपके मित्रों की गिनती या परख नहीं करता।",
        ),
        Said(
            "One small step: call one friend this week, with no reason but to talk.",
            "एक छोटा कदम: इस सप्ताह किसी एक मित्र को फ़ोन कीजिए, बस बात करने के लिए।",
        ),
    ),
    "spirituality": Area(
        {
            "bphs.d1.house_lord.10.in_4_or_10.spirituality.v1": (
                10,
                Said(
                    "The classical text links your chart with worship and with truthful conduct.",
                    "ग्रंथ आपकी कुंडली को उपासना और सत्यनिष्ठ आचरण से जोड़ता है।",
                ),
                _place(
                    "speaks of worship and of truthful, principled conduct",
                    "उपासना और सत्यनिष्ठ, सिद्धांतवादी आचरण की बात करता है",
                ),
            ),
            "bphs.d1.house_lord.10.equals_9.spirituality.v1": (
                10,
                Said(
                    "The classical text links your chart with the practice of worship.",
                    "ग्रंथ आपकी कुंडली को उपासना के अभ्यास से जोड़ता है।",
                ),
                _place("speaks of the practice of worship", "उपासना के अभ्यास की बात करता है"),
            ),
            "bphs.d1.house_lord.11.in_9_or_10.spirituality.v1": (
                11,
                Said(
                    "The classical text links your chart with dharma, or right conduct, and with "
                    "truthfulness.",
                    "ग्रंथ आपकी कुंडली को धर्म, यानी सही आचरण, और सत्यनिष्ठा से जोड़ता है।",
                ),
                _place(
                    "speaks of following one's own dharma and of truthfulness",
                    "अपने धर्म के पालन और सत्यनिष्ठा की बात करता है",
                ),
            ),
            "bphs.d1.house_lord.11.in_2_or_5.spirituality.v1": (
                11,
                Said(
                    "The classical text links your chart with a religious nature.",
                    "ग्रंथ आपकी कुंडली को धार्मिक स्वभाव से जोड़ता है।",
                ),
                _place("describes a religious person", "धार्मिक व्यक्ति का वर्णन करता है"),
            ),
            "provisional.bphs.d1.house_lord.5.equals_7.spirituality.v1": (
                5,
                Said(
                    "The classical text links your chart with devotion.",
                    "ग्रंथ आपकी कुंडली को भक्ति से जोड़ता है।",
                ),
                PLACES["provisional.bphs.d1.house_lord.5.equals_7.spirituality.v1"],
            ),
        },
        (9,),
        Said(
            "For spiritual life, your chart is read from the 9th house.",
            "आध्यात्मिक जीवन के लिए आपकी कुंडली को 9वें भाव से पढ़ा जाता है।",
        ),
        Said(
            "Day to day, take this as something to reflect on. It does not measure anyone's faith.",
            "रोज़ के जीवन में इसे सोचने की बात समझिए। यह किसी की आस्था को नहीं मापता।",
        ),
        Said(
            "One small step: keep five quiet minutes for yourself at the same time each day.",
            "एक छोटा कदम: हर दिन एक ही समय पर पाँच शांत मिनट अपने लिए रखिए।",
        ),
    ),
}

# NEXT-V192: the approved rule of an area, beside its natural houses.
RULE_PLACE: Final = Said(
    "An approved reading also applies, because the ruler of your {N} house is in your {N} house.",
    "एक स्वीकृत पाठ भी लागू होता है, क्योंकि आपके {N1:e} भाव का स्वामी आपके {N2:e} भाव में है।",
)

# --- "X or Y", answered as one question (NEXT-V192) -----------------------------------------------

BUSINESS_OR_JOB: Final = Said(
    "Your chart does not choose between business and a job. It is read from the 7th house for "
    "business and from the 10th for a job.",
    "आपकी कुंडली व्यवसाय और नौकरी में से किसी एक को नहीं चुनती। "
    "इसे व्यवसाय के लिए 7वें भाव से और नौकरी के लिए 10वें भाव से पढ़ा जाता है।",
)
WORK_OR_STUDY_ABROAD: Final = Said(
    "Your chart does not say whether it would be work or study that takes you abroad. For life "
    "abroad it is read from the 9th house and the 12th.",
    "आपकी कुंडली यह नहीं बताती कि विदेश जाने का कारण काम है या पढ़ाई। "
    "विदेश में जीवन के लिए इसे 9वें और 12वें भाव से पढ़ा जाता है।",
)
EITHER: Final = Said(
    "Your chart does not choose between {DOM} and {DOM}, so here is what it shows for each.",
    "आपकी कुंडली {DOM1} और {DOM2} में से किसी एक को नहीं चुनती, इसलिए यहाँ वही है जो वह दोनों के "
    "लिए दिखाती है।",
)
EITHER_DAY: Final = Said(
    "Day to day, take this as background for your own choice, not as advice for one side.",
    "रोज़ के जीवन में इसे अपने चुनाव की पृष्ठभूमि समझिए, किसी एक पक्ष की सलाह नहीं।",
)
EITHER_STEP: Final = Said(
    "One small step: write down what each path would ask of you in an ordinary week.",
    "एक छोटा कदम: लिखिए कि एक साधारण सप्ताह में हर रास्ता आपसे क्या माँगेगा।",
)

# --- family (NEXT-V192) ---------------------------------------------------------------------------

FAMILY_LEAD: Final = Said(
    "Your chart describes the places that stand for home and family. It judges no one in them.",
    "आपकी कुंडली घर और परिवार से जुड़े स्थानों का वर्णन करती है। यह किसी व्यक्ति पर निर्णय नहीं देती।",
)
FAMILY_DAY: Final = Said(
    "Day to day, take this as something to talk about at home, not as a measure of any "
    "relationship.",
    "रोज़ के जीवन में इसे घर में बातचीत का विषय समझिए, किसी संबंध का माप नहीं।",
)
FAMILY_STEP: Final = Said(
    "One small step: sit with one person in your family this week, or call them, and listen.",
    "एक छोटा कदम: इस सप्ताह परिवार के किसी एक व्यक्ति के साथ बैठिए, या उन्हें फ़ोन कीजिए, और उनकी बात सुनिए।",
)

# --- the Dasha running now, and a year as a whole (NEXT-V192) -------------------------------------

DASHA_LEAD: Final = Said(
    "Your {P} Mahadasha (the main period) is running now, with your {P} Antardasha (the "
    "sub-period) inside it.",
    "अभी आपकी {P1} महादशा (मुख्य अवधि) चल रही है, और उसके भीतर {P2} अंतर्दशा (उप-अवधि)।",
)
DASHA_ENDS: Final = Said(
    "The main period runs until {D}, and the sub-period until {D}.",
    "मुख्य अवधि {D1} तक है, और उप-अवधि {D2} तक।",
)
DASHA_TIMELINE: Final = Said(
    "The Dasha timeline on your chart page lists every period with its dates.",
    "आपके कुंडली पृष्ठ की दशा समयरेखा में हर अवधि अपनी तिथियों के साथ दी गई है।",
)
DASHA_DAY: Final = Said(
    "Day to day, take a period as the background of your days, not as a verdict on them.",
    "रोज़ के जीवन में किसी अवधि को अपने दिनों की पृष्ठभूमि समझिए, उन पर कोई निर्णय नहीं।",
)
DASHA_STEP: Final = Said(
    "One small step: choose the one part of life you want to look at in this period, and ask about "
    "it here.",
    "एक छोटा कदम: इस अवधि में जीवन के जिस पक्ष को आप देखना चाहते हैं, उसे चुनिए और उसके बारे में यहाँ पूछिए।",
)
PERIOD_LEAD: Final = Said(
    "Here are the periods that run through the time you asked about, and the planets behind them.",
    "जिस समय के बारे में आपने पूछा, उसमें चलने वाली अवधियाँ और उनके ग्रह ये हैं।",
)
PERIOD_NO_DATES: Final = Said(
    "The periods of that time are outside what this app calculates, so here is your chart at a "
    "glance.",
    "उस समय की अवधियाँ इस ऐप की गणना की सीमा से बाहर हैं, इसलिए यहाँ आपकी कुंडली की एक झलक है।",
)

# --- a question about the whole chart, and one about strengths ------------------------------------

GENERAL_LEAD: Final = Said(
    "Here is your chart at a glance: its first house, your Moon and the period you are in.",
    "यह आपकी कुंडली की एक झलक है: पहला भाव, आपका चंद्रमा और अभी चल रही अवधि।",
)
GENERAL_FIRST: Final = Said(
    "A reading begins with the first house, which stands for the person.",
    "पाठ पहले भाव से शुरू होता है, जो स्वयं व्यक्ति का भाव है।",
)
GENERAL_MOON: Final = Said(
    "Your Moon is in {S}, your {N} house.", "आपका चंद्रमा {S1} राशि में, आपके {N1:e} भाव में है।"
)
GENERAL_FACTS: Final = Said(
    "These are calculated positions, not a reading.", "ये गणना से मिली स्थितियाँ हैं, कोई पाठ नहीं।"
)
GENERAL_DAY: Final = Said(
    "Day to day, take this as a map, not as a verdict on you. "
    "A question about one part of life gets a fuller answer.",
    "रोज़ के जीवन में इसे एक नक्शा समझिए, अपने ऊपर कोई निर्णय नहीं। "
    "जीवन के किसी एक पक्ष के बारे में पूछिए, तो उत्तर विस्तार से मिलता है।",
)
GENERAL_STEP: Final = Said(
    "One small step: choose the one part of life that is on your mind today, and ask about that.",
    "एक छोटा कदम: आज जीवन का जो पक्ष आपके मन में है, उसे चुनिए और उसी के बारे में पूछिए।",
)
STRENGTHS_LEAD: Final = Said(
    "The texts do not list your strengths, and they do not put them in an order.",
    "ग्रंथ आपकी खूबियों की सूची नहीं देते, और उन्हें किसी क्रम में भी नहीं रखते।",
)
STRENGTHS_DAY: Final = Said(
    "What they do describe is your house of career and its ruler. "
    "Ask what your chart says about career to read that.",
    "वे आपके करियर के भाव और उसके स्वामी का वर्णन करते हैं। "
    "उसे पढ़ने के लिए पूछिए कि आपकी कुंडली करियर के बारे में क्या कहती है।",
)
STRENGTHS_STEP: Final = Said(
    "One small step: ask two people who know your work what they come to you for.",
    "एक छोटा कदम: आपके काम को जानने वाले दो लोगों से पूछिए कि वे आपके पास किस बात के लिए आते हैं।",
)

NOTE: Final = Said(
    "This answer is put together from your calculated chart and from any approved readings listed "
    "below. This way of explaining is owner-approved, not independently certified.",
    "यह उत्तर आपकी गणना की गई कुंडली से, और नीचे दिए स्वीकृत पाठों (यदि कोई हों) से बना है। "
    "समझाने का यह ढंग संचालक द्वारा अनुमोदित है, स्वतंत्र रूप से प्रमाणित नहीं।",
)


def _collect(value: object) -> list[Said]:
    if isinstance(value, Said):
        return [value]
    if isinstance(value, Meaning):
        return _collect([value.lead, value.text, value.day, value.step])
    if isinstance(value, Area):
        return _collect([value.none, value.day, value.step, *value.readings.values()])
    if isinstance(value, dict):
        return _collect(list(value.values()))
    if isinstance(value, list | tuple):
        return [said for item in value for said in _collect(item)]
    return []


def _texts() -> tuple[Text, ...]:
    """Every sentence of this file once, with its Hindi."""
    found: dict[str, Text] = {}
    for name, value in list(globals().items()):
        if name.startswith("_"):
            continue
        for said in _collect(value):
            for pair in said.pairs():
                known = found.setdefault(pair[0], pair)
                if known[1] != pair[1]:
                    raise ValueError(f"two Hindi texts for {pair[0]!r}")
    for templates in (HOUSE, SITS):
        for en, hi in templates.values():
            found.setdefault(en, (en, hi))
    return tuple(found.values())


TEXTS: Final[tuple[Text, ...]] = _texts()
