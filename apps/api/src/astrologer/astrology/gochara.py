"""NEXT-TRANSITS-01: transits (gochara) of the nine grahas, calculation only (``gochara-v1``).

For one instant: each planet's sidereal (Lahiri) sign, its degree, nakshatra and motion; the
house that sign is counted from the reader's natal Lagna and from the natal Moon's sign (whole
signs, the starting sign being the 1st); and the instants it entered that sign and leaves it,
found from the ephemeris to the second.  No interpretation lives here.

**Finding the sign changes.**  From the instant, the engine steps forward (for the exit) and
backward (for the entry) in time.  Each step is short enough that the planet cannot reach either
edge of its sign within it: the distance to the nearer edge divided by the planet's greatest
speed (:data:`MAX_SPEED_DEGREES_PER_DAY`, about 20% above the greatest speed found every 37 hours
from 1900 to 2100), and never shorter than an hour.  When a step lands in another sign the change
lies inside it, and halving the interval finds the first whole UTC second in the new sign.  A
retrograde planet can leave a sign backward, into the sign it came from; the entry and exit
record which sign is on the other side.  The existing ``transit-v1`` engine (Jupiter, Saturn,
Rahu, Ketu, hourly scans; used by the context snapshot) is unchanged.
"""

from collections.abc import Callable
from datetime import UTC, datetime, timedelta
from decimal import Decimal
from typing import Final, Literal

from pydantic import BaseModel, ConfigDict

from astrologer.astrology.chart import (
    Chart,
    Nakshatra,
    ZodiacSign,
    degree_in_sign,
    nakshatra_for_longitude,
    sign_for_longitude,
)
from astrologer.astrology.ephemeris import (
    CelestialBody,
    EphemerisConfiguration,
    EphemerisProvider,
    EphemerisRequest,
    ProviderMetadata,
)

GOCHARA_VERSION: Final = "gochara-v1"
GOCHARA_BODIES: Final[tuple[CelestialBody, ...]] = (
    CelestialBody.SATURN,
    CelestialBody.JUPITER,
    CelestialBody.SUN,
    CelestialBody.MOON,
    CelestialBody.MARS,
    CelestialBody.MERCURY,
    CelestialBody.VENUS,
    CelestialBody.RAHU,
    CelestialBody.KETU,
)
"""Saturn and Jupiter first (highlighted); then the Sun to Venus, then the nodes."""
HIGHLIGHTED: Final[tuple[CelestialBody, ...]] = (CelestialBody.SATURN, CelestialBody.JUPITER)
MAX_SPEED_DEGREES_PER_DAY: Final[dict[CelestialBody, float]] = {
    CelestialBody.SUN: 1.25,
    CelestialBody.MOON: 16.5,
    CelestialBody.MARS: 1.0,
    CelestialBody.MERCURY: 2.7,
    CelestialBody.JUPITER: 0.3,
    CelestialBody.VENUS: 1.5,
    CelestialBody.SATURN: 0.16,
    CelestialBody.RAHU: 0.32,
    CelestialBody.KETU: 0.32,
}
MIN_STEP: Final = timedelta(hours=1)
SEARCH_LIMIT: Final = timedelta(days=5 * 366)
EARLIEST: Final = datetime(1900, 1, 1, tzinfo=UTC)
LATEST: Final = datetime(2101, 1, 1, tzinfo=UTC)
_SECOND: Final = timedelta(seconds=1)
_SIGNS: Final = tuple(ZodiacSign)
_SIGN_SIZE: Final = Decimal("30")


class GocharaMethodology(BaseModel):
    model_config = ConfigDict(frozen=True)

    version: Literal["gochara-v1"] = GOCHARA_VERSION
    zodiac: Literal["sidereal"] = "sidereal"
    ayanamsa: Literal["lahiri"] = "lahiri"
    lunar_nodes: Literal["true"] = "true"
    houses: Literal["whole_signs_from_the_natal_lagna_and_the_natal_moon_sign"] = (
        "whole_signs_from_the_natal_lagna_and_the_natal_moon_sign"
    )
    sign_change_resolution: Literal["first_whole_utc_second_in_the_new_sign"] = (
        "first_whole_utc_second_in_the_new_sign"
    )
    search: Literal["steps_bounded_by_the_greatest_speed_then_halving"] = (
        "steps_bounded_by_the_greatest_speed_then_halving"
    )


class SignChange(BaseModel):
    """A planet crossing from one sign into the next or, moving backward, into the one before."""

    model_config = ConfigDict(frozen=True)

    instant: datetime  # the first whole UTC second in ``to_sign``
    from_sign: ZodiacSign
    to_sign: ZodiacSign
    backward: bool  # into the sign before (retrograde motion, or Rahu and Ketu's usual motion)


class GocharaPlanet(BaseModel):
    """One planet's transit at the instant, as calculated facts."""

    model_config = ConfigDict(frozen=True)

    body: CelestialBody
    longitude: Decimal
    sign: ZodiacSign
    degree_in_sign: Decimal
    nakshatra: Nakshatra
    pada: int
    retrograde: bool
    house_from_lagna: int
    house_from_moon: int
    entered: SignChange
    leaves: SignChange


class GocharaSnapshot(BaseModel):
    """Every planet's transit at one instant, counted from one natal chart."""

    model_config = ConfigDict(frozen=True)

    instant: datetime
    natal_lagna_sign: ZodiacSign
    natal_moon_sign: ZodiacSign
    planets: tuple[GocharaPlanet, ...]
    methodology: GocharaMethodology = GocharaMethodology()
    provider: ProviderMetadata

    def by_body(self) -> dict[CelestialBody, GocharaPlanet]:
        return {planet.body: planet for planet in self.planets}


class GocharaRangeError(ValueError):
    """The instant is outside the supported years, or a sign change was not found in time."""


def sign_index(sign: ZodiacSign) -> int:
    return _SIGNS.index(sign)


def count_signs(start: ZodiacSign, sign: ZodiacSign) -> int:
    """``sign`` counted from ``start`` by whole signs, ``start`` being the 1st."""
    return (sign_index(sign) - sign_index(start)) % 12 + 1


def _next_sign(sign: ZodiacSign) -> ZodiacSign:
    return _SIGNS[(sign_index(sign) + 1) % 12]


class GocharaEngine:
    """Calculate gochara-v1 facts through any :class:`EphemerisProvider`."""

    def __init__(
        self,
        provider: EphemerisProvider,
        configuration: EphemerisConfiguration | None = None,
    ) -> None:
        self._provider = provider
        self._configuration = configuration or EphemerisConfiguration()

    def longitude(self, body: CelestialBody, instant: datetime) -> tuple[Decimal, Decimal]:
        """The body's sidereal longitude and speed (degrees per day) at a UTC instant."""
        result = self._provider.calculate(
            EphemerisRequest(
                calculation_instant=instant,
                configuration=self._configuration,
                requested_bodies=(body,),
            )
        )
        position = next(item for item in result.positions if item.body is body)
        speed = position.motion_speed if position.motion_speed is not None else Decimal("0")
        return position.longitude, speed

    def snapshot(self, chart: Chart, instant: datetime) -> GocharaSnapshot:
        """Every planet's transit at ``instant``, counted from ``chart``'s Lagna and Moon."""
        if instant.tzinfo is None or instant.utcoffset() is None:
            raise ValueError("instant must be timezone-aware")
        moment = instant.astimezone(UTC)
        if not EARLIEST <= moment < LATEST:
            raise GocharaRangeError("transits are calculated for 1900 to 2100 only")
        natal_moon = next(p for p in chart.planets if p.body is CelestialBody.MOON)
        lagna = chart.ascendant.sign
        planets: list[GocharaPlanet] = []
        provider: ProviderMetadata | None = None
        for body in GOCHARA_BODIES:
            result = self._provider.calculate(
                EphemerisRequest(
                    calculation_instant=moment,
                    configuration=self._configuration,
                    requested_bodies=(body,),
                )
            )
            provider = provider or result.provenance.provider
            position = next(item for item in result.positions if item.body is body)
            sign = sign_for_longitude(position.longitude)
            nakshatra = nakshatra_for_longitude(position.longitude)
            planets.append(
                GocharaPlanet(
                    body=body,
                    longitude=position.longitude,
                    sign=sign,
                    degree_in_sign=degree_in_sign(position.longitude),
                    nakshatra=nakshatra.nakshatra,
                    pada=nakshatra.pada,
                    retrograde=position.motion_speed is not None and position.motion_speed < 0,
                    house_from_lagna=count_signs(lagna, sign),
                    house_from_moon=count_signs(natal_moon.sign, sign),
                    entered=self.sign_change(body, moment, backward_in_time=True),
                    leaves=self.sign_change(body, moment, backward_in_time=False),
                )
            )
        assert provider is not None
        return GocharaSnapshot(
            instant=moment,
            natal_lagna_sign=lagna,
            natal_moon_sign=natal_moon.sign,
            planets=tuple(planets),
            provider=provider,
        )

    def sign_change(
        self, body: CelestialBody, instant: datetime, *, backward_in_time: bool
    ) -> SignChange:
        """The last change into the sign ``body`` is in at ``instant`` (backward in time), or
        the next change out of it (forward)."""
        moment = instant.astimezone(UTC)
        longitude, _ = self.longitude(body, moment)
        sign = sign_for_longitude(longitude)
        direction = -1 if backward_in_time else 1
        limit = SEARCH_LIMIT
        max_speed = MAX_SPEED_DEGREES_PER_DAY[body]
        current, current_longitude = moment, longitude
        travelled = timedelta(0)
        while True:
            inside = float(current_longitude % _SIGN_SIZE)
            room = min(inside, 30.0 - inside)
            step = max(MIN_STEP, timedelta(days=0.9 * room / max_speed))
            following = current + direction * step
            travelled += step
            if travelled > limit:
                raise GocharaRangeError(f"no sign change of {body.value} found within the limit")
            following_longitude, _ = self.longitude(body, following)
            if sign_for_longitude(following_longitude) != sign:
                earlier, later = (following, current) if backward_in_time else (current, following)
                return self._refine(body, earlier, later)
            current, current_longitude = following, following_longitude

    def _refine(self, body: CelestialBody, earlier: datetime, later: datetime) -> SignChange:
        """The first whole second after ``earlier`` in ``later``'s sign."""

        def sign_at(moment: datetime) -> ZodiacSign:
            return sign_for_longitude(self.longitude(body, moment)[0])

        before = sign_at(earlier)
        low, high = earlier, later
        while high - low > _SECOND:
            middle = low + (high - low) / 2
            if sign_at(middle) == before:
                low = middle
            else:
                high = middle
        # The first whole second after ``low`` (still the old sign) that is in the new sign:
        # the change lies in (low, high], and high - low is at most a second.
        candidate = _ceil_to_second(low)
        if candidate == low:
            candidate += _SECOND
        target = sign_at(candidate)
        while target == before:
            candidate += _SECOND
            target = sign_at(candidate)
        return SignChange(
            instant=candidate,
            from_sign=before,
            to_sign=target,
            backward=_next_sign(target) == before,
        )


def _ceil_to_second(value: datetime) -> datetime:
    if value.microsecond == 0:
        return value
    return value.replace(microsecond=0) + _SECOND


def sign_changes_between(
    engine: GocharaEngine,
    body: CelestialBody,
    start: datetime,
    end: datetime,
    on_change: Callable[[SignChange], None] | None = None,
) -> tuple[SignChange, ...]:
    """Every sign change of ``body`` in ``(start, end]`` (for the cross-check)."""
    changes: list[SignChange] = []
    moment = start.astimezone(UTC)
    while True:
        change = engine.sign_change(body, moment, backward_in_time=False)
        if change.instant > end:
            return tuple(changes)
        changes.append(change)
        if on_change is not None:
            on_change(change)
        moment = change.instant
