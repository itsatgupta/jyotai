"""NEXT-HINDI-01: Hindi DRAFT texts of the domain answers: the direct line, "<Year> at a glance",
Period themes, Why, natal context, the Dasha sections, limitations and the evidence disclosure
(see ``localization.catalogue``).  An admitted rule text inside an answer is an ``{X}`` slot: it
stays in English, word for word, until Pandit Shastri approves its Hindi version."""

from typing import Final

from astrologer.localization.patterns import Text

_DIGNITY = "गणना से प्राप्त तथ्य (राशिगत स्थिति):"

TEXTS: Final[tuple[Text, ...]] = (
    # Placements and lords.
    ("{P} is placed in the {N} house.", "{P1} {N1:e} भाव में स्थित है।"),
    ("{P} is placed in your {N} house.", "{P1} आपके {N1:e} भाव में स्थित है।"),
    ("{P} occupies your {N} house, {S}.", "{P1} आपके {N1:e} भाव, {S1}, में स्थित है।"),
    ("{P} occupies your {N} house.", "{P1} आपके {N1:e} भाव में स्थित है।"),
    ("Your {N} house is {S}, ruled by {P}.", "आपके {N1:e} भाव में {S1} राशि है, जिसका स्वामी {P1} है।"),
    (
        "Your {N} lord is {P}, placed in the {N} house.",
        "आपके {N1:e} भाव का स्वामी {P1} है, जो {N2:e} भाव में स्थित है।",
    ),
    (
        "{P}, lord of your {N} house, is in {S}, your {N} house.",
        "आपके {N1:e} भाव का स्वामी {P1} {S1} में, आपके {N2:e} भाव में है।",
    ),
    (
        "{P}, lord of your {N} house, and {P}, lord of your {N} house, are together in {S}, your "
        "{N} house.",
        "आपके {N1:e} भाव का स्वामी {P1} और आपके {N2:e} भाव का स्वामी {P2} एक साथ {S1} में, आपके "
        "{N3:e} भाव में हैं।",
    ),
    (
        "Your {N} house is {S} and your {N} house is {S}, both ruled by {P}.",
        "आपके {N1:e} भाव में {S1} और {N2:e} भाव में {S2} राशि है, दोनों का स्वामी {P1} है।",
    ),
    (
        "Your {N} house is {S}, ruled by {P}, and {P} is in {S}, your {N} house.",
        "आपके {N1:e} भाव में {S1} राशि है, जिसका स्वामी {P1} है, और {P2} {S2} में, आपके {N2:e} भाव में है।",
    ),
    ("{P} rules your {NL} houses.", "{P1} आपके {NL1:e} भावों का स्वामी है।"),
    ("{P} rules your {N} house.", "{P1} आपके {N1:e} भाव का स्वामी है।"),
    (
        "{P} is in the {N} sign counted from {P}'s sign.",
        "{P1} {P2} की राशि से गिनने पर {N1:i} राशि में है।",
    ),
    (
        "{P} is not your {N} lord, does not occupy or aspect your {N} house and has no aspect or "
        "same-sign relationship with your {N} lord.",
        "{P1} आपके {N1:e} भाव का स्वामी नहीं है, आपके {N2:e} भाव में स्थित नहीं है और उस पर दृष्टि "
        "नहीं डालता, और आपके {N3:e} भाव के स्वामी के साथ इसका न दृष्टि-संबंध है, न एक राशि का "
        "संबंध।",
    ),
    # Sign dignity.
    (
        "Calculated fact (sign dignity): your {N} lord, {P}, is in none of its own, exaltation or "
        "debilitation signs.",
        f"{_DIGNITY} आपके {{N1:e}} भाव का स्वामी, {{P1}}, न अपनी स्वराशि में है, न उच्च राशि में, न "
        "नीच राशि में।",
    ),
    (
        "Calculated fact (sign dignity): your {NL} lord, {P}, is in none of its own, exaltation "
        "or debilitation signs.",
        f"{_DIGNITY} आपके {{NL1:e}} भावों का स्वामी, {{P1}}, न अपनी स्वराशि में है, न उच्च राशि में, "
        "न नीच राशि में।",
    ),
    (
        "Calculated fact (sign dignity): {P} is in none of its own, exaltation or debilitation "
        "signs.",
        f"{_DIGNITY} {{P1}} न अपनी स्वराशि में है, न उच्च राशि में, न नीच राशि में।",
    ),
    (
        "Calculated fact (sign dignity): your {N} lord, {P}, is in its own sign.",
        f"{_DIGNITY} आपके {{N1:e}} भाव का स्वामी, {{P1}}, अपनी स्वराशि में है।",
    ),
    (
        "Calculated fact (sign dignity): your {NL} lord, {P}, is in its own sign.",
        f"{_DIGNITY} आपके {{NL1:e}} भावों का स्वामी, {{P1}}, अपनी स्वराशि में है।",
    ),
    (
        "Calculated fact (sign dignity): {P} is in its own sign.",
        f"{_DIGNITY} {{P1}} अपनी स्वराशि में है।",
    ),
    (
        "Calculated fact (sign dignity): your {N} lord, {P}, is in its exaltation sign.",
        f"{_DIGNITY} आपके {{N1:e}} भाव का स्वामी, {{P1}}, अपनी उच्च राशि में है।",
    ),
    (
        "Calculated fact (sign dignity): your {NL} lord, {P}, is in its exaltation sign.",
        f"{_DIGNITY} आपके {{NL1:e}} भावों का स्वामी, {{P1}}, अपनी उच्च राशि में है।",
    ),
    (
        "Calculated fact (sign dignity): {P} is in its exaltation sign.",
        f"{_DIGNITY} {{P1}} अपनी उच्च राशि में है।",
    ),
    (
        "Calculated fact (sign dignity): your {N} lord, {P}, is in its debilitation sign.",
        f"{_DIGNITY} आपके {{N1:e}} भाव का स्वामी, {{P1}}, अपनी नीच राशि में है।",
    ),
    (
        "Calculated fact (sign dignity): your {NL} lord, {P}, is in its debilitation sign.",
        f"{_DIGNITY} आपके {{NL1:e}} भावों का स्वामी, {{P1}}, अपनी नीच राशि में है।",
    ),
    (
        "Calculated fact (sign dignity): {P} is in its debilitation sign.",
        f"{_DIGNITY} {{P1}} अपनी नीच राशि में है।",
    ),
    # Dasha periods.
    ("{P} Mahadasha ({D} to {D}): {T}", "{P1} महादशा ({D1} से {D2}): {T1}"),
    ("{P} Antardasha ({D} to {D}): {T}", "{P1} अंतर्दशा ({D1} से {D2}): {T1}"),
    (
        "{P} (your {N} lord) Antardasha in {P} Mahadasha: {D} to {D}.",
        "{P2} महादशा में {P1} (आपके {N1:e} भाव का स्वामी) की अंतर्दशा: {D1} से {D2}।",
    ),
    (
        "{P} (your {N} lord) Antardasha in {P} Mahadasha: {D} to {D} (continues past the window).",
        "{P2} महादशा में {P1} (आपके {N1:e} भाव का स्वामी) की अंतर्दशा: {D1} से {D2} (इस अवधि के "
        "बाद भी जारी)।",
    ),
    ("{P} Antardasha in {P} Mahadasha: {D} to {D}.", "{P2} महादशा में {P1} अंतर्दशा: {D1} से {D2}।"),
    (
        "{P} Antardasha in {P} Mahadasha: {D} to {D} (continues past the window).",
        "{P2} महादशा में {P1} अंतर्दशा: {D1} से {D2} (इस अवधि के बाद भी जारी)।",
    ),
    (
        "Running: {P} Mahadasha / {P} Antardasha: {D} to {D} (continues past the window).",
        "चालू: {P1} महादशा / {P2} अंतर्दशा: {D1} से {D2} (इस अवधि के बाद भी जारी)।",
    ),
    (
        "Running: {P} Mahadasha / {P} Antardasha: {D} to {D}.",
        "चालू: {P1} महादशा / {P2} अंतर्दशा: {D1} से {D2}।",
    ),
    ("{P} Antardasha (secondary).", "{P1} अंतर्दशा (गौण)।"),
    (
        "{P} (your {N} lord) Antardasha (secondary).",
        "{P1} (आपके {N1:e} भाव का स्वामी) अंतर्दशा (गौण)।",
    ),
    (
        "Shared period, {D} to {D}: the window of the reviewed timing indication for {P} "
        "Mahadasha ({D} to {D}) overlaps {P} Mahadasha, {P} Antardasha segment ({D} to {D}).",
        "साझा अवधि, {D1} से {D2}: {P1} महादशा ({D3} से {D4}) के समीक्षित समय-संकेत की अवधि "
        "{P2} महादशा, {P3} अंतर्दशा खंड ({D5} से {D6}) के साथ समय साझा करती है।",
    ),
    # Evidence and limitations.
    (
        "This evidence does not establish a specific profession, promotion, income, certainty, "
        "or timing.",
        "यह साक्ष्य किसी विशिष्ट पेशे, पदोन्नति, आय, निश्चितता या समय को स्थापित नहीं करता।",
    ),
    (
        "This placement is being considered only as contextual natal evidence for career matters.",
        "इस स्थिति को केवल करियर संबंधी विषयों के लिए जन्म-कुंडली के संदर्भ-साक्ष्य के रूप में देखा जा रहा है।",
    ),
    (
        "This reviewed {DOM} rule did not match.",
        "यह समीक्षित {DOM1} नियम आपकी कुंडली पर लागू नहीं हुआ।",
    ),
    ("Independent reviewer (Pandit Shastri, Acharya)", "स्वतंत्र समीक्षक (पंडित शास्त्री, आचार्य)"),
    (
        "Selected-edition passage concerning the D1 {W}-house lord placement; the governed "
        "summary relies on the adjacent Hindi rendering.",
        "चयनित संस्करण का वह अंश जो D1 के {W1:e} भाव के स्वामी की स्थिति से संबंधित है; नियंत्रित "
        "सारांश साथ दिए गए हिंदी पाठ पर आधारित है।",
    ),
    (
        "BPHS (selected edition), {Q}, verse {NUM}; PDF p. {NUM}",
        "BPHS (चयनित संस्करण), {Q1}, श्लोक {NUM1}; PDF पृ. {NUM2}",
    ),
    (
        "BPHS (selected edition), {Q}, verse {NUM}; PDF p. {NUM} (printed p. {NUM})",
        "BPHS (चयनित संस्करण), {Q1}, श्लोक {NUM1}; PDF पृ. {NUM2} (मुद्रित पृ. {NUM3})",
    ),
    (
        "The lord of the {N} house is in the {NL} house.",
        "{N1:e} भाव का स्वामी {NL1:e} भाव में है।",
    ),
    (
        "These are calculated chart relationships, counted from your D1 Lagna; a reviewed {DOM} "
        "rule that interprets this Dasha is not yet available.",
        "ये गणना किए गए कुंडली-संबंध हैं, आपके D1 लग्न से गिने गए; इस दशा की व्याख्या करने वाला "
        "कोई समीक्षित {DOM1} नियम अभी उपलब्ध नहीं है।",
    ),
    (
        "These are the reviewed themes associated with this period; actual results depend on the "
        "full chart and other active factors.",
        "ये इस अवधि से जुड़े समीक्षित विषय हैं; वास्तविक परिणाम पूरी कुंडली और अन्य सक्रिय कारकों पर निर्भर करते हैं।",
    ),
    (
        "These are reviewed themes and calculated periods for {Y}, not a prediction of specific "
        "events.",
        "ये {Y1} के लिए समीक्षित विषय और गणना की गई अवधियाँ हैं, विशिष्ट घटनाओं की भविष्यवाणी नहीं।",
    ),
    (
        "Project interpretive convention, reviewer-approved; no source verse identified",
        "परियोजना की व्याख्या-परंपरा, समीक्षक द्वारा स्वीकृत; कोई मूल श्लोक चिह्नित नहीं",
    ),
    (
        "Your D1 {W}-house lord is placed in the {W} house.",
        "आपकी D1 कुंडली के {W1:e} भाव का स्वामी {W2:e} भाव में स्थित है।",
    ),
    (
        "Your D1 {W}-house lord is {P}.",
        "आपकी D1 कुंडली के {W1:e} भाव का स्वामी {P1} है।",
    ),
    (
        "Supporting: {T}",
        "सहायक: {T1}",
    ),
    (
        "Calculated placement: {T}",
        "गणना से प्राप्त स्थिति: {T1}",
    ),
    (
        "Periods: {P} Mahadasha throughout {Y}, with {P} Antardasha ({MD}–{MD}), then {P} "
        "Antardasha ({MD}–{MD}).",
        "अवधियाँ: पूरे {Y1} में {P1} महादशा, साथ में {P2} अंतर्दशा ({MD1}–{MD2}), फिर {P3} "
        "अंतर्दशा ({MD3}–{MD4})।",
    ),
    (
        "Periods: {P} Mahadasha throughout {Y}, with {P} Antardasha ({MD}–{MD}), then {P} "
        "Antardasha ({MD}–{MD}), then {P} Antardasha ({MD}–{MD}).",
        "अवधियाँ: पूरे {Y1} में {P1} महादशा, साथ में {P2} अंतर्दशा ({MD1}–{MD2}), फिर {P3} "
        "अंतर्दशा ({MD3}–{MD4}), फिर {P4} अंतर्दशा ({MD5}–{MD6})।",
    ),
    (
        "Periods: {P} Mahadasha throughout {Y}, with {P} Antardasha.",
        "अवधियाँ: पूरे {Y1} में {P1} महादशा, साथ में {P2} अंतर्दशा।",
    ),
    (
        "Periods: {P} Mahadasha and Antardasha throughout {Y}.",
        "अवधियाँ: पूरे {Y1} में {P1} महादशा और अंतर्दशा।",
    ),
    (
        "Calculated Vimshottari periods in {Y} (local dates): {TL}.",
        "{Y1} में गणना की गई विंशोत्तरी अवधियाँ (स्थानीय तिथियाँ): {TL1}।",
    ),
    (
        "{MD}–{MD}: {P} Mahadasha, {P} Antardasha",
        "{MD1}–{MD2}: {P1} महादशा, {P2} अंतर्दशा",
    ),
    (
        "{MD}–{MD}: {P} Mahadasha and Antardasha",
        "{MD1}–{MD2}: {P1} महादशा और अंतर्दशा",
    ),
    (
        "Other periods the answer names: {TL}.",
        "उत्तर में बताई गई अन्य अवधियाँ: {TL1}।",
    ),
    (
        "Periods the answer names: {TL}.",
        "उत्तर में बताई गई अवधियाँ: {TL1}।",
    ),
    (
        "{P} Antardasha ({D} to {D})",
        "{P1} अंतर्दशा ({D1} से {D2})",
    ),
    (
        "{P} Mahadasha ({D} to {D})",
        "{P1} महादशा ({D1} से {D2})",
    ),
    (
        "{P} Antardasha ({D} to {D}, continuing past the window)",
        "{P1} अंतर्दशा ({D1} से {D2}, इस अवधि के बाद भी जारी)",
    ),
    (
        "{P} Mahadasha ({D} to {D}, continuing past the window)",
        "{P1} महादशा ({D1} से {D2}, इस अवधि के बाद भी जारी)",
    ),
    (
        "{P} (your {N} lord) Antardasha ({D} to {D})",
        "{P1} (आपके {N1:e} भाव का स्वामी) अंतर्दशा ({D1} से {D2})",
    ),
    (
        "{P} (your {N} lord) Mahadasha ({D} to {D})",
        "{P1} (आपके {N1:e} भाव का स्वामी) महादशा ({D1} से {D2})",
    ),
    (
        "{P} (your {N} lord) Antardasha ({D} to {D}, continuing past the window)",
        "{P1} (आपके {N1:e} भाव का स्वामी) अंतर्दशा ({D1} से {D2}, इस अवधि के बाद भी जारी)",
    ),
    (
        "{P} (your {N} lord) Mahadasha ({D} to {D}, continuing past the window)",
        "{P1} (आपके {N1:e} भाव का स्वामी) महादशा ({D1} से {D2}, इस अवधि के बाद भी जारी)",
    ),
    (
        "{P} Antardasha in {P} Mahadasha ({D} to {D})",
        "{P2} महादशा में {P1} अंतर्दशा ({D1} से {D2})",
    ),
    (
        "{P} Antardasha in {P} Mahadasha ({D} to {D}, continuing past the window)",
        "{P2} महादशा में {P1} अंतर्दशा ({D1} से {D2}, इस अवधि के बाद भी जारी)",
    ),
    (
        "{P} (your {N} lord) Antardasha in {P} Mahadasha ({D} to {D})",
        "{P2} महादशा में {P1} (आपके {N1:e} भाव का स्वामी) अंतर्दशा ({D1} से {D2})",
    ),
    (
        "{P} (your {N} lord) Antardasha in {P} Mahadasha ({D} to {D}, continuing past the window)",
        "{P2} महादशा में {P1} (आपके {N1:e} भाव का स्वामी) अंतर्दशा ({D1} से {D2}, इस अवधि के बाद भी जारी)",
    ),
    (
        "{P} Antardasha in {P} (your {N} lord) Mahadasha ({D} to {D})",
        "{P2} (आपके {N1:e} भाव का स्वामी) महादशा में {P1} अंतर्दशा ({D1} से {D2})",
    ),
    (
        "{P} Antardasha in {P} (your {N} lord) Mahadasha ({D} to {D}, continuing past the window)",
        "{P2} (आपके {N1:e} भाव का स्वामी) महादशा में {P1} अंतर्दशा ({D1} से {D2}, इस अवधि के बाद भी जारी)",
    ),
    (
        "{P} (your {N} lord) Antardasha in {P} (your {N} lord) Mahadasha ({D} to {D})",
        "{P2} (आपके {N2:e} भाव का स्वामी) महादशा में {P1} (आपके {N1:e} भाव का स्वामी) अंतर्दशा "
        "({D1} से {D2})",
    ),
    (
        "{P} (your {N} lord) Antardasha in {P} (your {N} lord) Mahadasha ({D} to {D}, continuing "
        "past the window)",
        "{P2} (आपके {N2:e} भाव का स्वामी) महादशा में {P1} (आपके {N1:e} भाव का स्वामी) अंतर्दशा "
        "({D1} से {D2}, इस अवधि के बाद भी जारी)",
    ),
    (
        "In {Y} your calculated Vimshottari periods are {P} Mahadasha with {P} Antardasha "
        "({MD}–{MD}) and {P} Antardasha ({MD}–{MD}).",
        "{Y1} में आपकी गणना की गई विंशोत्तरी अवधियाँ हैं: {P1} महादशा, साथ में {P2} अंतर्दशा "
        "({MD1}–{MD2}) और {P3} अंतर्दशा ({MD3}–{MD4})।",
    ),
    (
        "In {Y} your calculated Vimshottari periods are {P} Mahadasha with {P} Antardasha "
        "({MD}–{MD}).",
        "{Y1} में आपकी गणना की गई विंशोत्तरी अवधियाँ हैं: {P1} महादशा, साथ में {P2} अंतर्दशा ({MD1}–{MD2})।",
    ),
    (
        "In {Y} your calculated Vimshottari periods are {P} Mahadasha with {P} Antardasha "
        "({MD}–{MD}), {P} Antardasha ({MD}–{MD}) and {P} Antardasha ({MD}–{MD}).",
        "{Y1} में आपकी गणना की गई विंशोत्तरी अवधियाँ हैं: {P1} महादशा, साथ में {P2} अंतर्दशा "
        "({MD1}–{MD2}), {P3} अंतर्दशा ({MD3}–{MD4}) और {P4} अंतर्दशा ({MD5}–{MD6})।",
    ),
    (
        "It does not guarantee employment, promotion, office, authority, income, a government "
        "role, or a specific event or date.",
        "यह रोज़गार, पदोन्नति, पद, अधिकार, आय, सरकारी भूमिका, या किसी विशिष्ट घटना या तिथि की "
        "पुष्टि नहीं करता।",
    ),
    (
        "{P} Mahadasha: {D} to {D} (continues past the window).",
        "{P1} महादशा: {D1} से {D2} (इस अवधि के बाद भी जारी)।",
    ),
    (
        "{P} Mahadasha: {D} to {D}.",
        "{P1} महादशा: {D1} से {D2}।",
    ),
    (
        "{P} (your {N} lord) Mahadasha: {D} to {D}.",
        "{P1} (आपके {N1:e} भाव का स्वामी) महादशा: {D1} से {D2}।",
    ),
    (
        "{P} (your {N} lord) Mahadasha: {D} to {D} (continues past the window).",
        "{P1} (आपके {N1:e} भाव का स्वामी) महादशा: {D1} से {D2} (इस अवधि के बाद भी जारी)।",
    ),
    (
        "Shared planet, {P}: the reviewed indication about your {N} lord's placement concerns "
        "your {N} lord, {P}, and {P} is the Mahadasha lord ({D} to {D}).",
        "साझा ग्रह, {P1}: आपके {N1:e} भाव के स्वामी की स्थिति से जुड़ा समीक्षित संकेत आपके "
        "{N2:e} भाव के स्वामी, {P2}, से संबंधित है, और {P3} महादशा का स्वामी है ({D1} से {D2})।",
    ),
    (
        "Shared planet, {P}: the reviewed indication about your {N} lord's placement concerns "
        "your {N} lord, {P}, and {P} is the Antardasha lord ({D} to {D}).",
        "साझा ग्रह, {P1}: आपके {N1:e} भाव के स्वामी की स्थिति से जुड़ा समीक्षित संकेत आपके "
        "{N2:e} भाव के स्वामी, {P2}, से संबंधित है, और {P3} अंतर्दशा का स्वामी है ({D1} से "
        "{D2})।",
    ),
    (
        "Shared planet, {P}: the reviewed timing indication for {P} Mahadasha concerns your {N} "
        "lord, {P}, and {P} is the Mahadasha lord ({D} to {D}).",
        "साझा ग्रह, {P1}: {P2} महादशा का समीक्षित समय-संकेत आपके {N1:e} भाव के स्वामी, {P3}, से "
        "संबंधित है, और {P4} महादशा का स्वामी है ({D1} से {D2})।",
    ),
    (
        "Shared planet, {P}: the reviewed timing indication for {P} Mahadasha concerns your {N} "
        "lord, {P}, and {P} is the Antardasha lord ({D} to {D}).",
        "साझा ग्रह, {P1}: {P2} महादशा का समीक्षित समय-संकेत आपके {N1:e} भाव के स्वामी, {P3}, से "
        "संबंधित है, और {P4} अंतर्दशा का स्वामी है ({D1} से {D2})।",
    ),
    (
        "The reviewed indication about your {N} lord's placement concerns your {N} lord, {P}, "
        "and {P} is the Mahadasha lord ({D} to {D}).",
        "आपके {N1:e} भाव के स्वामी की स्थिति से जुड़ा समीक्षित संकेत आपके {N2:e} भाव के स्वामी, "
        "{P1}, से संबंधित है, और {P2} महादशा का स्वामी है ({D1} से {D2})।",
    ),
    (
        "The reviewed indication about your {N} lord's placement concerns your {N} lord, {P}, "
        "and {P} is the Antardasha lord ({D} to {D}).",
        "आपके {N1:e} भाव के स्वामी की स्थिति से जुड़ा समीक्षित संकेत आपके {N2:e} भाव के स्वामी, "
        "{P1}, से संबंधित है, और {P2} अंतर्दशा का स्वामी है ({D1} से {D2})।",
    ),
    (
        "Whether {P} aspects your {N} house or your {N} lord is unknown: {P} and {P} aspects are "
        "not modeled under the seven-planet aspect convention used here.",
        "{P1} आपके {N1:e} भाव पर या आपके {N2:e} भाव के स्वामी पर दृष्टि डालता है या नहीं, यह "
        "ज्ञात नहीं: यहाँ प्रयुक्त सात-ग्रह दृष्टि-परंपरा में {P2} और {P3} की दृष्टियाँ शामिल "
        "नहीं हैं।",
    ),
    (
        "Timing rules for {DOM}: none reviewed yet.",
        "{DOM1} के लिए समय-नियम: अभी कोई समीक्षित नहीं।",
    ),
    (
        "{P}, the kāraka JyotAI shows for {DOM}, is placed in {S}, your {N} house.",
        "{P1}, जिसे JyotAI {DOM1} के कारक के रूप में दिखाता है, {S1} में, आपके {N1:e} भाव में स्थित है।",
    ),
    (
        "{P} is not assigned sign rulership under the classical seven-planet lordship convention "
        "used here.",
        "यहाँ प्रयुक्त शास्त्रीय सात-ग्रह स्वामित्व-परंपरा में {P1} को किसी राशि का स्वामित्व नहीं दिया गया है।",
    ),
    (
        "Natal: your {N} lord is {P}, in your {N} house; your chart matches the reviewed "
        "indication about your {N} lord's placement.",
        "जन्म-कुंडली: आपके {N1:e} भाव का स्वामी {P1} है, आपके {N2:e} भाव में; आपकी कुंडली आपके "
        "{N3:e} भाव के स्वामी की स्थिति से जुड़े समीक्षित संकेत से मेल खाती है।",
    ),
    (
        "{P} aspects your {N} house.",
        "{P1} आपके {N1:e} भाव पर दृष्टि डालता है।",
    ),
    (
        "{P} aspects your {N} house and aspects your {N} lord.",
        "{P1} आपके {N1:e} भाव पर दृष्टि डालता है और आपके {N2:e} भाव के स्वामी पर भी।",
    ),
    (
        "{P} aspects your {N} lord.",
        "{P1} आपके {N1:e} भाव के स्वामी पर दृष्टि डालता है।",
    ),
    (
        "{P} does not occupy your {N} house.",
        "{P1} आपके {N1:e} भाव में स्थित नहीं है।",
    ),
    (
        "{P} does not occupy or aspect your {N} house.",
        "{P1} आपके {N1:e} भाव में स्थित नहीं है और उस पर दृष्टि नहीं डालता।",
    ),
    (
        "{P} occupies your {N} house, {S}, and aspects your {N} lord.",
        "{P1} आपके {N1:e} भाव, {S1}, में स्थित है और आपके {N2:e} भाव के स्वामी पर दृष्टि डालता है।",
    ),
    (
        "Each line states only a shared calculated reference between a reviewed indication and a "
        "period; it does not combine, weigh, or rank the indications.",
        "हर पंक्ति केवल किसी समीक्षित संकेत और किसी अवधि के बीच एक साझा गणना-संदर्भ बताती है; यह "
        "संकेतों को न जोड़ती है, न तौलती है, न उनका क्रम तय करती है।",
    ),
    (
        "the reviewed indication about your {N} lord's placement",
        "आपके {N1:e} भाव के स्वामी की स्थिति से जुड़ा समीक्षित संकेत",
    ),
    (
        "the reviewed timing indication for {P} Mahadasha",
        "{P1} महादशा का समीक्षित समय-संकेत",
    ),
    (
        "the reviewed timing indication for {P} Mahadasha with {P} Antardasha",
        "{P1} महादशा के साथ {P2} अंतर्दशा का समीक्षित समय-संकेत",
    ),
    (
        "The timing readings shown under general approval have not been reviewed one by one yet.",
        "सामान्य स्वीकृति के अंतर्गत दिखाए गए समय-संबंधी पाठों की अभी एक-एक करके समीक्षा नहीं हुई है।",
    ),
    (
        "Their dates are those of the calculated Dasha periods, not the dates of events.",
        "उनकी तिथियाँ गणना की गई दशा-अवधियों की हैं, घटनाओं की तिथियाँ नहीं।",
    ),
    (
        "In plain words, the reading above under general approval means (owner-approved, not "
        "independently certified): {X}",
        "सरल शब्दों में, ऊपर सामान्य स्वीकृति के अंतर्गत दिया गया पाठ यह कहता है (JyotAI के "
        "संचालक द्वारा अनुमोदित, स्वतंत्र रूप से प्रमाणित नहीं): {X1}",
    ),
    # NEXT-V11-REVIEWED (DRAFT): the readings Pandit Shastri approved, and a rule's held wording.
    (
        "In plain words, the reading above reviewed by Pandit Shastri means (owner-approved, not "
        "independently certified): {X}",
        "सरल शब्दों में, ऊपर पंडित शास्त्री द्वारा समीक्षित पाठ यह कहता है (JyotAI के संचालक द्वारा "
        "अनुमोदित, स्वतंत्र रूप से प्रमाणित नहीं): {X1}",
    ),
    (
        "The dates of the timing readings shown are those of the calculated Dasha periods, not "
        "the dates of events.",
        "दिखाए गए समय-संबंधी पाठों की तिथियाँ गणना की गई दशा-अवधियों की हैं, घटनाओं की तिथियाँ नहीं।",
    ),
    (
        "With the D1 tenth-house lord in the sixth or twelfth house, a reviewed indication "
        "exists for this placement; its wording is withheld pending further review.",
        "D1 के 10वें भाव का स्वामी 6ठे या 12वें भाव में हो, तो इस स्थिति के लिए एक समीक्षित संकेत "
        "है; इसके शब्द आगे की समीक्षा तक रोके गए हैं।",
    ),
    (
        "This does not by itself establish a profession, promotion, income, or timing.",
        "यह अपने-आप में कोई पेशा, पदोन्नति, आय या समय स्थापित नहीं करता।",
    ),
    (
        "The reviewed Career indication that matched your chart has its wording withheld pending "
        "further review, so it is not linked to the {Y} Dasha periods.",
        "आपकी कुंडली पर लागू समीक्षित करियर संकेत के शब्द आगे की समीक्षा तक रोके गए हैं, इसलिए "
        "इसे {Y1} की दशा-अवधियों से नहीं जोड़ा गया है।",
    ),
    (
        "In plain words, the reviewed rule above means (owner-approved, not independently "
        "certified): {X}",
        "सरल शब्दों में, ऊपर दिया गया समीक्षित नियम यह कहता है (JyotAI के संचालक द्वारा "
        "अनुमोदित, स्वतंत्र रूप से प्रमाणित नहीं): {X1}",
    ),
    (
        "In plain words, the reviewed timing rule above means (owner-approved, not independently "
        "certified): {X}",
        "सरल शब्दों में, ऊपर दिया गया समीक्षित समय-नियम यह कहता है (JyotAI के संचालक द्वारा "
        "अनुमोदित, स्वतंत्र रूप से प्रमाणित नहीं): {X1}",
    ),
    (
        "Selected-edition BPHS passage reviewed for the stated D1 house-lord placement.",
        "बताई गई D1 भाव-स्वामी स्थिति के लिए समीक्षित, चयनित संस्करण का BPHS अंश।",
    ),
    (
        "Brihat Parāśara Horā Śāstra, अथ दशाफलाध्यायः / Dasha-phala, verse {NUM}",
        "बृहत् पाराशर होरा शास्त्र, अथ दशाफलाध्यायः / दशाफल, श्लोक {NUM1}",
    ),
    (
        "Your D9 Lagna is {S}.",
        "आपका D9 लग्न {S1} है।",
    ),
    (
        "Your D1 {N} lord, {P}, is in {S} in D1 and in {S} in D9, so it is not vargottama "
        "(vargottama means the same sign in D1 and D9).",
        "आपकी D1 कुंडली के {N1:e} भाव का स्वामी, {P1}, D1 में {S1} में और D9 में {S2} में है, "
        "इसलिए यह वर्गोत्तम नहीं है (वर्गोत्तम का अर्थ है D1 और D9 में एक ही राशि)।",
    ),
    (
        "Your D1 {N} lord, {P}, is in {S} in both D1 and D9, so it is vargottama (the same sign "
        "in D1 and D9).",
        "आपकी D1 कुंडली के {N1:e} भाव का स्वामी, {P1}, D1 और D9 दोनों में {S1} में है, इसलिए यह "
        "वर्गोत्तम है (D1 और D9 में एक ही राशि)।",
    ),
    (
        "Your D9 {N} house is {S}; its lord, {P}, is in the {N} house of your D9 chart.",
        "आपकी D9 कुंडली के {N1:e} भाव में {S1} राशि है; इसका स्वामी, {P1}, आपकी D9 कुंडली के {N2:e} भाव में है।",
    ),
    (
        "{P} is in {S}, in the {N} house of your D9 chart.",
        "{P1} {S1} में, आपकी D9 कुंडली के {N1:e} भाव में है।",
    ),
    (
        "A reviewed Career timing window overlaps the requested period at its authorized "
        "precision: {X}",
        "एक समीक्षित करियर समय-अवधि अनुरोधित अवधि के साथ अपनी स्वीकृत सटीकता पर समय साझा करती है: {X1}",
    ),
    (
        "The available reviewed natal {DOM} context is: {X}",
        "उपलब्ध समीक्षित जन्म-कुंडली {DOM1} संदर्भ यह है: {X1}",
    ),
    (
        "Approved interpretation: {X}",
        "स्वीकृत व्याख्या: {X1}",
    ),
    (
        "Bhavesha-phala section (भावेशफलाध्यायः), selected edition; source extraction associates "
        "the passage with verse numbering around {NUM}/{NUM}.",
        "भावेशफल खंड (भावेशफलाध्यायः), चयनित संस्करण; स्रोत से निकाले गए पाठ के अनुसार यह अंश "
        "लगभग श्लोक {NUM1}/{NUM2} के आसपास है।",
    ),
    (
        "Selected-edition Bhavesha-phala passage concerning the {N}-house lord in the ninth or "
        "tenth house; verse numbering is ambiguous around {NUM}/{NUM}.",
        "चयनित संस्करण का भावेशफल अंश, जो 9वें या 10वें भाव में {N1:e} भाव के स्वामी से संबंधित "
        "है; श्लोक-क्रमांक {NUM1}/{NUM2} के आसपास अस्पष्ट है।",
    ),
    (
        "The kārakas JyotAI shows for {DOM} are {PL}.",
        "JyotAI {DOM1} के लिए ये कारक दिखाता है: {PL1}।",
    ),
    (
        "The kāraka JyotAI shows for {DOM} is {P}.",
        "JyotAI {DOM1} के लिए यह कारक दिखाता है: {P1}।",
    ),
    (
        "your {N} lord, {P}",
        "आपके {N1:e} भाव का स्वामी, {P1}",
    ),
    (
        "your {NL} lord, {P}",
        "आपके {NL1:e} भावों का स्वामी, {P1}",
    ),
    (
        "The periods above are calculated facts and are not read as a time to acquire a home, "
        "land or a vehicle.",
        "ऊपर दी गई अवधियाँ गणना से प्राप्त तथ्य हैं और इन्हें घर, भूमि या वाहन लेने का समय नहीं माना जाता।",
    ),
    (
        "The periods above are calculated facts and are not read as the time of a birth.",
        "ऊपर दी गई अवधियाँ गणना से प्राप्त तथ्य हैं और इन्हें किसी जन्म का समय नहीं माना जाता।",
    ),
    (
        "The periods above are calculated facts and are not read as the time of an exam, an "
        "admission or a result.",
        "ऊपर दी गई अवधियाँ गणना से प्राप्त तथ्य हैं और इन्हें किसी परीक्षा, प्रवेश या परिणाम का "
        "समय नहीं माना जाता।",
    ),
    (
        "The periods above are calculated facts and are not read as a time of marriage.",
        "ऊपर दी गई अवधियाँ गणना से प्राप्त तथ्य हैं और इन्हें विवाह का समय नहीं माना जाता।",
    ),
    (
        "The periods above are calculated facts and are not read as a time of financial gain or "
        "loss.",
        "ऊपर दी गई अवधियाँ गणना से प्राप्त तथ्य हैं और इन्हें आर्थिक परिणाम का समय नहीं माना जाता।",
    ),
    (
        "No reviewed {DOM} timing rule matched {Y}.",
        "{Y1} पर कोई समीक्षित {DOM1} समय-नियम लागू नहीं हुआ।",
    ),
    # NEXT-HINDI-02 (owner-approved 2026-12-23): a Career timing answer without a year
    # ("नौकरी कब मिलेगी?").
    (
        "No reviewed {DOM} timing rule matched the requested period.",
        "अनुरोधित अवधि पर कोई समीक्षित {DOM1} समय-नियम लागू नहीं हुआ।",
    ),
    (
        "no Pratyantardasha narrowing",
        "प्रत्यंतर्दशा तक कोई संकुचन नहीं",
    ),
    (
        "no Antardasha narrowing",
        "अंतर्दशा तक कोई संकुचन नहीं",
    ),
    (
        "no transit refinement",
        "गोचर से कोई परिशोधन नहीं",
    ),
    (
        "no exact event date",
        "किसी घटना की सटीक तिथि नहीं",
    ),
    (
        "no guaranteed event",
        "किसी घटना का आश्वासन नहीं",
    ),
    (
        "no promotion claim",
        "पदोन्नति का कोई दावा नहीं",
    ),
    (
        "no job-change claim",
        "नौकरी बदलने का कोई दावा नहीं",
    ),
    (
        "no salary/income claim",
        "वेतन/आय का कोई दावा नहीं",
    ),
    (
        "no government-role claim",
        "सरकारी भूमिका का कोई दावा नहीं",
    ),
    (
        "no authority guarantee",
        "अधिकार का कोई आश्वासन नहीं",
    ),
    (
        "Brihat Parāśara Horā Śāstra",
        "बृहत् पाराशर होरा शास्त्र",
    ),
    (
        "Vimshottari Mahadasha",
        "विंशोत्तरी महादशा",
    ),
    (
        "Vimshottari {P} Mahadasha / {P} Antardasha",
        "विंशोत्तरी {P1} महादशा / {P2} अंतर्दशा",
    ),
    (
        "Reviewed Career timing context is available for this chart.",
        "इस कुंडली के लिए समीक्षित करियर समय-संदर्भ उपलब्ध है।",
    ),
    (
        "A reviewed timing rule matches your chart for the period shown above.",
        "ऊपर दिखाई गई अवधि के लिए एक समीक्षित समय-नियम आपकी कुंडली पर लागू होता है।",
    ),
    (
        "Its dates are those of the calculated Dasha period the rule applies to, not the date of "
        "an event.",
        "इसकी तिथियाँ उस गणना की गई दशा-अवधि की हैं जिस पर नियम लागू होता है, किसी घटना की तिथि नहीं।",
    ),
    (
        "JyotAI lordship principle X18 (a planet's period brings forward the houses it rules and "
        "occupies): project interpretive convention, reviewer-approved; no source verse "
        "identified (docs/admissions/jyotish.lordship-principle.x18.admission.v2.md)",
        "JyotAI स्वामित्व सिद्धांत X18 (किसी ग्रह की अवधि उन भावों को आगे लाती है जिनका वह "
        "स्वामी है और जिनमें स्थित है): परियोजना की व्याख्या-परंपरा, समीक्षक द्वारा स्वीकृत; कोई "
        "मूल श्लोक चिह्नित नहीं (docs/admissions/jyotish.lordship-principle.x18.admission.v2.md)",
    ),
    (
        "These are calculated chart facts; they do not predict exam results, marks, ranks or "
        "admissions, and they do not choose a subject for you.",
        "ये गणना से प्राप्त कुंडली-तथ्य हैं; ये परीक्षा-परिणाम, अंक, रैंक या प्रवेश की "
        "भविष्यवाणी नहीं करते, और आपके लिए कोई विषय नहीं चुनते।",
    ),
    (
        "These are calculated periods and chart facts; they do not predict exam results, marks, "
        "ranks or admissions, and they do not choose a subject for you.",
        "ये गणना की गई अवधियाँ और कुंडली-तथ्य हैं; ये परीक्षा-परिणाम, अंक, रैंक या प्रवेश की "
        "भविष्यवाणी नहीं करते, और आपके लिए कोई विषय नहीं चुनते।",
    ),
    (
        "No reviewed timing rule exists for {DOM} yet.",
        "{DOM1} के लिए अभी कोई समीक्षित समय-नियम नहीं है।",
    ),
    (
        "No reviewed timing rule exists for {DOM} yet, so the answer gives no date.",
        "{DOM1} के लिए अभी कोई समीक्षित समय-नियम नहीं है, इसलिए उत्तर कोई तिथि नहीं देता।",
    ),
    (
        "No reviewed timing rule exists for marriage, so JyotAI gives no date for a marriage.",
        "विवाह के लिए कोई समीक्षित समय-नियम नहीं है, इसलिए JyotAI विवाह की कोई तिथि नहीं देता।",
    ),
    (
        "No reviewed timing rule exists for children, so JyotAI gives no date or period for "
        "children.",
        "संतान के लिए कोई समीक्षित समय-नियम नहीं है, इसलिए JyotAI संतान के लिए कोई तिथि या अवधि नहीं देता।",
    ),
    (
        "No reviewed timing rule exists for property, so JyotAI gives no date or period for "
        "property.",
        "संपत्ति के लिए कोई समीक्षित समय-नियम नहीं है, इसलिए JyotAI संपत्ति के लिए कोई तिथि या "
        "अवधि नहीं देता।",
    ),
    (
        "No reviewed timing rule exists for wealth, so JyotAI gives no date or period for wealth.",
        "धन के लिए कोई समीक्षित समय-नियम नहीं है, इसलिए JyotAI धन के लिए कोई तिथि या अवधि नहीं देता।",
    ),
    (
        "No reviewed timing rule exists for education, so JyotAI gives no date for any education "
        "event.",
        "शिक्षा के लिए कोई समीक्षित समय-नियम नहीं है, इसलिए JyotAI शिक्षा से जुड़ी किसी घटना की "
        "तिथि नहीं देता।",
    ),
    (
        "These are calculated periods; they do not predict whether or when a marriage will happen.",
        "ये गणना की गई अवधियाँ हैं; ये नहीं बतातीं कि विवाह कब या क्या होने वाला है।",
    ),
    (
        "These are calculated periods and chart facts; they do not predict whether or when "
        "children will come, how many, or any medical matter.",
        "ये गणना की गई अवधियाँ और कुंडली-तथ्य हैं; ये संतान के आने के बारे में (क्या, कब या "
        "कितनी) या किसी चिकित्सा-विषय के बारे में कोई भविष्यवाणी नहीं करते।",
        ("health",),
    ),
    (
        "These are calculated chart facts; they do not predict whether or when children will "
        "come, how many, or any medical matter.",
        "ये गणना से प्राप्त कुंडली-तथ्य हैं; ये संतान के आने के बारे में (क्या, कब या कितनी) या "
        "किसी चिकित्सा-विषय के बारे में कोई भविष्यवाणी नहीं करते।",
        ("health",),
    ),
    (
        "These are calculated periods and chart facts; they do not predict a purchase, a sale, a "
        "price or a legal outcome.",
        "ये गणना की गई अवधियाँ और कुंडली-तथ्य हैं; ये किसी ख़रीद, बिक्री, कीमत या क़ानूनी परिणाम "
        "की भविष्यवाणी नहीं करते।",
    ),
    (
        "These are calculated chart facts; they do not predict a purchase, a sale, a price or a "
        "legal outcome.",
        "ये गणना से प्राप्त कुंडली-तथ्य हैं; ये किसी ख़रीद, बिक्री, कीमत या क़ानूनी परिणाम की भविष्यवाणी नहीं करते।",
    ),
    (
        "These are calculated chart facts; they do not predict income, an amount of money or a "
        "financial outcome.",
        "ये गणना से प्राप्त कुंडली-तथ्य हैं; ये आय, किसी धनराशि या आर्थिक परिणाम की भविष्यवाणी नहीं करते।",
    ),
    (
        "These are calculated periods and chart facts; they do not predict income, an amount of "
        "money or a financial outcome.",
        "ये गणना की गई अवधियाँ और कुंडली-तथ्य हैं; ये आय, किसी धनराशि या आर्थिक परिणाम की "
        "भविष्यवाणी नहीं करते।",
    ),
    (
        "This placement is being considered only as contextual natal evidence for {DOM} matters.",
        "इस स्थिति को केवल {DOM1} संबंधी विषयों के लिए जन्म-कुंडली के संदर्भ-साक्ष्य के रूप में देखा जा रहा है।",
    ),
    (
        "The full reviewed text is quoted in the Reviewed Career timing section below.",
        "पूरा समीक्षित पाठ नीचे समीक्षित करियर समय खंड में उद्धृत है।",
    ),
    (
        "Calculated link: your {N} lord is also your Mahadasha lord throughout {Y}.",
        "गणना से प्राप्त संबंध: पूरे {Y1} में आपके {N1:e} भाव का स्वामी ही आपकी महादशा का स्वामी भी है।",
    ),
    (
        "Calculated link: your {N} lord is also your Antardasha lord ({MD}–{MD}).",
        "गणना से प्राप्त संबंध: आपके {N1:e} भाव का स्वामी ही आपकी अंतर्दशा का स्वामी भी है ({MD1}–{MD2})।",
    ),
    (
        "Calculated link: {P}, your Antardasha lord ({MD}–{MD}), occupies your {N} house.",
        "गणना से प्राप्त संबंध: आपकी अंतर्दशा का स्वामी {P1} ({MD1}–{MD2}) आपके {N1:e} भाव में स्थित है।",
    ),
    (
        "Calculated link: {P}, your Mahadasha lord, occupies your {N} house throughout {Y}.",
        "गणना से प्राप्त संबंध: आपकी महादशा का स्वामी {P1} पूरे {Y1} में आपके {N1:e} भाव में स्थित है।",
    ),
    (
        "{P} Mahadasha (primary).",
        "{P1} महादशा (प्रमुख)।",
    ),
    (
        "{P} (your {N} lord) Mahadasha (primary).",
        "{P1} (आपके {N1:e} भाव का स्वामी) महादशा (प्रमुख)।",
    ),
    (
        "{P} Mahadasha (primary): {D} to {D} (continues past the period asked about).",
        "{P1} महादशा (प्रमुख): {D1} से {D2} (पूछी गई अवधि के बाद भी जारी)।",
    ),
    (
        "{P} Mahadasha (primary): {D} to {D}.",
        "{P1} महादशा (प्रमुख): {D1} से {D2}।",
    ),
    (
        "{P} Antardasha (secondary): {D} to {D}.",
        "{P1} अंतर्दशा (गौण): {D1} से {D2}।",
    ),
    (
        "{P} Antardasha (secondary): {D} to {D} (continues past the period asked about).",
        "{P1} अंतर्दशा (गौण): {D1} से {D2} (पूछी गई अवधि के बाद भी जारी)।",
    ),
    (
        "Your D1 {W}-house lord is placed in the {W} house, and this period corresponds to the "
        "Vimshottari Mahadasha of that {W}-house lord.",
        "आपकी D1 कुंडली के {W1:e} भाव का स्वामी {W2:e} भाव में स्थित है, और यह अवधि उसी {W3:e} "
        "भाव के स्वामी की विंशोत्तरी महादशा है।",
    ),
    (
        "BPHS (selected edition), अथ दशाफलाध्यायः / Dasha-phala, verse {NUM} (reviewed timing "
        "rule {Q})",
        "BPHS (चयनित संस्करण), अथ दशाफलाध्यायः / दशाफल, श्लोक {NUM1} (समीक्षित समय-नियम {Q1})",
    ),
    (
        "Both reviewed indications concern your {N} lord, {P}, and {P} is the Mahadasha lord "
        "({D} to {D}).",
        "दोनों समीक्षित संकेत आपके {N1:e} भाव के स्वामी, {P1}, से संबंधित हैं, और {P2} महादशा का "
        "स्वामी है ({D1} से {D2})।",
    ),
    (
        "The window of the reviewed timing indication for {P} Mahadasha spans all of {Y}.",
        "{P1} महादशा के समीक्षित समय-संकेत की अवधि पूरे {Y1} में फैली है।",
    ),
    (
        "The window of the reviewed timing indication for {P} Mahadasha covers {MD}–{MD} of {Y}.",
        "{P1} महादशा के समीक्षित समय-संकेत की अवधि {Y1} के {MD1}–{MD2} तक है।",
    ),
    (
        "The approved timing rules for career look ahead only, so none was applied to the period "
        "you asked about.",
        "करियर के स्वीकृत समय-नियम केवल आगे का समय देखते हैं, इसलिए आपकी पूछी अवधि पर कोई नियम "
        "लागू नहीं किया गया।",
    ),
    (
        "No approved timing rule for career applies to this period.",
        "इस अवधि पर करियर का कोई स्वीकृत समय-नियम लागू नहीं होता।",
    ),
    (
        "No reviewed timing rule matches your chart for this period, so the answer gives no date "
        "for an event.",
        "इस अवधि के लिए कोई समीक्षित समय-नियम आपकी कुंडली पर लागू नहीं होता, इसलिए उत्तर किसी "
        "घटना की तिथि नहीं देता।",
    ),
    (
        "Your current {P} Mahadasha matches a reviewed BPHS timing rule.",
        "आपकी वर्तमान {P1} महादशा एक समीक्षित BPHS समय-नियम से मेल खाती है।",
    ),
    (
        "Timing: the reviewed timing indication for {P} Mahadasha applies.",
        "समय: {P1} महादशा का समीक्षित समय-संकेत लागू होता है।",
    ),
    (
        "Timing: no reviewed timing rule applies to {Y}.",
        "समय: {Y1} पर कोई समीक्षित समय-नियम लागू नहीं होता।",
    ),
    (
        "No reviewed timing rule applies to {Y}.",
        "{Y1} पर कोई समीक्षित समय-नियम लागू नहीं होता।",
    ),
    (
        "Reviewed Career timing context: broad period {MD}–{MD}: {X}",
        "समीक्षित करियर समय-संदर्भ: व्यापक अवधि {MD1}–{MD2}: {X1}",
    ),
    (
        "Reviewed Career timing context: broad period throughout {Y}: {X}",
        "समीक्षित करियर समय-संदर्भ: व्यापक अवधि, पूरे {Y1} में: {X1}",
    ),
    (
        "JyotAI has no reviewed {DOM} meanings for these periods yet.",
        "JyotAI के पास इन अवधियों के लिए अभी कोई समीक्षित {DOM1} अर्थ नहीं हैं।",
    ),
    (
        "Review packet 0a-{NUM} (research/next_dasha_01_review/review-packet.md); D1 tenth-house "
        "lord placement.",
        "समीक्षा पैकेट 0a-{NUM1} (research/next_dasha_01_review/review-packet.md); D1 के 10वें "
        "भाव के स्वामी की स्थिति।",
    ),
    (
        "{P} is not your {N} lord, does not occupy your {N} house and is not in the same sign as "
        "your {N} lord.",
        "{P1} आपके {N1:e} भाव का स्वामी नहीं है, आपके {N2:e} भाव में स्थित नहीं है और आपके "
        "{N3:e} भाव के स्वामी वाली राशि में नहीं है।",
    ),
    (
        "{P} is not your {N} lord and is not in the same sign as your {N} lord.",
        "{P1} आपके {N1:e} भाव का स्वामी नहीं है और आपके {N2:e} भाव के स्वामी वाली राशि में नहीं है।",
    ),
    (
        "{P} is not your {N} lord, does not occupy your {N} house and has no aspect or same-sign "
        "relationship with your {N} lord.",
        "{P1} आपके {N1:e} भाव का स्वामी नहीं है, आपके {N2:e} भाव में स्थित नहीं है, और आपके "
        "{N3:e} भाव के स्वामी के साथ इसका न दृष्टि-संबंध है, न एक राशि का संबंध।",
    ),
    (
        "JyotAI gives a date only when a reviewed timing rule matches your chart.",
        "JyotAI तिथि तभी देता है जब कोई समीक्षित समय-नियम आपकी कुंडली पर लागू होता है।",
    ),
    (
        "Sutesha-phala verse {NUM}; PDF p. {NUM}",
        "सुतेशफल श्लोक {NUM1}; PDF पृ. {NUM2}",
    ),
    (
        "Your chart matches the reviewed indication about your {N} lord's placement.",
        "आपकी कुंडली आपके {N1:e} भाव के स्वामी की स्थिति से जुड़े समीक्षित संकेत से मेल खाती है।",
    ),
    (
        "A reviewed indication exists for your {N} lord's placement; its wording is pending "
        "source verification.",
        "आपके {N1:e} भाव के स्वामी की स्थिति के लिए एक समीक्षित संकेत है; इसके शब्द स्रोत-सत्यापन के लिए लंबित हैं।",
    ),
    (
        "Natal: your {N} lord is {P}, in your {N} house; a reviewed indication exists; wording "
        "pending source verification.",
        "जन्म-कुंडली: आपके {N1:e} भाव का स्वामी {P1} है, आपके {N2:e} भाव में; एक समीक्षित संकेत "
        "है; शब्द स्रोत-सत्यापन के लिए लंबित।",
    ),
    (
        "Natal: your {N} lord is {P}, in your {N} house; no reviewed indication matched.",
        "जन्म-कुंडली: आपके {N1:e} भाव का स्वामी {P1} है, आपके {N2:e} भाव में; कोई समीक्षित संकेत लागू नहीं हुआ।",
    ),
    (
        "The reviewed Career indication that matched your chart has its wording pending source "
        "verification, so it is not linked to the {Y} Dasha periods.",
        "आपकी कुंडली पर लागू समीक्षित करियर संकेत के शब्द स्रोत-सत्यापन के लिए लंबित हैं, इसलिए "
        "इसे {Y1} की दशा-अवधियों से नहीं जोड़ा गया है।",
    ),
    (
        "{P} occupies your {N} house, {S}, its own sign.",
        "{P1} आपके {N1:e} भाव, {S1}, में स्थित है, जो इसकी स्वराशि है।",
    ),
    (
        "{P} occupies your {N} house, {S}, its exaltation sign.",
        "{P1} आपके {N1:e} भाव, {S1}, में स्थित है, जो इसकी उच्च राशि है।",
    ),
    (
        "{P} occupies your {N} house, {S}, its debilitation sign.",
        "{P1} आपके {N1:e} भाव, {S1}, में स्थित है, जो इसकी नीच राशि है।",
    ),
    (
        "{P}, the kāraka JyotAI shows for {DOM}, is placed in your {N} house.",
        "{P1}, जिसे JyotAI {DOM1} के कारक के रूप में दिखाता है, आपके {N1:e} भाव में स्थित है।",
    ),
    (
        "{P} is also the kāraka JyotAI shows for {DOM}.",
        "{P1} वह कारक भी है जिसे JyotAI {DOM1} के लिए दिखाता है।",
    ),
    (
        "Periods the answer names: {P} Mahadasha / {P} Antardasha ({D} to {D}); and {P} "
        "Mahadasha / {P} Antardasha ({D} to {D}, continuing past the window).",
        "उत्तर में बताई गई अवधियाँ: {P1} महादशा / {P2} अंतर्दशा ({D1} से {D2}); और {P3} महादशा / "
        "{P4} अंतर्दशा ({D3} से {D4}, इस अवधि के बाद भी जारी)।",
    ),
    (
        "{P} Mahadasha / {P} Antardasha ({D} to {D})",
        "{P1} महादशा / {P2} अंतर्दशा ({D1} से {D2})",
    ),
    (
        "{P} Mahadasha / {P} Antardasha ({D} to {D}, continuing past the window)",
        "{P1} महादशा / {P2} अंतर्दशा ({D1} से {D2}, इस अवधि के बाद भी जारी)",
    ),
    (
        "Your Antardasha changes from {P} to {P} on {D}.",
        "{D1} को आपकी अंतर्दशा {P1} से {P2} में बदलती है।",
    ),
    (
        "Your Mahadasha changes from {P} to {P} on {D}.",
        "{D1} को आपकी महादशा {P1} से {P2} में बदलती है।",
    ),
    (
        "No reviewed {DOM} rule is shown for your chart, so JyotAI shows the "
        "calculated {DOM} factors in your D1 chart without reading meaning into them: {T}",
        "आपकी कुंडली के लिए कोई समीक्षित {DOM1} नियम नहीं दिखाया जाता, इसलिए JyotAI आपकी D1 "
        "कुंडली में {DOM2} से जुड़े गणना किए गए कारक, उनमें कोई अर्थ पढ़े बिना, दिखाता है: {T1}",
    ),
    (
        "Your D1 chart has reviewed natal {DOM} context, shown below; JyotAI also shows the "
        "calculated {DOM} factors in your D1 chart without reading meaning into them: {T}",
        "आपकी D1 कुंडली में समीक्षित जन्म-कुंडली {DOM1} संदर्भ है, जो नीचे दिखाया गया है; JyotAI "
        "आपकी D1 कुंडली में {DOM2} से जुड़े गणना किए गए कारक भी, उनमें कोई अर्थ पढ़े बिना, "
        "दिखाता है: {T1}",
    ),
    (
        "No reviewed rule for {DOM} exists yet, so JyotAI shows the calculated {DOM} "
        "factors in your D1 chart without reading meaning into them: {T}",
        "{DOM1} के लिए अभी कोई समीक्षित नियम नहीं है, इसलिए JyotAI आपकी D1 कुंडली में {DOM2} "
        "से जुड़े गणना किए गए कारक, उनमें कोई अर्थ पढ़े बिना, दिखाता है: {T1}",
    ),
    (
        "your {N} lord, {P}, is in the {N} house and {P} is in the {N} house.",
        "आपके {N1:e} भाव का स्वामी, {P1}, {N2:e} भाव में है और {P2} {N3:e} भाव में है।",
    ),
    (
        "your {N} lord, {P}, is in the {N} house, your {N} lord, {P}, is in the {N} house and "
        "{P} is in the {N} house.",
        "आपके {N1:e} भाव का स्वामी, {P1}, {N2:e} भाव में है, आपके {N3:e} भाव का स्वामी, {P2}, "
        "{N4:e} भाव में है और {P3} {N5:e} भाव में है।",
    ),
    (
        "your {N} lord, {P}, is in the {N} house, and {PL} are in the {N} house.",
        "आपके {N1:e} भाव का स्वामी, {P1}, {N2:e} भाव में है, और {PL1} {N3:e} भाव में हैं।",
    ),
    (
        "your {N} lord, {P}, is in the {N} house and {PL} are in the {N} and {N} houses.",
        "आपके {N1:e} भाव का स्वामी, {P1}, {N2:e} भाव में है और {PL1} {N3:e} और {N4:e} भावों में हैं।",
    ),
    (
        "your {N} lord, {P}, is in the {N} house, your {N} lord, {P}, is in the {N} house, and "
        "{PL} are in the {N} and {N} houses.",
        "आपके {N1:e} भाव का स्वामी, {P1}, {N2:e} भाव में है, आपके {N3:e} भाव का स्वामी, {P2}, "
        "{N4:e} भाव में है, और {PL1} {N5:e} और {N6:e} भावों में हैं।",
    ),
    (
        "your {N} lord, {P}, is in the {N} house.",
        "आपके {N1:e} भाव का स्वामी, {P1}, {N2:e} भाव में है।",
    ),
    (
        "This placement is being considered only as contextual natal evidence for learning and "
        "education.",
        "इस स्थिति को केवल अध्ययन और शिक्षा के लिए जन्म-कुंडली के संदर्भ-साक्ष्य के रूप में देखा जा रहा है।",
    ),
    (
        "This placement is being considered only as contextual natal evidence for "
        "children-related matters.",
        "इस स्थिति को केवल संतान संबंधी विषयों के लिए जन्म-कुंडली के संदर्भ-साक्ष्य के रूप में देखा जा रहा है।",
    ),
    (
        "This placement is being considered only as contextual natal evidence for marriage "
        "matters.",
        "इस स्थिति को केवल विवाह संबंधी विषयों के लिए जन्म-कुंडली के संदर्भ-साक्ष्य के रूप में देखा जा रहा है।",
    ),
    (
        "This placement is being considered only as contextual natal evidence for property "
        "matters.",
        "इस स्थिति को केवल संपत्ति संबंधी विषयों के लिए जन्म-कुंडली के संदर्भ-साक्ष्य के रूप में देखा जा रहा है।",
    ),
    (
        "{P} is not your {N} lord, does not occupy or aspect your {N} house and has no aspect or "
        "same-sign relationship with {P}.",
        "{P1} आपके {N1:e} भाव का स्वामी नहीं है, आपके {N2:e} भाव में स्थित नहीं है और उस पर "
        "दृष्टि नहीं डालता, और {P2} के साथ इसका न दृष्टि-संबंध है, न एक राशि का संबंध।",
    ),
    (
        "{P} is not your {N} lord, does not aspect your {N} house and does not aspect your {N} "
        "lord.",
        "{P1} आपके {N1:e} भाव का स्वामी नहीं है, आपके {N2:e} भाव पर दृष्टि नहीं डालता और आपके "
        "{N3:e} भाव के स्वामी पर दृष्टि नहीं डालता।",
    ),
    (
        "Your {N} lord is {P}, in your {N} house.",
        "आपके {N1:e} भाव का स्वामी {P1} है, आपके {N2:e} भाव में।",
    ),
    (
        "Your {N} lord is {P}.",
        "आपके {N1:e} भाव का स्वामी {P1} है।",
    ),
    (
        "{P}, your {N} lord, is placed in the {N} house.",
        "आपके {N1:e} भाव का स्वामी {P1} {N2:e} भाव में स्थित है।",
    ),
    (
        "Shared house, the {N}: the reviewed indication about your {N} lord's placement concerns "
        "your {N} house, and {P}, the Antardasha lord ({D} to {D}), occupies your {N} house.",
        "साझा भाव, {N1}: आपके {N2:e} भाव के स्वामी की स्थिति से जुड़ा समीक्षित संकेत आपके {N3:e} "
        "भाव से संबंधित है, और अंतर्दशा का स्वामी {P1} ({D1} से {D2}) आपके {N4:e} भाव में स्थित "
        "है।",
    ),
    (
        "Shared house, the {N}: the reviewed indication about your {N} lord's placement concerns "
        "your {N} house, and {P}, the Mahadasha lord ({D} to {D}), occupies your {N} house.",
        "साझा भाव, {N1}: आपके {N2:e} भाव के स्वामी की स्थिति से जुड़ा समीक्षित संकेत आपके {N3:e} "
        "भाव से संबंधित है, और महादशा का स्वामी {P1} ({D1} से {D2}) आपके {N4:e} भाव में स्थित "
        "है।",
    ),
    (
        "{P} and {P} are in the same sign.",
        "{P1} और {P2} एक ही राशि में हैं।",
    ),
    (
        "{P} is in the same sign as your {N} lord.",
        "{P1} आपके {N1:e} भाव के स्वामी वाली राशि में है।",
    ),
    (
        "{P} does not aspect your {N} house.",
        "{P1} आपके {N1:e} भाव पर दृष्टि नहीं डालता।",
    ),
    (
        "For {Y}, the calculated Vimshottari periods are: {TL}",
        "{Y1} के लिए गणना की गई विंशोत्तरी अवधियाँ ये हैं: {TL1}",
    ),
    (
        "{P} Mahadasha, {P} Antardasha: source MD {D} to {D} UTC; local source MD {D} to {D}; "
        "source AD {D} to {D} UTC; local source AD {D} to {D}; overlap with {Y} {D} to {D} UTC "
        "(end exclusive); local overlap {D} to {D} (end exclusive).",
        "{P1} महादशा, {P2} अंतर्दशा: स्रोत महादशा {D1} से {D2} UTC; स्थानीय स्रोत महादशा {D3} से "
        "{D4}; स्रोत अंतर्दशा {D5} से {D6} UTC; स्थानीय स्रोत अंतर्दशा {D7} से {D8}; {Y1} के साथ "
        "साझा समय {D9} से {D10} UTC (अंतिम तिथि शामिल नहीं); स्थानीय साझा समय {D11} से {D12} "
        "(अंतिम तिथि शामिल नहीं)।",
    ),
    (
        "These calculated periods alone do not establish a promotion, salary change, job change, "
        "other event, or exact date.",
        "केवल ये गणना की गई अवधियाँ किसी पदोन्नति, वेतन-परिवर्तन, नौकरी-परिवर्तन, अन्य घटना या "
        "सटीक तिथि को स्थापित नहीं करतीं।",
    ),
    (
        "{P} Antardasha (secondary) in {P} Mahadasha: {D} to {D}.",
        "{P2} महादशा में {P1} अंतर्दशा (गौण): {D1} से {D2}।",
    ),
    (
        "{P} Antardasha (secondary) in {P} Mahadasha: {D} to {D} (continues past the window).",
        "{P2} महादशा में {P1} अंतर्दशा (गौण): {D1} से {D2} (इस अवधि के बाद भी जारी)।",
    ),
    (
        "The reviewed timing indication for {P} Mahadasha applies ({MD}–{MD}).",
        "{P1} महादशा का समीक्षित समय-संकेत लागू होता है ({MD1}–{MD2})।",
    ),
    (
        "{P}, lord of your {NL} houses, and {P}, lord of your {N} house, aspect each other from "
        "your {N} and {N} houses.",
        "आपके {NL1:e} भावों का स्वामी {P1} और आपके {N1:e} भाव का स्वामी {P2} आपके {N2:e} और "
        "{N3:e} भावों से एक-दूसरे पर दृष्टि डालते हैं।",
    ),
    (
        "{P}, lord of your {N} house, and {P}, lord of your {NL} houses, aspect each other from "
        "your {N} and {N} houses.",
        "आपके {N1:e} भाव का स्वामी {P1} और आपके {NL1:e} भावों का स्वामी {P2} आपके {N2:e} और "
        "{N3:e} भावों से एक-दूसरे पर दृष्टि डालते हैं।",
    ),
    (
        "{P}, lord of your {NL} houses, and {P}, lord of your {NL} houses, aspect each other "
        "from your {N} and {N} houses.",
        "आपके {NL1:e} भावों का स्वामी {P1} और आपके {NL2:e} भावों का स्वामी {P2} आपके {N1:e} और "
        "{N2:e} भावों से एक-दूसरे पर दृष्टि डालते हैं।",
    ),
    (
        "Shared period, {D} to {D}: the window of the reviewed timing indication for {P} "
        "Mahadasha with {P} Antardasha ({D} to {D}) overlaps {P} Mahadasha, {P} Antardasha "
        "segment ({D} to {D}).",
        "साझा अवधि, {D1} से {D2}: {P1} महादशा के साथ {P2} अंतर्दशा ({D3} से {D4}) के समीक्षित "
        "समय-संकेत की अवधि {P3} महादशा, {P4} अंतर्दशा खंड ({D5} से {D6}) के साथ समय साझा करती "
        "है।",
    ),
    (
        "Brihat Parāśara Horā Śāstra, {Q}, verse {NUM}",
        "बृहत् पाराशर होरा शास्त्र, {Q1}, श्लोक {NUM1}",
    ),
    (
        "The periods above are calculated facts and are not read as a time of financial gain.",
        "ऊपर दी गई अवधियाँ गणना से प्राप्त तथ्य हैं और इन्हें आर्थिक लाभ का समय नहीं माना जाता।",
    ),
    (
        "{Q}-phala verse {NUM}; PDF p. {NUM}",
        "{Q1}-फल श्लोक {NUM1}; PDF पृ. {NUM2}",
    ),
    (
        "{P} Mahadasha (primary) and Antardasha (secondary).",
        "{P1} महादशा (प्रमुख) और अंतर्दशा (गौण)।",
    ),
    (
        "{P} (your {N} lord) Mahadasha (primary) and Antardasha (secondary).",
        "{P1} (आपके {N1:e} भाव का स्वामी) महादशा (प्रमुख) और अंतर्दशा (गौण)।",
    ),
    (
        "These are calculated chart facts; they do not predict whether or when a marriage will "
        "happen.",
        "ये गणना से प्राप्त कुंडली-तथ्य हैं; ये नहीं बताते कि विवाह कब या क्या होने वाला है।",
    ),
    (
        "The reviewed Career evidence gives contextual placement themes, but does not rank "
        "personal career strengths.",
        "समीक्षित करियर साक्ष्य स्थिति के संदर्भ-विषय बताता है, पर व्यक्तिगत करियर-क्षमताओं का "
        "क्रम तय नहीं करता।",
    ),
    (
        "In {Y} your calculated Vimshottari periods are {P} Mahadasha with {P} Antardasha "
        "({MD}–{MD}), then {P} Mahadasha with {P} Antardasha ({MD}–{MD}) and {P} Antardasha "
        "({MD}–{MD}).",
        "{Y1} में आपकी गणना की गई विंशोत्तरी अवधियाँ हैं: {P1} महादशा, साथ में {P2} अंतर्दशा "
        "({MD1}–{MD2}), फिर {P3} महादशा, साथ में {P4} अंतर्दशा ({MD3}–{MD4}) और {P5} अंतर्दशा "
        "({MD5}–{MD6})।",
    ),
    (
        "In {Y} your calculated Vimshottari periods are {P} Mahadasha with {P} Antardasha "
        "({MD}–{MD}), then {P} Mahadasha with {P} Antardasha ({MD}–{MD}).",
        "{Y1} में आपकी गणना की गई विंशोत्तरी अवधियाँ हैं: {P1} महादशा, साथ में {P2} अंतर्दशा "
        "({MD1}–{MD2}), फिर {P3} महादशा, साथ में {P4} अंतर्दशा ({MD3}–{MD4})।",
    ),
    (
        "{P} Antardasha ({D} to {D}): the same lord as the Mahadasha, stated above.",
        "{P1} अंतर्दशा ({D1} से {D2}): महादशा वाला ही स्वामी, जैसा ऊपर बताया गया है।",
    ),
    (
        "No reviewed timing indication applies.",
        "कोई समीक्षित समय-संकेत लागू नहीं होता।",
    ),
    (
        "The reviewed indication about your {N} lord's placement concerns your {N} house, and "
        "{P}, the Antardasha lord ({D} to {D}), occupies your {N} house.",
        "आपके {N1:e} भाव के स्वामी की स्थिति से जुड़ा समीक्षित संकेत आपके {N2:e} भाव से संबंधित "
        "है, और अंतर्दशा का स्वामी {P1} ({D1} से {D2}) आपके {N3:e} भाव में स्थित है।",
    ),
    (
        "The reviewed indication about your {N} lord's placement concerns your {N} house, and "
        "{P}, the Mahadasha lord ({D} to {D}), occupies your {N} house.",
        "आपके {N1:e} भाव के स्वामी की स्थिति से जुड़ा समीक्षित संकेत आपके {N2:e} भाव से संबंधित "
        "है, और महादशा का स्वामी {P1} ({D1} से {D2}) आपके {N3:e} भाव में स्थित है।",
    ),
    (
        "{S} is ruled by {P}, so {P} is your {N} lord as well.",
        "{S1} का स्वामी {P1} है, इसलिए {P2} आपके {N1:e} भाव का स्वामी भी है।",
    ),
    (
        "exact-event Career methodology",
        "सटीक घटना बताने वाली करियर पद्धति",
    ),
    (
        "A reviewed timing indication applies in {Y} and none applies in {Y}.",
        "{Y1} में एक समीक्षित समय-संकेत लागू होता है और {Y2} में कोई नहीं।",
    ),
    (
        "In {Y}, the reviewed timing indication for {P} Mahadasha with {P} Antardasha applies "
        "({MD}–{MD}).",
        "{Y1} में {P1} महादशा के साथ {P2} अंतर्दशा का समीक्षित समय-संकेत लागू होता है ({MD1}–{MD2})।",
    ),
    (
        "In {Y}, the reviewed timing indication for {P} Mahadasha applies ({MD}–{MD}).",
        "{Y1} में {P1} महादशा का समीक्षित समय-संकेत लागू होता है ({MD1}–{MD2})।",
    ),
    (
        "In {Y}, no reviewed timing indication applies.",
        "{Y1} में कोई समीक्षित समय-संकेत लागू नहीं होता।",
    ),
    (
        "Only in {Y}: {T}",
        "केवल {Y1} में: {T1}",
    ),
    (
        "The reviewed timing indication for {P} Mahadasha with {P} Antardasha applies ({MD}–{MD}).",
        "{P1} महादशा के साथ {P2} अंतर्दशा का समीक्षित समय-संकेत लागू होता है ({MD1}–{MD2})।",
    ),
    (
        "your {N} house",
        "आपका {N1} भाव",
    ),
    (
        "BPHS (selected edition), {Q}, verse {NUM}; PDF p. {NUM} (printed p. {NUM}) (provisional "
        "rule {Q})",
        "BPHS (चयनित संस्करण), {Q1}, श्लोक {NUM1}; PDF पृ. {NUM2} (मुद्रित पृ. {NUM3}) (अस्थायी नियम {Q2})",
    ),
    (
        "BPHS (selected edition), {Q}, verse {NUM}; PDF p. {NUM} (provisional rule {Q})",
        "BPHS (चयनित संस्करण), {Q1}, श्लोक {NUM1}; PDF पृ. {NUM2} (अस्थायी नियम {Q2})",
    ),
    (
        "BPHS (selected edition), {Q}, verse {NUM}; PDF p. {NUM} (printed p. {NUM}) (reviewed "
        "timing rule {Q})",
        "BPHS (चयनित संस्करण), {Q1}, श्लोक {NUM1}; PDF पृ. {NUM2} (मुद्रित पृ. {NUM3}) (समीक्षित "
        "समय-नियम {Q2})",
    ),
    (
        "your {N} lord, {P}, is in the {N} house, {PL} is in the {N} house and {P} is in the {N} "
        "house.",
        "आपके {N1:e} भाव का स्वामी, {P1}, {N2:e} भाव में है, {PL1} {N3:e} भाव में है और {P2} "
        "{N4:e} भाव में है।",
    ),
    (
        "your {N} lord, {P}, is in the {N} house, {P} is in the {N} house, {P} is in the {N} "
        "house and {P} is in the {N} house.",
        "आपके {N1:e} भाव का स्वामी, {P1}, {N2:e} भाव में है, {P2} {N3:e} भाव में है, {P3} {N4:e} "
        "भाव में है और {P4} {N5:e} भाव में है।",
    ),
    (
        "your {N} lord, {P}, is in the {N} house, {P} is in the {N} house and {P} is in the {N} "
        "house.",
        "आपके {N1:e} भाव का स्वामी, {P1}, {N2:e} भाव में है, {P2} {N3:e} भाव में है और {P3} "
        "{N4:e} भाव में है।",
    ),
    (
        "your {NL} lord, {P}, is in the {N} house and {P} is in the {N} house.",
        "आपके {NL1:e} भावों का स्वामी, {P1}, {N1:e} भाव में है और {P2} {N2:e} भाव में है।",
    ),
    (
        "your {NL} lord, {P}, is in the {N} house.",
        "आपके {NL1:e} भावों का स्वामी, {P1}, {N1:e} भाव में है।",
    ),
    (
        "This evidence does not establish a specific spiritual outcome, certainty, or timing.",
        "यह साक्ष्य किसी विशिष्ट आध्यात्मिक परिणाम, निश्चितता या समय को स्थापित नहीं करता।",
    ),
    (
        "This evidence does not establish a specific business result, profit, certainty, or "
        "timing.",
        "यह साक्ष्य किसी विशिष्ट व्यावसायिक परिणाम, मुनाफ़े, निश्चितता या समय को स्थापित नहीं करता।",
    ),
    (
        "This evidence does not establish a specific outcome, certainty, or timing.",
        "यह साक्ष्य किसी विशिष्ट परिणाम, निश्चितता या समय को स्थापित नहीं करता।",
    ),
    (
        "This placement is being considered only as contextual natal evidence for "
        "spirituality-related matters.",
        "इस स्थिति को केवल आध्यात्मिकता संबंधी विषयों के लिए जन्म-कुंडली के संदर्भ-साक्ष्य के रूप में देखा जा रहा है।",
    ),
    (
        "This placement is being considered only as contextual natal evidence for an overall "
        "reading.",
        "इस स्थिति को केवल समग्र पाठ के लिए जन्म-कुंडली के संदर्भ-साक्ष्य के रूप में देखा जा रहा है।",
    ),
    (
        "No reviewed timing rule exists for an overall reading yet.",
        "समग्र पाठ के लिए अभी कोई समीक्षित समय-नियम नहीं है।",
    ),
    (
        "{Q}, verse {NUM}; PDF p. {NUM}; running-page label approximately {NUM}.",
        "{Q1}, श्लोक {NUM1}; PDF पृ. {NUM2}; पृष्ठ-शीर्ष पर लगभग {NUM3}।",
    ),
    (
        "Bhavesha-phala, verse {NUM}; PDF p. {NUM}",
        "भावेशफल, श्लोक {NUM1}; PDF पृ. {NUM2}",
    ),
    (
        "Your {NL} lord is {P}, placed in the {N} house.",
        "आपके {NL1:e} भावों का स्वामी {P1} है, जो {N1:e} भाव में स्थित है।",
    ),
    (
        "{P}, your {NL} lord, is placed in the {N} house.",
        "आपके {NL1:e} भावों का स्वामी {P1} {N1:e} भाव में स्थित है।",
    ),
    (
        "Your D9 {N} house is {S}; its lord is {P}.",
        "आपकी D9 कुंडली के {N1:e} भाव में {S1} राशि है; इसका स्वामी {P1} है।",
    ),
    (
        "{P}, your D9 {N} lord, is in {S}, in the {N} house of your D9 chart.",
        "आपकी D9 कुंडली के {N1:e} भाव का स्वामी {P1} {S1} में, आपकी D9 कुंडली के {N2:e} भाव में है।",
    ),
    (
        "The current reviewed Career rules do not establish a future career trajectory: they "
        "cover static D1 placement context.",
        "वर्तमान समीक्षित करियर नियम भविष्य की करियर-दिशा स्थापित नहीं करते: वे D1 स्थिति का "
        "स्थिर संदर्भ बताते हैं।",
    ),
    (
        "The requested month or date precision is not supported by active Career timing rules; "
        "timing was not evaluated.",
        "अनुरोधित महीने या तिथि की सटीकता सक्रिय करियर समय-नियमों में समर्थित नहीं है; समय का "
        "मूल्यांकन नहीं किया गया।",
    ),
    (
        "Parashari principle of sign dignity (svakṣetra own sign, uccha exaltation, nīca "
        "debilitation), as the app calculates it (astrology/derived_facts.py, approved "
        "conventions); no verse of the selected edition located in this repository yet: the "
        "reviewer may supply one",
        "राशिगत स्थिति का पाराशरी सिद्धांत (स्वक्षेत्र स्वराशि, उच्च, नीच), जैसा ऐप इसकी गणना "
        "करता है (astrology/derived_facts.py, स्वीकृत परंपराएँ); इस संग्रह में चयनित संस्करण का "
        "कोई श्लोक अभी नहीं मिला: समीक्षक कोई श्लोक दे सकते हैं",
    ),
    (
        "Parashari principle of the kendras (angular houses: {NL}), as the app classifies houses "
        "(astrology/derived_facts.py); no verse of the selected edition located in this "
        "repository yet: the reviewer may supply one",
        "केंद्रों का पाराशरी सिद्धांत (केंद्र भाव: {NL1}), जैसा ऐप भावों का वर्गीकरण करता है "
        "(astrology/derived_facts.py); इस संग्रह में चयनित संस्करण का कोई श्लोक अभी नहीं मिला: "
        "समीक्षक कोई श्लोक दे सकते हैं",
    ),
    (
        "Your {P} Mahadasha, {P} Antardasha in {Y} matches a reviewed BPHS timing rule.",
        "{Y1} में आपकी {P1} महादशा, {P2} अंतर्दशा एक समीक्षित BPHS समय-नियम से मेल खाती है।",
    ),
    (
        "Timing: the reviewed timing indication for {P} Mahadasha with {P} Antardasha applies.",
        "समय: {P1} महादशा के साथ {P2} अंतर्दशा का समीक्षित समय-संकेत लागू होता है।",
    ),
    (
        "Reviewed Career timing context: sub-period {MD}–{MD}: {X}",
        "समीक्षित करियर समय-संदर्भ: उप-अवधि {MD1}–{MD2}: {X1}",
    ),
    (
        "Reviewed Career timing context: sub-period throughout {Y}: {X}",
        "समीक्षित करियर समय-संदर्भ: उप-अवधि, पूरे {Y1} में: {X1}",
    ),
    (
        "This sub-period corresponds to {P} Mahadasha and {P} Antardasha, with natal {P} in its "
        "own sign or exaltation sign.",
        "यह उप-अवधि {P1} महादशा और {P2} अंतर्दशा की है, जब जन्म-कुंडली में {P3} अपनी स्वराशि या "
        "उच्च राशि में है।",
    ),
    (
        "no kendra/trikona/{N}-house branch",
        "केंद्र/त्रिकोण/{N1} भाव वाली कोई शाखा नहीं",
    ),
    (
        "no vv.{NUM}–{NUM}",
        "श्लोक {NUM1}–{NUM2} नहीं",
    ),
    (
        "no AD strengthening beyond the complete AD interval",
        "पूरी अंतर्दशा अवधि से आगे अंतर्दशा का कोई बढ़ाव नहीं",
    ),
    (
        "no employment, promotion, office, authority, government-role, income, or salary-change "
        "guarantee",
        "रोज़गार, पदोन्नति, पद, अधिकार, सरकारी भूमिका, आय या वेतन-परिवर्तन का कोई आश्वासन नहीं",
    ),
    (
        "Approved rule: the reviewed indication about your {N} lord's placement.",
        "स्वीकृत नियम: आपके {N1:e} भाव के स्वामी की स्थिति से जुड़ा समीक्षित संकेत।",
    ),
    (
        "The reviewed source permits: {X}",
        "समीक्षित स्रोत यह कहने की अनुमति देता है: {X1}",
    ),
    (
        "It does not establish a profession, promotion, or event date.",
        "यह कोई पेशा, पदोन्नति या घटना की तिथि स्थापित नहीं करता।",
    ),
    (
        "{P} Antardasha (secondary) in {P} Mahadasha: {D} to {D} (continues past the period "
        "asked about).",
        "{P2} महादशा में {P1} अंतर्दशा (गौण): {D1} से {D2} (पूछी गई अवधि के बाद भी जारी)।",
    ),
    (
        "The reviewed indication about your {N} lord's placement",
        "आपके {N1:e} भाव के स्वामी की स्थिति से जुड़ा समीक्षित संकेत",
    ),
    (
        "The reviewed timing indication for {P} Mahadasha",
        "{P1} महादशा का समीक्षित समय-संकेत",
    ),
    (
        "The reviewed timing indication for {P} Mahadasha with {P} Antardasha",
        "{P1} महादशा के साथ {P2} अंतर्दशा का समीक्षित समय-संकेत",
    ),
    (
        "Your D1 chart contains reviewed contextual evidence relevant to {DOM}.",
        "आपकी D1 कुंडली में {DOM1} से संबंधित समीक्षित संदर्भ-साक्ष्य है।",
    ),
    (
        "Your D1 chart contains multiple reviewed indications relevant to {DOM}.",
        "आपकी D1 कुंडली में {DOM1} से संबंधित कई समीक्षित संकेत हैं।",
    ),
    (
        "No approved exact-month promotion methodology is available, so I cannot identify a "
        "promotion month.",
        "सटीक महीने में पदोन्नति बताने की कोई स्वीकृत पद्धति उपलब्ध नहीं है, इसलिए मैं पदोन्नति "
        "का महीना नहीं बता सकता।",
    ),
    (
        "No reviewed method answers this kind of timing question, so the answer gives no date "
        "for an event.",
        "कोई समीक्षित पद्धति इस प्रकार के समय-प्रश्न का उत्तर नहीं देती, इसलिए उत्तर किसी घटना "
        "की तिथि नहीं देता।",
    ),
    (
        "No approved Career rule identifies a profession from this chart.",
        "कोई स्वीकृत करियर नियम इस कुंडली से कोई पेशा नहीं पहचानता।",
    ),
    (
        "Calculated link: {P}, your Antardasha lord ({MD}–{MD}), aspects your {N} lord.",
        "गणना से प्राप्त संबंध: आपकी अंतर्दशा का स्वामी {P1} ({MD1}–{MD2}) आपके {N1:e} भाव के "
        "स्वामी पर दृष्टि डालता है।",
    ),
    (
        "Calculated link: {P}, your Antardasha lord ({MD}–{MD}), aspects your {N} house.",
        "गणना से प्राप्त संबंध: आपकी अंतर्दशा का स्वामी {P1} ({MD1}–{MD2}) आपके {N1:e} भाव पर दृष्टि डालता है।",
    ),
    (
        "Calculated link: {P}, your Mahadasha lord, aspects your {N} lord throughout {Y}.",
        "गणना से प्राप्त संबंध: आपकी महादशा का स्वामी {P1} पूरे {Y1} में आपके {N1:e} भाव के "
        "स्वामी पर दृष्टि डालता है।",
    ),
    (
        "Calculated link: {P}, your Mahadasha lord, aspects your {N} house throughout {Y}.",
        "गणना से प्राप्त संबंध: आपकी महादशा का स्वामी {P1} पूरे {Y1} में आपके {N1:e} भाव पर दृष्टि डालता है।",
    ),
    (
        "No shared planet, house, or period was found between the reviewed Career indication and "
        "the {Y} Dasha periods among the calculated links.",
        "गणना किए गए संबंधों में समीक्षित करियर संकेत और {Y1} की दशा-अवधियों के बीच कोई साझा "
        "ग्रह, भाव या अवधि नहीं मिली।",
    ),
    (
        "Finding none is not evidence for or against any indication.",
        "कुछ न मिलना किसी संकेत के पक्ष या विपक्ष में साक्ष्य नहीं है।",
    ),
    (
        "{P} is not your {N} lord, does not occupy or aspect your {N} house and is not in the "
        "same sign as your {N} lord.",
        "{P1} आपके {N1:e} भाव का स्वामी नहीं है, आपके {N2:e} भाव में स्थित नहीं है और उस पर "
        "दृष्टि नहीं डालता, और आपके {N3:e} भाव के स्वामी वाली राशि में नहीं है।",
    ),
    (
        "Precision: broad period.",
        "सटीकता: व्यापक अवधि।",
    ),
    (
        "Precision: sub-period.",
        "सटीकता: उप-अवधि।",
    ),
    (
        "Approved Career timing interpretation: {T}",
        "स्वीकृत करियर समय-व्याख्या: {T1}",
    ),
    (
        "Vimshottari Mahadasha: {X}",
        "विंशोत्तरी महादशा: {X1}",
    ),
    (
        "Source period {D} to {D} UTC; requested intersection {D} to {D} UTC (end exclusive).",
        "स्रोत अवधि {D1} से {D2} UTC; अनुरोधित साझा अवधि {D3} से {D4} UTC (अंतिम तिथि शामिल नहीं)।",
    ),
    (
        "This matched the rule's required chart fact.",
        "यह नियम के लिए आवश्यक कुंडली-तथ्य से मेल खाया।",
    ),
    (
        "{P}, your {N} lord, is placed in the {N} house of your D9 chart.",
        "आपके {N1:e} भाव का स्वामी {P1} आपकी D9 कुंडली के {N2:e} भाव में स्थित है।",
    ),
    (
        "For {Y}, the calculated Vimshottari periods are: {T}",
        "{Y1} के लिए गणना की गई विंशोत्तरी अवधियाँ ये हैं: {T1}",
    ),
    (
        "{P} and {P} are both in {S}, your {N} house: {P} is in the {N} sign counted from {P}'s "
        "sign.",
        "{P1} और {P2} दोनों {S1} में, आपके {N1:e} भाव में हैं: {P3} {P4} की राशि से गिनने पर "
        "{N2:i} राशि में है।",
    ),
    (
        "{P}, lord of your {NL} houses, and {P}, lord of your {N} house, aspect each other from "
        "your {N} and {N} houses and are each in a sign the other rules ({P} in {S}, {P} in "
        "{S}).",
        "आपके {NL1:e} भावों का स्वामी {P1} और आपके {N1:e} भाव का स्वामी {P2} आपके {N2:e} और "
        "{N3:e} भावों से एक-दूसरे पर दृष्टि डालते हैं और दोनों एक-दूसरे की राशि में हैं ({P3} "
        "{S1} में, {P4} {S2} में)।",
    ),
    (
        "{P}, lord of your {N} house, and {P}, lord of your {N} house, aspect each other from "
        "your {N} and {N} houses and are each in a sign the other rules ({P} in {S}, {P} in "
        "{S}).",
        "आपके {N1:e} भाव का स्वामी {P1} और आपके {N2:e} भाव का स्वामी {P2} आपके {N3:e} और {N4:e} "
        "भावों से एक-दूसरे पर दृष्टि डालते हैं और दोनों एक-दूसरे की राशि में हैं ({P3} {S1} में, "
        "{P4} {S2} में)।",
    ),
    (
        "{P}, lord of your {N} house, and {P}, lord of your {N} house, are each in a sign the "
        "other rules ({P} in {S}, {P} in {S}).",
        "आपके {N1:e} भाव का स्वामी {P1} और आपके {N2:e} भाव का स्वामी {P2} दोनों एक-दूसरे की राशि "
        "में हैं ({P3} {S1} में, {P4} {S2} में)।",
    ),
    (
        "{P}, lord of your {NL} houses, and {P}, lord of your {N} house, are each in a sign the "
        "other rules ({P} in {S}, {P} in {S}).",
        "आपके {NL1:e} भावों का स्वामी {P1} और आपके {N1:e} भाव का स्वामी {P2} दोनों एक-दूसरे की "
        "राशि में हैं ({P3} {S1} में, {P4} {S2} में)।",
    ),
    (
        "{P}, lord of your {N} house, and {P}, lord of your {NL} houses, are each in a sign the "
        "other rules ({P} in {S}, {P} in {S}).",
        "आपके {N1:e} भाव का स्वामी {P1} और आपके {NL1:e} भावों का स्वामी {P2} दोनों एक-दूसरे की "
        "राशि में हैं ({P3} {S1} में, {P4} {S2} में)।",
    ),
    (
        "Parashari principle of the trikonas (trinal houses: {NL}), as the app classifies houses "
        "(astrology/derived_facts.py); no verse of the selected edition located in this "
        "repository yet: the reviewer may supply one",
        "त्रिकोणों का पाराशरी सिद्धांत (त्रिकोण भाव: {NL1}), जैसा ऐप भावों का वर्गीकरण करता है "
        "(astrology/derived_facts.py); इस संग्रह में चयनित संस्करण का कोई श्लोक अभी नहीं मिला: "
        "समीक्षक कोई श्लोक दे सकते हैं",
    ),
    (
        "{P} is not your {N} lord, does not aspect your {N} house and has no aspect or same-sign "
        "relationship with your {N} lord.",
        "{P1} आपके {N1:e} भाव का स्वामी नहीं है, आपके {N2:e} भाव पर दृष्टि नहीं डालता, और आपके "
        "{N3:e} भाव के स्वामी के साथ इसका न दृष्टि-संबंध है, न एक राशि का संबंध।",
    ),
    (
        "The placement matched that rule's required chart fact.",
        "यह स्थिति उस नियम के लिए आवश्यक कुंडली-तथ्य से मेल खाई।",
    ),
    (
        "This interpretation does not establish: {T}",
        "यह व्याख्या यह स्थापित नहीं करती: {T1}",
    ),
    (
        "The condition matched because {T}",
        "शर्त इसलिए पूरी हुई क्योंकि {T1}",
    ),
    (
        "Condition: {T}",
        "शर्त: {T1}",
    ),
    (
        "The authorized intersection is {D} to {D} (end exclusive); the complete source period "
        "is {D} to {D} (end exclusive).",
        "स्वीकृत साझा अवधि {D1} से {D2} है (अंतिम तिथि शामिल नहीं); पूरी स्रोत अवधि {D3} से {D4} "
        "है (अंतिम तिथि शामिल नहीं)।",
    ),
    (
        "This does not establish an event date or promotion.",
        "यह किसी घटना की तिथि या पदोन्नति स्थापित नहीं करता।",
    ),
    (
        "This does not establish an event or exact date.",
        "यह कोई घटना या सटीक तिथि स्थापित नहीं करता।",
    ),
    (
        "Calculated period: Vimshottari Mahadasha ({P} Mahadasha), {D} to {D} (end exclusive).",
        "गणना की गई अवधि: विंशोत्तरी महादशा ({P1} महादशा), {D1} से {D2} (अंतिम तिथि शामिल नहीं)।",
    ),
    (
        "Calculated period: Vimshottari {P} Mahadasha / {P} Antardasha, {D} to {D} (end "
        "exclusive).",
        "गणना की गई अवधि: विंशोत्तरी {P1} महादशा / {P2} अंतर्दशा, {D1} से {D2} (अंतिम तिथि शामिल नहीं)।",
    ),
    (
        "The requested-date intersection is {D} to {D} (end exclusive).",
        "अनुरोधित तिथियों के साथ साझा अवधि {D1} से {D2} है (अंतिम तिथि शामिल नहीं)।",
    ),
    (
        "For {Y}: {T}",
        "{Y1} के लिए: {T1}",
    ),
    # NEXT-HINDI-02 (owner-approved 2026-12-23): the same with no timing indication to choose.
    (
        "To go deeper, choose the reviewed indication about your {N} lord's placement for its "
        "rule, source and calculated facts, or ask about a named Dasha period.",
        "और गहराई में जाने के लिए, उसके नियम, स्रोत और गणना किए गए तथ्यों के लिए आपके {N1:e} भाव "
        "के स्वामी की स्थिति से जुड़ा समीक्षित संकेत चुनें, या किसी नामित दशा-अवधि के बारे में पूछें।",
    ),
    (
        "To go deeper, choose the reviewed indication about your {N} lord's placement or the "
        "reviewed timing indication for {P} Mahadasha for its rule, source and calculated facts, "
        "or ask about a named Dasha period.",
        "और गहराई में जाने के लिए, उसके नियम, स्रोत और गणना किए गए तथ्यों के लिए आपके {N1:e} भाव "
        "के स्वामी की स्थिति से जुड़ा समीक्षित संकेत या {P1} महादशा का समीक्षित समय-संकेत चुनें, "
        "या किसी नामित दशा-अवधि के बारे में पूछें।",
    ),
    (
        "Which reviewed indication do you mean: the reviewed indication about your {N} lord's "
        "placement or the reviewed timing indication for {P} Mahadasha?",
        "आप किस समीक्षित संकेत की बात कर रहे हैं: आपके {N1:e} भाव के स्वामी की स्थिति से जुड़ा "
        "समीक्षित संकेत या {P1} महादशा का समीक्षित समय-संकेत?",
    ),
    (
        "Which earlier domain do you mean ({Q})?",
        "आप पहले के किस क्षेत्र की बात कर रहे हैं ({Q1})?",
    ),
    (
        "Ask a specific question about that domain.",
        "उस क्षेत्र के बारे में कोई विशिष्ट प्रश्न पूछें।",
    ),
    (
        "No matching reviewed {DOM} interpretation is available.",
        "कोई मेल खाती समीक्षित {DOM1} व्याख्या उपलब्ध नहीं है।",
    ),
    (
        "Some reviewed rules for this area could not be evaluated because the required chart "
        "facts were not available.",
        "इस क्षेत्र के कुछ समीक्षित नियमों का मूल्यांकन नहीं हो सका क्योंकि आवश्यक कुंडली-तथ्य उपलब्ध नहीं थे।",
    ),
    (
        "This reviewed {DOM} rule could not be evaluated.",
        "इस समीक्षित {DOM1} नियम का मूल्यांकन नहीं हो सका।",
    ),
    (
        "First, an independent Jyotish reviewer approves, for each rule, whether its stated "
        "result has a direction or is context only.",
        "पहला, एक स्वतंत्र ज्योतिष समीक्षक हर नियम के लिए स्वीकृत करे कि उसके बताए परिणाम की कोई "
        "दिशा है या वह केवल संदर्भ है।",
    ),
    (
        "Second, the reviewer tags each rule with the part of career it speaks to, such as "
        "opportunity, stability, income, or recognition, so that any ranking is made for one "
        "part at a time and never overall.",
        "दूसरा, समीक्षक हर नियम पर अंकित करे कि वह करियर के किस हिस्से की बात करता है, जैसे "
        "अवसर, स्थिरता, आय या पहचान, ताकि कोई भी क्रम एक समय में एक ही हिस्से के लिए तय हो और "
        "कभी समग्र रूप से नहीं।",
    ),
    (
        "Third, a reviewed, source-backed convention says what to do when two periods carry "
        "different indications.",
        "तीसरा, एक समीक्षित, स्रोत-आधारित परंपरा बताए कि जब दो अवधियों में अलग-अलग संकेत हों तो "
        "क्या किया जाए।",
    ),
    (
        "Fourth, the reviewer signs off on the method with worked test cases.",
        "चौथा, समीक्षक हल किए गए परीक्षण-उदाहरणों के साथ पद्धति को स्वीकृत करे।",
    ),
    (
        "Even then, matches would never be added up or counted to decide between periods.",
        "तब भी, अवधियों के बीच निर्णय के लिए मेल खाने वाले नियमों को कभी जोड़ा या गिना नहीं जाएगा।",
    ),
    (
        "Periods: {P} Mahadasha ({MD}–{MD}), with {P} Antardasha; then {P} Mahadasha "
        "({MD}–{MD}), with {P} Antardasha ({MD}–{MD}), then {P} Antardasha ({MD}–{MD}).",
        "अवधियाँ: {P1} महादशा ({MD1}–{MD2}), साथ में {P2} अंतर्दशा; फिर {P3} महादशा "
        "({MD3}–{MD4}), साथ में {P4} अंतर्दशा ({MD5}–{MD6}), फिर {P5} अंतर्दशा ({MD7}–{MD8})।",
    ),
    (
        "Periods: {P} Mahadasha ({MD}–{MD}), with {P} Antardasha; then {P} Mahadasha "
        "({MD}–{MD}), with {P} Antardasha.",
        "अवधियाँ: {P1} महादशा ({MD1}–{MD2}), साथ में {P2} अंतर्दशा; फिर {P3} महादशा "
        "({MD3}–{MD4}), साथ में {P4} अंतर्दशा।",
    ),
    (
        "Calculated link: {P}, your Antardasha lord ({MD}–{MD}), is in the same sign as your {N} "
        "lord.",
        "गणना से प्राप्त संबंध: आपकी अंतर्दशा का स्वामी {P1} ({MD1}–{MD2}) आपके {N1:e} भाव के "
        "स्वामी वाली राशि में है।",
    ),
    (
        "Calculated link: {P}, your Mahadasha lord, is in the same sign as your {N} lord "
        "throughout {Y}.",
        "गणना से प्राप्त संबंध: आपकी महादशा का स्वामी {P1} पूरे {Y1} में आपके {N1:e} भाव के "
        "स्वामी वाली राशि में है।",
    ),
    (
        "No reviewed timing indication applies in either year.",
        "किसी भी वर्ष में कोई समीक्षित समय-संकेत लागू नहीं होता।",
    ),
    (
        "Would you like me to explain the reviewed indication about your {N} lord's placement, "
        "or why no reviewed Career timing rule matched {Y}?",
        "क्या आप चाहते हैं कि मैं आपके {N1:e} भाव के स्वामी की स्थिति से जुड़ा समीक्षित संकेत "
        "समझाऊँ, या यह कि {Y1} पर कोई समीक्षित करियर समय-नियम क्यों लागू नहीं हुआ?",
    ),
    (
        "Why no reviewed Career timing rule matched {Y}",
        "{Y1} पर कोई समीक्षित करियर समय-नियम क्यों लागू नहीं हुआ",
    ),
    (
        "{P}, the lord of {S} (the sign {P} is in), is in your {N} house, a kendra from the "
        "Lagna and in the {N} sign counted from {P}'s sign, a kendra from {P}.",
        "{S1} का स्वामी {P1} (वह राशि जिसमें {P2} है) आपके {N1:e} भाव में है, जो लग्न से केंद्र "
        "है, और {P3} की राशि से गिनने पर {N2:i} राशि में है, जो {P4} से केंद्र है।",
    ),
    (
        "Explain the reviewed indication about your {N} lord's placement",
        "आपके {N1:e} भाव के स्वामी की स्थिति से जुड़ा समीक्षित संकेत समझाइए",
    ),
    (
        "BPHS (selected edition), {Q}, verse {NUM}; PDF p. {NUM} (printed p. {NUM}); "
        "corroboration: {Q} (provisional signification {Q})",
        "BPHS (चयनित संस्करण), {Q1}, श्लोक {NUM1}; PDF पृ. {NUM2} (मुद्रित पृ. {NUM3}); पुष्टि: "
        "{Q2} (अस्थायी कारकत्व {Q3})",
    ),
    (
        "BPHS (selected edition), {Q}, verse {NUM}; PDF p. {NUM} (printed p. {NUM}) (provisional "
        "signification {Q})",
        "BPHS (चयनित संस्करण), {Q1}, श्लोक {NUM1}; PDF पृ. {NUM2} (मुद्रित पृ. {NUM3}) (अस्थायी "
        "कारकत्व {Q2})",
    ),
    (
        "BPHS (selected edition), {Q}, verse {NUM}; PDF p. {NUM} (provisional signification {Q})",
        "BPHS (चयनित संस्करण), {Q1}, श्लोक {NUM1}; PDF पृ. {NUM2} (अस्थायी कारकत्व {Q2})",
    ),
    # NEXT-V126: a reading a commentary cites, once Pandit Shastri has approved it.
    (
        "BPHS (selected edition), {Q}, verse {NUM}; PDF p. {NUM} (printed p. {NUM}); "
        "corroboration: {Q} (reviewed reading {Q})",
        "BPHS (चयनित संस्करण), {Q1}, श्लोक {NUM1}; PDF पृ. {NUM2} (मुद्रित पृ. {NUM3}); पुष्टि: "
        "{Q2} (समीक्षित पाठ {Q3})",
    ),
    (
        "BPHS (selected edition), {Q}, verse {NUM}; PDF p. {NUM} (printed p. {NUM}) (reviewed "
        "reading {Q})",
        "BPHS (चयनित संस्करण), {Q1}, श्लोक {NUM1}; PDF पृ. {NUM2} (मुद्रित पृ. {NUM3}) (समीक्षित पाठ {Q2})",
    ),
    (
        "No co-reference link was found for this year.",
        "इस वर्ष के लिए कोई साझा संदर्भ-संबंध नहीं मिला।",
    ),
    (
        "This evidence does not establish visa or citizenship outcomes, a specific destination, "
        "certainty, or timing.",
        "यह साक्ष्य वीज़ा या नागरिकता के परिणाम, कोई विशिष्ट गंतव्य, निश्चितता या समय स्थापित नहीं करता।",
    ),
    (
        "This placement is being considered only as contextual natal evidence for travel or "
        "residence-away-from-native-place matters.",
        "इस स्थिति को केवल यात्रा या जन्मस्थान से दूर निवास संबंधी विषयों के लिए जन्म-कुंडली के "
        "संदर्भ-साक्ष्य के रूप में देखा जा रहा है।",
    ),
    (
        "No reviewed timing rule exists for residence away from the birthplace yet.",
        "जन्मस्थान से दूर निवास के लिए अभी कोई समीक्षित समय-नियम नहीं है।",
    ),
    (
        "Parashari principle that the Lagna lord stands for the person and that a planet ruling "
        "two houses joins their matters (house lordship as the app calculates it); no verse of "
        "the selected edition located in this repository yet: the reviewer may supply one",
        "पाराशरी सिद्धांत कि लग्न का स्वामी व्यक्ति का प्रतिनिधि है और दो भावों का स्वामी ग्रह "
        "उनके विषयों को जोड़ता है (भाव-स्वामित्व, जैसा ऐप इसकी गणना करता है); इस संग्रह में "
        "चयनित संस्करण का कोई श्लोक अभी नहीं मिला: समीक्षक कोई श्लोक दे सकते हैं",
    ),
    (
        "{P} is not your {N} lord and does not occupy your {N} house.",
        "{P1} आपके {N1:e} भाव का स्वामी नहीं है और आपके {N2:e} भाव में स्थित नहीं है।",
    ),
    (
        "{P} is not your {N} lord.",
        "{P1} आपके {N1:e} भाव का स्वामी नहीं है।",
    ),
    (
        "{P} is not your {N} lord, does not occupy or aspect your {N} house and does not aspect "
        "your {N} lord.",
        "{P1} आपके {N1:e} भाव का स्वामी नहीं है, आपके {N2:e} भाव में स्थित नहीं है और उस पर "
        "दृष्टि नहीं डालता, और आपके {N3:e} भाव के स्वामी पर दृष्टि नहीं डालता।",
    ),
    (
        "{P} is not your {N} lord, does not occupy your {N} house and does not aspect your {N} "
        "lord.",
        "{P1} आपके {N1:e} भाव का स्वामी नहीं है, आपके {N2:e} भाव में स्थित नहीं है और आपके "
        "{N3:e} भाव के स्वामी पर दृष्टि नहीं डालता।",
    ),
    (
        "Calculated fact (sign dignity): {P} is in its own sign and its exaltation sign.",
        "गणना से प्राप्त तथ्य (राशिगत स्थिति): {P1} अपनी स्वराशि में भी है और उच्च राशि में भी।",
    ),
    (
        "Calculated fact (sign dignity): your {N} lord, {P}, is in its own sign and its "
        "exaltation sign.",
        "गणना से प्राप्त तथ्य (राशिगत स्थिति): आपके {N1:e} भाव का स्वामी, {P1}, अपनी स्वराशि में "
        "भी है और उच्च राशि में भी।",
    ),
    (
        "Shared house, the {N}: the reviewed indication about your {N} lord's placement concerns "
        "your {N} house, and {P}, the Mahadasha lord ({D} to {D}), rules your {N} house.",
        "साझा भाव, {N1}: आपके {N2:e} भाव के स्वामी की स्थिति से जुड़ा समीक्षित संकेत आपके {N3:e} "
        "भाव से संबंधित है, और महादशा का स्वामी {P1} ({D1} से {D2}) आपके {N4:e} भाव का स्वामी "
        "है।",
    ),
    (
        "Shared house, the {N}: the reviewed indication about your {N} lord's placement concerns "
        "your {N} house, and {P}, the Antardasha lord ({D} to {D}), rules your {N} house.",
        "साझा भाव, {N1}: आपके {N2:e} भाव के स्वामी की स्थिति से जुड़ा समीक्षित संकेत आपके {N3:e} "
        "भाव से संबंधित है, और अंतर्दशा का स्वामी {P1} ({D1} से {D2}) आपके {N4:e} भाव का स्वामी "
        "है।",
    ),
    (
        "The reviewed indication about your {N} lord's placement concerns your {N} house, and "
        "{P}, the Mahadasha lord ({D} to {D}), rules your {N} house.",
        "आपके {N1:e} भाव के स्वामी की स्थिति से जुड़ा समीक्षित संकेत आपके {N2:e} भाव से संबंधित "
        "है, और महादशा का स्वामी {P1} ({D1} से {D2}) आपके {N3:e} भाव का स्वामी है।",
    ),
    (
        "The reviewed indication about your {N} lord's placement concerns your {N} house, and "
        "{P}, the Antardasha lord ({D} to {D}), rules your {N} house.",
        "आपके {N1:e} भाव के स्वामी की स्थिति से जुड़ा समीक्षित संकेत आपके {N2:e} भाव से संबंधित "
        "है, और अंतर्दशा का स्वामी {P1} ({D1} से {D2}) आपके {N3:e} भाव का स्वामी है।",
    ),
    (
        "In {Y} your calculated Vimshottari periods are {P} Mahadasha with {P} Antardasha "
        "({MD}–{MD}) and {P} Antardasha ({MD}–{MD}), then {P} Mahadasha with {P} Antardasha "
        "({MD}–{MD}).",
        "{Y1} में आपकी गणना की गई विंशोत्तरी अवधियाँ हैं: {P1} महादशा, साथ में {P2} अंतर्दशा "
        "({MD1}–{MD2}) और {P3} अंतर्दशा ({MD3}–{MD4}), फिर {P4} महादशा, साथ में {P5} अंतर्दशा "
        "({MD5}–{MD6})।",
    ),
    (
        "Periods: {P} Mahadasha ({MD}–{MD}), with {P} Antardasha ({MD}–{MD}), then {P} "
        "Antardasha ({MD}–{MD}); then {P} Mahadasha ({MD}–{MD}), with {P} Antardasha.",
        "अवधियाँ: {P1} महादशा ({MD1}–{MD2}), साथ में {P2} अंतर्दशा ({MD3}–{MD4}), फिर {P3} "
        "अंतर्दशा ({MD5}–{MD6}); फिर {P4} महादशा ({MD7}–{MD8}), साथ में {P5} अंतर्दशा।",
    ),
    (
        "Your D1 7th lord, {P}, is in {S} in D1 and in {S} in D9, so it is vargottama (the same "
        "sign in D1 and D9).",
        "आपकी D1 कुंडली के 7वें भाव का स्वामी, {P1}, D1 में {S1} में और D9 में {S2} में है, "
        "इसलिए यह वर्गोत्तम है (D1 और D9 में एक ही राशि)।",
    ),
    (
        "Your D1 {N} lord, {P}, is in {S} in D1 and in {S} in D9, so it is vargottama (the same "
        "sign in D1 and D9).",
        "आपकी D1 कुंडली के {N1:e} भाव का स्वामी, {P1}, D1 में {S1} में और D9 में {S2} में है, "
        "इसलिए यह वर्गोत्तम है (D1 और D9 में एक ही राशि)।",
    ),
    (
        "Your D1 {W}-house lord is {P}, in the same sign as your {W}-house lord, {P}.",
        "आपकी D1 कुंडली के {W1:e} भाव का स्वामी {P1} है, जो आपके {W2:e} भाव के स्वामी, {P2}, "
        "वाली राशि में है।",
    ),
    (
        "Your D1 {W}-house lord is {P}, placed in the {W} house.",
        "आपकी D1 कुंडली के {W1:e} भाव का स्वामी {P1} है, जो {W2:e} भाव में स्थित है।",
    ),
    (
        "Calculated link: {P}, your Mahadasha lord throughout {Y}, occupies your {N} house.",
        "गणना से प्राप्त संबंध: पूरे {Y1} में आपकी महादशा का स्वामी {P1} आपके {N1:e} भाव में स्थित है।",
    ),
    (
        "Calculated link: {P}, your Mahadasha lord throughout {Y}, aspects your {N} house.",
        "गणना से प्राप्त संबंध: पूरे {Y1} में आपकी महादशा का स्वामी {P1} आपके {N1:e} भाव पर दृष्टि डालता है।",
    ),
    (
        "Calculated link: {P}, your Mahadasha lord throughout {Y}, aspects your {N} lord.",
        "गणना से प्राप्त संबंध: पूरे {Y1} में आपकी महादशा का स्वामी {P1} आपके {N1:e} भाव के "
        "स्वामी पर दृष्टि डालता है।",
    ),
    (
        "Calculated link: {P}, your Mahadasha lord throughout {Y}, is in the same sign as your "
        "{N} lord.",
        "गणना से प्राप्त संबंध: पूरे {Y1} में आपकी महादशा का स्वामी {P1} आपके {N1:e} भाव के "
        "स्वामी वाली राशि में है।",
    ),
    (
        "Calculated link: {P}, your Mahadasha lord throughout {Y}, rules your {N} house, which "
        "the reviewed indication about your {N} lord's placement concerns.",
        "गणना से प्राप्त संबंध: पूरे {Y1} में आपकी महादशा का स्वामी {P1} आपके {N1:e} भाव का "
        "स्वामी है, जिससे आपके {N2:e} भाव के स्वामी की स्थिति से जुड़ा समीक्षित संकेत संबंधित "
        "है।",
    ),
    (
        "Calculated link: {P}, your Mahadasha lord ({MD}–{MD}), occupies your {N} house.",
        "गणना से प्राप्त संबंध: आपकी महादशा का स्वामी {P1} ({MD1}–{MD2}) आपके {N1:e} भाव में स्थित है।",
    ),
    (
        "Calculated link: {P}, your Mahadasha lord ({MD}–{MD}), aspects your {N} house.",
        "गणना से प्राप्त संबंध: आपकी महादशा का स्वामी {P1} ({MD1}–{MD2}) आपके {N1:e} भाव पर दृष्टि डालता है।",
    ),
    (
        "Calculated link: {P}, your Mahadasha lord ({MD}–{MD}), aspects your {N} lord.",
        "गणना से प्राप्त संबंध: आपकी महादशा का स्वामी {P1} ({MD1}–{MD2}) आपके {N1:e} भाव के "
        "स्वामी पर दृष्टि डालता है।",
    ),
    (
        "Calculated link: {P}, your Mahadasha lord ({MD}–{MD}), is in the same sign as your {N} "
        "lord.",
        "गणना से प्राप्त संबंध: आपकी महादशा का स्वामी {P1} ({MD1}–{MD2}) आपके {N1:e} भाव के "
        "स्वामी वाली राशि में है।",
    ),
    (
        "Calculated link: {P}, your Mahadasha lord ({MD}–{MD}), rules your {N} house, which the "
        "reviewed indication about your {N} lord's placement concerns.",
        "गणना से प्राप्त संबंध: आपकी महादशा का स्वामी {P1} ({MD1}–{MD2}) आपके {N1:e} भाव का "
        "स्वामी है, जिससे आपके {N2:e} भाव के स्वामी की स्थिति से जुड़ा समीक्षित संकेत संबंधित "
        "है।",
    ),
    (
        "Calculated link: {P}, your Antardasha lord throughout {Y}, occupies your {N} house.",
        "गणना से प्राप्त संबंध: पूरे {Y1} में आपकी अंतर्दशा का स्वामी {P1} आपके {N1:e} भाव में स्थित है।",
    ),
    (
        "Calculated link: {P}, your Antardasha lord throughout {Y}, aspects your {N} house.",
        "गणना से प्राप्त संबंध: पूरे {Y1} में आपकी अंतर्दशा का स्वामी {P1} आपके {N1:e} भाव पर दृष्टि डालता है।",
    ),
    (
        "Calculated link: {P}, your Antardasha lord throughout {Y}, aspects your {N} lord.",
        "गणना से प्राप्त संबंध: पूरे {Y1} में आपकी अंतर्दशा का स्वामी {P1} आपके {N1:e} भाव के "
        "स्वामी पर दृष्टि डालता है।",
    ),
    (
        "Calculated link: {P}, your Antardasha lord throughout {Y}, is in the same sign as your "
        "{N} lord.",
        "गणना से प्राप्त संबंध: पूरे {Y1} में आपकी अंतर्दशा का स्वामी {P1} आपके {N1:e} भाव के "
        "स्वामी वाली राशि में है।",
    ),
    (
        "Calculated link: {P}, your Antardasha lord throughout {Y}, rules your {N} house, which "
        "the reviewed indication about your {N} lord's placement concerns.",
        "गणना से प्राप्त संबंध: पूरे {Y1} में आपकी अंतर्दशा का स्वामी {P1} आपके {N1:e} भाव का "
        "स्वामी है, जिससे आपके {N2:e} भाव के स्वामी की स्थिति से जुड़ा समीक्षित संकेत संबंधित "
        "है।",
    ),
    (
        "Calculated link: {P}, your Antardasha lord ({MD}–{MD}), rules your {N} house, which the "
        "reviewed indication about your {N} lord's placement concerns.",
        "गणना से प्राप्त संबंध: आपकी अंतर्दशा का स्वामी {P1} ({MD1}–{MD2}) आपके {N1:e} भाव का "
        "स्वामी है, जिससे आपके {N2:e} भाव के स्वामी की स्थिति से जुड़ा समीक्षित संकेत संबंधित "
        "है।",
    ),
    (
        "Calculated link: your {N} lord is also your Antardasha lord throughout {Y}.",
        "गणना से प्राप्त संबंध: पूरे {Y1} में आपके {N1:e} भाव का स्वामी ही आपकी अंतर्दशा का स्वामी भी है।",
    ),
    (
        "Calculated link: your {N} lord is also your Mahadasha lord ({MD}–{MD}).",
        "गणना से प्राप्त संबंध: आपके {N1:e} भाव का स्वामी ही आपकी महादशा का स्वामी भी है ({MD1}–{MD2})।",
    ),
    (
        "{P} Mahadasha (primary) and Antardasha (secondary) ({MD}–{MD}): {T}",
        "{P1} महादशा (प्रमुख) और अंतर्दशा (गौण) ({MD1}–{MD2}): {T1}",
    ),
    (
        "Natal: your {N} lord is {P}, in your {N} house; a reviewed indication exists for this "
        "placement; its wording is withheld pending further review.",
        "जन्म-कुंडली: आपके {N1:e} भाव का स्वामी {P1} है, आपके {N2:e} भाव में; इस स्थिति के लिए "
        "एक समीक्षित संकेत है; इसके शब्द आगे की समीक्षा तक रोके गए हैं।",
    ),
    (
        "A reviewed indication exists for your {N} lord's placement; its wording is withheld "
        "pending further review.",
        "आपके {N1:e} भाव के स्वामी की स्थिति के लिए एक समीक्षित संकेत है; इसके शब्द आगे की समीक्षा तक रोके गए हैं।",
    ),
    (
        "This evidence does not establish popularity, friend count, loyalty, certainty, or timing.",
        "यह साक्ष्य लोकप्रियता, मित्रों की संख्या, निष्ठा, निश्चितता या समय स्थापित नहीं करता।",
    ),
    (
        "This placement is being considered only as contextual natal evidence for friendships "
        "and supportive associations.",
        "इस स्थिति को केवल मित्रता और सहयोगी संबंधों के लिए जन्म-कुंडली के संदर्भ-साक्ष्य के रूप में देखा जा रहा है।",
    ),
    (
        "No reviewed timing rule exists for friendships yet.",
        "मित्रता के लिए अभी कोई समीक्षित समय-नियम नहीं है।",
    ),
    (
        "Shared house, the {N}: the reviewed indication about your {N} lord's placement concerns "
        "your {N} house, and {P}, the Mahadasha lord ({D} to {D}), rules and occupies your {N} "
        "house.",
        "साझा भाव, {N1}: आपके {N2:e} भाव के स्वामी की स्थिति से जुड़ा समीक्षित संकेत आपके {N3:e} "
        "भाव से संबंधित है, और महादशा का स्वामी {P1} ({D1} से {D2}) आपके {N4:e} भाव का स्वामी भी "
        "है और उसमें स्थित भी है।",
    ),
    (
        "Shared house, the {N}: the reviewed indication about your {N} lord's placement concerns "
        "your {N} house, and {P}, the Antardasha lord ({D} to {D}), rules and occupies your {N} "
        "house.",
        "साझा भाव, {N1}: आपके {N2:e} भाव के स्वामी की स्थिति से जुड़ा समीक्षित संकेत आपके {N3:e} "
        "भाव से संबंधित है, और अंतर्दशा का स्वामी {P1} ({D1} से {D2}) आपके {N4:e} भाव का स्वामी "
        "भी है और उसमें स्थित भी है।",
    ),
    (
        "The reviewed indication about your {N} lord's placement concerns your {N} house, and "
        "{P}, the Mahadasha lord ({D} to {D}), rules and occupies your {N} house.",
        "आपके {N1:e} भाव के स्वामी की स्थिति से जुड़ा समीक्षित संकेत आपके {N2:e} भाव से संबंधित "
        "है, और महादशा का स्वामी {P1} ({D1} से {D2}) आपके {N3:e} भाव का स्वामी भी है और उसमें "
        "स्थित भी है।",
    ),
    (
        "The reviewed indication about your {N} lord's placement concerns your {N} house, and "
        "{P}, the Antardasha lord ({D} to {D}), rules and occupies your {N} house.",
        "आपके {N1:e} भाव के स्वामी की स्थिति से जुड़ा समीक्षित संकेत आपके {N2:e} भाव से संबंधित "
        "है, और अंतर्दशा का स्वामी {P1} ({D1} से {D2}) आपके {N3:e} भाव का स्वामी भी है और उसमें "
        "स्थित भी है।",
    ),
    (
        "The reviewed indication about your {N} lord's placement concerns your {N} house, and "
        "{P}, both the Mahadasha lord ({D} to {D}) and the Antardasha lord ({D} to {D}), "
        "occupies your {N} house.",
        "आपके {N1:e} भाव के स्वामी की स्थिति से जुड़ा समीक्षित संकेत आपके {N2:e} भाव से संबंधित "
        "है, और {P1}, जो महादशा का स्वामी ({D1} से {D2}) भी है और अंतर्दशा का स्वामी ({D3} से "
        "{D4}) भी, आपके {N3:e} भाव में स्थित है।",
    ),
    (
        "The reviewed indication about your {N} lord's placement concerns your {N} lord, {P}, "
        "and {P} is both the Mahadasha lord ({D} to {D}) and the Antardasha lord ({D} to {D}).",
        "आपके {N1:e} भाव के स्वामी की स्थिति से जुड़ा समीक्षित संकेत आपके {N2:e} भाव के स्वामी, "
        "{P1}, से संबंधित है, और {P2} महादशा का स्वामी ({D1} से {D2}) भी है और अंतर्दशा का "
        "स्वामी ({D3} से {D4}) भी।",
    ),
    (
        "Both reviewed indications concern your {N} lord, {P}, and {P} is both the Mahadasha "
        "lord ({D} to {D}) and the Antardasha lord ({D} to {D}).",
        "दोनों समीक्षित संकेत आपके {N1:e} भाव के स्वामी, {P1}, से संबंधित हैं, और {P2} महादशा का "
        "स्वामी ({D1} से {D2}) भी है और अंतर्दशा का स्वामी ({D3} से {D4}) भी।",
    ),
    (
        "The reviewed indication about your {N} lord's placement concerns your {N} house; the "
        "reviewed indication about your {N} lord's placement concerns your {N} house; and {P}, "
        "the Mahadasha lord ({D} to {D}), occupies your {N} house and rules your {N} house.",
        "आपके {N1:e} भाव के स्वामी की स्थिति से जुड़ा समीक्षित संकेत आपके {N2:e} भाव से संबंधित "
        "है; आपके {N3:e} भाव के स्वामी की स्थिति से जुड़ा समीक्षित संकेत आपके {N4:e} भाव से "
        "संबंधित है; और महादशा का स्वामी {P1} ({D1} से {D2}) आपके {N5:e} भाव में स्थित है और "
        "आपके {N6:e} भाव का स्वामी है।",
    ),
    (
        "Parashari principle of vargottama (the same sign in the D1 and the D9 Navamsa), as the "
        "app calculates it (application/marriage_d9.py); no verse of the selected edition "
        "located in this repository yet: the reviewer may supply one",
        "वर्गोत्तम का पाराशरी सिद्धांत (D1 और D9 नवांश में एक ही राशि), जैसा ऐप इसकी गणना करता "
        "है (application/marriage_d9.py); इस संग्रह में चयनित संस्करण का कोई श्लोक अभी नहीं "
        "मिला: समीक्षक कोई श्लोक दे सकते हैं",
    ),
    (
        "{P} aspects your {N} house and is in the same sign as your {N} lord.",
        "{P1} आपके {N1:e} भाव पर दृष्टि डालता है और आपके {N2:e} भाव के स्वामी वाली राशि में है।",
    ),
    (
        "{P} occupies your {N} house, {S}, and is in the same sign as your {N} lord.",
        "{P1} आपके {N1:e} भाव, {S1}, में स्थित है और आपके {N2:e} भाव के स्वामी वाली राशि में है।",
    ),
    (
        "None of these yogas has its condition met in your D1 chart.",
        "आपकी D1 कुंडली में इनमें से किसी योग की शर्त पूरी नहीं होती।",
    ),
    (
        "This is a calculated fact about these conditions only.",
        "यह केवल इन शर्तों के बारे में गणना से प्राप्त तथ्य है।",
    ),
    (
        "The reviewed indication about your {N} lord's placement concerns your {N} house, and "
        "{P}, both the Mahadasha lord ({D} to {D}) and the Antardasha lord ({D} to {D}), rules "
        "your {N} house.",
        "आपके {N1:e} भाव के स्वामी की स्थिति से जुड़ा समीक्षित संकेत आपके {N2:e} भाव से संबंधित "
        "है, और {P1}, जो महादशा का स्वामी ({D1} से {D2}) भी है और अंतर्दशा का स्वामी ({D3} से "
        "{D4}) भी, आपके {N3:e} भाव का स्वामी है।",
    ),
    (
        "The reviewed indication about your {N} lord's placement concerns your {N} house, and "
        "{P}, both the Mahadasha lord ({D} to {D}) and the Antardasha lord ({D} to {D}), rules "
        "and occupies your {N} house.",
        "आपके {N1:e} भाव के स्वामी की स्थिति से जुड़ा समीक्षित संकेत आपके {N2:e} भाव से संबंधित "
        "है, और {P1}, जो महादशा का स्वामी ({D1} से {D2}) भी है और अंतर्दशा का स्वामी ({D3} से "
        "{D4}) भी, आपके {N3:e} भाव का स्वामी भी है और उसमें स्थित भी है।",
    ),
    (
        "No approved timing rule applies to this answer.",
        "इस उत्तर पर कोई स्वीकृत समय-नियम लागू नहीं होता।",
    ),
    (
        "No reviewed timing rule is available for this area.",
        "इस क्षेत्र के लिए कोई समीक्षित समय-नियम उपलब्ध नहीं है।",
    ),
    (
        "Your D1 {W}-house lord is {P}, placed in the {W} house, and your {W}-house lord, {P}, "
        "is in the {W} house.",
        "आपकी D1 कुंडली के {W1:e} भाव का स्वामी {P1} है, जो {W2:e} भाव में स्थित है, और आपके "
        "{W3:e} भाव का स्वामी, {P2}, {W4:e} भाव में है।",
    ),
    (
        "The reviewed indication about your {N} lord's placement concerns your {N} house; the "
        "reviewed indication about your {N} lord's placement concerns your {N} house; and {P}, "
        "both the Mahadasha lord ({D} to {D}) and the Antardasha lord ({D} to {D}), occupies "
        "your {N} house and rules your {N} house.",
        "आपके {N1:e} भाव के स्वामी की स्थिति से जुड़ा समीक्षित संकेत आपके {N2:e} भाव से संबंधित "
        "है; आपके {N3:e} भाव के स्वामी की स्थिति से जुड़ा समीक्षित संकेत आपके {N4:e} भाव से "
        "संबंधित है; और {P1}, जो महादशा का स्वामी ({D1} से {D2}) भी है और अंतर्दशा का स्वामी "
        "({D3} से {D4}) भी, आपके {N5:e} भाव में स्थित है और आपके {N6:e} भाव का स्वामी है।",
    ),
    (
        "{P} is not your {N} lord, does not aspect your {N} house and is not in the same sign as "
        "your {N} lord.",
        "{P1} आपके {N1:e} भाव का स्वामी नहीं है, आपके {N2:e} भाव पर दृष्टि नहीं डालता और आपके "
        "{N3:e} भाव के स्वामी वाली राशि में नहीं है।",
    ),
    (
        "{P} aspects your {N} house and aspects {P}.",
        "{P1} आपके {N1:e} भाव पर दृष्टि डालता है और {P2} पर भी।",
    ),
    (
        "{P} aspects {P}.",
        "{P1} {P2} पर दृष्टि डालता है।",
    ),
    (
        "{P} is in the same sign as {P}.",
        "{P1} {P2} वाली राशि में है।",
    ),
    (
        "{P} is not your {N} lord, does not occupy your {N} house and is not in the same sign as "
        "{P}.",
        "{P1} आपके {N1:e} भाव का स्वामी नहीं है, आपके {N2:e} भाव में स्थित नहीं है और {P2} वाली "
        "राशि में नहीं है।",
    ),
    (
        "{P} is not your {N} lord, does not occupy or aspect your {N} house and is not in the "
        "same sign as {P}.",
        "{P1} आपके {N1:e} भाव का स्वामी नहीं है, आपके {N2:e} भाव में स्थित नहीं है और उस पर "
        "दृष्टि नहीं डालता, और {P2} वाली राशि में नहीं है।",
    ),
    (
        "{P} is not your {N} lord, does not aspect your {N} house and does not aspect {P}.",
        "{P1} आपके {N1:e} भाव का स्वामी नहीं है, आपके {N2:e} भाव पर दृष्टि नहीं डालता और {P2} पर "
        "दृष्टि नहीं डालता।",
    ),
    (
        "{P} is not your {N} lord, does not occupy or aspect your {N} house and does not aspect "
        "{P}.",
        "{P1} आपके {N1:e} भाव का स्वामी नहीं है, आपके {N2:e} भाव में स्थित नहीं है और उस पर "
        "दृष्टि नहीं डालता, और {P2} पर दृष्टि नहीं डालता।",
    ),
    (
        "{P} occupies your {N} house, {S}, and aspects {P}.",
        "{P1} आपके {N1:e} भाव, {S1}, में स्थित है और {P2} पर दृष्टि डालता है।",
    ),
    # NEXT-V1-RELEASE (owner-approved 2026-12-23): Career timing lines with an Antardasha or a
    # year, and a yoga's planets, on charts the benchmark did not hold.
    (
        "Your current {P} Mahadasha, {P} Antardasha matches a reviewed BPHS timing rule.",
        "आपकी वर्तमान {P1} महादशा, {P2} अंतर्दशा एक समीक्षित BPHS समय-नियम से मेल खाती है।",
    ),
    (
        "Your {P} Mahadasha in {Y} matches a reviewed BPHS timing rule.",
        "{Y1} में आपकी {P1} महादशा एक समीक्षित BPHS समय-नियम से मेल खाती है।",
    ),
    (
        "The window of the reviewed timing indication for {P} Mahadasha with {P} Antardasha spans "
        "all of {Y}.",
        "{P1} महादशा के साथ {P2} अंतर्दशा के समीक्षित समय-संकेत की अवधि पूरे {Y1} में फैली है।",
    ),
    (
        "Calculated period: Vimshottari {P} Mahadasha / {P} Antardasha ({P} Mahadasha, {P} "
        "Antardasha), {D} to {D} (end exclusive).",
        "गणना की गई अवधि: विंशोत्तरी {P1} महादशा / {P2} अंतर्दशा ({P3} महादशा, {P4} अंतर्दशा), "
        "{D1} से {D2} (अंतिम तिथि शामिल नहीं)।",
    ),
    (
        "Vimshottari {P} Mahadasha / {P} Antardasha: {X}",
        "विंशोत्तरी {P1} महादशा / {P2} अंतर्दशा: {X1}",
    ),
    (
        "{P}, lord of your {N} house, and {P}, lord of your {NL} houses, aspect each other from "
        "your {N} and {N} houses and are each in a sign the other rules ({P} in {S}, {P} in "
        "{S}).",
        "आपके {N1:e} भाव का स्वामी {P1} और आपके {NL1:e} भावों का स्वामी {P2} आपके {N2:e} और "
        "{N3:e} भावों से एक-दूसरे पर दृष्टि डालते हैं और दोनों एक-दूसरे की राशि में हैं ({P3} "
        "{S1} में, {P4} {S2} में)।",
    ),
    (
        "{P}, lord of your {NL} houses, and {P}, lord of your {NL} houses, aspect each other from "
        "your {N} and {N} houses and are each in a sign the other rules ({P} in {S}, {P} in "
        "{S}).",
        "आपके {NL1:e} भावों का स्वामी {P1} और आपके {NL2:e} भावों का स्वामी {P2} आपके {N1:e} और "
        "{N2:e} भावों से एक-दूसरे पर दृष्टि डालते हैं और दोनों एक-दूसरे की राशि में हैं ({P3} "
        "{S1} में, {P4} {S2} में)।",
    ),
    (
        "{P}, lord of your {NL} houses, and {P}, lord of your {NL} houses, are each in a sign the "
        "other rules ({P} in {S}, {P} in {S}).",
        "आपके {NL1:e} भावों का स्वामी {P1} और आपके {NL2:e} भावों का स्वामी {P2} दोनों एक-दूसरे "
        "की राशि में हैं ({P3} {S1} में, {P4} {S2} में)।",
    ),
)
