"""NEXT-TRANSITS-01: the review pack for transits and combustion, for Pandit Shastri.

``--write PATH`` renders ``docs/review/transit-review-pack.md`` from the code itself (so the pack
never differs from what the app calculates and holds): how JyotAI calculates combustion and
transits, each with its source and a question (Part 1), and the twenty-four readings of
Saturn's and Jupiter's transits from the Moon (``knowledge.transit_interpretation``) with each
reading's verse, what was left out, and Approve / Approve with my edit / Hold / Reject (Part 2).

``--apply PATH --approved-on YYYY-MM-DD [--channel TEXT]`` records his ticks on the readings as
the yoga pack does: "Approve" -> ``REVIEWER_APPROVED``; "Approve with my edit" -> the edited text
(it must pass the transit reading guard, else it is refused and named); "Hold" -> ``HELD``;
"Reject" -> ``REJECTED``.  Since NEXT-V1-ENABLE-ALL the readings are shown on the owner's
approval with his review pending; only his verdict makes one "Reviewed by Pandit Shastri".

``--pdf`` prints the pack to ``docs/review/transit-review-pack.pdf`` (local headless Chrome) and
copies it to ``~/Desktop/jyotai-review/transit-pack.pdf``.
"""

import argparse
import json
import re
import shutil
import subprocess
import sys
from collections.abc import Sequence
from datetime import date
from pathlib import Path
from typing import Final

from astrologer.application.transits import (
    MOON_LINE,
    SADE_SATI_LINE,
    VERDICT_LINE,
)
from astrologer.astrology.combustion import (
    COMBUSTION_ORBS,
    COMBUSTION_SOURCE_URLS,
    COMBUSTION_SOURCE_WORK,
    COMBUSTION_SOURCES,
    RETROGRADE_ORBS,
)
from astrologer.composition.transit_guard import transit_reading_violation
from astrologer.knowledge.owner_approval import OPEN_FOR_REVIEW, status_counts
from astrologer.knowledge.reviewer_identity import REVIEWER_NAME
from astrologer.knowledge.transit_interpretation import (
    CORPUS_FILE,
    SOURCE_NOTE,
    TRANSIT_SOURCES,
    ReviewerApproval,
    TransitInterpretationCorpus,
    TransitReading,
    active_transit_interpretation,
)

API_DATA: Final = Path(__file__).resolve().parent / "data"
PACK_PDF: Final = Path("docs/review/transit-review-pack.pdf")
DESKTOP_PDF: Final = Path.home() / "Desktop" / "jyotai-review" / "transit-pack.pdf"
_DEFAULT_CHANNEL: Final = "written verdicts relayed by the project owner"
CROSSCHECK_DOC: Final = "docs/validation/TRANSITS-CROSSCHECK.md"

QUESTIONS: Final[tuple[tuple[str, str, str], ...]] = (
    (
        "Combustion orbs",
        "JyotAI calls a planet combust when it is closer to the Sun than its orb: the Moon 12, "
        "Mars 17, Mercury 14 (12 when retrograde), Jupiter 11, Venus 10 (8 when retrograde), "
        "Saturn 15 degrees, the Surya Siddhanta's numbers (quoted below). The text's degrees are "
        "degrees of time (kālāṃśa); JyotAI measures the distance in sidereal longitude, and a "
        "distance exactly equal to the orb is not combust.",
        "Are these the orbs your tradition uses? Is longitude right for degrees of time? Should "
        "the smaller orbs of Mercury and Venus apply whenever they are retrograde? Should the "
        "Moon be called combust at all?",
    ),
    (
        "Combustion in Gajakesari yoga",
        "JyotAI now checks the second clause of अनेकयोगाध्यायः v.1 (the yoga pack, 1.3): the Moon "
        "aspected by Venus, Jupiter and Mercury, none of them debilitated or combust. The "
        "edition's Hindi names all three (शुक्र, गुरु और बुध से), so JyotAI requires all three, and "
        "counts an aspect by the same seven-planet drishti as everywhere (a planet in the Moon's "
        "own sign is not aspecting it). In ten years of synthetic births at noon (1990-1999) this "
        "clause held on 8 days, and on 3 of them alone.",
        "Is 'all three' right, or does any one of them suffice? Does a planet in the Moon's sign "
        "count? Should the 'and the like' (आदि) of the Hindi add any other condition?",
    ),
    (
        "Transits from the Lagna and from the Moon",
        "For any date, JyotAI shows each planet's sidereal sign and the house that sign is counted "
        "from the natal Lagna and from the natal Moon's sign (whole signs, the starting sign "
        "being the 1st), with the dates it entered the sign and leaves it. Phaladeepika 26.1 "
        "counts transits from the Moon.",
        "Is it right to show the count from the Lagna as well, or only from the Moon? Should a "
        "planet's degree within the sign matter for when its transit applies?",
    ),
    (
        "Saturn from the Moon (Sade Sati, Dhaiya)",
        "JyotAI shows Saturn's sign from the Moon for every date as a plain fact ("
        + MOON_LINE.format(
            planet="Saturn", moon_house="12th", entered_on="<date>", leaves_on="<date>"
        )
        + '), never "Sade Sati dosha", a warning, fear wording or a remedy. Asked "Am I in Sade '
        'Sati?", it replies with that fact and one neutral sentence: "Tradition names Saturn\'s '
        'passage through the 12th, 1st and 2nd signs from the Moon "Sade Sati", and through the '
        '4th or the 8th "Dhaiya"; JyotAI shows it as a calculated fact, with no verdict ...".',
        "Is that sentence accurate, and acceptable to show? Should Sade Sati be dated by the "
        "sign (as JyotAI does) or by Saturn's distance from the natal Moon's degree?",
    ),
    (
        "Vedha",
        "Phaladeepika 26.5 and 26.7 make a transit's result depend on vedha (a planet in the "
        "corresponding place). JyotAI does not check vedha.",
        "Should a reading be shown only when no vedha applies, and with which pairs of places?",
    ),
    (
        "Readings whose verse is fear-based",
        "Where the verse's result for a place is about illness, death, loss or the like, the "
        "draft reading names only the area it concerns and says JyotAI does not restate it; "
        "the words left out are listed under each reading.",
        "Is that acceptable, or would you word those places differently?",
    ),
    (
        "The other planets",
        "Readings are drafted only for Saturn and Jupiter. Phaladeepika 26 gives results for "
        "every planet.",
        "Should readings be drafted for the Sun, the Moon, Mars, Mercury, Venus, Rahu and Ketu "
        "too?",
    ),
)


def _source_block(source_id: str) -> list[str]:
    source = TRANSIT_SOURCES[source_id]
    lines = [f"- **{source.cite}**, {source.locator} ({source.url}):", "", f"> {source.quote}", ""]
    if source.note:
        lines += [f"Note: {source.note}", ""]
    return lines


def render(corpus: TransitInterpretationCorpus) -> str:
    """The review pack as Markdown."""
    statuses = [reading.status for reading in corpus.readings]
    orbs = ", ".join(
        f"{body.value.title()} {orb}"
        + (f" ({RETROGRADE_ORBS[body]} when retrograde)" if body in RETROGRADE_ORBS else "")
        for body, orb in COMBUSTION_ORBS.items()
    )
    lines = [
        "# Transits and combustion: review pack for Pandit Shastri",
        "",
        "Generated by `cd apps/api && uv run python -m astrologer.knowledge.transit_review_pack "
        "--write ../../docs/review/transit-review-pack.md` (NEXT-TRANSITS-01, 2026-12-20); "
        "printable copy `docs/review/transit-review-pack.pdf` (`--pdf`).",
        "",
        'JyotAI now shows, for any date, where each planet is moving ("Transits now"): its sign, '
        "the house that sign is counted from the Lagna and from the Moon, and the dates it "
        "entered the sign and leaves it, Saturn and Jupiter first; and whether each planet of "
        "the birth chart is combust. These are calculated facts. JyotAI gives no verdict on any "
        "transit, no warning and no remedy. It also shows the readings in Part 2: "
        "they carry the label \"Owner-approved; Pandit Shastri's review pending\" (the owner's "
        "decision of 2026-12-23). Your verdict on each is still needed: approve, edit, hold or "
        "reject.",
        "",
        f"- Readings `{corpus.release_id}`: {len(corpus.readings)} records; "
        f"{status_counts(statuses)}.",
        "- Calculation: `gochara-v1` (`apps/api/src/astrologer/astrology/gochara.py`): sidereal, "
        "Lahiri, the Swiss Ephemeris, true nodes; each sign change found to the second. "
        "Combustion: `combustion-v1` (`astrology/combustion.py`): " + orbs + " degrees.",
        f"- Cross-check: Saturn's and Jupiter's sign changes 2025-2030 against Drik Panchang "
        f"(sidereal, New Delhi times): `{CROSSCHECK_DOC}`.",
        f"- Phaladeepika was read online on 2026-12-20; {SOURCE_NOTE}",
        "",
        "## How to review",
        "",
        "1. **Part 1**: read each point and its source, and write your answer after "
        "`Your answer:`. A calculation changes only with the owner's decision and a new "
        "benchmark.",
        "2. **Part 2**: for each reading, tick exactly one box: `Approve`; `Approve with my edit` "
        "and write your text after `Edit:` on the same line (it must pass the same guards: no "
        "warning, fear, remedy or certainty word, and no verdict word such as good or bad); "
        "`Hold`; or `Reject`.",
        "3. Hand the pack back to the owner with the date.",
        "",
        "## Part 1. How JyotAI calculates combustion and transits",
        "",
    ]
    for index, (title, how, question) in enumerate(QUESTIONS, 1):
        lines += [f"### 1.{index}. {title}", "", how, ""]
        if index == 1:
            lines += [
                f"Source: **{COMBUSTION_SOURCE_WORK}** ({', '.join(COMBUSTION_SOURCE_URLS)}):",
                "",
            ]
            lines += [f"> ({verse}) {words}" + "\n>" for verse, words in COMBUSTION_SOURCES]
            lines[-1] = lines[-1].removesuffix("\n>")
            lines.append("")
        if index == 3:
            lines += ["Source:", "", *_source_block("phaladeepika.26.1")]
        if index == 4:
            lines += ["Source (a general sloka, not shown or restated):", ""]
            lines += _source_block("phaladeepika.26.33")
        if index == 5:
            lines += ["Sources:", "", *_source_block("phaladeepika.26.5")]
            lines += _source_block("phaladeepika.26.7")
        lines += [f"**Question:** {question}", "", "Your answer:", ""]
    lines += [
        'The consultation\'s reply to a verdict question ("Is Saturn bad for me?") reads: '
        + VERDICT_LINE.format(
            date="<date>",
            planet_in="Saturn",
            sign="<sign>",
            lagna_house="<n>th",
            moon_house="<n>th",
            entered_on="<date>",
            leaves_on="<date>",
        ),
        "",
        'And to "Am I in Sade Sati?": '
        + SADE_SATI_LINE.format(
            date="<date>",
            moon_house="<n>th",
            sign="<sign>",
            entered_on="<date>",
            leaves_on="<date>",
        ),
        "",
        f"## Part 2. Readings ({len(corpus.readings)}; owner-approved, your review pending)",
        "",
        "Written by Claude Opus 5.5 in the engineering session (no API call), one for Saturn and "
        "one for Jupiter in each sign counted from the Moon, each saying what Phaladeepika 26 "
        "links that transit with. A reading is shown word for word under "
        '"Transits now" when Saturn or Jupiter is in that sign from the reader\'s Moon. Once you '
        'approve one, its label becomes "Reviewed by Pandit Shastri".',
        "",
        "General sources of every reading:",
        "",
        *_source_block("phaladeepika.26.2"),
    ]
    for index, reading in enumerate(corpus.readings, 1):
        title = f"{reading.body.title()} in the {_ordinal(reading.house_from_moon)} from the Moon"
        lines += [f"### R{index}. {title} · `{reading.reading_id}`", ""]
        lines += [f"> {reading.text}", ""]
        lines += [
            f'The verse (Phaladeepika {reading.sloka}, as printed): "{reading.verse_quote}"',
            "",
        ]
        if reading.left_out:
            lines += [f"Left out: {reading.left_out}", ""]
        if reading.note_for_reviewer:
            lines += [f"Note: {reading.note_for_reviewer}", ""]
        lines += [f"Status: **{reading.status}**.", ""]
        if reading.status in OPEN_FOR_REVIEW:
            lines += [
                "- [ ] Approve",
                "- [ ] Approve with my edit",
                "- [ ] Hold",
                "- [ ] Reject",
                "",
                "Edit:",
                "",
            ]
    lines += [
        "## How your verdicts are recorded",
        "",
        "Engineering runs `--apply` with the date you give: an approved reading is shown under "
        '"Transits now" with the label "Reviewed by Pandit Shastri"; an edit is checked by the '
        "same guards first; a held or rejected reading is not shown. Your answers in Part 1 are "
        "recorded by hand.",
    ]
    return "\n".join(lines).rstrip() + "\n"


def _ordinal(number: int) -> str:
    if 10 <= number % 100 <= 20:
        return f"{number}th"
    return f"{number}{ {1: 'st', 2: 'nd', 3: 'rd'}.get(number % 10, 'th') }"


# --- recording his verdicts ---------------------------------------------------------------------

_HEADING: Final = re.compile(r"^### R\d+\. .*?`(?P<reading_id>[^`]+)`", re.M)
_TICK: Final = re.compile(r"^- \[[xX]\] (?P<choice>.+?)\s*$", re.M)
_EDIT: Final = re.compile(r"^Edit:[ \t]*(?P<text>.*)$", re.M)


def apply_review(
    sheet: str,
    corpus: TransitInterpretationCorpus,
    *,
    approved_on: date,
    channel: str = _DEFAULT_CHANNEL,
) -> tuple[TransitInterpretationCorpus, dict[str, list[str]]]:
    """The corpus with the reviewer's ticks recorded, and what happened."""
    matches = list(_HEADING.finditer(sheet))
    blocks = {
        match.group("reading_id"): sheet[
            match.end() : (matches[i + 1].start() if i + 1 < len(matches) else len(sheet))
        ].split("\n## ", 1)[0]
        for i, match in enumerate(matches)
    }
    outcome: dict[str, list[str]] = {
        key: [] for key in ("approved", "edited", "held", "rejected", "refused", "unticked")
    }
    readings: list[TransitReading] = []
    for reading in corpus.readings:
        block = blocks.get(reading.reading_id)
        if block is None or reading.status not in OPEN_FOR_REVIEW:
            readings.append(reading)
            continue
        choices = [match.group("choice") for match in _TICK.finditer(block)]
        if len(choices) != 1:
            outcome["unticked"].append(reading.reading_id)
            readings.append(reading)
            continue
        choice = choices[0]
        if choice.startswith(("Hold", "Reject")):
            status = "HELD" if choice.startswith("Hold") else "REJECTED"
            outcome["held" if status == "HELD" else "rejected"].append(reading.reading_id)
            readings.append(reading.model_copy(update={"status": status}))
            continue
        edited = choice.startswith("Approve with my edit")
        text = reading.text
        if edited:
            found = _EDIT.search(block)
            text = " ".join((found.group("text") if found else "").split())
            if not text:
                outcome["refused"].append(f"{reading.reading_id}: edit_missing")
                readings.append(reading)
                continue
        if (problem := transit_reading_violation(text)) is not None:
            outcome["refused"].append(f"{reading.reading_id}: {problem}")
            readings.append(reading)
            continue
        outcome["edited" if edited else "approved"].append(reading.reading_id)
        readings.append(
            reading.model_copy(
                update={
                    "text": text,
                    "status": "REVIEWER_APPROVED",
                    "reviewer_approval": ReviewerApproval(
                        reviewer=REVIEWER_NAME,
                        approved_on=approved_on,
                        edited=edited,
                        channel=channel,
                    ),
                }
            )
        )
    changed = any(outcome[key] for key in ("approved", "edited", "held", "rejected"))
    if not changed:
        return corpus, outcome
    version = f"v{int(corpus.version.removeprefix('v')) + 1}"
    return corpus.model_copy(update={"version": version, "readings": tuple(readings)}), outcome


def print_pdf(markdown: str, *, desktop: Path = DESKTOP_PDF) -> int:
    """The pack as a printable PDF (``docs/review/transit-review-pack.pdf``) and its copy."""
    from astrologer.knowledge.review_pack import (
        export_pdf,
        find_repository_root,
        markdown_to_html,
    )

    root = find_repository_root(Path.cwd())
    pdf_path = root / PACK_PDF
    html_path = pdf_path.with_suffix(".html")
    html_path.write_text(
        markdown_to_html(markdown, "Transits and combustion: review pack for Pandit Shastri"),
        encoding="utf-8",
    )
    try:
        export_pdf(html_path, pdf_path)
    except (RuntimeError, subprocess.SubprocessError, OSError) as error:
        print(f"PDF export failed: {error}", file=sys.stderr)
        return 1
    finally:
        html_path.unlink(missing_ok=True)
    desktop.parent.mkdir(parents=True, exist_ok=True)
    shutil.copyfile(pdf_path, desktop)
    print(f"wrote {pdf_path} and {desktop}")
    return 0


def main(argv: Sequence[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description="Transits review pack.")
    parser.add_argument("--write", type=Path, help="render the review pack to this path")
    parser.add_argument("--apply", type=Path, help="record the reviewer's ticks of this pack")
    parser.add_argument("--approved-on", type=date.fromisoformat)
    parser.add_argument("--channel", default=_DEFAULT_CHANNEL)
    parser.add_argument("--pdf", action="store_true", help="also print the pack to PDF")
    parser.add_argument("--desktop", type=Path, default=DESKTOP_PDF, help="the PDF's copy")
    args = parser.parse_args(argv)
    corpus = active_transit_interpretation()
    if args.apply is not None:
        if args.approved_on is None:
            parser.error("--apply needs --approved-on YYYY-MM-DD")
        corpus, outcome = apply_review(
            args.apply.read_text(), corpus, approved_on=args.approved_on, channel=args.channel
        )
        (API_DATA / CORPUS_FILE).write_text(
            json.dumps(corpus.model_dump(mode="json"), indent=2, ensure_ascii=False) + "\n"
        )
        print(json.dumps(outcome, indent=2))
    if args.write is not None:
        args.write.write_text(render(corpus))
    if args.pdf:
        return print_pdf(render(corpus), desktop=args.desktop)
    return 0


if __name__ == "__main__":
    sys.exit(main())
