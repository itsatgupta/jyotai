"""NEXT-V180: the owner's sign-off sheet for the "In short" summaries and the brand's new texts.

``python -m astrologer.knowledge.in_short_review --write ../../docs/review/in-short-sheet.md``
renders it.  Every text is listed in English and Hindi as the app uses it; the examples are made
by the app's own code from a synthetic birth.  ``--apply SHEET --approved-on YYYY-MM-DD`` records
the ticked parts in the Hindi texts' record (``knowledge.hindi_review``), each text bound to its
SHA-256: only texts listed on this sheet are recorded, so a text of the same section that is not
here stays a draft (NEXT-V181)."""

import argparse
import json
from collections.abc import Sequence
from datetime import UTC, date, datetime, time
from pathlib import Path
from typing import Final

from astrologer.application.dasha_timeline import build_dasha_timeline
from astrologer.application.in_short import (
    chart_in_short,
    dasha_in_short,
    house_lords_in_short,
    yogas_in_short,
)
from astrologer.application.yogas import build_yogas
from astrologer.astrology.chart import ChartEngine
from astrologer.astrology.dasha import VimshottariDashaEngine
from astrologer.astrology.swiss_ephemeris import SwissEphemerisProvider
from astrologer.birth.models import BirthInput
from astrologer.knowledge import hindi_review
from astrologer.localization import texts_in_short, texts_pdf
from astrologer.localization.localize import localize_payload
from astrologer.localization.terms import TOPICS

WEB_HINDI: Final = Path(__file__).parents[5] / "apps" / "web" / "src" / "lib" / "hindi.ts"
_WEB_ONLY: Final = (
    "Evidence-based horoscope calculations",
    "With an astro consultant",
    "AstroAtul poster: Know your future path. Consult personally. Every query answered.",
)
_BIRTH: Final = BirthInput(
    birth_date=date(1990, 5, 15),
    birth_time=time(10, 30),
    timezone="Asia/Kolkata",
    latitude=28.6139,
    longitude=77.209,
)


def _cell(text: str) -> str:
    return text.replace("|", "\\|")


def web_hindi(english: str) -> str:
    """The web dictionary's Hindi of ``english`` (one entry a line)."""
    key = f"  {json.dumps(english, ensure_ascii=False)}: "
    for line in WEB_HINDI.read_text().splitlines():
        if line.startswith(key):
            return str(json.loads(line.removeprefix(key).rstrip().removesuffix(",")))
    raise KeyError(english)


def _table(rows: Sequence[tuple[str, str]]) -> list[str]:
    return [
        "| # | English | Hindi |",
        "| --- | --- | --- |",
        *(f"| {n} | {_cell(en)} | {_cell(hi)} |" for n, (en, hi) in enumerate(rows, 1)),
    ]


def _examples() -> list[tuple[str, tuple[str, ...]]]:
    chart = ChartEngine(SwissEphemerisProvider()).calculate(_BIRTH)
    timeline = build_dasha_timeline(
        chart, VimshottariDashaEngine(), datetime(2026, 12, 29, tzinfo=UTC)
    )
    yogas = build_yogas(chart, include_panel=False)
    return [
        ("The birth chart", chart_in_short(chart)),
        ("The Dasha timeline", dasha_in_short(timeline)),
        ("Yogas", yogas_in_short([yoga.name for yoga in yogas.yogas], yogas.readings)),
        ("House lords, with no reading to show", house_lords_in_short([[] for _ in range(12)])),
    ]


Pair = tuple[str, str]


def parts() -> dict[str, list[Pair]]:
    """The texts of each part, as listed."""
    return {
        "A": [(text[0], text[1]) for text in texts_in_short.TEXTS],
        "B": list(TOPICS.items()),
        "C": [
            *((text[0], text[1]) for text in texts_pdf.V180_TEXTS),
            *((english, web_hindi(english)) for english in _WEB_ONLY),
        ],
    }


def _status(part: str, texts: Sequence[Pair], record: Path) -> str:
    """The dates the owner approved every text of ``part``, or the line to tick."""
    given = hindi_review.approvals(record)
    days: set[str] = set()
    for text in texts:
        found = [
            day
            for section in hindi_review.sections()
            if (day := hindi_review.covered_on(section.section_id, text, given)) is not None
        ]
        if not found:
            return f"- [ ] Approve Part {part} as written"
        days.add(min(found))
    return f"Approved by the owner on {max(days)} as written; not independently certified."


def apply_sheet(sheet: str, approved: date, record: Path = hindi_review.RECORD) -> list[str]:
    """Record the texts of every ticked part; returns the parts recorded."""
    ticked = [part for part in parts() if f"- [x] Approve Part {part} as written" in sheet]
    texts = {text for part in ticked for text in parts()[part]}
    hindi_review.record_texts(texts, approved, record=record)
    return ticked


def render(record: Path = hindi_review.RECORD) -> str:
    listed = parts()
    summaries, brand = listed["A"], listed["C"]
    status = {part: _status(part, texts, record) for part, texts in listed.items()}
    waiting = any(line.startswith("- [ ]") for line in status.values())
    lines = [
        '# "In short" and the brand\'s new texts: owner sign-off',
        "",
        "Generated by `cd apps/api && uv run python -m astrologer.knowledge.in_short_review "
        "--write ../../docs/review/in-short-sheet.md` (NEXT-V180). Every text here is in use; "
        "written with AI in the development session, not while a reader waits.",
        "",
        (
            "To approve, tick a part or reply with its letter; engineering records it with "
            "`--apply` and the date. To change a text, reply with its part and number."
            if waiting
            else "The owner has approved every part as written; nothing here waits for a tick."
        )
        + " The Hindi is also listed for its own record in `hindi-texts-review.md` (H1 and H8).",
        "",
        "## How a summary is made",
        "",
        "- Two to four fixed sentences (Part A), filled with facts the section already shows.",
        "- No language model, no new meaning, no prediction and no ranking. The only dates are the "
        "Dasha and transit dates the section shows.",
        '- "Speaks of" names subjects from Part B only. A subject is named when one of its words '
        "stands in an approved reading shown in that section, in a clause that affirms something. "
        'A clause with "not", "no", "without" or the like names nothing.',
        "- Subjects keep the order the readings have. At most five are named; then the sentence "
        'says "among other subjects".',
        "- A summary with a sentence that fails a wording guard is not shown.",
        "",
        "## Examples (a synthetic birth)",
        "",
    ]
    for title, sentences in _examples():
        hindi, _ = localize_payload({"in_short": list(sentences)})
        lines += [
            f"**{title}**",
            "",
            f"> {' '.join(sentences)}",
            ">",
            f"> {' '.join(hindi['in_short'])}",
            "",
        ]
    lines += [
        f"## Part A. The sentences ({len(summaries)})",
        "",
        "`{S}` is a sign, `{P}` a planet, `{D}` a date, `{N}` and `{NUM}` numbers, `{DOM}` an area "
        "of life, `{TP}` and `{TM}` subjects of Part B, `{YL}` yoga names, `{VL}` signs with their "
        "divisional charts. The Hindi numbers each one (`{S1}`).",
        "",
        *_table(summaries),
        "",
        status["A"],
        "",
        f"## Part B. The subjects ({len(TOPICS)})",
        "",
        *_table(list(TOPICS.items())),
        "",
        status["B"],
        "",
        f"## Part C. The tagline, the PDF's cover and the personal consultation ({len(brand)})",
        "",
        *_table(brand),
        "",
        status["C"],
        "",
    ]
    return "\n".join(lines)


def main(argv: Sequence[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--write", type=Path, help="render the sheet to this path")
    parser.add_argument("--apply", type=Path, help="record the ticks of this sheet")
    parser.add_argument("--approved-on", type=date.fromisoformat, help="the approval date")
    args = parser.parse_args(argv)
    if args.apply:
        if not args.approved_on:
            parser.error("--apply needs --approved-on YYYY-MM-DD")
        print(json.dumps({"approved": apply_sheet(args.apply.read_text(), args.approved_on)}))
    if args.write:
        args.write.write_text(render())
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
