"""NEXT-HINDI-01: Hindi DRAFT texts of the chart page: "Transits now", the divisional charts
(D2, D4, D7, D24), "Yogas in your chart" and "Match two charts" (see
``localization.catalogue``).  Quotations from published translations stay in their language
(``{Q}``)."""

from typing import Final

from astrologer.localization.patterns import Text

_YOGA_NAMES: Final = (
    ("Raja yoga", "राजयोग"),
    ("Dhana yoga", "धनयोग"),
    ("Gajakesari yoga", "गजकेसरी योग"),
    ("Budhaditya yoga", "बुधादित्य योग"),
    ("Ruchaka yoga", "रुचक योग"),
    ("Bhadra yoga", "भद्र योग"),
    ("Hamsa yoga", "हंस योग"),
    ("Malavya yoga", "मालव्य योग"),
    ("Sasa yoga", "शश योग"),
    ("Neecha Bhanga Raja yoga", "नीचभंग राजयोग"),
    ("Viparita Raja yoga", "विपरीत राजयोग"),
    ("Harsha yoga", "हर्ष योग"),
    ("Sarala yoga", "सरल योग"),
    ("Vimala yoga", "विमल योग"),
    ("Pancha Mahapurusha yoga", "पंच महापुरुष योग"),
)

_VARGA_NAMES: Final = (
    ("2", "Hora", "होरा"),
    ("4", "Chaturthamsha", "चतुर्थांश"),
    ("7", "Saptamsha", "सप्तांश"),
    ("9", "Navamsa", "नवांश"),
    ("10", "Dashamsha", "दशमांश"),
    ("24", "Chaturvimshamsha", "चतुर्विंशांश"),
)

TEXTS: Final[tuple[Text, ...]] = (
    # "Transits now".
    (
        "{P} is in {S}: your {N} house from the Lagna and the {N} sign from your {P}.",
        "{P1} {S1} में है: लग्न से आपका {N1} भाव और आपके {P2} से {N2:i} राशि।",
    ),
    (
        "It entered {S} from {S} on {D} and leaves it for {S} on {D}.",
        "यह {D1} को {S2} से {S1} में आया और {D2} को {S1} छोड़कर {S3} में जाता है।",
    ),
    (
        "So {P} is in your {N} house from the Lagna and the {N} sign from your {P}.",
        "इसलिए {P1} लग्न से आपके {N1:e} भाव में और आपके {P2} से {N2:i} राशि में है।",
    ),
    (
        "{P} is moving through the {N} sign from your {P}, from {D} to {D}.",
        "{P1} आपके {P2} से {N1:i} राशि में {D1} से {D2} तक गोचर कर रहा है।",
    ),
    ("{P}", "{P1}"),
    # Divisional charts.
    (
        "{P} is at {DEG} in {S}, an odd sign, in the {N} part ({DEG} to {DEG}).",
        "{P1} {S1} में {DEG1} पर है, जो विषम राशि है, {N1} भाग में ({DEG2} से {DEG3})।",
    ),
    (
        "{P} is at {DEG} in {S}, an even sign, in the {N} part ({DEG} to {DEG}).",
        "{P1} {S1} में {DEG1} पर है, जो सम राशि है, {N1} भाग में ({DEG2} से {DEG3})।",
    ),
    (
        "Your Lagna is at {DEG} in {S}, an odd sign, in the {N} part ({DEG} to {DEG}).",
        "आपका लग्न {S1} में {DEG1} पर है, जो विषम राशि है, {N1} भाग में ({DEG2} से {DEG3})।",
    ),
    (
        "Your Lagna is at {DEG} in {S}, an even sign, in the {N} part ({DEG} to {DEG}).",
        "आपका लग्न {S1} में {DEG1} पर है, जो सम राशि है, {N1} भाग में ({DEG2} से {DEG3})।",
    ),
    (
        "Counting from {S}, the {N} sign is {S}, so {P} is in {S} in your D{NUM}.",
        "{S1} से गिनने पर {N1:i} राशि {S2} है, इसलिए आपकी D{NUM1} कुंडली में {P1} {S3} में है।",
    ),
    (
        "Counting from the sign itself, {S}, the {N} sign is {S}, so {P} is in {S} in your D{NUM}.",
        "उसी राशि, {S1}, से गिनने पर {N1:i} राशि {S2} है, इसलिए आपकी D{NUM1} कुंडली में {P1} {S3} में है।",
    ),
    (
        "{P} is at {DEG} in {S}, in the {N} part ({DEG} to {DEG}): the {N} sign from {S}, {S}, so "
        "{P} is in {S} in your D{NUM}.",
        "{P1} {S1} में {DEG1} पर, {N1} भाग में है ({DEG2} से {DEG3}): {S2} से {N2:i} राशि, {S3}, "
        "इसलिए आपकी D{NUM1} कुंडली में {P2} {S4} में है।",
    ),
    ("{P} is in {S} in your D{NUM}.", "आपकी D{NUM1} कुंडली में {P1} {S1} में है।"),
    (
        "Your {N} lord, {P}, is in {S}, {P}'s hora, in your D2.",
        "आपकी D2 कुंडली में आपके {N1:e} भाव का स्वामी, {P1}, {S1} में, यानी {P2} की होरा में है।",
    ),
    # Yogas.
    ("JyotAI checks only the condition shown.", "JyotAI केवल दिखाई गई शर्त की जाँच करता है।"),
    (
        "It gives no verdict on any yoga, does not weigh the other factors some texts add (such "
        "as combustion), and lists the yogas in a fixed order by kind; the order says nothing "
        "about any yoga.",
        "यह किसी योग पर कोई निर्णय नहीं देता, कुछ ग्रंथों द्वारा जोड़े गए अन्य कारकों (जैसे अस्त होना) "
        "को नहीं तौलता, और योगों को उनके प्रकार के अनुसार एक तय क्रम में सूचीबद्ध करता है; यह क्रम "
        "किसी योग के बारे में कुछ नहीं कहता।",
    ),
    (
        "What each yoga is traditionally read to mean is with the expert reviewer, Pandit "
        "Shastri, and is not shown until he approves it.",
        "परंपरा में हर योग का क्या अर्थ लिया जाता है, यह विशेषज्ञ समीक्षक पंडित शास्त्री के पास है, "
        "और उनकी स्वीकृति तक नहीं दिखाया जाता।",
    ),
    (
        "JyotAI checks these yogas: Raja, Dhana, Gajakesari, Budhaditya, the five Pancha "
        "Mahapurusha yogas (Ruchaka, Bhadra, Hamsa, Malavya, Sasa), Neecha Bhanga Raja, and "
        "Viparita Raja (Harsha, Sarala, Vimala).",
        "JyotAI इन योगों की जाँच करता है: राज, धन, गजकेसरी, बुधादित्य, पाँच पंच महापुरुष योग "
        "(रुचक, भद्र, हंस, मालव्य, शश), नीचभंग राज, और विपरीत राज (हर्ष, सरल, विमल)।",
    ),
    (
        "Your Lagna is {S}, so your houses are counted from {S} by whole signs, {S} being the {N}.",
        "आपका लग्न {S1} है, इसलिए आपके भाव {S2} से पूरी राशियों के अनुसार गिने जाते हैं, {S3} {N1} भाव है।",
    ),
    (
        "{P} and {P} are both in {S}, your {N} house: being in one sign is one of the relations "
        "the text names.",
        "{P1} और {P2} दोनों {S1} में, आपके {N1:e} भाव में हैं: एक ही राशि में होना ग्रंथ में बताए गए "
        "संबंधों में से एक है।",
    ),
    (
        "The Raja yogas whose condition is met in your D1 chart (Raja, Neecha Bhanga Raja and "
        "Viparita Raja yogas), as calculated facts.",
        "वे राजयोग जिनकी शर्त आपकी D1 कुंडली में पूरी होती है (राज, नीचभंग राज और विपरीत राज योग), "
        "गणना से प्राप्त तथ्यों के रूप में।",
    ),
    (
        "They are shown beside a Career answer as part of your chart; the answer above does not "
        "use them.",
        "ये करियर उत्तर के साथ आपकी कुंडली के हिस्से के रूप में दिखाए जाते हैं; ऊपर का उत्तर इनका उपयोग नहीं करता।",
    ),
    *((name, hindi) for name, hindi in _YOGA_NAMES),
    *((f"{name}: {{PL}}", f"{hindi}: {{PL1}}") for name, hindi in _YOGA_NAMES),
    ("{S}: {P}", "{S1}: {P1}"),
    (
        "Counting from {S} as the {N}, {S} is the {N}; counting from {S} as the {N}, it is the "
        "{N}.",
        "{S1} को {N1:i} मानकर गिनने पर {S2} {N2:i} राशि है; {S3} को {N3:i} मानकर गिनने पर यह "
        "{N4:i} है।",
    ),
    # Sources.
    # NEXT-V170: the 10th lord in the 7th house, Pandit Shastri's own reading.
    ("Pandit Shastri's reading", "पंडित शास्त्री की व्याख्या"),
    (
        "His decision on the 10th lord in the 7th house",
        "7वें भाव में 10वें भाव के स्वामी पर उनका निर्णय",
    ),
    (
        "jyotai.reviewer-readings.pandit-shastri.10th-lord.7: His decision on the 10th lord in the "
        "7th house",
        "jyotai.reviewer-readings.pandit-shastri.10th-lord.7: 7वें भाव में 10वें भाव के स्वामी पर पंडित "
        "शास्त्री का निर्णय",
    ),
    (
        "Relayed by JyotAI's owner, who keeps the written confirmation; not a quotation from a "
        "classical text.",
        "JyotAI के संचालक ने यह निर्णय पहुँचाया और लिखित पुष्टि उनके पास है; यह किसी शास्त्रीय ग्रंथ का "
        "उद्धरण नहीं है।",
    ),
    ("Phaladeepika Ch. {NUM} v. {NUM}", "फलदीपिका अध्याय {NUM1} श्लोक {NUM2}"),
    (
        "Brihat Parashara Hora Shastra / Brihat Parashara Hora Shastram",
        "बृहत् पाराशर होरा शास्त्र / बृहत्पाराशरहोराशास्त्रम्",
    ),
    (
        "Phaladeepika of Mantreswara, V. Subrahmanya Sastri's translation (wisdomlib)",
        "मंत्रेश्वर की फलदीपिका, वी. सुब्रह्मण्य शास्त्री का अनुवाद (wisdomlib)",
    ),
    (
        "Chapter {NUM} (Yogas), sloka {NUM}; results in slokas {NUM} (Harsha), {NUM} (Sarala), "
        "{NUM} (Vimala)",
        "अध्याय {NUM1} (योग), श्लोक {NUM2}; फल श्लोक {NUM3} (हर्ष), {NUM4} (सरल) और {NUM5} (विमल) में",
    ),
    (
        "As printed on the OCR page ('{NUM} th' is likely '{Q}', 'harpayoga' Harsha).",
        "OCR पृष्ठ पर जैसा छपा है ('{NUM1} th' संभवतः '{Q1}' है, 'harpayoga' हर्ष है)।",
    ),
    (
        "The name 'Viparita Raja yoga' is not on these pages; sloka {NUM} ({Q}) is read by some "
        "as that yoga.",
        "'विपरीत राजयोग' नाम इन पृष्ठों पर नहीं है; श्लोक {NUM1} ({Q1}) को कुछ लोग यही योग मानते हैं।",
    ),
    (
        "The D24 (Chaturvimshamsha) divides each sign into {NUM} parts of {DEG}.",
        "D24 (चतुर्विंशांश) हर राशि को {DEG1} के {NUM1} भागों में बाँटता है।",
    ),
    (
        "In an odd sign ({S}, {S}, {S}, {S}, {S} and {S}) the parts are counted from {S}; in an "
        "even sign ({S}, {S}, {S}, {S}, {S} and {S}) they are counted from {S}.",
        "विषम राशि ({S1}, {S2}, {S3}, {S4}, {S5} और {S6}) में भाग {S7} से गिने जाते हैं; सम राशि "
        "({S8}, {S9}, {S10}, {S11}, {S12} और {S13}) में वे {S14} से गिने जाते हैं।",
    ),
    (
        "The sign the count starts from is the {N}, and the count goes forward through the "
        "signs, round the zodiac twice.",
        "जिस राशि से गिनती शुरू होती है वह {N1:i} है, और गिनती राशियों में आगे बढ़ती है, राशिचक्र के दो चक्कर।",
    ),
    (
        "Counting from {S}, the {N} sign is {S}, so your D{NUM} Lagna is {S}.",
        "{S1} से गिनने पर {N1:i} राशि {S2} है, इसलिए आपका D{NUM1} लग्न {S3} है।",
    ),
    (
        "What the D{NUM} is read to mean awaits Pandit Shastri's review, so JyotAI shows no "
        "reading of it.",
        "D{NUM1} का क्या अर्थ लिया जाता है, यह पंडित शास्त्री की समीक्षा की प्रतीक्षा में है, "
        "इसलिए JyotAI इसका कोई अर्थ नहीं दिखाता।",
    ),
    (
        "Counting from the {N} sign from {S}, {S}, the {N} sign is {S}, so {P} is in {S} in your "
        "D{NUM}.",
        "{S1} से {N1:i} राशि, {S2}, से गिनने पर {N2:i} राशि {S3} है, इसलिए आपकी D{NUM1} कुंडली "
        "में {P1} {S4} में है।",
    ),
    (
        "Counting from the {N} sign from {S}, {S}, the {N} sign is {S}, so your D{NUM} Lagna is "
        "{S}.",
        "{S1} से {N1:i} राशि, {S2}, से गिनने पर {N2:i} राशि {S3} है, इसलिए आपका D{NUM1} लग्न {S4} है।",
    ),
    (
        "Counting from the sign itself, {S}, the {N} sign is {S}, so your D{NUM} Lagna is {S}.",
        "उसी राशि, {S1}, से गिनने पर {N1:i} राशि {S2} है, इसलिए आपका D{NUM1} लग्न {S3} है।",
    ),
    (
        "The D7 (Saptamsha) divides each sign into seven equal parts of {DEG} ({DEG} divided by "
        "{NUM}).",
        "D7 (सप्तांश) हर राशि को {DEG1} के सात बराबर भागों में बाँटता है ({DEG2} को {NUM1} से भाग देकर)।",
    ),
    (
        "In an odd sign ({S}, {S}, {S}, {S}, {S} and {S}) the parts are counted from the sign "
        "itself; in an even sign ({S}, {S}, {S}, {S}, {S} and {S}) they are counted from the {N} "
        "sign from it.",
        "विषम राशि ({S1}, {S2}, {S3}, {S4}, {S5} और {S6}) में भाग उसी राशि से गिने जाते हैं; सम "
        "राशि ({S7}, {S8}, {S9}, {S10}, {S11} और {S12}) में वे उससे {N1:i} राशि से गिने जाते "
        "हैं।",
    ),
    (
        "The sign the count starts from is the {N}.",
        "जिस राशि से गिनती शुरू होती है वह {N1:i} है।",
    ),
    (
        "The D2 (Hora) halves each sign: {DEG} to {DEG} and {DEG} to {DEG}.",
        "D2 (होरा) हर राशि को दो हिस्सों में बाँटता है: {DEG1} से {DEG2} और {DEG3} से {DEG4}।",
    ),
    (
        "In an odd sign ({S}, {S}, {S}, {S}, {S} and {S}) the first half is {P}'s hora and the "
        "second half {P}'s; in an even sign ({S}, {S}, {S}, {S}, {S} and {S}) the first half is "
        "{P}'s hora and the second half {P}'s.",
        "विषम राशि ({S1}, {S2}, {S3}, {S4}, {S5} और {S6}) में पहला आधा {P1} की होरा है और दूसरा "
        "आधा {P2} की; सम राशि ({S7}, {S8}, {S9}, {S10}, {S11} और {S12}) में पहला आधा {P3} की "
        "होरा है और दूसरा आधा {P4} की।",
    ),
    (
        "The D2 chart draws {P}'s hora as {S} and {P}'s hora as {S}, the signs {P} and {P} rule.",
        "D2 कुंडली {P1} की होरा को {S1} और {P2} की होरा को {S2} के रूप में दिखाती है, वे राशियाँ "
        "जिनके स्वामी {P3} और {P4} हैं।",
    ),
    (
        "The D4 (Chaturthamsha) divides each sign into four parts of {DEG}.",
        "D4 (चतुर्थांश) हर राशि को {DEG1} के चार भागों में बाँटता है।",
    ),
    (
        "The {N} part is the sign itself, the {N} part is the {N} sign from it, the {N} part is "
        "the {N} sign from it and the {N} part is the {N} sign from it.",
        "{N1} भाग वही राशि है, {N2} भाग उससे {N3:i} राशि है, {N4} भाग उससे {N5:i} राशि है और "
        "{N6} भाग उससे {N7:i} राशि है।",
    ),
    (
        "{P} (your {N} lord) is at {DEG} in {S}, an even sign, in the {N} part ({DEG} to {DEG}).",
        "{P1} (आपके {N1:e} भाव का स्वामी) {S1} में {DEG1} पर है, जो सम राशि है, {N2} भाग में "
        "({DEG2} से {DEG3})।",
    ),
    (
        "{P} (your {N} lord) is at {DEG} in {S}, an odd sign, in the {N} part ({DEG} to {DEG}).",
        "{P1} (आपके {N1:e} भाव का स्वामी) {S1} में {DEG1} पर है, जो विषम राशि है, {N2} भाग में "
        "({DEG2} से {DEG3})।",
    ),
    (
        "{P} (your {NL} lord) is at {DEG} in {S}, an even sign, in the {N} part ({DEG} to {DEG}).",
        "{P1} (आपके {NL1:e} भावों का स्वामी) {S1} में {DEG1} पर है, जो सम राशि है, {N1} भाग में "
        "({DEG2} से {DEG3})।",
    ),
    (
        "{P} (your {NL} lord) is at {DEG} in {S}, an odd sign, in the {N} part ({DEG} to {DEG}).",
        "{P1} (आपके {NL1:e} भावों का स्वामी) {S1} में {DEG1} पर है, जो विषम राशि है, {N1} भाग "
        "में ({DEG2} से {DEG3})।",
    ),
    (
        "Counting from {S} as the {N}, {S} is the {N}.",
        "{S1} को {N1:i} मानकर गिनने पर {S2} {N2:i} राशि है।",
    ),
    (
        "Your D2 (Hora) Lagna is {S}, {P}'s hora.",
        "आपका D2 (होरा) लग्न {S1} है, यानी {P1} की होरा।",
    ),
    (
        "Your {N} lord, {P}, is in {S} in your D{NUM}.",
        "आपकी D{NUM1} कुंडली में आपके {N1:e} भाव का स्वामी, {P1}, {S1} में है।",
    ),
    (
        "Your {NL} lord, {P}, is in {S} in your D{NUM}.",
        "आपकी D{NUM1} कुंडली में आपके {NL1:e} भावों का स्वामी, {P1}, {S1} में है।",
    ),
    (
        "Your {NL} lord, {P}, is in {S}, {P}'s hora, in your D2.",
        "आपकी D2 कुंडली में आपके {NL1:e} भावों का स्वामी, {P1}, {S1} में, यानी {P2} की होरा में है।",
    ),
    (
        "{P} is in {S}, {P}'s hora, in your D2.",
        "आपकी D2 कुंडली में {P1} {S1} में, यानी {P2} की होरा में है।",
    ),
    (
        "These are calculated D24 (Chaturvimshamsha) positions; the reviewed reading of the D24 "
        "chart says only what the chart is considered for, so JyotAI reads no meaning for "
        "education into them.",
        "ये गणना की गई D24 (चतुर्विंशांश) स्थितियाँ हैं; D24 कुंडली का समीक्षित पाठ केवल यह "
        "बताता है कि इस कुंडली से किस विषय का विचार किया जाता है, इसलिए "
        "JyotAI इनमें शिक्षा के लिए कोई अर्थ नहीं पढ़ता।",
    ),
    (
        "These are calculated D7 (Saptamsha) positions; the reviewed reading of the D7 "
        "chart says only what the chart is considered for, so JyotAI reads no meaning for children "
        "into them.",
        "ये गणना की गई D7 (सप्तांश) स्थितियाँ हैं; D7 कुंडली का समीक्षित पाठ केवल यह बताता है कि "
        "इस कुंडली से किस विषय का विचार किया जाता है, इसलिए JyotAI इनमें संतान के लिए कोई अर्थ नहीं पढ़ता।",
    ),
    (
        "These are calculated D2 (Hora) positions; the reviewed reading of the D2 "
        "chart says only what the chart is considered for, so JyotAI reads no meaning for wealth "
        "into them.",
        "ये गणना की गई D2 (होरा) स्थितियाँ हैं; D2 कुंडली का समीक्षित पाठ केवल यह बताता है कि "
        "इस कुंडली से किस विषय का विचार किया जाता है, इसलिए JyotAI इनमें धन के लिए कोई अर्थ नहीं पढ़ता।",
    ),
    (
        "These are calculated D4 (Chaturthamsha) positions; the reviewed reading of the D4 "
        "chart says only what the chart is considered for, so JyotAI reads no meaning for property "
        "into them.",
        "ये गणना की गई D4 (चतुर्थांश) स्थितियाँ हैं; D4 कुंडली का समीक्षित पाठ केवल यह बताता है कि "
        "इस कुंडली से किस विषय का विचार किया जाता है, इसलिए JyotAI इनमें संपत्ति के लिए कोई अर्थ नहीं पढ़ता।",
    ),
    (
        "These are calculated D9 (Navamsa) positions; no reviewed interpretation of the D9 chart "
        "for marriage exists yet, so JyotAI reads no meaning into them.",
        "ये गणना की गई D9 (नवांश) स्थितियाँ हैं; विवाह के लिए D9 कुंडली की कोई समीक्षित व्याख्या "
        "अभी नहीं है, इसलिए JyotAI इनमें कोई अर्थ नहीं पढ़ता।",
    ),
    (
        "{P} is at {DEG} in {S}, an odd sign, in the first half: {P}'s hora, so {P} is in {S} in "
        "your D2.",
        "{P1} {S1} में {DEG1} पर है, जो विषम राशि है, पहले आधे में: {P2} की होरा, इसलिए आपकी D2 "
        "कुंडली में {P3} {S2} में है।",
    ),
    (
        "{P} is at {DEG} in {S}, an odd sign, in the second half: {P}'s hora, so {P} is in {S} "
        "in your D2.",
        "{P1} {S1} में {DEG1} पर है, जो विषम राशि है, दूसरे आधे में: {P2} की होरा, इसलिए आपकी D2 "
        "कुंडली में {P3} {S2} में है।",
    ),
    (
        "{P} is at {DEG} in {S}, an even sign, in the first half: {P}'s hora, so {P} is in {S} "
        "in your D2.",
        "{P1} {S1} में {DEG1} पर है, जो सम राशि है, पहले आधे में: {P2} की होरा, इसलिए आपकी D2 "
        "कुंडली में {P3} {S2} में है।",
    ),
    (
        "{P} is at {DEG} in {S}, an even sign, in the second half: {P}'s hora, so {P} is in {S} "
        "in your D2.",
        "{P1} {S1} में {DEG1} पर है, जो सम राशि है, दूसरे आधे में: {P2} की होरा, इसलिए आपकी D2 "
        "कुंडली में {P3} {S2} में है।",
    ),
    (
        "{P} (your {N} lord) is at {DEG} in {S}, an odd sign, in the first half: {P}'s hora, so "
        "{P} is in {S} in your D2.",
        "{P1} (आपके {N1:e} भाव का स्वामी) {S1} में {DEG1} पर है, जो विषम राशि है, पहले आधे में: "
        "{P2} की होरा, इसलिए आपकी D2 कुंडली में {P3} {S2} में है।",
    ),
    (
        "{P} (your {N} lord) is at {DEG} in {S}, an odd sign, in the second half: {P}'s hora, so "
        "{P} is in {S} in your D2.",
        "{P1} (आपके {N1:e} भाव का स्वामी) {S1} में {DEG1} पर है, जो विषम राशि है, दूसरे आधे में: "
        "{P2} की होरा, इसलिए आपकी D2 कुंडली में {P3} {S2} में है।",
    ),
    (
        "{P} (your {N} lord) is at {DEG} in {S}, an even sign, in the first half: {P}'s hora, so "
        "{P} is in {S} in your D2.",
        "{P1} (आपके {N1:e} भाव का स्वामी) {S1} में {DEG1} पर है, जो सम राशि है, पहले आधे में: "
        "{P2} की होरा, इसलिए आपकी D2 कुंडली में {P3} {S2} में है।",
    ),
    (
        "{P} (your {N} lord) is at {DEG} in {S}, an even sign, in the second half: {P}'s hora, "
        "so {P} is in {S} in your D2.",
        "{P1} (आपके {N1:e} भाव का स्वामी) {S1} में {DEG1} पर है, जो सम राशि है, दूसरे आधे में: "
        "{P2} की होरा, इसलिए आपकी D2 कुंडली में {P3} {S2} में है।",
    ),
    (
        "{P} (your {NL} lord) is at {DEG} in {S}, an odd sign, in the first half: {P}'s hora, so "
        "{P} is in {S} in your D2.",
        "{P1} (आपके {NL1:e} भावों का स्वामी) {S1} में {DEG1} पर है, जो विषम राशि है, पहले आधे "
        "में: {P2} की होरा, इसलिए आपकी D2 कुंडली में {P3} {S2} में है।",
    ),
    (
        "{P} (your {NL} lord) is at {DEG} in {S}, an odd sign, in the second half: {P}'s hora, "
        "so {P} is in {S} in your D2.",
        "{P1} (आपके {NL1:e} भावों का स्वामी) {S1} में {DEG1} पर है, जो विषम राशि है, दूसरे आधे "
        "में: {P2} की होरा, इसलिए आपकी D2 कुंडली में {P3} {S2} में है।",
    ),
    (
        "{P} (your {NL} lord) is at {DEG} in {S}, an even sign, in the first half: {P}'s hora, "
        "so {P} is in {S} in your D2.",
        "{P1} (आपके {NL1:e} भावों का स्वामी) {S1} में {DEG1} पर है, जो सम राशि है, पहले आधे में: "
        "{P2} की होरा, इसलिए आपकी D2 कुंडली में {P3} {S2} में है।",
    ),
    (
        "{P} (your {NL} lord) is at {DEG} in {S}, an even sign, in the second half: {P}'s hora, "
        "so {P} is in {S} in your D2.",
        "{P1} (आपके {NL1:e} भावों का स्वामी) {S1} में {DEG1} पर है, जो सम राशि है, दूसरे आधे "
        "में: {P2} की होरा, इसलिए आपकी D2 कुंडली में {P3} {S2} में है।",
    ),
    (
        "Your Lagna is at {DEG} in {S}, an odd sign, in the first half: {P}'s hora, so your D2 "
        "Lagna is {S}.",
        "आपका लग्न {S1} में {DEG1} पर है, जो विषम राशि है, पहले आधे में: {P1} की होरा, इसलिए "
        "आपका D2 लग्न {S2} है।",
    ),
    (
        "Your Lagna is at {DEG} in {S}, an odd sign, in the second half: {P}'s hora, so your D2 "
        "Lagna is {S}.",
        "आपका लग्न {S1} में {DEG1} पर है, जो विषम राशि है, दूसरे आधे में: {P1} की होरा, इसलिए "
        "आपका D2 लग्न {S2} है।",
    ),
    (
        "Your Lagna is at {DEG} in {S}, an even sign, in the first half: {P}'s hora, so your D2 "
        "Lagna is {S}.",
        "आपका लग्न {S1} में {DEG1} पर है, जो सम राशि है, पहले आधे में: {P1} की होरा, इसलिए आपका "
        "D2 लग्न {S2} है।",
    ),
    (
        "Your Lagna is at {DEG} in {S}, an even sign, in the second half: {P}'s hora, so your D2 "
        "Lagna is {S}.",
        "आपका लग्न {S1} में {DEG1} पर है, जो सम राशि है, दूसरे आधे में: {P1} की होरा, इसलिए आपका "
        "D2 लग्न {S2} है।",
    ),
    (
        "{P} is at {DEG} in {S}, in the {N} part ({DEG} to {DEG}): the sign itself, {S}, so {P} "
        "is in {S} in your D{NUM}.",
        "{P1} {S1} में {DEG1} पर, {N1} भाग में है ({DEG2} से {DEG3}): वही राशि, {S2}, इसलिए आपकी "
        "D{NUM1} कुंडली में {P2} {S3} में है।",
    ),
    (
        "{P} (your {N} lord) is at {DEG} in {S}, in the {N} part ({DEG} to {DEG}): the sign "
        "itself, {S}, so {P} is in {S} in your D{NUM}.",
        "{P1} (आपके {N1:e} भाव का स्वामी) {S1} में {DEG1} पर, {N2} भाग में है ({DEG2} से "
        "{DEG3}): वही राशि, {S2}, इसलिए आपकी D{NUM1} कुंडली में {P2} {S3} में है।",
    ),
    (
        "{P} (your {N} lord) is at {DEG} in {S}, in the {N} part ({DEG} to {DEG}): the {N} sign "
        "from {S}, {S}, so {P} is in {S} in your D{NUM}.",
        "{P1} (आपके {N1:e} भाव का स्वामी) {S1} में {DEG1} पर, {N2} भाग में है ({DEG2} से "
        "{DEG3}): {S2} से {N3:i} राशि, {S3}, इसलिए आपकी D{NUM1} कुंडली में {P2} {S4} में है।",
    ),
    (
        "{P} (your {NL} lord) is at {DEG} in {S}, in the {N} part ({DEG} to {DEG}): the sign "
        "itself, {S}, so {P} is in {S} in your D{NUM}.",
        "{P1} (आपके {NL1:e} भावों का स्वामी) {S1} में {DEG1} पर, {N1} भाग में है ({DEG2} से "
        "{DEG3}): वही राशि, {S2}, इसलिए आपकी D{NUM1} कुंडली में {P2} {S3} में है।",
    ),
    (
        "{P} (your {NL} lord) is at {DEG} in {S}, in the {N} part ({DEG} to {DEG}): the {N} sign "
        "from {S}, {S}, so {P} is in {S} in your D{NUM}.",
        "{P1} (आपके {NL1:e} भावों का स्वामी) {S1} में {DEG1} पर, {N1} भाग में है ({DEG2} से "
        "{DEG3}): {S2} से {N2:i} राशि, {S3}, इसलिए आपकी D{NUM1} कुंडली में {P2} {S4} में है।",
    ),
    (
        "Your Lagna is at {DEG} in {S}, in the {N} part ({DEG} to {DEG}): the {N} sign from {S}, "
        "{S}, so your D{NUM} Lagna is {S}.",
        "आपका लग्न {S1} में {DEG1} पर, {N1} भाग में है ({DEG2} से {DEG3}): {S2} से {N2:i} राशि, "
        "{S3}, इसलिए आपका D{NUM1} लग्न {S4} है।",
    ),
    (
        "Your Lagna is at {DEG} in {S}, in the {N} part ({DEG} to {DEG}): the sign itself, {S}, "
        "so your D{NUM} Lagna is {S}.",
        "आपका लग्न {S1} में {DEG1} पर, {N1} भाग में है ({DEG2} से {DEG3}): वही राशि, {S2}, इसलिए "
        "आपका D{NUM1} लग्न {S3} है।",
    ),
    (
        "Your Lagna is at {DEG} in {S}, in the {N} part ({DEG} to {DEG}).",
        "आपका लग्न {S1} में {DEG1} पर, {N1} भाग में है ({DEG2} से {DEG3})।",
    ),
    (
        "{P} is in {S} in both your D1 and your D{NUM} (vargottama in the D{NUM}).",
        "{P1} आपकी D1 और D{NUM1} दोनों कुंडलियों में {S1} में है (D{NUM2} में वर्गोत्तम)।",
    ),
    (
        "Your Lagna is in {S} in both your D1 and your D{NUM} (vargottama in the D{NUM}).",
        "आपका लग्न आपकी D1 और D{NUM1} दोनों कुंडलियों में {S1} में है (D{NUM2} में वर्गोत्तम)।",
    ),
    (
        "Vargottama in the D{NUM} means here that the Lagna or a planet is in the same sign in "
        "the D1 and the D{NUM}.",
        "यहाँ D{NUM1} में वर्गोत्तम का अर्थ है कि लग्न या कोई ग्रह D1 और D{NUM2} में एक ही राशि में है।",
    ),
    (
        "Uttara Kalamrita, often cited for it, was not read for this pack.",
        "उत्तर कालामृत, जिसका इसके लिए अक्सर उल्लेख होता है, इस संग्रह के लिए नहीं पढ़ा गया।",
    ),
    (
        "{P} is in {S}, your {N} house, its debilitation sign.",
        "{P1} {S1} में, आपके {N1:e} भाव में है, जो इसकी नीच राशि है।",
    ),
    (
        "{P} is debilitated in {S} and exalted in {S}.",
        "{P1} {S1} में नीच का और {S2} में उच्च का होता है।",
    ),
    (
        "{S} is ruled by {P} and {S} by {P}.",
        "{S1} का स्वामी {P1} है और {S2} का {P2}।",
    ),
    (
        "{P}, lord of your {NL} houses, and {P}, lord of your {N} house, are together in {S}, "
        "your {N} house.",
        "आपके {NL1:e} भावों का स्वामी {P1} और आपके {N1:e} भाव का स्वामी {P2} एक साथ {S1} में, "
        "आपके {N2:e} भाव में हैं।",
    ),
    (
        "{P}, lord of your {N} house, and {P}, lord of your {NL} houses, are together in {S}, "
        "your {N} house.",
        "आपके {N1:e} भाव का स्वामी {P1} और आपके {NL1:e} भावों का स्वामी {P2} एक साथ {S1} में, "
        "आपके {N2:e} भाव में हैं।",
    ),
    (
        "{P}, lord of your {NL} houses, and {P}, lord of your {NL} houses, are together in {S}, "
        "your {N} house.",
        "आपके {NL1:e} भावों का स्वामी {P1} और आपके {NL2:e} भावों का स्वामी {P2} एक साथ {S1} में, "
        "आपके {N1:e} भाव में हैं।",
    ),
    (
        "A planet is in its debilitation sign, and the lord of that sign, or the lord of the "
        "planet's exaltation sign, is in a kendra (the {NL}) counted from the Lagna or from {P}.",
        "कोई ग्रह अपनी नीच राशि में है, और उस राशि का स्वामी, या उस ग्रह की उच्च राशि का स्वामी, "
        "लग्न से या {P1} से गिनने पर केंद्र ({NL1} भाव) में है।",
    ),
    (
        "Slokas {NUM}-{NUM} give further forms (the two lords in mutual kendras; an aspect by "
        "the sign's lord; the occupied sign's lord); JyotAI checks sloka {NUM} only.",
        "श्लोक {NUM1}-{NUM2} और रूप बताते हैं (दोनों स्वामी परस्पर केंद्र में; राशि के स्वामी की "
        "दृष्टि; जिस राशि में ग्रह है उसका स्वामी); JyotAI केवल श्लोक {NUM3} की जाँच करता है।",
    ),
    (
        "A footnote reads 'taducyanatha' as the planet exalted in that sign instead.",
        "एक पादटिप्पणी 'taducyanatha' को इसके बजाय उस राशि में उच्च होने वाला ग्रह पढ़ती है।",
    ),
    (
        "One of these two lords in a kendra from the Lagna or {P} is the condition the verse "
        "gives.",
        "इन दोनों स्वामियों में से किसी एक का लग्न या {P1} से केंद्र में होना, यही श्लोक की शर्त है।",
    ),
    (
        "{P} is in your {N} house, a kendra from the Lagna.",
        "{P1} आपके {N1:e} भाव में है, जो लग्न से केंद्र है।",
    ),
    (
        "{P}, the lord of {S} (the sign {P} is in), is in your {N} house, a kendra from the Lagna.",
        "{S1} का स्वामी {P1} (वह राशि जिसमें {P2} है) आपके {N1:e} भाव में है, जो लग्न से केंद्र है।",
    ),
    (
        "{P}, the lord of {S} (the sign {P} is in), is in your {N} house, a kendra from {P}.",
        "{S1} का स्वामी {P1} (वह राशि जिसमें {P2} है) आपके {N1:e} भाव में है, जो {P3} से केंद्र है।",
    ),
    (
        "Brihat Parashara Hora Shastra, the Hindi edition JyotAI uses (पराशरहोराशास्त्र, the "
        "project's PDF)",
        "बृहत् पाराशर होरा शास्त्र, वह हिंदी संस्करण जिसका JyotAI उपयोग करता है "
        "(पराशरहोराशास्त्र, परियोजना की PDF)",
    ),
    (
        "No verse naming this condition was found in the BPHS edition JyotAI uses or in "
        "Phaladeepika (chapters {NUM} and {NUM}); it is the condition commonly given, and on "
        "{D} Pandit Shastri approved it as JyotAI checks it.",
        "इस शर्त का नाम लेने वाला कोई श्लोक JyotAI द्वारा प्रयुक्त BPHS संस्करण में या फलदीपिका "
        "(अध्याय {NUM1} और {NUM2}) में नहीं मिला; यह आम तौर पर दी जाने वाली शर्त है, और {D1} "
        "को पंडित शास्त्री ने इसे वैसे ही स्वीकृत किया जैसे JyotAI इसे जाँचता है।",
    ),
    (
        "A lord of the {NL} house and a lord of the {NL} house, two different planets, are "
        "related: in the same sign, aspecting each other, or each in a sign the other rules.",
        "{NL1:e} भाव का एक स्वामी और {NL2:e} भाव का एक स्वामी, दो अलग ग्रह, आपस में संबंधित हैं: "
        "एक ही राशि में, एक-दूसरे पर दृष्टि डालते हुए, या दोनों एक-दूसरे की राशि में।",
    ),
    (
        "So a lord of the {NL} house and a lord of the {NL} house are related, the condition of "
        "a Dhana yoga as JyotAI checks it.",
        "इसलिए {NL1:e} भाव का एक स्वामी और {NL2:e} भाव का एक स्वामी आपस में संबंधित हैं, यही "
        "धनयोग की शर्त है जैसी JyotAI जाँचता है।",
    ),
    (
        "A lord of a kendra (the {NL} house) and a lord of a trikona (the {NL} house), two "
        "different planets, are related: in the same sign, aspecting each other, or each in a "
        "sign the other rules.",
        "किसी केंद्र ({NL1} भाव) का स्वामी और किसी त्रिकोण ({NL2} भाव) का स्वामी, दो अलग ग्रह, "
        "आपस में संबंधित हैं: एक ही राशि में, एक-दूसरे पर दृष्टि डालते हुए, या दोनों एक-दूसरे की "
        "राशि में।",
    ),
    (
        "So a lord of a kendra and a lord of a trikona are related, the condition of a Raja yoga.",
        "इसलिए किसी केंद्र का स्वामी और किसी त्रिकोण का स्वामी आपस में संबंधित हैं, यही राजयोग की शर्त है।",
    ),
    (
        "BPHS (the Hindi edition JyotAI uses), {Q} v.{NUM}, PDF p. {NUM}",
        "BPHS (JyotAI द्वारा प्रयुक्त हिंदी संस्करण), {Q1} श्लोक {NUM1}, PDF पृ. {NUM2}",
    ),
    (
        "The edition's Hindi glosses त्रिकोण as the {N} and {N} ({NUM}।{NUM}) and केन्द्र as the {NL}.",
        "संस्करण का हिंदी पाठ त्रिकोण को {N1} और {N2} ({NUM1}।{NUM2}) तथा केन्द्र को {NL1} बताता है।",
    ),
    (
        "the kinds of relation: the same chapter, v.{NUM}, PDF p. {NUM}",
        "संबंधों के प्रकार: वही अध्याय, श्लोक {NUM1}, PDF पृ. {NUM2}",
    ),
    (
        "JyotAI uses three of the four kinds: each in the other's sign (the {N}), aspecting each "
        "other (the {N}) and in one sign (the {N}); a one-way aspect (the {N}) is not used.",
        "JyotAI चार में से तीन प्रकारों का उपयोग करता है: एक-दूसरे की राशि में ({N1}), एक-दूसरे "
        "पर दृष्टि ({N2}) और एक ही राशि में ({N3}); एकतरफ़ा दृष्टि ({N4}) का उपयोग नहीं होता।",
    ),
    (
        "The Dhana yogas whose condition is met in your D1 chart, as calculated facts.",
        "वे धनयोग जिनकी शर्त आपकी D1 कुंडली में पूरी होती है, गणना से प्राप्त तथ्यों के रूप में।",
    ),
    (
        "They are shown beside a Wealth answer as part of your chart; the answer above does not "
        "use them.",
        "ये धन उत्तर के साथ आपकी कुंडली के हिस्से के रूप में दिखाए जाते हैं; ऊपर का उत्तर इनका उपयोग नहीं करता।",
    ),
    (
        "{P} is in {S}: the {N} house from the Lagna, the {N} from {P} and the {N} from {P}.",
        "{P1} {S1} में है: लग्न से {N1} भाव, {P2} से {N2} और {P3} से {N3}।",
    ),
    *(
        (f"Your D{n} ({name}) Lagna is {{S}}.", f"आपका D{n} ({hindi}) लग्न {{S1}} है।")
        for n, name, hindi in _VARGA_NAMES
    ),
    *(
        (
            "The {NL} houses are the ones the condition names, so this placement meets the "
            f"condition of {name} yoga.",
            f"शर्त में यही {{NL1}} भाव बताए गए हैं, इसलिए यह स्थिति {hindi} योग की शर्त पूरी करती है।",
        )
        for name, hindi in (("Harsha", "हर्ष"), ("Sarala", "सरल"), ("Vimala", "विमल"))
    ),
    (
        "Where each planet is moving on {D}, as calculated facts: its sign, the house that sign "
        "is counted from your Lagna and from your {P}, and the dates it entered the sign and "
        "leaves it.",
        "{D1} को हर ग्रह कहाँ गोचर कर रहा है, गणना से प्राप्त तथ्यों के रूप में: उसकी राशि, आपके "
        "लग्न और आपके {P1} से गिनने पर वह राशि कौन-सा भाव है, और उस राशि में प्रवेश करने तथा उसे "
        "छोड़ने की तिथियाँ।",
    ),
    (
        "It is retrograde (moving backward through the signs) on this date.",
        "इस तिथि को यह वक्री है (राशियों में पीछे की ओर चलता हुआ)।",
    ),
    (
        "{P} and {P} move slowly: {P} stays in a sign for about two and a half years and {P} for "
        "about a year, so they are shown first.",
        "{P1} और {P2} धीरे चलते हैं: {P3} एक राशि में लगभग ढाई वर्ष और {P4} लगभग एक वर्ष रहता "
        "है, इसलिए इन्हें पहले दिखाया जाता है।",
    ),
    (
        "JyotAI shows where the planets are moving as calculated facts.",
        "JyotAI दिखाता है कि ग्रह कहाँ गोचर कर रहे हैं, गणना से प्राप्त तथ्यों के रूप में।",
    ),
    (
        "It gives no verdict or advice on any transit, and the order of the planets says nothing "
        "about any of them.",
        "यह किसी गोचर पर कोई निर्णय या सलाह नहीं देता, और ग्रहों का क्रम उनमें से किसी के बारे में कुछ नहीं कहता।",
    ),
    (
        "What a transit is traditionally read to mean is with the expert reviewer, Pandit "
        "Shastri, and is not shown until he approves it.",
        "परंपरा में किसी गोचर का क्या अर्थ लिया जाता है, यह विशेषज्ञ समीक्षक पंडित शास्त्री के "
        "पास है, और उनकी स्वीकृति तक नहीं दिखाया जाता।",
    ),
    (
        "Positions are sidereal (Lahiri) from the Swiss Ephemeris, {P} and {P} being the true "
        "nodes; each sign change is found to the second.",
        "स्थितियाँ स्विस एफ़ेमेरिस से निरयण (लाहिरी) हैं, {P1} और {P2} वास्तविक (true) पात हैं; "
        "हर राशि-परिवर्तन सेकंड तक निकाला जाता है।",
    ),
    (
        "Prepared by JyotAI from the transits above with fixed texts, without AI; the calculated "
        "facts are the source of truth.",
        "JyotAI ने इसे ऊपर दिए गए गोचरों से पहले से लिखे पाठों के साथ, बिना AI के तैयार किया है; "
        "गणना से प्राप्त तथ्य ही प्रामाणिक हैं।",
    ),
    (
        "A planet moving backward (retrograde) leaves a sign into the one before it, so the sign "
        "it leaves for can be the one it came from.",
        "पीछे की ओर चलता (वक्री) ग्रह किसी राशि को छोड़कर उससे पहले वाली राशि में जाता है, इसलिए "
        "वह जिस राशि में जाता है, वह वही हो सकती है जहाँ से वह आया था।",
    ),
    (
        "{P} and {P} are always exactly opposite each other, so they change signs at the same "
        "moment; they usually move backward through the signs.",
        "{P1} और {P2} हमेशा एक-दूसरे के ठीक सामने रहते हैं, इसलिए वे एक ही क्षण राशि बदलते हैं; "
        "वे आम तौर पर राशियों में पीछे की ओर चलते हैं।",
    ),
    (
        "Dates are given in your birthplace's time zone ({TZ}); near midnight, the date elsewhere "
        "can differ by a day.",
        "तिथियाँ आपके जन्मस्थान के समय-क्षेत्र ({TZ1}) में दी गई हैं; आधी रात के आसपास, दूसरी जगह "
        "की तिथि एक दिन अलग हो सकती है।",
    ),
    (
        "Each date comes from the ephemeris: JyotAI finds the moment a planet crossed into its "
        "present sign and the moment it crosses out, to the second, and gives the date in {TZ}.",
        "हर तिथि एफ़ेमेरिस से आती है: JyotAI वह क्षण निकालता है जब ग्रह अपनी वर्तमान राशि में "
        "आया और वह क्षण जब वह उससे निकलता है, सेकंड तक, और तिथि {TZ1} में देता है।",
    ),
    (
        "Your Lagna is {S} and your {P} is in {S} in your birth chart.",
        "आपकी जन्म-कुंडली में आपका लग्न {S1} है और आपका {P1} {S2} में है।",
    ),
    (
        "A transiting planet's house is counted by whole signs from each of them: {S} is the {N} "
        "house from the Lagna, and {S} is the {N} sign from {P}.",
        "गोचर करते ग्रह का भाव इन दोनों से पूरी राशियों के अनुसार गिना जाता है: {S1} लग्न से "
        "{N1} भाव है, और {S2} {P1} से {N2:i} राशि है।",
    ),
    (
        "Every planet aspects the {N} sign from its own; {P} also the {N} and {N}, {P} the {N} "
        "and {N}, and {P} the {N} and {N}.",
        "हर ग्रह अपनी राशि से {N1:i} राशि पर दृष्टि डालता है; {P1} {N2:i} और {N3:i} पर भी, {P2} "
        "{N4:i} और {N5:i} पर, और {P3} {N6:i} और {N7:i} पर।",
    ),
    (
        "{P}, in your {N} house, aspects the {N} sign from its own, where {P} is, and {P}, in "
        "your {N} house, aspects the {N} sign from its own, where {P} is: aspecting each other "
        "is one of the relations the text names.",
        "आपके {N1:e} भाव में स्थित {P1} अपनी राशि से {N2:i} राशि पर दृष्टि डालता है, जहाँ {P2} "
        "है, और आपके {N3:e} भाव में स्थित {P3} अपनी राशि से {N4:i} राशि पर दृष्टि डालता है, जहाँ "
        "{P4} है: एक-दूसरे पर दृष्टि डालना ग्रंथ में बताए गए संबंधों में से एक है।",
    ),
    (
        "{P}, lord of your {N} house, and {P}, lord of your {N} house, aspect each other from "
        "your {N} and {N} houses.",
        "आपके {N1:e} भाव का स्वामी {P1} और आपके {N2:e} भाव का स्वामी {P2} आपके {N3:e} और {N4:e} "
        "भावों से एक-दूसरे पर दृष्टि डालते हैं।",
    ),
    (
        "Yogas whose condition is met in your D1 chart, as calculated facts: each shows the "
        "condition, how your chart meets it, and the planets and houses involved.",
        "वे योग जिनकी शर्त आपकी D1 कुंडली में पूरी होती है, गणना से प्राप्त तथ्यों के रूप में: "
        "हर योग अपनी शर्त, आपकी कुंडली उसे कैसे पूरा करती है, और संबंधित ग्रह और भाव दिखाता है।",
    ),
    (
        "the D1 {P}'s sign, degree and nakshatra of each chart",
        "हर कुंडली में D1 {P1} की राशि, अंश और नक्षत्र",
    ),
    (
        "whole sign",
        "पूरी राशि (whole sign)",
    ),
    (
        "Compares the varna groups of the two {P} signs.",
        "दोनों {P1} राशियों के वर्ण-समूहों की तुलना करता है।",
    ),
    (
        "Compares the vashya groups of the two {P} signs.",
        "दोनों {P1} राशियों के वश्य-समूहों की तुलना करता है।",
    ),
    (
        "Counts the nakshatras from each {P} to the other, both ways.",
        "हर {P1} से दूसरे तक नक्षत्र गिनता है, दोनों ओर से।",
    ),
    (
        "Compares the animal symbols (yoni) of the two {P} nakshatras.",
        "दोनों {P1} नक्षत्रों के पशु-प्रतीकों (योनि) की तुलना करता है।",
    ),
    (
        "Compares the natural relationship of the two {P}-sign lords.",
        "दोनों {P1}-राशियों के स्वामियों के नैसर्गिक संबंध की तुलना करता है।",
    ),
    (
        "Compares the gana groups of the two {P} nakshatras.",
        "दोनों {P1} नक्षत्रों के गण-समूहों की तुलना करता है।",
    ),
    (
        "Compares how far apart the two {P} signs are, counted both ways.",
        "दोनों {P1} राशियाँ एक-दूसरे से कितनी दूर हैं, दोनों ओर से गिनकर, इसकी तुलना करता है।",
    ),
    (
        "Compares the nadi groups of the two {P} nakshatras.",
        "दोनों {P1} नक्षत्रों के नाड़ी-समूहों की तुलना करता है।",
    ),
    (
        "Varna",
        "वर्ण",
    ),
    (
        "Vashya",
        "वश्य",
    ),
    (
        "Tara",
        "तारा",
    ),
    (
        "Yoni",
        "योनि",
    ),
    (
        "Graha Maitri",
        "ग्रह मैत्री",
    ),
    (
        "Gana",
        "गण",
    ),
    (
        "Bhakoot",
        "भकूट",
    ),
    (
        "Nadi",
        "नाड़ी",
    ),
    (
        "Traditional tables differ slightly between sources, so other software may show a point "
        "or so either way.",
        "पारंपरिक सारणियाँ स्रोतों में थोड़ी भिन्न होती हैं, इसलिए दूसरा सॉफ़्टवेयर किसी भी ओर "
        "एक-आध अंक का अंतर दिखा सकता है।",
    ),
    (
        "These are calculated points from the traditional tables.",
        "ये पारंपरिक सारणियों से गणना किए गए अंक हैं।",
    ),
    (
        "JyotAI gives no verdict on a match and no advice about marriage.",
        "JyotAI किसी मिलान पर कोई निर्णय नहीं देता और विवाह के बारे में कोई सलाह नहीं देता।",
    ),
    (
        "Each number is the table's, as published; JyotAI applies none of the exceptions some "
        "texts give for single kootas.",
        "हर अंक प्रकाशित सारणी का है; कुछ ग्रंथ अलग-अलग कूटों के लिए जो अपवाद बताते हैं, JyotAI "
        "उनमें से कोई लागू नहीं करता।",
    ),
    (
        "{P} placement, as calculated facts: {P}'s house counted from the Lagna, {P} and {P} in "
        "each chart.",
        "{P1} की स्थिति, गणना से प्राप्त तथ्यों के रूप में: हर कुंडली में लग्न, {P3} और {P4} से "
        "गिना गया {P2} का भाव।",
    ),
    (
        "What each koota and the total are traditionally read to mean is with the expert "
        "reviewer, Pandit Shastri, and is not shown until he approves it.",
        "परंपरा में हर कूट और कुल अंकों का क्या अर्थ लिया जाता है, यह विशेषज्ञ समीक्षक पंडित "
        "शास्त्री के पास है, और उनकी स्वीकृति तक नहीं दिखाया जाता।",
    ),
    (
        "Yoni matching chart (aaps.space)",
        "योनि मिलान सारणी (aaps.space)",
    ),
    (
        "Equal to the Saravali grid in {NUM} of {NUM} cells; symmetric.",
        "{NUM2} में से {NUM1} खानों में सारावली की सारणी के बराबर; सममित।",
    ),
    (
        "Bhakoota Analysis (OnlineJyotish)",
        "भकूट विश्लेषण (OnlineJyotish)",
    ),
    (
        "Maximum {NUM}; the page prints no scoring table.",
        "अधिकतम {NUM1}; पृष्ठ पर अंकों की कोई सारणी नहीं छपी है।",
    ),
    (
        "{NAK}",
        "{NAK1}",
    ),
    (
        "{S}: {PL}",
        "{S1}: {PL1}",
    ),
    (
        "So {PL} are in your {N} house from the Lagna and the {N} sign from your {P}.",
        "इसलिए {PL1} लग्न से आपके {N1:e} भाव में और आपके {P1} से {N2:i} राशि में हैं।",
    ),
    (
        "{K} Koota Analysis (OnlineJyotish)",
        "{K1} कूट विश्लेषण (OnlineJyotish)",
    ),
    (
        "Nakshatra ganas and the bride-by-groom grid, as printed.",
        "नक्षत्रों के गण और वधू-वर सारणी, जैसी छपी है।",
    ),
    (
        "The {NUM}-by-{NUM} bride-by-groom grid, as printed.",
        "{NUM1}×{NUM2} की वधू-वर सारणी, जैसी छपी है।",
    ),
    (
        "Nakshatra nadis; the same nadi {NUM}, different nadis {NUM}.",
        "नक्षत्रों की नाड़ियाँ; एक ही नाड़ी {NUM1}, अलग नाड़ियाँ {NUM2}।",
    ),
    (
        "Count both ways, divide by {NUM}; a remainder of {NUM}, {NUM} or {NUM} scores nothing.",
        "दोनों ओर से गिनें, {NUM1} से भाग दें; शेष {NUM2}, {NUM3} या {NUM4} होने पर कोई अंक नहीं।",
    ),
    (
        "The page's {NUM}-by-{NUM} grid gives {NUM}, {NUM} or {NUM}; JyotAI counts inclusively "
        "(a {P}'s own nakshatra is {NUM}), as the second source states.",
        "पृष्ठ की {NUM1}×{NUM2} सारणी {NUM3}, {NUM4} या {NUM5} देती है; JyotAI समावेशी गिनती "
        "करता है ({P1} का अपना नक्षत्र {NUM6} है), जैसा दूसरा स्रोत कहता है।",
    ),
    (
        "{P}-sign varnas and the bride-by-groom grid, as printed.",
        "{P1}-राशि के वर्ण और वधू-वर सारणी, जैसी छपी है।",
    ),
    (
        "Groups and the bride-by-groom grid as printed.",
        "समूह और वधू-वर सारणी, जैसी छपी है।",
    ),
    (
        "The page splits {S} and {S} by halves without a degree; JyotAI splits each at {NUM} "
        "degrees.",
        "पृष्ठ {S1} और {S2} को बिना अंश बताए आधे-आधे में बाँटता है; JyotAI हर एक को {NUM1} अंश पर बाँटता है।",
    ),
    (
        "Nakshatra animals, the {NUM}/{NUM}/{NUM}/{NUM}/{NUM} levels and the seven pairs scored "
        "{NUM}.",
        "नक्षत्रों के पशु, {NUM1}/{NUM2}/{NUM3}/{NUM4}/{NUM5} स्तर और {NUM6} अंक वाले सात जोड़े।",
    ),
    (
        "The page prints no full {NUM}-by-{NUM} grid.",
        "पृष्ठ पर पूरी {NUM1}×{NUM2} सारणी नहीं छपी है।",
    ),
    (
        "{K} Koota (Saravali, the Maitreya software's tables)",
        "{K1} कूट (सारावली, मैत्रेय सॉफ़्टवेयर की सारणियाँ)",
    ),
    (
        "Same rule as the first source: {NUM} points for each direction whose remainder is not "
        "{NUM}, {NUM} or {NUM}.",
        "पहले स्रोत वाला ही नियम: जिस दिशा में शेष {NUM2}, {NUM3} या {NUM4} नहीं है, उसके लिए {NUM1} अंक।",
    ),
    (
        "The same bride-by-groom grid as the first source.",
        "पहले स्रोत वाली ही वधू-वर सारणी।",
    ),
    (
        "{NUM} points for the {NUM}/{NUM}, {NUM}/{NUM} and {NUM}/{NUM} positions, else {NUM}.",
        "{NUM2}/{NUM3}, {NUM4}/{NUM5} और {NUM6}/{NUM7} स्थितियों के लिए {NUM1} अंक, अन्यथा {NUM8}।",
    ),
    (
        "The full {NUM}-by-{NUM} grid.",
        "पूरी {NUM1}×{NUM2} सारणी।",
    ),
    (
        "Two cells differ from their mirror (Horse and Deer: {NUM} and {NUM}; Buffalo and Lion: "
        "{NUM} and {NUM}); JyotAI uses the symmetric reading another published grid prints "
        "(aaps.space), {NUM} and {NUM}.",
        "दो खाने अपने दर्पण-खाने से भिन्न हैं (अश्व और मृग: {NUM1} और {NUM2}; महिष और सिंह: "
        "{NUM3} और {NUM4}); JyotAI वह सममित पाठ लेता है जो एक अन्य प्रकाशित सारणी (aaps.space) "
        "छापती है, {NUM5} और {NUM6}।",
    ),
    (
        "Prepared by JyotAI from the match above with fixed texts, without AI; the table is the "
        "source of truth.",
        "JyotAI ने इसे ऊपर दिए गए मिलान से पहले से लिखे पाठों के साथ, बिना AI के तैयार किया है; "
        "सारणी ही प्रामाणिक है।",
    ),
    (
        "Every koota below is read from these two Moons.",
        "नीचे का हर कूट इन्हीं दो चंद्रमाओं से पढ़ा जाता है।",
    ),
    (
        "Varna: each {P} sign belongs to one of four varna groups, in the table's order Brahmin, "
        "Kshatriya, Vaishya, Shudra.",
        "वर्ण: हर {P1} राशि चार वर्ण-समूहों में से एक में आती है, सारणी के क्रम में ब्राह्मण, क्षत्रिय, वैश्य, शूद्र।",
    ),
    (
        "The table gives {NUM} when the groom's-side group is the same as the bride's-side group "
        "or comes before it in that order, and {NUM} otherwise: here {NUM} of {NUM}.",
        "जब वर-पक्ष का समूह वधू-पक्ष के समूह जैसा हो या उस क्रम में उससे पहले आए, तो सारणी "
        "{NUM1} देती है, अन्यथा {NUM2}: यहाँ {NUM4} में से {NUM3}।",
    ),
    (
        "Vashya: each {P} sign falls in one of five vashya groups; {S} and {S} are divided at "
        "{NUM} degrees.",
        "वश्य: हर {P1} राशि पाँच वश्य-समूहों में से एक में आती है; {S1} और {S2} को {NUM1} अंश पर बाँटा जाता है।",
    ),
    (
        "The table's cell for these two groups gives {NUM} of {NUM}.",
        "इन दो समूहों के लिए सारणी का खाना {NUM2} में से {NUM1} देता है।",
    ),
    (
        "Each count whose remainder is not {NUM}, {NUM} or {NUM} adds {NUM}: here {NUM} of {NUM}.",
        "जिस गिनती का शेष {NUM1}, {NUM2} या {NUM3} नहीं है, वह {NUM4} जोड़ती है: यहाँ {NUM6} में से {NUM5}।",
    ),
    (
        "Yoni: each nakshatra has an animal symbol.",
        "योनि: हर नक्षत्र का एक पशु-प्रतीक है।",
    ),
    (
        "The table's cell for these two animals gives {NUM} of {NUM}.",
        "इन दो पशुओं के लिए सारणी का खाना {NUM2} में से {NUM1} देता है।",
    ),
    (
        "Graha Maitri: {S}, the bride's-side {P} sign, is ruled by {P}, and {S}, the "
        "groom's-side {P} sign, by {P}.",
        "ग्रह मैत्री: वधू-पक्ष की {P1} राशि {S1} का स्वामी {P2} है, और वर-पक्ष की {P3} राशि {S2} "
        "का स्वामी {P4}।",
    ),
    (
        "The table's cell for these two planets, built from their natural relationships, gives "
        "{NUM} of {NUM}.",
        "इन दो ग्रहों के लिए सारणी का खाना, जो उनके नैसर्गिक संबंधों से बना है, {NUM2} में से {NUM1} देता है।",
    ),
    (
        "Gana: each nakshatra belongs to one of three ganas, Deva, Manushya or Rakshasa.",
        "गण: हर नक्षत्र तीन गणों में से एक में आता है, देव, मनुष्य या राक्षस।",
    ),
    (
        "Bhakoot: counted from {S}, the bride's-side {P} sign, {S} is the {N} sign; counted from "
        "{S}, {S} is the {N}.",
        "भकूट: वधू-पक्ष की {P1} राशि {S1} से गिनने पर {S2} {N1:i} राशि है; {S3} से गिनने पर {S4} {N2:i} है।",
    ),
    (
        "The table gives {NUM} when the two counts are {NUM} and {NUM}, {NUM} and {NUM}, or "
        "{NUM} and {NUM}, and {NUM} otherwise: here {NUM} of {NUM}.",
        "जब दोनों गिनतियाँ {NUM2} और {NUM3}, {NUM4} और {NUM5}, या {NUM6} और {NUM7} हों, तो सारणी "
        "{NUM1} देती है, अन्यथा {NUM8}: यहाँ {NUM10} में से {NUM9}।",
    ),
    (
        "Nadi: each nakshatra belongs to one of three nadis, Adi, Madhya or Antya.",
        "नाड़ी: हर नक्षत्र तीन नाड़ियों में से एक में आता है, आदि, मध्य या अंत्य।",
    ),
    (
        "The table gives {NUM} when the two nadis are not the same and {NUM} when they are: here "
        "{NUM} of {NUM}.",
        "जब दोनों नाड़ियाँ एक नहीं हैं तो सारणी {NUM1} देती है और जब एक हैं तो {NUM2}: यहाँ "
        "{NUM4} में से {NUM3}।",
    ),
    (
        "Adding the eight kootas gives {NUM} of {NUM}.",
        "आठों कूटों को जोड़ने पर {NUM2} में से {NUM1} अंक आते हैं।",
    ),
    (
        "{P} is counted three ways, by whole signs, the starting sign being the {N}: from the "
        "Lagna, from {P} and from {P}.",
        "{P1} की गिनती तीन तरह से होती है, पूरी राशियों के अनुसार, शुरुआती राशि को {N1:i} मानकर: "
        "लग्न से, {P2} से और {P3} से।",
    ),
    (
        "In your chart, {P} is in {S}: the {N} house from the Lagna, the {N} from {P} and the "
        "{N} from {P}.",
        "आपकी कुंडली में {P1} {S1} में है: लग्न से {N1} भाव, {P2} से {N2} और {P3} से {N3}।",
    ),
    (
        "In the other chart, {P} is in {S}: the {N} house from the Lagna, the {N} from {P} and "
        "the {N} from {P}.",
        "दूसरी कुंडली में {P1} {S1} में है: लग्न से {N1} भाव, {P2} से {N2} और {P3} से {N3}।",
    ),
    (
        "These are calculated positions only.",
        "ये केवल गणना की गई स्थितियाँ हैं।",
    ),
    (
        "{P} is in its own sign or its exaltation sign, and in a kendra from the Lagna (the {NL} "
        "house).",
        "{P1} अपनी स्वराशि या उच्च राशि में है, और लग्न से केंद्र ({NL1} भाव) में है।",
    ),
    (
        "{P} rules {S} and {S} and is exalted in {S}.",
        "{P1} {S1} और {S2} का स्वामी है और {S3} में उच्च का होता है।",
    ),
    (
        "{P} rules {S} and is exalted in {S}.",
        "{P1} {S1} का स्वामी है और {S2} में उच्च का होता है।",
    ),
    (
        "Lagna (ascendant): The Lagna, or ascendant, is the sign rising on the eastern horizon "
        "at the moment and place of birth.",
        "लग्न: लग्न वह राशि है जो जन्म के क्षण और स्थान पर पूर्वी क्षितिज पर उदित हो रही होती है।",
    ),
    (
        "It is why the birth time and place matter: they decide which sign was rising.",
        "इसीलिए जन्म का समय और स्थान महत्वपूर्ण हैं: इन्हीं से तय होता है कि कौन-सी राशि उदित हो रही थी।",
    ),
    (
        "{P} and {P} are both in {S}, your {N} house.",
        "{P1} और {P2} दोनों {S1} में, आपके {N1:e} भाव में हैं।",
    ),
    (
        "{P} and {P} are both in {S}, and being in one sign is the condition JyotAI checks for "
        "Budhaditya yoga.",
        "{P1} और {P2} दोनों {S1} में हैं, और एक ही राशि में होना वह शर्त है जिसकी JyotAI "
        "बुधादित्य योग के लिए जाँच करता है।",
    ),
    (
        "{P} stays close to {P} in the sky, so the two share a sign in many charts.",
        "{P1} आकाश में {P2} के पास रहता है, इसलिए बहुत-सी कुंडलियों में दोनों एक ही राशि में होते हैं।",
    ),
    (
        "Your Lagna is {S} and your {P} is in {S} too, in your birth chart.",
        "आपकी जन्म-कुंडली में आपका लग्न {S1} है और आपका {P1} भी {S2} में है।",
    ),
    (
        "A transiting planet's house is counted by whole signs from that sign, {S} being the "
        "{N}, so its house from the Lagna and its sign from {P} are the same number.",
        "गोचर करते ग्रह का भाव उसी राशि से पूरी राशियों के अनुसार गिना जाता है, {S1} पहली राशि "
        "है, इसलिए लग्न से उसका भाव और {P1} से उसकी राशि एक ही संख्या है।",
    ),
    (
        "The traditional tables compare two Moons, one read on the bride's side and one on the "
        "groom's side; your chart is read on the bride's side.",
        "पारंपरिक सारणियाँ दो चंद्रमाओं की तुलना करती हैं, एक को वधू-पक्ष में और एक को वर-पक्ष "
        "में पढ़कर; आपकी कुंडली वधू-पक्ष में पढ़ी जाती है।",
    ),
    (
        "The traditional tables compare two Moons, one read on the bride's side and one on the "
        "groom's side; your chart is read on the groom's side.",
        "पारंपरिक सारणियाँ दो चंद्रमाओं की तुलना करती हैं, एक को वधू-पक्ष में और एक को वर-पक्ष "
        "में पढ़कर; आपकी कुंडली वर-पक्ष में पढ़ी जाती है।",
    ),
    (
        "{P} is in the {N} sign counted from {P}'s sign, a kendra from {P}.",
        "{P1} {P2} की राशि से गिनने पर {N1:i} राशि में है, जो {P3} से केंद्र है।",
    ),
    (
        "{P} is in {S}, its own sign, in your {N} house, a kendra from the Lagna.",
        "{P1} {S1} में, अपनी स्वराशि में, आपके {N1:e} भाव में है, जो लग्न से केंद्र है।",
    ),
    (
        "{P} is in {S}, its exaltation sign, in your {N} house, a kendra from the Lagna.",
        "{P1} {S1} में, अपनी उच्च राशि में, आपके {N1:e} भाव में है, जो लग्न से केंद्र है।",
    ),
    (
        "Brihat Parashara Hora Sastra, English text with R. Santhanam's chapter numbering "
        "(archive.org item ParasharaHoraSastra)",
        "बृहत् पाराशर होरा शास्त्र, अंग्रेज़ी पाठ, आर. संथानम की अध्याय-क्रमांकन के साथ "
        "(archive.org आइटम ParasharaHoraSastra)",
    ),
    (
        "Ch. {NUM} (Yoga Karakas), verses {NUM}-{NUM}",
        "अध्याय {NUM1} (योगकारक), श्लोक {NUM2}-{NUM3}",
    ),
    (
        "Ch. {NUM} (Characteristic Features of Panchmahapurushas), verses {NUM}-{NUM}",
        "अध्याय {NUM1} (पंच महापुरुषों के लक्षण), श्लोक {NUM2}-{NUM3}",
    ),
    (
        "BPHS Ch. {NUM} vv. {NUM}-{NUM} (Santhanam numbering)",
        "BPHS अध्याय {NUM1} श्लोक {NUM2}-{NUM3} (संथानम क्रमांकन)",
    ),
    (
        "No chapter on these yogas was found in the Hindi edition JyotAI uses.",
        "JyotAI द्वारा प्रयुक्त हिंदी संस्करण में इन योगों पर कोई अध्याय नहीं मिला।",
    ),
    (
        "Phaladeepika {NUM} also counts them from {P}; JyotAI counts from the Lagna only, as "
        "BPHS does.",
        "फलदीपिका {NUM1} इन्हें {P1} से भी गिनती है; JyotAI केवल लग्न से गिनता है, जैसा BPHS करता है।",
    ),
    (
        "It is in {S}, its own sign, which is your {N} house; the {NL} houses are the kendras "
        "from the Lagna.",
        "यह {S1} में, अपनी स्वराशि में है, जो आपका {N1} भाव है; {NL1} भाव लग्न से केंद्र हैं।",
    ),
    (
        "It is in {S}, its exaltation sign, which is your {N} house; the {NL} houses are the "
        "kendras from the Lagna.",
        "यह {S1} में, अपनी उच्च राशि में है, जो आपका {N1} भाव है; {NL1} भाव लग्न से केंद्र हैं।",
    ),
    (
        "{P}, the lord of {S} ({P}'s exaltation sign), is in the {N} sign counted from {P}'s "
        "sign, a kendra from {P}.",
        "{S1} ({P2} की उच्च राशि) का स्वामी {P1} {P3} की राशि से गिनने पर {N1:i} राशि में है, जो "
        "{P4} से केंद्र है।",
    ),
    (
        "{P}, the lord of {S} ({P}'s exaltation sign), is in your {N} house, a kendra from the "
        "Lagna.",
        "{S1} ({P2} की उच्च राशि) का स्वामी {P1} आपके {N1:e} भाव में है, जो लग्न से केंद्र है।",
    ),
    (
        "Four divisional charts besides the D9 and D10, each calculated from your D1: the D2 "
        "(Hora), the D4 (Chaturthamsha), the D7 (Saptamsha) and the D24 (Chaturvimshamsha).",
        "D9 और D10 के अलावा चार वर्ग कुंडलियाँ, हर एक आपकी D1 से गणना की गई: D2 (होरा), D4 "
        "(चतुर्थांश), D7 (सप्तांश) और D24 (चतुर्विंशांश)।",
    ),
    (
        "Each shows the sign your Lagna and each planet fall in, and the verse it is calculated "
        "by.",
        "हर एक दिखाती है कि आपका लग्न और हर ग्रह किस राशि में पड़ता है, और किस श्लोक से इसकी गणना होती है।",
    ),
    (
        "These are calculated positions: JyotAI gives no verdict on a divisional chart and reads "
        "no meaning into it.",
        "ये गणना की गई स्थितियाँ हैं: JyotAI किसी वर्ग कुंडली पर कोई निर्णय नहीं देता और उसमें "
        "कोई अर्थ नहीं पढ़ता।",
    ),
    (
        "What each divisional chart is read to mean awaits Pandit Shastri's review, so no "
        "reading is shown.",
        "हर वर्ग कुंडली का क्या अर्थ लिया जाता है, यह पंडित शास्त्री की समीक्षा की प्रतीक्षा में "
        "है, इसलिए कोई अर्थ नहीं दिखाया जाता।",
    ),
    (
        "The D7 is shown as positions only: JyotAI does not read from it a child's sex, a count "
        "of children or whether children are to come.",
        "D7 केवल स्थितियों के रूप में दिखाई जाती है: JyotAI इससे न बच्चे का लिंग पढ़ता है, न "
        "संतान की संख्या, न यह कि संतान आएगी या नहीं।",
        ("fear_sweep",),
    ),
    (
        "Beside an answer, the D2 goes with Wealth, the D4 with Property, the D7 with Children "
        "and the D24 with Education.",
        "किसी उत्तर के साथ, D2 धन के साथ, D4 संपत्ति के साथ, D7 संतान के साथ और D24 शिक्षा के "
        "साथ दिखाई जाती है।",
    ),
    (
        "A divisional chart's houses are counted from its own Lagna, one whole sign per house.",
        "किसी वर्ग कुंडली के भाव उसके अपने लग्न से गिने जाते हैं, हर भाव एक पूरी राशि।",
    ),
    (
        "{Q}, verses {NUM}-{NUM}; PDF p. {NUM} (printed p. {NUM}); the table on PDF p. {NUM} "
        "(printed p. {NUM})",
        "{Q1}, श्लोक {NUM1}-{NUM2}; PDF पृ. {NUM3} (मुद्रित पृ. {NUM4}); सारणी PDF पृ. {NUM5} "
        "(मुद्रित पृ. {NUM6}) पर",
    ),
    (
        "{Q}, verse {NUM}; PDF pp. {NUM}-{NUM} (printed pp. {NUM}-{NUM}); the table on PDF p. "
        "{NUM} (printed p. {NUM})",
        "{Q1}, श्लोक {NUM1}; PDF पृ. {NUM2}-{NUM3} (मुद्रित पृ. {NUM4}-{NUM5}); सारणी PDF पृ. "
        "{NUM6} (मुद्रित पृ. {NUM7}) पर",
    ),
    (
        "{Q}, verse {NUM}; PDF p. {NUM} (printed p. {NUM}); the table on PDF p. {NUM} (printed "
        "p. {NUM})",
        "{Q1}, श्लोक {NUM1}; PDF पृ. {NUM2} (मुद्रित पृ. {NUM3}); सारणी PDF पृ. {NUM4} (मुद्रित "
        "पृ. {NUM5}) पर",
    ),
    (
        "{Q}, verses {NUM}-{NUM}; PDF pp. {NUM}-{NUM} (printed pp. {NUM}-{NUM}); the table on "
        "PDF pp. {NUM}-{NUM} (printed pp. {NUM}-{NUM})",
        "{Q1}, श्लोक {NUM1}-{NUM2}; PDF पृ. {NUM3}-{NUM4} (मुद्रित पृ. {NUM5}-{NUM6}); सारणी PDF "
        "पृ. {NUM7}-{NUM8} (मुद्रित पृ. {NUM9}-{NUM10}) पर",
    ),
    (
        "BPHS (the Hindi edition JyotAI uses), {Q} vv. {NUM}-{NUM}, PDF p. {NUM}",
        "BPHS (JyotAI द्वारा प्रयुक्त हिंदी संस्करण), {Q1} श्लोक {NUM1}-{NUM2}, PDF पृ. {NUM3}",
    ),
    (
        "BPHS (the Hindi edition JyotAI uses), {Q} v.{NUM}, PDF pp. {NUM}-{NUM}",
        "BPHS (JyotAI द्वारा प्रयुक्त हिंदी संस्करण), {Q1} श्लोक {NUM1}, PDF पृ. {NUM2}-{NUM3}",
    ),
    (
        "BPHS (the Hindi edition JyotAI uses), {Q} vv. {NUM}-{NUM}, PDF pp. {NUM}-{NUM}",
        "BPHS (JyotAI द्वारा प्रयुक्त हिंदी संस्करण), {Q1} श्लोक {NUM1}-{NUM2}, PDF पृ. {NUM3}-{NUM4}",
    ),
    (
        "The verse names the lords of the halves ({P} and {P}); the D2 chart draws {P}'s hora as "
        "{S} and {P}'s as {S}, the signs they rule (a drawing convention).",
        "श्लोक दोनों आधों के स्वामियों ({P1} और {P2}) का नाम लेता है; D2 कुंडली {P3} की होरा को "
        "{S1} और {P4} की होरा को {S2} के रूप में दिखाती है, वे राशियाँ जिनके वे स्वामी हैं "
        "(चित्रण की एक परंपरा)।",
    ),
    (
        "v.{NUM}'s last line (two rounds of the signs from {S}) is read by some as a different, "
        "cyclical hora; JyotAI does not use it, and on {D} Pandit Shastri approved the method as "
        "implemented.",
        "श्लोक {NUM1} की अंतिम पंक्ति ({S1} से राशियों के दो चक्कर) को कुछ लोग एक अलग, चक्रीय "
        "होरा के रूप में पढ़ते हैं; JyotAI उसका प्रयोग नहीं करता, और {D1} को पंडित शास्त्री ने यह "
        "विधि, जैसी लागू है वैसी ही, स्वीकृत की।",
    ),
    (
        "The edition's printed table has two cells that differ from the verse ({S}'s {N} part, "
        "{S}'s {N} part), and its worked example gives the {N} part where the verse's division "
        "gives the {N}; JyotAI follows the verse (the review pack, Part {NUM}).",
        "संस्करण की छपी सारणी के दो खाने श्लोक से भिन्न हैं ({S1} का {N1} भाग, {S2} का {N2} "
        "भाग), और उसका उदाहरण {N3} भाग देता है जहाँ श्लोक का विभाजन {N4} देता है; JyotAI श्लोक "
        "का पालन करता है (समीक्षा संग्रह, भाग {NUM1})।",
    ),
    (
        "The edition's Hindi applies विलोमेन (in reverse) to the order of the deities (from "
        "Bhima backwards), and its table counts the signs forward from {S}; a reading that "
        "counts the signs backwards in an even sign is a variant; JyotAI does not use it, and "
        "on {D} Pandit Shastri approved the method as implemented.",
        "संस्करण का हिंदी पाठ विलोमेन (उलटे क्रम में) को देवताओं के क्रम पर लागू करता है (भीम से "
        "पीछे की ओर), और उसकी सारणी राशियों को {S1} से आगे गिनती है; सम राशि में राशियों को पीछे "
        "की ओर गिनने वाला पाठ एक पाठांतर है; JyotAI उसका प्रयोग नहीं करता, और {D1} को पंडित "
        "शास्त्री ने यह विधि, जैसी लागू है वैसी ही, स्वीकृत की।",
    ),
    (
        "{P} is not your {N} lord and is not in the same sign as {P}.",
        "{P1} आपके {N1:e} भाव का स्वामी नहीं है और {P2} वाली राशि में नहीं है।",
    ),
    (
        "{P} is in a kendra from {P}: the {NL} sign counted from {P}'s sign.",
        "{P1} {P2} से केंद्र में है: {P3} की राशि से गिनने पर {NL1:i} राशि।",
    ),
    (
        "JyotAI checks both clauses: {P} in a kendra from {P}, or (since NEXT-TRANSITS-{NUM}) "
        "{P} aspected by {P}, {P} and {P}, none of them debilitated or combust, all three as the "
        "edition's Hindi reads it (शुक्र, गुरु और बुध से).",
        "JyotAI दोनों शर्तों की जाँच करता है: {P1} का {P2} से केंद्र में होना, या "
        "(NEXT-TRANSITS-{NUM1} से) {P3} पर {P4}, {P5} और {P6} की दृष्टि, इनमें से कोई नीच या "
        "अस्त न हो, तीनों, जैसा संस्करण का हिंदी पाठ पढ़ता है (शुक्र, गुरु और बुध से)।",
    ),
    (
        "Combustion: the Surya Siddhanta's orbs (see that source).",
        "अस्त होना: सूर्य सिद्धांत की अंश-सीमाएँ (वह स्रोत देखें)।",
    ),
    (
        "The 'and the like' (आदि) of the Hindi is not checked further.",
        "हिंदी पाठ के 'आदि' की आगे जाँच नहीं की जाती।",
    ),
    (
        "Counting signs from {P}'s sign, {S}, as the {N}, {P}'s sign, {S}, is the {N}.",
        "{P1} की राशि, {S1}, को {N1:i} मानकर राशियाँ गिनने पर {P2} की राशि, {S2}, {N2:i} है।",
    ),
    (
        "The {NL} signs from {P} are its kendras, so {P} is in a kendra from {P}, the condition "
        "of Gajakesari yoga.",
        "{P1} से {NL1:i} राशियाँ उसके केंद्र हैं, इसलिए {P2} {P3} से केंद्र में है, यही गजकेसरी योग की शर्त है।",
    ),
    (
        "Its own or exaltation sign in a kendra is the condition of {YL}.",
        "केंद्र में अपनी स्वराशि या उच्च राशि होना {YL1} की शर्त है।",
    ),
    (
        "As of {D}, {P} is moving through {S}: your {N} house from the Lagna and the {N} sign "
        "from your {P}, from {D} to {D}.",
        "{D1} की स्थिति में {P1} {S1} में गोचर कर रहा है: लग्न से आपका {N1} भाव और आपके {P2} से "
        "{N2:i} राशि, {D2} से {D3} तक।",
    ),
    (
        "As of {D}, {P} is moving through the {N} sign from your {P} ({S}), from {D} to {D}.",
        "{D1} की स्थिति में {P1} आपके {P2} से {N1:i} राशि ({S1}) में गोचर कर रहा है, {D2} से {D3} तक।",
    ),
    (
        'Tradition names {P}\'s passage through the {N}, {N} and {N} signs from {P} "Sade Sati", '
        'and through the {N} or the {N} "Dhaiya"; JyotAI shows it as a calculated fact, with no '
        'verdict, in "Transits now" on your chart page.',
        'परंपरा में {P1} के {P2} से {N1:i}, {N2:i} और {N3:i} राशियों से गुज़रने को "साढ़ेसाती" '
        'कहा जाता है, और {N4:i} या {N5:i} से गुज़रने को "ढैया"; JyotAI इसे गणना से प्राप्त तथ्य '
        'के रूप में, बिना किसी निर्णय के, आपके कुंडली पृष्ठ पर "अभी के गोचर" में दिखाता है।',
    ),
    (
        "JyotAI gives no verdict on any planet or transit for you.",
        "JyotAI आपके लिए किसी ग्रह या गोचर पर कोई निर्णय नहीं देता।",
    ),
    (
        '"Transits now" on your chart page shows every planet\'s transit as calculated facts.',
        'आपके कुंडली पृष्ठ पर "अभी के गोचर" हर ग्रह का गोचर गणना से प्राप्त तथ्यों के रूप में दिखाता है।',
    ),
    (
        "{P}, the lord of {S} ({P}'s exaltation sign), is in your {N} house, a kendra from the "
        "Lagna and in the {N} sign counted from {P}'s sign, a kendra from {P}.",
        "{S1} ({P2} की उच्च राशि) का स्वामी {P1} आपके {N1:e} भाव में है, जो लग्न से केंद्र है, "
        "और {P3} की राशि से गिनने पर {N2:i} राशि में है, जो {P4} से केंद्र है।",
    ),
    (
        "{P}, in {S}, your {N} house, is in the {N} sign counted from {P}'s sign, {S}, your {N} "
        "house.",
        "{S1} में, आपके {N1:e} भाव में स्थित {P1}, {P2} की राशि, {S2}, आपके {N3:e} भाव, से गिनने "
        "पर {N2:i} राशि में है।",
    ),
    (
        "{P} is in {S}, a sign {P} rules, and {P} is in {S}, a sign {P} rules: being each in the "
        "other's sign is one of the relations the text names.",
        "{P1} {S1} में है, जिसका स्वामी {P2} है, और {P3} {S2} में है, जिसका स्वामी {P4} है: "
        "एक-दूसरे की राशि में होना ग्रंथ में बताए गए संबंधों में से एक है।",
    ),
    (
        "Every step this condition needs for Dhana yoga ({PL}) is already given above.",
        "धनयोग ({PL1}) के लिए इस शर्त का हर चरण ऊपर पहले ही दिया गया है।",
    ),
    (
        "Every step this condition needs for Raja yoga ({PL}) is already given above.",
        "राजयोग ({PL1}) के लिए इस शर्त का हर चरण ऊपर पहले ही दिया गया है।",
    ),
    (
        "Every step this condition needs for {YL} ({PL}) is already given above.",
        "{YL1} ({PL1}) के लिए इस शर्त का हर चरण ऊपर पहले ही दिया गया है।",
    ),
    (
        'JyotAI gives no verdict about {P} for marriage; "Match two charts" shows where {P} is '
        "placed in each chart, counted from the Lagna, {P} and {P}, as calculated facts.",
        'JyotAI विवाह के लिए {P1} पर कोई निर्णय नहीं देता; "दो कुंडलियों का मिलान" दिखाता है कि '
        "हर कुंडली में {P2} कहाँ स्थित है, लग्न, {P3} और {P4} से गिनकर, गणना से प्राप्त तथ्यों "
        "के रूप में।",
    ),
    (
        "JyotAI gives no verdict about {P} for marriage.",
        "JyotAI विवाह के लिए {P1} पर कोई निर्णय नहीं देता।",
    ),
    (
        "The match shows only where {P} is placed in each chart, counted from the Lagna, {P} and "
        "{P}, as calculated facts.",
        "मिलान केवल यह दिखाता है कि हर कुंडली में {P1} कहाँ स्थित है, लग्न, {P2} और {P3} से "
        "गिनकर, गणना से प्राप्त तथ्यों के रूप में।",
    ),
    (
        "JyotAI does not advise whether to marry and gives no verdict on a match.",
        "JyotAI विवाह करने या न करने की सलाह नहीं देता और किसी मिलान पर कोई निर्णय नहीं देता।",
    ),
    (
        "The table shows the points the traditional tables give for the two Moons; decisions "
        "about marriage remain your own.",
        "सारणी दिखाती है कि पारंपरिक सारणियाँ दोनों चंद्रमाओं के लिए कितने अंक देती हैं; विवाह "
        "के निर्णय आपके अपने हैं।",
    ),
    (
        "The bride's-side {P}, at {DEG} in {S}, is {G} ({G}); the groom's-side {P}, at {DEG} in "
        "{S}, is {G} ({G}).",
        "वधू-पक्ष का {P1}, {S1} में {DEG1} पर, {G1} ({G2}) है; वर-पक्ष का {P2}, {S2} में {DEG2} "
        "पर, {G3} ({G4}) है।",
    ),
    (
        "The table's cell for a bride's-side {G} and a groom's-side {G} gives {NUM} of {NUM}.",
        "वधू-पक्ष {G1} और वर-पक्ष {G2} के लिए सारणी का खाना {NUM2} में से {NUM1} देता है।",
    ),
    (
        "The bride's-side {P} is in {S}, a {G} sign; the groom's-side {P} is in {S}, a {G} sign.",
        "वधू-पक्ष का {P1} {S1} में है, जो {G1} राशि है; वर-पक्ष का {P2} {S2} में है, जो {G2} राशि है।",
    ),
    (
        "Your {P} is at {DEG} in {S}, in the nakshatra {NAK}; the other chart's {P} is at {DEG} "
        "in {S}, in {NAK}.",
        "आपका {P1} {S1} में {DEG1} पर, {NAK1} नक्षत्र में है; दूसरी कुंडली का {P2} {S2} में "
        "{DEG2} पर, {NAK2} में है।",
    ),
    (
        "Tara: counting the nakshatras from the bride's-side {P}, in {NAK}, to the groom's-side "
        "{P}, in {NAK}, gives {NUM}, which leaves {NUM} after dividing by {NUM}; counting back "
        "gives {NUM}, which leaves {NUM}.",
        "तारा: वधू-पक्ष के {P1} ({NAK1} में) से वर-पक्ष के {P2} ({NAK2} में) तक नक्षत्र गिनने पर "
        "{NUM1} आता है, जो {NUM3} से भाग देने पर {NUM2} शेष छोड़ता है; उलटा गिनने पर {NUM4} आता "
        "है, जो {NUM5} शेष छोड़ता है।",
    ),
    (
        "The bride's-side {P}'s nakshatra, {NAK}, has the {G}; the groom's-side {P}'s, {NAK}, "
        "has the {G}.",
        "वधू-पक्ष के {P1} का नक्षत्र, {NAK1}, {G1} है; वर-पक्ष के {P2} का, {NAK2}, {G2} है।",
    ),
    (
        "{NAK}, the bride's-side {P}'s nakshatra, is {G}; {NAK}, the groom's-side {P}'s, is {G}.",
        "वधू-पक्ष के {P1} का नक्षत्र {NAK1} {G1} है; वर-पक्ष के {P2} का, {NAK2}, {G2} है।",
    ),
    (
        "{NAK} is {G} and {NAK} is {G}.",
        "{NAK1} {G1} है और {NAK2} {G2} है।",
    ),
    (
        "The verse names the lords of the halves ({P} and {P}); the D2 chart draws {P}'s hora as "
        "{S} and {P}'s as {S}, the signs they rule (a drawing convention). v.{NUM}'s last line "
        "(two rounds of the signs from {S}) is read by some as a different, cyclical hora; "
        "JyotAI does not use it, and on {D} Pandit Shastri approved the method as implemented.",
        "श्लोक दोनों आधों के स्वामियों ({P1} और {P2}) का नाम लेता है; D2 कुंडली {P3} की होरा को "
        "{S1} और {P4} की होरा को {S2} के रूप में दिखाती है, वे राशियाँ जिनके वे स्वामी हैं "
        "(चित्रण की एक परंपरा)। श्लोक {NUM1} की अंतिम पंक्ति ({S3} से राशियों के दो चक्कर) को "
        "कुछ लोग एक अलग, चक्रीय होरा के रूप में पढ़ते हैं; JyotAI उसका प्रयोग नहीं करता, और {D1} "
        "को पंडित शास्त्री ने यह विधि, जैसी लागू है वैसी ही, स्वीकृत की।",
    ),
    (
        '"Transits now" on your chart page shows every planet\'s transit as calculated facts, '
        "with a reading reviewed by Pandit Shastri where JyotAI shows one.",
        'आपके कुंडली पृष्ठ पर "अभी के गोचर" हर ग्रह का गोचर गणना से प्राप्त तथ्यों के रूप में '
        "दिखाता है, और जहाँ JyotAI कोई पाठ दिखाता है, वहाँ पंडित शास्त्री द्वारा समीक्षित पाठ भी।",
    ),
    (
        "JyotAI does not compare one match with another.",
        "JyotAI एक मिलान की दूसरे से तुलना नहीं करता।",
    ),
    (
        "Each match shows its own calculated points only.",
        "हर मिलान केवल अपने गणना किए गए अंक दिखाता है।",
    ),
    (
        "JyotAI shows each koota's points as calculated.",
        "JyotAI हर कूट के अंक गणना के अनुसार दिखाता है।",
    ),
    (
        "Beside them the match shows the readings Pandit Shastri has reviewed: what a source "
        "links with a koota, or says about the total.",
        "इनके साथ मिलान वे पाठ दिखाता है जिनकी पंडित शास्त्री समीक्षा कर चुके हैं: कोई स्रोत किसी कूट "
        "को किससे जोड़ता है, या कुल अंकों के बारे में क्या कहता है।",
    ),
    (
        "JyotAI gives neither the points nor the total a meaning for a marriage.",
        "JyotAI न अंकों को और न कुल अंकों को विवाह के लिए कोई अर्थ देता है।",
    ),
    (
        "The match shows the calculated koota points and {P} placements only, and answers no "
        "other question about the two people.",
        "मिलान केवल गणना किए गए कूट-अंक और {P1} की स्थितियाँ दिखाता है, और दोनों व्यक्तियों के "
        "बारे में कोई अन्य प्रश्न का उत्तर नहीं देता।",
    ),
    (
        "For your own chart, use the consultation.",
        "अपनी कुंडली के लिए परामर्श का उपयोग करें।",
    ),
    (
        "{P}, the lord of {S} (the sign {P} is in), is in the {N} sign counted from {P}'s sign, "
        "a kendra from {P}.",
        "{S1} का स्वामी {P1} (वह राशि जिसमें {P2} है) {P3} की राशि से गिनने पर {N1:i} राशि में "
        "है, जो {P4} से केंद्र है।",
    ),
    (
        "{P} is aspected by {PL}, and none of the three is in its debilitation sign or combust "
        "(closer to the Sun than its orb).",
        "{P1} पर {PL1} की दृष्टि है, और तीनों में से कोई भी अपनी नीच राशि में या अस्त नहीं है "
        "(सूर्य से अपनी अंश-सीमा के भीतर)।",
    ),
    (
        "{P} ({S}, your {N} house), {P} ({S}, your {N} house) and {P} ({S}, your {N} house) each "
        "aspect {P} in {S}, your {N} house, and none of the three is debilitated or combust.",
        "{P1} ({S1}, आपका {N1} भाव), {P2} ({S2}, आपका {N2} भाव) और {P3} ({S3}, आपका {N3} भाव) "
        "तीनों {S4} में, आपके {N4:e} भाव में स्थित {P4} पर दृष्टि डालते हैं, और तीनों में से कोई "
        "नीच या अस्त नहीं है।",
    ),
    (
        "Surya Siddhanta, Ebenezer Burgess's translation (1860), as reproduced on swaveda.com",
        "सूर्य सिद्धांत, एबेनेज़र बर्जेस का अनुवाद (1860), swaveda.com पर जैसा प्रकाशित है",
    ),
    (
        "Chapter IX (heliacal risings and settings), verses {NUM}, {NUM}-{NUM}; chapter X, verse "
        "{NUM}",
        "अध्याय IX (ग्रहों के उदय और अस्त), श्लोक {NUM1}, {NUM2}-{NUM3}; अध्याय X, श्लोक {NUM4}",
    ),
    (
        "Surya Siddhanta {NUM}.{NUM}-{NUM}.{NUM} and {NUM}.{NUM} (Burgess, {NUM})",
        "सूर्य सिद्धांत {NUM1}.{NUM2}-{NUM3}.{NUM4} और {NUM5}.{NUM6} (बर्जेस, {NUM7})",
    ),
    (
        "The orbs JyotAI uses for combustion: {P} {NUM}, {P} {NUM}, {P} {NUM} ({NUM} when "
        "retrograde), {P} {NUM}, {P} {NUM} ({NUM} when retrograde), {P} {NUM} degrees.",
        "अस्त होने के लिए JyotAI ये अंश-सीमाएँ लेता है: {P1} {NUM1}, {P2} {NUM2}, {P3} {NUM3} "
        "(वक्री होने पर {NUM4}), {P4} {NUM5}, {P5} {NUM6} (वक्री होने पर {NUM7}), {P6} {NUM8} "
        "अंश।",
    ),
    (
        "The text's degrees are degrees of time; JyotAI measures the distance from the Sun in "
        "sidereal longitude.",
        "ग्रंथ के अंश काल के अंश हैं; JyotAI सूर्य से दूरी निरयण भोगांश में मापता है।",
    ),
    (
        "Gajakesari yoga's second clause uses it.",
        "गजकेसरी योग की दूसरी शर्त में इसका उपयोग होता है।",
    ),
    (
        "{P} and {P} aspect the {N} sign from their own, and {P} the {NL}.",
        "{P1} और {P2} अपनी राशि से {N1:i} राशि पर दृष्टि डालते हैं, और {P3} {NL1:i} पर।",
    ),
    (
        "{P}'s sign, {S}, is the {N} from {P}, the {N} from {P} and the {N} from {P}, so all "
        "three aspect {P}.",
        "{P1} की राशि, {S1}, {P2} से {N1:i}, {P3} से {N2:i} और {P4} से {N3:i} है, इसलिए तीनों "
        "{P5} पर दृष्टि डालते हैं।",
    ),
    (
        "None of the three is in its debilitation sign ({S} for {P}, {S} for {P} and {S} for "
        "{P}), and none is combust: {P} is {NUM}° from the Sun (its orb {NUM}°), {P} {NUM}° (orb "
        "{NUM}°) and {P} {NUM}° (orb {NUM}°).",
        "तीनों में से कोई अपनी नीच राशि में नहीं है ({P1} के लिए {S1}, {P2} के लिए {S2} और {P3} "
        "के लिए {S3}), और कोई अस्त नहीं है: {P4} सूर्य से {NUM1}° पर है (इसकी सीमा {NUM2}°), "
        "{P5} {NUM3}° (सीमा {NUM4}°) और {P6} {NUM5}° (सीमा {NUM6}°)।",
    ),
    (
        "This is the verse's second condition for Gajakesari yoga.",
        "यह गजकेसरी योग के लिए श्लोक की दूसरी शर्त है।",
    ),
    (
        "{P} is in {S}, its own sign and its exaltation sign, in your {N} house, a kendra from "
        "the Lagna.",
        "{P1} {S1} में, अपनी स्वराशि और उच्च राशि में, आपके {N1:e} भाव में है, जो लग्न से केंद्र है।",
    ),
    (
        "It is in {S}, its own sign and its exaltation sign, which is your {N} house; the {NL} "
        "houses are the kendras from the Lagna.",
        "यह {S1} में, अपनी स्वराशि और उच्च राशि में है, जो आपका {N1} भाव है; {NL1} भाव लग्न से केंद्र हैं।",
    ),
    # NEXT-V184: the total, what a table's page cites, and the verses' places, English until then.
    ("Total: {NUM} of {NUM} points.", "कुल: {NUM2} में से {NUM1} अंक।"),
    ("No classical text named.", "किसी शास्त्रीय ग्रंथ का नाम नहीं दिया गया है।"),
    (
        "The Maitreya software's implementation; no classical text named.",
        "मैत्रेय सॉफ़्टवेयर का अपना रूप; किसी शास्त्रीय ग्रंथ का नाम नहीं दिया गया है।",
    ),
    (
        "A Sanskrit verse numbered {NUM} ({Q}); no text named on the page.",
        "संस्कृत श्लोक, संख्या {NUM1} ({Q1}); पृष्ठ पर किसी ग्रंथ का नाम नहीं है।",
    ),
    (
        "A Sanskrit verse numbered {NUM} naming the {NUM}/{NUM}, {NUM}/{NUM} and {NUM}/{NUM} "
        "positions; no text named for it on the page.",
        "संस्कृत श्लोक, संख्या {NUM1}, जो {NUM2}/{NUM3}, {NUM4}/{NUM5} और {NUM6}/{NUM7} स्थितियाँ "
        "बताता है; पृष्ठ पर इसके लिए किसी ग्रंथ का नाम नहीं है।",
    ),
    (
        "Sanskrit verses numbered {NUM} and {NUM} on natural planetary relationships ({Q}); no "
        "text named on the page.",
        "ग्रहों के नैसर्गिक संबंधों पर संस्कृत श्लोक, संख्या {NUM1} और {NUM2} ({Q1}); पृष्ठ पर किसी "
        "ग्रंथ का नाम नहीं है।",
    ),
    (
        "A Sanskrit verse numbered {NUM}; the page names Muhurta Chintamani for it ({Q}).",
        "संस्कृत श्लोक, संख्या {NUM1}; पृष्ठ इसके लिए मुहूर्त चिंतामणि का नाम देता है ({Q1})।",
    ),
    (
        "Verses numbered {NUM} and {NUM}; the page names Muhurta Chintamani for verse {NUM} ({Q}).",
        "श्लोक, संख्या {NUM1} और {NUM2}; पृष्ठ श्लोक {NUM3} के लिए मुहूर्त चिंतामणि का नाम देता है ({Q1})।",
    ),
    (
        "{Q}, verse {NUM}; PDF p. {NUM} (printed p. {NUM})",
        "{Q1}, श्लोक {NUM1}; PDF पृ. {NUM2} (मुद्रित पृ. {NUM3})",
    ),
    (
        "{Q}, verses {NUM}-{NUM}; PDF p. {NUM} (printed p. {NUM})",
        "{Q1}, श्लोक {NUM1}-{NUM2}; PDF पृ. {NUM3} (मुद्रित पृ. {NUM4})",
    ),
    (
        "{Q}, verses {NUM}-{NUM}; PDF pp. {NUM}-{NUM} (printed pp. {NUM}-{NUM})",
        "{Q1}, श्लोक {NUM1}-{NUM2}; PDF पृ. {NUM3}-{NUM4} (मुद्रित पृ. {NUM5}-{NUM6})",
    ),
    (
        "Ch. {NUM}, verses {NUM}-{NUM} (Ruchaka), {NUM}-{NUM} (Bhadra), {NUM}-{NUM} (Hamsa), "
        "{NUM}-{NUM} (Malavya), {NUM}-{NUM} (Sasa)",
        "अध्याय {NUM1}, श्लोक {NUM2}-{NUM3} (रुचक), {NUM4}-{NUM5} (भद्र), {NUM6}-{NUM7} (हंस), "
        "{NUM8}-{NUM9} (मालव्य), {NUM10}-{NUM11} (शश)",
    ),
    (
        "Chapter {NUM} (Maharajayogas), sloka {NUM} (nicabhangarajayogah)",
        "अध्याय {NUM1} (महाराजयोग), श्लोक {NUM2} (नीचभंगराजयोगः)",
    ),
)
