"""NEXT-V150 (owner's brief, 2026-12-28): "What the texts say for your chart".

At the top of a domain answer, every approved reading that applies to the chart, in plain words and
with its label, in two groups:

* **the answer's area**: its reviewed rules and matched timing rules (in their owner-approved plain
  words), the approved readings and significations, the Career timing readings with their periods,
  every commentary whose situation holds, the readings of the area's house lords where none of
  these is one (NEXT-V160), the area's yoga readings and its divisional chart's;
* **the chart as a whole**: the readings of the other yogas met, and Saturn's and Jupiter's transit
  readings at the answer's date.

No new astrology and no new selection: every item comes from what the answer, the yogas, the vargas
and the transit pack already show, so a held text can never appear, and a DRAFT item is never
listed (the beta toggle does not change the section).  Each text passes the owner's fear rule and
the children guard once more here, and is left out if it fails.  A sentence is said once across
the section.  When a group is empty it says so.  Fixed texts:
owner-approved (``docs/review/plain-words-review.md``, Part I).
"""

import logging
from collections.abc import Callable, Collection, Iterator, Sequence
from datetime import UTC, datetime, timedelta, tzinfo
from typing import Final
from zoneinfo import ZoneInfo

from astrologer.application.domains import DOMAIN_CONFIGS
from astrologer.application.house_lords import (
    d1_facts,
    lord_heading,
    lord_readings,
    placement,
)
from astrologer.application.plain_words_panel import PlainWordsPanel
from astrologer.application.transits import date_label
from astrologer.application.yogas import DOMAIN_FAMILIES, NAMES, build_yogas
from astrologer.astrology.chart import Chart, ZodiacSign
from astrologer.astrology.transits import TransitSnapshot
from astrologer.astrology.yogas import YogaFamily
from astrologer.composition.children_guard import child_wording_violation
from astrologer.composition.fear_guard import fear_sweep_violation, transit_children_violation
from astrologer.composition.models import (
    SHOWN_BY_DEFAULT,
    CareerTimingWindowDisplay,
    DetailedComposedAnswer,
    ProvisionalInterpretation,
)
from astrologer.composition.no_repeat import say_once
from astrologer.composition.texts_say_models import (
    TextsSay,
    TextsSayGroup,
    TextsSayItem,
    TextsSayKind,
)
from astrologer.composition.yoga_models import ShownYogaReading
from astrologer.knowledge.commentary import CommentaryContext, CommentaryLibrary
from astrologer.knowledge.gentle_wordings import with_gentle
from astrologer.knowledge.house_lords import active_house_lords
from astrologer.knowledge.owner_approval import reading_label, reviewed_on
from astrologer.knowledge.plain_words_paraphrases import rule_catalogue, statement_sha256
from astrologer.knowledge.transit_interpretation import active_transit_interpretation
from astrologer.questions.models import QuestionDomain

_LOGGER = logging.getLogger(__name__)

LEAD: Final = (
    "These are the approved readings of the classical texts that apply to your chart, each with "
    "its label. Each one says what a text describes; it is not a prediction."
)
AREA_TITLE: Final = "About {area}"
AREA_NOTE: Final = "They apply because of the placements and periods calculated for your chart."
AREA_NONE: Final = "No approved reading about {area} applies to your chart."
QUESTION_TITLE: Final = "About your question"
QUESTION_NONE: Final = "No approved reading for this question applies to your chart."
CHART_TITLE: Final = "For your chart as a whole"
CHART_NOTE: Final = (
    "They come from the yogas in your chart and from the signs Saturn and Jupiter are in on "
    "{date}, whatever you ask about."
)
CHART_NONE: Final = (
    "No approved reading of a yoga in your chart, or of Saturn's or Jupiter's place on {date}, "
    "applies."
)
CHART_ABOVE: Final = (
    "The readings for your chart as a whole are listed with the first part of this answer."
)
TRANSIT_HEADING: Final = "On {date}, {planet} is in the {n} sign from your Moon."
VARGA_HEADINGS: Final[dict[str, str]] = {
    "d2": "Your Hora chart (D2)",
    "d4": "Your Chaturthamsha chart (D4)",
    "d7": "Your Saptamsha chart (D7)",
    "d24": "Your Chaturvimshamsha chart (D24)",
}
RULES_FALLBACK_LABEL: Final = "Independent reviewer (Pandit Shastri, Acharya)"

AREA_NAMES: Final[dict[str, str]] = {
    "travel": "residence away from the birthplace",
    "friends": "friends",
}
_HIGHLIGHTED: Final = ("saturn", "jupiter")


def _ordinal(number: int) -> str:
    return f"{number}{ {1: 'st', 2: 'nd', 3: 'rd'}.get(number, 'th') }"


def _violation(text: str) -> str | None:
    return fear_sweep_violation(text) or child_wording_violation(text)


def _kept(
    items: Sequence[TextsSayItem], check: Callable[[str], str | None] = _violation
) -> list[TextsSayItem]:
    """``items`` without any whose text or heading fails a guard (a defect upstream; logged)."""
    kept = []
    for item in items:
        problem = check(item.text) or (check(item.heading) if item.heading else None)
        if problem is not None:
            _LOGGER.error(
                "texts_say_item_dropped reading=%s reason=%s",
                item.reading_id,
                problem.split(":", 1)[0],
            )
            continue
        kept.append(item)
    return kept


def _window_period(window: CareerTimingWindowDisplay, zone: tzinfo) -> str | None:
    """A matched timing rule's calculated period, worded as the Career timing readings' are."""
    lord, minor = window.mahadasha_lord, window.antardasha_lord
    if lord is None:
        return None
    name = f"{lord.title()} Mahadasha"
    if minor is not None:
        name = f"{minor.title()} Antardasha in the {name}"
    first = date_label(window.effective_start.astimezone(zone).date())
    last = date_label((window.effective_end - timedelta(microseconds=1)).astimezone(zone).date())
    return f"{name}: {first} to {last}."


def _rule_items(
    answer: DetailedComposedAnswer, panel: PlainWordsPanel, zone: tzinfo
) -> Iterator[TextsSayItem]:
    """The reviewed rules the answer shows and its matched timing rules, each once, in their
    owner-approved plain words (the reviewed statement where there are none)."""
    labels: dict[str, str] = {i.rule_id: i.review_type for i in answer.rule_review_types}
    dates = {i.rule_id: i.reviewed_on for i in answer.rule_review_types}
    # Two areas can share a statement: the rule the answer cites is preferred.
    by_statement: dict[str, str] = {}
    for rule in rule_catalogue():
        if rule.rule_id in labels or rule.statement_sha256 not in by_statement:
            by_statement[rule.statement_sha256] = rule.rule_id
    found: dict[str, TextsSayItem] = {}

    def add(kind: TextsSayKind, statement: str, heading: str | None, period: str | None) -> None:
        sha = statement_sha256(statement)
        rule_id = by_statement.get(sha)
        if rule_id is None:
            return
        if (known := found.get(rule_id)) is not None:
            if period is not None and period not in known.periods:
                found[rule_id] = known.model_copy(update={"periods": (*known.periods, period)})
            return
        record = panel.approved.get(sha)
        found[rule_id] = TextsSayItem(
            kind=kind,
            reading_id=rule_id,
            heading=heading,
            text=record.text if record is not None else statement,
            label=labels.get(rule_id, RULES_FALLBACK_LABEL),
            reviewed_on=dates.get(rule_id),
            periods=() if period is None else (period,),
        )

    for evidence in answer.evidence:
        add("rule", evidence.reviewed_statement, evidence.placement_explanation, None)
    if answer.timing is not None and answer.timing.status == "MATCH":
        for window in answer.timing.windows:
            add(
                "timing_rule",
                window.reviewed_statement,
                window.why_this_period_applies,
                _window_period(window, zone),
            )
    if answer.career_comparison is not None:
        for sentence in answer.career_comparison.natal_shared:
            if sentence.basis == "rule":
                add("rule", sentence.text, None, None)
        for column in answer.career_comparison.columns:
            for indication in column.timing_indications:
                add("timing_rule", indication.reviewed_statement, None, None)
    yield from found.values()


_PROVISIONAL_KINDS: Final[dict[str, TextsSayKind]] = {
    "rule": "reading",
    "signification": "signification",
    "timing": "timing_reading",
}


def _provisional_items(
    items: Sequence[ProvisionalInterpretation], panel: PlainWordsPanel
) -> Iterator[TextsSayItem]:
    """The approved readings beside the answer; a DRAFT one or a held wording never."""
    for item in items:
        if item.approval not in SHOWN_BY_DEFAULT or item.wording_held:
            continue
        record = panel.approved.get(statement_sha256(item.statement))
        yield TextsSayItem(
            kind=_PROVISIONAL_KINDS[item.kind],
            reading_id=item.rule_id,
            heading=item.placement_explanation,
            text=record.text if record is not None else item.statement,
            label=item.badge,
            reviewed_on=item.reviewed_on,
            periods=item.periods,
        )


def _commentary_items(
    library: CommentaryLibrary | None, context: CommentaryContext | None
) -> Iterator[TextsSayItem]:
    if library is None or context is None:
        return
    for selected in library.select(context, limit=None):
        record = selected.record
        yield TextsSayItem(
            kind="commentary",
            reading_id=record.commentary_id,
            text=selected.text,
            label=record.label,
            reviewed_on=record.reviewed_on,
        )


# The new readings and those of other areas say nothing of children, and to show one under that area
# would misstate its verse (as the owner decided for the held readings, 2026-12-26).
_NO_HOUSE_LORDS: Final = frozenset({"children"})


# NEXT-V192 (owner): the natural houses of the areas with no domain template.
_NATURAL_HOUSES: Final[dict[str, tuple[int, ...]]] = {
    "family": (4, 2),
    "business": (7, 10),
    "travel": (9, 12),
    "friends": (11,),
    "spirituality": (9,),
}


def _houses(domain: str) -> tuple[int, ...]:
    """The houses an area's answer reads."""
    config = next((c for d, c in DOMAIN_CONFIGS.items() if d.value == domain), None)
    return config.houses if config is not None else _NATURAL_HOUSES.get(domain, ())


def area_lords(chart: Chart, domain: QuestionDomain) -> list[tuple[int, str, int]]:
    """The houses the area's answer reads, each with its lord and the house that lord is in."""
    facts = d1_facts(chart)
    placed = ((lord, placement(facts, lord)) for lord in _houses(domain.value))
    return [(lord, found[0].title(), found[1]) for lord, found in placed if found is not None]


def _house_lord_items(
    chart: Chart, domain: str, listed: Collection[str], panel: PlainWordsPanel
) -> Iterator[TextsSayItem]:
    """NEXT-V160: the readings of the lords of the area's houses (the houses its answer already
    reads), each where the section lists no reading of that lord's placement yet."""
    # Business, travel, friends and spirituality list their own approved rules only.
    if domain in _NO_HOUSE_LORDS or (domain in _NATURAL_HOUSES and domain != "family"):
        return
    facts = d1_facts(chart)
    for lord in _houses(domain):
        placed = placement(facts, lord)
        if placed is None:
            continue
        planet, house = placed
        if set(active_house_lords().at(lord, house).reuses) & set(listed):
            continue
        heading = lord_heading(lord, planet, house)
        for item in lord_readings(facts, lord, panel):
            yield item.model_copy(update={"heading": heading})


def _yoga_item(reading: ShownYogaReading) -> TextsSayItem:
    return TextsSayItem(
        kind="yoga",
        reading_id=reading.reading_id,
        heading=NAMES[reading.kind],
        text=reading.text,
        label=reading.label,
        reviewed_on=reading.reviewed_on,
    )


def _varga_items(answer: DetailedComposedAnswer) -> Iterator[TextsSayItem]:
    for reading in answer.vargas.readings if answer.vargas is not None else ():
        yield TextsSayItem(
            kind="varga",
            reading_id=reading.reading_id,
            heading=VARGA_HEADINGS[reading.chart_type],
            text=reading.text,
            label=reading.label,
            reviewed_on=reading.reviewed_on,
        )


def transit_items(chart: Chart, snapshot: TransitSnapshot, date: str) -> list[TextsSayItem]:
    """Saturn's and Jupiter's readings by the sign each is in from the natal Moon at the
    snapshot's instant (whole signs, the Moon's own sign the 1st, as "Transits now" counts)."""
    moon = next((planet for planet in chart.planets if planet.body.value == "moon"), None)
    if moon is None:
        return []
    signs = tuple(ZodiacSign)
    places = {position.body.value: position.sign for position in snapshot.positions}
    available = with_gentle(active_transit_interpretation()).shown()
    items = []
    for body in _HIGHLIGHTED:
        if body not in places:
            continue
        count = (signs.index(places[body]) - signs.index(moon.sign)) % 12 + 1
        reading = available.get((body, count))
        if reading is None:
            continue
        items.append(
            TextsSayItem(
                kind="transit",
                reading_id=reading.reading_id,
                heading=TRANSIT_HEADING.format(date=date, planet=body.title(), n=_ordinal(count)),
                text=reading.text,
                label=reading_label(reading.status),
                reviewed_on=reviewed_on(reading.status, reading.reviewer_approval),
            )
        )
    return _kept(items, transit_children_violation)


def said_once(groups: Sequence[Sequence[TextsSayItem]]) -> list[tuple[TextsSayItem, ...]]:
    """Each reading and each sentence once across the groups.  Every commentary that applies is
    listed here (the panel shows two at most), so a closing sentence two of them share is said
    with the first only, as for the paraphrases; nothing else of an approved text changes."""
    seen: set[str] = set()
    unique: list[list[TextsSayItem]] = []
    for group in groups:
        kept = []
        for item in group:
            if item.reading_id not in seen:
                seen.add(item.reading_id)
                kept.append(item)
        unique.append(kept)
    every = [item for group in unique for item in group]
    texts = iter(say_once([item.text for item in every]))
    result = []
    for group in unique:
        said = []
        for item in group:
            if text := next(texts):
                said.append(item if text == item.text else item.model_copy(update={"text": text}))
            else:
                _LOGGER.error("texts_say_item_repeats reading=%s", item.reading_id)
        result.append(tuple(said))
    return result


def build_texts_say(
    answer: DetailedComposedAnswer,
    *,
    chart: Chart,
    domain: str,
    panel: PlainWordsPanel,
    context: CommentaryContext | None,
    transits: TransitSnapshot | None,
    as_of: datetime,
    chart_group_shown: bool = False,
    other_areas: Collection[str] = (),
) -> TextsSay:
    """The section above ``answer``.  In a reply about several areas, ``chart_group_shown``: an
    earlier part already lists the readings of the chart as a whole; ``other_areas``: the areas of
    the other parts, whose own yoga readings stay with them."""
    date = date_label(as_of, ZoneInfo(chart.birth_input.timezone))
    families: Collection[YogaFamily] = DOMAIN_FAMILIES.get(domain, ())
    elsewhere = {family for name in other_areas for family in DOMAIN_FAMILIES.get(name, ())}
    yogas = build_yogas(chart, include_panel=False)
    family_of = {yoga.kind: yoga.family for yoga in yogas.yogas}
    of_area = [r for r in yogas.readings if family_of[r.kind] in families]
    others = [r for r in yogas.readings if family_of[r.kind] not in {*families, *elsewhere}]
    rules = [
        *_rule_items(answer, panel, as_of.tzinfo or UTC),
        *_provisional_items(answer.provisional_interpretations, panel),
    ]
    area = [
        *rules,
        *_house_lord_items(chart, domain, {item.reading_id for item in rules}, panel),
        *_commentary_items(panel.commentary, context),
        *(_yoga_item(reading) for reading in of_area),
        *_varga_items(answer),
    ]
    whole = [
        *(_yoga_item(reading) for reading in others),
        *(transit_items(chart, transits, date) if transits is not None else ()),
    ]
    area_items, chart_items = said_once((_kept(area), () if chart_group_shown else _kept(whole)))
    name = AREA_NAMES.get(domain, domain)
    general = domain == "general"
    none = QUESTION_NONE if general else AREA_NONE.format(area=name)
    if chart_group_shown:
        chart_note = CHART_ABOVE
    else:
        chart_note = (CHART_NOTE if chart_items else CHART_NONE).format(date=date)
    return TextsSay(
        lead=None if chart_group_shown else LEAD,
        groups=(
            TextsSayGroup(
                scope="area",
                title=QUESTION_TITLE if general else AREA_TITLE.format(area=name),
                note=none if not area_items else None if chart_group_shown else AREA_NOTE,
                items=area_items,
            ),
            TextsSayGroup(scope="chart", title=CHART_TITLE, note=chart_note, items=chart_items),
        ),
    )
