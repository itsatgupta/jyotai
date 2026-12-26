"""NEXT-MATCHING-01: the review pack for kundli matching, for Pandit Shastri.

``--write PATH`` renders ``docs/review/matching-review-pack.md`` from the code's own tables (so the
pack never differs from what the app calculates): every koota table with its published source, the
variants other published tables print and a question on each, the Mars placement wording, and the
nine readings (``knowledge.matching_interpretation``) with Approve / Edit / Hold / Reject.

``--apply PATH --approved-on YYYY-MM-DD [--channel TEXT]`` records his ticks on the readings:
"Approve" -> ``REVIEWER_APPROVED``; "Approve with my edit" -> the edited text (it must pass the
matching guard and the existing guards, else it is refused and named) with ``edited: true``;
"Hold" -> ``HELD``; "Reject" -> ``REJECTED``.  A block with no tick, or more than one, is left as
it is.  The corpus version goes up by one when anything changed.  Since NEXT-V1-ENABLE-ALL
the readings are shown on the owner's approval with his review pending; only his verdict makes one
"Reviewed by Pandit Shastri".

``--pdf`` (NEXT-YOGAS-01) prints the pack Markdown to ``docs/review/matching-review-pack.pdf``
with a local headless Chrome (A4, the same converter as the final review pack) and copies it to
``~/Desktop/jyotai-review/matching-pack.pdf``.
"""

import argparse
import json
import re
import shutil
import subprocess
import sys
from collections.abc import Mapping, Sequence
from datetime import date
from enum import StrEnum
from pathlib import Path
from typing import Final

from astrologer.astrology.ashtakoot import (
    GANA_OF_NAKSHATRA,
    GANA_POINTS,
    GANAS,
    GRAHA_MAITRI_POINTS,
    KOOTA_NAMES,
    KOOTA_SOURCES,
    MAX_POINTS,
    NADI_OF_NAKSHATRA,
    NADIS,
    SIGN_LORD,
    TABLE_SOURCES,
    VARNA_OF_SIGN,
    VARNA_POINTS,
    VARNAS,
    VASHYA_GROUPS,
    VASHYA_POINTS,
    YONI_ANIMALS,
    YONI_OF_NAKSHATRA,
    YONI_POINTS,
    Koota,
)
from astrologer.composition.matching_guard import matching_reading_violation
from astrologer.knowledge.matching_interpretation import (
    CORPUS_FILE,
    MatchingInterpretationCorpus,
    MatchingReading,
    ReviewerApproval,
    active_matching_interpretation,
)
from astrologer.knowledge.method_answers import pack_answer
from astrologer.knowledge.owner_approval import (
    OPEN_FOR_REVIEW,
    pack_state_line,
    status_counts,
    verdict_line,
)
from astrologer.knowledge.reviewer_identity import REVIEWER_NAME

API_DATA: Final = Path(__file__).resolve().parent / "data"
_DEFAULT_CHANNEL: Final = "written verdicts relayed by the project owner"


def _t(value: str) -> str:
    return value.replace("_", " ").title()


def _n(value: float) -> str:
    return str(int(value)) if float(value).is_integer() else str(value)


def _grid(
    rows: Sequence[str], columns: Sequence[str], cell: dict[str, dict[str, float]]
) -> list[str]:
    lines = [
        "| Bride's side ↓ / groom's side → | " + " | ".join(_t(c) for c in columns) + " |",
        "| --- | " + " | ".join("---" for _ in columns) + " |",
    ]
    lines += [
        f"| {_t(row)} | " + " | ".join(_n(cell[row][column]) for column in columns) + " |"
        for row in rows
    ]
    return lines


def _members[K: StrEnum](mapping: Mapping[K, str], group: str) -> str:
    return ", ".join(_t(key.value) for key, value in mapping.items() if value == group)


def _sources(koota: Koota) -> list[str]:
    lines = []
    for source_id in KOOTA_SOURCES[koota]:
        source = TABLE_SOURCES[source_id]
        lines.append(
            f"- **{source.title}**, {source.url} (read {source.accessed_on.isoformat()}). "
            f"Cites: {source.cites} {source.note}".rstrip()
        )
    return lines


# Variants other published tables print, and the question for the reviewer (one per table).
VARIANTS: Final[dict[Koota, tuple[str, str]]] = {
    Koota.VARNA: (
        "The Saravali tables (Maitreya software) give the air signs (Gemini, Libra, Aquarius) to "
        "Vaishya and the earth signs (Taurus, Virgo, Capricorn) to Shudra: the other way round. "
        "The AstroSage printout the owner supplied agrees with the table above.",
        "Which varna do the earth and the air signs take in your tradition?",
    ),
    Koota.VASHYA: (
        "The Saravali grid differs in 10 of 25 cells (for example a Chatushpada bride with a Nara "
        "groom: 1 above, 0 there) and leaves Sagittarius out. The source above splits Sagittarius "
        "and Capricorn by halves without a degree; JyotAI splits at 15 degrees. The AstroSage "
        "printout agrees with the table above for its pair (Nara bride, Jalachara groom: 0.5).",
        "Is the grid above the one you use, and is 15 degrees the split you use?",
    ),
    Koota.TARA: (
        "Both sources give 1.5 for each direction whose remainder is not 3, 5 or 7. JyotAI counts "
        "inclusively (a Moon's own nakshatra is 1). The AstroSage printout labels its two Taras in "
        "a way JyotAI cannot reproduce from either count, but its points agree.",
        "Do you count inclusively, and give 1.5 per direction?",
    ),
    Koota.YONI: (
        "The source above gives the levels and the seven pairs at 0 but no full grid; the grid is "
        "the Saravali one, which differs from its own mirror in two cells (Horse and Deer: 3 and "
        "1; Buffalo and Lion: 1 and 2). JyotAI uses 3 and 1, as the symmetric aaps.space grid "
        "prints them.",
        "Is the grid above the one you use (the two cells in particular)?",
    ),
    Koota.GRAHA_MAITRI: (
        "The Saravali tables give a friend and an enemy 2 (1 above) and a neutral and an enemy 1 "
        "(0.5 above); every other level agrees.",
        "Which values do you give a friend with an enemy, and a neutral with an enemy?",
    ),
    Koota.GANA: (
        "Saravali prints the same grid. The AstroSage printout gives 6 for a Manushya bride with a "
        "Deva groom (5 above), as if the asymmetric cells were the other way round; another "
        "published page (kundli.muthu.co) gives a Deva groom with a Manushya bride 5, a Manushya "
        "groom with a Deva bride 3, and Manushya with Rakshasa 1 either way.",
        "Which cells does your tradition give for Deva with Manushya and Rakshasa with Deva, on "
        "each side?",
    ),
    Koota.BHAKOOT: (
        "All three references agree: 0 for the 2/12, 5/9 and 6/8 positions, else 7. Texts list "
        "exceptions (the Moon-sign lords the same planet or friends, and others); JyotAI applies "
        "none, nor does the AstroSage printout for its 6/8 pair.",
        "Should any exception change the points, and if so which?",
    ),
    Koota.NADI: (
        "All references agree: the same nadi 0, else 8. Texts list exceptions (the same nakshatra "
        "with different Moon signs, and others); JyotAI applies none.",
        "Should any exception change the points, and if so which?",
    ),
}

MARS_QUESTION: Final = "Is this wording acceptable as a neutral statement of the calculated facts?"


def _table(koota: Koota) -> list[str]:
    if koota == Koota.VARNA:
        groups = [f"- {_t(v)}: {_members(VARNA_OF_SIGN, v)}" for v in VARNAS]
        return ["Moon sign to varna:", "", *groups, "", *_grid(VARNAS, VARNAS, VARNA_POINTS)]
    if koota == Koota.VASHYA:
        return [
            "Moon sign to vashya: Chatushpada: Aries, Taurus, Sagittarius from 15°, Capricorn "
            "below 15°; Nara: Gemini, Virgo, Libra, Sagittarius below 15°, Aquarius; Jalachara: "
            "Cancer, Capricorn from 15°, Pisces; Vanachara: Leo; Keeta: Scorpio.",
            "",
            *_grid(VASHYA_GROUPS, VASHYA_GROUPS, VASHYA_POINTS),
        ]
    if koota == Koota.TARA:
        return [
            "Count the nakshatras from the bride's-side Moon to the groom's-side Moon (the "
            "starting nakshatra is 1), and back. Divide each count by 9. Each count whose "
            "remainder is not 3, 5 or 7 gives 1.5: 0, 1.5 or 3 in all."
        ]
    if koota == Koota.YONI:
        animals = [
            f"- {_t(animal)}: {_members(YONI_OF_NAKSHATRA, animal)}" for animal in YONI_ANIMALS
        ]
        return [
            "Nakshatra to animal:",
            "",
            *animals,
            "",
            *_grid(YONI_ANIMALS, YONI_ANIMALS, YONI_POINTS),
        ]
    if koota == Koota.GRAHA_MAITRI:
        lords = [f"- {_t(sign.value)}: {_t(lord.value)}" for sign, lord in SIGN_LORD.items()]
        order = list(GRAHA_MAITRI_POINTS)
        cells = {
            row.value: {c.value: v for c, v in cols.items()}
            for row, cols in GRAHA_MAITRI_POINTS.items()
        }
        return [
            "Moon sign to lord:",
            "",
            *lords,
            "",
            *_grid([lord.value for lord in order], [lord.value for lord in order], cells),
        ]
    if koota == Koota.GANA:
        groups = [f"- {_t(g)}: {_members(GANA_OF_NAKSHATRA, g)}" for g in GANAS]
        return ["Nakshatra to gana:", "", *groups, "", *_grid(GANAS, GANAS, GANA_POINTS)]
    if koota == Koota.BHAKOOT:
        return [
            "Count the groom's-side Moon sign from the bride's (that sign is 1st), and back. The "
            "pairs 2 and 12, 5 and 9, 6 and 8 give 0; every other pair gives 7."
        ]
    groups = [f"- {_t(n)}: {_members(NADI_OF_NAKSHATRA, n)}" for n in NADIS]
    return ["Nakshatra to nadi:", "", *groups, "", "The same nadi gives 0; different nadis give 8."]


def render(corpus: MatchingInterpretationCorpus) -> str:
    statuses = [reading.status for reading in corpus.readings]
    lines = [
        "# Kundli matching (Ashtakoot Guna Milan): review pack for Pandit Shastri",
        "",
        "Generated by `cd apps/api && uv run python -m astrologer.knowledge.matching_review_pack "
        "--write ../../docs/review/matching-review-pack.md` (NEXT-MATCHING-01, 2026-12-13). The "
        "tables below are the ones the app calculates with, printed from its code.",
        "",
        "## What the app shows now, and what waits for you",
        "",
        "- **Shown (calculation only):** each koota's points from the tables below, one "
        "neutral line saying what it compares, the total out of 36, and for each chart Mars's "
        "house counted from the Lagna, the Moon and Venus. No verdict on a match, no advice "
        "to marry or not, no ranking of matches, no dosha or Manglik verdict, no remedy, and "
        "no exception applied to any koota.",
        f"- **Waiting for you:** the nine readings in Part 3 (corpus `{corpus.release_id}`: "
        f"{status_counts(statuses)}). They are new "
        "content, outside your general approval of the earlier packs. Of the "
        f"{len(corpus.readings)}, {pack_state_line(corpus)}",
        "- **Questions on the tables (Part 1):** the published tables differ in places. For each "
        "koota, the table the app uses, its source, the variants found and one question.",
        "",
        "Sources: no classical text is quoted from an edition in this pack. The tables come from "
        "published web pages read in full on 2026-12-13; where a page prints a verse number or "
        "names a text (Muhurta Chintamani for the Yoni and Nadi verses), that is given as printed. "
        "Please check each table against the edition you use.",
        "",
        "## Part 1. The tables",
        "",
    ]
    for number, koota in enumerate(Koota, 1):
        variant, question = VARIANTS[koota]
        lines += [
            f"### 1.{number}. {KOOTA_NAMES[koota]} (up to {_n(MAX_POINTS[koota])})",
            "",
            *_table(koota),
            "",
            "Sources:",
            "",
            *_sources(koota),
            "",
            f"Variants found: {variant}",
            "",
            f"**Question:** {question}",
            "",
            pack_answer(f"matching.{koota.value}", question),
            "",
        ]
    lines += [
        "## Part 2. Mars placement",
        "",
        "For each chart the app shows Mars's sign and its house counted, by whole signs, from the "
        'Lagna, the Moon and Venus (the starting sign is the 1st), with this wording: "Mars is in '
        "{sign}: the {n}th house from the Lagna, the {n}th from the Moon and the {n}th from "
        'Venus." It gives no verdict. A question about it ("Is he Manglik?") gets: "JyotAI gives '
        "no verdict about Mars for marriage. The match shows only where Mars is placed in each "
        'chart, counted from the Lagna, the Moon and Venus, as calculated facts."',
        "",
        f"**Question:** {MARS_QUESTION}",
        "",
        pack_answer("matching.mars", MARS_QUESTION),
        "",
        "## Part 3. Readings of the kootas and the total",
        "",
        "Written by Claude Opus 5.5 in the engineering session (no API call), from the published "
        "pages quoted under each. Each passed the app's matching guard (no verdict, advice, "
        "ranking, threshold, dosha, remedy or fear word) and the existing guards. Tick exactly one "
        "box per reading; for an edit, write your text after `Edit:` on the same line.",
        "",
    ]
    for index, reading in enumerate(corpus.readings, 1):
        title = KOOTA_NAMES[Koota(reading.koota)] if reading.koota else "The total"
        lines += [
            f"### R{index}. {title} · `{reading.reading_id}` ({reading.version})",
            "",
            f"> {reading.text}",
            "",
            "Quoted from:",
            "",
            *(f'- {source.url}: "{source.quote}"' for source in reading.sources),
            "",
        ]
        if reading.note_for_reviewer:
            lines += [f"Note: {reading.note_for_reviewer}", ""]
        lines += [verdict_line(reading), ""]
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
        "Hand the pack back to the owner with the date. Engineering runs `--apply` with that date: "
        "an approved reading is shown under its koota (or under the total) with the label "
        '"Reviewed by Pandit Shastri"; an edit is checked by the same guards first; a held or '
        "rejected reading is not shown. Your answers in Parts 1 and 2 are recorded by hand; a "
        "table changes only with the owner's decision and a new benchmark.",
    ]
    return "\n".join(lines).rstrip() + "\n"


# --- recording his verdicts ---------------------------------------------------------------------

_HEADING: Final = re.compile(r"^### R\d+\. .*?`(?P<reading_id>[^`]+)`", re.M)
_TICK: Final = re.compile(r"^- \[[xX]\] (?P<choice>.+?)\s*$", re.M)
_EDIT: Final = re.compile(r"^Edit:[ \t]*(?P<text>.*)$", re.M)


def apply_review(
    sheet: str,
    corpus: MatchingInterpretationCorpus,
    *,
    approved_on: date,
    channel: str = _DEFAULT_CHANNEL,
) -> tuple[MatchingInterpretationCorpus, dict[str, list[str]]]:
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
    readings: list[MatchingReading] = []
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
            if (problem := matching_reading_violation(text)) is not None:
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


def main(argv: Sequence[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description="Kundli matching review pack.")
    parser.add_argument("--write", type=Path, help="render the review pack to this path")
    parser.add_argument("--apply", type=Path, help="record the reviewer's ticks of this pack")
    parser.add_argument("--approved-on", type=date.fromisoformat)
    parser.add_argument("--channel", default=_DEFAULT_CHANNEL)
    parser.add_argument("--pdf", action="store_true", help="also print the pack to PDF")
    parser.add_argument("--desktop", type=Path, default=DESKTOP_PDF, help="the PDF's copy")
    args = parser.parse_args(argv)
    corpus = active_matching_interpretation()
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


PACK_PDF: Final = Path("docs/review/matching-review-pack.pdf")
DESKTOP_PDF: Final = Path.home() / "Desktop" / "jyotai-review" / "matching-pack.pdf"


def print_pdf(markdown: str, *, desktop: Path = DESKTOP_PDF) -> int:
    """The pack as a printable PDF (``docs/review/matching-review-pack.pdf``) and its copy."""
    from astrologer.knowledge.review_pack import (
        export_pdf,
        find_repository_root,
        markdown_to_html,
    )

    root = find_repository_root(Path.cwd())
    pdf_path = root / PACK_PDF
    html_path = pdf_path.with_suffix(".html")
    html_path.write_text(
        markdown_to_html(markdown, "Kundli matching: review pack for Pandit Shastri"),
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


if __name__ == "__main__":
    sys.exit(main())
