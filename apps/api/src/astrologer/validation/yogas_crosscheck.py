"""NEXT-YOGAS-01: cross-check of the yoga detection against published examples, one per type.

Each case is a **synthetic** birth (a date and time at New Delhi, chosen by a search over dates so
that its D1 has the configuration a published example states; no real person's chart) and the
example it is checked against: the page, its own words, and what JyotAI must find.  Where no
published worked example was found (Dhana yoga as the owner's brief defines it), the case says so
and checks the configuration against a published rule statement instead.

Run: ``cd apps/api && uv run python -m astrologer.validation.yogas_crosscheck`` (prints the table
recorded in ``docs/validation/YOGAS-CROSSCHECK.md``).  Tested in ``tests/test_yogas_01.py``.
"""

import sys
from collections.abc import Sequence
from dataclasses import dataclass
from typing import Final, Literal

from astrologer.application.yogas import NAMES, _met
from astrologer.astrology.chart import Chart, ChartEngine
from astrologer.astrology.swiss_ephemeris import SwissEphemerisProvider
from astrologer.astrology.yogas import YogaFact, detect_yogas
from astrologer.birth.models import BirthInput

Basis = Literal["worked example", "diagram", "rule statement", "verse"]


@dataclass(frozen=True)
class CrossCheckCase:
    case_id: str
    yoga_type: str
    basis: Basis
    source: str
    url: str
    quote: str
    configuration: str
    birth: tuple[str, str]  # (date, time) at New Delhi, Asia/Kolkata
    expect_yoga_ids: tuple[str, ...]
    expect_absent: tuple[str, ...] = ()
    expect_houses: dict[str, tuple[int, ...]] | None = None
    note: str = ""


DELHI: Final = {"timezone": "Asia/Kolkata", "latitude": 28.61, "longitude": 77.21}
CASES: Final[tuple[CrossCheckCase, ...]] = (
    CrossCheckCase(
        case_id="XC1",
        yoga_type="Raja yoga",
        basis="verse",
        source="BPHS, the Hindi edition JyotAI uses, राजयोगादिफलाध्यायः vv. 27-28, PDF p. 219",
        url="the project's PDF (SHA-256 d333ebe1…6108)",
        quote=(
            "केन्द्रधर्मेशयोर्योगे राजा वै राजवन्दितः॥२७॥ धर्मकर्माधिपौ चैव व्यत्यये तावुभौ "
            "स्थितौ। ... (Hindi: धर्मेश कर्म में और कर्मेश धर्म भाव में अथवा एकत्र युक्त हों ...)"
        ),
        configuration=(
            "The 9th lord in the 10th and the 10th lord in the 9th (v.28's exchange); the 10th "
            "lord is a kendra lord and the 9th lord a trikona lord (v.27)."
        ),
        birth=("1990-07-21", "14:00:00"),
        expect_yoga_ids=("raja:moon+mercury",),
        expect_houses={"raja:moon+mercury": (9, 10)},
        note="Libra Lagna: Mercury (9th lord) in Cancer, the 10th; the Moon (10th lord) in "
        "Gemini, the 9th.",
    ),
    CrossCheckCase(
        case_id="XC2",
        yoga_type="Dhana yoga",
        basis="rule statement",
        source="Dekho Panchang, 'Dhana Yoga' (learn page)",
        url="https://dekhopanchang.com/en/learn/yoga/dhana_yoga",
        quote=(
            "Lords of 2nd, 5th, 9th, and 11th houses in mutual relationship (conjunction, aspect, "
            "or exchange)"
        ),
        configuration="The 2nd lord and the 9th lord in one sign.",
        birth=("1990-01-01", "08:00:00"),
        expect_yoga_ids=("dhana:sun+saturn",),
        expect_houses={"dhana:sun+saturn": (2, 9)},
        note=(
            "No published worked example of Dhana yoga as the owner's brief defines it (2nd or "
            "11th lord with the 1st, 5th or 9th lord) was found (Wikipedia, aaps.space, Dekho "
            "Panchang and OnlineJyotish give rules only). This page's rule (2nd, 5th, 9th, 11th "
            "lords) differs from the brief's; a 2nd lord with a 9th lord meets both. Sagittarius "
            "Lagna: Saturn (2nd lord) with the Sun (9th lord) in Sagittarius, the 1st."
        ),
    ),
    CrossCheckCase(
        case_id="XC3",
        yoga_type="Gajakesari yoga",
        basis="worked example",
        source="AstroMedha, 'Do I have Gajakesari yoga?'",
        url="https://astromedha.in/insights/vedic/do-i-have-gajakesari-yoga",
        quote=(
            "If the Moon is in Pisces and Jupiter is in Gemini, you count Pisces 1, Aries 2, "
            "Taurus 3, Gemini 4. ... Those four are the kendras."
        ),
        configuration="The Moon in Pisces and Jupiter in Gemini, the 4th sign from the Moon.",
        birth=("1990-01-04", "00:00:00"),
        expect_yoga_ids=("gajakesari:jupiter+moon",),
    ),
    CrossCheckCase(
        case_id="XC4",
        yoga_type="Budhaditya yoga",
        basis="diagram",
        source="Dekho Panchang, 'Budhaditya Yoga' (learn page)",
        url="https://dekhopanchang.com/en/learn/yoga/budhaditya",
        quote=(
            "Sun and Mercury conjunct in the same house; diagram text '1SuMe23456789101112', "
            "captioned 'Aries Lagna example — actual positions will vary'"
        ),
        configuration=(
            "Aries Lagna, the Sun and Mercury in the 1st (Aries): engineering's reading of the "
            "diagram's layout; the page's prose names no house."
        ),
        birth=("1990-04-16", "06:00:00"),
        expect_yoga_ids=("budhaditya:sun+mercury",),
        expect_houses={"budhaditya:sun+mercury": (1,)},
    ),
    CrossCheckCase(
        case_id="XC5",
        yoga_type="Pancha Mahapurusha yoga (Hamsa)",
        basis="worked example",
        source="AstroMedha, 'Pancha Mahapurusha: Hamsa yoga'",
        url="https://astromedha.in/insights/vedic/pancha-mahapurusha-hamsa-yoga",
        quote=(
            "If Jupiter sits in Cancer in the 4th house, or in Sagittarius in the 10th, or in "
            "Pisces in the 1st, those are textbook formations."
        ),
        configuration="Jupiter in Cancer in the 4th (so an Aries Lagna).",
        birth=("1990-07-21", "00:00:00"),
        expect_yoga_ids=("hamsa:jupiter",),
        expect_houses={"hamsa:jupiter": (4,)},
    ),
    CrossCheckCase(
        case_id="XC5n",
        yoga_type="Pancha Mahapurusha yoga (Hamsa), the page's non-example",
        basis="worked example",
        source="AstroMedha, 'Pancha Mahapurusha: Hamsa yoga'",
        url="https://astromedha.in/insights/vedic/pancha-mahapurusha-hamsa-yoga",
        quote="A Jupiter in Gemini in the 1st house ... does not constitute this yoga.",
        configuration="Jupiter in Gemini in the 1st (so a Gemini Lagna): no Hamsa yoga.",
        birth=("1990-01-01", "18:00:00"),
        expect_yoga_ids=(),
        expect_absent=("hamsa:jupiter",),
    ),
    CrossCheckCase(
        case_id="XC6",
        yoga_type="Neecha Bhanga Raja yoga",
        basis="worked example",
        source="The Vedic Horoscope, 'Neechabhanga Raj Yoga: in depth review'",
        url="https://www.thevedichoroscope.com/yoga/neechabhanga-yoga-raj-yoga",
        quote=(
            "For example, Mars is debilitated which means Mars is in the Cancer sign. ... Now "
            "Mars gets exalted in the sign of Capricorn whose lord is Saturn."
        ),
        configuration=(
            "Mars in Cancer, and Saturn (the lord of Mars's exaltation sign) in a kendra from "
            "the Lagna."
        ),
        birth=("1991-05-17", "00:00:00"),
        expect_yoga_ids=("neecha_bhanga_raja:mars",),
        note="Capricorn Lagna: Mars in Cancer (the 7th), Saturn in Capricorn (the 1st).",
    ),
    CrossCheckCase(
        case_id="XC7",
        yoga_type="Viparita Raja yoga (Harsha, Sarala)",
        basis="diagram",
        source="Dekho Panchang, 'Viparita Raja Yoga' (learn page)",
        url="https://dekhopanchang.com/en/learn/yoga/viparita_raja",
        quote=(
            "Harsha (6th lord in 8th/12th), Sarala (8th lord in 6th/12th), and Vimala (12th lord "
            "in 6th/8th); diagram text '12345678Me9101112Ma', captioned 'Aries Lagna example'"
        ),
        configuration=(
            "Aries Lagna, Mercury (the 6th lord) in the 8th and Mars (the 8th lord) in the 12th: "
            "engineering's reading of the diagram's layout."
        ),
        birth=("2020-11-28", "15:00:00"),
        expect_yoga_ids=("harsha:mercury", "sarala:mars"),
        expect_houses={"harsha:mercury": (6, 8), "sarala:mars": (8, 12)},
        note=(
            "The page's Harsha leaves out the 6th lord in the 6th, which Phaladeepika 6.57 (and "
            "JyotAI) count; this case does not depend on it."
        ),
    ),
)


@dataclass(frozen=True)
class CrossCheckResult:
    case: CrossCheckCase
    found: tuple[YogaFact, ...]
    passed: bool
    problems: tuple[str, ...]


def chart_for(case: CrossCheckCase) -> Chart:
    day, time = case.birth
    birth = BirthInput.model_validate({"birth_date": day, "birth_time": time, **DELHI})
    return ChartEngine(SwissEphemerisProvider()).calculate(birth)


def check(case: CrossCheckCase, chart: Chart | None = None) -> CrossCheckResult:
    facts = detect_yogas(chart if chart is not None else chart_for(case))
    by_id = {fact.yoga_id: fact for fact in facts}
    problems = [f"missing {yoga_id}" for yoga_id in case.expect_yoga_ids if yoga_id not in by_id]
    problems += [f"present {yoga_id}" for yoga_id in case.expect_absent if yoga_id in by_id]
    for yoga_id, houses in (case.expect_houses or {}).items():
        fact = by_id.get(yoga_id)
        if fact is not None and not set(houses) <= set(fact.houses):
            problems.append(f"{yoga_id} houses {fact.houses} lack {houses}")
    found = tuple(by_id[yoga_id] for yoga_id in case.expect_yoga_ids if yoga_id in by_id)
    return CrossCheckResult(case=case, found=found, passed=not problems, problems=tuple(problems))


def run(cases: Sequence[CrossCheckCase] = CASES) -> list[CrossCheckResult]:
    return [check(case) for case in cases]


def render(results: Sequence[CrossCheckResult]) -> str:
    lines = [
        "| Case | Type | Basis | Synthetic birth (New Delhi) | Expected | JyotAI found | Result |",
        "| --- | --- | --- | --- | --- | --- | --- |",
    ]
    for result in results:
        case = result.case
        expected = ", ".join(case.expect_yoga_ids) or f"no {', '.join(case.expect_absent)}"
        found = (
            "; ".join(f"{NAMES[fact.kind]}: {_met(fact)}" for fact in result.found)
            if result.found
            else ("none of " + ", ".join(case.expect_absent) if case.expect_absent else "-")
        )
        lines.append(
            f"| {case.case_id} | {case.yoga_type} | {case.basis} | {case.birth[0]} "
            f"{case.birth[1][:5]} | {expected} | {found} | "
            f"{'PASS' if result.passed else 'FAIL: ' + '; '.join(result.problems)} |"
        )
    passed = sum(result.passed for result in results)
    lines += ["", f"{passed} of {len(results)} cases pass."]
    return "\n".join(lines)


def main() -> int:
    results = run()
    print(render(results))
    return 0 if all(result.passed for result in results) else 1


if __name__ == "__main__":
    sys.exit(main())
