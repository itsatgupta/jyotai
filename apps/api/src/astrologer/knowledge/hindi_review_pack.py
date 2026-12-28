"""NEXT-HINDI-01: the Hindi review pack for Pandit Shastri (shown, his review pending).

``python -m astrologer.knowledge.hindi_review_pack --write ../../docs/review/hindi-review-pack.md``
renders, for each expert-held text (the admitted rule texts, their
plain-words paraphrases and the astrologer's commentaries), the English text as shown and its Hindi
DRAFT (``localization.expert_hindi``), with the reviewer's ticks.  Since
NEXT-V1-ENABLE-ALL the Hindi is shown in Hindi answers on the owner's approval of 2026-12-23, with
one note that his review is pending.  ``--pdf`` also prints
``docs/review/hindi-review-pack.pdf`` (local headless Chrome) and copies it to ``--desktop``
(default ``~/Desktop/jyotai-review/hindi-pack.pdf``).

NEXT-HINDI-02: each item has its record (``knowledge.hindi_expert_texts``) and
Approve / Edit / Reject boxes; ``--apply PACK --approved-on YYYY-MM-DD --channel TEXT`` records
the reviewer's ticks (an approved Hindi is then shown without the note; a rejected one goes
back to the English).  Each guard word of a draft is listed with its listed exception, when it has
one (``localization.expert_hindi_exceptions``): a negation as in the English, or the source's word.
"""

import argparse
import json
import shutil
import subprocess
import sys
from collections.abc import Iterator, Sequence
from datetime import date
from pathlib import Path
from typing import Any, Final

from astrologer.composition.hindi_guard import hindi_guard_violations
from astrologer.knowledge import ACTIVE_PRODUCTION_RELEASE
from astrologer.knowledge.admit02_pack_v1 import ACTIVE_PRODUCTION_RELEASE as RELEASE_V12
from astrologer.knowledge.commentary import active_commentary_corpus
from astrologer.knowledge.owner_approval import OPEN_FOR_REVIEW, OWNER_APPROVED
from astrologer.knowledge.plain_words_paraphrases import active_paraphrase_corpus
from astrologer.localization.expert_hindi import DRAFTS
from astrologer.timing_rules.registry import get_active_timing_release

PACK_PDF: Final = Path("docs/review/hindi-review-pack.pdf")
OPEN_PACK_PDF: Final = Path("docs/review/hindi-readings-pack.pdf")
DESKTOP_PDF: Final = Path.home() / "Desktop" / "jyotai-review" / "hindi-pack.pdf"
TITLE: Final = "JyotAI: Hindi review pack (हिंदी समीक्षा)"
_KEYS: Final = ("statement", "reviewed_interpretation", "reviewed_statement")


def _statements(value: Any, rule: str | None = None) -> Iterator[tuple[str, str]]:
    if isinstance(value, dict):
        rule = value.get("rule_id", value.get("interpretation_id", rule))
        for key, item in value.items():
            if key in _KEYS and isinstance(item, str) and len(item) > 40:
                yield str(rule), item
            else:
                yield from _statements(item, rule)
    elif isinstance(value, list):
        for item in value:
            yield from _statements(item, rule)


def parts() -> tuple[tuple[str, str, tuple[tuple[str, str], ...]], ...]:
    """(part id, title, ((item id, English text), …)) for the three parts of the pack."""
    seen: dict[str, str] = {}
    # What was added after release v12 comes last, so the items keep their numbers.
    for source in (
        RELEASE_V12.model_dump(mode="json"),
        get_active_timing_release().model_dump(mode="json"),
        ACTIVE_PRODUCTION_RELEASE.model_dump(mode="json"),
    ):
        for rule, text in _statements(source):
            seen.setdefault(text, rule)
    admitted = tuple((rule, text) for text, rule in seen.items())
    paraphrases = tuple(
        (record.rule_id, record.text) for record in active_paraphrase_corpus().records
    )
    commentaries = tuple(
        (record.commentary_id, record.text) for record in active_commentary_corpus().records
    )
    return (
        ("1", "Admitted rule texts (the reviewed rules and timing rules)", admitted),
        ("2", 'Their plain-words paraphrases ("In plain words", owner-approved)', paraphrases),
        ("3", "The astrologer's commentaries (under your general approval)", commentaries),
    )


def reading_parts() -> tuple[tuple[str, str, tuple[tuple[str, str], ...]], ...]:
    """Parts 4 and 5 (NEXT-V11-REVIEWED): the English readings still shown after the owner's fear
    sweep that have a Hindi draft (``localization.reading_hindi``), in the drafts' order."""
    from astrologer.knowledge.general_approval import item_identity, review_pack_items
    from astrologer.knowledge.matching_interpretation import active_matching_interpretation
    from astrologer.knowledge.transit_interpretation import active_transit_interpretation
    from astrologer.knowledge.varga_interpretation import active_varga_interpretation
    from astrologer.knowledge.yoga_interpretation import active_yoga_interpretation
    from astrologer.localization.reading_hindi import ITEMS, READING_DRAFTS

    english: dict[str, str] = {}
    for readings in (
        active_matching_interpretation().readings,
        active_yoga_interpretation().readings,
        active_transit_interpretation().readings,
        active_varga_interpretation().readings,
    ):
        english.update((reading.reading_id, reading.text) for reading in readings)
    items = {item_identity(item)[1]: item.statement for item in review_pack_items()}
    return (
        (
            "4",
            "Readings of the matching, yoga, transit and divisional-chart packs",
            tuple((key, english[key]) for key in READING_DRAFTS if key not in ITEMS),
        ),
        (
            "5",
            "The readings of Sitting 2 (placements, significations, Career timing)",
            tuple((key, items[key]) for key in ITEMS),
        ),
    )


def guard_words(hindi: str) -> tuple[str, ...]:
    """The words of a draft on a Hindi guard list, each once, in order (``category:word``)."""
    return tuple(dict.fromkeys(hindi_guard_violations(hindi)))


def _guard_line(hindi: str | None, english: str = "") -> list[str]:
    from astrologer.knowledge.hindi_expert_texts import sha256
    from astrologer.localization.expert_hindi_exceptions import EXCEPTIONS

    words = guard_words(hindi) if hindi else ()
    if not words:
        return []
    allowed = [
        f"{item.word} ({'negated' if item.kind == 'negation' else 'the source word'}: "
        f'"{item.english}")'
        for item in EXCEPTIONS.get(sha256(english)[:16], ())
    ]
    lines = [f"Guard words: {', '.join(words)}", ""]
    if allowed:
        lines += [f"Approved exceptions: {'; '.join(allowed)}", ""]
    return lines


def _status_line(record: Any) -> list[str]:
    if record is None or record.status == "DRAFT":
        return ["Status: DRAFT (shown nowhere)", ""]
    if record.status == OWNER_APPROVED:
        on = record.owner_approval.approved_on.isoformat()
        return [
            f"Status: {OWNER_APPROVED} (owner-approved {on}; shown in Hindi answers with the note "
            "that your review is pending)",
            "",
        ]
    if record.status == "HELD":
        return [
            f"Status: HELD by the owner's fear rule ({record.hold.kind}): shown nowhere, in either "
            f"language. {record.hold.reason} Any gentler wording shown in its place is in "
            "`docs/review/gentle-wording-sheet.md`.",
            "",
        ]
    if record.status == "REJECTED":
        return ["Status: REJECTED (the English is shown, with the note)", ""]
    approval = record.approval
    edited = ", edited" if approval.edited else ""
    return [
        f"Status: REVIEWER_APPROVED ({approval.reviewer}, {approval.approved_on.isoformat()}"
        f"{edited}): shown in Hindi answers",
        "",
        f"स्वीकृत हिंदी: {record.hindi}",
        "",
    ]


def render(record: Path | None = None) -> str:
    from astrologer.knowledge.hindi_expert_texts import RECORD, load_corpus

    path = record or RECORD
    records = {r.english: r for r in load_corpus(path).records} if path.exists() else {}
    all_parts = parts()
    total = sum(len(items) for _, _, items in all_parts)
    drafted = sum(text in DRAFTS for _, _, items in all_parts for _, text in items)
    lines = [
        "# Hindi review pack for Pandit Shastri (NEXT-HINDI-01)",
        "",
        "पंडित शास्त्री जी, JyotAI अब हिंदी में भी उत्तर देता है। ऐप के अपने पाठ हिंदी में दिखते हैं, और "
        "2026-12-23 से समीक्षित नियमों के पाठ, उनके सरल शब्दों में अर्थ और ज्योतिषी की टिप्पणियाँ भी संचालक "
        "की स्वीकृति से हिंदी में दिखती हैं, इस सूचना के साथ कि आपकी समीक्षा लंबित है। नीचे हर "
        "पाठ के साथ उसका हिंदी मसौदा है: कृपया हर एक पर 'स्वीकृत' या 'बदलाव चाहिए' चिह्नित करें, "
        "और आवश्यक हो तो अपने शब्द लिखें।",
        "",
        "Generated by `cd apps/api && uv run python -m astrologer.knowledge.hindi_review_pack "
        "--write ../../docs/review/hindi-review-pack.md`. The Hindi drafts were written by Claude "
        "Opus 5.5 in the engineering session, without an API call; they keep each limit of the "
        "English (by itself, does not establish, context), Sanskrit terms as the edition "
        "prints them, and Western digits. "
        f"{total} texts; {drafted} with a Hindi draft. Since 2026-12-23 they are shown in Hindi "
        "answers on the owner's approval. On 2026-12-23 you approved this pack as a whole (relayed "
        "by the owner): each item below says its status. The items still open, with the Hindi of "
        "the other readings, are in `docs/review/hindi-readings-pack.md`.",
        "",
        "Guard words: where a draft contains a word on one of the app's Hindi guard lists (most "
        'are negated, as in the English: गारंटी नहीं देता, "does not guarantee"; or the '
        "source's own word, as पूजा for worship), the item lists them. The app shows no flagged "
        "Hindi text without an approved exception for that item: each exception is listed under "
        "its item (a negation as in the English, or the source's own word).",
        "",
        "To review: tick one box per item, Approve (स्वीकृत), Edit (संशोधित: write your Hindi on "
        "the `Edit (आपके शब्द):` line) or Reject (अस्वीकृत). Engineering records the ticks with "
        "`--apply` (record `knowledge/data/jyotish-hindi-expert-texts.json`); an approved Hindi "
        "text is then shown without the note, and a rejected one goes back to the English. "
        f"{sum(r.status == OWNER_APPROVED for r in records.values())} owner-approved with your "
        "review pending, "
        f"{sum(r.status == 'REVIEWER_APPROVED' for r in records.values())} approved by you, "
        f"{sum(r.status == 'REJECTED' for r in records.values())} rejected, "
        f"{sum(r.status == 'DRAFT' for r in records.values())} DRAFT.",
        "",
    ]
    for part_id, title, items in all_parts:
        lines += [f"## Part {part_id}. {title} ({len(items)})", ""]
        for index, (item_id, text) in enumerate(items, 1):
            hindi = DRAFTS.get(text)
            item = records.get(text)
            lines += [
                f"### {part_id}.{index} `{item_id}`",
                "",
                f"English (as shown): {text}",
                "",
                f"हिंदी मसौदा: {hindi}" if hindi else "हिंदी मसौदा: (not drafted yet)",
                "",
                *_guard_line(hindi, text),
                *_status_line(item),
            ]
            if item is None or item.status in OPEN_FOR_REVIEW:
                lines += [
                    "- [ ] Approve (स्वीकृत)",
                    "- [ ] Edit (संशोधित)",
                    "- [ ] Reject (अस्वीकृत)",
                    "",
                    "Edit (आपके शब्द):",
                    "",
                    "Notes (टिप्पणी):",
                    "",
                ]
    return "\n".join(lines).rstrip() + "\n"


def _render_confirmed() -> str:
    """NEXT-V130: no Hindi awaits him; the readings' Hindi as he confirmed it."""
    from astrologer.knowledge.hindi_expert_texts import is_reading_hindi, load_corpus

    records = [r for r in load_corpus().records if is_reading_hindi(r) and r.approval is not None]
    lines = [
        "# Hindi readings pack for Pandit Shastri (NEXT-V11-REVIEWED)",
        "",
        "पंडित शास्त्री जी, इस संग्रह में अब आपके लिए कुछ बाकी नहीं है।",
        "",
        "Generated by `cd apps/api && uv run python -m astrologer.knowledge.hindi_review_pack "
        "--write-open ../../docs/review/hindi-readings-pack.md`. No Hindi text awaits your "
        f"confirmation. You confirmed these {len(records)}, the Hindi of the readings, as drafted.",
        "",
    ]
    for part_id, title, _ in reading_parts():
        own = [r for r in records if r.item_id.startswith(f"{part_id}.")]
        lines += [f"## Part {part_id}. {title} ({len(own)})", ""]
        for record in own:
            assert record.approval is not None
            lines += [
                f"### {record.item_id} `{record.source_id}`",
                "",
                f"English (as shown): {record.english}",
                "",
                f"हिंदी: {record.hindi}",
                "",
                f"Reviewed by Pandit Shastri, {record.approval.approved_on.isoformat()} "
                f"({record.approval.channel}).",
                "",
            ]
    return "\n".join(lines).rstrip() + "\n"


def render_open() -> str:
    """NEXT-V11-REVIEWED: the pack of the Hindi texts whose confirmation is open, for the next
    sitting (``docs/review/hindi-readings-pack.md``; ``--apply`` reads its ticks too)."""
    from astrologer.knowledge.hindi_expert_texts import load_corpus

    records = [r for r in load_corpus().records if r.status in OPEN_FOR_REVIEW]
    titles = {part_id: title for part_id, title, _ in (*parts(), *reading_parts())}
    if not records:
        return _render_confirmed()
    lines = [
        "# Hindi readings pack for Pandit Shastri (NEXT-V11-REVIEWED)",
        "",
        "पंडित शास्त्री जी, ये वे हिंदी पाठ हैं जिनकी आपकी पुष्टि अभी बाकी है। इनके अंग्रेज़ी पाठ ऐप में "
        "दिखते हैं, और संचालक के निर्देश पर यह हिंदी भी उसी लेबल के साथ दिखती है। कृपया हर एक पर एक चिह्न "
        "लगाएँ: स्वीकृत, संशोधित (अपने शब्द लिखें) या अस्वीकृत।",
        "",
        "Generated by `cd apps/api && uv run python -m astrologer.knowledge.hindi_review_pack "
        "--write-open ../../docs/review/hindi-readings-pack.md`. The drafts were written by Claude "
        "in the engineering session, without an API call; they keep the English's limits, the "
        "Sanskrit as the edition prints it, and Western digits. "
        f"{len(records)} texts. Each English text is shown with its own label; its Hindi is shown "
        "with the same label on the owner's instruction of 2026-12-23, and awaits your "
        "confirmation.",
        "",
        "To review: tick one box per item. Engineering records the ticks with `--apply`.",
        "",
    ]
    shown = ""
    for record in records:
        part_id = record.item_id.split(".")[0]
        if part_id != shown:
            count = sum(r.item_id.startswith(f"{part_id}.") for r in records)
            lines += [f"## Part {part_id}. {titles[part_id]} ({count})", ""]
            shown = part_id
        lines += [
            f"### {record.item_id} `{record.source_id}`",
            "",
            f"English (as shown): {record.english}",
            "",
            f"हिंदी मसौदा: {record.draft}",
            "",
            *_guard_line(record.draft, record.english),
            "- [ ] Approve (स्वीकृत)",
            "- [ ] Edit (संशोधित)",
            "- [ ] Reject (अस्वीकृत)",
            "",
            "Edit (आपके शब्द):",
            "",
            "Notes (टिप्पणी):",
            "",
        ]
    return "\n".join(lines).rstrip() + "\n"


def print_pdf(markdown: str, *, desktop: Path = DESKTOP_PDF, pack: Path = PACK_PDF) -> int:
    """The pack as a printable PDF (``docs/review/hindi-review-pack.pdf``) and its copy."""
    from astrologer.knowledge.review_pack import (
        export_pdf,
        find_repository_root,
        markdown_to_html,
    )

    root = find_repository_root(Path.cwd())
    pdf_path = root / pack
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
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--write", type=Path, help="render the review pack to this path")
    parser.add_argument("--write-open", type=Path, help="render the pack of the open items")
    parser.add_argument(
        "--add-readings",
        action="store_true",
        help="record the Hindi of the readings (with --approved-on and --channel: the owner's)",
    )
    parser.add_argument("--pdf", action="store_true", help="also print the pack to PDF")
    parser.add_argument("--desktop", type=Path, default=DESKTOP_PDF, help="the PDF's copy")
    parser.add_argument("--apply", type=Path, help="record the reviewer's ticks in this pack")
    parser.add_argument("--approved-on", type=date.fromisoformat, help="the decision's date")
    parser.add_argument("--channel", default="", help="how the decision reached engineering")
    parser.add_argument(
        "--init-record", action="store_true", help="write the DRAFT record (refused if it exists)"
    )
    args = parser.parse_args(argv)
    if args.init_record:
        from astrologer.knowledge.hindi_expert_texts import RECORD, build_corpus, write_corpus

        if RECORD.exists():
            parser.error(f"{RECORD} exists")
        write_corpus(build_corpus())
    if args.add_readings:
        from astrologer.knowledge.hindi_expert_texts import add_readings, load_corpus, write_corpus
        from astrologer.knowledge.owner_approval import OwnerApproval

        if args.approved_on is None or not args.channel.strip():
            parser.error("--add-readings needs --approved-on YYYY-MM-DD and --channel TEXT")
        given = OwnerApproval(approved_on=args.approved_on, channel=args.channel)
        with_readings, added, refused = add_readings(load_corpus(), given)
        write_corpus(with_readings)
        print(json.dumps({"added": len(added), "refused": refused}, ensure_ascii=False))
    if args.apply is not None:
        from astrologer.knowledge.hindi_expert_texts import apply_review, load_corpus, write_corpus

        if args.approved_on is None or not args.channel.strip():
            parser.error("--apply needs --approved-on YYYY-MM-DD and --channel TEXT")
        updated, outcome = apply_review(
            args.apply.read_text(),
            load_corpus(),
            approved_on=args.approved_on,
            channel=args.channel,
        )
        write_corpus(updated)
        print(json.dumps(outcome.__dict__, ensure_ascii=False, indent=2))
    if args.write is not None:
        args.write.write_text(render())
    if args.write_open is not None:
        args.write_open.write_text(render_open())
        if args.pdf:
            return print_pdf(
                render_open(),
                desktop=args.desktop.with_name("hindi-readings-pack.pdf"),
                pack=OPEN_PACK_PDF,
            )
        return 0
    if args.pdf:
        return print_pdf(render(), desktop=args.desktop)
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
