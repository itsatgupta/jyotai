"""NEXT-HINDI-01: the two answer lines whose shape a sentence pattern cannot follow.

* A Period themes line ("Saturn Mahadasha (primary) (throughout 2027): reviewed themes — Saturn:
  service; houses it rules and occupies: 9th house (fortune, dharma); …"): its frame is
  translated; the signification glosses are admitted terms (reviewer glosses) and stay in
  English, reported as expert-held until Pandit Shastri approves their Hindi versions.
* The glance's "Period themes: Saturn: 9th, 10th houses · Jupiter: 11th house." line.
"""

import re
from typing import Final

from astrologer.localization.terms import MONTHS, PLANETS, hindi_list, ordinal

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
    """The Hindi frame of a Period themes line, the glosses kept; None if it is not one."""
    found = _THEMES.fullmatch(text)
    if found is None:
        return None
    period = _period(found.group("period"))
    if period is None:
        return None
    parts = _split_top(found.group("rest"))
    glosses = [parts[0]]
    rendered = [parts[0]]
    label: str | None = None
    for part in parts[1:]:
        if ": " in part and part.split(": ", 1)[0] in _LABELS:
            label, part = part.split(": ", 1)
            house = _HOUSE.fullmatch(part)
            if house is None:
                return None
            glosses.append(house.group("gloss"))
            rendered.append(
                f"{_LABELS[label]}: {ordinal(int(house.group('n')))} भाव ({house.group('gloss')})"
            )
            continue
        house = _HOUSE.fullmatch(part)
        if house is None or label is None:
            return None
        glosses.append(house.group("gloss"))
        rendered.append(f"{ordinal(int(house.group('n')))} भाव ({house.group('gloss')})")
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
    r"|neither (?P<first>.+?) nor (?P<second>.+?) has a Mahadasha or Antardasha period)\."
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
    items = _items(found.group("listed") or found.group("none"))
    if not items:
        return None
    who = hindi_list(items)
    if found.group("listed"):
        return f"{lead} {who} की महादशा और अंतर्दशा अवधियाँ नीचे दी गई हैं।", ()
    return f"{lead} {who} की कोई महादशा या अंतर्दशा अवधि नहीं है।", ()


SPECIAL: Final = (period_themes, glance_themes, factor_list, periods_of)
