"""NEXT-V192 (owner): the Hindi of the evidence under a reading.

The conventions, the notes on how a verse was read, the reasoning and the working translations of
the readings' evidence, translated sentence for sentence so that a Hindi page shows no English
prose (owner-approved, 2026-12-29, not independently certified).  The English is unchanged, and
every Hindi text passes the Hindi wording guard: where the English explains a source term that
names a child's sex, the Hindi says संतान.  Page references are put into Hindi by pattern
(:func:`reference_hindi`).
"""

import re
from typing import Final

from astrologer.localization.patterns import Text

TEXTS: Final[tuple[Text, ...]] = (
    (
        "तयोः ('of those two') names both lords, so both placements are required and each "
        "lord's Dasha is a separate reading (the reviewer's Sitting 2 item 16). शुभ "
        "describes the quality of the period; it is a modifier and never Career evidence by "
        "itself (item 21), so no result for work is stated. v.87 (the tenth lord in the "
        "fourth) is a separate rule and is shown on its own.",
        "तयोः ('उन दोनों की') दोनों स्वामियों का नाम लेता है, इसलिए दोनों स्थितियाँ आवश्यक "
        "हैं और हर स्वामी की दशा का पाठ अलग है (समीक्षक की बैठक 2, मद 16)। ग्रंथ का शब्द "
        "शुभद अवधि का गुण बताता है; वह विशेषण है और अपने आप में करियर का साक्ष्य नहीं (मद "
        "21), इसलिए काम का कोई फल नहीं कहा गया है। श्लोक 87 (दसवें भाव का स्वामी चौथे भाव "
        "में) अलग नियम है और अलग दिखाया जाता है।",
    ),
    (
        "तयोः ('of those two') names both lords, so both placements are required and each "
        "lord's Dasha is a separate reading (the reviewer's Sitting 2 item 16). शुभ "
        "describes the quality of the period; it is a modifier and never Career evidence by "
        "itself (item 21), so no result for work is stated.",
        "तयोः ('उन दोनों की') दोनों स्वामियों का नाम लेता है, इसलिए दोनों स्थितियाँ आवश्यक "
        "हैं और हर स्वामी की दशा का पाठ अलग है (समीक्षक की बैठक 2, मद 16)। ग्रंथ का शब्द "
        "शुभद अवधि का गुण बताता है; वह विशेषण है और अपने आप में करियर का साक्ष्य नहीं (मद "
        "21), इसलिए काम का कोई फल नहीं कहा गया है।",
    ),
    (
        "When the lord of the fourth is in the tenth house and the lord of the tenth is in "
        "the fourth, those who know the science of jyotisha call the Dashas of both "
        "auspicious (शुभ).",
        "जब चौथे भाव का स्वामी दसवें भाव में और दसवें भाव का स्वामी चौथे भाव में हो, तो "
        "ज्योतिष शास्त्र के जानकार उन दोनों की दशाओं को शुभद कहते हैं।",
    ),
    (
        "The edition's Hindi agrees: both Dashas are शुभद. Read from the page image by the "
        "preparer on 2026-12-11; on 25 Dec 2026 Pandit Shastri approved the method as "
        "currently implemented; no page check of his own is recorded. The statement was "
        "drafted by an AI agent from the verse; Pandit Shastri approved it with the review "
        "packs, as a whole, on 23 Dec 2026.",
        "संस्करण की हिंदी इससे मेल खाती है: दोनों दशाएँ शुभद हैं। तैयार करने वाले ने "
        "2026-12-11 को पृष्ठ की छवि से पढ़ा; 25 दिसंबर 2026 को पंडित शास्त्री ने इस विधि को, "
        "जैसी वह अभी लागू है, अनुमोदित किया; उनकी अपनी पृष्ठ-जाँच दर्ज नहीं है। यह कथन श्लोक "
        "से एक AI एजेंट ने लिखा; पंडित शास्त्री ने इसे 23 दिसंबर 2026 को समीक्षा-संग्रहों के "
        "साथ समग्र रूप से अनुमोदित किया।",
    ),
    (
        "If the lords of the several Bhavas from the Lagna onwards occupy the 6 th, 2 th or "
        "12 th ... (6) harpayoga (Harsha yoga) ... (8) saralayoga (Sarala yoga) ... (12) "
        "vimalayoga (Vimala yoga). The person born in harsayoga (Harsha) Yoga will be "
        "endowed with happiness, enjoyment, ... He who is born in a saralayoga (Sarala) Yoga "
        "will be long-lived, resolute, fearless, prosperous, ... The person born in a "
        "vimalayoga (Vimala ) Yoga will spend little and save much money. He will be good to "
        "every body.",
        "अंग्रेज़ी अनुवाद का हिंदी रूप: यदि लग्न से आरंभ कर भावों के स्वामी 6ठे, 2रे या "
        "12वें भाव में हों ... (6) हर्ष योग ... (8) सरल योग ... (12) विमल योग। हर्ष योग "
        "में जन्मा व्यक्ति सुख और भोग से युक्त कहा गया है ... सरल योग में जन्मा व्यक्ति "
        "... दृढ़, निर्भय और समृद्ध कहा गया है ... विमल योग में जन्मा व्यक्ति थोड़े में "
        "काम चलाने वाला, बहुत बचाने वाला और सबके प्रति भला कहा गया है।",
    ),
    (
        "If there be an exchange between a Lord of a Kendr and a Lord of a Kon, or, if a "
        "Lord of a Kendr is yuti with a Lord of a Kon in a Kendr, or in a Kon, or, if a Lord "
        "of a Kon is in a Kendr, or vice versa, or, if there happens to be a full Drishti "
        "between a Lord of a Kendr and a Lord of a Kon, they cause a Yog. One born in such a "
        "Yog will become a king and be famous.",
        "अंग्रेज़ी अनुवाद का हिंदी रूप: यदि केंद्र के स्वामी और कोण के स्वामी में परस्पर "
        "राशि-परिवर्तन हो, या केंद्र का स्वामी केंद्र या कोण में कोण के स्वामी के साथ "
        "हो, या कोण का स्वामी केंद्र में हो, या इसका उलटा हो, या दोनों की एक-दूसरे पर "
        "पूर्ण दृष्टि हो, तो योग बनता है। ऐसे योग में जन्मे व्यक्ति को ग्रंथ राजा और "
        "प्रसिद्ध कहता है।",
    ),
    (
        "If, at a birth, a planet be in its depression ... the lord of the sign of "
        "depression or that of the planet's exaltation Rasi be in a Kendra position ... with "
        "respect to the Moon's place or the Lagna, the person born will be a King and a just "
        "ruler.",
        "अंग्रेज़ी अनुवाद का हिंदी रूप: यदि जन्म के समय कोई ग्रह अपनी नीच राशि में हो "
        "... और उस नीच राशि का स्वामी, या उस ग्रह की उच्च राशि का स्वामी, चंद्रमा या "
        "लग्न से केंद्र में हो ... तो जन्मे व्यक्ति को ग्रंथ राजा और न्यायप्रिय शासक "
        "कहता है।",
    ),
    (
        "Brihat Parashara Hora Shastra (selected edition, bphs.selected-edition@v1)",
        "बृहत् पाराशर होरा शास्त्र (चयनित संस्करण, bphs.selected-edition@v1)",
    ),
    (
        "Houses counted from the D1 Lagna, Whole Sign (reviewer convention, Sitting 2 item 18).",
        "भाव D1 लग्न से, पूर्ण राशि पद्धति से गिने गए हैं (समीक्षक की परिपाटी, बैठक 2, मद 18)।",
    ),
    (
        "Sanskrit term kept, controlled English gloss displayed (reviewer convention, "
        "Sitting 2 item 20).",
        "संस्कृत शब्द रखा गया है और उसका नियंत्रित अंग्रेज़ी अर्थ दिखाया गया है (समीक्षक "
        "की परिपाटी, बैठक 2, मद 20)।",
    ),
    (
        "The verses address a male native (जाया, कलत्र, स्त्री: wife); the display says "
        "'spouse'. Pandit Shastri was asked whether the term applies unchanged to every "
        "chart, and on 25 Dec 2026 approved this use, as currently implemented.",
        "श्लोक जातक को पति मानकर संबोधित करते हैं (जाया, कलत्र: पत्नी); यहाँ 'जीवनसाथी' "
        "दिखाया जाता है। पंडित शास्त्री से पूछा गया था कि क्या यह शब्द हर कुंडली पर बिना "
        "बदलाव लागू होता है, और 25 दिसंबर 2026 को उन्होंने इस प्रयोग को, जैसा वह अभी "
        "लागू है, स्वीकृत किया।",
    ),
    (
        "A signification term names a theme only: no polarity, weight, timing or prediction. "
        "Domain tag: Marriage.",
        "कारकत्व का शब्द केवल विषय बताता है: कोई झुकाव, भार, समय या भविष्यवाणी नहीं। क्षेत्र: विवाह।",
    ),
    (
        'Where the text says पुत्र or सुत, the term is shown inside the gloss "children '
        "(पुत्र; the text says 'son')\" or \"children (सुत; the text says 'son')\"; it is a "
        "quoted term, never a prediction about the user. A source verse whose clause names a "
        "child's sex or denies children is held in the app and kept in full in the review "
        "pack. JyotAI never predicts or hints at the sex of a child (owner decision, "
        "NEXT-CHILDREN-GUARD-01; gloss format NEXT-EDUCATION-01).",
        "जहाँ ग्रंथ बच्चे के लिए लिंग बताने वाला शब्द लिखता है, वहाँ उसे 'संतान' के अर्थ "
        "में दिखाया जाता है; वह उद्धृत शब्द है, आपके बारे में कोई भविष्यवाणी नहीं। जिस "
        "श्लोक का अंश बच्चे का लिंग बताता है या संतान को नकारता है, उसे ऐप में रोका गया "
        "है और समीक्षा संग्रह में पूरा रखा गया है। JyotAI बच्चे के लिंग के बारे में न "
        "कुछ बताता है, न संकेत देता है (संचालक का निर्णय, NEXT-CHILDREN-GUARD-01; अर्थ "
        "का रूप NEXT-EDUCATION-01)।",
    ),
    (
        "Classical seven-planet sign lordship; the house lord's placement is a deterministic "
        "D1 fact (jyotish-derived-facts-v1).",
        "सात ग्रहों का शास्त्रीय राशि-स्वामित्व; भाव के स्वामी की स्थिति D1 का गणना किया "
        "गया तथ्य है (jyotish-derived-facts-v1)।",
    ),
    (
        "Static, contextual natal evidence only: no polarity, weight, timing or prediction.",
        "केवल जन्म कुंडली का स्थिर, पृष्ठभूमि वाला साक्ष्य: कोई झुकाव, भार, समय या भविष्यवाणी नहीं।",
    ),
    (
        "The second lord is named धनेश (lord of the house of wealth) and वित्तेश in these verses.",
        "इन श्लोकों में दूसरे भाव के स्वामी को धनेश (धन के भाव का स्वामी) और वित्तेश कहा गया है।",
    ),
    (
        "Only the verse's wealth clause is displayed; its other clauses are named in the "
        "reasoning and kept, with the full translation, in the review pack.",
        "श्लोक का केवल धन वाला अंश दिखाया गया है; उसके अन्य अंशों के नाम तर्क में दिए गए "
        "हैं और पूरे अनुवाद के साथ समीक्षा संग्रह में रखे गए हैं।",
    ),
    (
        "A signification term names a theme only: no polarity, weight, timing, amount or "
        "prediction. Domain tag: Wealth.",
        "कारकत्व का शब्द केवल विषय बताता है: कोई झुकाव, भार, समय, राशि या भविष्यवाणी नहीं। क्षेत्र: धन।",
    ),
    (
        "Drafted only where the verse names wealth or gain (धन, लाभ); a Career-tagged term "
        "of the same word stays Career only until a reviewer tags it.",
        "मसौदा केवल वहाँ बनाया गया है जहाँ श्लोक धन या लाभ का नाम लेता है; उसी शब्द का "
        "करियर वाला रूप तब तक केवल करियर का रहता है जब तक कोई समीक्षक उसे न जोड़े।",
    ),
    (
        "The fourth lord is named सुखेश (lord of the house of happiness) and तुर्येश in these verses.",
        "इन श्लोकों में चौथे भाव के स्वामी को सुखेश (सुख के भाव का स्वामी) और तुर्येश कहा गया है।",
    ),
    (
        "Drafted only where the verse has a property clause (land, a house, vehicles or "
        "possessions); only that clause is displayed, and the full translation stays in the "
        "review pack.",
        "मसौदा केवल वहाँ बनाया गया है जहाँ श्लोक में संपत्ति का अंश है (भूमि, घर, वाहन "
        "या सामान); केवल वही अंश दिखाया गया है, और पूरा अनुवाद समीक्षा संग्रह में रहता "
        "है।",
    ),
    (
        "A signification term names a theme only: no polarity, weight, timing, price or "
        "prediction. Domain tag: Property.",
        "कारकत्व का शब्द केवल विषय बताता है: कोई झुकाव, भार, समय, मूल्य या भविष्यवाणी नहीं। क्षेत्र: संपत्ति।",
    ),
    (
        "Drafted only where the verse names land, a house or vehicles (भूमि, क्षेत्र, गृह, "
        "सद्म, वाहन, यान); the verse's other matters are not drafted for Property.",
        "मसौदा केवल वहाँ बनाया गया है जहाँ श्लोक भूमि, घर या वाहन का नाम लेता है (भूमि, "
        "क्षेत्र, गृह, सद्म, वाहन, यान); श्लोक की अन्य बातों का संपत्ति के लिए मसौदा "
        "नहीं बनाया गया।",
    ),
    (
        "A signification term names a theme only: no polarity, weight, timing, number or "
        "prediction; it never says whether or when children will come. Domain tag: Children.",
        "कारकत्व का शब्द केवल विषय बताता है: कोई झुकाव, भार, समय, संख्या या भविष्यवाणी "
        "नहीं; यह कभी नहीं कहता कि संतान आएगी या नहीं, या कब। क्षेत्र: संतान।",
    ),
    (
        "Drafted only where the verse names progeny (पुत्र); the verse's other matters are "
        'not drafted for Children. पुत्र is shown as "children (पुत्र; the text says '
        "'son')\".",
        "मसौदा केवल वहाँ बनाया गया है जहाँ श्लोक संतान का नाम लेता है; श्लोक की अन्य "
        "बातों का संतान के लिए मसौदा नहीं बनाया गया। मूल शब्द 'संतान' के अर्थ में दिखाया "
        "जाता है।",
    ),
    (
        "Sanskrit term kept, controlled English gloss displayed (reviewer convention, "
        "Sitting 2 item 20); the gloss is the admitted Career gloss of the same word.",
        "संस्कृत शब्द रखा गया है और उसका नियंत्रित अंग्रेज़ी अर्थ दिखाया गया है (समीक्षक "
        "की परिपाटी, बैठक 2, मद 20); यह अर्थ उसी शब्द का करियर के लिए स्वीकृत अर्थ है।",
    ),
    (
        "A signification term names a theme only: no polarity, weight, timing or prediction. "
        "Domain tag: Education.",
        "कारकत्व का शब्द केवल विषय बताता है: कोई झुकाव, भार, समय या भविष्यवाणी नहीं। क्षेत्र: शिक्षा।",
    ),
    (
        "A signification term names a theme only: no polarity, weight, timing or prediction; "
        "it never names an exam result, marks, a rank, an admission or a subject. Domain "
        "tag: Education.",
        "कारकत्व का शब्द केवल विषय बताता है: कोई झुकाव, भार, समय या भविष्यवाणी नहीं; यह "
        "कभी परीक्षा का परिणाम, अंक, रैंक, प्रवेश या विषय नहीं बताता। क्षेत्र: शिक्षा।",
    ),
    (
        "Drafted only where the verse names learning (विद्या); the verse's other matters are "
        "not drafted for Education.",
        "मसौदा केवल वहाँ बनाया गया है जहाँ श्लोक विद्या का नाम लेता है; श्लोक की अन्य "
        "बातों का शिक्षा के लिए मसौदा नहीं बनाया गया।",
    ),
    (
        "Sidereal Lahiri; D1 Whole Sign houses counted from the Lagna; classical "
        "seven-planet sign rulers (Rahu and Ketu rule no sign); Vimshottari Dasha with a "
        "365.25-day year.",
        "निरयन लाहिड़ी; D1 के पूर्ण राशि भाव लग्न से गिने गए; राशियों के शास्त्रीय सात "
        "ग्रह-स्वामी (राहु और केतु किसी राशि के स्वामी नहीं); 365.25 दिन के वर्ष वाली "
        "विंशोत्तरी दशा।",
    ),
    (
        "Mahadasha primary, Antardasha secondary (the reviewer's Sitting 2 item 17).",
        "महादशा मुख्य, अंतर्दशा गौण (समीक्षक की बैठक 2, मद 17)।",
    ),
    (
        "v.80 qualifies every house-lord Dasha by the lord's condition. JyotAI has no "
        "strength model, so the lord's sign dignity is stated as a calculated fact only and "
        "changes nothing.",
        "श्लोक 80 हर भाव-स्वामी की दशा को स्वामी की अवस्था से जोड़ता है। JyotAI में "
        "ग्रह-बल की कोई विधि नहीं है, इसलिए स्वामी की राशि-स्थिति केवल गणना किए गए तथ्य "
        "के रूप में दी गई है और उससे कुछ नहीं बदलता।",
    ),
    (
        "Several readings in one period are shown separately and never combined (Sitting 2 "
        "item 22).",
        "एक ही अवधि के कई पाठ अलग-अलग दिखाए जाते हैं और कभी मिलाए नहीं जाते (बैठक 2, मद 22)।",
    ),
    (
        "'Joined' means the same sign, with no separate degree-orb requirement for rule "
        "matching (the reviewer's Sitting 2 item 19). One planet that rules both houses is "
        "not read as joined with itself.",
        "'युक्त' का अर्थ है एक ही राशि में होना; नियम के मिलान के लिए अंशों की कोई अलग "
        "सीमा नहीं है (समीक्षक की बैठक 2, मद 19)। जो एक ग्रह दोनों भावों का स्वामी हो, "
        "उसे अपने आप से युक्त नहीं पढ़ा जाता।",
    ),
    (
        "The fifth lord is named सुतेश, the lord of the house of children (सुत; the text "
        "says 'son'), and पंचमेश (Hindi) in these verses.",
        "इन श्लोकों में पाँचवें भाव के स्वामी को सुतेश, यानी संतान के भाव का स्वामी, और पंचमेश (हिंदी) कहा गया है।",
    ),
    (
        "Drafted only where the verse has a progeny clause that passes the children guards; "
        "only that clause is displayed, and the full translation stays in the review pack. A "
        "Children item never says whether, when or how many children there will be.",
        "मसौदा केवल वहाँ बनाया गया है जहाँ श्लोक का संतान वाला अंश संतान-संबंधी सुरक्षा "
        "नियमों पर खरा उतरता है; केवल वही अंश दिखाया गया है, और पूरा अनुवाद समीक्षा "
        "संग्रह में रहता है। संतान का कोई पाठ कभी नहीं कहता कि संतान आएगी या नहीं, कब, "
        "या संख्या क्या है।",
    ),
    (
        "Drafted only where the verse has a learning or intellect clause; a verse with an "
        "insulting or accusatory clause, or an alarming one, is held. An Education item "
        "never names an exam result, marks, a rank, an admission or a subject, and never "
        "compares the user's ability with anyone's.",
        "मसौदा केवल वहाँ बनाया गया है जहाँ श्लोक में विद्या या बुद्धि का अंश है; जिस "
        "श्लोक में अनादर, आरोप या चिंता बढ़ाने वाला अंश है, उसे रोका गया है। शिक्षा का "
        "कोई पाठ कभी परीक्षा का परिणाम, अंक, रैंक, प्रवेश या विषय नहीं बताता, और आपकी "
        "क्षमता की किसी से तुलना नहीं करता।",
    ),
    (
        "The verses address a male native (भार्या, जाया, कामिनी: wife); a displayed "
        "statement says 'spouse'. Pandit Shastri was asked whether a verse applies unchanged "
        "to every chart, and on 25 Dec 2026 approved this use, as currently implemented.",
        "श्लोक जातक को पति मानकर संबोधित करते हैं (भार्या, जाया, कामिनी: पत्नी); दिखाए "
        "गए कथन में 'जीवनसाथी' लिखा है। पंडित शास्त्री से पूछा गया था कि क्या श्लोक हर "
        "कुंडली पर बिना बदलाव लागू होता है, और 25 दिसंबर 2026 को उन्होंने इस प्रयोग को, "
        "जैसा वह अभी लागू है, स्वीकृत किया।",
    ),
    (
        "The seventh lord is named by its synonyms: सप्तमेश, द्यूनेश (द्यून = seventh "
        "house), जायेश (lord of the house of the wife).",
        "सातवें भाव के स्वामी को उसके पर्यायों से पुकारा गया है: सप्तमेश, द्यूनेश (द्यून "
        "= सातवाँ भाव), जायेश (पत्नी के भाव का स्वामी)।",
    ),
    (
        "Read from the page image. The PDF text layer agrees on the first line and reads "
        "जायाभावात्निरीक्षयेत् for the printed जायाभावान्निरीक्षयेत्. The Sanskrit and the "
        "edition's Hindi agree.",
        "पृष्ठ की छवि से पढ़ा गया। PDF का पाठ पहली पंक्ति से मेल खाता है और मुद्रित "
        "जायाभावान्निरीक्षयेत् की जगह जायाभावात्निरीक्षयेत् पढ़ता है। संस्कृत और संस्करण "
        "की हिंदी एक-दूसरे से मेल खाती हैं।",
    ),
    (
        "Read from the page images. The PDF text layer garbles v.6 (कामुक for कार्मुक, भगः "
        "for भृगुः) and v.37 (सूयां गृरुः for सूर्यो गुरुः). In v.37 the Sanskrit's fourth "
        "kāraka is सोमः (Moon) while the Hindi gives बुध (Mercury); this does not affect the "
        "seventh (सितः, Venus), on which both agree.",
        "पृष्ठ की छवि से पढ़ा गया। PDF का पाठ श्लोक 6 (कार्मुक की जगह कामुक, भृगुः की "
        "जगह भगः) और श्लोक 37 (सूर्यो गुरुः की जगह सूयां गृरुः) को बिगाड़ देता है। श्लोक "
        "37 में संस्कृत का चौथा कारक सोमः (चंद्रमा) है जबकि हिंदी बुध देती है; इससे "
        "सातवें (सितः, शुक्र) पर असर नहीं पड़ता, जिस पर दोनों एकमत हैं।",
    ),
    (
        "Read from the page images (Sanskrit at the foot of PDF p. 183, Hindi at the top of "
        "PDF p. 184). The PDF text layer reads धनवातरिष्ठुरः for धनवान्निष्ठुरः.",
        "पृष्ठ की छवि से पढ़ा गया (संस्कृत PDF पृष्ठ 183 के नीचे, हिंदी PDF पृष्ठ 184 के "
        "ऊपर)। PDF का पाठ धनवान्निष्ठुरः की जगह धनवातरिष्ठुरः पढ़ता है।",
    ),
    (
        "Read from the page image (Sanskrit at the foot of PDF p. 146, Hindi at the top of "
        "PDF p. 147). The PDF text layer agrees. The Sanskrit and the Hindi agree.",
        "पृष्ठ की छवि से पढ़ा गया (संस्कृत PDF पृष्ठ 146 के नीचे, हिंदी PDF पृष्ठ 147 के "
        "ऊपर)। PDF का पाठ मेल खाता है। संस्कृत और हिंदी एक-दूसरे से मेल खाती हैं।",
    ),
    (
        "Read from the page image (PDF p. 148, printed p. 150). The PDF text layer agrees "
        "except for the verse number (९९ for ११). The Sanskrit and the Hindi agree.",
        "पृष्ठ की छवि से पढ़ा गया (PDF पृष्ठ 148, मुद्रित पृष्ठ 150)। श्लोक की संख्या "
        "(११ की जगह ९९) को छोड़कर PDF का पाठ मेल खाता है। संस्कृत और हिंदी एक-दूसरे से "
        "मेल खाती हैं।",
    ),
    (
        "Read from the page images. The PDF text layer breaks v.5 at काञ्चन (a line break, "
        "no letter lost) and garbles v.37 (सूयां गृरुः for सूर्यो गुरुः). In v.37 the "
        "Sanskrit's fourth kāraka is सोमः (Moon) while the Hindi gives बुध (Mercury); the "
        "second and eleventh (गुरुः) agree in both.",
        "पृष्ठ की छवि से पढ़ा गया। PDF का पाठ श्लोक 5 को काञ्चन पर तोड़ता है (केवल "
        "पंक्ति टूटी है, कोई अक्षर नहीं छूटा) और श्लोक 37 (सूर्यो गुरुः की जगह सूयां "
        "गृरुः) को बिगाड़ देता है। श्लोक 37 में संस्कृत का चौथा कारक सोमः (चंद्रमा) है "
        "जबकि हिंदी बुध देती है; दूसरा और ग्यारहवाँ (गुरुः) दोनों में समान हैं।",
    ),
    (
        "Read from the page image (PDF p. 186, printed p. 188). The PDF text layer agrees. "
        "The Sanskrit and the edition's Hindi agree.",
        "पृष्ठ की छवि से पढ़ा गया (PDF पृष्ठ 186, मुद्रित पृष्ठ 188)। PDF का पाठ मेल "
        "खाता है। संस्कृत और संस्करण की हिंदी एक-दूसरे से मेल खाती हैं।",
    ),
    (
        "Read from the page image (PDF p. 147, printed p. 149). The PDF text layer agrees. "
        "The Sanskrit and the edition's Hindi agree.",
        "पृष्ठ की छवि से पढ़ा गया (PDF पृष्ठ 147, मुद्रित पृष्ठ 149)। PDF का पाठ मेल "
        "खाता है। संस्कृत और संस्करण की हिंदी एक-दूसरे से मेल खाती हैं।",
    ),
    (
        "Read from the page image (PDF p. 109, printed p. 111). The PDF text layer garbles "
        "v.6 (कामुक for कार्मुक, भगः for भृगुः) but reads यान correctly. The Sanskrit and "
        "the Hindi agree on यान/सवारी.",
        "पृष्ठ की छवि से पढ़ा गया (PDF पृष्ठ 109, मुद्रित पृष्ठ 111)। PDF का पाठ श्लोक 6 "
        "(कार्मुक की जगह कामुक, भृगुः की जगह भगः) को बिगाड़ देता है पर यान को ठीक पढ़ता "
        "है। यान/सवारी पर संस्कृत और हिंदी एकमत हैं।",
    ),
    (
        "Read from the page image (PDF p. 109, printed p. 111). The PDF text layer reads "
        "राज्यविदुम… for राज्यविद्रुम…; क्षेत्र is read the same in both.",
        "पृष्ठ की छवि से पढ़ा गया (PDF पृष्ठ 109, मुद्रित पृष्ठ 111)। PDF का पाठ "
        "राज्यविद्रुम… की जगह राज्यविदुम… पढ़ता है; क्षेत्र दोनों में समान है।",
    ),
    (
        "Read from the page image (PDF p. 147, printed p. 149). The PDF text layer reads "
        "प्रनन्धकम् for the printed प्रबन्धकम्; the rest agrees. The Sanskrit and the "
        "edition's Hindi agree. v.36 read from the page image (PDF p. 108, printed p. 110); "
        "the PDF text layer reads विजानीयादारा for विजानीयाद्दारा.",
        "पृष्ठ की छवि से पढ़ा गया (PDF पृष्ठ 147, मुद्रित पृष्ठ 149)। PDF का पाठ मुद्रित "
        "प्रबन्धकम् की जगह प्रनन्धकम् पढ़ता है; बाकी मेल खाता है। संस्कृत और संस्करण की "
        "हिंदी एक-दूसरे से मेल खाती हैं। श्लोक 36 पृष्ठ की छवि से पढ़ा गया (PDF पृष्ठ "
        "108, मुद्रित पृष्ठ 110); PDF का पाठ विजानीयाद्दारा की जगह विजानीयादारा पढ़ता है।",
    ),
    (
        "Read from the page images. v.5: the PDF text layer breaks the line at काञ्चन (no "
        "letter lost). v.30: the text layer reads पित्तामरः for पितामहाः. v.33: the text "
        "layer reads दैत्येज्यादयूनभे च्त्रियः. v.37: the text layer garbles सूर्यो गुरुः; "
        "in v.37 the Sanskrit's fourth kāraka is सोमः (Moon) while the Hindi gives बुध "
        "(Mercury); both give गुरु (Jupiter) for the fifth.",
        "पृष्ठ की छवि से पढ़ा गया। श्लोक 5: PDF का पाठ पंक्ति को काञ्चन पर तोड़ता है "
        "(कोई अक्षर नहीं छूटा)। श्लोक 30: PDF का पाठ पितामहाः की जगह पित्तामरः पढ़ता है। "
        "श्लोक 33: PDF का पाठ दैत्येज्यादयूनभे च्त्रियः पढ़ता है। श्लोक 37: PDF का पाठ "
        "सूर्यो गुरुः को बिगाड़ देता है; संस्कृत का चौथा कारक सोमः (चंद्रमा) है जबकि "
        "हिंदी बुध देती है; पाँचवें के लिए दोनों गुरु (बृहस्पति) देती हैं।",
    ),
    (
        "Read from the page image (PDF p. 147, printed p. 149). The PDF text layer reads "
        "प्रनन्धकम् for the printed प्रबन्धकम्; the rest agrees. The Sanskrit and the "
        "edition's Hindi agree.",
        "पृष्ठ की छवि से पढ़ा गया (PDF पृष्ठ 147, मुद्रित पृष्ठ 149)। PDF का पाठ मुद्रित "
        "प्रबन्धकम् की जगह प्रनन्धकम् पढ़ता है; बाकी मेल खाता है। संस्कृत और संस्करण की "
        "हिंदी एक-दूसरे से मेल खाती हैं।",
    ),
    (
        "Read from the page image (PDF p. 109, printed p. 111). The PDF text layer reads "
        "ज्योतिविद्या…गणितकायंनतंनवेद्य for ज्योतिर्विद्या…गणितकार्यनर्तनवैद्य and drops the "
        "verse number. The Sanskrit and the edition's Hindi agree; the Hindi does not render "
        "कार्य.",
        "पृष्ठ की छवि से पढ़ा गया (PDF पृष्ठ 109, मुद्रित पृष्ठ 111)। PDF का पाठ "
        "ज्योतिर्विद्या…गणितकार्यनर्तनवैद्य की जगह ज्योतिविद्या…गणितकायंनतंनवेद्य पढ़ता "
        "है और श्लोक की संख्या छोड़ देता है। संस्कृत और संस्करण की हिंदी एक-दूसरे से मेल "
        "खाती हैं; हिंदी में कार्य का अनुवाद नहीं है।",
    ),
    (
        "The edition prints राजपतेर्मुपाश्रयम्, read as राज्यपतेर्नृपाश्रयम्. Its Hindi "
        "differs from its Sanskrit: it gives 'wealth through the king's shelter' to the "
        "Dasha of the eighth lord (अष्टमेश) and names no ninth or tenth lord, which looks "
        "like a line dropped in the Hindi. The Sanskrit order is followed; Pandit Shastri "
        "was asked to decide, and approved the reading as written on 24 Dec 2026. Read from "
        "the page image by the preparer on 2026-12-11; on 25 Dec 2026 Pandit Shastri "
        "approved the method as currently implemented; no page check of his own is recorded. "
        "The statement was drafted by an AI agent from the verse; Pandit Shastri approved it "
        "individually, as written, on 24 Dec 2026.",
        "संस्करण में राजपतेर्मुपाश्रयम् छपा है, जिसे राज्यपतेर्नृपाश्रयम् पढ़ा गया है। "
        "इसकी हिंदी इसके संस्कृत पाठ से अलग है: वह 'राजा के आश्रय से धन' को आठवें भाव के "
        "स्वामी (अष्टमेश) की दशा से जोड़ती है और नौवें या दसवें स्वामी का नाम नहीं लेती, "
        "जिससे लगता है कि हिंदी में एक पंक्ति छूट गई है। संस्कृत का क्रम माना गया है; "
        "पंडित शास्त्री से निर्णय माँगा गया था, और उन्होंने 24 दिसंबर 2026 को यह पाठ "
        "जैसा लिखा है वैसा ही स्वीकृत किया। तैयारकर्ता ने 2026-12-11 को पृष्ठ की छवि से "
        "पढ़ा; 25 दिसंबर 2026 को पंडित शास्त्री ने विधि को, जैसी वह अभी लागू है, स्वीकृत "
        "किया; उनके अपने पृष्ठ-मिलान का कोई अभिलेख नहीं है। कथन का मसौदा एक AI एजेंट ने "
        "श्लोक से तैयार किया; पंडित शास्त्री ने इसे 24 दिसंबर 2026 को अलग से, जैसा लिखा "
        "है वैसा ही, स्वीकृत किया।",
    ),
    (
        "The edition's Hindi agrees: gain in the Dasha of the eleventh lord. Read from the "
        "page image by the preparer on 2026-12-11; on 25 Dec 2026 Pandit Shastri approved "
        "the method as currently implemented; no page check of his own is recorded. The "
        "statement was drafted by an AI agent from the verse; Pandit Shastri approved it "
        "with the review packs, as a whole, on 23 Dec 2026.",
        "संस्करण की हिंदी इससे सहमत है: ग्यारहवें भाव के स्वामी की दशा में लाभ। "
        "तैयारकर्ता ने 2026-12-11 को पृष्ठ की छवि से पढ़ा; 25 दिसंबर 2026 को पंडित "
        "शास्त्री ने विधि को, जैसी वह अभी लागू है, स्वीकृत किया; उनके अपने पृष्ठ-मिलान "
        "का कोई अभिलेख नहीं है। कथन का मसौदा एक AI एजेंट ने श्लोक से तैयार किया; पंडित "
        "शास्त्री ने इसे 23 दिसंबर 2026 को समीक्षा संग्रहों के साथ, समग्र रूप से, "
        "स्वीकृत किया।",
    ),
    (
        "The verse number is printed clearly as ८३. Read from the page image by the preparer "
        "on 2026-12-11; on 25 Dec 2026 Pandit Shastri approved the method as currently "
        "implemented; no page check of his own is recorded. The statement was drafted by an "
        "AI agent from the verse; Pandit Shastri approved it individually, as written, on 24 "
        "Dec 2026.",
        "श्लोक की संख्या साफ़ ८३ छपी है। तैयारकर्ता ने 2026-12-11 को पृष्ठ की छवि से "
        "पढ़ा; 25 दिसंबर 2026 को पंडित शास्त्री ने विधि को, जैसी वह अभी लागू है, स्वीकृत "
        "किया; उनके अपने पृष्ठ-मिलान का कोई अभिलेख नहीं है। कथन का मसौदा एक AI एजेंट ने "
        "श्लोक से तैयार किया; पंडित शास्त्री ने इसे 24 दिसंबर 2026 को अलग से, जैसा लिखा "
        "है वैसा ही, स्वीकृत किया।",
    ),
    (
        "Read from the page image; the PDF text layer drops the first line. The Hindi "
        "rendering's second sentence (मुहूर्त को जानने वाला, टेढ़ा बोलने वाला, धनी और "
        "बुद्धिमान्) has no counterpart in the printed Sanskrit.",
        "पृष्ठ की छवि से पढ़ा गया; PDF का पाठ पहली पंक्ति छोड़ देता है। हिंदी अनुवाद के "
        "दूसरे वाक्य (मुहूर्त को जानने वाला, टेढ़ा बोलने वाला, धनी और बुद्धिमान्) का "
        "मुद्रित संस्कृत में कोई आधार नहीं है।",
    ),
    (
        "Read from the page image (PDF p. 184, printed p. 186). The Hindi renders गर्वसंयुतः "
        "(proud) as 'धर्म से युक्त' (righteous); the Sanskrit is followed. The wealth clause "
        "is the same in both.",
        "पृष्ठ की छवि से पढ़ा गया (PDF पृष्ठ 184, मुद्रित पृष्ठ 186)। हिंदी गर्वसंयुतः "
        "(गर्वीला) को 'धर्म से युक्त' लिखती है; यहाँ संस्कृत को माना गया है। धन वाला अंश "
        "दोनों में समान है।",
    ),
    (
        "Read from the page image; the Sanskrit and the edition's Hindi agree.",
        "पृष्ठ की छवि से पढ़ा गया; संस्कृत और संस्करण की हिंदी एक-दूसरे से मेल खाती हैं।",
    ),
    (
        "Read from the page image (PDF p. 188, printed p. 190). The PDF text layer misreads "
        "the vowel sign of the progeny word in line 1 (ौ for ो) and reads ग्रन्थकेतां for "
        "ग्रन्थकर्ता. The Sanskrit and the edition's Hindi agree; the Hindi omits the last "
        "epithet.",
        "पृष्ठ की छवि से पढ़ा गया (PDF पृष्ठ 188, मुद्रित पृष्ठ 190)। PDF का पाठ पहली "
        "पंक्ति में संतान वाले शब्द की मात्रा ग़लत पढ़ता है (ो की जगह ौ) और ग्रन्थकर्ता "
        "की जगह ग्रन्थकेतां पढ़ता है। संस्कृत और संस्करण की हिंदी एक-दूसरे से मेल खाती "
        "हैं; हिंदी अंतिम विशेषण छोड़ देती है।",
    ),
    (
        "The edition prints मानस्ति तपोधीश, probably for मानस्थित-तपोधीश (placed in the "
        "tenth); its Hindi agrees (दशमस्थित धर्मेश). The earlier project reading 'दशमस्थ "
        "धर्मेशदशा' is not what the page prints. Read from the page image by the preparer on "
        "2026-12-11; on 25 Dec 2026 Pandit Shastri approved the method as currently "
        "implemented; no page check of his own is recorded. The statement was drafted by an "
        "AI agent from the verse; Pandit Shastri approved it with the review packs, as a "
        "whole, on 23 Dec 2026.",
        "संस्करण में मानस्ति तपोधीश छपा है, जो संभवतः मानस्थित-तपोधीश (दसवें में स्थित) "
        "है; इसकी हिंदी सहमत है (दशमस्थित धर्मेश)। परियोजना का पहले का पाठ 'दशमस्थ "
        "धर्मेशदशा' पृष्ठ पर नहीं छपा है। तैयारकर्ता ने 2026-12-11 को पृष्ठ की छवि से "
        "पढ़ा; 25 दिसंबर 2026 को पंडित शास्त्री ने विधि को, जैसी वह अभी लागू है, स्वीकृत "
        "किया; उनके अपने पृष्ठ-मिलान का कोई अभिलेख नहीं है। कथन का मसौदा एक AI एजेंट ने "
        "श्लोक से तैयार किया; पंडित शास्त्री ने इसे 23 दिसंबर 2026 को समीक्षा संग्रहों "
        "के साथ, समग्र रूप से, स्वीकृत किया।",
    ),
    (
        "Read from the page image (PDF p. 191, printed p. 193). The Sanskrit and the "
        "edition's Hindi agree; the Hindi renders चारुकन्या भार्या as 'स्त्री सुंदरी'.",
        "पृष्ठ की छवि से पढ़ा गया (PDF पृष्ठ 191, मुद्रित पृष्ठ 193)। संस्कृत और संस्करण "
        "की हिंदी एक-दूसरे से मेल खाती हैं; हिंदी चारुकन्या भार्या का अर्थ सुंदर पत्नी "
        "देती है।",
    ),
    (
        "Read from the page images (Sanskrit at the foot of PDF p. 184, Hindi at the top of "
        "PDF p. 185). The Hindi renders पटु as विद्वान् (learned).",
        "पृष्ठ की छवि से पढ़ा गया (संस्कृत PDF पृष्ठ 184 के नीचे, हिंदी PDF पृष्ठ 185 के "
        "ऊपर)। हिंदी पटु को विद्वान् लिखती है।",
    ),
    (
        "Read from the page image; the PDF text layer reads भानी for मानी. Sanskrit and "
        "Hindi agree.",
        "पृष्ठ की छवि से पढ़ा गया; PDF का पाठ मानी की जगह भानी पढ़ता है। संस्कृत और "
        "हिंदी एक-दूसरे से मेल खाती हैं।",
    ),
    (
        "Printed तुंगबष्टिस्तनुस्वामी kept as printed (likely misprint; the Hindi reads "
        "'ऊँचे नाक वाला', tall-nosed). The PDF text layer reads तुंगबष्टिस्तनुस्वाधी and "
        "भर्तियुक्तैकचेतसा; the page image shows स्वामी and भक्ति.",
        "मुद्रित तुंगबष्टिस्तनुस्वामी को जैसा छपा है वैसा ही रखा गया है (संभवतः छपाई की "
        "भूल; हिंदी में 'ऊँचे नाक वाला' है)। PDF का पाठ तुंगबष्टिस्तनुस्वाधी और "
        "भर्तियुक्तैकचेतसा पढ़ता है; पृष्ठ की छवि में स्वामी और भक्ति हैं।",
    ),
    (
        "The edition prints बुद्धीश; its Hindi agrees (पंचमेश). The earlier project reading "
        "'पञ्चमेशदशा' is not what the page prints. Read from the page image by the preparer "
        "on 2026-12-11; on 25 Dec 2026 Pandit Shastri approved the method as currently "
        "implemented; no page check of his own is recorded. The statement was drafted by an "
        "AI agent from the verse; Pandit Shastri approved it with the review packs, as a "
        "whole, on 23 Dec 2026.",
        "संस्करण में बुद्धीश छपा है; इसकी हिंदी सहमत है (पंचमेश)। परियोजना का पहले का "
        "पाठ 'पञ्चमेशदशा' पृष्ठ पर नहीं छपा है। तैयारकर्ता ने 2026-12-11 को पृष्ठ की छवि "
        "से पढ़ा; 25 दिसंबर 2026 को पंडित शास्त्री ने विधि को, जैसी वह अभी लागू है, "
        "स्वीकृत किया; उनके अपने पृष्ठ-मिलान का कोई अभिलेख नहीं है। कथन का मसौदा एक AI "
        "एजेंट ने श्लोक से तैयार किया; पंडित शास्त्री ने इसे 23 दिसंबर 2026 को समीक्षा "
        "संग्रहों के साथ, समग्र रूप से, स्वीकृत किया।",
    ),
    (
        "v.6: Bhṛgu (Venus) is the kāraka of the wife (कलत्र), the bow, happiness, music, "
        "poetry, flowers, youth, ornaments, silver, vehicles, … [Hindi: स्त्री, धनुष, सुख, "
        "गीतशास्त्र … के कारक शुक्र हैं।] v.37: the kārakas of the houses from the Lagna "
        "are, in order, Sun, Jupiter, Mars, Moon (Hindi: Mercury), Jupiter, Mars, Venus "
        "(सितः, the seventh), Saturn, Jupiter, Mercury, Jupiter, Saturn. v.33: from Venus "
        "(दैत्येज्य), the seventh house is examined for the wife.",
        "श्लोक 6: भृगु (शुक्र) कलत्र (पत्नी), धनुष, सुख, संगीत, काव्य, पुष्प, यौवन, "
        "आभूषण, चाँदी, वाहन, … के कारक हैं। श्लोक 37: लग्न से भावों के कारक क्रम से "
        "सूर्य, बृहस्पति, मंगल, चंद्रमा (हिंदी में बुध), बृहस्पति, मंगल, शुक्र (सितः, "
        "सातवाँ), शनि, बृहस्पति, बुध, बृहस्पति, शनि हैं। श्लोक 33: शुक्र (दैत्येज्य) से "
        "सातवें भाव को पत्नी के लिए देखा जाता है।",
    ),
    (
        "[The Dasha] of the lord of kings (राजपति, read as the tenth lord) gives wealth "
        "through the king's shelter.",
        "राजाओं के स्वामी (राजपति, जिसे दसवें भाव का स्वामी पढ़ा गया है) की दशा राजा के आश्रय से धन देती है।",
    ),
    (
        "…and [the Dasha] of the lord of the eleventh (लाभ) gives gain.",
        "…और ग्यारहवें (लाभ) भाव के स्वामी की दशा लाभ देती है।",
    ),
    (
        "Likewise, the Dasha of the fifth lord joined with the lord of the tenth (मान) is "
        "also auspicious (शुभ).",
        "इसी प्रकार दसवें (मान) भाव के स्वामी से युक्त पाँचवें भाव के स्वामी की दशा भी मंगलकारी है।",
    ),
    (
        "When the lord of the fifth is in the fourth (the house of the mother), there is "
        "long-lasting happiness from the mother; the native is endowed with prosperity "
        "(Lakshmi), of sound intelligence, and a minister/adviser or else a teacher (guru).",
        "जब पाँचवें भाव का स्वामी चौथे भाव (माता के भाव) में हो, तो माता से लंबे समय का "
        "सुख होता है; जातक समृद्धि (लक्ष्मी) से युक्त, ठोस बुद्धि वाला, और "
        "मंत्री/सलाहकार या फिर शिक्षक (गुरु) होता है।",
    ),
    (
        "The Dasha of the ninth lord (तपोधीश) placed in the tenth (मान) gives राज्य (rule, "
        "authority).",
        "दसवें (मान) भाव में स्थित नौवें भाव के स्वामी (तपोधीश) की दशा राज्य (शासन, अधिकार) देती है।",
    ),
    (
        "When the lord of the fifth is in the seventh, the native is proud/honoured, endowed "
        "with all dharmas, [tall-nosed (per the Hindi)], and devoted with a single-pointed "
        "mind.",
        "जब पाँचवें भाव का स्वामी सातवें में हो, तो जातक मानी/सम्मानित, सभी धर्मों से "
        "युक्त, [हिंदी के अनुसार ऊँची नाक वाला], और एकचित्त भक्ति वाला होता है।",
    ),
    (
        "The Dasha of the lord of the house of intellect (बुद्धीश, the fifth lord) placed in "
        "the tenth house brings prosperity (सम्पत्).",
        "दसवें भाव में स्थित बुद्धि के भाव के स्वामी (बुद्धीश, पाँचवें भाव का स्वामी) की दशा समृद्धि (सम्पत्) लाती है।",
    ),
    (
        "Three verses agree that Venus signifies the wife: it is named कलत्रकारक in its own "
        "kāraka list (v.6), it is the bhāva-kāraka of the seventh house (v.37), and the "
        "seventh from Venus is examined for the wife (v.33). Only कलत्र is drafted for "
        "Marriage; the other Venus terms of v.6 are not marriage terms. The Career "
        "signification term of Venus (सचिवः, 'adviser or counsellor') stays Career only.",
        "तीन श्लोक एकमत हैं कि शुक्र पत्नी का कारक है: अपनी कारक-सूची (श्लोक 6) में इसे "
        "कलत्रकारक कहा गया है, यह सातवें भाव का भाव-कारक है (श्लोक 37), और पत्नी के लिए "
        "शुक्र से सातवाँ भाव देखा जाता है (श्लोक 33)। विवाह के लिए केवल कलत्र का मसौदा "
        "बनाया गया है; श्लोक 6 के शुक्र के अन्य शब्द विवाह के शब्द नहीं हैं। शुक्र का "
        "करियर वाला कारकत्व (सचिवः, 'सलाहकार') केवल करियर का रहता है।",
    ),
    (
        "The verse names लाभ (gain) among the eleventh house's matters; नानावस्तुभव (the "
        "acquisition of various things) points the same way and is not used. Only लाभ is "
        "drafted. वृद्धि is read with पशूनां (the increase of livestock), as the edition's "
        "Hindi does, and is not drafted. पुत्र and जाया (children (पुत्र; the text says "
        "'son'); the wife) are Children and Marriage matters, not wealth terms. The "
        "Career-tagged terms of the eleventh house (लाभ 'gain', वृद्धि 'increase') stay "
        "Career only.",
        "श्लोक ग्यारहवें भाव की बातों में लाभ का नाम लेता है; नानावस्तुभव (अनेक वस्तुओं "
        "की प्राप्ति) भी यही कहता है और प्रयोग नहीं हुआ है। केवल लाभ का मसौदा बनाया गया "
        "है। वृद्धि को संस्करण की हिंदी की तरह पशूनां (पशुधन की बढ़त) के साथ पढ़ा गया है "
        "और उसका मसौदा नहीं बनाया गया। संतान और जाया (पत्नी) संतान और विवाह के विषय हैं, "
        "धन के शब्द नहीं। ग्यारहवें भाव के करियर वाले शब्द (लाभ, वृद्धि) केवल करियर के "
        "रहते हैं।",
    ),
    (
        "Jupiter's own kāraka list (v.5) names धन (wealth) and काञ्चन (gold); the "
        "bhāva-kāraka list (v.37) makes Jupiter the kāraka of the second and the eleventh "
        "houses, the two Wealth houses. Only धन is drafted. स्वकर्म (one's own work) is "
        "closer to Career, children (पुत्र; the text says 'son') to Children; they are not "
        "drafted for Wealth. The Career-tagged Career terms of Jupiter (ज्ञानम्, सचिवः) stay "
        "Career only.",
        "बृहस्पति की अपनी कारक-सूची (श्लोक 5) धन और काञ्चन (सोना) का नाम लेती है; "
        "भाव-कारक सूची (श्लोक 37) बृहस्पति को दूसरे और ग्यारहवें, यानी धन के दोनों भावों "
        "का कारक बनाती है। केवल धन का मसौदा बनाया गया है। स्वकर्म (अपना काम) करियर के "
        "अधिक निकट है और संतान का शब्द संतान के; धन के लिए उनका मसौदा नहीं बनाया गया। "
        "बृहस्पति के करियर वाले शब्द (ज्ञानम्, सचिवः) केवल करियर के रहते हैं।",
    ),
    (
        "सुखेश is the fourth lord; धनस्थिते is the second house; the edition's Hindi agrees. "
        "The only clause that touches property is सर्वसम्पद्युत (endowed with all सम्पद्), "
        "which the Hindi renders 'सभी सम्पत्तियों से युक्त' (with all properties). सम्पद् "
        "also means prosperity or riches, and the verse names no land, house or vehicle, so "
        "confidence is low; Pandit Shastri was asked whether it is a Property or a Wealth "
        "clause, and on 25 Dec 2026 approved it as currently implemented (Property). मानी "
        "(honoured), साहसी (daring), कुहकान्वित (given to trickery; Hindi: इन्द्रजाल करने "
        "वाला), कुटुम्बसंयुत (with his family) and भोगी (enjoying pleasures) are not "
        "property themes; one is a judgement of conduct. None of them is displayed.",
        "सुखेश चौथे भाव का स्वामी है; धनस्थिते दूसरा भाव है; संस्करण की हिंदी सहमत है। "
        "संपत्ति से जुड़ा एकमात्र अंश सर्वसम्पद्युत (सभी सम्पद् से युक्त) है, जिसे हिंदी "
        "'सभी सम्पत्तियों से युक्त' लिखती है। सम्पद् का अर्थ समृद्धि या धन भी है, और "
        "श्लोक किसी भूमि, घर या वाहन का नाम नहीं लेता, इसलिए विश्वास कम है; पंडित "
        "शास्त्री से पूछा गया था कि यह संपत्ति का अंश है या धन का, और 25 दिसंबर 2026 को "
        "उन्होंने इसे, जैसा यह अभी लागू है (संपत्ति), स्वीकृत किया। मानी (सम्मानित), "
        "साहसी, कुहकान्वित (हिंदी: इन्द्रजाल करने वाला), कुटुम्बसंयुत (परिवार सहित) और "
        "भोगी (सुख भोगने वाला) संपत्ति के विषय नहीं हैं; इनमें से एक आचरण पर निर्णय है। "
        "इनमें से कोई नहीं दिखाया गया है।",
    ),
    (
        "The verse names गृह (house, home) among the fourth house's matters, and the "
        "edition's Hindi keeps गृह. Only that term is drafted here. बन्धु (relatives) and "
        "मातृसौख्य (the mother's happiness) are not property terms and are not tagged "
        "Property (JyotAI has no relatives, mother or happiness domain); निधि (treasure; "
        "Hindi: buried wealth) is a wealth matter and is not drafted.",
        "श्लोक चौथे भाव की बातों में गृह (घर) का नाम लेता है, और संस्करण की हिंदी भी गृह "
        "ही रखती है। यहाँ केवल इसी शब्द का मसौदा बनाया गया है। बन्धु (रिश्तेदार) और "
        "मातृसौख्य (माता का सुख) संपत्ति के शब्द नहीं हैं और इन्हें संपत्ति से नहीं "
        "जोड़ा गया है (JyotAI में रिश्तेदार, माता या सुख का अलग क्षेत्र नहीं है); निधि "
        "(कोष; हिंदी में गड़ा हुआ धन) धन का विषय है और उसका मसौदा नहीं बनाया गया।",
    ),
    (
        "The verse names क्षेत्र (in the compound निधिक्षेत्रं), which the edition's Hindi "
        "glosses as खेत (field, farmland); 'fields or land' is displayed. बन्धु (relatives) "
        "and मातृसौख्य (the mother's happiness) are not property terms and are not tagged "
        "Property (JyotAI has no relatives, mother or happiness domain); निधि (treasure; "
        "Hindi: buried wealth) is a wealth matter and is not drafted.",
        "श्लोक क्षेत्र का नाम लेता है (निधिक्षेत्रं समास में), जिसका अर्थ संस्करण की "
        "हिंदी खेत देती है; यहाँ 'खेत या भूमि' दिखाया गया है। बन्धु (रिश्तेदार) और "
        "मातृसौख्य (माता का सुख) संपत्ति के शब्द नहीं हैं और इन्हें संपत्ति से नहीं "
        "जोड़ा गया है (JyotAI में रिश्तेदार, माता या सुख का अलग क्षेत्र नहीं है); निधि "
        "(कोष; हिंदी में गड़ा हुआ धन) धन का विषय है और उसका मसौदा नहीं बनाया गया।",
    ),
    (
        "The verse opens with वाहन (vehicle, conveyance), which the edition's Hindi glosses "
        "as सवारी (a ride, conveyance); 'vehicles' is displayed. बन्धु (relatives) and "
        "मातृसौख्य (the mother's happiness) are not property terms and are not tagged "
        "Property (JyotAI has no relatives, mother or happiness domain); निधि (treasure; "
        "Hindi: buried wealth) is a wealth matter and is not drafted.",
        "श्लोक वाहन से आरंभ होता है, जिसका अर्थ संस्करण की हिंदी सवारी देती है; यहाँ "
        "'वाहन' दिखाया गया है। बन्धु (रिश्तेदार) और मातृसौख्य (माता का सुख) संपत्ति के "
        "शब्द नहीं हैं और इन्हें संपत्ति से नहीं जोड़ा गया है (JyotAI में रिश्तेदार, "
        "माता या सुख का अलग क्षेत्र नहीं है); निधि (कोष; हिंदी में गड़ा हुआ धन) धन का "
        "विषय है और उसका मसौदा नहीं बनाया गया।",
    ),
    (
        "The list opens सत्त्वसद्म…; read as separate members of the compound, सद्म is a "
        "dwelling or house. Confidence is medium: the edition's Hindi renders सत्त्व as ओज "
        "and gives no word for सद्म, and सत्त्वसद्म could also be read together ('abode of "
        "strength'). Only सद्म is drafted in this record.",
        "सूची सत्त्वसद्म… से आरंभ होती है; समास के अलग-अलग पदों के रूप में पढ़ने पर सद्म "
        "का अर्थ निवास या घर है। विश्वास मध्यम है: संस्करण की हिंदी सत्त्व को ओज लिखती "
        "है और सद्म के लिए कोई शब्द नहीं देती, और सत्त्वसद्म को एक साथ ('बल का निवास') "
        "भी पढ़ा जा सकता है। इस अभिलेख में केवल सद्म का मसौदा बनाया गया है।",
    ),
    (
        "Jupiter's own kāraka list (v.5) names गृह (house) next to धन (wealth), and the "
        "edition's Hindi keeps गृह. Only गृह is drafted for Property; धन is the separate "
        "Wealth record. The other Jupiter terms (one's own work, sacrifice, the gods, "
        "children (पुत्र; the text says 'son'), friends) are not property terms. v.37 "
        "(Jupiter as bhāva-kāraka of the 2nd, 5th, 9th and 11th) does not name the 4th house "
        "and is not used here.",
        "बृहस्पति की अपनी कारक-सूची (श्लोक 5) धन के साथ गृह (घर) का नाम लेती है, और "
        "संस्करण की हिंदी भी गृह ही रखती है। संपत्ति के लिए केवल गृह का मसौदा बनाया गया "
        "है; धन का अलग अभिलेख है। बृहस्पति के अन्य शब्द (अपना काम, यज्ञ, देवता, संतान, "
        "मित्र) संपत्ति के शब्द नहीं हैं। श्लोक 37 (बृहस्पति 2रे, 5वें, 9वें और 11वें का "
        "भाव-कारक) 4थे भाव का नाम नहीं लेता और यहाँ प्रयोग नहीं हुआ है।",
    ),
    (
        "Venus's own kāraka list names यान (vehicle, conveyance), which the edition's Hindi "
        "renders सवारी. Only यान is drafted for Property; कलत्र is the separate Marriage "
        "record. The other Venus terms are not property terms.",
        "शुक्र की अपनी कारक-सूची यान (वाहन) का नाम लेती है, जिसे संस्करण की हिंदी सवारी "
        "लिखती है। संपत्ति के लिए केवल यान का मसौदा बनाया गया है; कलत्र का विवाह में अलग "
        "अभिलेख है। शुक्र के अन्य शब्द संपत्ति के शब्द नहीं हैं।",
    ),
    (
        "The Sun's list names क्षेत्र; the edition's Hindi keeps क्षेत्र without a gloss. "
        "Standing next to वन and पर्वत (forests, mountains), it may mean fields or land, or "
        "a region or sacred place, so confidence is medium. Only क्षेत्र is drafted. Because "
        "the reading is medium, the Sun is not one of the kārakas a Property answer lists "
        "(Mars, Jupiter and Venus each have a high-confidence term); Pandit Shastri was "
        "asked, and on 25 Dec 2026 approved this as currently implemented.",
        "सूर्य की सूची क्षेत्र का नाम लेती है; संस्करण की हिंदी क्षेत्र को बिना अर्थ दिए "
        "रखती है। वन और पर्वत के साथ होने से इसका अर्थ खेत या भूमि, या कोई प्रदेश या "
        "पवित्र स्थान हो सकता है, इसलिए विश्वास मध्यम है। केवल क्षेत्र का मसौदा बनाया "
        "गया है। पाठ मध्यम होने से सूर्य उन कारकों में नहीं है जिन्हें संपत्ति का उत्तर "
        "दिखाता है (मंगल, बृहस्पति और शुक्र में से हर एक का उच्च विश्वास वाला शब्द है); "
        "पंडित शास्त्री से पूछा गया था, और 25 दिसंबर 2026 को उन्होंने इसे, जैसा यह अभी "
        "लागू है, स्वीकृत किया।",
    ),
    (
        "Four verses agree that Jupiter signifies children (पुत्र; the text says 'son'): "
        "Jupiter's own kāraka list (v.5); the fixed-kāraka verses, which judge it from "
        "Jupiter (v.30) and from the fifth from Jupiter (v.33, देवेज्यात्पञ्चमे); and the "
        "bhāva-kāraka list (v.37), which makes Jupiter the kāraka of the fifth house. The "
        "reviewer's Sitting 1 verdict (item 16) also names Jupiter and the kāraka of "
        "children. Only this term is drafted for Children, shown with the gloss; धन and गृह "
        "are the separate Wealth and Property records, and the other Jupiter terms are not "
        "children themes. Mars's list (v.3) also has the word inside the compound "
        "सत्त्वसद्मभूमिपुत्र…, which can also be read भूमिपुत्र, an epithet of Mars ('of the "
        "earth'); Mars is not used, which Pandit Shastri approved on 25 Dec 2026 as "
        "currently implemented.",
        "चार श्लोक एकमत हैं कि बृहस्पति संतान का कारक है: बृहस्पति की अपनी कारक-सूची "
        "(श्लोक 5); स्थिर-कारक के श्लोक, जो इसे बृहस्पति से (श्लोक 30) और बृहस्पति से "
        "पाँचवें भाव से (श्लोक 33, देवेज्यात्पञ्चमे) देखते हैं; और भाव-कारक सूची (श्लोक "
        "37), जो बृहस्पति को पाँचवें भाव का कारक बनाती है। समीक्षक का बैठक 1 का निर्णय "
        "(मद 16) भी बृहस्पति और संतान के कारक का नाम लेता है। संतान के लिए केवल इसी शब्द "
        "का मसौदा बनाया गया है; धन और गृह के अलग अभिलेख धन और संपत्ति में हैं, और "
        "बृहस्पति के अन्य शब्द संतान के विषय नहीं हैं। मंगल की सूची (श्लोक 3) में भी यह "
        "शब्द एक समास के भीतर है, जिसे मंगल का विशेषण ('पृथ्वी से उत्पन्न') भी पढ़ा जा "
        "सकता है; मंगल का प्रयोग नहीं हुआ है, और पंडित शास्त्री ने 25 दिसंबर 2026 को "
        "इसे, जैसा यह अभी लागू है, स्वीकृत किया।",
    ),
    (
        "The verse names बुद्धि (in the form बुद्धेः) among the fifth house's matters; the "
        "edition's Hindi renders बुद्धि. Only learning and intelligence are drafted for "
        "Education; प्रबन्ध (composition; it may also mean an arrangement or management) is "
        "not drafted because its reading is uncertain. The admitted signification corpus has "
        "the same word for the 5th house with the same gloss, admitted for Career and tagged "
        "Career only; this record lets an Education answer show it. Pandit Shastri was asked "
        "whether the admitted term may be tagged Education instead, and on 25 Dec 2026 "
        "approved the record as currently implemented.",
        "श्लोक पाँचवें भाव की बातों में बुद्धि (बुद्धेः रूप में) का नाम लेता है; संस्करण "
        "की हिंदी भी बुद्धि लिखती है। शिक्षा के लिए केवल विद्या और बुद्धि का मसौदा बनाया "
        "गया है; प्रबन्ध (रचना; इसका अर्थ व्यवस्था या प्रबंधन भी हो सकता है) का मसौदा "
        "नहीं बनाया गया, क्योंकि उसका पाठ निश्चित नहीं है। स्वीकृत कारकत्व-संग्रह में "
        "5वें भाव के लिए यही शब्द इसी अर्थ के साथ है, जो केवल करियर के लिए स्वीकृत है; "
        "यह अभिलेख उसे शिक्षा के उत्तर में दिखाने देता है। पंडित शास्त्री से पूछा गया था "
        "कि क्या स्वीकृत शब्द को शिक्षा से जोड़ा जाए, और 25 दिसंबर 2026 को उन्होंने "
        "अभिलेख को, जैसा वह अभी लागू है, स्वीकृत किया।",
    ),
    (
        "Mercury's kāraka verse names learning twice, ज्योतिर्विद्या (the science of the "
        "stars) and शिल्पविद्या (the crafts), with गणित (mathematics), and closes "
        "विद्यादिकारको बुधः, 'Mercury, kāraka of learning and the like'; the edition's Hindi "
        "keeps विद्या for both and for mathematics. It is the only kāraka verse that names "
        "learning: Jupiter's (v.5) does not, and Venus's (v.6) names particular arts "
        "(गीतशास्त्र, काव्य). Only learning is drafted for Education; the verse's other "
        "matters are not education themes. Confidence is high that the verse makes Mercury a "
        "kāraka of learning; Pandit Shastri was asked whether it covers learning in general "
        "or the named branches only, and on 25 Dec 2026 approved it as currently implemented "
        "(learning in general).",
        "बुध का कारक-श्लोक विद्या का नाम दो बार लेता है, ज्योतिर्विद्या (ज्योतिष की "
        "विद्या) और शिल्पविद्या (शिल्प की विद्या), साथ में गणित, और विद्यादिकारको बुधः "
        "('विद्या आदि का कारक बुध') पर समाप्त होता है; संस्करण की हिंदी दोनों के लिए और "
        "गणित के लिए विद्या ही रखती है। विद्या का नाम लेने वाला यही एक कारक-श्लोक है: "
        "बृहस्पति का (श्लोक 5) नहीं लेता, और शुक्र का (श्लोक 6) विशेष कलाओं (गीतशास्त्र, "
        "काव्य) का नाम लेता है। शिक्षा के लिए केवल विद्या का मसौदा बनाया गया है; श्लोक "
        "की अन्य बातें शिक्षा के विषय नहीं हैं। इस बात पर विश्वास उच्च है कि श्लोक बुध "
        "को विद्या का कारक बनाता है; पंडित शास्त्री से पूछा गया था कि यह सामान्य विद्या "
        "की बात है या केवल नामित शाखाओं की, और 25 दिसंबर 2026 को उन्होंने इसे, जैसा यह "
        "अभी लागू है (सामान्य विद्या), स्वीकृत किया।",
    ),
    (
        "v.79 continues the list v.78 opens with लग्नेशस्य दशा ('the Dasha of the first "
        "lord') and closes with 'arising from the lords of the houses beginning with the "
        "first'; the edition's Hindi repeats 'in the Dasha of' for the lords it names in "
        "v.79, so the Dasha frame is read as governing the whole verse. लाभ is rendered as "
        "gains or benefits and the question chooses the area (the reviewer's Sitting 2 item "
        "23).",
        "श्लोक 79 उस सूची को आगे बढ़ाता है जो श्लोक 78 में लग्नेशस्य दशा ('पहले भाव के "
        "स्वामी की दशा') से आरंभ होती है, और 'पहले भाव से आरंभ होने वाले भावों के "
        "स्वामियों से उत्पन्न' पर समाप्त होता है; संस्करण की हिंदी श्लोक 79 में नामित "
        "स्वामियों के लिए 'की दशा में' दोहराती है, इसलिए दशा का संदर्भ पूरे श्लोक पर "
        "माना गया है। लाभ का अर्थ प्राप्ति या लाभ किया गया है और क्षेत्र प्रश्न से तय "
        "होता है (समीक्षक की बैठक 2, मद 23)।",
    ),
    (
        "The printed दशाशुभास्यात् can be split as दशा शुभा स्यात् (auspicious) or दशा अशुभा "
        "स्यात् (the opposite). शुभा is read because of तथैव ('likewise', after a first line "
        "that names gains) and because the edition's Hindi says शुभद. The reviewer held this "
        "inference on 2026-11-24 and approved it as written on 24 Dec 2026. शुभ is a "
        "modifier and never Career evidence by itself (Sitting 2 item 21), so no result for "
        "work is stated.",
        "मुद्रित दशाशुभास्यात् को दो तरह से अलग किया जा सकता है: दशा शुभा स्यात् "
        "(मंगलकारी), या इसका उलटा अर्थ। यहाँ शुभा पढ़ा गया है, क्योंकि तथैव ('इसी "
        "प्रकार') लाभ बताने वाली पहली पंक्ति के बाद आता है और संस्करण की हिंदी शुभद "
        "लिखती है। समीक्षक ने 2026-11-24 को इस निष्कर्ष को रोका था और 24 दिसंबर 2026 को "
        "इसे जैसा लिखा है वैसा ही स्वीकृत किया। यह शब्द केवल विशेषण है और अपने आप में "
        "करियर का साक्ष्य नहीं (बैठक 2, मद 21), इसलिए काम का कोई परिणाम नहीं बताया गया "
        "है।",
    ),
    (
        "The fifth house is read for intelligence and learning; the verse names सुबुद्धि "
        "(sound intelligence) and two roles that rest on learning, सचिव (adviser) and गुरु "
        "(teacher). That is why the rule is proposed for Education rather than Career. The "
        "mother-comfort and prosperity clauses are kept in the displayed statement, not "
        "dropped. The edition's Hindi rendering continues with qualities (knowing muhurta, "
        "crooked speech, wealthy) that are not in the Sanskrit of v.37; they are treated as "
        "a carry-over and not used.",
        "पाँचवाँ भाव बुद्धि और विद्या के लिए पढ़ा जाता है; श्लोक सुबुद्धि (ठोस बुद्धि) "
        "और विद्या पर टिकी दो भूमिकाओं, सचिव (सलाहकार) और गुरु (शिक्षक), का नाम लेता है। "
        "इसीलिए यह नियम करियर के बजाय शिक्षा के लिए प्रस्तावित है। माता के सुख और "
        "समृद्धि वाले अंश दिखाए गए कथन में रखे गए हैं, छोड़े नहीं गए। संस्करण की हिंदी "
        "में आगे ऐसे गुण (मुहूर्त जानना, टेढ़ा बोलना, धनी) हैं जो श्लोक 37 की संस्कृत "
        "में नहीं हैं; उन्हें किसी दूसरी जगह से आया माना गया है और उनका प्रयोग नहीं हुआ "
        "है।",
    ),
    (
        "धनगे (in the house of wealth) is the second house. The wealth clause is धनवान् "
        "(wealthy); it is the only clause displayed. गर्वसंयुत (proud), the number of wives "
        "and the clause about children (पुत्र; the text says 'son') are not wealth themes "
        "and are not displayed.",
        "धनगे (धन के भाव में) दूसरा भाव है। धन वाला अंश धनवान् है; केवल वही दिखाया गया "
        "है। गर्वसंयुत (गर्वीला), पत्नियों की संख्या और संतान वाला अंश धन के विषय नहीं "
        "हैं और नहीं दिखाए गए हैं।",
    ),
    (
        "दशमे is the tenth house. The wealth clause is in the compound बहुदारधनैर्युक्तः "
        "(endowed with many wives and wealth); only 'wealth (धन)' is displayed. Confidence "
        "is medium: बहु may qualify both wives and wealth ('much wealth'); the statement "
        "claims no amount. कामी, मानी, पण्डित (lustful, honoured, learned), the wives and "
        "the clause about children (पुत्र; the text says 'son') are not wealth themes and "
        "are not displayed.",
        "दशमे दसवाँ भाव है। धन वाला अंश बहुदारधनैर्युक्तः (अनेक पत्नियों और धन से युक्त) "
        "समास में है; केवल 'धन' दिखाया गया है। विश्वास मध्यम है: बहु पत्नियों और धन "
        "दोनों का विशेषण हो सकता है ('बहुत धन'); कथन कोई राशि नहीं बताता। कामी, मानी, "
        "पण्डित, पत्नियों और संतान वाला अंश धन के विषय नहीं हैं और नहीं दिखाए गए हैं।",
    ),
    (
        "The verse names the fifth lord in the ninth (नवमे) or the tenth (कर्मे) house; the "
        "edition's Hindi agrees. The progeny clause is पुत्रो भूपसमो, children (पुत्र; the "
        "text says 'son') compared to a king; it is the only clause displayed, with the "
        "gloss. The second line (an author, renowned, 'the lamp of the family') may describe "
        "the child, as the Hindi reads it, or the native; its last epithet can hint at a "
        "child's sex, so the line is not displayed and the source verse is held in the app "
        "(in full in the review pack). Confidence is medium for that reason and because the "
        "verse does not say whether children will come; the statement says so.",
        "श्लोक पाँचवें भाव के स्वामी को नौवें (नवमे) या दसवें (कर्मे) भाव में बताता है; "
        "संस्करण की हिंदी सहमत है। संतान वाला अंश संतान की तुलना राजा से करता है; केवल "
        "वही अंश दिखाया गया है। दूसरी पंक्ति (ग्रंथकार, प्रसिद्ध, 'कुल का दीपक') हिंदी "
        "के अनुसार बच्चे का वर्णन हो सकती है, या जातक का; उसका अंतिम विशेषण बच्चे के "
        "लिंग का संकेत दे सकता है, इसलिए वह पंक्ति नहीं दिखाई गई है और मूल श्लोक ऐप में "
        "रोका गया है (समीक्षा संग्रह में पूरा है)। इसी कारण, और इसलिए भी कि श्लोक यह "
        "नहीं कहता कि संतान आएगी या नहीं, विश्वास मध्यम है; कथन यही कहता है।",
    ),
    (
        "The verse names the Dasha of the ninth lord and its placement in the tenth. राज्य "
        "is rendered as authority, office or status (the reviewer's Sitting 2 items 2, 20 "
        "and 23), never as a government job.",
        "श्लोक नौवें भाव के स्वामी की दशा और दसवें में उसकी स्थिति का नाम लेता है। राज्य "
        "का अर्थ अधिकार, पद या प्रतिष्ठा किया गया है (समीक्षक की बैठक 2, मद 2, 20 और "
        "23), कभी सरकारी नौकरी नहीं।",
    ),
    (
        "The central term is सर्वधनाधिप (master of every kind of wealth), so the rule is "
        "proposed for Wealth. The other clauses (virtues, honour, joy) are kept in the "
        "displayed statement. The verse gives no amount, source or timing of wealth, and the "
        "rule claims none.",
        "मुख्य शब्द सर्वधनाधिप (हर प्रकार के धन का स्वामी) है, इसलिए यह नियम धन के लिए "
        "प्रस्तावित है। अन्य अंश (गुण, सम्मान, आनंद) दिखाए गए कथन में रखे गए हैं। श्लोक "
        "धन की कोई राशि, स्रोत या समय नहीं बताता, और नियम भी ऐसा कोई दावा नहीं करता।",
    ),
    (
        "सर्वधर्मसमन्वित (endowed with every dharma) and भक्तियुक्तैकचेतसा (single-minded "
        "devotion) are religious and devotional qualities, so the rule is proposed for "
        "Spirituality. The physical description (ऊँचे नाक वाला in the Hindi) is not a "
        "spirituality theme and is not displayed. Confidence is low because line 2 is "
        "uncertain: the printed तुंगबष्टि looks like a misprint, and तनुस्वामी could be read "
        "as a second condition involving the Lagna lord. If it is a condition, this "
        "formalization (fifth lord in the seventh only) is incomplete.",
        "सर्वधर्मसमन्वित (हर धर्म से युक्त) और भक्तियुक्तैकचेतसा (एकचित्त भक्ति) धार्मिक "
        "और भक्ति के गुण हैं, इसलिए यह नियम आध्यात्मिकता के लिए प्रस्तावित है। शरीर का "
        "वर्णन (हिंदी में ऊँचे नाक वाला) आध्यात्मिकता का विषय नहीं है और नहीं दिखाया गया "
        "है। विश्वास कम है क्योंकि दूसरी पंक्ति निश्चित नहीं है: मुद्रित तुंगबष्टि छपाई "
        "की भूल लगती है, और तनुस्वामी को लग्न के स्वामी से जुड़ी दूसरी शर्त भी पढ़ा जा "
        "सकता है। यदि वह शर्त है, तो नियम का यह रूप (केवल पाँचवें का स्वामी सातवें में) "
        "अधूरा है।",
    ),
    (
        "The verse names the Dasha of the fifth lord and its placement in the tenth. सम्पत् "
        "is rendered as prosperity, wealth or resources (the reviewer's Sitting 2 item 23).",
        "श्लोक पाँचवें भाव के स्वामी की दशा और दसवें में उसकी स्थिति का नाम लेता है। "
        "सम्पत् का अर्थ समृद्धि, धन या साधन किया गया है (समीक्षक की बैठक 2, मद 23)।",
    ),
    (
        "The Ruchaka native ... is very enthusiastic, has spotless lustre ... is "
        "discriminating ... The Bhadra native ... is learned in all respects ... is well "
        "versed in Shastras ... is protector of his family. The Hamsa native ... has a "
        "handsome appearance ... sharp intelligence ... The Malavya native ... is lustrous, "
        "like Candr ... He lives happily ... The Sasa native ... is valorous ... He is wise "
        "and enjoys wandering in forests and mountains.",
        "अंग्रेज़ी अनुवाद का हिंदी रूप: रुचक योग वाला ... बहुत उत्साही, निर्मल कांति "
        "वाला ... विवेकशील कहा गया है ... भद्र योग वाला ... सब प्रकार से विद्वान ... "
        "शास्त्रों का ज्ञाता ... अपने परिवार का रक्षक कहा गया है। हंस योग वाला ... सुंदर "
        "रूप ... और तीक्ष्ण बुद्धि वाला कहा गया है ... मालव्य योग वाला ... चंद्रमा जैसी "
        "कांति वाला कहा गया है ... वह सुख से रहता है ... शश योग वाला ... पराक्रमी कहा "
        "गया है ... वह बुद्धिमान है और वनों और पर्वतों में घूमने का आनंद लेता है।",
    ),
    (
        "When Mangal, Budh, Guru, Sukr and Sani, being in their own, or exaltation Rasi, be "
        "in Kendra to Lagn, they give rise to Ruchaka, Bhadra, Hamsa, Malavya and Sasa Yogas.",
        "अंग्रेज़ी अनुवाद का हिंदी रूप: जब मंगल, बुध, बृहस्पति, शुक्र और शनि अपनी राशि "
        "या उच्च राशि में होकर लग्न से केंद्र में हों, तो वे क्रम से रुचक, भद्र, हंस, "
        "मालव्य और शश योग बनाते हैं।",
    ),
)
EVIDENCE_TEXTS: Final[dict[str, str]] = {item[0]: item[1] for item in TEXTS}

# The signification terms of the approved corpus, as a period's themes line lists them.
TERMS: Final[dict[str, str]] = {
    "head, authority or governing role": "प्रमुख, अधिकार या संचालन की भूमिका",
    "leader": "नेता",
    "courage": "साहस",
    "speech": "वाणी",
    "heir, successor or senior/deputy role": "उत्तराधिकारी या वरिष्ठ/उप भूमिका",
    "knowledge": "ज्ञान",
    "adviser or counsellor": "सलाहकार या परामर्शदाता",
    "service": "सेवा",
    "forces, personnel or organized workforce": "सेना, कर्मचारी या संगठित कार्यबल",
    "conduct": "आचरण",
    "wealth": "धन",
    "courage, initiative or enterprise": "साहस, पहल या उद्यम",
    "employees or staff": "कर्मचारी या सहयोगी",
    "instruction or counsel": "शिक्षण या परामर्श",
    "learning": "विद्या",
    "intellect": "बुद्धि",
    "adversaries, opposition, competition": "प्रतिपक्ष, असहमति, प्रतिस्पर्धा",
    "trade or business": "व्यापार या व्यवसाय",
    "fortune": "भाग्य",
    "dharma": "धर्म",
    "authority or office": "अधिकार या पद",
    "honour or status": "सम्मान या प्रतिष्ठा",
    "gain": "लाभ",
    "increase": "वृद्धि",
    "expenditure": "धन का उपयोग",
}
_LONGEST_FIRST: Final = sorted(TERMS, key=len, reverse=True)


def terms_hindi(text: str) -> str | None:
    """The Hindi of a list of signification terms ("fortune, dharma"), or None."""
    found: list[str] = []
    rest = text
    while rest:
        term = next((t for t in _LONGEST_FIRST if rest == t or rest.startswith(f"{t}, ")), None)
        if term is None:
            return None
        found.append(TERMS[term])
        rest = rest[len(term) :].removeprefix(", ")
    return ", ".join(found)


_REFERENCE: Final[tuple[tuple[re.Pattern[str], str], ...]] = tuple(
    (re.compile(pattern), hindi)
    for pattern, hindi in (
        (r" \([A-Z][a-z]+-phala\)", ""),
        (r"\bvv\. (\d+) and (\d+)", r"श्लोक \1 और \2"),
        (r"\b(?:verse |v\. ?)(\d+)", r"श्लोक \1"),
        (r"\(first line\)", "(पहली पंक्ति)"),
        (r"\(second line\)", "(दूसरी पंक्ति)"),
        (r"\bHindi PDF p\. (\d+)", r"हिंदी PDF पृष्ठ \1"),
        (r"\bPDF p\. (\d+)", r"PDF पृष्ठ \1"),
        (r"\bprinted p\. (\d+)", r"मुद्रित पृष्ठ \1"),
        (r"\bCorroboration:", "पुष्टि:"),
        (r"\bHindi:", "हिंदी:"),
    )
)
REFERENCE_WORDS: Final[tuple[tuple[str, str], ...]] = (
    ("verse {NUM}", "श्लोक {NUM}"),
    ("vv. {NUM} and {NUM}", "श्लोक {NUM} और {NUM}"),
    ("first line", "पहली पंक्ति"),
    ("second line", "दूसरी पंक्ति"),
    ("Hindi PDF p. {NUM}", "हिंदी PDF पृष्ठ {NUM}"),
    ("printed p. {NUM}", "मुद्रित पृष्ठ {NUM}"),
    ("Corroboration:", "पुष्टि:"),
)
"""The words of a page reference, for the review sheet."""
_ID_PREFIX: Final = re.compile(r"^[\w.@-]*[.@][\w.@-]*: ")
_LATIN: Final = re.compile(r"[A-Za-z]")


def reference_hindi(text: str) -> str | None:
    """The Hindi of a page reference, or of a quotation already in Sanskrit and Hindi; None if
    any other English word stands in it.  The words of the source itself are quoted as printed."""
    if not re.search(r"[\u0900-\u097f]", text):
        return None
    said = text
    for pattern, hindi in _REFERENCE:
        said = pattern.sub(hindi, said)
    words = _ID_PREFIX.sub("", said).replace("PDF", "")
    return None if said == text or _LATIN.search(words) else said
