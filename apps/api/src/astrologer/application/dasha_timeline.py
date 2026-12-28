"""NEXT-V150: the full Vimshottari timeline of the chart page's Dasha section and of the PDF.

The nine Mahadashas from the one running at birth, each with its nine Antardashas, and where the
chosen instant falls among them.  Calculated facts only: the periods are the Dasha engine's own
(``VimshottariDashaEngine.cycle``), and "completed", "current" and "upcoming" compare the instant
with each half-open period.  The response holds no prose; the web and the PDF word it.
"""

from datetime import UTC, datetime
from typing import Final, Literal

from pydantic import BaseModel, ConfigDict

from astrologer.astrology.chart import Chart
from astrologer.astrology.dasha import DashaLord, VimshottariDashaEngine

DASHA_TIMELINE_VERSION: Final = "dasha-timeline-v1"
PeriodStatus = Literal["completed", "current", "upcoming"]


class TimelineInstantError(ValueError):
    """The chosen instant is before the birth."""


class TimelinePeriod(BaseModel):
    """One half-open period ``[start, end)`` and its place relative to the instant and the birth."""

    model_config = ConfigDict(frozen=True, extra="forbid")

    lord: DashaLord
    start: datetime
    end: datetime
    status: PeriodStatus
    # The period was already running at the birth: ``start`` is before it.
    running_at_birth: bool = False


class TimelineAntardasha(TimelinePeriod):
    """An Antardasha; ``before_birth``: it had ended by the birth (first Mahadasha only)."""

    before_birth: bool = False


class TimelineMahadasha(TimelinePeriod):
    antardashas: tuple[TimelineAntardasha, ...]


class DashaTimelineResponse(BaseModel):
    """What the Dasha section shows (``POST /api/v1/dasha/timeline``)."""

    model_config = ConfigDict(frozen=True, extra="forbid")

    response_version: Literal["dasha-timeline-v1"] = DASHA_TIMELINE_VERSION
    calculation_version: Literal["vimshottari-v1"] = "vimshottari-v1"
    birth_instant: datetime
    as_of: datetime
    timezone: str
    # False when the instant is after the ninth Mahadasha (more than a full cycle).
    as_of_in_cycle: bool
    mahadashas: tuple[TimelineMahadasha, ...]


def _status(start: datetime, end: datetime, instant: datetime) -> PeriodStatus:
    if end <= instant:
        return "completed"
    return "current" if start <= instant else "upcoming"


def build_dasha_timeline(
    chart: Chart, engine: VimshottariDashaEngine, as_of: datetime
) -> DashaTimelineResponse:
    """The nine Mahadashas of ``chart`` as they stand at ``as_of``."""
    if as_of.tzinfo is None or as_of.utcoffset() is None:
        raise TimelineInstantError("as_of must be timezone-aware")
    instant = as_of.astimezone(UTC)
    birth = chart.birth_input.utc_datetime
    if instant < birth:
        raise TimelineInstantError("as_of must not be before the birth instant")
    mahadashas = tuple(
        TimelineMahadasha(
            lord=major.lord,
            start=major.start,
            end=major.end,
            status=_status(major.start, major.end, instant),
            running_at_birth=major.start < birth < major.end,
            antardashas=tuple(
                TimelineAntardasha(
                    lord=minor.lord,
                    start=minor.start,
                    end=minor.end,
                    status=_status(minor.start, minor.end, instant),
                    running_at_birth=minor.start < birth < minor.end,
                    before_birth=minor.end <= birth,
                )
                for minor in major.antardashas
            ),
        )
        for major in engine.cycle(chart)
    )
    return DashaTimelineResponse(
        birth_instant=birth,
        as_of=instant,
        timezone=chart.birth_input.timezone,
        as_of_in_cycle=instant < mahadashas[-1].end,
        mahadashas=mahadashas,
    )
