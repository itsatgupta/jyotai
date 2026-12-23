"""NEXT-YOGAS-01: the review pack for the yogas, for Pandit Shastri.

``--write PATH`` renders ``docs/review/yoga-review-pack.md`` from the code itself (so the pack never
differs from what the app checks): each yoga's condition as JyotAI checks it, its source quoted as
printed, the variants found and a question on each; the fear-based yogas left out on the owner's
instruction; and the thirteen readings (``knowledge.yoga_interpretation``) with Approve /
Approve with my edit / Hold / Reject.

``--apply PATH --approved-on YYYY-MM-DD [--channel TEXT]`` records his ticks on the readings:
"Approve" -> ``REVIEWER_APPROVED``; "Approve with my edit" -> the edited text (it must pass the
reading guard, else it is refused and named) with ``edited: true``; "Hold" -> ``HELD``; "Reject"
-> ``REJECTED``.  A block with no tick, or more than one, is left as it is.  The corpus version
goes up by one when anything changed.  Since NEXT-V1-ENABLE-ALL the readings are shown on the
owner's approval with his review pending; only his verdict makes one "Reviewed by Pandit Shastri".

``--pdf`` prints the pack to ``docs/review/yoga-review-pack.pdf`` (local headless Chrome) and
copies it to ``~/Desktop/jyotai-review/yoga-pack.pdf``.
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

from astrologer.application.yogas import CONDITIONS, GAJAKESARI_SECOND_CONDITION, NAMES
from astrologer.astrology.yogas import YogaKind
from astrologer.composition.yoga_guard import reading_violation
from astrologer.knowledge.owner_approval import OPEN_FOR_REVIEW, status_counts
from astrologer.knowledge.reviewer_identity import REVIEWER_NAME
from astrologer.knowledge.yoga_interpretation import (
    CONDITION_SOURCES,
    CORPUS_FILE,
    NO_VERSE_LOCATED,
    YOGA_SOURCES,
    ReviewerApproval,
    YogaInterpretationCorpus,
    YogaReading,
    active_yoga_interpretation,
)

API_DATA: Final = Path(__file__).resolve().parent / "data"
PACK_PDF: Final = Path("docs/review/yoga-review-pack.pdf")
DESKTOP_PDF: Final = Path.home() / "Desktop" / "jyotai-review" / "yoga-pack.pdf"
_DEFAULT_CHANNEL: Final = "written verdicts relayed by the project owner"

# One question per condition, for Pandit Shastri (Part 1).
QUESTIONS: Final[dict[str, str]] = {
    "raja": (
        "JyotAI counts a relation of a kendra lord (1st, 4th, 7th, 10th) and a trikona lord (5th, "
        "9th, as the edition's Hindi glosses v.24) when they are in one sign, aspect each other, "
        "or are each in the other's sign (three of v.11's four kinds; a one-way aspect is not "
        "counted). Should the one-way aspect count? Should a conjunction count anywhere (v.24) or "
        "only in a kendra or trikona (Santhanam Ch. 34 vv. 11-12)? Should a lord that also owns "
        "the 6th, 8th or 12th be set aside (Ch. 34 v.15)? A single planet that rules both a kendra "
        "and a trikona is not counted as a Raja yoga by itself: is that right?"
    ),
    "dhana": (
        "No verse was found for the rule JyotAI checks (a lord of the 2nd or 11th related to a "
        "lord of the 1st, 5th or 9th). Which source does your tradition use? The edition's "
        "धनयोगाध्यायः gives twelve other combinations (vv. 1-12): should JyotAI check those "
        "instead, or as well? Does v.26 of राजयोगादिफलाध्यायः (no yoga from the Lagna lord with "
        "the 2nd lord) set aside a 1st-lord with 2nd-lord Dhana yoga?"
    ),
    "gajakesari": (
        "JyotAI checks both clauses of अनेकयोगाध्यायः v.1: Jupiter in the 1st, 4th, 7th or 10th "
        "sign from the Moon, the 1st included; and (since NEXT-TRANSITS-01) the Moon aspected by "
        "Venus, Jupiter and Mercury, none of them debilitated or combust, all three as the "
        "edition's Hindi reads it (शुक्र, गुरु और बुध से; combustion orbs in the transit pack, "
        "1.1). Should the 1st (Jupiter with the Moon) count? Is 'all three' right? Should the "
        "Santhanam variant (from the Lagna too; a benefic conjunction or aspect; not "
        "debilitated, combust or in an enemy's sign) be checked?"
    ),
    "budhaditya": (
        "No verse naming this yoga was found. Which source does your tradition use, and with what "
        "condition (a degree limit; Mercury not combust: JyotAI now calculates combustion, but "
        "applies it only where a cited condition names it)? Since Mercury stays within about 28 "
        "degrees of the Sun, the two share a sign in many charts: should JyotAI show it at all "
        "without a further condition?"
    ),
    "pancha_mahapurusha": (
        "JyotAI counts the kendra from the Lagna only (BPHS Ch. 75 vv. 1-2). Phaladeepika 6.4 "
        "counts from the Moon too: should JyotAI? No chapter on these yogas was found in the "
        "Hindi edition JyotAI uses: is there one under another name?"
    ),
    "neecha_bhanga_raja": (
        "JyotAI checks Phaladeepika 7.26: the lord of the debilitation sign, or the lord of the "
        "planet's exaltation sign, in a kendra from the Lagna or the Moon. Two choices are "
        "engineering's: the debilitated planet itself is not counted as a lord (Mercury, exalted "
        "in its own Virgo), and the Moon is not counted from itself. Are both right? Should "
        "slokas 27-29, or the edition's own verses on a debilitated planet aspecting the Lagna "
        "(राजयोगाध्यायः), be checked too?"
    ),
    "viparita_raja": (
        "JyotAI checks Phaladeepika 6.57: the 6th lord (Harsha), the 8th lord (Sarala) or the 12th "
        "lord (Vimala) in the 6th, 8th or 12th, its own house included. Some texts count only a "
        "lord in another of these houses: which does your tradition use? Is 'Viparita Raja "
        "yoga' the right name for the three together?"
    ),
}
FAMILY_KINDS: Final[dict[str, tuple[YogaKind, ...]]] = {
    "raja": (YogaKind.RAJA,),
    "dhana": (YogaKind.DHANA,),
    "gajakesari": (YogaKind.GAJAKESARI,),
    "budhaditya": (YogaKind.BUDHADITYA,),
    "pancha_mahapurusha": (
        YogaKind.RUCHAKA,
        YogaKind.BHADRA,
        YogaKind.HAMSA,
        YogaKind.MALAVYA,
        YogaKind.SASA,
    ),
    "neecha_bhanga_raja": (YogaKind.NEECHA_BHANGA_RAJA,),
    "viparita_raja": (YogaKind.HARSHA, YogaKind.SARALA, YogaKind.VIMALA),
}
FAMILY_TITLES: Final[dict[str, str]] = {
    "raja": "Raja yoga",
    "dhana": "Dhana yoga",
    "gajakesari": "Gajakesari yoga",
    "budhaditya": "Budhaditya yoga",
    "pancha_mahapurusha": "Pancha Mahapurusha yogas (Ruchaka, Bhadra, Hamsa, Malavya, Sasa)",
    "neecha_bhanga_raja": "Neecha Bhanga Raja yoga",
    "viparita_raja": "Viparita Raja yogas (Harsha, Sarala, Vimala)",
}
EXTRA_SOURCES: Final[dict[str, tuple[str, ...]]] = {
    "raja": ("bphs.en.ch34.v11-12",),
    "dhana": ("bphs.hi.dhanayoga.v1-12",),
    "gajakesari": ("bphs.en.ch36.v3-4",),
    "pancha_mahapurusha": ("bphs.en.ch75.v3-22",),
}
NOT_DETECTED: Final = (
    "Kemadruma, Daridra, Shakata and the other yogas whose traditional meaning is fear-based are "
    "not detected or shown (owner's instruction, 2026-12-14); nor are the twelve particular "
    "combinations of the edition's धनयोगाध्यायः, the Nabhasa yogas, or any yoga not named in "
    "Part 1."
)


def _source_lines(source_id: str) -> list[str]:
    source = YOGA_SOURCES[source_id]
    lines = [
        f"- **{source.work}**, {source.locator}" + (f" ({source.url})" if source.url else "") + ":",
        "",
        f"> {source.quote}",
        "",
    ]
    if source.note:
        lines += [f"Note: {source.note}", ""]
    return lines


def render(corpus: YogaInterpretationCorpus) -> str:
    """The review pack as Markdown."""
    statuses = [reading.status for reading in corpus.readings]
    lines = [
        "# Yogas in the chart: review pack for Pandit Shastri",
        "",
        "Generated by `cd apps/api && uv run python -m astrologer.knowledge.yoga_review_pack "
        "--write ../../docs/review/yoga-review-pack.md` (NEXT-YOGAS-01, 2026-12-14); printable "
        "copy `docs/review/yoga-review-pack.pdf` (`--pdf`).",
        "",
        "JyotAI now shows the yogas below as calculated facts: the name, the condition, how the "
        "chart meets it, and the planets and houses involved, with the source. It gives no "
        "verdict on any yoga, no ranking and no strength. It also shows the readings in Part 2: "
        "they carry the label \"Owner-approved; Pandit Shastri's review pending\" (the owner's "
        "decision of 2026-12-23). Your verdict on each is still needed: approve, edit, hold or "
        "reject.",
        "",
        f"- Readings `{corpus.release_id}`: {len(corpus.readings)} records; "
        f"{status_counts(statuses)}.",
        "- Calculation: `yogas-v2` (`apps/api/src/astrologer/astrology/yogas.py`; v2 adds "
        "Gajakesari yoga's second clause, NEXT-TRANSITS-01): sidereal, "
        "Lahiri, whole-sign houses from the D1 Lagna; the sign rulers, exaltation and "
        "debilitation signs and the seven-planet aspects (7th for all; Mars 4th and 8th, Jupiter "
        "5th and 9th, Saturn 3rd and 10th) already used for the chart's derived facts; Rahu and "
        "Ketu rule no sign and cast no aspect here.",
        "- Verses of the Hindi edition were read from the rendered pages of the project's PDF; "
        "the English BPHS text and Phaladeepika were read online on 2026-12-14 (wisdomlib marks "
        "its Phaladeepika OCR as not proofread).",
        "",
        "## How to review",
        "",
        "1. **Part 1**: for each condition, read the source and write your answer to the question "
        "after `Your answer:`. A condition changes only with the owner's decision and a new "
        "benchmark.",
        "2. **Part 2**: for each reading, tick exactly one box: `Approve`; `Approve with my edit` "
        "and write your text after `Edit:` on the same line (it must pass the same guards: no "
        "strength verdict, ranking, certainty or fear-based word); `Hold`; or `Reject`.",
        "3. Hand the pack back to the owner with the date.",
        "",
        "## Part 1. The conditions JyotAI checks",
        "",
    ]
    for index, (family, kinds) in enumerate(FAMILY_KINDS.items(), 1):
        lines += [f"### 1.{index}. {FAMILY_TITLES[family]}", ""]
        for kind in kinds:
            lines += [f"- **{NAMES[kind]}**: {CONDITIONS[kind]}"]
            if kind is YogaKind.GAJAKESARI:
                lines += [
                    f"- **{NAMES[kind]}** (the verse's second condition): "
                    f"{GAJAKESARI_SECOND_CONDITION}"
                ]
        lines.append("")
        sources = CONDITION_SOURCES[kinds[0]]
        if sources:
            lines += ["Source of the condition:", ""]
            for source_id in sources:
                lines += _source_lines(source_id)
        else:
            lines += [f"Source of the condition: {NO_VERSE_LOCATED}", ""]
        if family in EXTRA_SOURCES:
            lines += ["Variants and further verses:", ""]
            for source_id in EXTRA_SOURCES[family]:
                lines += _source_lines(source_id)
        lines += [f"**Question:** {QUESTIONS[family]}", "", "Your answer:", ""]
    lines += ["### Not detected", "", NOT_DETECTED, ""]
    lines += [
        f"## Part 2. Readings ({len(corpus.readings)}; owner-approved, your review pending)",
        "",
        "Written by Claude Opus 5.5 in the engineering session (no API call), each saying what "
        "its cited verse links the yoga with, or that no source read states a reading. Parts of "
        "a verse about lifespan, death or other fear-based matters are left out, and named in "
        "the note. They are shown word for word with the yogas, a sentence two readings share only "
        'once. Once you approve one, its label becomes "Reviewed by Pandit Shastri".',
        "",
    ]
    for index, reading in enumerate(corpus.readings, 1):
        lines += [f"### R{index}. {NAMES[reading.kind]} · `{reading.reading_id}`", ""]
        lines += [f"> {reading.text}", ""]
        cited = ", ".join(YOGA_SOURCES[s].cite for s in reading.source_ids) or "none"
        lines += [f"Sources: {cited}.", ""]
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
        "Engineering runs `--apply` with the date you give: an approved reading is shown under its "
        'yoga with the label "Reviewed by Pandit Shastri"; an edit is checked by the same guards '
        "first; a held or rejected reading is not shown. Your answers in Part 1 are recorded by "
        "hand.",
    ]
    return "\n".join(lines).rstrip() + "\n"


# --- recording his verdicts ---------------------------------------------------------------------

_HEADING: Final = re.compile(r"^### R\d+\. .*?`(?P<reading_id>[^`]+)`", re.M)
_TICK: Final = re.compile(r"^- \[[xX]\] (?P<choice>.+?)\s*$", re.M)
_EDIT: Final = re.compile(r"^Edit:[ \t]*(?P<text>.*)$", re.M)


def apply_review(
    sheet: str,
    corpus: YogaInterpretationCorpus,
    *,
    approved_on: date,
    channel: str = _DEFAULT_CHANNEL,
) -> tuple[YogaInterpretationCorpus, dict[str, list[str]]]:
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
    readings: list[YogaReading] = []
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
        if (problem := reading_violation(text)) is not None:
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
    """The pack as a printable PDF (``docs/review/yoga-review-pack.pdf``) and its copy."""
    from astrologer.knowledge.review_pack import (
        export_pdf,
        find_repository_root,
        markdown_to_html,
    )

    root = find_repository_root(Path.cwd())
    pdf_path = root / PACK_PDF
    html_path = pdf_path.with_suffix(".html")
    html_path.write_text(
        markdown_to_html(markdown, "Yogas in the chart: review pack for Pandit Shastri"),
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
    parser = argparse.ArgumentParser(description="Yogas review pack.")
    parser.add_argument("--write", type=Path, help="render the review pack to this path")
    parser.add_argument("--apply", type=Path, help="record the reviewer's ticks of this pack")
    parser.add_argument("--approved-on", type=date.fromisoformat)
    parser.add_argument("--channel", default=_DEFAULT_CHANNEL)
    parser.add_argument("--pdf", action="store_true", help="also print the pack to PDF")
    parser.add_argument("--desktop", type=Path, default=DESKTOP_PDF, help="the PDF's copy")
    args = parser.parse_args(argv)
    corpus = active_yoga_interpretation()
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
