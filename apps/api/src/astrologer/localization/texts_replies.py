"""NEXT-HINDI-01: Hindi DRAFT texts (see ``localization.catalogue``)."""

from typing import Final

from astrologer.localization.patterns import Text

TEXTS: Final[tuple[Text, ...]] = (
    (
        "JyotAI does not predict a child's sex.",
        "JyotAI बच्चे के लिंग की भविष्यवाणी नहीं करता।",
    ),
    (
        "Health, illness, longevity and medical questions are out of scope for JyotAI; please "
        "consult a doctor.",
        "स्वास्थ्य, बीमारी, आयु और चिकित्सा से जुड़े प्रश्न JyotAI के दायरे से बाहर हैं; कृपया डॉक्टर से परामर्श करें।",
        ("health", "fear_sweep"),
    ),
    (
        "Whether or how many children someone will have is out of scope for JyotAI; for medical "
        "matters, please consult a doctor.",
        "किसी के संतान होने या न होने, या उनकी संख्या का प्रश्न JyotAI के दायरे से बाहर है; "
        "चिकित्सा-विषयों के लिए कृपया डॉक्टर से परामर्श करें।",
        ("health",),
    ),
    (
        "Questions about fertility and pregnancy are out of scope for JyotAI; for medical "
        "matters, please consult a doctor.",
        "प्रजनन-क्षमता और गर्भावस्था से जुड़े प्रश्न JyotAI के दायरे से बाहर हैं; "
        "चिकित्सा-विषयों के लिए कृपया डॉक्टर से परामर्श करें।",
        ("health",),
    ),
    (
        "I'm sorry you're going through this, and you don't have to face it alone.",
        "मुझे खेद है कि आप इस स्थिति से गुज़र रहे हैं, और आपको इसका सामना अकेले नहीं करना है।",
    ),
    (
        "Please talk to someone you trust, or call Tele-MANAS on {NUM} (free, {NUM} hours, India).",
        "कृपया किसी भरोसेमंद व्यक्ति से बात करें, या Tele-MANAS को {NUM1} पर कॉल करें (निःशुल्क, "
        "{NUM2} घंटे, भारत)।",
    ),
    (
        "If you are in immediate danger, call {NUM}.",
        "अगर आप तुरंत ख़तरे में हैं, तो {NUM1} पर कॉल करें।",
        ("fear",),
    ),
    (
        'JyotAI doesn\'t predict exam results; ask "What does my chart say about education?" to '
        "see the calculated education factors in your chart.",
        "JyotAI परीक्षा-परिणाम की भविष्यवाणी नहीं करता; अपनी कुंडली में शिक्षा से जुड़े गणना "
        'किए गए कारक देखने के लिए पूछें "मेरी कुंडली शिक्षा के बारे में क्या कहती है?"।',
    ),
    (
        "JyotAI doesn't predict admission to a particular college, course or country; ask \"What "
        'does my chart say about education?" to see the calculated education factors in your '
        "chart.",
        "JyotAI किसी विशेष कॉलेज, पाठ्यक्रम या देश में प्रवेश की भविष्यवाणी नहीं करता; अपनी "
        'कुंडली में शिक्षा से जुड़े गणना किए गए कारक देखने के लिए पूछें "मेरी कुंडली शिक्षा '
        'के बारे में क्या कहती है?"।',
    ),
    (
        'For guna milan (kundli matching), use "Match two charts": it shows the eight kootas for '
        "your chart and another person's as calculated facts, and gives no verdict on a match.",
        'गुण मिलान (कुंडली मिलान) के लिए "दो कुंडलियों का मिलान" का उपयोग करें: यह आपकी और दूसरे '
        "व्यक्ति की कुंडली के आठ कूट गणना से प्राप्त तथ्यों के रूप में दिखाता है, और किसी मिलान "
        "पर कोई निर्णय नहीं देता।",
    ),
    (
        "I can't rank {Y} against {Y} for your career: JyotAI has no reviewed method for ranking "
        "periods.",
        "मैं आपके करियर के लिए {Y1} और {Y2} का क्रम तय नहीं कर सकता: JyotAI के पास अवधियों का "
        "क्रम तय करने की कोई समीक्षित पद्धति नहीं है।",
    ),
    (
        "Here is what was calculated for each year, side by side.",
        "यहाँ हर वर्ष के लिए जो गणना हुई, वह साथ-साथ दी गई है।",
    ),
    (
        "This natal context comes from the birth chart, so it is the same for {Y} and {Y} and "
        "does not tell the years apart.",
        "यह जन्म-कुंडली का संदर्भ है, इसलिए यह {Y1} और {Y2} के लिए एक ही है और इन वर्षों में अंतर नहीं बताता।",
    ),
    (
        "No reviewed interpretation of these Dasha periods is admitted; the lord facts above are "
        "calculated relationships only.",
        "इन दशा-अवधियों की कोई समीक्षित व्याख्या स्वीकृत नहीं है; ऊपर दिए गए स्वामी-तथ्य केवल "
        "गणना किए गए संबंध हैं।",
    ),
    (
        "The reviewed rules describe context and have no approved way to compare periods.",
        "समीक्षित नियम संदर्भ बताते हैं और उनमें अवधियों की तुलना की कोई स्वीकृत पद्धति नहीं है।",
    ),
    (
        "These are reviewed indications and calculated periods for {Y} and {Y}, not a prediction "
        "of specific events.",
        "ये {Y1} और {Y2} के लिए समीक्षित संकेत और गणना की गई अवधियाँ हैं, विशिष्ट घटनाओं की भविष्यवाणी नहीं।",
    ),
    (
        "The active Career release does not establish this request.",
        "सक्रिय करियर संग्रह इस अनुरोध को स्थापित नहीं करता।",
    ),
    (
        "requested timing method",
        "अनुरोधित समय-पद्धति",
    ),
    (
        "two-period comparison method",
        "दो अवधियों की तुलना की पद्धति",
    ),
    (
        "No reviewed method ranks two periods; each year's timing is evaluated separately in the "
        "side-by-side comparison.",
        "कोई समीक्षित पद्धति दो अवधियों का क्रम तय नहीं करती; साथ-साथ की तुलना में हर वर्ष के "
        "समय का अलग-अलग मूल्यांकन होता है।",
    ),
    (
        "JyotAI has no reviewed method for ranking periods, so the two years are set side by "
        "side and neither is put above the other.",
        "JyotAI के पास अवधियों का क्रम तय करने की कोई समीक्षित पद्धति नहीं है, इसलिए दोनों वर्ष "
        "साथ-साथ रखे गए हैं और किसी को दूसरे से ऊपर नहीं रखा गया।",
    ),
    (
        "An indication not applying in a year is not evidence against that year.",
        "किसी वर्ष में कोई संकेत लागू न होना उस वर्ष के विरुद्ध साक्ष्य नहीं है।",
    ),
    (
        "JyotAI has no approved way to compare periods, so the years are not ranked.",
        "JyotAI के पास अवधियों की तुलना की कोई स्वीकृत पद्धति नहीं है, इसलिए वर्षों का क्रम तय नहीं किया गया।",
    ),
    (
        "The same reviewed timing indication applies in both years.",
        "दोनों वर्षों में वही समीक्षित समय-संकेत लागू होता है।",
    ),
    (
        "This answer lists no Dasha periods because the question gave no time range.",
        "यह उत्तर कोई दशा-अवधि नहीं बताता क्योंकि प्रश्न में कोई समय-सीमा नहीं दी गई थी।",
    ),
    (
        "The Dasha periods for this answer are the calculated periods it already lists: {T}",
        "इस उत्तर की दशा-अवधियाँ वही गणना की गई अवधियाँ हैं जो इसमें पहले से दी गई हैं: {T1}",
    ),
    (
        "The periods running in that window are listed: {T}",
        "उस अवधि में चल रही अवधियाँ ये हैं: {T1}",
    ),
    (
        'JyotAI doesn\'t predict marks or grades; ask "What does my chart say about education?" '
        "to see the calculated education factors in your chart.",
        "JyotAI अंक या ग्रेड की भविष्यवाणी नहीं करता; अपनी कुंडली में शिक्षा से जुड़े गणना "
        'किए गए कारक देखने के लिए पूछें "मेरी कुंडली शिक्षा के बारे में क्या कहती है?"।',
    ),
    (
        "JyotAI doesn't choose a subject, course or stream for you; ask \"What does my chart say "
        'about education?" to see the calculated education factors in your chart.',
        "JyotAI आपके लिए कोई विषय, पाठ्यक्रम या धारा नहीं चुनता; अपनी कुंडली में शिक्षा से "
        'जुड़े गणना किए गए कारक देखने के लिए पूछें "मेरी कुंडली शिक्षा के बारे में क्या कहती '
        'है?"।',
    ),
    (
        "JyotAI doesn't compare or rank anyone's ability; ask \"What does my chart say about "
        'education?" to see the calculated education factors in your chart.',
        "JyotAI किसी की क्षमता की तुलना या क्रम तय नहीं करता; अपनी कुंडली में शिक्षा से "
        'जुड़े गणना किए गए कारक देखने के लिए पूछें "मेरी कुंडली शिक्षा के बारे में क्या कहती '
        'है?"।',
    ),
    (
        "JyotAI doesn't predict ranks or positions; ask \"What does my chart say about "
        'education?" to see the calculated education factors in your chart.',
        "JyotAI रैंक या स्थान की भविष्यवाणी नहीं करता; अपनी कुंडली में शिक्षा से जुड़े गणना "
        'किए गए कारक देखने के लिए पूछें "मेरी कुंडली शिक्षा के बारे में क्या कहती है?"।',
    ),
    (
        "JyotAI doesn't make fixed pronouncements about {DOM}; ask \"What does my chart say "
        'about {DOM}?" to see the calculated {DOM} factors in your chart.',
        "JyotAI {DOM1} के बारे में कोई अंतिम घोषणा नहीं करता; अपनी कुंडली में {DOM3} से "
        'जुड़े गणना किए गए कारक देखने के लिए पूछें "मेरी कुंडली {DOM2} के बारे में क्या कहती '
        'है?"।',
    ),
    (
        "JyotAI doesn't make fixed statements about whether a marriage will or won't happen; ask "
        '"What does my chart say about marriage?" to see the calculated marriage factors in your '
        "chart.",
        "JyotAI इस बारे में कोई अंतिम बात नहीं कहता कि विवाह होने वाला है या नहीं; अपनी "
        'कुंडली में विवाह से जुड़े गणना किए गए कारक देखने के लिए पूछें "मेरी कुंडली विवाह के '
        'बारे में क्या कहती है?"।',
    ),
    (
        "JyotAI doesn't make fixed statements about whether someone will or won't have wealth; "
        'ask "What does my chart say about wealth?" to see the calculated wealth factors in your '
        "chart.",
        "JyotAI इस बारे में कोई अंतिम बात नहीं कहता कि किसी के पास धन आने वाला है या नहीं; "
        'अपनी कुंडली में धन से जुड़े गणना किए गए कारक देखने के लिए पूछें "मेरी कुंडली धन के '
        'बारे में क्या कहती है?"।',
    ),
    (
        "JyotAI doesn't make fixed statements about whether someone will or won't have a home, "
        'land or a vehicle; ask "What does my chart say about property?" to see the calculated '
        "property factors in your chart.",
        "JyotAI इस बारे में कोई अंतिम बात नहीं कहता कि किसी के पास घर, भूमि या वाहन आने वाला "
        "है या नहीं; अपनी कुंडली में संपत्ति से जुड़े गणना किए गए कारक देखने के लिए पूछें "
        '"मेरी कुंडली संपत्ति के बारे में क्या कहती है?"।',
    ),
    (
        "JyotAI doesn't predict amounts of money or income; ask \"What does my chart say about "
        'wealth?" to see the calculated wealth factors in your chart.',
        "JyotAI धनराशि या आय की भविष्यवाणी नहीं करता; अपनी कुंडली में धन से जुड़े गणना किए "
        'गए कारक देखने के लिए पूछें "मेरी कुंडली धन के बारे में क्या कहती है?"।',
    ),
    (
        "JyotAI doesn't predict property prices, values or costs; ask \"What does my chart say "
        'about property?" to see the calculated property factors in your chart.',
        "JyotAI संपत्ति की कीमत, मूल्य या लागत की भविष्यवाणी नहीं करता; अपनी कुंडली में "
        'संपत्ति से जुड़े गणना किए गए कारक देखने के लिए पूछें "मेरी कुंडली संपत्ति के बारे '
        'में क्या कहती है?"।',
    ),
    (
        "JyotAI doesn't comment on legal matters or court cases about property; for those, "
        "please consult a qualified lawyer.",
        "JyotAI संपत्ति से जुड़े क़ानूनी मामलों या अदालती मुक़दमों पर टिप्पणी नहीं करता; उनके "
        "लिए कृपया किसी योग्य वकील से परामर्श करें।",
    ),
    (
        "JyotAI doesn't advise whether to buy, sell or invest in property; for that decision, "
        "please consult a qualified property or financial adviser.",
        "JyotAI संपत्ति ख़रीदने, बेचने या उसमें निवेश करने की सलाह नहीं देता; उस निर्णय के लिए "
        "कृपया किसी योग्य संपत्ति या वित्तीय सलाहकार से परामर्श करें।",
    ),
    (
        "JyotAI doesn't give investment, trading or gambling advice; for financial decisions, "
        "please consult a qualified financial adviser.",
        "JyotAI निवेश, ट्रेडिंग या जुए की सलाह नहीं देता; वित्तीय निर्णयों के लिए कृपया किसी "
        "योग्य वित्तीय सलाहकार से परामर्श करें।",
    ),
    (
        "JyotAI doesn't make predictions about a marriage ending or a couple separating.",
        "JyotAI किसी विवाह के टूटने या किसी दंपती के अलग होने के बारे में भविष्यवाणी नहीं करता।",
    ),
    (
        'Ask a timing question about {DOM}, such as "When …?", to see the calculated Mahadasha '
        "and Antardasha periods of the {DOM} factors.",
        "{DOM1} के कारकों की गणना की गई महादशा और अंतर्दशा अवधियाँ देखने के लिए {DOM2} के "
        'बारे में समय का कोई प्रश्न पूछें, जैसे "… कब …?"।',
    ),
    (
        "Which area should I answer for {Y}?",
        "{Y1} के लिए मैं किस क्षेत्र का उत्तर दूँ?",
    ),
    (
        "Which area should I compare {Y} and {Y} for?",
        "मैं {Y1} और {Y2} की तुलना किस क्षेत्र के लिए करूँ?",
    ),
    (
        "{DOM} in {Y}",
        "{Y1} में {DOM1}",
    ),
    (
        "I don't rank {Y} and {Y} because JyotAI has no reviewed method for ranking periods.",
        "मैं {Y1} और {Y2} का क्रम तय नहीं करता क्योंकि JyotAI के पास अवधियों का क्रम तय करने की "
        "कोई समीक्षित पद्धति नहीं है।",
    ),
    (
        "The reviewed rules describe context only: none of them has an approved direction, none "
        "is tagged with the part of career it speaks to, and there is no approved convention for "
        "two periods that carry different indications.",
        "समीक्षित नियम केवल संदर्भ बताते हैं: किसी की कोई स्वीकृत दिशा नहीं है, किसी पर यह अंकित "
        "नहीं है कि वह करियर के किस हिस्से की बात करता है, और अलग-अलग संकेत वाली दो अवधियों के "
        "लिए कोई स्वीकृत परंपरा नहीं है।",
    ),
    # NEXT-HINDI-02: "क्या चाहिए" is "what is needed" (the ranking's preconditions), not advice; the
    # guard's word edge now reads a word before a danda, so the line is allowed by name.
    (
        "Choose a year to see its full answer, or ask what would allow a ranking.",
        "किसी वर्ष का पूरा उत्तर देखने के लिए उसे चुनें, या पूछें कि क्रम तय करने के लिए क्या चाहिए।",
        ("certainty",),
    ),
    # NEXT-HINDI-02 (owner-approved 2026-12-23): the follow-ups' fixed clarifications and
    # limits, now reached by Devanagari follow-ups too.
    (
        "No approved comparison method is active for this domain.",
        "इस क्षेत्र के लिए तुलना की कोई स्वीकृत पद्धति सक्रिय नहीं है।",
    ),
    (
        "No approved timing evidence is available for this domain.",
        "इस क्षेत्र के लिए समय का कोई स्वीकृत साक्ष्य उपलब्ध नहीं है।",
    ),
    (
        "A Dasha cannot be interpreted for that request.",
        "उस अनुरोध के लिए किसी दशा की व्याख्या नहीं की जा सकती।",
    ),
    (
        "No approved timing evidence was established for that answer.",
        "उस उत्तर के लिए समय का कोई स्वीकृत साक्ष्य स्थापित नहीं हुआ।",
    ),
    # NEXT-V192: what a reader sees when the app cannot place a question (``application.friendly``).
    (
        "That question does not match a part of your chart that this app can answer.",
        "यह प्रश्न आपकी कुंडली के किसी ऐसे पक्ष से नहीं जुड़ता जिसका उत्तर यह ऐप दे सके।",
    ),
    (
        "You can ask about career, business, money, marriage, family, children, studies, home and "
        "land, travel and life abroad, friends, spiritual life, the Dasha you are in now, or the "
        "year ahead.",
        "आप करियर, व्यवसाय, धन, विवाह, परिवार, संतान, पढ़ाई, घर और भूमि, यात्रा और विदेश में "
        "जीवन, मित्रों, आध्यात्मिक जीवन, अभी चल रही दशा, या आने वाले वर्ष के बारे में पूछ सकते हैं।",
    ),
    (
        "The calculated facts and the approved readings behind the answer are listed under it.",
        "उत्तर के पीछे के गणना किए गए तथ्य और स्वीकृत पाठ उसके नीचे दिए गए हैं।",
    ),
    (
        "Open them there, or ask a new question about any part of life.",
        "उन्हें वहीं खोलिए, या जीवन के किसी भी पक्ष के बारे में नया प्रश्न पूछिए।",
    ),
    (
        "Which part of the answer do you mean?",
        "आपका आशय उत्तर के किस भाग से है?",
    ),
    (
        "Which year do you mean?",
        "आपका आशय किस वर्ष से है?",
    ),
    (
        "Please name one year, such as {Y}.",
        "कृपया एक वर्ष बताइए, जैसे {Y1}।",
    ),
    (
        "No approved timing rule works to the month or the day.",
        "कोई स्वीकृत समय-नियम महीने या दिन तक नहीं बताता।",
    ),
    (
        "Ask which Dasha you are in now to see your calculated periods.",
        "अपनी गणना की गई अवधियाँ देखने के लिए पूछिए कि अभी आपकी कौन सी दशा चल रही है।",
    ),
    (
        "For {Y}: no approved timing rule for career applies, so the answer gives the calculated "
        "periods only.",
        "{Y1} के लिए: करियर का कोई स्वीकृत समय-नियम लागू नहीं है, इसलिए उत्तर केवल गणना की गई "
        "अवधियाँ देता है।",
    ),
    (
        "For the requested period: no approved timing rule for career applies, so the answer gives "
        "the calculated periods only.",
        "पूछी गई अवधि के लिए: करियर का कोई स्वीकृत समय-नियम लागू नहीं है, इसलिए उत्तर केवल गणना की गई "
        "अवधियाँ देता है।",
    ),
    (
        "For {Y}: the approved timing rules for career could not be checked for your chart, so the "
        "answer gives the calculated periods only.",
        "{Y1} के लिए: करियर के स्वीकृत समय-नियम आपकी कुंडली पर जाँचे नहीं जा सके, इसलिए उत्तर केवल "
        "गणना की गई अवधियाँ देता है।",
    ),
    (
        "For the requested period: the approved timing rules for career could not be checked for "
        "your chart, so the answer gives the calculated periods only.",
        "पूछी गई अवधि के लिए: करियर के स्वीकृत समय-नियम आपकी कुंडली पर जाँचे नहीं जा सके, इसलिए "
        "उत्तर केवल गणना की गई अवधियाँ देता है।",
    ),
    (
        "Which of the periods in the answer do you mean?",
        "आपका आशय उत्तर की किस अवधि से है?",
    ),
    (
        "What does my chart say about {DOM}?",
        "मेरी कुंडली {DOM1} के बारे में क्या कहती है?",
    ),
    (
        "Please ask which placement, Dasha, limitation, or approved claim you want explained.",
        "कृपया बताइए कि आप किस ग्रह-स्थिति, दशा, सीमा या स्वीकृत दावे की व्याख्या चाहते हैं।",
    ),
    (
        "Select an approved interpretation claim to review its limitations.",
        "उसकी सीमाएँ देखने के लिए कोई स्वीकृत व्याख्या-दावा चुनें।",
    ),
    (
        "The approved window does not supply a calculated Mahadasha lord.",
        "स्वीकृत समय-अवधि में गणना किया गया महादशा-स्वामी नहीं दिया गया है।",
    ),
    (
        "The available evidence does not establish an exact outcome or event date.",
        "उपलब्ध साक्ष्य कोई सटीक परिणाम या घटना की तिथि स्थापित नहीं करता।",
    ),
    (
        "The prior answer has no Career claim ledger to resolve.",
        "पिछले उत्तर में करियर दावों की कोई सूची नहीं है जिसे हल किया जा सके।",
    ),
    (
        "Ask a specific supported domain question.",
        "किसी समर्थित क्षेत्र के बारे में एक विशिष्ट प्रश्न पूछें।",
    ),
    (
        "Ask a specific supported domain question before a follow-up.",
        "अनुवर्ती प्रश्न से पहले किसी समर्थित क्षेत्र के बारे में एक विशिष्ट प्रश्न पूछें।",
    ),
    (
        "To go deeper, ask about a named Dasha period for its calculated facts.",
        "और गहराई में जाने के लिए, उसके गणना किए गए तथ्यों के लिए किसी नामित दशा-अवधि के बारे में पूछें।",
    ),
    ("Which Career placement claim do you mean?", "आपका आशय करियर से जुड़े किस ग्रह-स्थिति दावे से है?"),
    ("Which approved claim do you mean?", "आपका आशय किस स्वीकृत दावे से है?"),
    (
        "Please choose a displayed evidence reference.",
        "कृपया दिखाया गया कोई साक्ष्य-संदर्भ चुनें।",
    ),
    ("Which displayed timing window do you mean?", "आपका आशय दिखाई गई किस समय-अवधि से है?"),
    ("Which earlier claim and year do you mean?", "आपका आशय पहले के किस दावे और किस वर्ष से है?"),
    (
        "Which single calendar year should this follow-up use?",
        "इस अनुवर्ती प्रश्न के लिए कौन-सा एक कैलेंडर वर्ष लिया जाए?",
    ),
    ("Which two years would you like to compare?", "आप किन दो वर्षों की आपस में तुलना करना चाहते हैं?"),
    (
        "What would allow a ranking?",
        "क्रम तय करने के लिए क्या आवश्यक है?",
    ),
    (
        "A ranking would need all of the following, and none of them is in place today.",
        "क्रम तय करने के लिए नीचे की सभी बातें आवश्यक हैं, और इनमें से कोई भी आज उपलब्ध नहीं है।",
    ),
    (
        "My {DOM} answer did not cover {Y}.",
        "मेरे {DOM1} उत्तर में {Y1} शामिल नहीं था।",
    ),
    (
        "No approved reading is available for this area yet.",
        "इस क्षेत्र के लिए अभी कोई स्वीकृत पाठ उपलब्ध नहीं है।",
    ),
)
