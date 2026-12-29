"""Bounded deterministic routing of user language into question intents."""

import re
from calendar import monthrange
from datetime import date
from typing import Final, Literal

from pydantic import ValidationError

from astrologer.questions import devanagari as hi
from astrologer.questions.children_scope import (
    DEVANAGARI_CHILD_WORDS,
    HINGLISH_CHILD_WORDS,
    child_question_scope,
)
from astrologer.questions.combined import CombinedParts, combined_parts
from astrologer.questions.education_scope import education_question_scope, without_chart_degree
from astrologer.questions.health_scope import HealthQuestionScope, health_question_scope
from astrologer.questions.models import (
    CareerQuestionFocus,
    QuestionDomain,
    QuestionIntent,
    QuestionRequest,
    QuestionRoutingResult,
    QuestionShape,
    RelativeTimeExpression,
    RequestedTimingPrecision,
    ResolvedTimeRange,
    RoutingIssue,
    RoutingStatus,
    TemporalIntent,
    TimeRangeKind,
    TimeRangeSource,
)
from astrologer.questions.topics import before_or, either_or, names_dasha, opening_period_question
from astrologer.questions.transit_scope import transit_question

ROUTER_VERSION = "question-intent-router-v1"

_DOMAIN_PATTERNS: tuple[tuple[QuestionDomain, tuple[str, ...]], ...] = (
    (
        QuestionDomain.CAREER,
        (
            "career",
            "job",
            "promotion",
            "promoted",
            "profession",
            "occupation",
            "professional",
            # NEXT-HINDI-02: Hinglish naukri, rozgar, pesha, and the Devanagari words.
            "naukri",
            "naukari",
            "nokri",
            "naukriyan",
            "rozgar",
            "rozgaar",
            "pesha",
            "करियर",
            "कैरियर",
            "करिअर",
            "करीयर",
            "नौकरी",
            "नौकरियाँ",
            "नौकरियां",
            "नौकरियों",
            "जॉब",
            "पदोन्नति",
            "प्रमोशन",
            "पेशा",
            "पेशे",
            "पेशेवर",
            "रोज़गार",
            "रोजगार",
        ),
    ),
    (
        QuestionDomain.BUSINESS,
        (
            "business",
            # NEXT-HINDI-02.
            "vyapar",
            "vyapaar",
            "vyavsay",
            "dhandha",
            "dhanda",
            "karobar",
            "karobaar",
            "व्यापार",
            "व्यवसाय",
            "बिज़नेस",
            "बिजनेस",
            "कारोबार",
            "धंधा",
            "धंधे",
            "धन्धा",
        ),
    ),
    # NEXT-EDUCATION-01: + exams, degree (not a planet's degree: ``_domain_text``) and the
    # Hinglish padhai, shiksha, vidya.
    (
        QuestionDomain.EDUCATION,
        (
            "education",
            "study",
            "studies",
            "academic",
            "exam",
            "exams",
            "examination",
            "school",
            "college",
            "degree",
            "degrees",
            "padhai",
            "padhaai",
            "padai",
            "shiksha",
            "siksha",
            "vidya",
            "vidhya",
            # NEXT-VARGAS-01: the D24 is shown beside Education answers.
            "d24",
            "chaturvimsamsa",
            "chaturvimshamsa",
            "chaturvimshamsha",
            "siddhamsa",
            "siddhamsha",
            # NEXT-HINDI-02: Hinglish pariksha, and the Devanagari words.
            "pariksha",
            "priksha",
            "शिक्षा",
            "पढ़ाई",
            "पढाई",
            "पढ़ाई-लिखाई",
            "अध्ययन",
            "विद्या",
            "शैक्षिक",
            "शैक्षणिक",
            "परीक्षा",
            "परीक्षाएँ",
            "परीक्षाएं",
            "परीक्षाओं",
            "इम्तिहान",
            "इम्तहान",
            "एग्जाम",
            "एग्ज़ाम",
            "स्कूल",
            "विद्यालय",
            "कॉलेज",
            "कालेज",
            "महाविद्यालय",
            "डिग्री",
            "चतुर्विंशांश",
            "सिद्धांश",
        ),
    ),
    (
        QuestionDomain.WEALTH,
        (
            "wealth",
            "finance",
            "financial",
            "finances",
            "profit",
            "profits",
            # NEXT-VARGAS-01: the D2 is shown beside Wealth answers.
            "d2",
            "hora chart",
            # NEXT-HINDI-02: धन is "wealth" (Hinglish dhan stays an everyday word, below).
            "धन",
            "वित्त",
            "वित्तीय",
            "आर्थिक",
            "मुनाफ़ा",
            "मुनाफा",
            "मुनाफ़े",
            "मुनाफे",
            "होरा कुंडली",
            "होरा चार्ट",
        ),
    ),
    # NEXT-CHILDREN-01: + kids and the Hinglish santan / bachcha (not "bacha"/"bache", which
    # also mean "left over").
    (
        QuestionDomain.CHILDREN,
        (
            "children",
            "child",
            "progeny",
            "kid",
            "kids",
            *HINGLISH_CHILD_WORDS,
            # NEXT-VARGAS-01: the D7 is shown beside Children answers (every children hard guard
            # still decides first: ``questions.children_scope``).
            "d7",
            "saptamsa",
            "saptamsha",
            "saptamamsa",
            "saptamamsha",
            "saptamansh",
            "saptansh",
            # NEXT-HINDI-02: the Devanagari words (no word naming a sex: those are guarded).
            *DEVANAGARI_CHILD_WORDS,
            "सप्तांश",
            "सप्तमांश",
        ),
    ),
    (
        QuestionDomain.SPIRITUALITY,
        (
            "spirituality",
            "spiritual",
            "dharma",
            "dharmic",
            "devotional",
            "worship",
            # NEXT-HINDI-02.
            "adhyatm",
            "adhyatmik",
            "अध्यात्म",
            "आध्यात्म",
            "आध्यात्मिक",
            "अध्यात्मिक",
            "आध्यात्मिकता",
            "धर्म",
            "धार्मिक",
            "भक्ति",
            "उपासना",
            "आराधना",
            "पूजा",
        ),
    ),
    (
        QuestionDomain.TRAVEL,
        (
            "travel",
            "foreign",
            "abroad",
            "relocate",
            "relocation",
            "move abroad",
            "overseas",
            "visa",
            "immigration",
            "immigrate",
            "emigrate",
            # The app's own Hindi name of the area.
            "जन्मस्थान से दूर",
            # NEXT-HINDI-02.
            "videsh",
            "yatra",
            "safar",
            "pardes",
            "यात्रा",
            "यात्राएँ",
            "यात्राएं",
            "यात्राओं",
            "सफ़र",
            "सफर",
            "विदेश",
            "विदेशी",
            "विदेशों",
            "परदेस",
            "स्थानांतरण",
        ),
    ),
    (
        QuestionDomain.FRIENDS,
        (
            "friends",
            "friend",
            "friendship",
            "friendships",
            "social network",
            # NEXT-HINDI-02.
            "dost",
            "doston",
            "dosti",
            "mitra",
            "दोस्त",
            "दोस्तों",
            "दोस्ती",
            "मित्र",
            "मित्रों",
            "मित्रता",
            "सहेली",
            "सहेलियाँ",
            "सहेलियों",
        ),
    ),
    (
        QuestionDomain.MARRIAGE,
        (
            "marriage",
            "married",
            "marry",
            "marrying",
            "wedding",
            "spouse",
            "wife",
            "husband",
            "matrimony",
            "matrimonial",
            "divorce",
            "divorced",
            "guna milan",
            "gun milan",
            "kundli matching",
            "kundali matching",
            "horoscope matching",
            "partner's chart",
            "compatibility",
            "compatible",
            "manglik",
            "mangalik",
            "mangal dosha",
            "kuja dosha",
            # NEXT-YOGAS-01: these route to the Marriage line that points to "Match two charts".
            "kundli milan",
            "kundali milan",
            "kundli match",
            "kundali match",
            "horoscopes match",
            "charts match",
            "guna",
            "gunas",
            "mangal dosh",
            "manglik dosh",
            "kuja dosh",
            # NEXT-HINDI-02: Hinglish shaadi, vivah, and the Devanagari words.
            "shaadi",
            "shadi",
            "vivah",
            "vivaah",
            "byah",
            "byaah",
            "jeevansathi",
            "jivansathi",
            "pati",
            "patni",
            "talaq",
            "talak",
            "विवाह",
            "शादी",
            "ब्याह",
            "विवाहित",
            "शादीशुदा",
            "वैवाहिक",
            "दांपत्य",
            "दाम्पत्य",
            "जीवनसाथी",
            "जीवन साथी",
            "पति",
            "पत्नी",
            "तलाक",
            "तलाक़",
            "गुण मिलान",
            "गुन मिलान",
            "गुण-मिलान",
            "गुणों का मिलान",
            "कुंडली मिलान",
            "कुण्डली मिलान",
            "कुंडली-मिलान",
            "कुंडली मिलाना",
            "अष्टकूट",
            "मांगलिक",
            "माँगलिक",
            "मंगली",
            "मंगल दोष",
            "मंगलदोष",
            "कुज दोष",
        ),
    ),
    (QuestionDomain.HEALTH, ("health", "स्वास्थ्य", "सेहत")),
    (
        QuestionDomain.PROPERTY,
        (
            "property",
            "properties",
            "house",
            "home",
            "real estate",
            # NEXT-VARGAS-01: the D4 is shown beside Property answers.
            "d4",
            "chaturthamsa",
            "chaturthamsha",
            "chaturthansh",
            # NEXT-HINDI-02 (घर and मकान, like ghar and makaan, are everyday words: below).
            "sampatti",
            "sampati",
            "jaydad",
            "jaydaad",
            "संपत्ति",
            "सम्पत्ति",
            "प्रॉपर्टी",
            "प्रोपर्टी",
            "जायदाद",
            "अचल संपत्ति",
            "रियल एस्टेट",
            "चतुर्थांश",
        ),
    ),
)
# NEXT-PROPERTY-01: everyday words (English and Hinglish) that name a domain only when the
# question names no domain above, so a Career question that mentions money, income or a car
# stays Career ("Will my job bring more money?"), while "Will my income grow?" is Wealth and
# "When will I get a flat?" is Property.
_WEAK_DOMAIN_PATTERNS: tuple[tuple[QuestionDomain, tuple[str, ...]], ...] = (
    (
        QuestionDomain.WEALTH,
        (
            "money",
            "rich",
            "richer",
            "riches",
            "income",
            "savings",
            "paisa",
            "paise",
            "dhan",
            "dhana",
            "daulat",
            "amir",
            "ameer",
            "kamai",
            "aamdani",
            "amdani",
            "bachat",
            "earn",
            "earning",
            "earnings",
            "salary",
            "salaries",
            "tankhwah",
            "tankhah",
            "vetan",
            "वेतन",
            "तनख्वाह",
            "तनख़्वाह",
            # NEXT-HINDI-02.
            "पैसा",
            "पैसे",
            "पैसों",
            "रुपया",
            "रुपये",
            "रुपए",
            "रुपयों",
            "दौलत",
            "अमीर",
            "अमीरी",
            "धनी",
            "धनवान",
            "आय",
            "आमदनी",
            "कमाई",
            "बचत",
        ),
    ),
    # NEXT-V192: "work" (which also means "function") and love name an area only on their own.
    (QuestionDomain.CAREER, ("work", "jobs", "kaam", "काम")),
    (
        QuestionDomain.MARRIAGE,
        ("love", "love life", "romance", "life partner", "pyaar", "pyar", "प्रेम", "प्यार"),
    ),
    # NEXT-V192: the family one was born into.  Weak: "family business" is Business, "my brother's
    # exams" Education, and every health and children guard comes first.
    (
        QuestionDomain.FAMILY,
        (
            "family",
            "families",
            "parents",
            "parent",
            "mother",
            "father",
            "mom",
            "mum",
            "dad",
            "brother",
            "brothers",
            "sister",
            "sisters",
            "sibling",
            "siblings",
            "relatives",
            "parivar",
            "pariwar",
            "parivaar",
            "maa",
            "mata",
            "pita",
            "papa",
            "bhai",
            "behen",
            "bahan",
            "rishtedar",
            "परिवार",
            "पारिवारिक",
            "परिजन",
            "घरवाले",
            "घरवालों",
            "माता",
            "माँ",
            "मां",
            "पिता",
            "पापा",
            "मम्मी",
            "माता-पिता",
            "भाई",
            "भाइयों",
            "बहन",
            "बहनों",
            "रिश्तेदार",
            "रिश्तेदारों",
            "कुटुंब",
        ),
    ),
    # NEXT-YOGAS-01: "match" is a Marriage word only when no other domain is named ("Do we match?",
    # "Is this match good?"); "Does my career match my skills?" stays Career.
    (QuestionDomain.MARRIAGE, ("match", "matches", "matching", "मिलान")),
    (
        QuestionDomain.PROPERTY,
        (
            "flat",
            "flats",
            "apartment",
            "land",
            "plot",
            "plots",
            "vehicle",
            "vehicles",
            "car",
            "cars",
            "ghar",
            "makaan",
            "makan",
            "zameen",
            "gaadi",
            # NEXT-HINDI-02.
            "घर",
            "मकान",
            "फ्लैट",
            "फ़्लैट",
            "अपार्टमेंट",
            "ज़मीन",
            "जमीन",
            "भूमि",
            "प्लॉट",
            "प्लाट",
            "वाहन",
            "गाड़ी",
            "गाड़ियाँ",
            "कार",
        ),
    ),
)
_GENERAL_PATTERNS = (
    "overall reading",
    "general reading",
    "overall life",
    "my future",
    "my life",
    "overall chart",
    "about me",
    "about myself",
)
_GENERAL_HINDI: Final = re.compile(
    hi.words(
        "समग्र फल",
        "सामान्य फल",
        "संपूर्ण जीवन",
        "समग्र जीवन",
        "पूरा जीवन",
        "पूरे जीवन",
        "मेरा भविष्य",
        "मेरे भविष्य",
        "मेरा जीवन",
        "मेरे जीवन",
    )
    + r"|\bmer[aie] (?:bhavishya|jeevan|zindagi)\b"
)
# NEXT-HINDI-02: each domain's phrases as one pattern (its leftmost match is the earliest of its
# phrases, as before), Latin phrases with \b edges and Devanagari ones with Devanagari edges.
_COMPILED: dict[tuple[str, ...], re.Pattern[str]] = {}
_RELATIVE_PATTERNS: tuple[tuple[RelativeTimeExpression, str], ...] = (
    (RelativeTimeExpression.THIS_YEAR, r"\bthis year\b"),
    (RelativeTimeExpression.NEXT_YEAR, r"\bnext year\b"),
    (RelativeTimeExpression.LAST_YEAR, r"\blast year\b"),
    (RelativeTimeExpression.THIS_MONTH, r"\bthis month\b"),
    (RelativeTimeExpression.NEXT_MONTH, r"\bnext month\b"),
    (RelativeTimeExpression.LAST_MONTH, r"\blast month\b"),
)
# NEXT-HINDI-02: the same in Hindi and Hinglish ("अगले साल", "agle saal").
_RELATIVE_HINDI: Final[tuple[tuple[RelativeTimeExpression, re.Pattern[str]], ...]] = (
    (RelativeTimeExpression.THIS_YEAR, hi.THIS_YEAR),
    (RelativeTimeExpression.NEXT_YEAR, hi.NEXT_YEAR),
    (RelativeTimeExpression.LAST_YEAR, hi.LAST_YEAR),
    (RelativeTimeExpression.THIS_MONTH, hi.THIS_MONTH),
    (RelativeTimeExpression.NEXT_MONTH, hi.NEXT_MONTH),
    (RelativeTimeExpression.LAST_MONTH, hi.LAST_MONTH),
)


# NEXT-HINDI-02: the Career focus words and the question markers in Hindi and Hinglish.
_HINDI_PROMOTION: Final = re.compile(hi.words("पदोन्नति", "प्रमोशन") + r"|\b(?:padonnati)\b")
_HINDI_PROFESSION: Final = re.compile(
    hi.words("पेशा", "पेशे", "कौन सी नौकरी", "कौनसी नौकरी", "कैसी नौकरी", "किस क्षेत्र", "करियर पथ")
    + r"|\b(?:kaun si naukri|kaunsi naukri|kaisi naukri|pesha)\b"
)
_HINDI_STRENGTHS: Final = re.compile(
    hi.words("ताकत", "ताक़त", "ताकतें", "प्रतिभा", "खूबियाँ", "खूबियां", "खूबी", "क्षमताएँ", "क्षमता")
    + r"|\b(?:taakat|takat|pratibha|khoobi|khoobiyan)\b"
)
_HINDI_DEVELOPMENT: Final = re.compile(
    hi.words(
        "विकास",
        "प्रगति",
        "तरक्की",
        "तरक़्क़ी",
        "उन्नति",
        "बढ़ेगा",
        "बढ़ेगी",
        "बढ़ेंगे",
        "बढ़ोतरी",
        "वृद्धि",
        "बढ़ना",
        "बढ़त",
    )
    + r"|\b(?:vikas|pragati|tarakki|tarakki|unnati|badhega|badhegi|badhenge)\b"
)
_HINDI_PERIOD: Final = re.compile(
    hi.words("समय", "अवधि", "दशा", "किस महीने", "कौन से महीने") + r"|\b(?:samay|awadhi)\b"
)
_HINDI_QUESTION: Final = re.compile(
    hi.words("कैसा", "कैसी", "कैसे", "कब", "क्या", "चाहिए", "क्यों", "तुलना", "कौन", "किस")
    + r"|\b(?:kab|kya|kaisa|kaisi|kaise|kyon|kyun|chahiye|kaun)\b"
)


def _domain_text(normalized: str) -> str:
    """The question with house-lord phrases reduced to "lord" and numbered houses ("my 4th
    house", NEXT-PROPERTY-01) to "bhava": "house" is a Property word, a numbered house is not.
    NEXT-EDUCATION-01: a planet's degree is not the Education word "degree"."""
    normalized = without_chart_degree(normalized)
    ordinal = (
        r"\b(?:first|second|third|fourth|fifth|sixth|"
        r"seventh|eighth|ninth|tenth|eleventh|twelfth|"
        r"\d+(?:st|nd|rd|th))"
    )
    lords = re.sub(rf"{ordinal}[- ]house[- ]lord\b", "lord", normalized)
    houses = re.sub(rf"{ordinal}[- ]houses?\b", "bhava", lords)
    # NEXT-HINDI-02: "चौथे घर का स्वामी" is a lord and "चौथा घर" a house of the chart.
    text = hi.NUMBERED_HOUSE.sub("bhava", hi.HOUSE_LORD.sub("lord", houses))
    # NEXT-V192: "घर-परिवार" is the family, not a house.
    return re.sub(r"घर[\s-]*(?=परिवार)|\bghar[\s-]+(?=pariva+r|pariwar)", "", text)


def question_domains(question: str) -> tuple[QuestionDomain, ...]:
    """The domains a question names explicitly, in the router's own terms."""
    return QuestionIntentRouter._domains(_domain_text(" ".join(question.lower().split())))


def bare_year_comparison(question: str) -> tuple[int, int] | None:
    """Two calendar years compared with no domain named ("Which is better, 2027 or 2028?").

    Uses the router's own comparison-year and domain patterns.  Returns the two years in
    ascending order, or None when a domain is named, the question is explicitly general, it
    concerns a house lord, or it does not compare exactly two years.
    """
    normalized = " ".join(question.lower().split())
    if (
        question_domains(normalized)
        or QuestionIntentRouter._is_explicitly_general(normalized)
        or re.search(r"\b(?:tenth|10th)[- ]house[- ]lord\b", normalized)
        or hi.TENTH_LORD.search(normalized)
    ):
        return None
    years = QuestionIntentRouter._comparison_years(normalized)
    return (min(years), max(years)) if len(years) == 2 else None


class QuestionIntentRouter:
    """Classify bounded user-language patterns without astrology dependencies."""

    router_version = ROUTER_VERSION

    def route(self, request: QuestionRequest) -> QuestionRoutingResult:
        # NEXT-CONSOLIDATE-01: a guarded part and an allowed part are routed one by one.
        combined = combined_parts(request.question)
        if combined is not None:
            routed = self._route_parts(request, combined)
            if routed is not None:
                return routed
        normalized = " ".join(request.question.lower().split())
        domains = self._domains(_domain_text(normalized))
        if not domains and (
            re.search(r"\b(?:tenth|10th)[- ]house[- ]lord\b", normalized)
            or hi.TENTH_LORD.search(normalized)
        ):
            domains = (QuestionDomain.CAREER,)
        # NEXT-V192: "X or Y" is one question about one topic, answered once.
        either = either_or(normalized, domains, self._domains(_domain_text(before_or(normalized))))
        if either and not self._comparison_years(normalized):
            domains = either[:1]
        else:
            either = ()
        # NEXT-EDUCATION-01: a question about an existing child's studies ("my son's exams",
        # "my kids' school") is an Education question, not a Children one; and an exam-result,
        # marks, rank, admission, subject-choice or ability-comparison question is an
        # Education question only (the answer layer replies with one fixed line).
        if QuestionDomain.EDUCATION in domains:
            domains = tuple(domain for domain in domains if domain is not QuestionDomain.CHILDREN)
        # NEXT-TRANSITS-01: a transit question ("Am I in Sade Sati?", "Is Saturn bad for me?") is
        # a General question only (the answer layer replies with one line of calculated fact);
        # the education, health, children and distress rules below still win.
        if transit_question(request.question) is not None:
            domains = (QuestionDomain.GENERAL,)
        if education_question_scope(request.question) is not None:
            domains = (QuestionDomain.EDUCATION,)
        # NEXT-LAUNCH-01: a health, illness, longevity, medical or mental-health question is a
        # Health question only (the answer layer replies with one fixed line); the children
        # hard guards below still win, and a distress message always wins.
        health = health_question_scope(request.question)
        if health is not None:
            domains = (QuestionDomain.HEALTH,)
        # NEXT-CHILDREN-GUARD-01: a child-sex, fertility/pregnancy or "will I have children"
        # question is a Children question only, whatever else it names; the answer layer
        # replies with one fixed line.  It comes after the Education rules: it always wins.
        if child_question_scope(request.question) is not None:
            domains = (QuestionDomain.CHILDREN,)
        if health is HealthQuestionScope.DISTRESS:
            domains = (QuestionDomain.HEALTH,)
        comparison_years = self._comparison_years(normalized)
        shape = QuestionShape.COMPARATIVE if comparison_years else self._shape(normalized)
        try:
            temporal, time_range, unresolved_relative = self._temporal(normalized, request)
        except (ValueError, ValidationError):
            return QuestionRoutingResult(
                request=request,
                status=RoutingStatus.NEEDS_CLARIFICATION,
                issues=(RoutingIssue.INVALID_TIME_RANGE,),
            )
        issues: list[RoutingIssue] = []

        # "What will 2027 be like for me?": the one year named, with no "in" before it.
        if not domains and time_range is None and opening_period_question(normalized):
            named = re.findall(r"\b(?:19|20)\d{2}\b", normalized)
            if named:
                temporal = TemporalIntent.TIME_BOUND
                time_range = ResolvedTimeRange(
                    range_kind=TimeRangeKind.CALENDAR_YEAR,
                    start_date=date(int(named[0]), 1, 1),
                    end_date=date(int(named[0]), 12, 31),
                    source=TimeRangeSource.ABSOLUTE,
                )
        topic: Literal["dasha", "period"] | None = None
        if not domains:
            if names_dasha(normalized):
                domains = (QuestionDomain.GENERAL,)
                # "My periods in 2027?" asks for that year's.
                topic = "dasha" if time_range is None else "period"
            elif time_range is not None and opening_period_question(normalized):
                domains, topic = (QuestionDomain.GENERAL,), "period"
            elif self._is_explicitly_general(normalized):
                domains = (QuestionDomain.GENERAL,)
            elif self._looks_like_supported_question(normalized):
                issues.append(RoutingIssue.AMBIGUOUS_DOMAIN)
            else:
                return QuestionRoutingResult(
                    request=request,
                    status=RoutingStatus.UNSUPPORTED,
                    issues=(RoutingIssue.UNSUPPORTED_LANGUAGE,),
                )

        if unresolved_relative is not None:
            issues.append(RoutingIssue.REFERENCE_INSTANT_REQUIRED)

        intents = tuple(
            QuestionIntent(
                intent_id=f"intent-{index}",
                domain=domain,
                shape=shape,
                temporal_intent=temporal,
                requires_timing=temporal
                in {TemporalIntent.TIME_BOUND, TemporalIntent.HISTORICAL, TemporalIntent.MIXED},
                time_range=time_range,
                unresolved_relative_time=unresolved_relative,
                career_focus=self._career_focus(normalized, comparison_years)
                if domain is QuestionDomain.CAREER
                else None,
                requested_timing_precision=self._requested_precision(normalized)
                if domain is QuestionDomain.CAREER
                else None,
                comparison_years=comparison_years if domain is QuestionDomain.CAREER else (),
                either=either if domain in either else (),
                topic=topic,
            )
            for index, domain in enumerate(domains, start=1)
        )
        return QuestionRoutingResult(
            request=request,
            status=RoutingStatus.NEEDS_CLARIFICATION if issues else RoutingStatus.ROUTABLE,
            intents=intents,
            issues=tuple(issues),
        )

    def _route_parts(
        self, request: QuestionRequest, combined: CombinedParts
    ) -> QuestionRoutingResult | None:
        """Each part routed on its own text, intents in question order; None (route the
        question as one) unless every part is routable."""
        intents: list[QuestionIntent] = []
        for part, guarded in zip(combined.parts, combined.guarded, strict=True):
            routed = self.route(
                QuestionRequest(question=part, reference_instant=request.reference_instant)
            )
            if routed.status is not RoutingStatus.ROUTABLE or not routed.intents:
                return None
            intents.extend(
                intent.model_copy(
                    update={
                        "intent_id": f"intent-{len(intents) + index}",
                        "part": part,
                        "guarded_part": guarded,
                    }
                )
                for index, intent in enumerate(routed.intents, start=1)
            )
        return QuestionRoutingResult(
            request=request, status=RoutingStatus.ROUTABLE, intents=tuple(intents)
        )

    @staticmethod
    def _domains(question: str) -> tuple[QuestionDomain, ...]:
        named = QuestionIntentRouter._match(question, _DOMAIN_PATTERNS)
        return named or QuestionIntentRouter._match(question, _WEAK_DOMAIN_PATTERNS)

    @staticmethod
    def _match(
        question: str, patterns: tuple[tuple[QuestionDomain, tuple[str, ...]], ...]
    ) -> tuple[QuestionDomain, ...]:
        found: list[tuple[int, QuestionDomain]] = []
        for domain, phrases in patterns:
            compiled = _COMPILED.get(phrases)
            if compiled is None:
                compiled = re.compile("|".join(hi.phrase_pattern(phrase) for phrase in phrases))
                _COMPILED[phrases] = compiled
            match = compiled.search(question)
            if match is not None:
                found.append((match.start(), domain))
        return tuple(domain for _, domain in sorted(found))

    @staticmethod
    def _is_explicitly_general(question: str) -> bool:
        return any(phrase in question for phrase in _GENERAL_PATTERNS) or bool(
            _GENERAL_HINDI.search(question)
        )

    @staticmethod
    def _looks_like_supported_question(question: str) -> bool:
        return any(
            marker in question
            for marker in ("how", "when", "will", "what", "should", "why", "compare")
        ) or bool(_HINDI_QUESTION.search(question))

    @staticmethod
    def _shape(question: str) -> QuestionShape:
        # NEXT-HINDI-02: each English check also reads its Hindi and Hinglish words (kab, chahiye,
        # kyon, behtar; कब, चाहिए, क्यों, बेहतर), in the same order.
        if re.search(r"\b(when|kab|which (?:exact )?month|what (?:exact )?date)\b", question) or (
            hi.WHEN.search(question)
        ):
            return QuestionShape.TIMING
        if re.search(r"\bshould\b", question) or hi.SHOULD.search(question):
            return QuestionShape.DECISION
        if re.search(r"\bwhat happened\b", question) or hi.WHAT_HAPPENED.search(question):
            return QuestionShape.RETROSPECTIVE
        if re.search(r"\bwhy\b", question) or hi.WHY.search(question):
            return QuestionShape.EXPLANATORY
        if re.search(r"\b(compare|versus|vs\.?|better)\b", question) or hi.COMPARE.search(question):
            return QuestionShape.COMPARATIVE
        if re.search(r"\bhow will\b", question) or (
            hi.HOW.search(question) and hi.FUTURE.search(question)
        ):
            return QuestionShape.DESCRIPTIVE
        if re.search(r"(^|\s)(will|can i|do i have|is there)\b", question) or (
            hi.FUTURE.search(question) or hi.CAN.search(question)
        ):
            return QuestionShape.POTENTIAL
        return QuestionShape.DESCRIPTIVE

    def _temporal(
        self, question: str, request: QuestionRequest
    ) -> tuple[TemporalIntent, ResolvedTimeRange | None, RelativeTimeExpression | None]:
        absolute = self._absolute_time_range(question)
        if absolute is not None:
            return TemporalIntent.TIME_BOUND, absolute, None
        for (expression, pattern), (_, hindi) in zip(
            _RELATIVE_PATTERNS, _RELATIVE_HINDI, strict=True
        ):
            if re.search(pattern, question) or hindi.search(question):
                if request.reference_instant is None:
                    intent = (
                        TemporalIntent.HISTORICAL
                        if expression
                        in {
                            RelativeTimeExpression.LAST_YEAR,
                            RelativeTimeExpression.LAST_MONTH,
                        }
                        else TemporalIntent.TIME_BOUND
                    )
                    return intent, None, expression
                resolved_temporal, resolved_range = self._resolve_relative(
                    expression, request.reference_instant.date()
                )
                return resolved_temporal, resolved_range, None
        if re.search(r"\b(when|kab|which (?:exact )?month|what (?:exact )?date)\b", question) or (
            hi.WHEN.search(question)
        ):
            return TemporalIntent.TIME_BOUND, None, None
        if re.search(r"\b(currently|current|now|at present)\b", question) or hi.NOW.search(
            question
        ):
            return TemporalIntent.CURRENT, None, None
        if re.search(r"\b(how will|will i|future|grow)\b", question) or hi.FUTURE.search(question):
            return TemporalIntent.FUTURE_GENERAL, None, None
        if re.search(r"\b(happened|previously|past)\b", question) or hi.PAST.search(question):
            return TemporalIntent.HISTORICAL, None, None
        return TemporalIntent.TIMELESS, None, None

    @staticmethod
    def _absolute_time_range(question: str) -> ResolvedTimeRange | None:
        dates = re.search(
            r"\b(?:between|from) (\d{4}-\d{2}-\d{2}) (?:and|to) (\d{4}-\d{2}-\d{2})\b",
            question,
        ) or hi.DATE_SPAN.search(question)
        if dates:
            start, end = (value for value in dates.groups() if value)
            return ResolvedTimeRange(
                range_kind=TimeRangeKind.DATE_RANGE,
                start_date=date.fromisoformat(start),
                end_date=date.fromisoformat(end),
                source=TimeRangeSource.ABSOLUTE,
            )
        span = re.search(
            r"\b(?:between|from) (\d{4}) (?:and|to) (\d{4})\b", question
        ) or hi.YEAR_SPAN.search(question)
        if span:
            first, last = (int(value) for value in span.groups() if value)
            return ResolvedTimeRange(
                range_kind=TimeRangeKind.DATE_RANGE,
                start_date=date(first, 1, 1),
                end_date=date(last, 12, 31),
                source=TimeRangeSource.ABSOLUTE,
            )
        comparison = QuestionIntentRouter._comparison_years(question)
        if comparison:
            return ResolvedTimeRange(
                range_kind=TimeRangeKind.DATE_RANGE,
                start_date=date(min(comparison), 1, 1),
                end_date=date(max(comparison), 12, 31),
                source=TimeRangeSource.ABSOLUTE,
            )
        month_names = (
            "january|february|march|april|may|june|july|august|september|october|november|december"
        )
        month = re.search(rf"\bin ({month_names}) (\d{{4}})\b", question)
        hindi_month = hi.IN_MONTH.search(question) if month is None else None
        if month or hindi_month:
            name, digits = (
                (month.group(1), month.group(2))
                if month
                else tuple(value for value in hindi_month.groups() if value)  # type: ignore[union-attr]
            )
            value = int(digits)
            month_number = hi.month_number(name)
            return ResolvedTimeRange(
                range_kind=TimeRangeKind.CALENDAR_MONTH,
                start_date=date(value, month_number, 1),
                end_date=date(value, month_number, monthrange(value, month_number)[1]),
                source=TimeRangeSource.ABSOLUTE,
            )
        year = re.search(r"\bin (\d{4})\b", question) or hi.IN_YEAR.search(question)
        if year:
            value = int(year.group(1))
            return ResolvedTimeRange(
                range_kind=TimeRangeKind.CALENDAR_YEAR,
                start_date=date(value, 1, 1),
                end_date=date(value, 12, 31),
                source=TimeRangeSource.ABSOLUTE,
            )
        return None

    @staticmethod
    def _comparison_years(question: str) -> tuple[int, ...]:
        if re.search(r"\b\d{4}-\d{2}-\d{2}\b", question):
            return ()
        if re.search(r"\b(?:between|from) \d{4} (?:and|to) \d{4}\b", question) or (
            hi.YEAR_SPAN.search(question)
        ):
            return ()
        if not (
            re.search(r"\b(compare|versus|vs\.?|better|or)\b", question)
            or re.search(r"\b(?:19|20)\d{2} and (?:19|20)\d{2}\b", question)
            or hi.COMPARE.search(question)
            or hi.OR.search(question)
            or hi.YEARS_AND.search(question)
        ):
            return ()
        years = tuple(
            dict.fromkeys(int(year) for year in re.findall(r"\b(?:19|20)\d{2}\b", question))
        )
        return years if len(years) >= 2 else ()

    @staticmethod
    def _requested_precision(question: str) -> RequestedTimingPrecision | None:
        if re.search(r"\b(exact|specific|precise)\s+(day|date)\b", question) or (
            hi.EXACT_DATE.search(question)
        ):
            return RequestedTimingPrecision.EXACT_DATE
        if re.search(r"\b(exact|specific|precise)\s+month\b", question) or (
            hi.EXACT_MONTH.search(question)
        ):
            return RequestedTimingPrecision.EXACT_MONTH
        if re.search(r"\b(which|what)\s+month\b", question) or hi.WHICH_MONTH.search(question):
            return RequestedTimingPrecision.MONTH
        if (
            re.search(r"\b(?:promoted|promotion)\b", question) or _HINDI_PROMOTION.search(question)
        ) and (
            re.search(
                r"\bin (?:january|february|march|april|may|june|july|august|"
                r"september|october|november|december) \d{4}\b",
                question,
            )
            or hi.IN_MONTH.search(question)
        ):
            return RequestedTimingPrecision.MONTH
        return RequestedTimingPrecision.BROAD

    @staticmethod
    def _career_focus(question: str, years: tuple[int, ...]) -> CareerQuestionFocus:
        if years:
            return CareerQuestionFocus.COMPARISON
        if re.search(r"\b(promotion|promoted)\b", question) or _HINDI_PROMOTION.search(question):
            return CareerQuestionFocus.PROMOTION
        if re.search(r"\b(profession|occupation|career path|which job|what job)\b", question) or (
            _HINDI_PROFESSION.search(question)
        ):
            return CareerQuestionFocus.PROFESSION
        if re.search(r"\b(strength|strengths|talent|talents)\b", question) or (
            _HINDI_STRENGTHS.search(question)
        ):
            return CareerQuestionFocus.STRENGTHS
        if re.search(r"\b(develop|development|progress|trajectory|grow|growth)\b", question) or (
            _HINDI_DEVELOPMENT.search(question)
        ):
            return CareerQuestionFocus.DEVELOPMENT
        if re.search(
            r"\b(when|timing|period|which (?:exact )?month|in (?:19|20)\d{2})\b", question
        ) or (
            re.search(r"\bkab\b", question)
            or hi.WHEN.search(question)
            or _HINDI_PERIOD.search(question)
            or hi.IN_YEAR.search(question)
        ):
            return CareerQuestionFocus.PERIOD
        return CareerQuestionFocus.PLACEMENT

    @staticmethod
    def _resolve_relative(
        expression: RelativeTimeExpression, reference_date: date
    ) -> tuple[TemporalIntent, ResolvedTimeRange]:
        if expression in {
            RelativeTimeExpression.THIS_YEAR,
            RelativeTimeExpression.NEXT_YEAR,
            RelativeTimeExpression.LAST_YEAR,
        }:
            year_offset = {
                RelativeTimeExpression.THIS_YEAR: 0,
                RelativeTimeExpression.NEXT_YEAR: 1,
                RelativeTimeExpression.LAST_YEAR: -1,
            }[expression]
            year = reference_date.year + year_offset
            temporal = TemporalIntent.HISTORICAL if year_offset < 0 else TemporalIntent.TIME_BOUND
            return temporal, ResolvedTimeRange(
                range_kind=TimeRangeKind.CALENDAR_YEAR,
                start_date=date(year, 1, 1),
                end_date=date(year, 12, 31),
                source=TimeRangeSource.RELATIVE_RESOLVED,
            )
        month_offset = {
            RelativeTimeExpression.THIS_MONTH: 0,
            RelativeTimeExpression.NEXT_MONTH: 1,
            RelativeTimeExpression.LAST_MONTH: -1,
        }[expression]
        month_index = reference_date.year * 12 + reference_date.month - 1 + month_offset
        year, month_zero_based = divmod(month_index, 12)
        month = month_zero_based + 1
        temporal = TemporalIntent.HISTORICAL if month_offset < 0 else TemporalIntent.TIME_BOUND
        return temporal, ResolvedTimeRange(
            range_kind=TimeRangeKind.CALENDAR_MONTH,
            start_date=date(year, month, 1),
            end_date=date(year, month, monthrange(year, month)[1]),
            source=TimeRangeSource.RELATIVE_RESOLVED,
        )
