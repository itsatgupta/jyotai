"""NEXT-HINDI-01: Hindi DRAFT texts of the "In plain words" panel: the walkthroughs (how each fact
is worked out), the glossary, the timing note and the panel's labels (see
``localization.catalogue``).  The paraphrases and commentaries the panel quotes are expert-held:
their lead-in is translated here, the text itself stays in English until Pandit Shastri approves
its Hindi version."""

from typing import Final

from astrologer.localization.patterns import Text

SOME_ENGLISH_NOTE: Final = "यहाँ कुछ पाठ अंग्रेज़ी में हैं: उनका हिंदी संस्करण अभी उपलब्ध नहीं है।"
OWNER_APPROVED_NOTE: Final = (
    "नियमों के पाठ, उनके सरल शब्दों में अर्थ, टिप्पणियाँ और व्याख्याएँ यहाँ हिंदी में हैं। इस हिंदी का कुछ भाग "
    "संचालक द्वारा स्वीकृत है और उस पर पंडित शास्त्री की पुष्टि लंबित है।"
)
READINGS_HINDI_REVIEWED_NOTE: Final = (
    "यहाँ दिखाई गई व्याख्याओं की हिंदी: पंडित शास्त्री द्वारा समीक्षित · {D1}।"
)
"""NEXT-V130: the Hindi of the readings, confirmed by the reviewer after the English was."""

TEXTS: Final[tuple[Text, ...]] = (
    # Labels and lead-ins.
    (
        "Prepared by JyotAI from the positions above with fixed texts, without AI; the "
        "calculated positions are the source of truth.",
        "JyotAI ने इसे ऊपर दी गई स्थितियों से पहले से लिखे पाठों के साथ, बिना AI के तैयार किया है; "
        "गणना की गई स्थितियाँ ही प्रामाणिक हैं।",
    ),
    (
        "Prepared by JyotAI from the yogas above with fixed texts, without AI; the calculated "
        "facts are the source of truth.",
        "JyotAI ने इसे ऊपर दिए गए योगों से पहले से लिखे पाठों के साथ, बिना AI के तैयार किया है; "
        "गणना से प्राप्त तथ्य ही प्रामाणिक हैं।",
    ),
    # NEXT-V1-ENABLE-ALL (DRAFT): the notes of a Hindi answer (the English is for the sheet only).
    ("Some texts here are in English: they have no Hindi version yet.", SOME_ENGLISH_NOTE),
    (
        "The rule texts, their plain words, the commentaries and the readings are in Hindi here. "
        "Part of this Hindi is owner-approved, with Pandit Shastri's confirmation of it pending.",
        OWNER_APPROVED_NOTE,
    ),
    (
        "The Hindi of the readings shown here: Reviewed by Pandit Shastri · {D}.",
        READINGS_HINDI_REVIEWED_NOTE,
    ),
    # NEXT-V1-ENABLE-ALL (DRAFT): the label of a reading shown before his itemised review.
    (
        "Owner-approved; Pandit Shastri's review pending",
        "संचालक द्वारा स्वीकृत; पंडित शास्त्री की समीक्षा लंबित",
    ),
    # NEXT-V142: the label of a gentler wording, on the owner's final approval (the Hindi of the
    # panel's own "owner-approved, not independently certified", which he approved).
    (
        "Owner-approved, not independently certified",
        "JyotAI के संचालक द्वारा अनुमोदित, स्वतंत्र रूप से प्रमाणित नहीं",
    ),
    ("Reviewed by Pandit Shastri", "पंडित शास्त्री द्वारा समीक्षित"),
    (
        "Approved by Pandit Shastri (general approval); itemised review after launch",
        "पंडित शास्त्री द्वारा स्वीकृत (सामान्य स्वीकृति); बिंदुवार समीक्षा लॉन्च के बाद",
    ),
    # The Lagna and house lords.
    (
        "Your Lagna, the sign rising in the east at your birth, is {S}; your houses are counted "
        "from it, one whole sign per house.",
        "आपका लग्न, यानी आपके जन्म के समय पूर्व में उदित राशि, {S1} है; आपके भाव इसी से गिने "
        "जाते हैं, हर भाव एक पूरी राशि।",
    ),
    ("Your {N} house is {S}.", "आपके {N1:e} भाव में {S1} राशि है।"),
    (
        "{S} is ruled by {P}, so {P} is your {N} lord.",
        "{S1} का स्वामी {P1} है, इसलिए {P2} आपके {N1:e} भाव का स्वामी है।",
    ),
    ("{P} is placed in {S}, your {N} house.", "{P1} {S1} में, आपके {N1:e} भाव में स्थित है।"),
    (
        "House lord: Each sign has a ruling planet, and the lord of a house is the planet that "
        "rules the sign that house falls in.",
        "भाव का स्वामी: हर राशि का एक स्वामी ग्रह होता है, और किसी भाव का स्वामी वह ग्रह है जो उस भाव "
        "में पड़ने वाली राशि का स्वामी है।",
    ),
    (
        "So to find a house lord you take the house's sign and then that sign's ruler.",
        "इसलिए भाव का स्वामी जानने के लिए उस भाव की राशि देखी जाती है, फिर उस राशि का स्वामी।",
    ),
    (
        "JyotAI uses the classical rulership of the seven visible planets; {P} and {P} rule no "
        "sign here.",
        "JyotAI सात दृश्य ग्रहों के शास्त्रीय स्वामित्व का उपयोग करता है; यहाँ {P1} और {P2} किसी "
        "राशि के स्वामी नहीं हैं।",
    ),
    # The Dasha walkthrough.
    (
        "Your Dasha periods start from {P}: at your birth it was in {NAK} nakshatra, whose lord "
        "is {P}, so your Vimshottari sequence began with {P} Mahadasha.",
        "आपकी दशाएँ {P1} से शुरू होती हैं: आपके जन्म के समय यह {NAK1} नक्षत्र में था, जिसका "
        "स्वामी {P2} है, इसलिए आपका विंशोत्तरी क्रम {P3} महादशा से शुरू हुआ।",
    ),
    (
        "The Mahadashas then follow a fixed order, {PL}, and the order repeats; inside each "
        "Mahadasha the Antardashas follow the same order, starting with the Mahadasha's own "
        "planet.",
        "इसके बाद महादशाएँ एक तय क्रम में आती हैं, {PL1}, और यह क्रम दोहराया जाता है; हर "
        "महादशा के भीतर अंतर्दशाएँ इसी क्रम में चलती हैं, महादशा के अपने ग्रह से शुरू होकर।",
    ),
    (
        "On {D}, the date of this answer, {P} Mahadasha ({D} to {D}) is running, and inside it "
        "{P} Antardasha ({D} to {D}).",
        "इस उत्तर की तिथि, {D1} को, {P1} महादशा ({D2} से {D3}) चल रही है, और उसके भीतर {P2} "
        "अंतर्दशा ({D4} से {D5})।",
    ),
    (
        "The Dasha dates shown are calculated periods, not dates of events.",
        "दिखाई गई दशा-तिथियाँ गणना की गई अवधियाँ हैं, घटनाओं की तिथियाँ नहीं।",
    ),
    (
        "This answer reads your birth chart, not a period of time, so it gives no date.",
        "यह उत्तर आपकी जन्म-कुंडली को पढ़ता है, किसी समय-अवधि को नहीं, इसलिए यह कोई तिथि नहीं देता।",
    ),
    # The glossary.
    (
        "Mahadasha: A Mahadasha is a main period of the Vimshottari system, named after the "
        "planet whose turn it is, its lord.",
        "महादशा: महादशा विंशोत्तरी पद्धति की मुख्य अवधि है, जिसका नाम उस ग्रह पर होता है जिसकी "
        "बारी होती है, यानी उसका स्वामी।",
    ),
    (
        "One Mahadasha follows another in the fixed Vimshottari order, and each lasts the years "
        "set for its planet.",
        "एक महादशा के बाद दूसरी, विंशोत्तरी के तय क्रम में आती है, और हर महादशा उतने वर्ष चलती "
        "है जितने उसके ग्रह के लिए निर्धारित हैं।",
    ),
    (
        "Kāraka: A kāraka is a planet the classical text names as a significator of a subject.",
        "कारक: कारक वह ग्रह है जिसे शास्त्रीय ग्रंथ किसी विषय का सूचक बताता है।",
    ),
    (
        "JyotAI names a kāraka for an area only where the source text names that planet for it, "
        "and shows where the kāraka is placed as a calculated fact.",
        "JyotAI किसी क्षेत्र के लिए कारक तभी बताता है जब मूल ग्रंथ उस क्षेत्र के लिए उस ग्रह का नाम "
        "लेता है, और कारक कहाँ स्थित है, यह गणना से प्राप्त तथ्य के रूप में दिखाता है।",
    ),
    (
        "Sign dignity: Sign dignity says whether a planet sits in one of its own signs, its sign "
        "of exaltation or its sign of debilitation, or in none of these.",
        "राशिगत स्थिति: राशिगत स्थिति बताती है कि कोई ग्रह अपनी स्वराशि में, अपनी उच्च राशि में या "
        "अपनी नीच राशि में है, या इनमें से किसी में नहीं।",
    ),
    (
        "JyotAI shows it as a calculated fact only, next to the rule it accompanies; it does not "
        "use it to judge or weigh anything.",
        "JyotAI इसे केवल गणना से प्राप्त तथ्य के रूप में, उस नियम के पास दिखाता है जिसके साथ यह "
        "आता है; यह इसका उपयोग किसी बात को आँकने या तौलने के लिए नहीं करता।",
    ),
    # NEXT-V1-RELEASE (owner-approved 2026-12-23): the glossary's Period themes entry, met on
    # charts the benchmark did not hold.
    (
        "Period themes: Period themes list the reviewed meanings recorded for the planet whose "
        "period it is and for the houses that planet rules and occupies.",
        "अवधि के विषय: अवधि के विषय उस ग्रह के लिए दर्ज समीक्षित अर्थ बताते हैं जिसकी अवधि चल रही "
        "है, और उन भावों के लिए भी जिनका वह ग्रह स्वामी है और जिनमें वह स्थित है।",
    ),
    (
        "Listing them is a project convention the reviewer approved; it describes context for "
        "the period and is not a prediction of events.",
        "इन्हें सूची में दिखाना इस परियोजना की एक परिपाटी है, जिसे समीक्षक ने स्वीकृत किया है; यह उस "
        "अवधि का संदर्भ बताती है, घटनाओं की भविष्यवाणी नहीं है।",
    ),
    # Significations in the walkthrough.
    (
        "Signification: {P}, placed in your D1 {N} house.",
        "कारकत्व: {P1}, आपकी D1 कुंडली के {N1:e} भाव में स्थित।",
    ),
    (
        "Signification: your D1 {N} house, {S}, whose lord is {P}.",
        "कारकत्व: आपकी D1 कुंडली का {N1} भाव, {S1}, जिसका स्वामी {P1} है।",
    ),
    (
        "Antardasha: An Antardasha is a sub-period inside a Mahadasha.",
        "अंतर्दशा: अंतर्दशा किसी महादशा के भीतर की उप-अवधि है।",
    ),
    (
        "Each Mahadasha is divided into nine Antardashas in the same fixed order, beginning with "
        "the Mahadasha's own planet, and each Antardasha takes a share of the Mahadasha in "
        "proportion to its planet's years in the {NUM}-year cycle.",
        "हर महादशा नौ अंतर्दशाओं में बँटी होती है, उसी तय क्रम में, महादशा के अपने ग्रह से शुरू "
        "होकर, और हर अंतर्दशा {NUM1} वर्ष के चक्र में अपने ग्रह के वर्षों के अनुपात में महादशा "
        "का हिस्सा लेती है।",
    ),
    (
        "Reviewed rule: A reviewed rule is a passage from the classical text Brihat Parashara "
        "Hora Shastra that went through JyotAI's human review (the evidence shows by whom).",
        "समीक्षित नियम: समीक्षित नियम शास्त्रीय ग्रंथ बृहत् पाराशर होरा शास्त्र का वह अंश है जो "
        "JyotAI की मानवीय समीक्षा से गुज़रा है (किसने समीक्षा की, यह साक्ष्य में दिखता है)।",
    ),
    (
        "The app quotes the reviewed wording as recorded and does not change it.",
        "ऐप समीक्षित शब्दों को उसी रूप में उद्धृत करता है जैसे वे दर्ज हैं, और उन्हें नहीं बदलता।",
    ),
    (
        "A rule applies to your chart only when its calculated condition is met.",
        "कोई नियम आपकी कुंडली पर तभी लागू होता है जब उसकी गणना की गई शर्त पूरी होती है।",
    ),
    (
        "D9 (Navamsa): The D9 or Navamsa is a divisional chart: each sign is divided into nine "
        "equal parts of {DEG}, and each part corresponds to a sign, which becomes the planet's "
        "Navamsa sign.",
        "D9 (नवांश): D9 या नवांश एक वर्ग कुंडली है: हर राशि को {DEG1} के नौ बराबर भागों में "
        "बाँटा जाता है, और हर भाग एक राशि से जुड़ा है, जो ग्रह की नवांश राशि बनती है।",
    ),
    (
        "JyotAI shows D9 positions as calculated facts only; no reviewed method for reading them "
        "has been approved yet.",
        "JyotAI D9 स्थितियों को केवल गणना से प्राप्त तथ्यों के रूप में दिखाता है; इन्हें पढ़ने "
        "की कोई समीक्षित पद्धति अभी स्वीकृत नहीं हुई है।",
    ),
)

# NEXT-V150: "What the texts say for your chart" (``application.texts_say``).
TEXTS_SAY_TEXTS: Final[tuple[Text, ...]] = (
    (
        "These are the approved readings of the classical texts that apply to your chart, each "
        "with its label.",
        "ये शास्त्रीय ग्रंथों के वे स्वीकृत पाठ हैं जो आपकी कुंडली पर लागू होते हैं, हर एक अपने लेबल के साथ।",
    ),
    (
        "Each one says what a text describes; it is not a prediction.",
        "हर पाठ बताता है कि ग्रंथ क्या वर्णन करता है; यह भविष्यवाणी नहीं है।",
    ),
    ("About {DOM}", "{DOM1} के बारे में"),
    ("About your question", "आपके प्रश्न के बारे में"),
    (
        "They apply because of the placements and periods calculated for your chart.",
        "ये आपकी कुंडली के लिए गणना की गई स्थितियों और अवधियों के कारण लागू होते हैं।",
    ),
    (
        "No approved reading about {DOM} applies to your chart.",
        "{DOM1} के बारे में कोई स्वीकृत पाठ आपकी कुंडली पर लागू नहीं होता।",
    ),
    (
        "No approved reading for this question applies to your chart.",
        "इस प्रश्न के लिए कोई स्वीकृत पाठ आपकी कुंडली पर लागू नहीं होता।",
    ),
    ("For your chart as a whole", "आपकी पूरी कुंडली के लिए"),
    (
        "They come from the yogas in your chart and from the signs Saturn and Jupiter are in on "
        "{D}, whatever you ask about.",
        "ये आपकी कुंडली के योगों से और {D1} को शनि और बृहस्पति जिन राशियों में हैं उनसे आते हैं, "
        "प्रश्न चाहे किसी विषय का हो।",
    ),
    (
        "No approved reading of a yoga in your chart, or of Saturn's or Jupiter's place on {D}, "
        "applies.",
        "आपकी कुंडली के किसी योग का, या {D1} को शनि या बृहस्पति की स्थिति का, कोई स्वीकृत पाठ "
        "लागू नहीं होता।",
    ),
    (
        "The readings for your chart as a whole are listed with the first part of this answer.",
        "आपकी पूरी कुंडली के पाठ इस उत्तर के पहले भाग के साथ दिए गए हैं।",
    ),
    (
        "On {D}, {P} is in the {N} sign from your Moon.",
        "{D1} को {P1} आपके चंद्रमा से {N1:i} राशि में है।",
    ),
    ("Your Hora chart (D2)", "आपकी होरा कुंडली (D2)"),
    ("Your Chaturthamsha chart (D4)", "आपकी चतुर्थांश कुंडली (D4)"),
    ("Your Saptamsha chart (D7)", "आपकी सप्तांश कुंडली (D7)"),
    ("Your Chaturvimshamsha chart (D24)", "आपकी चतुर्विंशांश कुंडली (D24)"),
    (
        "No approved Career rule establishes whether or when a promotion will occur.",
        "कोई स्वीकृत करियर नियम यह स्थापित नहीं करता कि पदोन्नति होती है या नहीं, और कब।",
    ),
    (
        "Project-owner review (not independently certified)",
        "परियोजना-संचालक की समीक्षा (स्वतंत्र रूप से प्रमाणित नहीं)",
    ),
)

# NEXT-V160: "Your house lords" (``application.house_lords``) and its section of the PDF.
HOUSE_LORD_TEXTS: Final[tuple[Text, ...]] = (
    (
        "Each house of your birth chart has a lord: the planet that rules the sign in it.",
        "आपकी जन्म कुंडली के हर भाव का एक स्वामी होता है: उस भाव की राशि का स्वामी ग्रह।",
    ),
    (
        "Here is the house each lord is in, and what the classical text describes for that "
        "placement.",
        "यहाँ दिखाया गया है कि हर स्वामी किस भाव में है, और शास्त्रीय ग्रंथ उस स्थिति का क्या वर्णन करता है।",
    ),
    (
        "The readings come from the chapter of the Brihat Parashara Hora Shastra on the results "
        "of the house lords.",
        "ये पाठ बृहत् पाराशर होरा शास्त्र के भावेशफल अध्याय से हैं।",
    ),
    (
        "Each one gives part of its verse in plain words.",
        "हर पाठ अपने श्लोक का एक भाग सरल शब्दों में बताता है।",
    ),
    (
        "The chapter adds that such results depend on how strong the planets are.",
        "अध्याय यह भी कहता है कि ऐसे फल ग्रहों के बल पर निर्भर करते हैं।",
    ),
    (
        "Your {N} lord, {P}, is in the {N} house.",
        "आपके {N1:e} भाव का स्वामी, {P1}, {N2:e} भाव में है।",
    ),
    ("No approved reading", "कोई स्वीकृत पाठ नहीं"),
    ("Your house lords", "आपके भावों के स्वामी"),
    ("Its lord", "उसका स्वामी"),
    ("The lord is in house", "स्वामी किस भाव में है"),
    ("Approved reading", "स्वीकृत पाठ"),
    (
        "The readings about {DOM} that come from a house lord's place are under \"Your house "
        'lords".',
        '{DOM1} के जो पाठ किसी भाव के स्वामी की स्थिति से आते हैं, वे "आपके भावों के स्वामी" में दिए गए हैं।',
    ),
)
