"""Calculation cross-check harness (NEXT-LAUNCH-02, open item 5).

Compares JyotAI's deterministic output with reference charts the project owner records from
independent software (Jagannatha Hora or similar).  One JSON file per chart in
``docs/validation/reference/`` (files starting with ``_`` are templates and are skipped).
Each listed field is compared with a stated tolerance and reported PASS, FAIL or MISSING;
fields the file does not list are not compared and never count as a pass.

Usage (from ``apps/api``)::

    uv run python -m astrologer.validation.crosscheck            # every reference chart
    uv run python -m astrologer.validation.crosscheck FILE ...   # chosen files
    uv run python -m astrologer.validation.crosscheck --json out.json

Exit code 0 when every compared field passes, 1 when any field fails or is missing, 2 when a
reference file is invalid.  How to add a chart: ``docs/validation/CROSSCHECK.md``.

The harness uses the production engines unchanged (Swiss Ephemeris, sidereal Lahiri, true
nodes, Whole Sign houses, Parashari D9/D10, Vimshottari with a 365.25-day year).  It never
alters a methodology setting; a reference made with other settings is reported, not adapted.
"""

from __future__ import annotations

import argparse
import json
import re
import sys
from collections.abc import Sequence
from dataclasses import asdict, dataclass
from datetime import UTC, date, datetime, time, timedelta
from decimal import Decimal
from pathlib import Path
from typing import Annotated, Literal, Protocol
from zoneinfo import ZoneInfo

from pydantic import BaseModel, ConfigDict, Field, field_validator

from astrologer.astrology.chart import Chart, ChartEngine, Nakshatra, ZodiacSign
from astrologer.astrology.dasha import DashaLord, DashaTimeline, VimshottariDashaEngine
from astrologer.astrology.swiss_ephemeris import SwissEphemerisProvider
from astrologer.astrology.vargas import DivisionalChart, DivisionalChartType, VargaEngine
from astrologer.birth.models import BirthInput

SCHEMA = "jyotai.reference-chart.v1"
REFERENCE_DIR = Path("docs") / "validation" / "reference"
DEFAULT_LONGITUDE_ARCMINUTES = Decimal("1")
DEFAULT_DASHA_DAYS = Decimal("1")

_SIGNS = tuple(ZodiacSign)
_SIGN_ABBREVIATIONS = {
    "ar": ZodiacSign.ARIES,
    "ta": ZodiacSign.TAURUS,
    "ge": ZodiacSign.GEMINI,
    "cn": ZodiacSign.CANCER,
    "le": ZodiacSign.LEO,
    "vi": ZodiacSign.VIRGO,
    "li": ZodiacSign.LIBRA,
    "sc": ZodiacSign.SCORPIO,
    "sg": ZodiacSign.SAGITTARIUS,
    "cp": ZodiacSign.CAPRICORN,
    "aq": ZodiacSign.AQUARIUS,
    "pi": ZodiacSign.PISCES,
}
# "17 Ar 23' 45.67\"" (Jagannatha Hora), "17°23′45.67″ Aries", "17 Aries 23 45.67".
_DMS = re.compile(
    r"^\s*(?P<deg>\d{1,2})\s*(?:°|\s)\s*(?P<sign_a>[A-Za-z]+)?\s*(?P<min>\d{1,2})\s*['′]?\s*"
    r"(?:(?P<sec>\d{1,2}(?:\.\d+)?)\s*(?:\"|″|'')?)?\s*(?P<sign_b>[A-Za-z]+)?\s*$"
)

PointName = Literal[
    "lagna", "sun", "moon", "mars", "mercury", "jupiter", "venus", "saturn", "rahu", "ketu"
]


class ReferenceFileError(ValueError):
    """A reference file that cannot be compared (bad schema, sign, longitude or date)."""


def parse_sign(value: str) -> ZodiacSign:
    key = value.strip().lower()
    if key in _SIGN_ABBREVIATIONS:
        return _SIGN_ABBREVIATIONS[key]
    try:
        return ZodiacSign(key)
    except ValueError as error:
        raise ReferenceFileError(f"unknown sign {value!r}") from error


def parse_longitude(value: str | float | int, sign: str | None = None) -> Decimal:
    """Absolute sidereal longitude in degrees [0, 360) from a number or a DMS string.

    A number is an absolute longitude.  A string is degrees-minutes(-seconds) inside a sign,
    with the sign written in the string (Jagannatha Hora style) or given separately."""
    if isinstance(value, (int, float)) and not isinstance(value, bool):
        number = Decimal(str(value))
        if not Decimal("0") <= number < Decimal("360"):
            raise ReferenceFileError(f"longitude {value} is outside [0, 360)")
        return number
    if not isinstance(value, str):
        raise ReferenceFileError(f"longitude {value!r} is neither a number nor a string")
    match = _DMS.match(value)
    if match is None:
        raise ReferenceFileError(f"cannot read longitude {value!r}")
    sign_text = match.group("sign_a") or match.group("sign_b") or sign
    if sign_text is None:
        raise ReferenceFileError(f"longitude {value!r} names no sign")
    degrees, minutes = int(match.group("deg")), int(match.group("min"))
    seconds = Decimal(match.group("sec") or "0")
    if degrees >= 30 or minutes >= 60 or seconds >= 60:
        raise ReferenceFileError(f"longitude {value!r} is out of range")
    index = _SIGNS.index(parse_sign(sign_text))
    return Decimal(index * 30 + degrees) + Decimal(minutes) / 60 + seconds / 3600


def format_longitude(value: Decimal) -> str:
    """``DD Sg MM' SS.ss"`` (two-decimal seconds, the reference software's usual display)."""
    index = int(value // 30)
    within = value - index * 30
    degrees = int(within)
    minutes_total = (within - degrees) * 60
    minutes = int(minutes_total)
    seconds = (minutes_total - minutes) * 60
    abbreviation = next(key for key, sign in _SIGN_ABBREVIATIONS.items() if sign is _SIGNS[index])
    return f"{degrees:02d} {abbreviation.title()} {minutes:02d}' {seconds:05.2f}\""


class _Strict(BaseModel):
    model_config = ConfigDict(extra="forbid", frozen=True)


class ReferenceSource(_Strict):
    software: str = Field(min_length=1)
    version: str | None = None
    independent: bool
    settings: dict[str, str] = Field(default_factory=dict)
    recorded_by: str | None = None
    recorded_on: date | None = None
    notes: str | None = None


class ReferenceBirth(_Strict):
    date: date
    time: time
    timezone: str
    latitude: Annotated[float, Field(ge=-90, le=90)]
    longitude: Annotated[float, Field(ge=-180, le=180)]

    def birth_input(self) -> BirthInput:
        return BirthInput(
            birth_date=self.date,
            birth_time=self.time,
            timezone=self.timezone,
            latitude=self.latitude,
            longitude=self.longitude,
        )


class Tolerances(_Strict):
    longitude_arcminutes: Decimal = Field(default=DEFAULT_LONGITUDE_ARCMINUTES, ge=0)
    dasha_days: Decimal = Field(default=DEFAULT_DASHA_DAYS, ge=0)


class ReferencePoint(_Strict):
    longitude: str | float | None = None
    sign: str | None = None
    nakshatra: str | None = None
    pada: Annotated[int, Field(ge=1, le=4)] | None = None
    house: Annotated[int, Field(ge=1, le=12)] | None = None


class ReferencePeriod(_Strict):
    lord: str
    mahadasha: str | None = None  # Antardasha rows only
    start: str
    end: str | None = None


class ReferenceDasha(_Strict):
    mahadashas: tuple[ReferencePeriod, ...] = ()
    antardashas: tuple[ReferencePeriod, ...] = ()


class ReferenceExpected(_Strict):
    d1: dict[PointName, ReferencePoint] = Field(default_factory=dict)
    d9: dict[PointName, str] = Field(default_factory=dict)
    d10: dict[PointName, str] = Field(default_factory=dict)
    vimshottari: ReferenceDasha = Field(default_factory=ReferenceDasha)


class ReferenceChart(_Strict):
    schema_: Literal["jyotai.reference-chart.v1"] = Field(alias="schema")
    id: str = Field(pattern=r"^[a-z0-9][a-z0-9-]{0,63}$")
    synthetic: bool
    description: str | None = None
    source: ReferenceSource
    birth: ReferenceBirth
    tolerances: Tolerances = Field(default_factory=Tolerances)
    expected: ReferenceExpected

    @field_validator("synthetic")
    @classmethod
    def only_synthetic_births(cls, value: bool) -> bool:
        # Birth data is personal data (AGENTS.md); the repository holds synthetic births only.
        if not value:
            raise ValueError("reference charts in the repository must be synthetic births")
        return value


Status = Literal["PASS", "FAIL", "MISSING"]


@dataclass(frozen=True)
class FieldResult:
    field: str
    expected: str
    actual: str
    difference: str
    tolerance: str
    status: Status


@dataclass(frozen=True)
class ChartReport:
    reference_id: str
    path: str
    source: str
    independent: bool
    results: tuple[FieldResult, ...]

    @property
    def passed(self) -> bool:
        return all(result.status == "PASS" for result in self.results)

    def counts(self) -> dict[str, int]:
        return {
            status: sum(result.status == status for result in self.results)
            for status in ("PASS", "FAIL", "MISSING")
        }


@dataclass(frozen=True)
class _Calculated:
    chart: Chart
    d9: DivisionalChart
    d10: DivisionalChart
    timeline: DashaTimeline


def load_reference(path: Path) -> ReferenceChart:
    try:
        return ReferenceChart.model_validate(json.loads(path.read_text(encoding="utf-8")))
    except (OSError, json.JSONDecodeError, ValueError) as error:
        raise ReferenceFileError(f"{path}: {error}") from error


def _angular_arcminutes(expected: Decimal, actual: Decimal) -> Decimal:
    wrapped = (actual - expected) % Decimal("360")
    if wrapped < 0:  # Decimal's % keeps the dividend's sign
        wrapped += Decimal("360")
    if wrapped >= Decimal("180"):
        wrapped -= Decimal("360")
    return wrapped * 60


def _exact(field: str, expected: str | int, actual: str | int) -> FieldResult:
    return FieldResult(
        field, str(expected), str(actual), "-", "exact", "PASS" if expected == actual else "FAIL"
    )


def _missing(field: str, expected: str) -> FieldResult:
    return FieldResult(field, expected, "(not calculated)", "-", "-", "MISSING")


def _parse_instant(value: str, timezone: str) -> tuple[datetime, bool]:
    """(instant, date_only).  A bare date is midnight local time at the birthplace (the
    reference software lists Dasha dates in the birth timezone)."""
    try:
        if len(value) == 10:
            local = datetime.combine(date.fromisoformat(value), time(0), ZoneInfo(timezone))
            return local.astimezone(UTC), True
        parsed = datetime.fromisoformat(value)
    except ValueError as error:
        raise ReferenceFileError(f"cannot read date {value!r}") from error
    if parsed.tzinfo is None:
        parsed = parsed.replace(tzinfo=ZoneInfo(timezone))
    return parsed.astimezone(UTC), False


def _compare_instant(
    field: str, expected_text: str, actual: datetime, timezone: str, tolerance_days: Decimal
) -> FieldResult:
    expected, date_only = _parse_instant(expected_text, timezone)
    local_actual = actual.astimezone(ZoneInfo(timezone))
    if date_only:
        difference = Decimal(
            (local_actual.date() - expected.astimezone(ZoneInfo(timezone)).date()).days
        )
        shown = local_actual.date().isoformat()
    else:
        seconds = Decimal((actual - expected) // timedelta(microseconds=1)) / Decimal(1_000_000)
        difference = (seconds / Decimal(86_400)).quantize(Decimal("0.001"))
        shown = local_actual.isoformat(timespec="seconds")
    status: Status = "PASS" if abs(difference) <= tolerance_days else "FAIL"
    return FieldResult(
        field, expected_text, shown, f"{difference:+} d", f"±{tolerance_days} d", status
    )


def _calculate(reference: ReferenceChart) -> _Calculated:
    birth = reference.birth.birth_input()
    chart = ChartEngine(SwissEphemerisProvider()).calculate(birth)
    vargas = VargaEngine()
    ends = [
        _parse_instant(period.end or period.start, reference.birth.timezone)[0]
        for period in (
            *reference.expected.vimshottari.mahadashas,
            *reference.expected.vimshottari.antardashas,
        )
    ]
    through = max([*ends, birth.utc_datetime + timedelta(days=1)]) + timedelta(days=400)
    return _Calculated(
        chart=chart,
        d9=vargas.calculate(chart, DivisionalChartType.D9),
        d10=vargas.calculate(chart, DivisionalChartType.D10),
        timeline=VimshottariDashaEngine().calculate(chart, through),
    )


def _d1_results(reference: ReferenceChart, calculated: _Calculated) -> list[FieldResult]:
    results: list[FieldResult] = []
    tolerance = reference.tolerances.longitude_arcminutes
    planets = {planet.body.value: planet for planet in calculated.chart.planets}
    for name, point in reference.expected.d1.items():
        if name == "lagna":
            ascendant = calculated.chart.ascendant
            longitude, sign, nakshatra, house = (
                ascendant.longitude,
                ascendant.sign,
                ascendant.nakshatra,
                1,
            )
        elif name in planets:
            planet = planets[name]
            longitude, sign, nakshatra, house = (
                planet.longitude,
                planet.sign,
                planet.nakshatra,
                planet.house_number,
            )
        else:
            results.append(_missing(f"D1 {name}", "any"))
            continue
        label = f"D1 {name}"
        if point.longitude is not None:
            expected = parse_longitude(point.longitude, point.sign)
            arcminutes = _angular_arcminutes(expected, longitude)
            status: Status = "PASS" if abs(arcminutes) <= tolerance else "FAIL"
            shown = arcminutes.quantize(Decimal("0.01")) + 0  # "+ 0" drops a negative zero
            results.append(
                FieldResult(
                    f"{label} longitude",
                    format_longitude(expected),
                    format_longitude(longitude),
                    f"{shown:+}′",
                    f"±{tolerance}′",
                    status,
                )
            )
        if point.sign is not None:
            results.append(_exact(f"{label} sign", parse_sign(point.sign).value, sign.value))
        if point.nakshatra is not None:
            expected_nakshatra = _nakshatra(point.nakshatra)
            results.append(
                _exact(f"{label} nakshatra", expected_nakshatra, nakshatra.nakshatra.value)
            )
        if point.pada is not None:
            results.append(_exact(f"{label} pada", point.pada, nakshatra.pada))
        if point.house is not None:
            results.append(_exact(f"{label} house", point.house, house))
    return results


def _nakshatra(value: str) -> str:
    key = re.sub(r"[\s-]+", "_", value.strip().lower())
    aliases = {
        "ashvini": "ashwini",
        "mrigasira": "mrigashirsha",
        "moola": "mula",
        "satabhisha": "shatabhisha",
        "dhanishta": "dhanishtha",
        "aslesha": "ashlesha",
        "jyeshta": "jyeshtha",
        "visakha": "vishakha",
        "sravana": "shravana",
        "pushyami": "pushya",
    }
    key = aliases.get(key, key)
    try:
        return Nakshatra(key).value
    except ValueError as error:
        raise ReferenceFileError(f"unknown nakshatra {value!r}") from error


def _varga_results(
    label: str, expected: dict[PointName, str], chart: DivisionalChart
) -> list[FieldResult]:
    results: list[FieldResult] = []
    planets = {planet.body.value: planet.sign for planet in chart.planets}
    for name, sign in expected.items():
        actual = chart.ascendant.sign if name == "lagna" else planets.get(name)
        if actual is None:
            results.append(_missing(f"{label} {name} sign", sign))
            continue
        results.append(_exact(f"{label} {name} sign", parse_sign(sign).value, actual.value))
    return results


def _lord(value: str) -> DashaLord:
    try:
        return DashaLord(value.strip().lower())
    except ValueError as error:
        raise ReferenceFileError(f"unknown Dasha lord {value!r}") from error


class _Period(Protocol):
    @property
    def start(self) -> datetime: ...

    @property
    def end(self) -> datetime: ...


def _nearest[P: _Period](periods: list[P], wanted: datetime) -> P | None:
    """The period of that lord starting nearest the reference start (a lord recurs every
    120 years)."""
    return min(periods, key=lambda item: abs(item.start - wanted), default=None)


def _dasha_results(reference: ReferenceChart, calculated: _Calculated) -> list[FieldResult]:
    results: list[FieldResult] = []
    timezone = reference.birth.timezone
    tolerance = reference.tolerances.dasha_days
    mahadashas = calculated.timeline.mahadashas
    for row in reference.expected.vimshottari.mahadashas:
        lord = _lord(row.lord)
        wanted = _parse_instant(row.start, timezone)[0]
        period = _nearest([item for item in mahadashas if item.lord is lord], wanted)
        label = f"Vimshottari MD {lord.value}"
        if period is None:
            results.append(_missing(f"{label} start", row.start))
            continue
        results.append(
            _compare_instant(f"{label} start", row.start, period.start, timezone, tolerance)
        )
        if row.end is not None:
            results.append(
                _compare_instant(f"{label} end", row.end, period.end, timezone, tolerance)
            )
    for row in reference.expected.vimshottari.antardashas:
        if row.mahadasha is None:
            raise ReferenceFileError(f"Antardasha {row.lord!r} names no mahadasha")
        md_lord, ad_lord = _lord(row.mahadasha), _lord(row.lord)
        label = f"Vimshottari AD {md_lord.value}/{ad_lord.value}"
        wanted = _parse_instant(row.start, timezone)[0]
        antardasha = _nearest(
            [
                item
                for period in mahadashas
                if period.lord is md_lord
                for item in period.antardashas
                if item.lord is ad_lord
            ],
            wanted,
        )
        if antardasha is None:
            results.append(_missing(f"{label} start", row.start))
            continue
        results.append(
            _compare_instant(f"{label} start", row.start, antardasha.start, timezone, tolerance)
        )
        if row.end is not None:
            results.append(
                _compare_instant(f"{label} end", row.end, antardasha.end, timezone, tolerance)
            )
    return results


def compare(reference: ReferenceChart, path: Path | None = None) -> ChartReport:
    """Compare every listed field of one reference chart with JyotAI's calculation."""
    calculated = _calculate(reference)
    results = [
        *_d1_results(reference, calculated),
        *_varga_results("D9", reference.expected.d9, calculated.d9),
        *_varga_results("D10", reference.expected.d10, calculated.d10),
        *_dasha_results(reference, calculated),
    ]
    source = reference.source.software + (
        f" {reference.source.version}" if reference.source.version else ""
    )
    return ChartReport(
        reference.id, str(path or ""), source, reference.source.independent, tuple(results)
    )


def reference_files(directory: Path) -> list[Path]:
    """Every ``*.json`` reference in ``directory``; ``_``-prefixed files are templates."""
    return sorted(path for path in directory.glob("*.json") if not path.name.startswith("_"))


def find_reference_dir(start: Path | None = None) -> Path:
    here = (start or Path.cwd()).resolve()
    for candidate in (here, *here.parents):
        if (candidate / REFERENCE_DIR).is_dir():
            return candidate / REFERENCE_DIR
    raise ReferenceFileError(f"no {REFERENCE_DIR} directory above {here}")


def render(report: ChartReport) -> str:
    kind = (
        "independent reference" if report.independent else "NOT INDEPENDENT (self-check / example)"
    )
    counts = report.counts()
    lines = [
        f"== {report.reference_id}  [{kind}]  source: {report.source}",
        f"   file: {Path(report.path).name}",
    ]
    width = max([len(result.field) for result in report.results] + [5])
    lines.append(
        f"   {'field'.ljust(width)}  {'expected':<22} {'JyotAI':<22} {'diff':>10}  "
        f"{'tolerance':<9} result"
    )
    for result in report.results:
        lines.append(
            f"   {result.field.ljust(width)}  {result.expected:<22} {result.actual:<22} "
            f"{result.difference:>10}  {result.tolerance:<9} {result.status}"
        )
    verdict = "PASS" if report.passed else "FAIL"
    lines.append(
        f"   {verdict}: {counts['PASS']} pass, {counts['FAIL']} fail, {counts['MISSING']} missing"
        f" of {len(report.results)} compared fields"
    )
    return "\n".join(lines)


def main(argv: Sequence[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description=__doc__.split("\n\n", 1)[0])
    parser.add_argument("files", nargs="*", type=Path, help="reference chart JSON files")
    parser.add_argument("--json", type=Path, help="also write the full report as JSON")
    args = parser.parse_args(argv)
    try:
        paths = list(args.files) or reference_files(find_reference_dir())
        references = [(path, load_reference(path)) for path in paths]
    except ReferenceFileError as error:
        print(f"invalid reference: {error}", file=sys.stderr)
        return 2
    if not references:
        print("no reference charts found", file=sys.stderr)
        return 2
    try:
        reports = [compare(reference, path) for path, reference in references]
    except ReferenceFileError as error:
        print(f"invalid reference: {error}", file=sys.stderr)
        return 2
    for report in reports:
        print(render(report))
        print()
    independent = [report for report in reports if report.independent]
    print(
        f"{sum(report.passed for report in reports)}/{len(reports)} charts pass; "
        f"{len(independent)} independent reference chart(s)"
        + ("" if independent else " (none yet: open item 5 stays open)")
    )
    if args.json:
        args.json.write_text(
            json.dumps(
                [
                    {**asdict(report), "passed": report.passed, "counts": report.counts()}
                    for report in reports
                ],
                indent=2,
                ensure_ascii=False,
            )
            + "\n",
            encoding="utf-8",
        )
    return 0 if all(report.passed for report in reports) else 1


if __name__ == "__main__":
    sys.exit(main())
