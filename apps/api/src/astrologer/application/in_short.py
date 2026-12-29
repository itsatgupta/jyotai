"""NEXT-V180 (owner's brief, 2026-12-29): "In short", two to four plain sentences above a section.

Each summary is put together from what its section already shows and nothing else: calculated facts
(signs, houses, periods and their dates), the number of approved readings, and the subjects those
readings name.  A subject (:data:`TOPICS`) is named only if one of its words stands in a clause of
a shown reading that affirms something; a clause that says what a text does *not* establish, or
what is left out, names nothing (:data:`_DENIES`).  Subjects keep the order the readings have them
in: nothing is weighed, ranked, dated or predicted here, and no language model is involved.

Every sentence is a fixed template with a Hindi one beside it (``localization.texts_in_short``;
DRAFT for the owner, ``docs/review/in-short-sheet.md``) and passes the owner's fear rule and the
children guard; a summary with a sentence that fails is not shown at all.
"""

import logging
import re
from collections.abc import Collection, Iterable, Mapping, Sequence
from typing import Final, Protocol
from zoneinfo import ZoneInfo

from astrologer.application.dasha_timeline import DashaTimelineResponse
from astrologer.astrology.chart import Chart
from astrologer.common.dates import date_label
from astrologer.composition.children_guard import child_wording_violation
from astrologer.composition.fear_guard import fear_sweep_violation

_LOGGER = logging.getLogger(__name__)

HEADING: Final = "In short"
MOST_TOPICS: Final = 5

# The subject as the summary names it, and the words of the readings that name it.
TOPICS: Final[dict[str, str]] = {
    "work": r"work|career|employment|profession",
    "wealth": r"wealth|wealthy|money|riches|prosperity",
    "gains": r"gains?|gaining|income",
    "honour": r"honour|renown|renowned|famous|fame|recognition",
    "authority": r"authority",
    "learning": r"learning|learned|knowledge|scholarship|educational",
    "intelligence": r"intelligence|intelligent",
    "happiness": r"happiness|happy|cheerful|contentment",
    "courage": r"courage|valiant|valour|valorous|daring|fearlessness",
    "virtue": r"virtue|virtuous|truthfulness|principled",
    "devotion": r"devotion|worship",
    "dharma": r"dharma|dharmic",
    "patience": r"patience|steadiness",
    "speech": r"speech|eloquent|articulate|well-spoken",
    "the arts": r"music|poetry",
    "marriage": r"marriage|spouse",
    "partnership": r"partnerships?",
    "children": r"children",
    "family": r"family|parents|relatives|brothers|cousins",
    "friendship": r"friends|friendships?|companions",
    "home": r"home",
    "land": r"land|property",
    "business": r"business|trade",
    "travel": r"travel|journeys?|abroad",
    "fortune": r"fortune",
}
_TOPIC_WORDS: Final = {
    topic: re.compile(rf"\b(?:{words})\b", re.IGNORECASE) for topic, words in TOPICS.items()
}
_CLAUSE: Final = re.compile(r"(?<=[.!?;:])\s+")
_DENIES: Final = re.compile(
    r"\b(?:not|no|never|nothing|neither|nor|none|cannot|without|whether|only|instead|rather than|"
    r"left out|leaves?|does|sets? aside|AstroAtul|JyotAI)\b|n't\b",
    re.IGNORECASE,
)


class HasText(Protocol):
    @property
    def text(self) -> str: ...


def topics_of(texts: Iterable[str]) -> list[str]:
    """The subjects the texts affirm, in the order they are first named."""
    found: list[str] = []
    for text in texts:
        for clause in _CLAUSE.split(text):
            if _DENIES.search(clause):
                continue
            named = [
                (match.start(), topic)
                for topic, words in _TOPIC_WORDS.items()
                if topic not in found and (match := words.search(clause))
            ]
            found += [topic for _, topic in sorted(named)]
    return found


# The subject each area is about: its readings need not be said to speak of it.
_AREAS_OWN: Final[dict[str, str]] = {
    "career": "work",
    "wealth": "wealth",
    "marriage": "marriage",
    "children": "children",
    "education": "learning",
    "property": "land",
    "business": "business",
    "friends": "friendship",
    "travel": "travel",
}


def listed(items: Sequence[str]) -> str:
    return items[0] if len(items) == 1 else f"{', '.join(items[:-1])} and {items[-1]}"


def _subjects(texts: Iterable[str], known: str | None = None) -> str | None:
    """The subjects as the summary lists them, without the one the sentence is about anyway."""
    topics = [topic for topic in topics_of(texts) if topic != known]
    if not topics:
        return None
    more = ", among other subjects" if len(topics) > MOST_TOPICS else ""
    return listed(topics[:MOST_TOPICS]) + more


def _ordinal(number: int) -> str:
    return f"{number}{ {1: 'st', 2: 'nd', 3: 'rd'}.get(number, 'th') }"


def _name(value: str) -> str:
    return value.replace("_", " ").title()


def finished(section: str, sentences: Sequence[str | None]) -> tuple[str, ...]:
    """The summary, or nothing when a sentence of it fails a guard (a defect; logged)."""
    said = tuple(sentence for sentence in sentences if sentence)
    if not 2 <= len(said) <= 4:
        raise ValueError(f"an 'In short' summary has {len(said)} sentences: {section}")
    for sentence in said:
        problem = fear_sweep_violation(sentence) or child_wording_violation(sentence)
        if problem is not None:
            _LOGGER.error("in_short_dropped section=%s reason=%s", section, problem.split(":")[0])
            return ()
    return said


def chart_in_short(chart: Chart) -> tuple[str, ...]:
    """The birth chart (D1)."""
    planets = {planet.body.value: planet for planet in chart.planets}
    moon, sun = planets["moon"], planets["sun"]
    # Rahu and Ketu always move backwards, so the chart leaves them unmarked.
    retrograde = [
        _name(body)
        for body, planet in planets.items()
        if planet.retrograde_input and body not in {"rahu", "ketu"}
    ]
    return finished(
        "chart",
        (
            "This chart shows where the planets were when you were born.",
            f"Your Lagna (the sign rising at your birth) is {_name(chart.ascendant.sign.value)}, "
            f"and your Moon is in {_name(moon.sign.value)}.",
            f"The Sun is in {_name(sun.sign.value)}, and the Moon's nakshatra is "
            f"{_name(moon.nakshatra.nakshatra.value)}.",
            f"Retrograde at your birth: {listed(retrograde)}."
            if retrograde
            else "No planet from the Sun to Saturn was retrograde at your birth.",
        ),
    )


def house_lords_in_short(readings: Sequence[Sequence[HasText]]) -> tuple[str, ...]:
    """The twelve house lords; ``readings``: those shown for each."""
    with_one = sum(bool(items) for items in readings)
    subjects = _subjects(item.text for items in readings for item in items)
    return finished(
        "house_lords",
        (
            "Each house has a planet that rules it, and that planet sits in one of the twelve "
            "houses.",
            f"An approved reading is shown for {with_one} of your 12 house lords."
            if with_one
            else "For your 12 house lords only the places are shown.",
            f"These house-lord readings speak of {subjects}." if subjects else None,
            "For the others only the place is shown." if 0 < with_one < 12 else None,
        ),
    )


def dasha_in_short(timeline: DashaTimelineResponse) -> tuple[str, ...]:
    """The Dasha timeline: the periods running on the chosen date and the one that follows."""
    zone = ZoneInfo(timeline.timezone)
    on = date_label(timeline.as_of, zone)
    calculated = "These dates are calculated; they do not say what a period will bring."
    index = next((i for i, m in enumerate(timeline.mahadashas) if m.status == "current"), None)
    if index is None:
        return finished(
            "dasha",
            (
                "This timeline lists nine Mahadashas, from the one running at your birth.",
                f"On {on} all nine are complete.",
                calculated,
            ),
        )
    major = timeline.mahadashas[index]
    minor = next((a for a in major.antardashas if a.status == "current"), None)
    following = timeline.mahadashas[index + 1] if index + 1 < len(timeline.mahadashas) else None
    return finished(
        "dasha",
        (
            f"On {on} your {_name(major.lord.value)} Mahadasha is running, until "
            f"{date_label(major.end, zone)}.",
            f"Within it, the {_name(minor.lord.value)} Antardasha runs until "
            f"{date_label(minor.end, zone)}."
            if minor
            else None,
            f"The {_name(following.lord.value)} Mahadasha follows." if following else None,
            calculated,
        ),
    )


def yogas_in_short(names: Sequence[str], readings: Sequence[HasText]) -> tuple[str, ...]:
    """The yogas met, by name, and the readings shown with them (none in the PDF's section)."""
    unique = list(dict.fromkeys(names))
    if not unique:
        return finished(
            "yogas",
            (
                "A yoga is a set combination of planets, and each one here has a fixed condition.",
                "Your chart meets none of the conditions checked.",
            ),
        )
    subjects = _subjects(item.text for item in readings)
    return finished(
        "yogas",
        (
            "A yoga is a set combination of planets, and each one here has a fixed condition.",
            f"Your chart meets the condition for {listed(unique)}.",
            f"The approved yoga readings here speak of {subjects}." if subjects else None,
        ),
    )


def transits_in_short(
    date: str, moving: Mapping[str, tuple[str, int]], readings: Sequence[HasText]
) -> tuple[str, ...]:
    """Transits; ``moving``: each planet's sign and its count from the natal Moon."""
    (saturn, from_moon), (jupiter, also) = moving["saturn"], moving["jupiter"]
    subjects = _subjects(item.text for item in readings)
    return finished(
        "transits",
        (
            f"On {date} Saturn is moving through {saturn}, the {_ordinal(from_moon)} sign from "
            f"your Moon, and Jupiter through {jupiter}, the {_ordinal(also)}.",
            f"The approved readings of these two places speak of {subjects}." if subjects else None,
            "The other planets are listed with the dates they change sign.",
        ),
    )


def vargas_in_short(lagnas: Mapping[str, str], readings: Sequence[HasText]) -> tuple[str, ...]:
    """The divisional charts; ``lagnas``: each chart's short name and the sign of its Lagna."""
    subjects = _subjects(item.text for item in readings)
    places = listed([f"{sign} in the {name}" for name, sign in lagnas.items()])
    return finished(
        "vargas",
        (
            "A divisional chart splits each sign into smaller parts and places the planets again.",
            f"Your Lagna falls in {places}.",
            f"The approved readings of these charts speak of {subjects}." if subjects else None,
            "The rest is positions, with no meaning read into them.",
        ),
    )


def matching_in_short(total: float, maximum: float, readings: Sequence[HasText]) -> tuple[str, ...]:
    """The match: the total as the table shows it."""
    subjects = _subjects(item.text for item in readings)
    return finished(
        "matching",
        (
            f"The match comes to {total:g} of {maximum:g} points.",
            "The points come from eight published tables that compare the places of the two Moons.",
            f"The approved readings of this match speak of {subjects}." if subjects else None,
            "The number is a count from those tables, not a verdict on the match.",
        ),
    )


def _the(planet: str) -> str:
    return f"the {planet}" if planet in {"Sun", "Moon"} else planet


def answer_in_short(
    domain: str,
    area: str,
    lords: Sequence[tuple[int, str, int]],
    readings: Sequence[HasText],
    *,
    first: bool,
) -> tuple[str, ...]:
    """A domain answer; ``lords``: the houses it reads, each with its lord and that lord's house;
    ``readings``: those about its area; ``first``: the first part of a reply about several."""
    general = domain == "general"
    subjects = _subjects((item.text for item in readings), _AREAS_OWN.get(domain))
    count = len(readings)
    about = "for your question" if general else f"about {area}"
    # They are about the area already (``_AREAS_OWN``).
    also = "" if general else "also "
    if subjects:
        gist = (
            f"The approved reading {about} {also}speaks of {subjects}."
            if count == 1
            else f"The {count} approved readings {about} {also}speak of {subjects}."
        )
    elif count == 1:
        gist = f"One approved reading {about} is shown."
    elif count:
        gist = f"{count} approved readings {about} are shown."
    else:
        gist = f"There is no approved reading {about} to show, so you see calculated facts."
    houses = " ".join(
        f"To look at {area}, this answer starts from your {_ordinal(house)} house, whose lord, "
        f"{_the(planet)}, is in your {_ordinal(place)}."
        if index == 0
        else f"It also looks at your {_ordinal(house)} house, whose lord, {_the(planet)}, is in "
        f"your {_ordinal(place)}."
        for index, (house, planet, place) in enumerate(lords)
    )
    said: list[str | None] = [*re.split(r"(?<=\.) ", houses)] if houses else []
    said.append(gist)
    if first and readings:
        said.append(f"{'Each one' if count > 1 else 'It'} is given in full below, with its label.")
    elif first or len(said) < 2:
        said.append(f"The facts behind the answer {about} are listed below.")
    return finished("answer", said)


def collection_in_short(areas: Collection[str], readings: Sequence[HasText]) -> tuple[str, ...]:
    """The PDF's "What the texts say": every reading of the document's last chapter."""
    subjects = _subjects(item.text for item in readings)
    count = len(readings)
    if not count:
        return finished(
            "collection",
            (
                "This chapter is where approved readings are listed.",
                "None of them applies to your chart.",
            ),
        )
    return finished(
        "collection",
        (
            f"This chapter gathers {count} approved readings, grouped by {len(areas)} areas of "
            "life and then for the chart as a whole."
            if count != 1
            else "This chapter has one approved reading.",
            f"Taken together they speak of {subjects}." if subjects else None,
            "Each one is a description from a text and carries its own label.",
        ),
    )


BIRTH_IN_SHORT: Final = (
    "These are the details you entered.",
    "Every chart, date and period in this document is calculated from them.",
)
NOTES_IN_SHORT: Final = (
    "This page says what the document is and is not for.",
    "Please read it before you rely on anything here.",
)


def fixed_in_short(section: str, sentences: Sequence[str]) -> tuple[str, ...]:
    return finished(section, sentences)
