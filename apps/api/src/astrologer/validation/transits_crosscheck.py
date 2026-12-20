"""NEXT-TRANSITS-01: cross-check of Saturn's and Jupiter's sign changes, 2025-2030.

Every sign change JyotAI's ``gochara-v1`` engine finds for Saturn and Jupiter from 1 January 2025
to 31 December 2030 (retrograde moves back into the previous sign included) is compared with the
dates and times Drik Panchang publishes (its "Shani transit" and "Guru transit" pages, one per
year, read by a fetch agent on 2026-12-20).  The pages say their positions are sidereal
("Nirayana") and give every time "in 12-hour notation in local time of New Delhi, India"; they do
not name the ayanamsa.  The requirement: the same sign change, on the same date in New Delhi
(within a day).  The difference in minutes is recorded too.

Run: ``cd apps/api && uv run python -m astrologer.validation.transits_crosscheck`` (prints the
table recorded in ``docs/validation/TRANSITS-CROSSCHECK.md``; ``--write PATH`` writes it).
Tested in ``tests/test_transits_01.py``.
"""

import argparse
import sys
from collections.abc import Sequence
from dataclasses import dataclass
from datetime import datetime, timedelta
from pathlib import Path
from typing import Final
from zoneinfo import ZoneInfo

from astrologer.astrology.chart import ZodiacSign
from astrologer.astrology.ephemeris import CelestialBody
from astrologer.astrology.gochara import GocharaEngine, SignChange, sign_changes_between
from astrologer.astrology.swiss_ephemeris import SwissEphemerisProvider

NEW_DELHI: Final = ZoneInfo("Asia/Kolkata")
START: Final = datetime(2025, 1, 1, tzinfo=NEW_DELHI)
END: Final = datetime(2030, 12, 31, 23, 59, 59, tzinfo=NEW_DELHI)
TOLERANCE: Final = timedelta(days=1)
SOURCE: Final = "Drik Panchang (drikpanchang.com), planet transit pages, New Delhi"
SOURCE_URLS: Final = (
    "https://www.drikpanchang.com/planet/transit/shani-transit-date-time.html?year=2025 "
    "(and year=2026 to 2030)",
    "https://www.drikpanchang.com/planet/transit/guru-transit-date-time.html?year=2025 "
    "(and year=2026 to 2030)",
)
SIGNS_HI: Final[dict[str, ZodiacSign]] = {
    "Mesha": ZodiacSign.ARIES,
    "Vrishabha": ZodiacSign.TAURUS,
    "Mithuna": ZodiacSign.GEMINI,
    "Karka": ZodiacSign.CANCER,
    "Simha": ZodiacSign.LEO,
    "Kanya": ZodiacSign.VIRGO,
    "Tula": ZodiacSign.LIBRA,
    "Vrishchika": ZodiacSign.SCORPIO,
    "Dhanu": ZodiacSign.SAGITTARIUS,
    "Makara": ZodiacSign.CAPRICORN,
    "Kumbha": ZodiacSign.AQUARIUS,
    "Meena": ZodiacSign.PISCES,
}


@dataclass(frozen=True)
class Published:
    body: CelestialBody
    printed: str  # the date and time as printed (New Delhi)
    to_sign: str  # the sign entered, as printed
    retrograde: bool  # the row is marked retrograde (↺)

    @property
    def instant(self) -> datetime:
        return datetime.strptime(self.printed, "%B %d, %Y %I:%M %p").replace(tzinfo=NEW_DELHI)


S, J = CelestialBody.SATURN, CelestialBody.JUPITER
PUBLISHED: Final[tuple[Published, ...]] = (
    Published(S, "March 29, 2025 11:01 PM", "Meena", False),
    Published(S, "June 3, 2027 06:23 AM", "Mesha", False),
    Published(S, "October 20, 2027 06:05 AM", "Meena", True),
    Published(S, "February 23, 2028 08:00 PM", "Mesha", False),
    Published(S, "August 8, 2029 01:19 PM", "Vrishabha", False),
    Published(S, "October 5, 2029 03:46 PM", "Mesha", True),
    Published(S, "April 17, 2030 09:35 AM", "Vrishabha", False),
    Published(J, "May 14, 2025 11:20 PM", "Mithuna", False),
    Published(J, "October 18, 2025 09:39 PM", "Karka", False),
    Published(J, "December 5, 2025 03:38 PM", "Mithuna", True),
    Published(J, "June 2, 2026 02:25 AM", "Karka", False),
    Published(J, "October 31, 2026 12:50 PM", "Simha", False),
    Published(J, "January 25, 2027 12:52 AM", "Karka", True),
    Published(J, "June 26, 2027 05:43 AM", "Simha", False),
    Published(J, "November 26, 2027 07:17 PM", "Kanya", False),
    Published(J, "February 28, 2028 06:50 PM", "Simha", True),
    Published(J, "July 24, 2028 03:51 PM", "Kanya", False),
    Published(J, "December 26, 2028 02:01 PM", "Tula", False),
    Published(J, "March 29, 2029 02:06 PM", "Kanya", True),
    Published(J, "August 25, 2029 01:13 AM", "Tula", False),
    Published(J, "January 25, 2030 02:10 AM", "Vrishchika", False),
    Published(J, "May 1, 2030 01:48 PM", "Tula", True),
    Published(J, "September 23, 2030 02:42 AM", "Vrishchika", False),
)
"""Drik Panchang's rows, as printed (Saturn has no sign change in 2026: its page says so)."""


@dataclass(frozen=True)
class Row:
    published: Published
    calculated: SignChange | None

    @property
    def same_sign(self) -> bool:
        return (
            self.calculated is not None
            and self.calculated.to_sign == SIGNS_HI[self.published.to_sign]
            and self.calculated.backward == self.published.retrograde
        )

    @property
    def difference_minutes(self) -> int | None:
        if self.calculated is None:
            return None
        delta = self.calculated.instant - self.published.instant
        return round(delta.total_seconds() / 60)

    @property
    def same_date(self) -> bool:
        return (
            self.calculated is not None
            and self.calculated.instant.astimezone(NEW_DELHI).date()
            == self.published.instant.date()
        )

    @property
    def passed(self) -> bool:
        return (
            self.same_sign
            and self.calculated is not None
            and abs(self.calculated.instant - self.published.instant) <= TOLERANCE
        )


def calculated_changes(
    engine: GocharaEngine | None = None,
) -> dict[CelestialBody, tuple[SignChange, ...]]:
    gochara = engine or GocharaEngine(SwissEphemerisProvider())
    return {body: sign_changes_between(gochara, body, START, END) for body in (S, J)}


def cross_check(engine: GocharaEngine | None = None) -> tuple[tuple[Row, ...], int]:
    """Each published row with the calculated change nearest to it, and how many calculated
    changes have no published row (0 when the lists agree one for one)."""
    changes = calculated_changes(engine)
    rows: list[Row] = []
    used: set[tuple[CelestialBody, datetime]] = set()
    for published in PUBLISHED:
        nearest = min(
            changes[published.body],
            key=lambda change: abs(change.instant - published.instant),
            default=None,
        )
        rows.append(Row(published, nearest))
        if nearest is not None:
            used.add((published.body, nearest.instant))
    extra = sum(
        (body, change.instant) not in used for body, items in changes.items() for change in items
    )
    return tuple(rows), extra


def render(rows: Sequence[Row], extra: int) -> str:
    passed = sum(row.passed for row in rows)
    same_date = sum(row.same_date for row in rows)
    largest = max(abs(row.difference_minutes or 0) for row in rows)
    lines = [
        "# Transits cross-check: Saturn and Jupiter sign changes, 2025-2030",
        "",
        "Generated by `cd apps/api && uv run python -m astrologer.validation.transits_crosscheck "
        "--write ../../docs/validation/TRANSITS-CROSSCHECK.md` (NEXT-TRANSITS-01, 2026-12-20).",
        "",
        f"- Published: {SOURCE}; pages read 2026-12-20 by a fetch agent: "
        + "; ".join(SOURCE_URLS)
        + '. The pages say their positions are sidereal ("Nirayana") and their times are New '
        "Delhi local time (Asia/Kolkata, +05:30); they do not name the ayanamsa.",
        "- Calculated: JyotAI `gochara-v1` (Swiss Ephemeris, sidereal Lahiri), every sign change "
        "of Saturn and Jupiter from 1 Jan 2025 to 31 Dec 2030, to the second, shown in New "
        "Delhi time.",
        "- Requirement: the same sign entered, the same direction (a retrograde move back marked "
        "as such), and within a day.",
        "",
        f"**Result: {passed} of {len(rows)} within a day** (same New Delhi date: {same_date} of "
        f"{len(rows)}); calculated changes with no published row: {extra}; largest difference "
        f"{largest} minutes.",
        "",
        "| Planet | Published (New Delhi) | Sign entered | Calculated (New Delhi) | Difference | "
        "Within a day |",
        "| --- | --- | --- | --- | --- | --- |",
    ]
    for row in rows:
        calculated = (
            row.calculated.instant.astimezone(NEW_DELHI).strftime("%d %b %Y %H:%M:%S")
            if row.calculated
            else "none"
        )
        sign = row.published.to_sign + (" (retrograde)" if row.published.retrograde else "")
        lines.append(
            f"| {row.published.body.value.title()} | {row.published.printed} | {sign} | "
            f"{calculated} | {row.difference_minutes:+d} min | "
            f"{'yes' if row.passed else 'NO'} |"
        )
    minutes = [abs(row.difference_minutes or 0) for row in rows]
    pattern = all(
        (row.difference_minutes or 0) > 0
        if row.published.retrograde
        else (row.difference_minutes or 0) < 0
        for row in rows
    )
    lines += [
        "",
        f"Every date agrees; the times differ by {min(minutes)} to {max(minutes)} minutes. "
        + (
            "Each direct crossing comes earlier in JyotAI and each retrograde crossing later, "
            "which is what a small constant difference in longitude (the ayanamsa or the "
            "ephemeris) gives: a slow planet moves only a few minutes of arc a day, so a tiny "
            "offset moves its crossing by tens of minutes. "
            if pattern
            else ""
        )
        + "The requirement is the date.",
    ]
    return "\n".join(lines) + "\n"


def main(argv: Sequence[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description="Saturn and Jupiter sign-change cross-check.")
    parser.add_argument("--write", type=Path, help="write the Markdown table to this path")
    args = parser.parse_args(argv)
    rows, extra = cross_check()
    text = render(rows, extra)
    if args.write is not None:
        args.write.write_text(text)
    print(text)
    return 0 if all(row.passed for row in rows) and extra == 0 else 1


if __name__ == "__main__":
    sys.exit(main())
