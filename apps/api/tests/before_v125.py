"""NEXT-V125: the wording of release 1.2.4 that no longer matched the review status, English and
Hindi, for the replays of the earlier baselines (the ``before_v125`` fixture)."""

import dataclasses
import re
from typing import Any, Final

import pytest

_FACTORS = "factors in your D1 chart without reading meaning into them"

LEADS: Final = {
    "marriage": (
        "No reviewed interpretation for marriage exists yet, so JyotAI shows the calculated "
        f"marriage {_FACTORS}"
    ),
    **{
        area: (
            f"No reviewed {area.title()} interpretation is shown for your chart, so JyotAI shows "
            f"the calculated {area} {_FACTORS}"
        )
        for area in ("wealth", "property", "children", "education")
    },
}
THEMES_PENDING: Final = "Reviewed {area} meanings for these periods are pending expert review."
DASHA_FRAMING: Final = (
    "These are calculated chart relationships, counted from your D1 Lagna; a reviewed Career "
    "interpretation of this Dasha is not yet available."
)
MEANING_REPLY: Final = (
    "JyotAI shows each koota's points as calculated and does not yet say what they, or the "
    "total, mean for a marriage. Those readings are with the expert reviewer and are not "
    "shown yet."
)
TRANSITS_END: Final = (
    "; what a transit is traditionally read to mean is with the expert reviewer and is not shown."
)
TRANSITS_END_NOW: Final = ", with a reading reviewed by Pandit Shastri where JyotAI shows one."
VARGA_FRAMING: Final = (
    "These are calculated {name} positions; no reviewed interpretation of the {short} chart for "
    "{area} exists yet, so JyotAI reads no meaning into them."
)
_VARGAS = (
    ("D24", "Chaturvimshamsha", "चतुर्विंशांश", "education", "शिक्षा"),
    ("D7", "Saptamsha", "सप्तांश", "children", "संतान"),
    ("D2", "Hora", "होरा", "wealth", "धन"),
    ("D4", "Chaturthamsha", "चतुर्थांश", "property", "संपत्ति"),
)

HINDI: Final = (
    (
        "These are calculated chart relationships, counted from your D1 Lagna; a reviewed {DOM} "
        "interpretation of this Dasha is not yet available.",
        "ये गणना किए गए कुंडली-संबंध हैं, आपके D1 लग्न से गिने गए; इस दशा की कोई समीक्षित {DOM1} "
        "व्याख्या अभी उपलब्ध नहीं है।",
    ),
    (
        "Reviewed {DOM} meanings for these periods are pending expert review.",
        "इन अवधियों के समीक्षित {DOM1} अर्थ विशेषज्ञ समीक्षा के लिए लंबित हैं।",
    ),
    (
        "No reviewed {DOM} interpretation is shown for your chart, so JyotAI shows the "
        "calculated {DOM} factors in your D1 chart without reading meaning into them: {T}",
        "आपकी कुंडली के लिए कोई समीक्षित {DOM1} व्याख्या नहीं दिखाई जाती, इसलिए JyotAI आपकी D1 "
        "कुंडली में {DOM2} से जुड़े गणना किए गए कारक, उनमें कोई अर्थ पढ़े बिना, दिखाता है: {T1}",
    ),
    (
        "No reviewed interpretation for {DOM} exists yet, so JyotAI shows the calculated {DOM} "
        "factors in your D1 chart without reading meaning into them: {T}",
        "{DOM1} के लिए अभी कोई समीक्षित व्याख्या नहीं है, इसलिए JyotAI आपकी D1 कुंडली में {DOM2} "
        "से जुड़े गणना किए गए कारक, उनमें कोई अर्थ पढ़े बिना, दिखाता है: {T1}",
    ),
    *(
        (
            VARGA_FRAMING.format(name=f"{short} ({name})", short=short, area=area),
            f"ये गणना की गई {short} ({hindi}) स्थितियाँ हैं; {area_hindi} के लिए {short} कुंडली की कोई "
            "समीक्षित व्याख्या अभी नहीं है, इसलिए JyotAI इनमें कोई अर्थ नहीं पढ़ता।",
        )
        for short, name, hindi, area, area_hindi in _VARGAS
    ),
    (
        f'"Transits now" on your chart page shows every planet\'s transit as calculated facts'
        f"{TRANSITS_END}",
        'आपके कुंडली पृष्ठ पर "अभी के गोचर" हर ग्रह का गोचर गणना से प्राप्त तथ्यों के रूप में '
        "दिखाता है; परंपरा में किसी गोचर का क्या अर्थ लिया जाता है, यह विशेषज्ञ समीक्षक के पास "
        "है और नहीं दिखाया जाता।",
    ),
    (
        "JyotAI shows each koota's points as calculated and does not yet say what they, or the "
        "total, mean for a marriage.",
        "JyotAI हर कूट के अंक गणना के अनुसार दिखाता है और अभी यह नहीं बताता कि इनका, या कुल "
        "अंकों का, विवाह के लिए क्या अर्थ है।",
    ),
    (
        "Those readings are with the expert reviewer and are not shown yet.",
        "वे अर्थ विशेषज्ञ समीक्षक के पास हैं और अभी नहीं दिखाए जाते।",
    ),
)


# Each changed line of a reply, as it was and as it is (for the comparison of v52 with v53).
REWORDED: Final = tuple(
    (re.compile(old), new)
    for old, new in (
        (
            r"No reviewed interpretation for marriage exists yet",
            "No reviewed rule for marriage exists yet",
        ),
        (
            r"No reviewed (\w+) interpretation is shown for your chart",
            r"No reviewed \1 rule is shown for your chart",
        ),
        (
            r"Reviewed (\w+) meanings for these periods are pending expert review\.",
            r"JyotAI has no reviewed \1 meanings for these periods yet.",
        ),
        (
            r"a reviewed Career interpretation of this Dasha is not yet available",
            "a reviewed Career rule that interprets this Dasha is not yet available",
        ),
        (
            r"no reviewed interpretation of the (D(?:2|4|7|24)) chart for (\w+) exists yet, so "
            r"JyotAI reads no meaning into them\.",
            r"the reviewed reading of the \1 chart says only what the chart is considered for, so "
            r"JyotAI reads no meaning for \2 into them.",
        ),
        (re.escape(TRANSITS_END), TRANSITS_END_NOW),
        (
            r"calculated and does not yet say what they, or the total, mean for a marriage\. "
            r"Those readings are with the expert reviewer and are not shown yet\.",
            "calculated. Beside them the match shows the readings Pandit Shastri has reviewed: "
            "what a source links with a koota, or says about the total. JyotAI gives neither the "
            "points nor the total a meaning for a marriage.",
        ),
        (
            r"इस दशा की कोई समीक्षित (\S+) व्याख्या अभी उपलब्ध नहीं है",
            r"इस दशा की व्याख्या करने वाला कोई समीक्षित \1 नियम अभी उपलब्ध नहीं है",
        ),
        (
            r"इन अवधियों के समीक्षित (\S+) अर्थ विशेषज्ञ समीक्षा के लिए लंबित हैं",
            r"JyotAI के पास इन अवधियों के लिए अभी कोई समीक्षित \1 अर्थ नहीं हैं",
        ),
        (
            r"आपकी कुंडली के लिए कोई समीक्षित (\S+) व्याख्या नहीं दिखाई जाती",
            r"आपकी कुंडली के लिए कोई समीक्षित \1 नियम नहीं दिखाया जाता",
        ),
        (
            r"(\S+) के लिए अभी कोई समीक्षित व्याख्या नहीं है",
            r"\1 के लिए अभी कोई समीक्षित नियम नहीं है",
        ),
        (
            r"(\S+) के लिए (D(?:2|4|7|24)) कुंडली की कोई समीक्षित व्याख्या अभी नहीं है, इसलिए JyotAI "
            r"इनमें कोई अर्थ नहीं पढ़ता",
            r"\2 कुंडली का समीक्षित पाठ केवल यह बताता है कि इस कुंडली से किस विषय का विचार किया जाता है, "
            r"इसलिए JyotAI इनमें \1 के लिए कोई अर्थ नहीं पढ़ता",
        ),
        (
            r"; परंपरा में किसी गोचर का क्या अर्थ लिया जाता है, यह विशेषज्ञ समीक्षक के पास है और नहीं "
            r"दिखाया जाता।",
            ", और जहाँ JyotAI कोई पाठ दिखाता है, वहाँ पंडित शास्त्री द्वारा समीक्षित पाठ भी।",
        ),
        (
            r"दिखाता है और अभी यह नहीं बताता कि इनका, या कुल अंकों का, विवाह के लिए क्या अर्थ है। वे "
            r"अर्थ विशेषज्ञ समीक्षक के पास हैं और अभी नहीं दिखाए जाते।",
            "दिखाता है। इनके साथ मिलान वे पाठ दिखाता है जिनकी पंडित शास्त्री समीक्षा कर चुके हैं: कोई "
            "स्रोत किसी कूट को किससे जोड़ता है, या कुल अंकों के बारे में क्या कहता है। JyotAI न अंकों को "
            "और न कुल अंकों को विवाह के लिए कोई अर्थ देता है।",
        ),
    )
)


def reworded(value: Any) -> Any:
    """A recorded reply with each line of release 1.2.4 as release 1.2.5 words it."""
    if isinstance(value, str):
        for old, new in REWORDED:
            value = old.sub(new, value)
        return value
    if isinstance(value, dict):
        return {key: reworded(item) for key, item in value.items()}
    return [reworded(item) for item in value] if isinstance(value, list) else value


def restore(monkeypatch: pytest.MonkeyPatch) -> None:
    """The app with the wording of release 1.2.4."""
    from astrologer.application import (
        children_domain,
        dasha_context,
        domains,
        education,
        marriage,
        matching_questions,
        property,
        provisional,
        transits,
        vargas,
        wealth,
    )
    from astrologer.localization import localize
    from astrologer.localization.catalogue import CATALOGUE
    from astrologer.localization.patterns import compile_entry

    for domain, config in list(domains.DOMAIN_CONFIGS.items()):
        lead = LEADS.get(domain.value)
        if lead is None:
            continue
        old: Any = dataclasses.replace(
            config,
            texts=dataclasses.replace(
                config.texts,
                outlook_lead=lead,
                themes_pending=THEMES_PENDING.format(area=domain.value),
            ),
        )
        monkeypatch.setitem(domains.DOMAIN_CONFIGS, domain, old)
        if config is marriage.MARRIAGE_DOMAIN:
            # ``before_next_yogas`` rebuilds the domain from the module's own.
            monkeypatch.setattr(marriage, "MARRIAGE_DOMAIN", old)
    # The benchmark counts the period themes that end with the module's own line.
    for area, module in (
        ("marriage", marriage),
        ("wealth", wealth),
        ("property", property),
        ("children", children_domain),
        ("education", education),
    ):
        monkeypatch.setattr(module, "THEMES_PENDING", THEMES_PENDING.format(area=area))
    monkeypatch.setattr(dasha_context, "DASHA_CONTEXT_FRAMING", DASHA_FRAMING)
    monkeypatch.setitem(
        matching_questions.MATCHING_REPLIES,
        matching_questions.MatchingQuestionKind.MEANING,
        MEANING_REPLY,
    )
    assert transits.POSITION_LINE.endswith(TRANSITS_END_NOW)
    line = transits.POSITION_LINE.removesuffix(TRANSITS_END_NOW) + TRANSITS_END
    monkeypatch.setattr(transits, "POSITION_LINE", line)
    monkeypatch.setitem(transits.TRANSIT_LINES, transits.TransitQuestionKind.POSITION, line)
    monkeypatch.setattr(vargas, "FRAMING", VARGA_FRAMING)
    monkeypatch.setattr(provisional, "as_reviewed", lambda register, item: item.justification)
    monkeypatch.setattr(provisional, "review_scope", lambda register, item: None)
    monkeypatch.setattr(provisional, "review_note", lambda register, item: None)
    entries = [*CATALOGUE, *(compile_entry("before_v125", en, hi) for en, hi in HINDI)]
    monkeypatch.setattr(localize, "_INDEX", localize._Index(entries))
