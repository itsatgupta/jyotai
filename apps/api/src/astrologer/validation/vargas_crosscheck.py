"""NEXT-VARGAS-01: cross-check of the D2, D4, D7 and D24 against published tables and examples.

For three synthetic births (the Lagna and the nine grahas each: 30 points per divisional chart),
JyotAI's ``vargas-v2`` sign is compared with:

1. **The edition's own printed tables** (the project's Hindi BPHS, षोडशवर्गाध्यायः, read from the
   rendered pages on 2026-12-20 and transcribed as printed, slips included): the Hora table (PDF
   p. 46: whose hora each half is), the Chaturthamsha table (p. 47), the Saptamsha table (p. 48)
   and the Chaturvimshamsha table (pp. 55-56).
2. **An independent published table or rule**: for the D7, the full Saptamsha table of
   "Vedic method of calculating divisional charts" (Shubham Alock, The Vedic Siddhanta blog,
   2015/2016), transcribed as printed with its printed breakpoints; for the D24, Astrobix's lesson
   "Chaturvishansha and Saptavishansha Kundali" (from Leo in an odd sign, from Cancer in an even
   sign, and its worked example: the 22nd part of Sagittarius falls in Taurus); for the D2 and the
   D4 only rule statements (another translation of BPHS, enjoylearningsanskrit.com, chapter 6 vv. 5
   and 9), the weakest kind of check.  The pages were read by a fetch agent on 2026-12-20.
3. **The edition's worked examples** (a Lagna at 15°22′37″ of Capricorn; 15°22′57″ in the hora's).

Run: ``cd apps/api && uv run python -m astrologer.validation.vargas_crosscheck`` (prints the
report recorded in ``docs/validation/VARGAS-CROSSCHECK.md``; ``--write PATH`` writes it).  Tested in
``tests/test_vargas_01.py``.  The owner's private AstroSage printout is compared outside this module
(a git-ignored file; only its counts are recorded in the document).
"""

import argparse
import sys
from collections.abc import Sequence
from dataclasses import dataclass
from decimal import Decimal
from pathlib import Path
from typing import Final

from astrologer.astrology.chart import Chart, ChartEngine, ZodiacSign, degree_in_sign
from astrologer.astrology.swiss_ephemeris import SwissEphemerisProvider
from astrologer.astrology.vargas import DivisionalChartType, varga_part
from astrologer.birth.models import BirthInput

D2, D4, D7, D24 = (
    DivisionalChartType.D2,
    DivisionalChartType.D4,
    DivisionalChartType.D7,
    DivisionalChartType.D24,
)
SIGNS: Final = tuple(ZodiacSign)

SYNTHETIC_BIRTHS: Final[tuple[dict[str, object], ...]] = (
    {
        "birth_date": "1990-01-21",
        "birth_time": "12:00:00",
        "timezone": "Asia/Kolkata",
        "latitude": 28.61,
        "longitude": 77.21,
    },
    {
        "birth_date": "1993-11-26",
        "birth_time": "12:00:00",
        "timezone": "Asia/Kolkata",
        "latitude": 28.61,
        "longitude": 77.21,
    },
    {
        "birth_date": "1985-07-14",
        "birth_time": "06:30:00",
        "timezone": "Asia/Kolkata",
        "latitude": 13.08,
        "longitude": 80.27,
    },
)

# --- 1. the edition's printed tables (sign numbers, Aries = 1), as printed ----------------------

# Hora table (PDF p. 46): the first and the second hora of each sign, Aries to Pisces.
EDITION_HORA: Final[tuple[tuple[str, str], ...]] = tuple(
    ("sun", "moon") if index % 2 == 0 else ("moon", "sun") for index in range(12)
)
"""Printed: row 1 सू. चं. सू. चं. … (the Sun in odd signs), row 2 the reverse."""
# Chaturthamsha table (PDF p. 47): rows Sanaka, Sanandana, Sanatkumara, Sanatana; columns
# Aries..Pisces.
EDITION_D4: Final[tuple[tuple[int, ...], ...]] = (
    (1, 2, 3, 4, 5, 6, 7, 8, 9, 10, 11, 12),
    (4, 5, 6, 7, 8, 9, 10, 11, 12, 1, 2, 3),
    (7, 8, 9, 10, 11, 12, 1, 2, 3, 4, 5, 6),
    (10, 11, 12, 1, 2, 3, 4, 5, 6, 7, 8, 9),
)
# Saptamsha table (PDF p. 48): rows Kshara .. Shuddhajala (parts 1-7); columns Aries..Pisces.
EDITION_D7: Final[tuple[tuple[int, ...], ...]] = (
    (1, 8, 3, 10, 5, 12, 7, 2, 9, 4, 11, 6),
    (2, 9, 4, 11, 6, 1, 8, 3, 10, 5, 12, 7),
    (3, 10, 5, 12, 7, 2, 9, 4, 11, 6, 1, 8),
    (4, 11, 6, 1, 8, 3, 10, 3, 12, 7, 2, 9),  # Scorpio: printed 3 (Gemini); the verse gives 5
    (5, 12, 7, 2, 9, 4, 11, 6, 1, 8, 3, 10),
    (6, 1, 8, 3, 10, 5, 12, 7, 2, 9, 4, 11),
    (7, 2, 9, 4, 11, 6, 1, 8, 3, 10, 5, 7),  # Pisces: printed 7 (Libra); the verse gives 12
)
EDITION_D7_SLIPS: Final = {(4, ZodiacSign.SCORPIO), (7, ZodiacSign.PISCES)}
"""(part, sign) cells of the printed Saptamsha table that differ from the edition's own v.9."""
# Chaturvimshamsha table (PDF pp. 55-56): the 24 parts of an odd and of an even sign (every
# odd column and every even column prints the same numbers).
EDITION_D24_ODD: Final = (5, 6, 7, 8, 9, 10, 11, 12, 1, 2, 3, 4) * 2
EDITION_D24_EVEN: Final = (4, 5, 6, 7, 8, 9, 10, 11, 12, 1, 2, 3) * 2

# --- 2. independent published tables and rules ----------------------------------------------------

ALOCK_URL: Final = (
    "https://vedicsidhaanta.blogspot.com/2016/01/vedic-method-of-calculating-divisional.html"
)
ALOCK_D7: Final[tuple[tuple[int, ...], ...]] = (
    (1, 8, 3, 10, 5, 12, 7, 2, 9, 4, 11, 6),
    (2, 9, 4, 11, 6, 1, 8, 3, 10, 5, 12, 7),
    (3, 10, 5, 12, 7, 2, 9, 4, 11, 6, 1, 8),
    (4, 11, 6, 1, 8, 3, 10, 5, 12, 7, 2, 9),
    (5, 12, 7, 2, 9, 4, 11, 6, 1, 8, 3, 10),
    (6, 1, 8, 3, 10, 5, 12, 7, 2, 9, 4, 11),
    (7, 2, 9, 4, 11, 6, 1, 8, 3, 10, 5, 12),
)
ALOCK_D7_BREAKPOINTS: Final = (
    "04:17:08",
    "08:34:17",
    "12:51:25",
    "17:08:35",
    "21:25:43",
    "24:42:51",
    "30:00:00",
)
"""As printed; the 6th should read 25:42:51 (30°/7 × 6), and the 4th 17:08:34."""
ASTROBIX_URL: Final = (
    "https://astrobix.com/learn/86-chaturvishansha-and-saptavishansha-kundali.html"
    "?topic=calculations"
)
ELS_URL: Final = "https://enjoylearningsanskrit.com/scriptures/parashara/chapter-6"


def _published_part(degree: Decimal) -> int:
    """The part a degree falls in by Alock's printed breakpoints (1-7)."""
    for index, printed in enumerate(ALOCK_D7_BREAKPOINTS, 1):
        d, m, s = (int(x) for x in printed.split(":"))
        if degree < Decimal(d) + Decimal(m) / 60 + Decimal(s) / 3600:
            return index
    return 7


def _slip_note(longitude: Decimal) -> str:
    """Why a point read by Alock's printed breakpoints falls in another part."""
    degree = degree_in_sign(longitude)
    if _deg(24, 42, 51) <= degree < Decimal(30) * 6 / 7:
        return " (it lies between the printed 24:42:51 and the correct 25:42:51)"
    if Decimal(30) * 4 / 7 <= degree < _deg(17, 8, 35):
        return " (it lies between the correct 17:08:34.3 and the printed 17:08:35)"
    return ""


@dataclass(frozen=True)
class Example:
    """A worked example: where it is printed, the point, and what it says."""

    source: str
    chart_type: DivisionalChartType
    sign: ZodiacSign
    degree: Decimal
    printed_part: int
    printed_sign: ZodiacSign | None
    printed_hora: str | None = None


def _deg(d: int, m: int, s: int) -> Decimal:
    return Decimal(d) + Decimal(m) / 60 + Decimal(s) / 3600


EXAMPLES: Final = (
    Example(
        "the edition, v.5's example (PDF p. 45)",
        D2,
        ZodiacSign.CAPRICORN,
        _deg(15, 22, 57),
        2,
        None,
        "sun",
    ),
    Example(
        "the edition, v.8's example (PDF p. 47)",
        D4,
        ZodiacSign.CAPRICORN,
        _deg(15, 22, 37),
        3,
        ZodiacSign.CANCER,
    ),
    Example(
        "the edition, v.10's example (PDF p. 47)",
        D7,
        ZodiacSign.CAPRICORN,
        _deg(15, 22, 37),
        3,
        ZodiacSign.VIRGO,
    ),
    Example(
        "the edition, v.22's example (PDF p. 55)",
        D24,
        ZodiacSign.CAPRICORN,
        _deg(15, 22, 37),
        13,
        ZodiacSign.CANCER,
    ),
    Example(
        "Astrobix's example (its 22nd part of Sagittarius)",
        D24,
        ZodiacSign.SAGITTARIUS,
        _deg(26, 30, 0),
        22,
        ZodiacSign.TAURUS,
    ),
)


@dataclass(frozen=True)
class Comparison:
    chart_type: DivisionalChartType
    reference: str
    compared: int
    agree: int
    differences: tuple[str, ...]


def _points(chart: Chart) -> list[tuple[str, Decimal]]:
    return [("Lagna", chart.ascendant.longitude)] + [
        (planet.body.value.title(), planet.longitude) for planet in chart.planets
    ]


def charts() -> list[Chart]:
    engine = ChartEngine(SwissEphemerisProvider())
    return [engine.calculate(BirthInput.model_validate(birth)) for birth in SYNTHETIC_BIRTHS]


def _edition_sign(kind: DivisionalChartType, sign_index: int, part: int) -> ZodiacSign | str:
    if kind is D2:
        return EDITION_HORA[sign_index][part - 1]
    if kind is D4:
        return SIGNS[EDITION_D4[part - 1][sign_index] - 1]
    if kind is D7:
        return SIGNS[EDITION_D7[part - 1][sign_index] - 1]
    table = EDITION_D24_ODD if sign_index % 2 == 0 else EDITION_D24_EVEN
    return SIGNS[table[part - 1] - 1]


def compare(chart_list: Sequence[Chart] | None = None) -> list[Comparison]:
    """Every comparison of section 1 and 2 over the three synthetic charts."""
    chart_list = list(chart_list) if chart_list is not None else charts()
    results: list[Comparison] = []
    for kind in (D2, D4, D7, D24):
        compared = agree = 0
        differences: list[str] = []
        for number, chart in enumerate(chart_list, 1):
            for name, longitude in _points(chart):
                part = varga_part(longitude, kind)
                index = SIGNS.index(part.d1_sign)
                printed = _edition_sign(kind, index, part.part_number)
                mine: ZodiacSign | str = (
                    part.hora_lord if kind is D2 and part.hora_lord else part.sign
                )
                compared += 1
                if printed == mine:
                    agree += 1
                else:
                    slip = kind is D7 and (part.part_number, part.d1_sign) in EDITION_D7_SLIPS
                    differences.append(
                        f"chart {number}, {name}: part {part.part_number} of "
                        f"{part.d1_sign.value.title()}"
                        + (" (a printed cell that differs from the verse)" if slip else "")
                    )
        results.append(
            Comparison(kind, "the edition's printed table", compared, agree, tuple(differences))
        )
    # The independent D7 table, read by part number and by its printed breakpoints.
    compared = agree = 0
    differences = []
    for number, chart in enumerate(chart_list, 1):
        for name, longitude in _points(chart):
            part = varga_part(longitude, D7)
            index = SIGNS.index(part.d1_sign)
            for label, part_number in (
                ("by part", part.part_number),
                ("by its printed breakpoints", _published_part(degree_in_sign(longitude))),
            ):
                compared += 1
                if SIGNS[ALOCK_D7[part_number - 1][index] - 1] is part.sign:
                    agree += 1
                else:
                    differences.append(
                        f"chart {number}, {name}: read {label}{_slip_note(longitude)}"
                    )
    results.append(Comparison(D7, "Alock's published table", compared, agree, tuple(differences)))
    # The independent D24 rule (Astrobix): from Leo in an odd sign, from Cancer in an even sign.
    compared = agree = 0
    differences = []
    for number, chart in enumerate(chart_list, 1):
        for name, longitude in _points(chart):
            part = varga_part(longitude, D24)
            start = 4 if part.odd_sign else 3
            compared += 1
            if SIGNS[(start + part.part_number - 1) % 12] is part.sign:
                agree += 1
            else:
                differences.append(f"chart {number}, {name}")
    results.append(Comparison(D24, "Astrobix's rule", compared, agree, tuple(differences)))
    return results


@dataclass(frozen=True)
class ExampleResult:
    example: Example
    part: int
    sign: ZodiacSign
    hora: str | None
    agrees: bool


def examples() -> list[ExampleResult]:
    found: list[ExampleResult] = []
    for example in EXAMPLES:
        longitude = Decimal(30 * SIGNS.index(example.sign)) + example.degree
        part = varga_part(longitude, example.chart_type)
        agrees = part.part_number == example.printed_part and (
            part.hora_lord == example.printed_hora
            if example.chart_type is D2
            else part.sign is example.printed_sign
        )
        found.append(ExampleResult(example, part.part_number, part.sign, part.hora_lord, agrees))
    return found


PRIVATE_SUMMARY: Final = """\
## 4. The owner's AstroSage printout (a real chart, private)

The printout's Shodashvarga table (sign numbers for the Lagna and each planet) was compared with
JyotAI by a local script that reads the git-ignored file and prints only PASS or FAIL per point;
this document holds no birth detail, sign or position. The same table's Navamsha row gave 10 of
10 again (the parse check; NEXT-LAUNCH-READY found the same).

| Divisional chart | Agree | Differ | Explanation |
| --- | --- | --- | --- |
| D2 (Hora) | 10 | 0 | |
| D4 (Chaturthamsha) | 10 | 0 | |
| D7 (Saptamsha) | 7 | 3 | Rahu and Ketu: the printout uses mean nodes (they agree \
with mean nodes, as the D10 did). The Lagna: the printout's is one sign earlier, though the two \
programs' Lagnas agree within 1′ and it is not near a part boundary. Read with whole degrees (the \
degree within the sign cut to its whole number), JyotAI's method gives the printout's D7 for the \
Lagna and all seven grahas, while the printout's D24 follows the exact degree; so the printout's \
D7 table appears to use whole degrees (likely, not confirmed). JyotAI uses the exact degree, as \
the verse divides the sign. |
| D24 (Chaturvimshamsha) | 8 | 2 | Rahu and Ketu: mean nodes (they agree with mean nodes). |

The printout's D7 row writes Pisces as "0" (twice); its own house row places those two points in
the house Pisces would be, so they were read as Pisces, and both agree with JyotAI.
"""


def render(chart_list: Sequence[Chart] | None = None) -> str:
    chart_list = list(chart_list) if chart_list is not None else charts()
    lines = [
        "# Divisional charts D2, D4, D7, D24: cross-check results",
        "",
        "NEXT-VARGAS-01, 2026-12-20. Generated by `cd apps/api && uv run python -m "
        "astrologer.validation.vargas_crosscheck --write "
        "../../docs/validation/VARGAS-CROSSCHECK.md` (sections 1-3); section 4 is written by "
        "hand from a private run.",
        "",
        "JyotAI's `vargas-v2` (`apps/api/src/astrologer/astrology/vargas.py`) follows the "
        "project's Hindi BPHS edition, षोडशवर्गाध्यायः: the D2 vv. 4-5, the D4 v.8, the D7 v.9, the "
        "D24 vv. 21-22 (`docs/review/varga-review-pack.md`, Part 1). Three synthetic births, the "
        "Lagna and the nine grahas each (30 points per divisional chart):",
        "",
    ]
    for number, birth in enumerate(SYNTHETIC_BIRTHS, 1):
        lines.append(
            f"- Chart {number}: {birth['birth_date']} {str(birth['birth_time'])[:5]} "
            f"{birth['timezone']}, {birth['latitude']}, {birth['longitude']}"
        )
    lines += [
        "",
        "## 1. Against the edition's printed tables",
        "",
        "Transcribed as printed from the rendered pages (Hora table PDF p. 46, Chaturthamsha "
        "p. 47, Saptamsha p. 48, Chaturvimshamsha pp. 55-56). Two cells of the printed "
        "Saptamsha table differ from the edition's own verse (Scorpio's 4th part printed "
        "Gemini, the verse gives Leo; Pisces's 7th part printed Libra, the verse gives Pisces); "
        "a point in either cell is named below.",
        "",
        "| Divisional chart | Reference | Points | Agree | Differences |",
        "| --- | --- | --- | --- | --- |",
    ]
    results = compare(chart_list)
    for result in results:
        lines.append(
            f"| {result.chart_type.value.upper()} | {result.reference} | {result.compared} | "
            f"{result.agree} | {'; '.join(result.differences) or 'none'} |"
        )
    lines += [
        "",
        "## 2. Against independent published tables and rules",
        "",
        f"- **D7**: the Saptamsha table of Shubham Alock's \"Vedic method of calculating "
        f'divisional charts" ({ALOCK_URL}): odd signs from the sign itself, even signs from the '
        "7th, a full 12 × 7 table. Each point was read twice, by its part and by the page's "
        f"printed breakpoints ({', '.join(ALOCK_D7_BREAKPOINTS)}; the 6th should read 25:42:51 "
        'and the 4th 17:08:34). The row above for "Alock\'s published table" counts both '
        "readings. (The same page gives a cyclical hora, counted round the signs, not the Sun and "
        "Moon hora: a published instance of the variant in the review pack, 1.1.)",
        f'- **D24**: Astrobix ({ASTROBIX_URL}): "If a planet is present in an odd sign then it '
        'will be counted from Leo. The counting of an even sign is done from Cancer." Counted '
        f"forward (its example below). Another translation of BPHS ({ELS_URL}, vv. 22-23) gives "
        "the same starts and says the deities of an even sign run in reverse from Bhima, as the "
        "edition's Hindi does; a page arguing that an even sign's signs run backwards also "
        "exists (the review pack, 1.4).",
        f"- **D2 and D4**: rule statements only, the weakest check: the same translation of BPHS "
        f"({ELS_URL}) v.5 (the Sun and the Moon one way in an odd sign, the opposite in an even "
        "sign) and v.9 (the quarters' lords are the lords of the sign itself and its kendras). "
        "No independent table was found for either.",
        "",
        "## 3. Worked examples",
        "",
        "| Example | Point | Printed | JyotAI | Result |",
        "| --- | --- | --- | --- | --- |",
    ]
    for item in examples():
        example = item.example
        printed = f"part {example.printed_part}, " + (
            f"the {example.printed_hora.title()}'s hora"
            if example.printed_hora
            else example.printed_sign.value.title()
            if example.printed_sign
            else ""
        )
        mine = f"part {item.part}, " + (
            f"the {item.hora.title()}'s hora"
            if example.chart_type is D2 and item.hora
            else item.sign.value.title()
        )
        degree = example.degree
        d = int(degree)
        m = int((degree - d) * 60)
        s = int(round(((degree - d) * 60 - m) * 60))
        lines.append(
            f"| {example.source} ({example.chart_type.value.upper()}) | {d}°{m:02d}′{s:02d}″ "
            f"{example.sign.value.title()} | {printed} | {mine} | "
            f"{'agrees' if item.agrees else 'differs: see below'} |"
        )
    lines += [
        "",
        "The edition's D7 example calls 15°22′37″ of Capricorn the 3rd part (Virgo, whose lord "
        "Mercury it names), but by the verse's own division the 3rd part ends at 12°51′25″; "
        "15°22′37″ lies in the 4th (12°51′25″ to 17°08′34″), Libra. JyotAI follows the verse; "
        "the example is put to Pandit Shastri (the review pack, 1.3).",
        "",
        PRIVATE_SUMMARY.rstrip(),
        "",
        "## What this shows",
        "",
        "- JyotAI's four divisional charts agree with the edition's printed tables everywhere "
        "except the printed table's own slips, and with an independent published D7 table and "
        "an independent D24 rule and example.",
        "- The D2 and D4 have only rule statements as independent checks; the edition's tables "
        "and examples, and the private printout (10 of 10 each), carry them.",
        "- The variants (a cyclical hora; an even sign's D24 counted backwards) are methods, not "
        "errors; they are questions for Pandit Shastri. Nothing here certifies a reading.",
    ]
    return "\n".join(lines).rstrip() + "\n"


def main(argv: Sequence[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description="Divisional charts cross-check.")
    parser.add_argument("--write", type=Path, help="write the Markdown report to this path")
    args = parser.parse_args(argv)
    report = render()
    if args.write is not None:
        args.write.write_text(report)
    else:
        print(report)
    return 0


if __name__ == "__main__":
    sys.exit(main())
