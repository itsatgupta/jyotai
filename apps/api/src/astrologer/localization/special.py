"""NEXT-HINDI-01: the two answer lines whose shape a sentence pattern cannot follow.

* A Period themes line ("Saturn Mahadasha (primary) (throughout 2027): reviewed themes — Saturn:
  service; houses it rules and occupies: 9th house (fortune, dharma); …"): its frame is
  translated, and so are the signification glosses it lists (NEXT-V192, owner-approved); a gloss
  with no Hindi stays in English, reported as expert-held.
* The glance's "Period themes: Saturn: 9th, 10th houses · Jupiter: 11th house." line.
"""

import re
from typing import Final

from astrologer.localization.terms import MONTHS, PLANETS, OrdinalForm, hindi_list, ordinal
from astrologer.localization.texts_evidence import terms_hindi

_PLANET = "|".join(PLANETS)
_THEMES: Final = re.compile(
    rf"(?P<planet>{_PLANET}) (?P<kind>Mahadasha and Antardasha|Mahadasha|Antardasha) "
    r"\((?P<role>primary|secondary)\)(?P<both> and Antardasha \(secondary\))? "
    r"\((?P<period>[^()]*)\): reviewed themes — "
    rf"(?P<subject>{_PLANET}): (?P<rest>.+)\."
)
_KIND: Final = {
    "Mahadasha": "महादशा",
    "Antardasha": "अंतर्दशा",
    "Mahadasha and Antardasha": "महादशा और अंतर्दशा",
}
_ROLE: Final = {"primary": "प्रमुख", "secondary": "गौण"}
_LABELS: Final = {
    "houses it rules and occupies": "जिन भावों का यह स्वामी है और जिनमें स्थित है",
    "house it rules and occupies": "जिस भाव का यह स्वामी है और जिसमें स्थित है",
    "houses it rules": "जिन भावों का यह स्वामी है",
    "house it rules": "जिस भाव का यह स्वामी है",
    "houses it occupies": "जिन भावों में यह स्थित है",
    "house it occupies": "जिस भाव में यह स्थित है",
}
_HOUSE: Final = re.compile(r"(?P<n>\d{1,2})(?:st|nd|rd|th) house \((?P<gloss>.+)\)")
_MONTH_DAY: Final = re.compile(r"(?P<m>[A-Z][a-z]{2})[a-z]* (?P<d>\d{1,2})")
_GLANCE: Final = re.compile(r"Period themes: (?P<items>.+)\.")
_GLANCE_ITEM: Final = re.compile(
    rf"(?P<planet>{_PLANET})(?:: (?P<houses>\d{{1,2}}(?:st|nd|rd|th)"
    r"(?:, \d{1,2}(?:st|nd|rd|th))*) "
    r"houses?)?"
)


def _split_top(text: str) -> list[str]:
    """``text`` split at "; " outside parentheses (a gloss can hold "; " inside its brackets)."""
    parts, depth, current = [], 0, ""
    index = 0
    while index < len(text):
        char = text[index]
        depth += char == "("
        depth -= char == ")"
        if depth == 0 and text.startswith("; ", index):
            parts.append(current)
            current = ""
            index += 2
            continue
        current += char
        index += 1
    parts.append(current)
    return parts


def _period(text: str) -> str | None:
    if (found := re.fullmatch(r"throughout ((?:19|20)\d\d)", text)) is not None:
        return f"पूरे {found.group(1)} में"
    halves = text.split("–")
    if len(halves) == 2 and all(_MONTH_DAY.fullmatch(half) for half in halves):
        rendered = []
        for half in halves:
            m = _MONTH_DAY.fullmatch(half)
            assert m is not None
            if m.group("m") not in MONTHS:
                return None
            rendered.append(f"{m.group('d')} {MONTHS[m.group('m')]}")
        return "–".join(rendered)
    return None


def period_themes(text: str) -> tuple[str, tuple[str, ...]] | None:
    """The Hindi of a Period themes line and its glosses; None if it is not one."""
    found = _THEMES.fullmatch(text)
    if found is None:
        return None
    period = _period(found.group("period"))
    if period is None:
        return None
    parts = _split_top(found.group("rest"))
    glosses: list[str] = []

    def gloss(text: str) -> str:
        said = terms_hindi(text)
        if said is None:
            glosses.append(text)
        return said or text

    rendered = [gloss(parts[0])]
    label: str | None = None
    for part in parts[1:]:
        if ": " in part and part.split(": ", 1)[0] in _LABELS:
            label, part = part.split(": ", 1)
            house = _HOUSE.fullmatch(part)
            if house is None:
                return None
            rendered.append(
                f"{_LABELS[label]}: {ordinal(int(house.group('n')))} भाव "
                f"({gloss(house.group('gloss'))})"
            )
            continue
        house = _HOUSE.fullmatch(part)
        if house is None or label is None:
            return None
        rendered.append(f"{ordinal(int(house.group('n')))} भाव ({gloss(house.group('gloss'))})")
    hindi = (
        f"{PLANETS[found.group('planet')]} {_KIND[found.group('kind')]} "
        f"({_ROLE[found.group('role')]})"
        f"{' और अंतर्दशा (गौण)' if found.group('both') else ''} ({period}): समीक्षित विषय — "
        f"{PLANETS[found.group('subject')]}: {'; '.join(rendered)}।"
    )
    return hindi, tuple(glosses)


def glance_themes(text: str) -> tuple[str, tuple[str, ...]] | None:
    """The glance's "Period themes: …" line in Hindi; None if it is not one."""
    found = _GLANCE.fullmatch(text)
    if found is None:
        return None
    items = []
    for item in found.group("items").split(" · "):
        part = _GLANCE_ITEM.fullmatch(item)
        if part is None:
            return None
        name = PLANETS[part.group("planet")]
        if part.group("houses"):
            numbers = [int(x[:-2]) for x in part.group("houses").split(", ")]
            items.append(f"{name}: {hindi_list([ordinal(n) for n in numbers])} भाव")
        else:
            items.append(name)
    return f"अवधि के विषय: {' · '.join(items)}।", ()


_ORD = r"\d{1,2}(?:st|nd|rd|th)"
_ORDS = rf"{_ORD}(?:(?:,? and |, ){_ORD})*"
_PLANETS = rf"(?:the )?(?:{_PLANET})(?:(?:,? and |, )(?:the )?(?:{_PLANET}))*"
_CLAUSES: Final = (
    re.compile(
        rf"your (?P<lords>{_ORDS}) lord, (?:the )?(?P<planet>{_PLANET}), "
        rf"is in the (?P<house>{_ORD}) house"
    ),
    re.compile(rf"(?:the )?(?P<planet>{_PLANET}) is in the (?P<house>{_ORD}) house"),
    re.compile(rf"(?P<planets>{_PLANETS}) are in the (?P<houses>{_ORDS}) houses?"),
)
_SEPARATOR: Final = re.compile(r", and |, | and ")


def _numbers(text: str) -> list[int]:
    return [int(x) for x in re.findall(r"\d{1,2}", text)]


def _clause(found: re.Match[str]) -> str:
    groups = found.groupdict()
    if groups.get("lords"):
        lords = _numbers(groups["lords"])
        noun = "भावों" if len(lords) > 1 else "भाव"
        whose = f"आपके {hindi_list([ordinal(n, 'e') for n in lords])} {noun} का स्वामी"
        house = ordinal(int(groups["house"][:-2]), "e")
        return f"{whose}, {PLANETS[groups['planet']]}, {house} भाव में है"
    if groups.get("planet"):
        return f"{PLANETS[groups['planet']]} {ordinal(int(groups['house'][:-2]), 'e')} भाव में है"
    names = [PLANETS[name] for name in re.findall(_PLANET, groups["planets"])]
    houses = _numbers(groups["houses"])
    where = hindi_list([ordinal(n, "e") for n in houses])
    return f"{hindi_list(names)} {where} {'भावों' if len(houses) > 1 else 'भाव'} में हैं"


def factor_list(text: str) -> tuple[str, tuple[str, ...]] | None:
    """A domain answer's list of calculated factors ("your 2nd lord, Mercury, is in the 11th
    house and Jupiter is in the 6th house.") in Hindi; None if it is not one."""
    if not text.endswith("."):
        return None
    body, position, clauses = text[:-1], 0, []
    while position < len(body):
        for pattern in _CLAUSES:
            found = pattern.match(body, position)
            if found is not None:
                break
        else:
            return None
        clauses.append(_clause(found))
        position = found.end()
        if position == len(body):
            break
        separator = _SEPARATOR.match(body, position)
        if separator is None:
            return None
        position = separator.end()
    if len(clauses) < 1:
        return None
    joined = clauses[0] if len(clauses) == 1 else f"{', '.join(clauses[:-1])} और {clauses[-1]}"
    return f"{joined}।", ()


_DATE = r"\d{1,2} (?:Jan|Feb|Mar|Apr|May|Jun|Jul|Aug|Sep|Oct|Nov|Dec)[a-z]* \d{4}"
_LEAD = (
    rf"(?:In (?P<year>(?:19|20)\d\d)|From (?P<from>{_DATE}) to (?P<to>{_DATE})|"
    rf"In the next (?P<years>\d+) years \((?P<start>{_DATE}) to (?P<end>{_DATE})\))"
)
_PERIODS_OF: Final = re.compile(
    rf"{_LEAD}, (?:the Mahadasha and Antardasha periods of (?P<listed>.+?),? are listed below"
    r"|there is no Mahadasha or Antardasha period of (?P<none>.+?)"
    r"|neither (?P<first>.+?) nor (?P<second>.+?) has a Mahadasha or Antardasha period"
    # NEXT-HINDI-02: one subject ("In 2029, your 7th lord, Venus, has no Mahadasha or …").
    r"|(?P<single>.+?),? has no Mahadasha or Antardasha period)\."
)
_ITEM: Final = re.compile(rf"(?:your (?P<lords>{_ORDS}) lord, )?(?:the )?(?P<planet>{_PLANET})")


def _hindi_day(value: str) -> str:
    day, month, year = value.split(" ")
    return f"{day} {MONTHS[month[:3]]} {year}"


def _lead(found: re.Match[str]) -> str:
    if found.group("year"):
        return f"{found.group('year')} में"
    if found.group("from"):
        return f"{_hindi_day(found.group('from'))} से {_hindi_day(found.group('to'))} तक"
    return (
        f"अगले {found.group('years')} वर्षों ({_hindi_day(found.group('start'))} से "
        f"{_hindi_day(found.group('end'))}) में"
    )


def _items(text: str) -> list[str] | None:
    rendered = []
    for part in re.split(r",? (?:and )?of ", text):
        item = _ITEM.fullmatch(part.strip().rstrip(","))
        if item is None:
            return None
        name = PLANETS[item.group("planet")]
        if item.group("lords"):
            lords = _numbers(item.group("lords"))
            noun = "भावों" if len(lords) > 1 else "भाव"
            name = f"आपके {hindi_list([ordinal(n, 'e') for n in lords])} {noun} के स्वामी {name}"
        rendered.append(name)
    return rendered


def periods_of(text: str) -> tuple[str, tuple[str, ...]] | None:
    """ "In 2027, the Mahadasha and Antardasha periods of your 10th lord, Saturn, and of Jupiter are
    listed below." and its "there is no …" and "neither … nor …" forms, in Hindi."""
    found = _PERIODS_OF.fullmatch(text)
    if found is None:
        return None
    lead = _lead(found)
    if found.group("first"):
        first, second = _items(found.group("first")), _items(found.group("second"))
        if not first or not second or len(first) != 1 or len(second) != 1:
            return None
        return f"{lead} न {first[0]} की और न {second[0]} की कोई महादशा या अंतर्दशा अवधि है।", ()
    items = _items(found.group("listed") or found.group("none") or found.group("single"))
    if not items:
        return None
    who = hindi_list(items)
    if found.group("listed"):
        return f"{lead} {who} की महादशा और अंतर्दशा अवधियाँ नीचे दी गई हैं।", ()
    return f"{lead} {who} की कोई महादशा या अंतर्दशा अवधि नहीं है।", ()


SPECIAL: Final = (period_themes, glance_themes, factor_list, periods_of)


# NEXT-HINDI-02: the Dasha context's relationship lines ("Venus is not your 10th lord, does not
# aspect your 10th house and is not in the same sign as Mars."), composed from fixed clauses
# (``application.dasha_context``).  The catalogue holds the combinations the benchmark met word for
# word (owner-approved); this parser builds the others from the same clause texts, so it is tried
# only after every catalogue entry (``localize._translate_whole``).
_LINK_TO: Final = rf"(?:your (?P<{{g}}n>\d{{{{1,2}}}})(?:st|nd|rd|th) lord|(?P<{{g}}p>{_PLANET}))"
LINKAGE_CLAUSES: Final[tuple[tuple[str, str], ...]] = (
    ("is your {N} lord", "आपके {N:e} भाव का स्वामी है"),
    ("occupies and aspects your {N} house", "आपके {N:e} भाव में स्थित है और उस पर दृष्टि डालता है"),
    ("occupies your {N} house", "आपके {N:e} भाव में स्थित है"),
    ("aspects your {N} house", "आपके {N:e} भाव पर दृष्टि डालता है"),
    ("aspects {X}", "{X} पर दृष्टि डालता है"),
    ("is in the same sign as {X}", "{X} वाली राशि में है"),
    ("is not your {N} lord", "आपके {N:e} भाव का स्वामी नहीं है"),
    (
        "does not occupy or aspect your {N} house",
        "आपके {N:e} भाव में स्थित नहीं है और उस पर दृष्टि नहीं डालता",
    ),
    ("does not occupy your {N} house", "आपके {N:e} भाव में स्थित नहीं है"),
    ("does not aspect your {N} house", "आपके {N:e} भाव पर दृष्टि नहीं डालता"),
    (
        "has no aspect or same-sign relationship with {X}",
        "{X} के साथ इसका न दृष्टि-संबंध है, न एक राशि का संबंध",
    ),
    ("does not aspect {X}", "{X} पर दृष्टि नहीं डालता"),
    ("is not in the same sign as {X}", "{X} वाली राशि में नहीं है"),
)
"""Each clause and its Hindi: ``{N}`` an ordinal, ``{X}`` "your 10th lord" or a planet."""


def _clause_regex(index: int, english: str) -> str:
    pattern = re.escape(english)
    pattern = pattern.replace(re.escape("{N}"), rf"(?P<c{index}n>\d{{1,2}})(?:st|nd|rd|th)")
    return pattern.replace(re.escape("{X}"), _LINK_TO.format(g=f"c{index}x"))


_CLAUSE_ALTERNATION: Final = "|".join(
    f"(?P<c{index}>{_clause_regex(index, english)})"
    for index, (english, _) in enumerate(LINKAGE_CLAUSES)
)
_CLAUSE: Final = re.compile(_CLAUSE_ALTERNATION)


def _clause_hindi(found: re.Match[str]) -> str:
    for index, (_, hindi) in enumerate(LINKAGE_CLAUSES):
        if found.group(f"c{index}") is None:
            continue
        text = hindi
        number = found.groupdict().get(f"c{index}n")
        if number:
            text = text.replace("{N:e}", ordinal(int(number), "e"))
        lord = found.groupdict().get(f"c{index}xn")
        planet = found.groupdict().get(f"c{index}xp")
        if lord:
            text = text.replace("{X}", f"आपके {ordinal(int(lord), 'e')} भाव के स्वामी")
        elif planet:
            text = text.replace("{X}", PLANETS[planet])
        return text
    raise ValueError(found.group())


def linkage_clauses(text: str) -> tuple[str, tuple[str, ...]] | None:
    """A relationship line built from :data:`LINKAGE_CLAUSES`, in Hindi; None for any other."""
    head = re.fullmatch(rf"(?P<subject>{_PLANET}) (?P<rest>.+)\.", text)
    if head is None:
        return None
    rest, clauses, position = head.group("rest"), [], 0
    while position < len(rest):
        found = _CLAUSE.match(rest, position)
        if found is None:
            return None
        clauses.append(_clause_hindi(found))
        position = found.end()
        separator = re.match(r", | and ", rest[position:])
        if position < len(rest):
            if separator is None:
                return None
            position += separator.end()
            if position >= len(rest):
                return None
    if not clauses:
        return None
    conjunction = ", और " if any(" और " in c or "," in c for c in clauses) else " और "
    joined = (
        clauses[0] if len(clauses) == 1 else ", ".join(clauses[:-1]) + conjunction + clauses[-1]
    )
    return f"{PLANETS[head.group('subject')]} {joined}।", ()


# NEXT-V1-RELEASE: the period lists and the Career synthesis lines (``career_claims``,
# ``year_glance``, ``career_synthesis``), whose number of periods, indications and houses varies.
# The catalogue holds the shapes the benchmark met (owner-approved); these parsers build the
# others from the same wording, only after every catalogue entry.
_MD: Final = r"[A-Z][a-z]{2} \d{1,2}–[A-Z][a-z]{2} \d{1,2}"
_ANTAR: Final = rf"(?:the )?(?:{_PLANET}) Antardasha(?: \({_MD}\))?"
_ANTARS: Final = rf"{_ANTAR}(?:(?:, then |, | and ){_ANTAR})*"
_MAHA: Final = (
    rf"(?:the )?(?P<md>{_PLANET}) Mahadasha"
    rf"(?: throughout (?P<year>\d{{4}})| \((?P<span>{_MD})\))?,?"
    rf" with (?P<ads>{_ANTARS})"
)
_MAHA_PLAIN: Final = re.sub(r"\?P<\w+>", "?:", _MAHA)
_YEAR_PERIODS: Final = re.compile(
    rf"In (?P<y>\d{{4}}) your calculated Vimshottari periods are "
    rf"(?P<parts>{_MAHA_PLAIN}(?:, then {_MAHA_PLAIN})*)\."
)
_GLANCE_PERIODS: Final = re.compile(
    rf"Periods: (?P<parts>{_MAHA_PLAIN}(?:; then {_MAHA_PLAIN})*)\."
)


def _antardashas(text: str) -> str | None:
    items: list[str] = []
    for item in re.finditer(rf"(?P<p>{_PLANET}) Antardasha(?: \((?P<span>{_MD})\))?", text):
        span = _period(item.group("span")) if item.group("span") else ""
        if span is None:
            return None
        items.append(f"{PLANETS[item.group('p')]} अंतर्दशा" + (f" ({span})" if span else ""))
    return ", फिर ".join(items) if ", then " in text else hindi_list(items)


def period_list(text: str) -> tuple[str, tuple[str, ...]] | None:
    """ "In 2027 your calculated Vimshottari periods are …" and "Periods: …", any number of them."""
    year = _YEAR_PERIODS.fullmatch(text)
    glance = None if year else _GLANCE_PERIODS.fullmatch(text)
    found = year or glance
    if found is None:
        return None
    parts = []
    for part in re.finditer(_MAHA, found.group("parts")):
        antardashas = _antardashas(part.group("ads"))
        span = _period(part.group("span")) if part.group("span") else ""
        if antardashas is None or span is None:
            return None
        lead = f"पूरे {part.group('year')} में " if part.group("year") else ""
        dates = f" ({span})" if span else ""
        parts.append(f"{lead}{PLANETS[part.group('md')]} महादशा{dates}, साथ में {antardashas}")
    if year:
        body = ", फिर ".join(parts)
        return f"{year.group('y')} में आपकी गणना की गई विंशोत्तरी अवधियाँ हैं: {body}।", ()
    return f"अवधियाँ: {'; फिर '.join(parts)}।", ()


_N: Final = r"\d{1,2}(?:st|nd|rd|th)"
_CLAIM: Final = re.compile(
    r"(?:(?P<both>[Bb]oth reviewed indications concern)|[Tt]he reviewed (?:"
    rf"indication about your (?P<placed>{_N}) lord's placement|"
    rf"timing indication for (?P<md>{_PLANET}) Mahadasha(?: with (?P<ad>{_PLANET}) Antardasha)?"
    rf") concerns) (?:your (?P<lord>{_N}) lord, (?P<planet>{_PLANET})|your (?P<house>{_N}) house)"
)
_WHEN: Final = rf"(?:\({_DATE} to {_DATE}\)|throughout \d{{4}})"
_ROLES: Final = (
    rf"(?:the (?P<one>Mahadasha|Antardasha) lord (?P<when>{_WHEN})|both the Mahadasha lord "
    rf"(?:(?P<mdwhen>{_WHEN}) )?and the Antardasha lord (?P<adwhen>{_WHEN}))"
)
_VERB: Final = rf"(?:rules and occupies|occupies and rules|rules|occupies) your {_N} house"
_IS_LORD: Final = re.compile(rf"(?P<p>{_PLANET}) is {_ROLES}")
_LORD_HOUSES: Final = re.compile(
    rf"(?P<p>{_PLANET}), {_ROLES}, (?P<verbs>{_VERB}(?: and {_VERB})*)"
)
_SHARED: Final = re.compile(rf"Shared (?:planet, (?P<p>{_PLANET})|house, the (?P<h>{_N})): ")


def _nth(text: str, form: OrdinalForm = "e") -> str:
    return ordinal(int(text[:-2]), form)


def _when(text: str) -> str:
    if text.startswith("throughout "):
        return f"पूरे {text[-4:]} में"
    start, end = text[1:-1].split(" to ")
    return f"({_hindi_day(start)} से {_hindi_day(end)})"


def _claim(found: re.Match[str]) -> str:
    if found.group("both"):
        who, verb = "दोनों समीक्षित संकेत", "हैं"
    elif found.group("placed"):
        who = f"आपके {_nth(found.group('placed'))} भाव के स्वामी की स्थिति से जुड़ा समीक्षित संकेत"
        verb = "है"
    else:
        with_ad = f" के साथ {PLANETS[found.group('ad')]} अंतर्दशा" if found.group("ad") else ""
        who = f"{PLANETS[found.group('md')]} महादशा{with_ad} का समीक्षित समय-संकेत"
        verb = "है"
    subject = (
        f"आपके {_nth(found.group('lord'))} भाव के स्वामी, {PLANETS[found.group('planet')]},"
        if found.group("lord")
        else f"आपके {_nth(found.group('house'))} भाव"
    )
    return f"{who} {subject} से संबंधित {verb}"


def _both_roles(found: re.Match[str]) -> str:
    late = _when(found.group("adwhen"))
    early = _when(found.group("mdwhen")) if found.group("mdwhen") else late
    return f"महादशा का स्वामी {early} भी है और अंतर्दशा का स्वामी {late} भी"


def _tail(found: re.Match[str], houses: bool) -> str:
    name = PLANETS[found.group("p")]
    if not houses:
        if found.group("one"):
            return f"{name} {_KIND[found.group('one')]} का स्वामी है {_when(found.group('when'))}"
        return f"{name} {_both_roles(found)}"
    clauses = []
    for verbs, house in re.findall(rf"([a-z ]+?) your ({_N}) house", found.group("verbs")):
        place = f"आपके {_nth(house)} भाव"
        if "rules" in verbs and "occupies" in verbs:
            clauses.append(f"{place} का स्वामी भी है और उसमें स्थित भी है")
        else:
            clauses.append(f"{place} {'का स्वामी' if 'rules' in verbs else 'में स्थित'} है")
    where = " और ".join(clauses)
    if found.group("one"):
        lord = f"{_KIND[found.group('one')]} का स्वामी {name} {_when(found.group('when'))}"
        return f"{lord} {where}"
    return f"{name}, जो {_both_roles(found)}, {where}"


def synthesis_line(text: str) -> tuple[str, tuple[str, ...]] | None:
    """Which period lord the reviewed Career indications concern ("Both reviewed indications
    concern your 4th house, and Jupiter, the Antardasha lord (…), rules your 4th house."), with
    the evidence's "Shared house, the 4th: …" lead; None for any other line."""
    if not text.endswith("."):
        return None
    body, lead, position = text[:-1], "", 0
    if (shared := _SHARED.match(body)) is not None:
        what = (
            f"ग्रह, {PLANETS[shared.group('p')]}"
            if shared.group("p")
            else f"भाव, {_nth(shared.group('h'), '')}"
        )
        lead, position = f"साझा {what}: ", shared.end()
    sentences: list[str] = []
    claims: list[str] = []
    while position < len(body):
        claim = _CLAIM.match(body, position)
        if claim is not None:
            claims.append(_claim(claim))
            position = claim.end()
        else:
            lord, houses = _IS_LORD.match(body, position), _LORD_HOUSES.match(body, position)
            found = lord or houses
            if found is None or not claims:
                return None
            joined = f"{claims[0]}, और " if len(claims) == 1 else f"{'; '.join(claims)}; और "
            sentences.append(joined + _tail(found, houses is not None))
            claims, position = [], found.end()
            if position == len(body):
                break
        separator = re.match(r"; and |, and |; ", body[position:])
        if separator is None:
            return None
        position += separator.end()
    if claims or not sentences:
        return None
    return f"{lead}{'; '.join(sentences)}।", ()


FALLBACK: Final = (linkage_clauses, period_list, synthesis_line)
"""Parsers tried only when no catalogue entry matches (``localize._translate_whole``)."""
