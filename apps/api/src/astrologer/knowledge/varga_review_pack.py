"""NEXT-VARGAS-01: the review pack for the divisional charts D2, D4, D7 and D24, for Pandit Shastri.

``--write PATH`` renders ``docs/review/varga-review-pack.md`` from the code itself (so the pack
never differs from what the app calculates and holds): how JyotAI calculates each divisional chart,
each with its verse, the variants and a question (Part 1), and the four readings
(``knowledge.varga_interpretation``) with each reading's verse and Approve / Approve with my edit /
Hold / Reject (Part 2).

``--apply PATH --approved-on YYYY-MM-DD [--channel TEXT]`` records his ticks on the readings as
the transit pack does: "Approve" -> ``REVIEWER_APPROVED``; "Approve with my edit" -> the edited text
(it must pass the varga reading guard, else it is refused and named); "Hold" -> ``HELD``;
"Reject" -> ``REJECTED``.  Since NEXT-V1-ENABLE-ALL the readings are shown on the owner's
approval with his review pending; only his verdict makes one "Reviewed by Pandit Shastri".

``--pdf`` prints the pack to ``docs/review/varga-review-pack.pdf`` (local headless Chrome) and
copies it to ``~/Desktop/jyotai-review/varga-pack.pdf``.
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

from astrologer.application.vargas import D7_NOTE, METHODS, NAMES, VARGA_CHARTS
from astrologer.composition.varga_guard import varga_reading_violation
from astrologer.knowledge.owner_approval import OPEN_FOR_REVIEW, status_counts
from astrologer.knowledge.reviewer_identity import REVIEWER_NAME
from astrologer.knowledge.varga_interpretation import (
    CORPUS_FILE,
    METHOD_SOURCE_IDS,
    VARGA_SOURCES,
    ReviewerApproval,
    VargaInterpretationCorpus,
    VargaReading,
    active_varga_interpretation,
)

API_DATA: Final = Path(__file__).resolve().parent / "data"
PACK_PDF: Final = Path("docs/review/varga-review-pack.pdf")
DESKTOP_PDF: Final = Path.home() / "Desktop" / "jyotai-review" / "varga-pack.pdf"
_DEFAULT_CHANNEL: Final = "written verdicts relayed by the project owner"
CROSSCHECK_DOC: Final = "docs/validation/VARGAS-CROSSCHECK.md"
TITLE: Final = "Divisional charts D2, D4, D7 and D24: review pack for Pandit Shastri"

# (title, how JyotAI does it, the source ids shown, the question)
QUESTIONS: Final[tuple[tuple[str, str, tuple[str, ...], str], ...]] = (
    (
        "D2 (Hora): the Sun's and the Moon's halves",
        "JyotAI follows v.4 and the edition's table (PDF p. 46): in an odd sign the first 15° are "
        "the Sun's hora and the last 15° the Moon's; in an even sign the reverse. The D2 chart is "
        "drawn with the Sun's hora as Leo and the Moon's as Cancer, the signs they rule, so every "
        "point of the D2 is in Leo or Cancer. The edition's example (a Lagna at 15°22′57″ of "
        "Capricorn as printed there, 15°22′37″ in the other examples: an even sign, past 15°, "
        "so the second hora, the Sun's) agrees. The last line of v.5 (मेषादि "
        "तासां होराणां परिवृत्तिद्वयं भवेत्, the 24 horas from Aries in two rounds) is read by "
        "some as a different, cyclical hora, in which the halves run Aries, Taurus, Gemini … "
        "round the zodiac twice; other works give still other hora methods. JyotAI does not use "
        "them.",
        ("bphs.hi.shodashavarga.v4-5",),
        "Is the Sun and Moon hora the one to show beside a wealth answer? Is drawing it as Leo "
        "and Cancer right? How do you read v.5's last line?",
    ),
    (
        "D4 (Chaturthamsha): the 1st, 4th, 7th and 10th signs",
        "JyotAI follows v.8 and the edition's table (PDF p. 47): four parts of 7°30′, belonging "
        "to the sign itself and to the 4th, 7th and 10th signs from it. The edition's example "
        "(15°22′37″ of Capricorn: the 3rd part, Cancer, the Moon's) agrees. The next chapter's "
        "v.2 names the D4 for fortune (भाग्य), not for land, a home or vehicles; JyotAI shows the "
        "D4 beside Property answers because the owner asked for it.",
        ("bphs.hi.shodashavarga.v8", "bphs.hi.shodashavarga_viveka.v2"),
        "Is this your method for the D4? Is the D4 right beside a Property answer, and if so, "
        "from which source?",
    ),
    (
        "D7 (Saptamsha): odd signs from themselves, even signs from the 7th",
        "JyotAI follows v.9: seven parts of 30°/7 (4°17′08″ and a fraction), counted from the "
        "sign itself in an odd sign and from the 7th sign from it in an even sign. Three points "
        "in the edition differ from the verse, and JyotAI follows the verse each time: (a) the "
        "printed table (PDF p. 48) gives Gemini for Scorpio's 4th part, where the verse gives "
        "Leo (the 4th sign counted from Taurus); (b) it gives Libra for Pisces's 7th part, where "
        "the verse gives Pisces (the 7th counted from Virgo); (c) the worked example (a Lagna at "
        "15°22′37″ of Capricorn) calls it the 3rd part, Virgo (Mercury's), but 15°22′37″ lies in "
        "the 4th part (12°51′25″ to 17°08′34″), Libra (Venus's). " + D7_NOTE + " Every children "
        "hard guard applies to the D7 (no child's sex, number of children or childlessness, in "
        "any wording): its result is never named odd or even, and a question about odd or even "
        "signs, a sex, how many or whether the D7 shows children gets the existing one-line "
        "reply.",
        ("bphs.hi.shodashavarga.v9",),
        "Do you confirm the verse's method and the three corrections? Is there a D7 variant in "
        "your tradition JyotAI should list?",
    ),
    (
        "D24 (Chaturvimshamsha, Siddhamsha): from Leo or from Cancer",
        "JyotAI follows vv. 21-22 and the edition's table (PDF pp. 55-56): 24 parts of 1°15′, "
        "counted forward from Leo in an odd sign and from Cancer in an even sign, round the "
        "zodiac twice. The edition's example (15°22′37″ of Capricorn: the 13th part, Cancer) "
        "agrees. In v.22 the edition's Hindi applies विलोमेन (in reverse) to the deities' order "
        "(from Bhima backwards) and its table counts the signs forward; some read विलोमेन as "
        "counting the signs backwards from Cancer in an even sign. JyotAI does not.",
        ("bphs.hi.shodashavarga.v21-22",),
        "Which reading of v.22 do you use for the signs of an even sign's parts?",
    ),
    (
        "Vargottama outside the D9",
        "Classically a planet is vargottama when it is in the same sign in the D1 and the D9. On "
        "the owner's brief JyotAI also says 'vargottama in the D2' (or D4, D7, D24) when the "
        "Lagna, the area's lord or its kāraka is in the same sign in the D1 and that chart; it "
        "says so only when it is true, as a calculated fact.",
        (),
        "Should the word be used outside the D9, or should the line say only 'the same sign'?",
    ),
    (
        "Which points are shown, and where",
        "Beside a Wealth answer JyotAI shows the D2 Lagna and the D2 signs of the 2nd lord, the "
        "11th lord and Jupiter; beside Property the D4 Lagna, the 4th lord, Mars, Jupiter and "
        "Venus; beside Children the D7 Lagna, the 5th lord and Jupiter; beside Education the D24 "
        "Lagna, the 5th lord and Mercury: the lords and kārakas each area's D1 answer already "
        "names, with the D1's lordship. The chart page shows each chart whole, with houses "
        "counted from its own Lagna.",
        (),
        "Should a divisional chart's own house lords (for example the D7's 5th lord) be shown "
        "instead, or as well?",
    ),
)


def _source_block(source_id: str) -> list[str]:
    source = VARGA_SOURCES[source_id]
    lines = [f"- **{source.cite}** ({source.locator}):", "", f"> {source.quote}", ""]
    if source.note:
        lines += [f"Note: {source.note}", ""]
    return lines


def render(corpus: VargaInterpretationCorpus) -> str:
    """The review pack as Markdown."""
    statuses = [reading.status for reading in corpus.readings]
    lines = [
        f"# {TITLE}",
        "",
        "Generated by `cd apps/api && uv run python -m astrologer.knowledge.varga_review_pack "
        "--write ../../docs/review/varga-review-pack.md` (NEXT-VARGAS-01, 2026-12-20); "
        "printable copy `docs/review/varga-review-pack.pdf` (`--pdf`).",
        "",
        "JyotAI now calculates four more divisional charts from the D1 (sidereal, Lahiri, whole "
        "signs): the D2 (Hora), the D4 (Chaturthamsha), the D7 (Saptamsha) and the D24 "
        "(Chaturvimshamsha). The chart page shows each of them; a Wealth answer shows the D2, a "
        "Property answer the D4, a Children answer the D7 and an Education answer the D24, as "
        "calculated facts (the divisional Lagna, the divisional sign of the area's lord and "
        "kāraka, and where one is in the same sign as in the D1). JyotAI gives no verdict on a "
        "divisional chart. It also shows the readings in Part 2: "
        "they carry the label \"Owner-approved; Pandit Shastri's review pending\" (the owner's "
        "decision of 2026-12-23). Your verdict on each is still needed: approve, edit, hold or "
        "reject.",
        "",
        f"- Readings `{corpus.release_id}`: {len(corpus.readings)} records; "
        f"{status_counts(statuses)}.",
        "- Calculation: `vargas-v2` (`apps/api/src/astrologer/astrology/vargas.py`), the "
        "edition's षोडशवर्गाध्यायः, read from the rendered pages of the project's PDF "
        "(2026-12-20). Verse numbers are the edition's; its colophon after the वर्गभेद section "
        "calls the chapter the fifth (पञ्चमः); other editions number their chapters "
        "differently, so the chapter is cited by name.",
        f"- Cross-check: three synthetic charts against the edition's own tables and an "
        f"independent published table: `{CROSSCHECK_DOC}`.",
        "",
        "## How to review",
        "",
        "1. **Part 1**: read each method and its verse, and write your answer after "
        "`Your answer:`. A calculation changes only with the owner's decision and a new "
        "benchmark.",
        "2. **Part 2**: for each reading, tick exactly one box: `Approve`; `Approve with my edit` "
        "and write your text after `Edit:` on the same line (it must pass the same guards: no "
        "verdict, certainty or fear word, no word naming a sex and no count of children); "
        "`Hold`; or `Reject`.",
        "3. Hand the pack back to the owner with the date.",
        "",
        "## Part 1. How JyotAI calculates the four divisional charts",
        "",
    ]
    for index, (title, how, source_ids, question) in enumerate(QUESTIONS, 1):
        lines += [f"### 1.{index}. {title}", "", how, ""]
        if index <= len(VARGA_CHARTS):
            kind = VARGA_CHARTS[index - 1]
            lines += [f"What the app shows as the method ({NAMES[kind]}): {METHODS[kind]}", ""]
        if source_ids:
            lines += ["Source:" if len(source_ids) == 1 else "Sources:", ""]
            for source_id in source_ids:
                lines += _source_block(source_id)
        lines += [f"**Question:** {question}", "", "Your answer:", ""]
    lines += [
        f"## Part 2. Readings ({len(corpus.readings)}; owner-approved, your review pending)",
        "",
        "Written by Claude Opus 5.5 in the engineering session (no API call), one per divisional "
        "chart, each saying what the edition's षोडशवर्गविवेकाध्यायः names that chart for. Each "
        "is shown word for word with the chart on the chart page and beside its area's answer; "
        'once you approve one, its label becomes "Reviewed by Pandit Shastri". No reading of a '
        "planet's placement in a divisional chart is drafted: no verse read gives one, and "
        "JyotAI invents no rule.",
        "",
    ]
    for index, reading in enumerate(corpus.readings, 1):
        kind = next(kind for kind in VARGA_CHARTS if kind.value == reading.chart_type)
        lines += [f"### R{index}. {NAMES[kind]} · `{reading.reading_id}`", ""]
        lines += [f"> {reading.text}", ""]
        lines += [f"The verse ({reading.verse}), as printed:", ""]
        lines += _source_block(reading.source_ids[0])
        lines += [f"Calculated by: {VARGA_SOURCES[METHOD_SOURCE_IDS[kind]].cite}.", ""]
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
        "Engineering runs `--apply` with the date you give: an approved reading is shown with "
        'its chart and beside its area\'s answer with the label "Reviewed by Pandit Shastri"; an '
        "edit is checked by the same guards first; a held or rejected reading is not shown. Your "
        "answers in Part 1 are recorded by hand.",
    ]
    return "\n".join(lines).rstrip() + "\n"


# --- recording his verdicts ---------------------------------------------------------------------

_HEADING: Final = re.compile(r"^### R\d+\. .*?`(?P<reading_id>[^`]+)`", re.M)
_TICK: Final = re.compile(r"^- \[[xX]\] (?P<choice>.+?)\s*$", re.M)
_EDIT: Final = re.compile(r"^Edit:[ \t]*(?P<text>.*)$", re.M)


def apply_review(
    sheet: str,
    corpus: VargaInterpretationCorpus,
    *,
    approved_on: date,
    channel: str = _DEFAULT_CHANNEL,
) -> tuple[VargaInterpretationCorpus, dict[str, list[str]]]:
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
    readings: list[VargaReading] = []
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
        if (problem := varga_reading_violation(text)) is not None:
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
    """The pack as a printable PDF (``docs/review/varga-review-pack.pdf``) and its copy."""
    from astrologer.knowledge.review_pack import (
        export_pdf,
        find_repository_root,
        markdown_to_html,
    )

    root = find_repository_root(Path.cwd())
    pdf_path = root / PACK_PDF
    html_path = pdf_path.with_suffix(".html")
    html_path.write_text(markdown_to_html(markdown, TITLE), encoding="utf-8")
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
    parser = argparse.ArgumentParser(description="Divisional charts review pack.")
    parser.add_argument("--write", type=Path, help="render the review pack to this path")
    parser.add_argument("--apply", type=Path, help="record the reviewer's ticks of this pack")
    parser.add_argument("--approved-on", type=date.fromisoformat)
    parser.add_argument("--channel", default=_DEFAULT_CHANNEL)
    parser.add_argument("--pdf", action="store_true", help="also print the pack to PDF")
    parser.add_argument("--desktop", type=Path, default=DESKTOP_PDF, help="the PDF's copy")
    args = parser.parse_args(argv)
    corpus = active_varga_interpretation()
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
