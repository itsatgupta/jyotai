"""NEXT-LAUNCH-02 (open item 5): the calculation cross-check harness.

The shipped example's values come from JyotAI itself, so it must pass; perturbed copies show
that a difference beyond the stated tolerance is reported as FAIL.  Synthetic births only.
"""

import json
from decimal import Decimal
from pathlib import Path

import pytest

from astrologer.validation.crosscheck import (
    ReferenceChart,
    ReferenceFileError,
    compare,
    find_reference_dir,
    format_longitude,
    load_reference,
    main,
    parse_longitude,
    reference_files,
)

REFERENCE_DIR = Path(__file__).resolve().parents[3] / "docs" / "validation" / "reference"
EXAMPLE = REFERENCE_DIR / "synthetic-example-01.json"
TEMPLATE = REFERENCE_DIR / "_template.json"


def _raw() -> dict[str, object]:
    return json.loads(EXAMPLE.read_text(encoding="utf-8"))  # type: ignore[no-any-return]


def _write(tmp_path: Path, data: dict[str, object], name: str = "chart.json") -> Path:
    path = tmp_path / name
    path.write_text(json.dumps(data), encoding="utf-8")
    return path


def _statuses(data: dict[str, object]) -> dict[str, str]:
    report = compare(ReferenceChart.model_validate(data))
    return {result.field: result.status for result in report.results}


def test_example_passes_every_field_and_is_marked_not_independent() -> None:
    report = compare(load_reference(EXAMPLE), EXAMPLE)
    assert report.passed
    assert report.independent is False
    counts = report.counts()
    assert counts == {"PASS": 104, "FAIL": 0, "MISSING": 0}
    fields = {result.field for result in report.results}
    assert {"D1 lagna longitude", "D1 moon nakshatra", "D9 lagna sign", "D10 sun sign"} <= fields
    assert "Vimshottari MD moon start" in fields
    assert "Vimshottari AD mars/venus end" in fields


def test_reference_dir_lists_the_example_and_skips_the_template() -> None:
    files = reference_files(REFERENCE_DIR)
    assert EXAMPLE in files
    assert TEMPLATE not in files
    assert find_reference_dir(Path(__file__).parent) == REFERENCE_DIR.resolve()


def _longitude_shift(data: dict[str, object], body: str, arcminutes: Decimal) -> None:
    point = data["expected"]["d1"][body]  # type: ignore[index]
    shifted = (parse_longitude(point["longitude"]) + arcminutes / 60) % 360
    point["longitude"] = format_longitude(shifted)


@pytest.mark.parametrize(
    ("shift", "status"), [("0.5", "PASS"), ("-0.9", "PASS"), ("2", "FAIL"), ("-1.5", "FAIL")]
)
def test_longitude_tolerance_is_one_arcminute(shift: str, status: str) -> None:
    data = _raw()
    _longitude_shift(data, "saturn", Decimal(shift))
    assert _statuses(data)["D1 saturn longitude"] == status


def test_longitude_tolerance_is_configurable() -> None:
    data = _raw()
    _longitude_shift(data, "moon", Decimal("2"))
    data["tolerances"] = {"longitude_arcminutes": 3, "dasha_days": 1}
    assert _statuses(data)["D1 moon longitude"] == "PASS"


@pytest.mark.parametrize(
    ("date", "status"), [("1994-04-10", "PASS"), ("1994-04-08", "PASS"), ("1994-04-12", "FAIL")]
)
def test_dasha_tolerance_is_one_day(date: str, status: str) -> None:
    data = _raw()
    mahadashas = data["expected"]["vimshottari"]["mahadashas"]  # type: ignore[index]
    row = next(item for item in mahadashas if item["lord"] == "mars")
    assert row["start"] == "1994-04-09"
    row["start"] = date
    assert _statuses(data)["Vimshottari MD mars start"] == status


def test_dasha_dates_with_time_are_compared_in_days() -> None:
    data = _raw()
    mahadashas = data["expected"]["vimshottari"]["mahadashas"]  # type: ignore[index]
    row = next(item for item in mahadashas if item["lord"] == "mars")
    row["start"] = "1994-04-11T12:00:00+05:30"
    report = compare(ReferenceChart.model_validate(data))
    result = next(item for item in report.results if item.field == "Vimshottari MD mars start")
    assert result.status == "FAIL"
    assert result.difference.endswith(" d")


def test_wrong_sign_nakshatra_and_varga_fail() -> None:
    data = _raw()
    expected = data["expected"]
    expected["d1"]["moon"]["nakshatra"] = "mrigashirsha"  # type: ignore[index]
    expected["d9"]["sun"] = "Le"  # type: ignore[index]
    expected["d10"]["lagna"] = "aries"  # type: ignore[index]
    statuses = _statuses(data)
    assert statuses["D1 moon nakshatra"] == "FAIL"
    assert statuses["D9 sun sign"] == "FAIL"
    assert statuses["D10 lagna sign"] == "FAIL"
    assert statuses["D1 moon longitude"] == "PASS"


@pytest.mark.parametrize(
    ("text", "sign", "expected"),
    [
        ("17 Ar 23' 45.67\"", None, Decimal("17") + Decimal(23) / 60 + Decimal("45.67") / 3600),
        ("05 Pi 00' 00\"", None, Decimal("335")),
        ("17°23′45″ Taurus", None, Decimal("47") + Decimal(23) / 60 + Decimal(45) / 3600),
        ("12 34", "leo", Decimal("132") + Decimal(34) / 60),
    ],
)
def test_parse_longitude_formats(text: str, sign: str | None, expected: Decimal) -> None:
    assert parse_longitude(text, sign) == expected


def test_parse_longitude_accepts_absolute_numbers_and_rejects_nonsense() -> None:
    assert parse_longitude(123.5) == Decimal("123.5")
    for bad in ("31 Ar 00' 00\"", "10 Xx 00' 00\"", "ten degrees", "12 34"):
        with pytest.raises(ReferenceFileError):
            parse_longitude(bad)
    with pytest.raises(ReferenceFileError):
        parse_longitude(360)


def test_longitude_difference_wraps_around_zero_aries() -> None:
    from astrologer.validation.crosscheck import _angular_arcminutes

    assert _angular_arcminutes(Decimal("359.99"), Decimal("0.01")) == Decimal("1.20")
    assert _angular_arcminutes(Decimal("0.01"), Decimal("359.99")) == Decimal("-1.20")
    assert _angular_arcminutes(Decimal("10"), Decimal("200")) == Decimal(-170 * 60)
    data = _raw()
    data["expected"] = {"d1": {"lagna": {"longitude": 359.995}}}
    report = compare(ReferenceChart.model_validate(data))
    # Not near 0° Aries, so it fails; the point is that a wrap never reports ~21,600′.
    difference = report.results[0].difference
    assert abs(Decimal(difference.rstrip("′"))) <= Decimal(180 * 60)


def test_only_synthetic_births_and_no_unknown_keys() -> None:
    data = _raw()
    data["synthetic"] = False
    with pytest.raises(ValueError, match="synthetic"):
        ReferenceChart.model_validate(data)
    data = _raw()
    data["notes"] = "extra"
    with pytest.raises(ValueError):
        ReferenceChart.model_validate(data)


def test_cli_exit_codes_and_json_report(tmp_path: Path, capsys: pytest.CaptureFixture[str]) -> None:
    out = tmp_path / "report.json"
    assert main([str(EXAMPLE), "--json", str(out)]) == 0
    report = json.loads(out.read_text(encoding="utf-8"))
    assert report[0]["passed"] is True
    assert report[0]["counts"] == {"PASS": 104, "FAIL": 0, "MISSING": 0}
    assert "none yet: open item 5 stays open" in capsys.readouterr().out

    data = _raw()
    _longitude_shift(data, "mars", Decimal("5"))
    assert main([str(_write(tmp_path, data))]) == 1
    assert "D1 mars longitude" in capsys.readouterr().out

    bad = _raw()
    bad["schema"] = "something-else"
    assert main([str(_write(tmp_path, bad, "bad.json"))]) == 2
    assert main([str(TEMPLATE)]) == 2  # placeholders are not a chart


def test_independent_reference_is_counted(
    tmp_path: Path, capsys: pytest.CaptureFixture[str]
) -> None:
    data = _raw()
    data["source"]["independent"] = True  # type: ignore[index]
    assert main([str(_write(tmp_path, data))]) == 0
    assert "1 independent reference chart(s)" in capsys.readouterr().out
