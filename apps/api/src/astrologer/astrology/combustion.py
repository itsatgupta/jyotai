"""NEXT-TRANSITS-01: combustion (asta), a calculated fact about the D1 (``combustion-v1``).

A planet is **combust** when it is closer to the Sun than its orb.  The orbs are the degrees at
which the Surya Siddhanta says each planet sets (becomes invisible) near the Sun, the numbers
Jyotish practice uses as combustion orbs (Ebenezer Burgess's translation, 1860; the quotes and
links are in :data:`COMBUSTION_SOURCES`):

* Jupiter 11, Saturn 15, Mars 17 (9.6);
* Venus 10, or 8 when it sets in the west and rises in the east (9.7), which it does when
  retrograde (9.2: "so likewise Venus and Mercury, when retrograding");
* Mercury 14, or 12 when retrograde (9.8: "twelve or fourteen degrees ... according as he is
  retrograding or rapidly advancing");
* the Moon 12 (10.1).

**How JyotAI measures it.**  The text's degrees are "degrees of time" (oblique ascension, 9.9);
JyotAI measures the distance from the Sun in sidereal longitude (the shorter way round the
zodiac, 0 to 180 degrees), and a planet is combust when that distance is **less than** its orb
(9.9: "at less distances they become invisible").  A retrograde Mercury or Venus uses its smaller
orb.  The Sun is never combust; Rahu and Ketu are points, not bodies, and are never combust.
Both choices (longitude for time-degrees; the smaller orbs for retrograde motion) are put to the
expert reviewer in ``docs/review/transit-review-pack.md``.

The fact is used where a yoga's cited condition names it (Gajakesari yoga's second clause,
``astrology.yogas``) and shown on the planet cards; it is never a verdict on the planet.
"""

from decimal import Decimal
from typing import Final, Literal

from pydantic import BaseModel, ConfigDict

from astrologer.astrology.chart import Chart
from astrologer.astrology.ephemeris import CelestialBody

COMBUSTION_VERSION: Final = "combustion-v1"

COMBUSTION_ORBS: Final[dict[CelestialBody, Decimal]] = {
    CelestialBody.MOON: Decimal("12"),
    CelestialBody.MARS: Decimal("17"),
    CelestialBody.MERCURY: Decimal("14"),
    CelestialBody.JUPITER: Decimal("11"),
    CelestialBody.VENUS: Decimal("10"),
    CelestialBody.SATURN: Decimal("15"),
}
"""The orb of each planet that can be combust, in degrees (direct motion)."""
RETROGRADE_ORBS: Final[dict[CelestialBody, Decimal]] = {
    CelestialBody.MERCURY: Decimal("12"),
    CelestialBody.VENUS: Decimal("8"),
}
"""The smaller orbs of Mercury and Venus when retrograde."""
COMBUSTION_BODIES: Final[tuple[CelestialBody, ...]] = tuple(COMBUSTION_ORBS)


class CombustionMethodology(BaseModel):
    model_config = ConfigDict(frozen=True)

    version: Literal["combustion-v1"] = COMBUSTION_VERSION
    measure: Literal["sidereal_longitude_separation_from_the_sun"] = (
        "sidereal_longitude_separation_from_the_sun"
    )
    comparison: Literal["separation_less_than_orb"] = "separation_less_than_orb"
    retrograde_orbs: Literal["mercury_12_venus_8"] = "mercury_12_venus_8"
    source: Literal["surya_siddhanta_9.6-9.8_10.1_burgess_1860"] = (
        "surya_siddhanta_9.6-9.8_10.1_burgess_1860"
    )


class CombustionFact(BaseModel):
    """Whether one planet is combust, with the numbers that decide it."""

    model_config = ConfigDict(frozen=True)

    body: CelestialBody
    separation: Decimal  # degrees from the Sun in sidereal longitude, 0 to 180
    orb: Decimal
    retrograde_orb: bool  # the smaller orb of a retrograde Mercury or Venus was used
    combust: bool


class CombustionBundle(BaseModel):
    """The combustion facts of one D1 chart (the Moon, Mars, Mercury, Jupiter, Venus, Saturn)."""

    model_config = ConfigDict(frozen=True)

    methodology: CombustionMethodology = CombustionMethodology()
    facts: tuple[CombustionFact, ...]

    def by_body(self) -> dict[CelestialBody, CombustionFact]:
        return {fact.body: fact for fact in self.facts}


def separation_from_sun(longitude: Decimal, sun_longitude: Decimal) -> Decimal:
    """The shorter distance between two longitudes, 0 to 180 degrees."""
    difference = abs(longitude - sun_longitude) % Decimal("360")
    return Decimal("360") - difference if difference > Decimal("180") else difference


def combustion_fact(
    body: CelestialBody, longitude: Decimal, sun_longitude: Decimal, *, retrograde: bool
) -> CombustionFact:
    """Whether ``body`` at ``longitude`` is combust with the Sun at ``sun_longitude``."""
    if body not in COMBUSTION_ORBS:
        raise ValueError(f"{body.value} has no combustion orb")
    smaller = retrograde and body in RETROGRADE_ORBS
    orb = RETROGRADE_ORBS[body] if smaller else COMBUSTION_ORBS[body]
    separation = separation_from_sun(longitude, sun_longitude)
    return CombustionFact(
        body=body,
        separation=separation,
        orb=orb,
        retrograde_orb=smaller,
        combust=separation < orb,
    )


def chart_combustion(chart: Chart) -> CombustionBundle:
    """The combustion facts of ``chart``'s planets, in the order Moon to Saturn."""
    planets = {planet.body: planet for planet in chart.planets}
    sun = planets[CelestialBody.SUN]
    return CombustionBundle(
        facts=tuple(
            combustion_fact(
                body,
                planets[body].longitude,
                sun.longitude,
                retrograde=planets[body].retrograde is True,
            )
            for body in COMBUSTION_BODIES
            if body in planets
        )
    )


COMBUSTION_SOURCE_WORK: Final = (
    "Surya Siddhanta, Ebenezer Burgess's translation (1860), as reproduced on swaveda.com"
)
COMBUSTION_SOURCE_URLS: Final = (
    "https://www.swaveda.com/texts/surya-siddhanta/9/",
    "https://www.swaveda.com/texts/surya-siddhanta/10/",
)
COMBUSTION_SOURCES: Final[tuple[tuple[str, str], ...]] = (
    (
        "9.6",
        "The degrees of setting ( astdngds ) are, for Jupiter eleven; for Saturn, fifteen ; for "
        "Mars, moreover, they are seventeen",
    ),
    (
        "9.7",
        "the setting in the west and the rising in the east take place, by reason of her "
        "greatness, at eight degrees ... the setting in the east and the rising in the west "
        "occur, owing to her inferior size, at ten degrees",
    ),
    (
        "9.8",
        "Mercury makes his setting and rising at a distance from the sun of twelve or fourteen "
        "degrees ... according as he is retrograding or rapidly advancing",
    ),
    ("9.2", "so likewise Venus and Mercury, when retrograding."),
    (
        "9.9",
        "At distances, in degrees of time (kdlabhdgds), greater than these, the planets become "
        "visible to men ... at less distances they become invisible",
    ),
    (
        "10.1",
        "At twelve degrees 1 distance from the sun she becomes visible in the west, or invisible "
        "in the east.",
    ),
)
"""Short quotes as printed on the pages (transliteration and OCR marks kept), read 2026-12-20."""
COMBUSTION_CITE: Final = "Surya Siddhanta 9.6-9.8 and 10.1 (Burgess, 1860)"
