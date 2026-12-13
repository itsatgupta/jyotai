"""NEXT-MATCHING-01: cross-check of the Ashtakoot (Guna Milan) calculation against a reference.

One JSON file per pair (kept private when the pair is real: ``docs/validation/reference/private/``,
git-ignored).  The file gives both births (bride's side and groom's side), the Moon sign, nakshatra
and pada the reference printed for each, and the reference's points per koota and total.  The
harness calculates both charts with the production engine (sidereal, Lahiri, Swiss Ephemeris) and
the production koota tables, and prints, per field, PASS or FAIL with the two values.

It prints no birth detail and no name: the births stay in the file.  The Moon sign, nakshatra and
pada are compared but printed only as PASS or FAIL unless ``--show-moons`` is given (use that for
synthetic pairs only).

Usage (from ``apps/api``)::

    uv run python -m astrologer.validation.matching_crosscheck FILE [--show-moons]

Exit code 0 when every field passes, 1 when any fails.  Differences are explained, not adapted:
the tables are never changed to match a reference (``docs/validation/MATCHING-CROSSCHECK.md``).
"""

import argparse
import json
import sys
from collections.abc import Sequence
from pathlib import Path
from typing import Any

from astrologer.astrology.ashtakoot import Koota, ashtakoot, mars_placement, moon_facts
from astrologer.astrology.chart import ChartEngine
from astrologer.astrology.ephemeris import CelestialBody
from astrologer.astrology.swiss_ephemeris import SwissEphemerisProvider
from astrologer.birth.models import BirthInput

# How references spell nakshatras that JyotAI spells otherwise.
_NAKSHATRA_ALIASES = {
    "sravana": "shravana",
    "mrigashira": "mrigashirsha",
    "mrigasira": "mrigashirsha",
    "dhanishta": "dhanishtha",
    "satabhisha": "shatabhisha",
    "aswini": "ashwini",
    "moola": "mula",
    "aslesha": "ashlesha",
    "visakha": "vishakha",
    "jyeshta": "jyeshtha",
    "pushyami": "pushya",
    "purvashadha": "purva_ashadha",
    "uttarashadha": "uttara_ashadha",
}


def _nakshatra(name: str) -> str:
    key = name.strip().lower().replace(" ", "_").replace("-", "_")
    return _NAKSHATRA_ALIASES.get(key, key)


def compare(reference: dict[str, Any]) -> list[dict[str, Any]]:
    """One row per compared field: ``field``, ``reference``, ``jyotai``, ``passed``."""
    engine = ChartEngine(SwissEphemerisProvider())
    charts = {
        side: engine.calculate(BirthInput.model_validate(reference[side]["birth"]))
        for side in ("bride", "groom")
    }
    moons = {side: moon_facts(chart) for side, chart in charts.items()}
    rows: list[dict[str, Any]] = []
    for side in ("bride", "groom"):
        expected = reference[side]
        moon = moons[side]
        signs = {planet.body: planet.sign.value for planet in charts[side].planets}
        pairs = (
            ("moon_sign", expected.get("rashi"), moon.sign.value),
            ("moon_nakshatra", _nakshatra(expected.get("nakshatra", "")), moon.nakshatra.value),
            ("moon_pada", expected.get("pada"), moon.pada),
            ("lagna_sign", expected.get("lagna"), charts[side].ascendant.sign.value),
            ("mars_sign", expected.get("mars_sign"), signs[CelestialBody.MARS]),
            ("venus_sign", expected.get("venus_sign"), signs[CelestialBody.VENUS]),
        )
        for field, want, got in pairs:
            if want is None:
                continue
            rows.append(
                {
                    "field": f"{side}.{field}",
                    "reference": want,
                    "jyotai": got,
                    "passed": str(want).lower() == str(got).lower(),
                    "chart_fact": True,
                }
            )
        # Mars counted from the Lagna, the Moon and Venus: from the reference's own signs, when it
        # gives them all, against JyotAI's count.
        if all(expected.get(key) for key in ("lagna", "rashi", "mars_sign", "venus_sign")):
            from astrologer.astrology.ashtakoot import house_from
            from astrologer.astrology.chart import ZodiacSign

            mars = ZodiacSign(expected["mars_sign"])
            want_houses = tuple(
                house_from(ZodiacSign(expected[key]), mars)
                for key in ("lagna", "rashi", "venus_sign")
            )
            placement = mars_placement(charts[side])
            got_houses = (placement.from_lagna, placement.from_moon, placement.from_venus)
            rows.append(
                {
                    "field": f"{side}.mars_houses_from_lagna_moon_venus",
                    "reference": want_houses,
                    "jyotai": got_houses,
                    "passed": want_houses == got_houses,
                    "chart_fact": True,
                }
            )
    result = ashtakoot(moons["bride"], moons["groom"])
    for item in result.kootas:
        want = reference["kootas"][item.koota.value]
        rows.append(
            {
                "field": f"koota.{item.koota.value}",
                "reference": want["points"],
                "jyotai": item.points,
                "passed": float(want["points"]) == item.points,
                "reference_groups": f"{want.get('girl', '?')} / {want.get('boy', '?')}",
                "jyotai_groups": f"{item.bride_value} / {item.groom_value}",
                "chart_fact": False,
            }
        )
    rows.append(
        {
            "field": "total",
            "reference": reference["total"],
            "jyotai": result.total,
            "passed": float(reference["total"]) == result.total,
            "chart_fact": False,
        }
    )
    assert len(result.kootas) == len(Koota)
    return rows


def main(argv: Sequence[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description="Ashtakoot cross-check (no birth data printed).")
    parser.add_argument("file", type=Path)
    parser.add_argument(
        "--show-moons", action="store_true", help="print Moon values (synthetic pairs only)"
    )
    args = parser.parse_args(argv)
    reference = json.loads(args.file.read_text())
    rows = compare(reference)
    print(f"Reference: {reference['reference']['software']}")
    for key, value in reference["reference"].get("settings_stated", {}).items():
        print(f"  {key}: {value}")
    for row in rows:
        verdict = "PASS" if row["passed"] else "FAIL"
        if row["chart_fact"] and not args.show_moons:
            print(f"{verdict}  {row['field']}")
            continue
        extra = (
            f"  (bride / groom groups: reference {row['reference_groups']}, "
            f"JyotAI {row['jyotai_groups']})"
            if "reference_groups" in row
            else ""
        )
        values = f"reference {row['reference']}, JyotAI {row['jyotai']}"
        print(f"{verdict}  {row['field']}: {values}{extra}")
    return 0 if all(row["passed"] for row in rows) else 1


if __name__ == "__main__":
    sys.exit(main())
