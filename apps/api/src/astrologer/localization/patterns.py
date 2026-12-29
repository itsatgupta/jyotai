"""NEXT-HINDI-01: sentence patterns, an English template with typed slots and its Hindi template.

An English template is the app's own fixed sentence with its values replaced by slots; it
compiles to a regular expression that must match a whole sentence.  The Hindi template names
the same slots by number (``{P1}``, ``{N2:e}``), so word order can change.  Slots:

``{P}`` planet (an "the " before it is absorbed), ``{PL}`` a list of planets, ``{S}`` sign,
``{N}`` ordinal ("10th"), ``{NL}`` a list of ordinals ("9th, 10th and 12th"), ``{W}`` an
ordinal word ("tenth"), ``{WL}`` a list of ordinal words, ``{D}`` a date ("9 Mar 2010"),
``{MD}`` a month and day ("Jan 1"), ``{Y}`` a year, ``{DEG}`` an angle ("10°53′"), ``{NUM}`` a
number, ``{NAK}`` a nakshatra, ``{DOM}`` an answer's area, ``{T}`` nested text (localized in
turn), ``{TL}`` a list of nested texts separated by "; " (the last may start "and "),
``{TP}`` a list of an "In short" summary's subjects (``{TM}``: when more follow),
``{TH}`` a list of a period's themes, ``{YL}`` a list
of yoga names, ``{G}`` a group of a match table ("Vaishya", "serpent"), ``{K}`` a koota's name,
``{TZ}`` a time zone ("Asia/Kolkata"), ``{VL}`` a list of signs each with its divisional chart
("Leo in the D9"),
``{X}`` an expert-held English text (an admitted rule text, paraphrase, commentary or
quotation: kept verbatim and reported, never translated here), ``{Q}`` verbatim text that is
not the app's own (the user's question; a name).

Hindi ordinal forms: ``{N1}`` "10वाँ", ``{N1:e}`` "10वें", ``{N1:i}`` "10वीं" (lists alike).
"""

import re
from collections.abc import Callable
from dataclasses import dataclass, field
from typing import Final

from astrologer.localization.terms import (
    DOMAINS,
    KOOTA_GROUPS,
    KOOTAS,
    MONTHS,
    NAKSHATRAS,
    ORDINAL_WORDS,
    PLANETS,
    SIGNS,
    THEMES,
    TOPICS,
    OrdinalForm,
    hindi_list,
    ordinal,
)

# A catalogue entry: (English template, Hindi template) or, for a fixed reply that must name
# what it declines, (English, Hindi, the Hindi guards it may use).
type Text = tuple[str, str] | tuple[str, str, tuple[str, ...]]

_PLANET = "|".join(PLANETS)
_SIGN = "|".join(SIGNS)
_MONTH = "|".join(MONTHS)
_NAK = "|".join(sorted(NAKSHATRAS, key=len, reverse=True))
_ORD = r"\d{1,2}(?:st|nd|rd|th)"
_WORD = "|".join(ORDINAL_WORDS)
_LIST_SEP = r"(?:,? and |, |,? or )"
_DOMAIN = "|".join(sorted(DOMAINS, key=len, reverse=True))
_TOPIC = "|".join(TOPICS)
_THEME = "|".join(THEMES)
_YOGA = r"(?:[A-Z][a-z]+ )+yoga"
_GROUP = "|".join(KOOTA_GROUPS)
_KOOTA = "|".join(KOOTAS)
_IN_VARGA = rf"(?:{_SIGN}) in the D\d+"

SLOT_PATTERNS: Final[dict[str, str]] = {
    "P": rf"(?:[Tt]he )?(?P<@@>{_PLANET})",
    "PL": rf"(?P<@@>(?:[Tt]he )?(?:{_PLANET})(?:{_LIST_SEP}(?:the )?(?:{_PLANET}))*)",
    "TP": rf"(?P<@@>(?:{_TOPIC})(?:{_LIST_SEP}(?:{_TOPIC}))*)",
    "TH": rf"(?P<@@>(?:{_THEME})(?:{_LIST_SEP}(?:{_THEME}))*)",
    "TM": rf"(?P<@@>(?:{_TOPIC})(?:{_LIST_SEP}(?:{_TOPIC}))*)",
    "YL": rf"(?P<@@>{_YOGA}(?:{_LIST_SEP}{_YOGA})*)",
    "VL": rf"(?P<@@>{_IN_VARGA}(?:{_LIST_SEP}{_IN_VARGA})*)",
    "G": rf"(?P<@@>{_GROUP})",
    "K": rf"(?P<@@>{_KOOTA})",
    "TZ": r"(?P<@@>[A-Za-z][\w+-]*(?:/[\w+-]+)*)",
    "S": rf"(?P<@@>{_SIGN})",
    # An ordinal may name two houses ("your 2nd and 11th lord"); a full match decides.
    "N": rf"(?P<@@>{_ORD}(?: and {_ORD})?)",
    "NL": rf"(?P<@@>{_ORD}(?:{_LIST_SEP}{_ORD})*)",
    "W": rf"(?P<@@>{_WORD})",
    "WL": rf"(?P<@@>(?:{_WORD})(?:{_LIST_SEP}(?:{_WORD}))*)",
    "D": rf"(?P<@@>\d{{1,2}} (?:{_MONTH})[a-z]* \d{{4}})",
    "MD": rf"(?P<@@>(?:{_MONTH})[a-z]* \d{{1,2}})",
    "Y": r"(?P<@@>(?:19|20)\d\d)",
    "DEG": r"(?P<@@>\d{1,3}°(?:\d{2}′(?:\d{2}″)?)?)",
    "NUM": r"(?P<@@>\d+(?:\.\d+)?)",
    "NAK": rf"(?P<@@>{_NAK})",
    "DOM": rf"(?P<@@>(?i:{_DOMAIN}))",
    "T": r"(?P<@@>.+?)",
    "TL": r"(?P<@@>.+?)",
    "X": r"(?P<@@>.+?)",
    "Q": r"(?P<@@>.+?)",
}
_SLOT: Final = re.compile(r"\{(" + "|".join(sorted(SLOT_PATTERNS, key=len, reverse=True)) + r")\}")
_HINDI_SLOT: Final = re.compile(r"\{([A-Z]+)(\d+)(?::([ei]))?\}")


@dataclass(frozen=True)
class Entry:
    """One fixed English sentence (as a template) and its Hindi DRAFT."""

    area: str
    en: str
    hi: str
    regex: re.Pattern[str] = field(compare=False, repr=False)
    slots: tuple[str, ...] = field(compare=False, repr=False)

    @property
    def first_word(self) -> str | None:
        """The literal first word, for bucketing; None when the template starts with a slot."""
        head = self.en.split(" ", 1)[0]
        return None if "{" in head else head


def compile_entry(area: str, en: str, hi: str) -> Entry:
    counts: dict[str, int] = {}
    parts: list[str] = []
    slots: list[str] = []
    position = 0
    for match in _SLOT.finditer(en):
        parts.append(re.escape(en[position : match.start()]))
        kind = match.group(1)
        counts[kind] = counts.get(kind, 0) + 1
        name = f"{kind}{counts[kind]}"
        slots.append(name)
        parts.append(SLOT_PATTERNS[kind].replace("@@", name))
        position = match.end()
    parts.append(re.escape(en[position:]))
    regex = re.compile("".join(parts), re.DOTALL)
    for hindi in _HINDI_SLOT.finditer(hi):
        name = f"{hindi.group(1)}{hindi.group(2)}"
        if name not in slots:
            raise ValueError(f"Hindi slot {name} not in the English template: {en!r}")
    if not slots and "{" in hi:
        raise ValueError(f"Hindi template names a slot the English lacks: {en!r}")
    return Entry(area=area, en=en, hi=hi, regex=regex, slots=tuple(slots))


@dataclass
class Rendering:
    """What one localized text used: expert-held English texts kept verbatim."""

    expert_texts: list[str] = field(default_factory=list)


Nested = Callable[[str, Rendering], str | None]


def _ordinal_number(value: str) -> int:
    return int(re.match(r"\d+", value).group(0)) if value[0].isdigit() else ORDINAL_WORDS[value]  # type: ignore[union-attr]


def _list_items(value: str, item: str) -> tuple[list[str], str]:
    items = re.findall(item, value)
    return items, "या" if re.search(r"\bor\b", value) else "और"


def render_slot(
    kind: str, value: str, form: OrdinalForm, nested: Nested, out: Rendering
) -> str | None:
    """The Hindi for one slot's value; None when it cannot be rendered (no translation)."""
    if kind == "P":
        return PLANETS[value]
    if kind == "PL":
        names, conjunction = _list_items(value, _PLANET)
        return hindi_list([PLANETS[name] for name in names], conjunction)
    if kind == "TP":
        return hindi_list([TOPICS[topic] for topic in re.findall(_TOPIC, value)])
    if kind == "TH":
        return hindi_list([THEMES[theme] for theme in re.findall(_THEME, value)])
    if kind == "TM":
        return ", ".join(TOPICS[topic] for topic in re.findall(_TOPIC, value))
    if kind == "YL":
        names_in_hindi = [nested(name, out) for name in re.findall(_YOGA, value)]
        if None in names_in_hindi:
            return None
        return hindi_list([name for name in names_in_hindi if name is not None])
    if kind == "VL":
        places = re.findall(rf"({_SIGN}) in the (D\d+)", value)
        return hindi_list([f"{chart} में {SIGNS[sign]}" for sign, chart in places])
    if kind == "S":
        return SIGNS[value]
    if kind == "G":
        return KOOTA_GROUPS[value]
    if kind == "K":
        return KOOTAS[value]
    if kind == "NAK":
        return NAKSHATRAS[value]
    if kind == "W":
        return ordinal(_ordinal_number(value), form)
    if kind == "N":
        found = re.findall(_ORD, value)
        return hindi_list([ordinal(_ordinal_number(x), form) for x in found])
    if kind in ("NL", "WL"):
        found, conjunction = _list_items(value, _ORD if kind == "NL" else _WORD)
        return hindi_list([ordinal(_ordinal_number(x), form) for x in found], conjunction)
    if kind == "D":
        day, month, year = value.split(" ")
        return f"{day} {MONTHS[month[:3]]} {year}"
    if kind == "MD":
        month, day = value.split(" ")
        return f"{day} {MONTHS[month[:3]]}"
    if kind in ("Y", "DEG", "NUM", "TZ", "Q"):
        return value
    if kind == "DOM":
        return DOMAINS[value.lower()]
    if kind == "X":
        # NEXT-HINDI-02: an expert-held text whose Hindi is approved is shown in Hindi.
        from astrologer.knowledge.hindi_expert_texts import approved_for

        approved = approved_for(value)
        if approved is not None:
            return approved.hindi
        out.expert_texts.append(value)
        return value
    if kind == "T":
        return nested(value, out)
    if kind == "TL":
        items = re.split(r"; (?:and )?", value)
        last_and = bool(re.search(r"; and ", value))
        rendered_items = [nested(item, out) for item in items]
        if any(item is None for item in rendered_items):
            return None
        texts = [item for item in rendered_items if item is not None]
        if last_and and len(texts) > 1:
            texts[-1] = f"और {texts[-1]}"
        return "; ".join(texts)
    raise ValueError(kind)


def fill(entry: Entry, match: re.Match[str], nested: Nested, out: Rendering) -> str | None:
    """The entry's Hindi with every slot filled; None if a slot could not be rendered."""
    values = match.groupdict()
    failed = False
    # A nested text is set aside while the entry's own grammar is adjusted: an approved Hindi text
    # is shown word for word (and any other was adjusted when it was filled itself).
    nested_texts: list[str] = []

    def one(slot: re.Match[str]) -> str:
        nonlocal failed
        name = f"{slot.group(1)}{slot.group(2)}"
        form: OrdinalForm = slot.group(3) or ""  # type: ignore[assignment]
        rendered = render_slot(slot.group(1), values[name], form, nested, out)
        if rendered is None:
            failed = True
            return ""
        if slot.group(1) in ("X", "T", "TL"):
            nested_texts.append(rendered)
            return f"\x00{len(nested_texts) - 1}\x00"
        return rendered

    text = _HINDI_SLOT.sub(one, entry.hi)
    # Two houses named by one slot take the plural: "9वें और 12वें भाव का" → "… भावों का".
    text = _TWO_HOUSES.sub(r"\1 भावों \2", text)
    text = re.sub("\x00(\\d+)\x00", lambda found: nested_texts[int(found.group(1))], text)
    return None if failed else text


_TWO_HOUSES: Final = re.compile(r"(\d+(?:वें|ले|रे|थे|ठे) और \d+(?:वें|ले|रे|थे|ठे)) भाव (का|के|की|में)")
