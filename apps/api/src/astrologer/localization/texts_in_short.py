"""NEXT-V180: the fixed texts of "In short" (``application.in_short``) in Hindi.  DRAFT for the
owner, in use: ``docs/review/in-short-sheet.md`` and Part H8 of the Hindi sheet."""

from typing import Final

from astrologer.localization.patterns import Text

_READINGS: Final[tuple[Text, ...]] = tuple(
    text
    for english, hindi in (
        ("These house-lord readings speak of {TP}", "भाव-स्वामियों के इन पाठों में {TP1}"),
        ("The approved yoga readings here speak of {TP}", "योगों के स्वीकृत पाठों में {TP1}"),
        (
            "The approved readings of these two places speak of {TP}",
            "इन दो स्थितियों के स्वीकृत पाठों में {TP1}",
        ),
        (
            "The approved readings of these charts speak of {TP}",
            "इन कुंडलियों के स्वीकृत पाठों में {TP1}",
        ),
        (
            "The approved readings of this match speak of {TP}",
            "इस मिलान के स्वीकृत पाठों में {TP1}",
        ),
        (
            "The approved reading for your question speaks of {TP}",
            "आपके प्रश्न के स्वीकृत पाठ में {TP1}",
        ),
        (
            "The {NUM} approved readings for your question speak of {TP}",
            "आपके प्रश्न के {NUM1} स्वीकृत पाठों में {TP1}",
        ),
        (
            "The approved reading about {DOM} also speaks of {TP}",
            "{DOM1} के बारे में स्वीकृत पाठ में {TP1}",
        ),
        (
            "The {NUM} approved readings about {DOM} also speak of {TP}",
            "{DOM1} के बारे में {NUM1} स्वीकृत पाठों में {TP1}",
        ),
        ("Taken together they speak of {TP}", "कुल मिलाकर इनमें {TP1}"),
    )
    for text in (
        (f"{english}.", f"{hindi} की बात {'भी ' if ' also ' in english else ''}है।"),
        (
            f"{english.replace('{TP}', '{TM}')}, among other subjects.",
            f"{hindi.replace('{TP1}', '{TM1}')} और कुछ अन्य विषयों की "
            f"बात {'भी ' if ' also ' in english else ''}है।",
        ),
    )
)

TEXTS: Final[tuple[Text, ...]] = (
    ("In short", "संक्षेप में"),
    (
        "This chart shows where the planets were when you were born.",
        "यह कुंडली दिखाती है कि आपके जन्म के समय ग्रह कहाँ थे।",
    ),
    (
        "Your Lagna (the sign rising at your birth) is {S}, and your Moon is in {S}.",
        "आपका लग्न (जन्म के समय उदय हो रही राशि) {S1} है और आपका चंद्रमा {S2} राशि में है।",
    ),
    (
        "The Sun is in {S}, and the Moon's nakshatra is {NAK}.",
        "सूर्य {S1} राशि में है और चंद्रमा का नक्षत्र {NAK1} है।",
    ),
    ("Retrograde at your birth: {PL}.", "आपके जन्म के समय वक्री: {PL1}।"),
    (
        "No planet from the Sun to Saturn was retrograde at your birth.",
        "आपके जन्म के समय सूर्य से शनि तक कोई ग्रह वक्री नहीं था।",
    ),
    (
        "Each house has a planet that rules it, and that planet sits in one of the twelve houses.",
        "हर भाव का एक स्वामी ग्रह होता है, और वह ग्रह बारह भावों में से किसी एक में बैठता है।",
    ),
    (
        "An approved reading is shown for {NUM} of your 12 house lords.",
        "आपके 12 भाव-स्वामियों में से {NUM1} के लिए स्वीकृत पाठ दिया गया है।",
    ),
    (
        "For your 12 house lords only the places are shown.",
        "आपके 12 भाव-स्वामियों की केवल स्थितियाँ दी गई हैं।",
    ),
    ("For the others only the place is shown.", "बाक़ी के लिए केवल स्थिति दी गई है।"),
    (
        "This timeline lists nine Mahadashas, from the one running at your birth.",
        "इस समय-रेखा में नौ महादशाएँ हैं, आपके जन्म के समय चल रही महादशा से शुरू होकर।",
    ),
    ("On {D} all nine are complete.", "{D1} को सभी नौ पूरी हो चुकी हैं।"),
    (
        "These dates are calculated; they do not say what a period will bring.",
        "ये तिथियाँ गणना से आती हैं; ये नहीं बतातीं कि कोई अवधि क्या लाएगी।",
    ),
    (
        "On {D} your {P} Mahadasha is running, until {D}.",
        "{D1} को आपकी {P1} महादशा चल रही है, जो {D2} तक है।",
    ),
    (
        "Within it, the {P} Antardasha runs until {D}.",
        "इसके भीतर {P1} अंतर्दशा {D1} तक चलती है।",
    ),
    ("The {P} Mahadasha follows.", "इसके बाद {P1} महादशा आती है।"),
    (
        "A yoga is a set combination of planets, and each one here has a fixed condition.",
        "योग ग्रहों का एक निश्चित संयोजन है, और यहाँ हर योग की अपनी निश्चित शर्त है।",
    ),
    (
        "Your chart meets none of the conditions checked.",
        "आपकी कुंडली जाँची गई शर्तों में से कोई पूरी नहीं करती।",
    ),
    ("Your chart meets the condition for {YL}.", "आपकी कुंडली इनकी शर्त पूरी करती है: {YL1}।"),
    (
        "On {D} Saturn is moving through {S}, the {N} sign from your Moon, and Jupiter through "
        "{S}, the {N}.",
        "{D1} को शनि {S1} में है, जो आपके चंद्रमा से {N1:i} राशि है, और बृहस्पति {S2} में है, जो {N2:i} राशि है।",
    ),
    (
        "The other planets are listed with the dates they change sign.",
        "बाक़ी ग्रह राशि बदलने की तिथियों के साथ दिए गए हैं।",
    ),
    (
        "A divisional chart splits each sign into smaller parts and places the planets again.",
        "वर्ग कुंडली हर राशि को छोटे भागों में बाँटकर ग्रहों को फिर से रखती है।",
    ),
    ("Your Lagna falls in {VL}.", "आपका लग्न {VL1} राशि में है।"),
    (
        "The rest is positions, with no meaning read into them.",
        "बाक़ी केवल स्थितियाँ हैं, जिनका कोई अर्थ नहीं निकाला गया है।",
    ),
    ("The match comes to {NUM} of {NUM} points.", "मिलान में {NUM2} में से {NUM1} अंक आते हैं।"),
    (
        "The points come from eight published tables that compare the places of the two Moons.",
        "ये अंक आठ प्रकाशित सारणियों से आते हैं, जो दोनों चंद्रमाओं की स्थितियों की तुलना करती हैं।",
    ),
    (
        "The number is a count from those tables, not a verdict on the match.",
        "यह संख्या उन सारणियों की गिनती है, मिलान पर कोई निर्णय नहीं।",
    ),
    (
        "To look at {DOM}, this answer starts from your {N} house, whose lord, {P}, is in your "
        "{N}.",
        "{DOM1} के लिए यह उत्तर आपके {N1:e} भाव से शुरू होता है, जिसका स्वामी {P1} आपके {N2:e} भाव में है।",
    ),
    (
        "It also looks at your {N} house, whose lord, {P}, is in your {N}.",
        "यह आपके {N1:e} भाव को भी देखता है, जिसका स्वामी {P1} आपके {N2:e} भाव में है।",
    ),
    (
        "One approved reading about {DOM} is shown.",
        "{DOM1} के बारे में एक स्वीकृत पाठ दिया गया है।",
    ),
    (
        "{NUM} approved readings about {DOM} are shown.",
        "{DOM1} के बारे में {NUM1} स्वीकृत पाठ दिए गए हैं।",
    ),
    (
        "There is no approved reading about {DOM} to show, so you see calculated facts.",
        "{DOM1} के बारे में दिखाने के लिए कोई स्वीकृत पाठ नहीं है, इसलिए आप गणना से प्राप्त तथ्य देखते हैं।",
    ),
    ("One approved reading for your question is shown.", "आपके प्रश्न के लिए एक स्वीकृत पाठ दिया गया है।"),
    (
        "{NUM} approved readings for your question are shown.",
        "आपके प्रश्न के लिए {NUM1} स्वीकृत पाठ दिए गए हैं।",
    ),
    (
        "There is no approved reading for your question to show, so you see calculated facts.",
        "आपके प्रश्न के लिए दिखाने को कोई स्वीकृत पाठ नहीं है, इसलिए आप गणना से प्राप्त तथ्य देखते हैं।",
    ),
    (
        "Each one is given in full below, with its label.",
        "हर पाठ नीचे पूरा दिया गया है, अपने लेबल के साथ।",
    ),
    ("It is given in full below, with its label.", "यह नीचे पूरा दिया गया है, अपने लेबल के साथ।"),
    (
        "The facts behind the answer about {DOM} are listed below.",
        "{DOM1} के बारे में इस उत्तर के तथ्य नीचे दिए गए हैं।",
    ),
    (
        "The facts behind the answer for your question are listed below.",
        "आपके प्रश्न के इस उत्तर के तथ्य नीचे दिए गए हैं।",
    ),
    (
        "This chapter gathers {NUM} approved readings, grouped by {NUM} areas of life and then "
        "for the chart as a whole.",
        "इस अध्याय में {NUM1} स्वीकृत पाठ हैं, पहले जीवन के {NUM2} क्षेत्रों के अनुसार और फिर पूरी कुंडली के लिए।",
    ),
    ("This chapter is where approved readings are listed.", "इस अध्याय में स्वीकृत पाठ दिए जाते हैं।"),
    ("None of them applies to your chart.", "इनमें से कोई आपकी कुंडली पर लागू नहीं होता।"),
    ("This chapter has one approved reading.", "इस अध्याय में एक स्वीकृत पाठ है।"),
    (
        "Each one is a description from a text and carries its own label.",
        "हर पाठ किसी ग्रंथ का वर्णन है और उसका अपना लेबल है।",
    ),
    ("These are the details you entered.", "ये वे विवरण हैं जो आपने भरे।"),
    (
        "Every chart, date and period in this document is calculated from them.",
        "इस दस्तावेज़ की हर कुंडली, तिथि और अवधि की गणना इन्हीं से हुई है।",
    ),
    (
        "This page says what the document is and is not for.",
        "यह पृष्ठ बताता है कि यह दस्तावेज़ किसके लिए है और किसके लिए नहीं।",
    ),
    (
        "Please read it before you rely on anything here.",
        "यहाँ की किसी भी बात पर निर्भर होने से पहले इसे पढ़ लें।",
    ),
    *_READINGS,
)
