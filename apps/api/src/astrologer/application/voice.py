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
from dataclasses import dataclass, replace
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
_SLOT: Final = re.compile(r"\{(?:P|S|N|D|TH)\}")
_MOST_SEGMENTS: Final = 3
_MOST_THEMES: Final = 4
# The owner's length, 120 to 200 words; an answer about a year or two may need a few more.
MOST_WORDS: Final = 195

# --- the questions to ask next: the app's own set -------------------------------------------------

_ABOUT: Final = "What does my chart say about {area}?"
_CAREER_WHEN: Final = "When is a career-related period indicated?"
_YEAR: Final = "What about {year}?"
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
    if len(asked) == 1 and asked[0] in _NEXT_AREAS:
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
    chart: Chart
    values: Mapping[str, object]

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


def _house_sentence(
    facts: _Facts, house: int, area: str | None = None, named_above: Collection[int] = ()
) -> str:
    own = {
        "marriage": say.HOUSE_MARRIAGE,
        "children": say.HOUSE_CHILDREN,
        "property": say.HOUSE_PROPERTY,
    }.get(area or "")
    sign = facts.house_sign(house)
    if own is not None:
        return _said(own, sign)
    named = None if house in named_above else say.HOUSE.get(house)
    return _said(named[0] if named else say.HOUSE_NUMBER, _nth(house), sign)


def _lord_sits(facts: _Facts, house: int) -> str:
    planet, place = facts.lord(house)
    if place == house:
        return _said(say.SITS_SAME, _the(planet))
    sign, _ = facts.planet(planet)
    named = say.SITS.get(place)
    return _said(named[0] if named else say.SITS_NUMBER, _the(planet), sign, _nth(place))


def _house(
    facts: _Facts, house: int, area: str | None = None, after: int | None = None
) -> list[str]:
    """The house, its ruler and where that ruler is: calculated facts only.  ``after``: the
    house the answer has just described, so that nothing is explained twice."""
    planet, _ = facts.lord(house)
    named_above = () if after is None else (after, facts.lord(after)[1])
    if after is not None and facts.lord(after)[0] == planet:
        return [_house_sentence(facts, house, area, named_above), say.SAME_RULER.en]
    return [
        _house_sentence(facts, house, area, named_above),
        say.RULER[planet].en,
        _lord_sits(facts, house),
    ]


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
    planet, place = facts.lord(10)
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
    sign, place = facts.planet("venus")
    reading = next((r for r in say.MARRIAGE if r in shown), None)
    house = _house(facts, 7, "marriage")
    venus = _said(say.VENUS_SPOUSE, sign, _nth(place))
    dignity = {"exaltation_sign": say.EXALTED, "own_sign": say.AT_HOME}
    dignity["debilitation_sign"] = say.DEBILITATED
    if reading is None:
        period = next((r for r, _ in _PARTNER_PERIODS if r in shown), None)
        lead = say.MARRIAGE_NONE if period is None else say.PARTNER_NOW
        return _Body(
            lead.en,
            (tuple(house), (venus, say.FACTS_ONLY.en)),
            (),
            (say.MARRIAGE_STEP.en,),
            () if period is None else (period,),
        )
    meaning = say.MARRIAGE[reading]
    extra = next((said.en for name, said in dignity.items() if reading.endswith(name)), None)
    by_venus = ".venus_" in reading
    of_lord = [r for r in shown if r.startswith(("marriage.synthesis.lord7_", "marriage.natal."))]
    if by_venus:
        sits = say.SITS.get(place)
        first = [
            say.VENUS_LEADS.en,
            _said(sits[0] if sits else say.SITS_NUMBER, "Venus", sign, _nth(place)),
        ]
        if extra is not None:
            first.append(extra)
        chart = (tuple(first), (*house, *(() if of_lord else (say.FACT_ONLY.en,))))
    else:
        chart = (
            (say.WHERE_FROM.en, *house, *((extra,) if extra else ())),
            (venus,),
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
        chart.append((*_house(facts, house, after=2 if house == 11 else None), said.en))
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
    sign, place = facts.planet("mars")
    mars = _said(say.MARS_LAND, sign, _nth(place))
    house = _house(facts, 4, "property")
    if reading is None:
        return _Body(
            say.PROPERTY_NONE.en,
            (tuple(house), (mars, say.FACTS_ONLY.en)),
            (say.PROPERTY_DAY.en, say.PROPERTY_LIMIT.en),
            (say.PROPERTY_STEP.en,),
        )
    return _Body(
        say.PROPERTY_LEADS.get(reading, say.PROPERTY_CHARACTER).en,
        ((*house, say.PLACES[reading].en), (mars, say.FACT_ONLY.en)),
        (say.PROPERTY_DAY.en, say.PROPERTY_LIMIT.en),
        (say.PROPERTY_STEP.en,),
        (reading,),
    )


def _education(facts: _Facts, shown: Collection[str]) -> _Body:
    of_house = next(
        (r for r in shown if "d1.house_lord.5." in r and r in say.EDUCATION_LEADS), None
    )
    reading = of_house or next((r for r in shown if r in say.EDUCATION_LEADS), None)
    sign, place = facts.planet("mercury")
    mercury = _said(say.MERCURY_LEARNING, sign, _nth(place))
    house = _house(facts, 5)
    own = (say.PLACES[of_house].en,) if of_house else (say.FACT_ONLY.en,) if not reading else ()
    chart: list[tuple[str, ...]] = [(*house, *own)]
    if reading is not None and of_house is None:
        lord = 11 if ".11." in reading else 4
        chart.append((*_house(facts, lord, after=5), say.PLACES[reading].en))
    else:
        chart.append((mercury, say.FACT_ONLY.en) if of_house else (mercury,))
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
    sign, place = facts.planet("jupiter")
    jupiter = _said(say.JUPITER_CHILDREN, sign, _nth(place))
    readings = tuple(r for r in shown if ".house_lord." in r and ".children." in r)
    last = say.CHILDREN_READING if readings else say.FACTS_ONLY
    return _Body(
        say.CHILDREN_LEAD.en,
        (tuple(_house(facts, 5, "children")), (jupiter, last.en)),
        (say.CHILDREN_DAY.en,),
        tuple(said.en for said in say.CHILDREN_STEP),
        readings,
    )


def _natal(area: say.Area) -> Callable[[_Facts, Collection[str]], _Body]:
    def build(facts: _Facts, shown: Collection[str]) -> _Body:
        reading = next((r for r in area.readings if r in shown), None)
        if reading is None:
            return _Body(
                area.none.en,
                ((*_house(facts, area.home), area.rules.en),),
                (area.day.en,),
                (area.step.en,),
            )
        house, lead, text = area.readings[reading]
        return _Body(
            lead.en,
            ((say.WHERE_FROM.en, *_house(facts, house), text.en),),
            (area.day.en,),
            (area.step.en,),
            (reading,),
        )

    return build


def _general(facts: _Facts, shown: Collection[str]) -> _Body:
    sign, place = facts.planet("moon")
    return _Body(
        say.GENERAL_LEAD.en,
        (
            (say.GENERAL_FIRST.en, *_house(facts, 1)),
            (_said(say.GENERAL_MOON, sign, _nth(place)), say.GENERAL_FACTS.en),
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
    **{name: _natal(area) for name, area in say.AREAS.items()},
}

# --- the timing -----------------------------------------------------------------------------------

_OWN_THEMES: Final[dict[str, tuple[str, ...]]] = {
    "sun": ("authority",),
    "moon": ("authority",),
    "mars": ("courage",),
    "mercury": ("speech",),
    "jupiter": ("knowledge", "advice"),
    "venus": ("advice",),
    "saturn": ("service",),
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
    else:
        text += _link(area, facts, shown, dasha if current else None)
    return text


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
    for lord in minors[:1] if text else minors[:2]:
        themes = themes_of(facts, lord)
        if themes:
            text.append(_said(say.THEMES, _the(lord), _listed(themes)))
    text.append(say.THEMES_NOT_EVENTS.en)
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


def _link(
    area: str, facts: _Facts, shown: Collection[str], current: DashaChain | None
) -> list[str]:
    """What an approved rule says of these dates for the area: that none links them with it."""
    text: list[str] = []
    if current is not None and area == "marriage":
        found = next((period for r, period in _PARTNER_PERIODS if r in shown), None)
        if found is not None:
            lord = (current.mahadasha if found == "mahadasha" else current.antardasha).lord.value
            text.append(_said(say.PARTNER_RUNS, _the(lord)))
    if current is not None and area == "wealth":
        ruler, _ = facts.lord(2)
        if ruler == current.antardasha.lord.value:
            return [_said(say.WEALTH_LORD_RUNS, _the(ruler))]
    return [*text, say.NO_LINK[area].en]


# --- the answer -----------------------------------------------------------------------------------


def _opening(intent: QuestionIntent, shown: Collection[str], timed: bool) -> str | None:
    """What must be said first for the kind of question, before what the chart shows."""
    if intent.shape is QuestionShape.COMPARATIVE:
        return say.BOTH_YEARS.en
    if intent.shape is QuestionShape.TIMING:
        named = timed or any(r.startswith("provisional.bphs.timing.career.") for r in shown)
        return (say.SOME_PERIODS if named else say.NO_DATE).en
    if intent.shape in {QuestionShape.POTENTIAL, QuestionShape.DECISION}:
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
    _MARS := say.MARS_LAND.en.split("{")[0],
    _MERCURY := say.MERCURY_LEARNING.en.split("{")[0],
    _VENUS := say.VENUS_SPOUSE.en.split("{")[0],
    say.AT_HOME.en,
    say.NO_AMOUNT.en,
    say.NOW_TIMING.en,
    say.ASKED_TIMING.en,
)
_SECOND_PLANETS: Final = (_MARS, _MERCURY, _VENUS)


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
    body = build(facts, shown)
    timed = answer.timing is not None and answer.timing.status == "MATCH"
    opening = _opening(intent, shown, timed)
    offer = say.OFFER_CHILDREN if intent.domain is QuestionDomain.CHILDREN else say.OFFER
    if opening is not None:
        # It has said already that there is no date, or no yes or no.
        said_by_it = {say.WHERE_FROM.en, say.NOT_A_JOB.en, say.PROPERTY_LIMIT.en}
        body = replace(
            body,
            chart=tuple(tuple(t for t in part if t not in said_by_it) for part in body.chart),
            day=tuple(text for text in body.day if text not in said_by_it),
        )
    timing = _timing(area, facts, shown, dasha, asked, answer, zone or UTC, said_above=said_above)
    parts: list[tuple[VoiceRole, list[str]]] = [
        ("direct", [text for text in (opening, body.direct) if text]),
        *(("chart", list(part)) for part in body.chart),
        ("day", list(body.day)),
        ("timing", timing),
        ("step", list(body.step)),
        ("offer", [offer.en] if last else []),
    ]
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
