"""NEXT-YOGAS-01: standard Parashari yogas detected from the D1, calculation only (``yogas-v1``;
``yogas-v2`` since NEXT-TRANSITS-01: Gajakesari yoga's second clause, with combustion).

Every yoga here is a condition on the D1 chart, checked by deterministic code from the chart's
whole-sign houses, the sign rulers and the seven-planet graha drishti already approved for the
derived facts (``astrology.derived_facts``: ``SIGN_RULERS``, ``EXALTATION_SIGNS``,
``DEBILITATION_SIGNS``, ``GRAHA_DRISHTI_HOUSES``; Rahu and Ketu rule no sign and cast no aspect
here).  The result is the calculated fact that a condition is met, with the planets and houses
that meet it; what a yoga is traditionally read to mean is not here
(``knowledge.yoga_interpretation``, DRAFT for the expert reviewer), and nothing weighs, ranks or
cancels a yoga.

The conditions, each with its source (the full citations are in ``application.yogas``):

* **Raja yoga** (BPHS, the project's Hindi edition, राजयोगादिफलाध्यायः v.24, with the kinds of
  relation of v.11): a lord of a kendra (the 1st, 4th, 7th or 10th house) and a lord of a trikona
  (the 5th or 9th house; the edition's Hindi glosses त्रिकोण as "९।५") are two different planets
  and are related: in the same sign (स्थित्येकत्र), aspecting each other (दृष्टिज) or each in the
  other's sign (स्थानसम्बन्ध).  v.11's fourth kind, a one-way aspect, is not used (the owner's
  brief names the other three).
* **Dhana yoga** (the owner's brief; no verse located, see ``application.yogas``): a lord of the
  2nd or 11th house and a lord of the 1st, 5th or 9th house, two different planets, related in one
  of the same three ways.
* **Gajakesari yoga** (अनेकयोगाध्यायः v.1): Jupiter in the 1st, 4th, 7th or 10th sign counted from
  the Moon's sign (inclusive; the first clause), or, since NEXT-TRANSITS-01 (``yogas-v2``), the
  Moon aspected by Venus, Jupiter and Mercury, none of the three in its debilitation sign or combust
  (the second clause: "दृष्टे सितार्येन्दुसुतैः शशाङ्के नीचास्तहीनैः"; the edition's Hindi reads it as all
  three: "शुक्र, गुरु और बुध से देखा जाता हो"; combustion: ``astrology.combustion``).
* **Budhaditya yoga** (no verse located): the Sun and Mercury in the same sign.
* **Pancha Mahapurusha yogas** (BPHS, Santhanam numbering, Ch. 75 vv. 1-2): Mars (Ruchaka),
  Mercury (Bhadra), Jupiter (Hamsa), Venus (Malavya) or Saturn (Sasa) in its own sign or its
  exaltation sign and in a kendra from the Lagna.
* **Neecha Bhanga Raja yoga** (Phaladeepika 7.26): a planet in its debilitation sign while the
  lord of that sign, or the lord of the planet's exaltation sign, is in the 1st, 4th, 7th or 10th
  counted from the Lagna or from the Moon.  A lord that is the debilitated planet itself is not
  counted, and the Moon is not counted from itself (both are questions for the reviewer).
* **Viparita Raja yoga** (Harsha, Sarala, Vimala; Phaladeepika 6.57): the lord of the 6th (Harsha),
  the 8th (Sarala) or the 12th (Vimala) in the 6th, 8th or 12th house.

Fear-based yogas (Kemadruma, Daridra, Shakata and the like) are not detected (owner, 2026-12-14).
"""

from decimal import Decimal
from enum import StrEnum
from itertools import combinations
from typing import Final, Literal

from pydantic import BaseModel, ConfigDict

from astrologer.astrology.chart import Chart, ChartPlanet, ZodiacSign
from astrologer.astrology.combustion import chart_combustion
from astrologer.astrology.derived_facts import (
    DEBILITATION_SIGNS,
    EXALTATION_SIGNS,
    GRAHA_DRISHTI_HOUSES,
    SIGN_RULERS,
)
from astrologer.astrology.ephemeris import CelestialBody

YOGAS_VERSION: Final = "yogas-v2"

KENDRA_HOUSES: Final = (1, 4, 7, 10)
TRIKONA_HOUSES: Final = (5, 9)  # the edition's Hindi gloss of त्रिकोण (v.24): "९।५"
DHANA_HOUSES: Final = (2, 11)
DHANA_PARTNER_HOUSES: Final = (1, 5, 9)
DUSTHANA_HOUSES: Final = (6, 8, 12)
CLASSICAL: Final[tuple[CelestialBody, ...]] = (
    CelestialBody.SUN,
    CelestialBody.MOON,
    CelestialBody.MARS,
    CelestialBody.MERCURY,
    CelestialBody.JUPITER,
    CelestialBody.VENUS,
    CelestialBody.SATURN,
)


class YogaFamily(StrEnum):
    RAJA = "raja"
    DHANA = "dhana"
    GAJAKESARI = "gajakesari"
    BUDHADITYA = "budhaditya"
    PANCHA_MAHAPURUSHA = "pancha_mahapurusha"
    NEECHA_BHANGA_RAJA = "neecha_bhanga_raja"
    VIPARITA_RAJA = "viparita_raja"


class YogaKind(StrEnum):
    RAJA = "raja"
    DHANA = "dhana"
    GAJAKESARI = "gajakesari"
    BUDHADITYA = "budhaditya"
    RUCHAKA = "ruchaka"
    BHADRA = "bhadra"
    HAMSA = "hamsa"
    MALAVYA = "malavya"
    SASA = "sasa"
    NEECHA_BHANGA_RAJA = "neecha_bhanga_raja"
    HARSHA = "harsha"
    SARALA = "sarala"
    VIMALA = "vimala"


FAMILY_OF: Final[dict[YogaKind, YogaFamily]] = {
    YogaKind.RAJA: YogaFamily.RAJA,
    YogaKind.DHANA: YogaFamily.DHANA,
    YogaKind.GAJAKESARI: YogaFamily.GAJAKESARI,
    YogaKind.BUDHADITYA: YogaFamily.BUDHADITYA,
    YogaKind.RUCHAKA: YogaFamily.PANCHA_MAHAPURUSHA,
    YogaKind.BHADRA: YogaFamily.PANCHA_MAHAPURUSHA,
    YogaKind.HAMSA: YogaFamily.PANCHA_MAHAPURUSHA,
    YogaKind.MALAVYA: YogaFamily.PANCHA_MAHAPURUSHA,
    YogaKind.SASA: YogaFamily.PANCHA_MAHAPURUSHA,
    YogaKind.NEECHA_BHANGA_RAJA: YogaFamily.NEECHA_BHANGA_RAJA,
    YogaKind.HARSHA: YogaFamily.VIPARITA_RAJA,
    YogaKind.SARALA: YogaFamily.VIPARITA_RAJA,
    YogaKind.VIMALA: YogaFamily.VIPARITA_RAJA,
}
MAHAPURUSHA_OF: Final[dict[CelestialBody, YogaKind]] = {
    CelestialBody.MARS: YogaKind.RUCHAKA,
    CelestialBody.MERCURY: YogaKind.BHADRA,
    CelestialBody.JUPITER: YogaKind.HAMSA,
    CelestialBody.VENUS: YogaKind.MALAVYA,
    CelestialBody.SATURN: YogaKind.SASA,
}
VIPARITA_OF: Final[dict[int, YogaKind]] = {
    6: YogaKind.HARSHA,
    8: YogaKind.SARALA,
    12: YogaKind.VIMALA,
}


class Relation(StrEnum):
    """The kinds of relation v.11 names that the yogas here use."""

    CONJUNCTION = "conjunction"  # स्थित्येकत्र: in the same sign
    MUTUAL_ASPECT = "mutual_aspect"  # दृष्टिज: each aspects the other's sign
    EXCHANGE = "exchange"  # स्थानसम्बन्ध: each in a sign the other rules


class YogaPlanet(BaseModel):
    """A planet that takes part in a yoga: where it is and the houses it rules that count."""

    model_config = ConfigDict(frozen=True)

    planet: CelestialBody
    sign: ZodiacSign
    house: int
    rules: tuple[int, ...] = ()


class KendraCount(BaseModel):
    """Neecha Bhanga: a lord in a kendra counted from the Lagna or the Moon."""

    model_config = ConfigDict(frozen=True)

    lord: CelestialBody
    lord_of: Literal["debilitation_sign", "exaltation_sign"]
    sign: ZodiacSign  # the sign the lord rules (the debilitation or the exaltation sign)
    counted_from: Literal["lagna", "moon"]
    count: int


GajakesariClause = Literal["jupiter_kendra_from_moon", "moon_aspected_by_three"]
GAJAKESARI_ASPECTING: Final[tuple[CelestialBody, ...]] = (
    CelestialBody.VENUS,
    CelestialBody.JUPITER,
    CelestialBody.MERCURY,
)
"""The verse's order: सित (Venus), आर्य (Jupiter), इन्दुसुत (Mercury)."""


class MoonAspect(BaseModel):
    """Gajakesari's second clause: a planet that aspects the Moon, not debilitated or combust."""

    model_config = ConfigDict(frozen=True)

    planet: CelestialBody
    moon_counted_from_planet: int  # the Moon's sign counted from the planet's sign
    separation_from_sun: Decimal  # degrees from the Sun in sidereal longitude
    orb: Decimal


class YogaFact(BaseModel):
    """One yoga whose condition is met in the D1, as a calculated fact."""

    model_config = ConfigDict(frozen=True)

    yoga_id: str
    kind: YogaKind
    family: YogaFamily
    planets: tuple[YogaPlanet, ...]
    houses: tuple[int, ...]
    relations: tuple[Relation, ...] = ()
    count_from_moon: int | None = None
    dignities: tuple[Literal["own_sign", "exaltation_sign"], ...] = ()
    kendra_counts: tuple[KendraCount, ...] = ()
    gajakesari_clauses: tuple[GajakesariClause, ...] = ()
    moon_aspects: tuple[MoonAspect, ...] = ()


def house_signs(chart: Chart) -> dict[int, ZodiacSign]:
    return {house.number: house.sign for house in chart.houses}


def ruled_houses(chart: Chart) -> dict[CelestialBody, tuple[int, ...]]:
    """The houses each of the seven planets rules (whole signs from the Lagna)."""
    ruled: dict[CelestialBody, list[int]] = {body: [] for body in CLASSICAL}
    for number, sign in sorted(house_signs(chart).items()):
        ruled[SIGN_RULERS[sign]].append(number)
    return {body: tuple(houses) for body, houses in ruled.items()}


def count_from(start_house: int, house: int) -> int:
    """The house ``house`` counted from ``start_house`` by whole signs, the start being the 1st."""
    return (house - start_house) % 12 + 1


def aspected_houses(planet: ChartPlanet) -> frozenset[int]:
    return frozenset(
        count_from(1, planet.house_number + number - 1)
        for number in GRAHA_DRISHTI_HOUSES[planet.body]
    )


def relations(first: ChartPlanet, second: ChartPlanet) -> tuple[Relation, ...]:
    """The kinds of relation between two different planets, in a fixed order."""
    found: list[Relation] = []
    if first.sign == second.sign:
        found.append(Relation.CONJUNCTION)
    if second.house_number in aspected_houses(first) and first.house_number in aspected_houses(
        second
    ):
        found.append(Relation.MUTUAL_ASPECT)
    if SIGN_RULERS[first.sign] == second.body and SIGN_RULERS[second.sign] == first.body:
        found.append(Relation.EXCHANGE)
    return tuple(found)


def _planets(chart: Chart) -> dict[CelestialBody, ChartPlanet]:
    return {planet.body: planet for planet in chart.planets if planet.body in CLASSICAL}


def _yoga_planet(planet: ChartPlanet, rules: tuple[int, ...] = ()) -> YogaPlanet:
    return YogaPlanet(planet=planet.body, sign=planet.sign, house=planet.house_number, rules=rules)


def _houses(*groups: tuple[int, ...]) -> tuple[int, ...]:
    return tuple(sorted({house for group in groups for house in group}))


def _lord_pairs(
    chart: Chart,
    kind: Literal[YogaKind.RAJA, YogaKind.DHANA],
    first_houses: tuple[int, ...],
    second_houses: tuple[int, ...],
) -> list[YogaFact]:
    planets = _planets(chart)
    ruled = ruled_houses(chart)
    wanted = set(first_houses) | set(second_houses)
    found: list[YogaFact] = []
    for one, two in combinations(CLASSICAL, 2):
        if one not in planets or two not in planets:
            continue
        a, b = set(ruled[one]), set(ruled[two])
        if not (
            (a & set(first_houses) and b & set(second_houses))
            or (a & set(second_houses) and b & set(first_houses))
        ):
            continue
        related = relations(planets[one], planets[two])
        if not related:
            continue
        roles = (
            tuple(sorted(a & wanted)),
            tuple(sorted(b & wanted)),
        )
        members = (
            _yoga_planet(planets[one], roles[0]),
            _yoga_planet(planets[two], roles[1]),
        )
        found.append(
            YogaFact(
                yoga_id=f"{kind.value}:{one.value}+{two.value}",
                kind=kind,
                family=FAMILY_OF[kind],
                planets=members,
                houses=_houses(
                    roles[0], roles[1], (planets[one].house_number, planets[two].house_number)
                ),
                relations=related,
            )
        )
    return found


def raja_yogas(chart: Chart) -> list[YogaFact]:
    return _lord_pairs(chart, YogaKind.RAJA, KENDRA_HOUSES, TRIKONA_HOUSES)


def dhana_yogas(chart: Chart) -> list[YogaFact]:
    return _lord_pairs(chart, YogaKind.DHANA, DHANA_HOUSES, DHANA_PARTNER_HOUSES)


def _moon_aspected_by_three(
    chart: Chart, planets: dict[CelestialBody, ChartPlanet], moon: ChartPlanet
) -> tuple[MoonAspect, ...] | None:
    """The second clause: Venus, Jupiter and Mercury each aspect the Moon, and none of them is in
    its debilitation sign or combust; None when any part fails."""
    combustion = chart_combustion(chart).by_body()
    aspects: list[MoonAspect] = []
    for body in GAJAKESARI_ASPECTING:
        planet = planets.get(body)
        if (
            planet is None
            or moon.house_number not in aspected_houses(planet)
            or planet.sign == DEBILITATION_SIGNS[body]
            or combustion[body].combust
        ):
            return None
        aspects.append(
            MoonAspect(
                planet=body,
                moon_counted_from_planet=count_from(planet.house_number, moon.house_number),
                separation_from_sun=combustion[body].separation,
                orb=combustion[body].orb,
            )
        )
    return tuple(aspects)


def gajakesari_yoga(chart: Chart) -> list[YogaFact]:
    planets = _planets(chart)
    moon, jupiter = planets.get(CelestialBody.MOON), planets.get(CelestialBody.JUPITER)
    if moon is None or jupiter is None:
        return []
    count = count_from(moon.house_number, jupiter.house_number)
    clauses: list[GajakesariClause] = []
    if count in KENDRA_HOUSES:
        clauses.append("jupiter_kendra_from_moon")
    aspects = _moon_aspected_by_three(chart, planets, moon)
    if aspects is not None:
        clauses.append("moon_aspected_by_three")
    if not clauses:
        return []
    members = [_yoga_planet(jupiter), _yoga_planet(moon)]
    if aspects is not None:
        members += [
            _yoga_planet(planets[body]) for body in (CelestialBody.VENUS, CelestialBody.MERCURY)
        ]
    return [
        YogaFact(
            yoga_id="gajakesari:jupiter+moon",
            kind=YogaKind.GAJAKESARI,
            family=YogaFamily.GAJAKESARI,
            planets=tuple(members),
            houses=_houses(tuple(member.house for member in members)),
            count_from_moon=count,
            gajakesari_clauses=tuple(clauses),
            moon_aspects=aspects or (),
        )
    ]


def budhaditya_yoga(chart: Chart) -> list[YogaFact]:
    planets = _planets(chart)
    sun, mercury = planets.get(CelestialBody.SUN), planets.get(CelestialBody.MERCURY)
    if sun is None or mercury is None or sun.sign != mercury.sign:
        return []
    return [
        YogaFact(
            yoga_id="budhaditya:sun+mercury",
            kind=YogaKind.BUDHADITYA,
            family=YogaFamily.BUDHADITYA,
            planets=(_yoga_planet(sun), _yoga_planet(mercury)),
            houses=(sun.house_number,),
            relations=(Relation.CONJUNCTION,),
        )
    ]


def own_signs(body: CelestialBody) -> tuple[ZodiacSign, ...]:
    return tuple(sign for sign, ruler in SIGN_RULERS.items() if ruler == body)


def pancha_mahapurusha_yogas(chart: Chart) -> list[YogaFact]:
    planets = _planets(chart)
    found: list[YogaFact] = []
    for body, kind in MAHAPURUSHA_OF.items():
        planet = planets.get(body)
        if planet is None or planet.house_number not in KENDRA_HOUSES:
            continue
        dignities: list[Literal["own_sign", "exaltation_sign"]] = []
        if planet.sign in own_signs(body):
            dignities.append("own_sign")
        if planet.sign == EXALTATION_SIGNS[body]:
            dignities.append("exaltation_sign")
        if not dignities:
            continue
        found.append(
            YogaFact(
                yoga_id=f"{kind.value}:{body.value}",
                kind=kind,
                family=YogaFamily.PANCHA_MAHAPURUSHA,
                planets=(_yoga_planet(planet),),
                houses=(planet.house_number,),
                dignities=tuple(dignities),
            )
        )
    return found


def neecha_bhanga_raja_yogas(chart: Chart) -> list[YogaFact]:
    planets = _planets(chart)
    moon = planets.get(CelestialBody.MOON)
    found: list[YogaFact] = []
    for body in CLASSICAL:
        planet = planets.get(body)
        if planet is None or planet.sign != DEBILITATION_SIGNS[body]:
            continue
        counts: list[KendraCount] = []
        lords: tuple[tuple[Literal["debilitation_sign", "exaltation_sign"], ZodiacSign], ...] = (
            ("debilitation_sign", planet.sign),
            ("exaltation_sign", EXALTATION_SIGNS[body]),
        )
        for role, sign in lords:
            lord = SIGN_RULERS[sign]
            if lord == body or lord not in planets:
                continue  # the debilitated planet itself is not counted
            where = planets[lord].house_number
            starts: list[tuple[Literal["lagna", "moon"], int]] = [("lagna", 1)]
            if moon is not None and lord != CelestialBody.MOON:
                starts.append(("moon", moon.house_number))  # the Moon is not counted from itself
            for counted_from, start in starts:
                count = count_from(start, where)
                if count in KENDRA_HOUSES:
                    counts.append(
                        KendraCount(
                            lord=lord,
                            lord_of=role,
                            sign=sign,
                            counted_from=counted_from,
                            count=count,
                        )
                    )
        if not counts:
            continue
        members = [_yoga_planet(planet)]
        for lord in dict.fromkeys(count.lord for count in counts):
            members.append(_yoga_planet(planets[lord]))
        found.append(
            YogaFact(
                yoga_id=f"neecha_bhanga_raja:{body.value}",
                kind=YogaKind.NEECHA_BHANGA_RAJA,
                family=YogaFamily.NEECHA_BHANGA_RAJA,
                planets=tuple(members),
                houses=_houses(tuple(member.house for member in members)),
                kendra_counts=tuple(counts),
            )
        )
    return found


def viparita_raja_yogas(chart: Chart) -> list[YogaFact]:
    planets = _planets(chart)
    signs = house_signs(chart)
    found: list[YogaFact] = []
    for house, kind in VIPARITA_OF.items():
        lord = planets.get(SIGN_RULERS[signs[house]])
        if lord is None or lord.house_number not in DUSTHANA_HOUSES:
            continue
        found.append(
            YogaFact(
                yoga_id=f"{kind.value}:{lord.body.value}",
                kind=kind,
                family=YogaFamily.VIPARITA_RAJA,
                planets=(_yoga_planet(lord, (house,)),),
                houses=_houses((house, lord.house_number)),
            )
        )
    return found


def detect_yogas(chart: Chart) -> tuple[YogaFact, ...]:
    """Every yoga of this module whose condition is met in ``chart``, in a fixed order (by kind,
    then by the planets' order Sun to Saturn).  The order is not a ranking."""
    return (
        *raja_yogas(chart),
        *dhana_yogas(chart),
        *gajakesari_yoga(chart),
        *budhaditya_yoga(chart),
        *pancha_mahapurusha_yogas(chart),
        *neecha_bhanga_raja_yogas(chart),
        *viparita_raja_yogas(chart),
    )
