"""NEXT-VOICE (owner, Atul, 2026-12-29): an answer as a calm senior astrologer would say it.

The shape the owner approved (``docs/review/astrologer-voice-samples.md``): a direct first line;
what in the chart points to it; what it means day to day; the Mahadasha and Antardasha with their
dates; one small step; the offer of a personal consultation; and up to three questions to ask next.

Everything is chosen from the fixed sentences of ``localization.texts_voice`` by calculated facts
(signs, houses, periods) and by the approved readings the answer already lists in "What the texts
say": a sentence that restates a reading is used only while that reading is shown, so a held one
stays held and a DRAFT one never appears.  Nothing is predicted, weighed or ranked here, no date is
linked with a subject unless an approved timing rule does so, and no language model is involved.

A fixed reply (a guard line, an out-of-scope line, a transit's line) keeps its own words.  The
health reply has the voice's words and no chart; the distress reply has nothing added at all.
Every sentence passes the owner's fear rule and the children guard once more; if one fails, the
answer has no voice and is shown as before.
"""

import logging
import re
from collections.abc import Callable, Collection, Iterable, Mapping, Sequence
from dataclasses import dataclass, field, replace
from datetime import UTC, datetime, timedelta, tzinfo
from typing import Final

from astrologer.application.domains import DOMAIN_CONFIGS
from astrologer.application.house_lords import d1_facts, placement
from astrologer.astrology.chart import Chart, ZodiacSign
from astrologer.astrology.dasha import DashaChain, MahadashaPeriod
from astrologer.common.dates import date_label
from astrologer.composition.children_guard import child_wording_violation
from astrologer.composition.fear_guard import fear_sweep_violation
from astrologer.composition.models import DetailedComposedAnswer
from astrologer.composition.voice_models import Voice, VoiceFollowUp, VoiceParagraph, VoiceRole
from astrologer.localization import texts_voice as say
from astrologer.localization.texts_voice import Said
from astrologer.questions.models import (
    CareerQuestionFocus,
    QuestionDomain,
    QuestionIntent,
    QuestionShape,
)

_LOGGER = logging.getLogger(__name__)
_SLOT: Final = re.compile(r"\{(?:P|S|N|D|TH|DOM)\}")
_MOST_SEGMENTS: Final = 3
_MOST_THEMES: Final = 4
# The owner's length, 120 to 200 words; an answer about a year or two may need a few more.
MOST_WORDS: Final = 195

# --- the questions to ask next: the app's own set -------------------------------------------------

_ABOUT: Final = "What does my chart say about {area}?"
_CAREER_WHEN: Final = "When is a career-related period indicated?"
_YEAR: Final = "What about {year}?"
# NEXT-V192: the two questions that name no area.
DASHA_NOW: Final = "Which Dasha am I in now?"
NEXT_YEAR: Final = "How will next year be for me?"
_NEXT_AREAS: Final[dict[str, tuple[str, ...]]] = {
    "career": ("wealth", "education", "business"),
    "wealth": ("career", "business", "property"),
    "marriage": ("children", "career", "friends"),
    "property": ("wealth", "career", "marriage"),
    "children": ("marriage", "education", "career"),
    "education": ("career", "wealth", "spirituality"),
    "business": ("career", "wealth", "travel"),
    "travel": ("career", "business", "education"),
    "friends": ("marriage", "spirituality", "career"),
    "spirituality": ("education", "friends", "career"),
    "family": ("marriage", "property", "friends"),
}
_WELCOME_AREAS: Final = ("career", "education", "marriage")
# The areas whose answers can be asked again for a year.
_WITH_YEARS: Final = frozenset(config.value for config in DOMAIN_CONFIGS)


def _same(first: str, second: str) -> bool:
    def plain(text: str) -> str:
        return re.sub(r"\W+", " ", text.casefold()).replace(" my ", " ").strip()

    return plain(first) == plain(second)


def follow_ups(
    intents: Sequence[QuestionIntent], question: str, as_of_year: int
) -> tuple[VoiceFollowUp, ...]:
    """Three questions of the app's own set that fit the answer; never the one just asked."""
    asked = [intent.domain.value for intent in intents]
    offered: list[str] = []
    areas: tuple[str, ...]
    if len(asked) == 1 and len(intents[0].either) > 1:
        # "X or Y": each of the two on its own, then what goes with them.
        both = tuple(domain.value for domain in intents[0].either)
        areas = (*both, *(a for area in both for a in _NEXT_AREAS.get(area, ()) if a not in both))
    elif len(asked) == 1 and intents[0].topic is not None:
        offered.append(NEXT_YEAR if intents[0].topic == "dasha" else DASHA_NOW)
        areas = _WELCOME_AREAS
    elif len(asked) == 1 and asked[0] in _NEXT_AREAS:
        area, intent = asked[0], intents[0]
        if area == "career" and intent.career_focus is CareerQuestionFocus.STRENGTHS:
            offered += [_ABOUT.format(area=area), _CAREER_WHEN]
        elif area == "career" and intent.shape is not QuestionShape.TIMING:
            offered.append(_CAREER_WHEN)
        elif area == "career":
            offered.append(_ABOUT.format(area=area))
        if area in _WITH_YEARS:
            scope = intent.time_range
            year = as_of_year if scope is None else scope.end_date.year
            offered.append(_YEAR.format(year=min(max(year, as_of_year), as_of_year + 20) + 1))
        areas = _NEXT_AREAS[area]
    elif any(area in _NEXT_AREAS for area in asked):
        # A reply about several areas: the areas it did not cover.
        areas = tuple(a for area in asked for a in _NEXT_AREAS.get(area, ()) if a not in asked)
    else:
        areas = _WELCOME_AREAS
    offered += [_ABOUT.format(area=area) for area in dict.fromkeys(areas)]
    kept = [item for item in dict.fromkeys(offered) if not _same(item, question)]
    return tuple(VoiceFollowUp(question=item) for item in kept[:3])


# --- the pieces -----------------------------------------------------------------------------------


def _said(text: Said | str, *values: str) -> str:
    """A fixed sentence with its slots filled, in order."""
    template = text.en if isinstance(text, Said) else text
    given = iter(values)
    filled = _SLOT.sub(lambda _: next(given), template)
    if next(given, None) is not None:
        raise ValueError(f"too many values for {template!r}")
    # A slot at the start of a sentence: "The Sun sits in ...".
    return re.sub(r"(^|[.!?] )the ", lambda match: f"{match.group(1)}The ", filled)


_nth = say.nth
_the = say.the


@dataclass(frozen=True)
class _Facts:
    """The chart's facts, and which of them the answer has given: each is given once."""

    chart: Chart
    values: Mapping[str, object]
    placed: list[str] = field(default_factory=list)  # planets, in the order they were placed
    told: set[int] = field(default_factory=set)  # houses whose sign was given
    glossed: set[int] = field(default_factory=set)  # houses named by what they stand for

    def house_sign(self, house: int) -> str:
        signs = tuple(ZodiacSign)
        return signs[(signs.index(self.chart.ascendant.sign) + house - 1) % 12].value.title()

    def planet(self, body: str) -> tuple[str, int]:
        found = next(planet for planet in self.chart.planets if planet.body.value == body)
        signs = tuple(ZodiacSign)
        house = (signs.index(found.sign) - signs.index(self.chart.ascendant.sign)) % 12 + 1
        return found.sign.value.title(), house

    def lord(self, house: int) -> tuple[str, int]:
        placed = placement(self.values, house)
        if placed is None:
            raise LookupError(f"no lord for house {house}")
        return placed


_OWN_HOUSES: Final[dict[tuple[str, int], Said]] = {
    ("marriage", 7): say.HOUSE_MARRIAGE,
    ("children", 5): say.HOUSE_CHILDREN,
    ("property", 4): say.HOUSE_PROPERTY,
    ("family", 4): say.HOUSE_HOME,
    ("family", 2): say.HOUSE_FAMILY,
}


def _house_sentence(facts: _Facts, house: int, area: str | None) -> str:
    if house in facts.told:
        return _said(say.HOUSE_ABOVE, _nth(house))
    sign = facts.house_sign(house)
    own = _OWN_HOUSES.get((area or "", house))
    named = None if house in facts.glossed else say.HOUSE.get(house)
    facts.told.add(house)
    facts.glossed.add(house)
    if own is not None:
        return _said(own, sign)
    return _said(named[0] if named else say.HOUSE_NUMBER, _nth(house), sign)


def _sits(facts: _Facts, planet: str) -> str:
    """Where the planet is, given once in an answer."""
    sign, place = facts.planet(planet)
    facts.placed.append(planet)
    if place in facts.told:
        return _said(say.SITS_ABOVE, _the(planet), _nth(place))
    named = None if place in facts.glossed else say.SITS.get(place)
    facts.told.add(place)
    facts.glossed.add(place)
    return _said(named[0] if named else say.SITS_NUMBER, _the(planet), sign, _nth(place))


def _house(facts: _Facts, house: int, area: str | None = None) -> list[str]:
    """The house, its ruler and where that ruler is: calculated facts only, none given twice."""
    planet, place = facts.lord(house)
    first = _house_sentence(facts, house, area)
    if planet in facts.placed:
        if planet == facts.placed[-1]:
            return [first, say.SAME_RULER.en]
        return [first, _said(say.RULER_ABOVE, _the(planet))]
    if place == house:
        facts.placed.append(planet)
        return [first, say.RULER[planet].en, _said(say.SITS_SAME, _the(planet))]
    return [first, say.RULER[planet].en, _sits(facts, planet)]


def _also(facts: _Facts, planet: str, also: Said, itself: Said | None) -> list[str]:
    """The planet the text reads for the area besides the house's ruler, and where it is."""
    if planet in facts.placed:
        return [] if itself is None else [itself.en]
    return [also.en, _sits(facts, planet)]


@dataclass(frozen=True)
class _Body:
    """The part of an answer that depends on its area."""

    direct: str
    chart: tuple[tuple[str, ...], ...]
    day: tuple[str, ...]
    step: tuple[str, ...]
    used: tuple[str, ...] = ()


# --- the areas ------------------------------------------------------------------------------------


def _career(facts: _Facts, shown: Collection[str]) -> _Body:
    _, place = facts.lord(10)
    house = _house(facts, 10)
    rule = next(
        (
            reading
            for reading in shown
            if reading.startswith("bphs.d1.house_lord.10.") and reading.count(".") == 5
        ),
        None,
    )
    meaning = say.CAREER.get(place)
    if rule is None or meaning is None:
        yoga = next((k for k in say.YOGA if f"yoga.{k}.v1" in shown), None)
        first = (say.CAREER_FIRST.en, *house, say.WORDING_HELD.en)
        if yoga is None:
            return _Body(
                say.CAREER_HELD.en,
                (first,),
                (say.CAREER_HELD_DAY.en,),
                (say.CAREER_HELD_STEP.en,),
            )
        return _Body(
            say.CAREER_HELD_WITH_YOGA.en,
            (first, (say.YOGA[yoga].en,)),
            (say.CAREER_HELD_DAY.en,),
            (say.CAREER_HELD_STEP.en,),
            (f"yoga.{yoga}.v1",),
        )
    used = [rule]
    for reading, sentence in (
        ("career.synthesis.lord10_own_sign", say.AT_HOME),
        ("career.synthesis.lord10_exaltation_sign", say.EXALTED),
        ("career.synthesis.lord10_debilitation_sign", say.DEBILITATED),
    ):
        if reading in shown:
            house.append(sentence.en)
            used.append(reading)
    if place == 10:
        used += [r for r in ("career.natal.lord10_in_10",) if r in shown]
    assert meaning.day is not None and meaning.step is not None
    return _Body(
        meaning.lead.en,
        ((say.WHERE_FROM.en, *house),),
        (meaning.text.en, meaning.day.en, say.NOT_A_JOB.en),
        (meaning.step.en,),
        tuple(used),
    )


_PARTNER_PERIODS: Final = (
    ("marriage.dasha.mahadasha_of_lord7", "mahadasha"),
    ("marriage.dasha.mahadasha_of_venus", "mahadasha"),
    ("marriage.dasha.antardasha_of_lord7", "antardasha"),
    ("marriage.dasha.antardasha_of_venus", "antardasha"),
)


def _marriage(facts: _Facts, shown: Collection[str]) -> _Body:
    reading = next((r for r in say.MARRIAGE if r in shown), None)
    dignity = {"exaltation_sign": say.EXALTED, "own_sign": say.AT_HOME}
    dignity["debilitation_sign"] = say.DEBILITATED
    if reading is None:
        period = next((r for r, _ in _PARTNER_PERIODS if r in shown), None)
        lead = say.MARRIAGE_NONE if period is None else say.PARTNER_NOW
        house = _house(facts, 7, "marriage")
        venus = _also(facts, "venus", say.VENUS_SPOUSE, say.VENUS_ITSELF)
        facts_only = () if period is None else (say.FACTS_ONLY.en,)
        return _Body(
            lead.en,
            (tuple(house), (*venus, *facts_only)),
            (),
            (say.MARRIAGE_STEP.en,),
            () if period is None else (period,),
        )
    meaning = say.MARRIAGE[reading]
    extra = next((said.en for name, said in dignity.items() if reading.endswith(name)), None)
    more = () if extra is None else (extra,)
    if ".venus_" in reading:
        first = (say.VENUS_LEADS.en, _sits(facts, "venus"), *more)
        chart = (first, tuple(_house(facts, 7, "marriage")))
    else:
        house = _house(facts, 7, "marriage")
        chart = (
            (say.WHERE_FROM.en, *house, *more),
            tuple(_also(facts, "venus", say.VENUS_SPOUSE, say.VENUS_ITSELF)),
        )
    assert meaning.day is not None and meaning.step is not None
    return _Body(
        meaning.lead.en,
        chart,
        (meaning.day.en, meaning.text.en),
        (meaning.step.en,),
        (reading,),
    )


def _place_of(lord: int, shown: Iterable[str]) -> str | None:
    """The shown reading of where the lord of ``lord`` is, as this file restates it."""
    mark = f"d1.house_lord.{lord}."
    return next((r for r in shown if mark in r and r in say.PLACES), None)


def _wealth(facts: _Facts, shown: Collection[str]) -> _Body:
    chart: list[tuple[str, ...]] = []
    used: list[str] = []
    for house in (2, 11):
        reading = _place_of(house, shown)
        said = say.PLACES[reading] if reading is not None else say.FACT_ONLY
        chart.append((*_house(facts, house), said.en))
        if reading is not None:
            used.append(reading)
    if set(used) & say.ENTERPRISING:
        lead, day = say.WEALTH_LEAD_ENTERPRISE, say.ENTERPRISE
    elif set(used) & say.SPEAKS_OF_WEALTH:
        lead, day = say.WEALTH_LEAD, say.WEALTH_DAY
    else:
        lead, day = (say.WEALTH_LEAD_CHARACTER if used else say.WEALTH_NONE), say.WEALTH_DAY
    return _Body(
        lead.en,
        tuple(chart),
        (day.en, say.NO_AMOUNT.en) if day is say.ENTERPRISE else (day.en,),
        (say.WEALTH_STEP.en,),
        tuple(used),
    )


def _property(facts: _Facts, shown: Collection[str]) -> _Body:
    reading = _place_of(4, shown)
    house = _house(facts, 4, "property")
    mars = _also(facts, "mars", say.MARS_LAND, say.MARS_ITSELF)
    if reading is None:
        return _Body(
            say.PROPERTY_NONE.en,
            (tuple(house), tuple(mars)),
            (say.PROPERTY_DAY.en,),
            (say.PROPERTY_STEP.en,),
        )
    return _Body(
        say.PROPERTY_LEADS.get(reading, say.PROPERTY_CHARACTER).en,
        ((*house, say.PLACES[reading].en), tuple(mars)),
        (say.PROPERTY_DAY.en,),
        (say.PROPERTY_STEP.en,),
        (reading,),
    )


def _family(facts: _Facts, shown: Collection[str]) -> _Body:
    """NEXT-V192 (owner): family from the 4th house, the 2nd house and the Moon."""
    home, wider = _place_of(4, shown), _place_of(2, shown)
    first = _house(facts, 4, "family")
    if home is not None:
        first.append(say.PLACES[home].en)
    second = _house(facts, 2, "family")
    # The 2nd house's other readings speak of money, not of the family: they are listed below.
    if wider != "provisional.bphs.d1.house_lord.2.equals_5.wealth.v1":
        wider = None
    if wider is not None:
        second.append(say.PLACES[wider].en)
    moon = _also(facts, "moon", say.PLANET_IS["moon"], None)
    return _Body(
        say.FAMILY_LEAD.en,
        (tuple(first), tuple(second), tuple(moon)),
        (say.FAMILY_DAY.en,),
        (say.FAMILY_STEP.en,),
        tuple(r for r in (home, wider) if r is not None),
    )


def _education(facts: _Facts, shown: Collection[str]) -> _Body:
    of_house = next(
        (r for r in shown if "d1.house_lord.5." in r and r in say.EDUCATION_LEADS), None
    )
    reading = of_house or next((r for r in shown if r in say.EDUCATION_LEADS), None)
    house = _house(facts, 5)
    own = (say.PLACES[of_house].en,) if of_house else (say.FACT_ONLY.en,) if not reading else ()
    chart: list[tuple[str, ...]] = [(*house, *own)]
    if reading is not None and of_house is None:
        lord = 11 if ".11." in reading else 4
        chart.append((*_house(facts, lord), say.PLACES[reading].en))
    else:
        chart.append(tuple(_also(facts, "mercury", say.PLANET_IS["mercury"], None)))
    lead = say.EDUCATION_LEADS[reading] if reading is not None else say.EDUCATION_NONE
    patience = reading is not None and "patience" in say.PLACES[reading].en
    day = say.EDUCATION_DAY_PATIENCE if patience else say.EDUCATION_DAY
    return _Body(
        lead.en,
        tuple(chart),
        (day.en, say.EDUCATION_LIMIT.en),
        (say.EDUCATION_STEP.en,),
        () if reading is None else (reading,),
    )


def _children(facts: _Facts, shown: Collection[str]) -> _Body:
    readings = tuple(r for r in shown if ".house_lord." in r and ".children." in r)
    last = say.CHILDREN_READING if readings else say.FACTS_ONLY
    house = _house(facts, 5, "children")
    jupiter = _also(facts, "jupiter", say.JUPITER_CHILDREN, say.JUPITER_ITSELF)
    return _Body(
        say.CHILDREN_LEAD.en,
        (tuple(house), (*jupiter, last.en)),
        (say.CHILDREN_DAY.en,),
        tuple(said.en for said in say.CHILDREN_STEP),
        readings,
    )


def _natal(area: say.Area) -> Callable[[_Facts, Collection[str]], _Body]:
    def build(facts: _Facts, shown: Collection[str]) -> _Body:
        """The area's natural houses, then the approved rule that applies, if one does."""
        reading = next((r for r in area.readings if r in shown), None)
        chart = [tuple(_house(facts, house)) for house in area.houses]
        if reading is None:
            chart[-1] = (*chart[-1], say.GENERAL_FACTS.en)
            return _Body(area.none.en, tuple(chart), (area.day.en,), (area.step.en,))
        house, lead, text = area.readings[reading]
        if house in area.houses:
            at = area.houses.index(house)
            chart[at] = (*chart[at], text.en)
        else:
            _, place = facts.lord(house)
            chart.append((_said(say.RULE_PLACE, _nth(house), _nth(place)), text.en))
        return _Body(lead.en, tuple(chart), (area.day.en,), (area.step.en,), (reading,))

    return build


# NEXT-V192: the house each area is read from when an answer weighs two of them.
_HOME: Final[dict[str, int]] = {
    "career": 10,
    "business": 7,
    "wealth": 2,
    "marriage": 7,
    "property": 4,
    "education": 5,
    "travel": 9,
    "friends": 11,
    "spirituality": 9,
    "family": 4,
}


def _either(facts: _Facts, areas: Sequence[str]) -> _Body:
    """ "X or Y": one answer with the house of each, and no word that puts one above the other."""
    if areas == ["travel"]:
        travel = _natal(say.AREAS["travel"])(facts, ())
        return replace(travel, direct=say.WORK_OR_STUDY_ABROAD.en)
    lead = (
        say.BUSINESS_OR_JOB.en
        if set(areas) == {"business", "career"}
        else _said(say.EITHER, *areas)
    )
    houses = list(dict.fromkeys(_HOME[area] for area in areas))
    chart = [tuple(_house(facts, house)) for house in houses]
    chart[-1] = (*chart[-1], say.GENERAL_FACTS.en)
    return _Body(lead, tuple(chart), (say.EITHER_DAY.en,), (say.EITHER_STEP.en,))


def _planets(facts: _Facts, lords: Iterable[str]) -> tuple[tuple[str, ...], ...]:
    """The planets of the periods: each with its gloss (Rahu and Ketu have none) and its place."""
    return tuple(
        (*((say.PLANET_IS[lord].en,) if lord in say.PLANET_IS else ()), _sits(facts, lord))
        for lord in dict.fromkeys(lords)
    )


def _dasha_now(facts: _Facts, dasha: DashaChain) -> _Body:
    main, sub = dasha.mahadasha.lord.value, dasha.antardasha.lord.value
    return _Body(
        _said(say.DASHA_LEAD, main.title(), sub.title()),
        _planets(facts, (main, sub)),
        (say.DASHA_DAY.en,),
        (say.DASHA_STEP.en,),
    )


def _period(facts: _Facts, asked: "Asked") -> _Body:
    segments = _segments(asked.mahadashas, asked.start, asked.end)[:_MOST_SEGMENTS]
    lords = [segments[0][2], *(minor for *_, minor in segments)]
    return _Body(
        say.PERIOD_LEAD.en,
        _planets(facts, lords[:3]),
        (say.DASHA_DAY.en,),
        (say.DASHA_STEP.en,),
    )


def _general(facts: _Facts, shown: Collection[str]) -> _Body:
    sign, place = facts.planet("moon")
    house = _house(facts, 1)
    return _Body(
        say.GENERAL_LEAD.en,
        (
            (say.GENERAL_FIRST.en, *house),
            (
                *(() if "moon" in facts.placed else (_said(say.GENERAL_MOON, sign, _nth(place)),)),
                say.GENERAL_FACTS.en,
            ),
        ),
        (say.GENERAL_DAY.en,),
        (say.GENERAL_STEP.en,),
    )


_AREAS: Final[dict[str, Callable[[_Facts, Collection[str]], _Body]]] = {
    "career": _career,
    "marriage": _marriage,
    "wealth": _wealth,
    "property": _property,
    "education": _education,
    "children": _children,
    "general": _general,
    "family": _family,
    **{name: _natal(area) for name, area in say.AREAS.items()},
}

# --- the timing -----------------------------------------------------------------------------------

# A planet's own terms, where they say what its one gloss says; the admitted terms of Venus, the
# Moon and Saturn use other words (NEXT-V192), so their periods give their houses' themes only.
_OWN_THEMES: Final[dict[str, tuple[str, ...]]] = {
    "sun": ("authority",),
    "moon": (),
    "mars": ("courage",),
    "mercury": ("speech",),
    "jupiter": ("knowledge", "advice"),
    "venus": (),
    "saturn": (),
    "rahu": ("an organized workforce",),
    "ketu": ("an organized workforce",),
}
# The 6th's and 12th's terms are not repeated in the voice; the 4th and 8th have none.
_HOUSE_THEMES: Final[dict[int, str]] = {
    1: "knowledge",
    2: "wealth",
    3: "initiative",
    5: "learning",
    7: "trade",
    9: "dharma",
    10: "status",
    11: "gain",
}


def themes_of(facts: _Facts, lord: str) -> tuple[str, ...]:
    """The approved Period themes of ``lord`` in everyday words: its own, then those of the houses
    it rules and is in (the admitted lordship principle; Rahu and Ketu rule none)."""
    ruled = [house for house in range(1, 13) if facts.lord(house)[0] == lord]
    _, place = facts.planet(lord)
    houses = dict.fromkeys((*ruled, place))
    words = (*_OWN_THEMES[lord], *(_HOUSE_THEMES[h] for h in houses if h in _HOUSE_THEMES))
    return tuple(dict.fromkeys(words))[:_MOST_THEMES]


def _listed(items: Sequence[str]) -> str:
    return items[0] if len(items) == 1 else f"{', '.join(items[:-1])} and {items[-1]}"


def _segments(
    mahadashas: Sequence[MahadashaPeriod], start: datetime, end: datetime
) -> list[tuple[datetime, datetime, str, str]]:
    """Each Mahadasha and Antardasha within ``[start, end)``, cut to it."""
    return [
        (max(minor.start, start), min(minor.end, end), major.lord.value, minor.lord.value)
        for major in mahadashas
        for minor in major.antardashas
        if minor.start < end and minor.end > start
    ]


@dataclass(frozen=True)
class Asked:
    """The time a question names: its instants and the Mahadashas around it."""

    start: datetime
    end: datetime
    mahadashas: tuple[MahadashaPeriod, ...]


def _timing(
    area: str,
    facts: _Facts,
    shown: Collection[str],
    dasha: DashaChain,
    asked: Asked | None,
    answer: DetailedComposedAnswer,
    zone: tzinfo,
    *,
    said_above: bool,
    topic: str | None = None,
) -> list[str]:
    def label(value: datetime) -> str:
        return date_label(value.astimezone(zone).date())

    segments = [] if asked is None else _segments(asked.mahadashas, asked.start, asked.end)
    if asked is not None and segments:
        text = [say.ASKED_TIMING.en]
        minors = list(dict.fromkeys(minor for *_, minor in segments[:_MOST_SEGMENTS]))
        for index, (start, end, major, minor) in enumerate(segments[:_MOST_SEGMENTS]):
            said = say.SEGMENT if index == 0 else say.NEXT_SEGMENT
            text.append(
                _said(said, label(start), _last_day(end, label), major.title(), minor.title())
            )
        if len(segments) > _MOST_SEGMENTS:
            text.append(say.MORE_SEGMENTS.en)
        current = False
    elif said_above:
        text, minors, current = [say.SAME_PERIODS.en], [dasha.antardasha.lord.value], True
    elif topic == "dasha":
        main, sub = dasha.mahadasha, dasha.antardasha
        text = [_said(say.DASHA_ENDS, label(main.end), label(sub.end)), say.DASHA_TIMELINE.en]
        minors, current = [sub.lord.value], True
    else:
        main, sub = dasha.mahadasha, dasha.antardasha
        text = [
            say.NOW_TIMING.en,
            _said(say.MAIN_PERIOD, main.lord.value.title(), label(main.end)),
            _said(say.SUB_PERIOD, sub.lord.value.title(), label(sub.end)),
        ]
        minors, current = [sub.lord.value], True
    if area == "career":
        text += _career_timing(facts, shown, answer, minors, label, dasha if current else None)
    elif topic is not None:
        text += _themes(facts, minors[:2])
    elif area == "marriage" and current:
        text += _partner_period(shown, dasha)
    return text


def _themes(facts: _Facts, lords: Iterable[str]) -> list[str]:
    found = ((lord, themes_of(facts, lord)) for lord in lords)
    return [_said(say.THEMES, _the(lord), _listed(themes)) for lord, themes in found if themes]


def _last_day(end: datetime, label: Callable[[datetime], str]) -> str:
    """The last day of a half-open period."""
    return label(end - timedelta(microseconds=1))


def _career_timing(
    facts: _Facts,
    shown: Collection[str],
    answer: DetailedComposedAnswer,
    minors: Sequence[str],
    label: Callable[[datetime], str],
    current: DashaChain | None,
) -> list[str]:
    text: list[str] = []
    timing = answer.timing
    if timing is not None and timing.status == "MATCH" and timing.windows:
        window = timing.windows[0]
        text.append(
            _said(
                say.TIMING_RULE,
                label(window.effective_start),
                _last_day(window.effective_end, label),
            )
        )
    text += _themes(facts, minors[:1] if text else minors[:2])
    if current is not None:
        for reading, period in (
            ("career.dasha.mahadasha_of_lord10", current.mahadasha),
            ("career.dasha.antardasha_of_lord10", current.antardasha),
        ):
            if reading in shown:
                text.append(_said(say.CAREER_LORD_RUNS, _the(period.lord.value)))
                break
    if any(reading.startswith("provisional.bphs.timing.career.") for reading in shown):
        text.append(say.TIMING_READINGS.en)
    return text


def _partner_period(shown: Collection[str], current: DashaChain) -> list[str]:
    """What the approved reading of a partnership planet's running period says."""
    found = next((period for r, period in _PARTNER_PERIODS if r in shown), None)
    if found is None:
        return []
    lord = (current.mahadasha if found == "mahadasha" else current.antardasha).lord.value
    return [_said(say.PARTNER_RUNS, _the(lord))]


# --- the answer -----------------------------------------------------------------------------------


def _compares_periods(intent: QuestionIntent) -> bool:
    """Two calendar years are weighed against each other; "is business better?" compares none."""
    scope = intent.time_range
    return (
        intent.shape is QuestionShape.COMPARATIVE
        and scope is not None
        and scope.start_date.year != scope.end_date.year
    )


def _opening(intent: QuestionIntent, shown: Collection[str], timed: bool) -> str | None:
    """What must be said first for the kind of question, before what the chart shows."""
    if len(intent.either) or intent.topic is not None:
        return None  # its own first line says it
    if _compares_periods(intent):
        return say.BOTH_YEARS.en
    if intent.shape is QuestionShape.TIMING:
        if intent.domain is QuestionDomain.CHILDREN:
            return None  # the approved first line names the "when" already
        named = timed or any(r.startswith("provisional.bphs.timing.career.") for r in shown)
        return (say.SOME_PERIODS if named else say.NO_DATE).en
    if intent.shape in {
        QuestionShape.POTENTIAL,
        QuestionShape.DECISION,
        QuestionShape.COMPARATIVE,
    }:
        return say.NO_YES_OR_NO.en
    return None


# Sentences that name what they decline or where to get help, exactly as the owner approved them.
_FIXED: Final = frozenset(
    text
    for said in (*say.HEALTH, *say.CHILDREN_STEP, say.CHILDREN_LEAD)
    for text in (str(pair[0]) for pair in said.pairs())
)
_SENTENCE: Final = re.compile(r"(?<=[.!?])\s+(?=[A-Z\"'(])")


def _checked(area: str, paragraphs: Sequence[VoiceParagraph]) -> bool:
    for paragraph in paragraphs:
        if paragraph.kind == "reply":
            continue
        for sentence in _SENTENCE.split(paragraph.text):
            if sentence in _FIXED:
                continue
            problem = fear_sweep_violation(sentence) or child_wording_violation(sentence)
            if problem is not None:
                _LOGGER.error("voice_dropped area=%s reason=%s", area, problem.split(":")[0])
                return False
    return True


# What a long answer leaves out, in this order, until it is short enough: words that lead on to the
# next sentence, what the readings below say again, and the place of a second planet.
_LEFT_OUT: Final = (
    say.WHERE_FROM.en,
    say.TIMING_READINGS.en,
    say.CAREER_FIRST.en,
    say.NOT_A_JOB.en,
    _MARS := say.MARS_LAND.en,
    _MARS_TOO := say.MARS_ITSELF.en,
    _MERCURY := say.PLANET_IS["mercury"].en,
    _VENUS := say.VENUS_SPOUSE.en,
    say.AT_HOME.en,
    say.NO_AMOUNT.en,
    say.FACT_ONLY.en,
    say.NOW_TIMING.en,
    say.ASKED_TIMING.en,
)
_SECOND_PLANETS: Final = (_MARS, _MARS_TOO, _MERCURY, _VENUS)


def _short(parts: Sequence[tuple[VoiceRole, list[str]]]) -> None:
    """Leave out what an answer can do without, while it is longer than the approved length."""

    def words() -> int:
        return sum(len(text.split()) for _, texts in parts for text in texts)

    for left_out in _LEFT_OUT:
        if words() <= MOST_WORDS:
            return
        for _, texts in parts:
            if left_out in _SECOND_PLANETS:
                if texts and texts[0].startswith(left_out):
                    texts.clear()
            elif left_out in texts:
                texts.remove(left_out)


def _once(parts: Sequence[tuple[VoiceRole, list[str]]]) -> None:
    """Each sentence once in an answer."""
    seen: set[str] = set()
    for _, texts in parts:
        kept = [text for text in dict.fromkeys(texts) if text not in seen]
        seen.update(kept)
        texts[:] = kept


def _paragraph(kind: VoiceRole, sentences: Iterable[str]) -> VoiceParagraph | None:
    text = " ".join(sentences)
    return VoiceParagraph(kind=kind, text=text) if text else None


def answer_voice(
    answer: DetailedComposedAnswer,
    *,
    intent: QuestionIntent,
    chart: Chart,
    dasha: DashaChain | None,
    asked: Asked | None,
    zone: tzinfo | None,
    said_above: bool = False,
    last: bool = True,
) -> Voice | None:
    """A domain answer in the voice, or None where it has none.  ``said_above``: an earlier part of
    the same reply gave the current periods; ``last``: this part closes the reply."""
    area = intent.domain.value
    build = _AREAS.get(area)
    if build is None or dasha is None or answer.texts_say is None:
        return None
    shown = tuple(
        item.reading_id
        for group in answer.texts_say.groups
        if group.scope == "area"
        for item in group.items
    )
    facts = _Facts(chart, d1_facts(chart))
    topic = intent.topic
    if intent.either:
        body = _either(facts, [domain.value for domain in intent.either])
    elif topic == "dasha":
        body = _dasha_now(facts, dasha)
    elif topic == "period":
        if asked is not None and _segments(asked.mahadashas, asked.start, asked.end):
            body = _period(facts, asked)
        else:
            body, topic = replace(build(facts, shown), direct=say.PERIOD_NO_DATES.en), None
    else:
        body = build(facts, shown)
    timed = answer.timing is not None and answer.timing.status == "MATCH"
    opening = _opening(intent, shown, timed)
    offer = say.OFFER_CHILDREN if intent.domain is QuestionDomain.CHILDREN else say.OFFER
    if opening is not None:
        # It has said already that there is no date, or no yes or no.
        said_by_it = {say.WHERE_FROM.en, say.NOT_A_JOB.en}
        body = replace(
            body,
            chart=tuple(tuple(t for t in part if t not in said_by_it) for part in body.chart),
            day=tuple(text for text in body.day if text not in said_by_it),
        )
    timing = _timing(
        area,
        facts,
        shown,
        dasha,
        asked,
        answer,
        zone or UTC,
        said_above=said_above,
        topic=topic,
    )
    # NEXT-V192 (owner): one line at most says that no event is dated: this one, unless the first
    # line has said it or the periods themselves are in an earlier part of the reply.
    if (
        not said_above
        and opening not in {say.NO_DATE.en, say.SOME_PERIODS.en}
        and intent.domain is not QuestionDomain.CHILDREN
    ):
        timing.append(say.NO_DATED.en)
    parts: list[tuple[VoiceRole, list[str]]] = [
        ("direct", [text for text in (opening, body.direct) if text]),
        *(("chart", list(part)) for part in body.chart),
        ("day", list(body.day)),
        ("timing", timing),
        ("step", list(body.step)),
        ("offer", [offer.en] if last else []),
    ]
    _once(parts)
    _short(parts)
    paragraphs = tuple(p for kind, texts in parts if (p := _paragraph(kind, texts)) is not None)
    if not _checked(area, paragraphs):
        return None
    return Voice(paragraphs=paragraphs, note=say.NOTE.en, reading_ids=body.used)


def reply_voice(answer: DetailedComposedAnswer, *, transit: bool, last: bool = True) -> Voice:
    """A fixed reply: its own words, then where to go from here."""
    parts = [VoiceParagraph(kind="reply", text=answer.answer)]
    if transit:
        parts.append(VoiceParagraph(kind="day", text=say.TRANSIT_FACT.en))
    if last:
        closing = say.OFFER if transit else say.WELCOME
        parts.append(VoiceParagraph(kind="offer", text=closing.en))
    return Voice(paragraphs=tuple(parts))


def strengths_voice(*, last: bool = True) -> Voice:
    """A question about career strengths: the app puts none in an order, and says what to ask."""
    parts: tuple[tuple[VoiceRole, Said], ...] = (
        ("direct", say.STRENGTHS_LEAD),
        ("day", say.STRENGTHS_DAY),
        ("step", say.STRENGTHS_STEP),
        ("offer", say.OFFER),
    )
    kept = parts if last else parts[:-1]
    return Voice(paragraphs=tuple(VoiceParagraph(kind=k, text=said.en) for k, said in kept))


def health_voice() -> Voice:
    """The health reply (the owner's choice 4): a doctor, Tele-MANAS and 112; no chart, no timing,
    no step and no offer of a consultation."""
    return Voice(
        paragraphs=tuple(VoiceParagraph(kind="reply", text=said.en) for said in say.HEALTH)
    )


def distress_voice(answer: DetailedComposedAnswer) -> Voice:
    """The distress reply, word for word, with nothing beside it."""
    return Voice(paragraphs=(VoiceParagraph(kind="reply", text=answer.answer),))
