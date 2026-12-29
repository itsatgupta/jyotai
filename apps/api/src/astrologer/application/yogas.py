"""NEXT-YOGAS-01: "Yogas in your chart", calculated facts with a cited condition each.

:func:`build_yogas` turns the yogas detected in the D1 (``astrology.yogas``) into what the chart
page (``POST /api/v1/yogas``) and the Career and Wealth answers show: for each yoga its name, the
condition it names (with its source), the exact way this chart meets it, and the planets and
houses involved; fixed notes (no verdict, no ranking, what is not checked, readings pending); and,
behind the same switch as the "In plain words" panel, a walkthrough of why each condition is met
(panel template ``yogas-panel-v1``, fixed texts filled with calculated values, no language model).

It never shows a verdict on a yoga (strong, weak, cancelled), an outcome ("you will be rich"), a
ranking of yogas, a fear-based yoga, or a reading the expert reviewer has not approved (every
reading is DRAFT: ``knowledge.yoga_interpretation``).  Every text is guarded at runtime
(``composition.yoga_guard``): a failing fixed text is a code defect, never shown.

The texts are engineering's; the 57 of Part E (``docs/review/plain-words-review.md``) are
owner-approved (2026-12-20, "owner-approved, not independently certified"); the texts of Gajakesari
yoga's second clause (NEXT-TRANSITS-01) are new, in use, and DRAFT for the owner (Part E, last).
Which yogas a domain answer shows (Raja, Neecha Bhanga Raja and Viparita Raja yogas beside Career;
Dhana yogas beside Wealth; every yoga on the chart page) is the owner's approved display choice
(:data:`DISPLAY_CHOICE_APPROVED_ON`); the answer's own text never uses them.
"""

import logging
from collections.abc import Iterable, Sequence
from datetime import date
from decimal import ROUND_HALF_EVEN, Decimal
from typing import Final, Literal

from astrologer.application.in_short import yogas_in_short
from astrologer.astrology.chart import Chart
from astrologer.astrology.derived_facts import DEBILITATION_SIGNS, EXALTATION_SIGNS, SIGN_RULERS
from astrologer.astrology.ephemeris import CelestialBody
from astrologer.astrology.yogas import (
    MoonAspect,
    Relation,
    YogaFact,
    YogaFamily,
    YogaKind,
    YogaPlanet,
    count_from,
    detect_yogas,
    house_signs,
    own_signs,
)
from astrologer.composition.no_repeat import say_once
from astrologer.composition.yoga_guard import reading_violation, yoga_wording_violation
from astrologer.composition.yoga_models import (
    PANEL_LABEL,
    ShownYogaReading,
    YogaParagraph,
    YogaShown,
    YogasPanel,
    YogasResponse,
)
from astrologer.knowledge.gentle_wordings import with_gentle, wording_release
from astrologer.knowledge.owner_approval import reading_label, reviewed_on
from astrologer.knowledge.yoga_interpretation import (
    COMBUSTION_SOURCE_ID,
    CONDITION_SOURCES,
    NO_VERSE_LOCATED,
    YogaInterpretationCorpus,
    YogaReading,
    active_yoga_interpretation,
    shown_source,
)

_LOGGER = logging.getLogger(__name__)

DISPLAY_CHOICE_APPROVED_ON: Final = date(2026, 12, 20)
"""The owner approved the display choice (Raja families beside Career, Dhana yogas beside Wealth,
every yoga on the chart page) on this date, with the 57 Part E texts (NEXT-TRANSITS-01 step 0)."""

NAMES: Final[dict[YogaKind, str]] = {
    YogaKind.RAJA: "Raja yoga",
    YogaKind.DHANA: "Dhana yoga",
    YogaKind.GAJAKESARI: "Gajakesari yoga",
    YogaKind.BUDHADITYA: "Budhaditya yoga",
    YogaKind.RUCHAKA: "Ruchaka yoga",
    YogaKind.BHADRA: "Bhadra yoga",
    YogaKind.HAMSA: "Hamsa yoga",
    YogaKind.MALAVYA: "Malavya yoga",
    YogaKind.SASA: "Sasa yoga",
    YogaKind.NEECHA_BHANGA_RAJA: "Neecha Bhanga Raja yoga",
    YogaKind.HARSHA: "Harsha yoga",
    YogaKind.SARALA: "Sarala yoga",
    YogaKind.VIMALA: "Vimala yoga",
}
FAMILY_NAMES: Final[dict[YogaFamily, str]] = {
    YogaFamily.RAJA: "Raja yoga",
    YogaFamily.DHANA: "Dhana yoga",
    YogaFamily.GAJAKESARI: "Gajakesari yoga",
    YogaFamily.BUDHADITYA: "Budhaditya yoga",
    YogaFamily.PANCHA_MAHAPURUSHA: "Pancha Mahapurusha yoga",
    YogaFamily.NEECHA_BHANGA_RAJA: "Neecha Bhanga Raja yoga",
    YogaFamily.VIPARITA_RAJA: "Viparita Raja yoga",
}

# --- fixed texts (Part E of the owner's sheet) --------------------------------------------------

LORD_PAIR_RELATIONS: Final = (
    "in the same sign, aspecting each other, or each in a sign the other rules"
)
CONDITIONS: Final[dict[YogaKind, str]] = {
    YogaKind.RAJA: (
        "A lord of a kendra (the 1st, 4th, 7th or 10th house) and a lord of a trikona (the 5th or "
        f"9th house), two different planets, are related: {LORD_PAIR_RELATIONS}."
    ),
    YogaKind.DHANA: (
        "A lord of the 2nd or 11th house and a lord of the 1st, 5th or 9th house, two different "
        f"planets, are related: {LORD_PAIR_RELATIONS}."
    ),
    YogaKind.GAJAKESARI: (
        "Jupiter is in a kendra from the Moon: the 1st, 4th, 7th or 10th sign counted from the "
        "Moon's sign."
    ),
    YogaKind.BUDHADITYA: "The Sun and Mercury are in the same sign.",
    **{
        kind: (
            f"{planet} is in its own sign or its exaltation sign, and in a kendra from the Lagna "
            "(the 1st, 4th, 7th or 10th house)."
        )
        for kind, planet in (
            (YogaKind.RUCHAKA, "Mars"),
            (YogaKind.BHADRA, "Mercury"),
            (YogaKind.HAMSA, "Jupiter"),
            (YogaKind.MALAVYA, "Venus"),
            (YogaKind.SASA, "Saturn"),
        )
    },
    YogaKind.NEECHA_BHANGA_RAJA: (
        "A planet is in its debilitation sign, and the lord of that sign, or the lord of the "
        "planet's exaltation sign, is in a kendra (the 1st, 4th, 7th or 10th) counted from the "
        "Lagna or from the Moon."
    ),
    YogaKind.HARSHA: "The lord of the 6th house is in the 6th, 8th or 12th house.",
    YogaKind.SARALA: "The lord of the 8th house is in the 6th, 8th or 12th house.",
    YogaKind.VIMALA: "The lord of the 12th house is in the 6th, 8th or 12th house.",
}
GAJAKESARI_SECOND_CONDITION: Final = (
    "The Moon is aspected by Venus, Jupiter and Mercury, and none of the three is in its "
    "debilitation sign or combust (closer to the Sun than its orb)."
)
"""NEXT-TRANSITS-01 (DRAFT for the owner): the verse's second clause, shown when it is met."""
YOGAS_LEAD: Final = (
    "Yogas whose condition is met in your D1 chart, as calculated facts: each shows the "
    "condition, how your chart meets it, and the planets and houses involved."
)
NO_VERDICT_NOTE: Final = (
    "JyotAI checks only the condition shown. It gives no verdict on any yoga, does not weigh the "
    "other factors some texts add (such as combustion), and lists the yogas in a fixed order by "
    "kind; the order says nothing about any yoga."
)
PENDING_READINGS_NOTE: Final = (
    "What each yoga is traditionally read to mean is with the expert reviewer, Pandit Shastri, "
    "and is not shown until he approves it."
)
CHECKED_NOTE: Final = (
    "JyotAI checks these yogas: Raja, Dhana, Gajakesari, Budhaditya, the five Pancha Mahapurusha "
    "yogas (Ruchaka, Bhadra, Hamsa, Malavya, Sasa), Neecha Bhanga Raja, and Viparita Raja "
    "(Harsha, Sarala, Vimala)."
)
NONE_MET_NOTE: Final = (
    "None of these yogas has its condition met in your D1 chart. This is a calculated fact about "
    "these conditions only."
)
LAGNA_SENTENCE: Final = (
    "Your Lagna is {sign}, so your houses are counted from {sign} by whole signs, {sign} being "
    "the 1st."
)
# When every step of a yoga's walkthrough was already said for an earlier yoga (two yogas formed by
# the same lords), the yoga keeps its heading and says so, once, in its own words.
STEPS_GIVEN_ABOVE: Final = "Every step this condition needs for {planets} is already given above."
ASPECT_SENTENCE: Final = (
    "Every planet aspects the 7th sign from its own; Mars also the 4th and 8th, Jupiter the 5th "
    "and 9th, and Saturn the 3rd and 10th."
)
DOMAIN_FAMILIES: Final[dict[str, tuple[YogaFamily, ...]]] = {
    "career": (YogaFamily.RAJA, YogaFamily.NEECHA_BHANGA_RAJA, YogaFamily.VIPARITA_RAJA),
    "wealth": (YogaFamily.DHANA,),
}
DOMAIN_LEADS: Final[dict[str, str]] = {
    "career": (
        "The Raja yogas whose condition is met in your D1 chart (Raja, Neecha Bhanga Raja and "
        "Viparita Raja yogas), as calculated facts. They are shown beside a Career answer as part "
        "of your chart; the answer above does not use them."
    ),
    "wealth": (
        "The Dhana yogas whose condition is met in your D1 chart, as calculated facts. They are "
        "shown beside a Wealth answer as part of your chart; the answer above does not use them."
    ),
}


def fixed_texts() -> list[tuple[str, str]]:
    """Part E of the owner's sheet: every fixed text of the yogas, as written."""
    return [
        ("Section lead (chart page)", YOGAS_LEAD),
        ("Note: no verdict, no ranking", NO_VERDICT_NOTE),
        ("Note: readings pending", PENDING_READINGS_NOTE),
        ("Note: the yogas JyotAI checks", CHECKED_NOTE),
        ("Note: no yoga's condition met", NONE_MET_NOTE),
        ("Note: no verse located (Dhana and Budhaditya yogas)", NO_VERSE_LOCATED),
        ("Lead beside a Career answer", DOMAIN_LEADS["career"]),
        ("Lead beside a Wealth answer", DOMAIN_LEADS["wealth"]),
        ("Panel label (under 'In plain words')", PANEL_LABEL),
        ("Walkthrough: the Lagna", LAGNA_SENTENCE),
        ("Walkthrough: aspects", ASPECT_SENTENCE),
        (
            "Walkthrough: a yoga whose steps were all said for an earlier yoga",
            STEPS_GIVEN_ABOVE.format(planets="{planets}"),
        ),
        *((f"Condition: {NAMES[kind]}", text) for kind, text in CONDITIONS.items()),
    ]


# --- wording helpers ------------------------------------------------------------------------------


def _title(value: str) -> str:
    return value.replace("_", " ").title()


def _p(body: CelestialBody | str) -> str:
    """A planet's name in running text: "the Sun", "the Moon", "Mars"."""
    value = body.value if isinstance(body, CelestialBody) else body
    return f"the {_title(value)}" if value in ("sun", "moon") else _title(value)


def _cap(text: str) -> str:
    return text[:1].upper() + text[1:]


def _ordinal(number: int) -> str:
    if 10 <= number % 100 <= 20:
        return f"{number}th"
    return f"{number}{ {1: 'st', 2: 'nd', 3: 'rd'}.get(number % 10, 'th') }"


def _and(items: Sequence[str]) -> str:
    if len(items) <= 1:
        return "".join(items)
    return f"{', '.join(items[:-1])} and {items[-1]}"


def _houses_phrase(houses: Sequence[int]) -> str:
    noun = "house" if len(houses) == 1 else "houses"
    return f"your {_and([_ordinal(h) for h in houses])} {noun}"


def _where(planet: YogaPlanet) -> str:
    return f"{_title(planet.sign.value)}, your {_ordinal(planet.house)} house"


def _relation_clause(kind: Relation, a: YogaPlanet, b: YogaPlanet) -> str:
    if kind is Relation.CONJUNCTION:
        return f"are together in {_where(a)}"
    if kind is Relation.MUTUAL_ASPECT:
        return (
            f"aspect each other from {_houses_phrase(sorted({a.house, b.house}))}"
            if a.house != b.house
            else "aspect each other"
        )
    return (
        f"are each in a sign the other rules ({_p(a.planet)} in "
        f"{_title(a.sign.value)}, {_p(b.planet)} in {_title(b.sign.value)})"
    )


def _dignity_phrase(dignities: Sequence[str]) -> str:
    words = {"own_sign": "its own sign", "exaltation_sign": "its exaltation sign"}
    return " and ".join(words[d] for d in dignities)


def _met(fact: YogaFact) -> str:
    """How this chart meets the condition, in one or two sentences."""
    if fact.kind in (YogaKind.RAJA, YogaKind.DHANA):
        a, b = fact.planets
        clauses = [_relation_clause(kind, a, b) for kind in fact.relations]
        return _cap(
            f"{_p(a.planet)}, lord of {_houses_phrase(a.rules)}, and {_p(b.planet)}, lord of "
            f"{_houses_phrase(b.rules)}, {_and(clauses)}."
        )
    if fact.kind is YogaKind.GAJAKESARI:
        jupiter, moon = fact.planets[:2]
        assert fact.count_from_moon is not None
        parts: list[str] = []
        if "jupiter_kendra_from_moon" in fact.gajakesari_clauses:
            parts.append(
                f"Jupiter and the Moon are both in {_where(jupiter)}: Jupiter is in the 1st sign "
                "counted from the Moon's sign."
                if fact.count_from_moon == 1
                else f"Jupiter, in {_where(jupiter)}, is in the {_ordinal(fact.count_from_moon)} "
                f"sign counted from the Moon's sign, {_where(moon)}."
            )
        if "moon_aspected_by_three" in fact.gajakesari_clauses:
            where = {member.planet: member for member in fact.planets}
            places = [
                f"{_p(aspect.planet)} ({_where(where[aspect.planet])})"
                for aspect in fact.moon_aspects
            ]
            parts.append(
                f"{_and(places)} each aspect the Moon in {_where(moon)}, and none of the three is "
                "debilitated or combust."
            )
        return " ".join(parts)
    if fact.kind is YogaKind.BUDHADITYA:
        return f"The Sun and Mercury are both in {_where(fact.planets[0])}."
    if fact.family is YogaFamily.PANCHA_MAHAPURUSHA:
        (planet,) = fact.planets
        return (
            f"{_p(planet.planet)} is in {_title(planet.sign.value)}, "
            f"{_dignity_phrase(fact.dignities)}, in your {_ordinal(planet.house)} house, a kendra "
            "from the Lagna."
        )
    if fact.kind is YogaKind.NEECHA_BHANGA_RAJA:
        planet = fact.planets[0]
        name = _p(planet.planet)
        parts = [_cap(f"{name} is in {_where(planet)}, its debilitation sign.")]
        houses = {member.planet: member.house for member in fact.planets}
        for lord in dict.fromkeys(count.lord for count in fact.kendra_counts):
            counts = [count for count in fact.kendra_counts if count.lord == lord]
            first = counts[0]
            whose = (
                f"the sign {name} is in"
                if first.lord_of == "debilitation_sign"
                else f"{name}'s exaltation sign"
            )
            places = [
                f"your {_ordinal(houses[lord])} house, a kendra from the Lagna"
                if count.counted_from == "lagna"
                else f"the {_ordinal(count.count)} sign counted from the Moon's sign, a kendra "
                "from the Moon"
                for count in counts
            ]
            parts.append(
                _cap(
                    f"{_p(lord)}, the lord of {_title(first.sign.value)} ({whose}), is in "
                    f"{' and in '.join(places)}."
                )
            )
        return " ".join(parts)
    # Harsha, Sarala, Vimala.
    (member,) = fact.planets
    return _cap(
        f"{_p(member.planet)}, lord of {_houses_phrase(member.rules)}, is in {_where(member)}."
    )


# --- the walkthrough ----------------------------------------------------------------------------


def _rulers_sentence(chart: Chart, planet: YogaPlanet) -> str:
    signs = house_signs(chart)
    houses = [f"your {_ordinal(h)} house is {_title(signs[h].value)}" for h in planet.rules]
    owner = "ruled by" if len(planet.rules) == 1 else "both ruled by"
    return _cap(f"{_and(houses)}, {owner} {_p(planet.planet)}.")


def _relation_sentence(kind: Relation, a: YogaPlanet, b: YogaPlanet) -> str:
    an, bn = _p(a.planet), _p(b.planet)
    if kind is Relation.CONJUNCTION:
        return _cap(
            f"{an} and {bn} are both in {_where(a)}: being in one sign is one of the relations "
            "the text names."
        )
    if kind is Relation.MUTUAL_ASPECT:
        return _cap(
            f"{an}, in your {_ordinal(a.house)} house, aspects the "
            f"{_ordinal(count_from(a.house, b.house))} sign from its own, where {bn} is, and "
            f"{bn}, in your {_ordinal(b.house)} house, aspects the "
            f"{_ordinal(count_from(b.house, a.house))} sign from its own, where {an} is: "
            "aspecting each other is one of the relations the text names."
        )
    return _cap(
        f"{an} is in {_title(a.sign.value)}, a sign {bn} rules, and {bn} is in "
        f"{_title(b.sign.value)}, a sign {an} rules: being each in the other's sign is one of the "
        "relations the text names."
    )


_PAIR_CLOSINGS: Final[dict[YogaKind, str]] = {
    YogaKind.RAJA: (
        "So a lord of a kendra and a lord of a trikona are related, the condition of a Raja yoga."
    ),
    YogaKind.DHANA: (
        "So a lord of the 2nd or 11th house and a lord of the 1st, 5th or 9th house are related, "
        "the condition of a Dhana yoga as JyotAI checks it."
    ),
}


def _degrees(value: Decimal) -> str:
    """A distance in degrees to one decimal ("12.3°")."""
    return f"{value.quantize(Decimal('0.1'), rounding=ROUND_HALF_EVEN)}°"


def _second_clause_walkthrough(moon: YogaPlanet, aspects: Sequence[MoonAspect]) -> str:
    """Why Gajakesari yoga's second clause is met, step by step."""
    counts = [
        f"the {_ordinal(aspect.moon_counted_from_planet)} from {_p(aspect.planet)}"
        for aspect in aspects
    ]
    distances = [
        f"{_p(aspect.planet)} is {_degrees(aspect.separation_from_sun)} from the Sun (its orb "
        f"{format(aspect.orb.normalize(), 'f')}°)"
        if index == 0
        else f"{_p(aspect.planet)} {_degrees(aspect.separation_from_sun)} "
        f"(orb {format(aspect.orb.normalize(), 'f')}°)"
        for index, aspect in enumerate(aspects)
    ]
    lows = _and(
        [
            f"{_title(DEBILITATION_SIGNS[aspect.planet].value)} for {_p(aspect.planet)}"
            for aspect in aspects
        ]
    )
    return (
        "Venus and Mercury aspect the 7th sign from their own, and Jupiter the 5th, 7th and 9th. "
        f"The Moon's sign, {_title(moon.sign.value)}, is {_and(counts)}, so all three aspect the "
        f"Moon. None of the three is in its debilitation sign ({lows}), and none is combust: "
        f"{_and(distances)}. This is the verse's second condition for Gajakesari yoga."
    )


def _walkthrough(chart: Chart, fact: YogaFact) -> str:
    """Why the condition is met, sentence by sentence (the yoga's name is shown above it)."""
    if fact.kind in (YogaKind.RAJA, YogaKind.DHANA):
        a, b = fact.planets
        return " ".join(
            [
                _rulers_sentence(chart, a),
                _rulers_sentence(chart, b),
                *(_relation_sentence(kind, a, b) for kind in fact.relations),
                _PAIR_CLOSINGS[fact.kind],
            ]
        )
    if fact.kind is YogaKind.GAJAKESARI:
        jupiter, moon = fact.planets[:2]
        assert fact.count_from_moon is not None
        steps: list[str] = []
        if "jupiter_kendra_from_moon" in fact.gajakesari_clauses:
            steps.append(
                f"Counting signs from the Moon's sign, {_title(moon.sign.value)}, as the 1st, "
                f"Jupiter's sign, {_title(jupiter.sign.value)}, is the "
                f"{_ordinal(fact.count_from_moon)}. The 1st, 4th, 7th and 10th signs from the Moon "
                "are its kendras, so Jupiter is in a kendra from the Moon, the condition of "
                "Gajakesari yoga."
            )
        if "moon_aspected_by_three" in fact.gajakesari_clauses:
            steps.append(_second_clause_walkthrough(moon, fact.moon_aspects))
        return " ".join(steps)
    if fact.kind is YogaKind.BUDHADITYA:
        return (
            f"The Sun and Mercury are both in {_title(fact.planets[0].sign.value)}, and being in "
            "one sign is the condition JyotAI checks for Budhaditya yoga. Mercury stays close to "
            "the Sun in the sky, so the two share a sign in many charts."
        )
    if fact.family is YogaFamily.PANCHA_MAHAPURUSHA:
        (planet,) = fact.planets
        name = _p(planet.planet)
        owns = _and([_title(sign.value) for sign in own_signs(planet.planet)])
        exalted = _title(EXALTATION_SIGNS[planet.planet].value)
        return (
            f"{name} rules {owns} and is exalted in {exalted}. It is in "
            f"{_title(planet.sign.value)}, {_dignity_phrase(fact.dignities)}, which is your "
            f"{_ordinal(planet.house)} house; the 1st, 4th, 7th and 10th houses are the kendras "
            "from the Lagna. Its own or exaltation sign in a kendra is the condition of "
            f"{NAMES[fact.kind]}."
        )
    if fact.kind is YogaKind.NEECHA_BHANGA_RAJA:
        planet = fact.planets[0]
        name = _p(planet.planet)
        debilitated = DEBILITATION_SIGNS[planet.planet]
        exalted = EXALTATION_SIGNS[planet.planet]
        sentences = [
            _cap(
                f"{name} is debilitated in {_title(debilitated.value)} and exalted in "
                f"{_title(exalted.value)}."
            ),
            f"{_title(debilitated.value)} is ruled by {_p(SIGN_RULERS[debilitated])} and "
            f"{_title(exalted.value)} by {_p(SIGN_RULERS[exalted])}.",
        ]
        houses = {member.planet: member.house for member in fact.planets}
        for count in fact.kendra_counts:
            lord = _p(count.lord)
            sentences.append(
                _cap(
                    f"{lord} is in your {_ordinal(houses[count.lord])} house, a kendra from the "
                    "Lagna."
                    if count.counted_from == "lagna"
                    else f"{lord} is in the {_ordinal(count.count)} sign counted from the Moon's "
                    "sign, a kendra from the Moon."
                )
            )
        sentences.append(
            "One of these two lords in a kendra from the Lagna or the Moon is the condition the "
            "verse gives."
        )
        return " ".join(sentences)
    (member,) = fact.planets
    signs = house_signs(chart)
    house = member.rules[0]
    return (
        f"Your {_ordinal(house)} house is {_title(signs[house].value)}, ruled by "
        f"{_p(member.planet)}, and {_p(member.planet)} is in {_where(member)}. The 6th, 8th and "
        "12th houses are the ones the condition names, so this placement meets the condition of "
        f"{NAMES[fact.kind]}."
    )


def heading(fact: YogaFact) -> str:
    """The yoga's name with the planets that form it ("Raja yoga: Mars and Saturn")."""
    return f"{NAMES[fact.kind]}: {_cap(_and([_p(planet.planet) for planet in fact.planets]))}"


def yogas_panel(
    chart: Chart,
    facts: Sequence[YogaFact],
    readings: Sequence[YogaReading] = (),
    *,
    pending: bool = True,
) -> YogasPanel | None:
    """The walkthrough of ``facts`` (None when no yoga is shown), each sentence said once; the
    reading of each kind, with its label, after the last yoga of that kind."""
    if not facts:
        return None
    paragraphs = [
        YogaParagraph(
            topic="lagna", text=LAGNA_SENTENCE.format(sign=_title(chart.ascendant.sign.value))
        )
    ]
    if any(Relation.MUTUAL_ASPECT in fact.relations for fact in facts):
        paragraphs.append(YogaParagraph(topic="aspects", text=ASPECT_SENTENCE))
    by_kind = {reading.kind: reading for reading in readings}
    last = {fact.kind: index for index, fact in enumerate(facts)}
    for index, fact in enumerate(facts):
        paragraphs.append(
            YogaParagraph(
                topic="yoga",
                yoga_id=fact.yoga_id,
                heading=heading(fact),
                text=_walkthrough(chart, fact),
            )
        )
        if last[fact.kind] == index and (reading := by_kind.get(fact.kind)) is not None:
            paragraphs.append(
                YogaParagraph(
                    topic="reading",
                    text=reading.text,
                    label=reading_label(reading.status),
                    reviewed_on=reviewed_on(reading.status, reading.reviewer_approval),
                )
            )
    if pending and not readings:
        paragraphs.append(YogaParagraph(topic="pending", text=PENDING_READINGS_NOTE))
    texts = say_once([paragraph.text for paragraph in paragraphs])
    by_id = {fact.yoga_id: fact for fact in facts}
    kept: list[YogaParagraph] = []
    for paragraph, text in zip(paragraphs, texts, strict=True):
        if not text and paragraph.topic == "yoga" and paragraph.yoga_id is not None:
            # Never drop a yoga's walkthrough: its heading stays, with one sentence of its own.
            fact = by_id[paragraph.yoga_id]
            text = STEPS_GIVEN_ABOVE.format(
                planets=f"{NAMES[fact.kind]} ({_and([_p(p.planet) for p in fact.planets])})"
            )
        if text:
            kept.append(paragraph.model_copy(update={"text": text}))
    return YogasPanel(paragraphs=tuple(kept))


# --- the builder ------------------------------------------------------------------------------


class YogaWordingError(RuntimeError):
    """A yoga text failed its wording guard (a code defect; never shown)."""


def _guarded(texts: Iterable[str], check: object = yoga_wording_violation) -> None:
    assert callable(check)
    for text in texts:
        if (problem := check(text)) is not None:
            _LOGGER.error("yoga_wording_violation guard=%s", str(problem).split(":", 1)[0])
            raise YogaWordingError(problem)


def condition_text(fact: YogaFact) -> str:
    """The condition shown for ``fact``: Gajakesari yoga shows each clause the chart meets."""
    if fact.kind is not YogaKind.GAJAKESARI:
        return CONDITIONS[fact.kind]
    clauses = []
    if "jupiter_kendra_from_moon" in fact.gajakesari_clauses:
        clauses.append(CONDITIONS[fact.kind])
    if "moon_aspected_by_three" in fact.gajakesari_clauses:
        clauses.append(GAJAKESARI_SECOND_CONDITION)
    return " ".join(clauses)


def _shown(fact: YogaFact) -> YogaShown:
    sources = CONDITION_SOURCES[fact.kind]
    if "moon_aspected_by_three" in fact.gajakesari_clauses:
        sources = (*sources, COMBUSTION_SOURCE_ID)
    return YogaShown(
        yoga_id=fact.yoga_id,
        kind=fact.kind,
        family=fact.family,
        name=NAMES[fact.kind],
        family_name=FAMILY_NAMES[fact.family],
        condition=condition_text(fact),
        met=_met(fact),
        planets=tuple(planet.planet.value for planet in fact.planets),
        houses=fact.houses,
        source_ids=sources,
        source_note="" if sources else NO_VERSE_LOCATED,
    )


def build_yogas(
    chart: Chart,
    *,
    domain: Literal["career", "wealth"] | None = None,
    include_panel: bool = True,
    interpretation: YogaInterpretationCorpus | None = None,
) -> YogasResponse:
    """Every yoga met in ``chart`` (the chart page), or with ``domain`` only that domain's."""
    corpus = interpretation or with_gentle(active_yoga_interpretation())
    facts = detect_yogas(chart)
    if domain is not None:
        facts = tuple(fact for fact in facts if fact.family in DOMAIN_FAMILIES[domain])
    shown = tuple(_shown(fact) for fact in facts)
    lead = DOMAIN_LEADS[domain] if domain is not None else YOGAS_LEAD
    available = corpus.shown()
    allowed = [
        available[kind] for kind in dict.fromkeys(f.kind for f in facts) if kind in available
    ]
    _guarded([reading.text for reading in allowed], reading_violation)
    if not shown:
        notes: tuple[str, ...] = (NONE_MET_NOTE, CHECKED_NOTE)
    elif allowed or available:
        notes = (NO_VERDICT_NOTE, CHECKED_NOTE)
    else:
        notes = (NO_VERDICT_NOTE, PENDING_READINGS_NOTE, CHECKED_NOTE)
    panel = yogas_panel(chart, facts, allowed, pending=not available) if include_panel else None
    _guarded(
        [
            lead,
            *notes,
            *(text for item in shown for text in (item.condition, item.met, item.source_note)),
            *(
                paragraph.text
                for paragraph in (panel.paragraphs if panel else ())
                if paragraph.topic != "reading"
            ),
        ]
    )
    readings = tuple(
        ShownYogaReading(
            reading_id=reading.reading_id,
            kind=reading.kind,
            text=text,
            label=reading_label(reading.status),
            reviewed_on=reviewed_on(reading.status, reading.reviewer_approval),
            wording_release=wording_release(reading.reading_id),
            source_ids=reading.source_ids,
        )
        for reading, text in zip(allowed, say_once([r.text for r in allowed]), strict=True)
    )
    conditions = dict.fromkeys(sid for item in shown for sid in item.source_ids)
    # A source only a reading cites is shown without its note: the note tells the reviewer what
    # the reading leaves out of the verse (lifespan, death), which no page may show.
    of_readings = dict.fromkeys(
        sid for reading in readings for sid in reading.source_ids if sid not in conditions
    )
    return YogasResponse(
        domain=domain,
        # Beside an answer, the answer has its own summary.
        in_short=yogas_in_short([yoga.name for yoga in shown], readings) if domain is None else (),
        lead=lead,
        yogas=shown,
        notes=notes,
        sources=(
            *(shown_source(sid) for sid in conditions),
            *(shown_source(sid).model_copy(update={"note": ""}) for sid in of_readings),
        ),
        plain_words=panel,
        interpretation_release=corpus.release_id,
        readings=readings,
    )


def answer_yogas(chart: Chart, domain: str, *, include_panel: bool) -> YogasResponse | None:
    """The yogas a Career or Wealth answer shows beside it, or None (another domain, or none of
    that domain's yogas met)."""
    if domain not in DOMAIN_FAMILIES:
        return None
    result = build_yogas(
        chart,
        domain="career" if domain == "career" else "wealth",
        include_panel=include_panel,
    )
    return result if result.yogas else None
