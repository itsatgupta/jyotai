"""NEXT-COMMENTARY-01: the reviewer's pack for the astrologer's commentaries, and recording it.

``--write PATH`` renders ``docs/review/commentary-review.md``: one entry per commentary with its
situation, its exact deterministic condition, the rule it accompanies (when it does), the source
it cites, the draft, and Approve / Edit / Reject boxes.

``--apply PATH --approved-on YYYY-MM-DD --approved-by reviewer --channel TEXT`` reads the ticked
pack back and records it:

* "Approve" -> ``REVIEWER_APPROVED`` with the reviewer's approval (Pandit Shastri, Acharya; the
  date; how the decision reached engineering);
* "Edit" -> the text after ``Edit:`` (it must pass :func:`commentary_violation`, else it is
  refused and named), approved with ``edited: true``;
* "Reject" -> ``REJECTED``.

A block with no tick, or more than one, is left as it is.  ``--approved-by owner`` records the
project owner's approval (``OWNER_APPROVED``) instead: kept as a record, **it unlocks nothing**;
only the reviewer's approval lets the view show a commentary, labelled "Reviewed commentary".
The corpus version goes up by one when anything changed.

NEXT-COMMENTARY-02: ``--general-approval --approved-on YYYY-MM-DD --channel TEXT`` records the
reviewer's general approval of every open commentary (``REVIEWER_GENERAL_APPROVAL``, labelled
"Approved by Pandit Shastri (general approval); itemised review after launch"); the itemised
review after launch is then recorded with ``--apply --approved-by reviewer`` as before, over the
generally approved records too (each becomes ``REVIEWER_APPROVED`` or ``REJECTED``; the general
approval stays on the record as history).
"""

import argparse
import json
import re
import sys
from collections import Counter
from collections.abc import Sequence
from dataclasses import dataclass
from datetime import date
from pathlib import Path
from typing import Final, Literal

from astrologer.knowledge.commentary import (
    CORPUS_FILE,
    GENERAL_APPROVAL_LABEL,
    MAX_COMMENTARIES_PER_VIEW,
    MAX_SENTENCES,
    MIN_SENTENCES,
    REVIEWED_COMMENTARY_LABEL,
    CommentaryCorpus,
    CommentaryOwnerApproval,
    CommentaryRecord,
    CommentaryReviewerApproval,
    CommentaryReviewerGeneralApproval,
    CommentarySituation,
    PlacementClass,
    SignDignity,
    Vargottama,
    active_commentary_corpus,
    commentary_violation,
    record_problem,
    situation_catalogue,
)
from astrologer.knowledge.fear_sweep import is_held
from astrologer.knowledge.gentle_wordings import pack_line
from astrologer.knowledge.plain_words_paraphrases import active_paraphrase_corpus, rule_catalogue
from astrologer.knowledge.reviewer_identity import reviewer_record_line

API_DATA: Final = Path(__file__).resolve().parent / "data"

_TYPE_LABELS: Final = {
    "natal_rule": "natal rule",
    "timing_rule": "timing rule",
    "dasha_role": "running period",
    "synthesis": "synthesis point",
}
_TYPE_HEADINGS: Final = {
    "natal_rule": "(a) Natal rules the answer shows",
    "timing_rule": "(b) Reviewed timing rules",
    "dasha_role": "(c) The running Mahadasha or Antardasha belongs to a lord or kāraka",
    "synthesis": "(d) Synthesis points",
}
_DOMAIN_LABELS: Final = {"career": "Career", "marriage": "Marriage"}
# Records still open for the reviewer's item-by-item decision (NEXT-COMMENTARY-02: a generally
# approved record is shown, and still open for the itemised review after launch).
OPEN_STATUSES: Final = frozenset({"DRAFT", "OWNER_APPROVED", "REVIEWER_GENERAL_APPROVAL"})


def specific_judgement(situation: CommentarySituation) -> str | None:
    """Why the reviewer's specific judgement is asked on this commentary (NEXT-COMMENTARY-02,
    the owner's list: the debilitation (nīca), dignity, vargottama and kendra commentaries), or
    None."""
    condition = situation.condition
    if isinstance(condition, SignDignity) and condition.dignity == "debilitation_sign":
        return (
            "Debilitation (nīca). The draft reads a debilitated planet as qualities that come "
            "through effort and adjustment rather than ease, and says that the app does not "
            "calculate nīca-bhaṅga. Since 2026-12-20 the app checks one condition of it (Neecha "
            "Bhanga Raja yoga), so since 2026-12-25 it shows that clause as 'which this commentary "
            "does not take into account'; the rest is word for word. Sitting 1 item 21: dignity is "
            "a modifier, never 'debilitated = negative'. Please judge whether this reading and its "
            "wording are right."
        )
    if isinstance(condition, SignDignity):
        word = "own sign (svakṣetra)" if condition.dignity == "own_sign" else "exaltation (uccha)"
        return (
            f"Sign dignity: {word}. The glossary shows dignity as a calculated fact only, used to "
            "judge or weigh nothing; this draft explains what the dignity means in practice "
            "(Sitting 1 item 21: dignity is a modifier). Please judge whether it says more than "
            "the app should, and whether it reads as praise."
        )
    if isinstance(condition, Vargottama):
        return (
            "Vargottama. This would be JyotAI's first reading of the D9 (open item 14: no "
            "reviewed method for reading the D9 has been approved; the answer shows the D9 as "
            "calculated facts only). Please judge whether the reading of vargottama as "
            "consistency between the D1 and the D9 may be shown."
        )
    if isinstance(condition, PlacementClass) and condition.classification == "kendra":
        return (
            "Kendra. The draft reads the angular houses as places of action and visibility. "
            "Since 2026-12-06 it never shows where the lord's own placement rule is held or "
            "paused (owner decision; see 'Never shown with'). Please judge the kendra reading, and "
            "whether it may stand apart from the placement verse of the house the lord occupies."
        )
    return None


def _quote(text: str) -> list[str]:
    return [f"> {text}"]


def _status_line(record: CommentaryRecord) -> str:
    if record.status == "REVIEWER_GENERAL_APPROVAL" and record.general_approval is not None:
        return (
            f"**REVIEWER_GENERAL_APPROVAL** ({record.general_approval.reviewer}, "
            f"{record.general_approval.approved_on.isoformat()}): shown in the 'In plain words' "
            "panel where its situation holds (since 2026-12-11) and in the view when that is on, "
            f"labelled '{GENERAL_APPROVAL_LABEL}'; open for your itemised review"
        )
    if record.reviewer_approval is not None:
        approval = record.reviewer_approval
        return (
            f"**REVIEWER_APPROVED** ({approval.reviewer}, {approval.approved_on.isoformat()}"
            + (", edited" if approval.edited else "")
            + "): shown in the 'In plain words' panel and, when it is on, the view, labelled "
            "'Reviewed commentary'"
        )
    if record.status == "OWNER_APPROVED" and record.owner_approval is not None:
        return (
            f"**OWNER_APPROVED** ({record.owner_approval.approved_on.isoformat()}): recorded; not "
            "shown until the reviewer approves"
        )
    return f"**{record.status}**: not shown"


def render(
    corpus: CommentaryCorpus, situations: Sequence[CommentarySituation] | None = None
) -> str:
    """The review pack as Markdown."""
    catalogue = tuple(situations or situation_catalogue())
    records = {record.commentary_id: record for record in corpus.records}
    rules = {rule.rule_id: rule for rule in rule_catalogue()}
    paraphrases = {record.rule_id: record for record in active_paraphrase_corpus().records}
    counts: Counter[tuple[str, str]] = Counter(
        (situation.domain, situation.type) for situation in catalogue
    )
    statuses = Counter(record.status for record in corpus.records)
    held = [r.commentary_id for r in corpus.records if is_held(r.commentary_id)]
    open_count = sum(1 for record in corpus.records if record.status in OPEN_STATUSES)
    general = next(
        (r.general_approval for r in corpus.records if r.general_approval is not None), None
    )
    status_word = (
        "IN REVIEW"
        if open_count and (statuses.get("REVIEWER_APPROVED") or statuses.get("REJECTED"))
        else "REVIEWED"
        if not open_count and statuses.get("REVIEWER_APPROVED")
        else "GENERAL APPROVAL, ITEMISED REVIEW AFTER LAUNCH"
        if statuses.get("REVIEWER_GENERAL_APPROVAL")
        else "DRAFT"
    )
    lines = [
        "# The astrologer's commentary: review pack for the expert reviewer",
        "",
        f"**Status: {status_word}.** Corpus `{corpus.release_id}`: {len(corpus.records)} "
        f"commentaries; {statuses.get('DRAFT', 0)} DRAFT, {statuses.get('OWNER_APPROVED', 0)} "
        f"OWNER_APPROVED, {statuses.get('REVIEWER_GENERAL_APPROVAL', 0)} "
        f"REVIEWER_GENERAL_APPROVAL, {statuses.get('REVIEWER_APPROVED', 0)} REVIEWER_APPROVED, "
        f"{statuses.get('REJECTED', 0)} REJECTED.",
        "",
        "Generated by `cd apps/api && uv run python -m astrologer.knowledge.commentary_review "
        "--write ../../docs/review/commentary-review.md` (NEXT-COMMENTARY-01, -02). Edit only the "
        "checkboxes and the `Edit:` / `Notes:` lines; engineering records them with `--apply`. "
        "The printable copy for the sitting is `docs/review/sitting-2-pack.pdf`.",
        "",
        *(
            [
                "**Your approval as a whole.** "
                f"{statuses['REVIEWER_APPROVED']} commentaries are recorded as approved by you; "
                f'the app labels each "{REVIEWED_COMMENTARY_LABEL}" with the date. Held from '
                "display by the owner's fear rule although approved: "
                f"{', '.join(f'`{item}`' for item in held)}. "
                f"{' '.join(filter(None, map(pack_line, held)))}",
                "",
            ]
            if statuses.get("REVIEWER_APPROVED")
            else []
        ),
        f"Reviewer on record: {reviewer_record_line()}.",
        "",
        "## What this is",
        "",
        "The Astrologer's view (written by AI under each answer, from the evidence only) has "
        "too little approved meaning to work with, so it mostly restates the facts. These "
        "commentaries are explanations written **in advance**, one per situation the app can "
        "show and detect deterministically, in the voice of a senior astrologer explaining to a "
        "client what the situation means in practice and what to reflect on. The view may only "
        "**weave in** a commentary you approved, word for word; it never writes new meaning at "
        "runtime.",
        "",
        *(
            [
                f"**Your general approval ({general.approved_on.isoformat()}).** You approved "
                "all the commentaries in general for launch and will review each in detail once "
                f"the app is live ({general.channel}). Each is recorded as "
                "REVIEWER_GENERAL_APPROVAL, not as an item-by-item approval. Since 2026-12-11 "
                "(the project owner's decision) the app shows it word for word, labelled "
                f'"{GENERAL_APPROVAL_LABEL}", in the "In plain words" panel of an answer where '
                "its situation holds, at most two per answer, chosen as the Astrologer's view "
                "would choose them; the view itself stays switched off. Your general approval "
                "promotes no "
                "provisional rule, releases no held or paused verse and changes no guard. This "
                "pack is for your itemised review: an approval then shows the commentary "
                f'labelled "{REVIEWED_COMMENTARY_LABEL}"; an edit replaces its text; a '
                "rejection removes it from the app.",
            ]
            if general is not None
            else [
                "**Nothing in this pack is shown to anyone yet.** Every draft is DRAFT. Only your "
                "approval (Pandit Shastri) lets the app show a commentary, labelled "
                f'"{REVIEWED_COMMENTARY_LABEL}"; the project owner\'s approval alone is recorded '
                "but does not unlock one.",
            ]
        ),
        "",
        "Approving a commentary admits no rule and changes no reviewed wording: the rule shown in "
        "the answer stays as admitted (a provisional rule stays provisional).",
        "",
        "How the drafts were made: written by engineering's AI assistant (Claude Opus 5.5) in "
        "the working session of 2026-12-06, without an API call, grounded in the rules the app "
        "shows, their owner-approved plain words and standard Parashari practice. Each draft "
        f"has {MIN_SENTENCES} to {MAX_SENTENCES} sentences and passed every automated check the "
        "app applies: no number, date, time span, sign, nakshatra, or planet or house the "
        "situation does not name; no prediction ('will'), certainty or guarantee wording; no "
        "ranking, comparison or judging word (good, strong, favourable, …); no remedy, health or "
        "fear-based word; no source, verse or reviewer named in the text (the source is cited "
        "separately below); every domain guard (Marriage, Wealth, Property, Education, Children) "
        "and the children guard. The checks cannot judge doctrine or sense: that is your "
        "reading.",
        "",
        "Sources: where this repository holds a locator of the selected edition (the "
        "bhāvesha-phala verses of the 10th and 7th lords, the two timing verses, the kāraka "
        "verse of Venus), the draft cites it. Where it holds none (sign dignity, kendra and "
        "trikona, vargottama, the Lagna lord), the draft cites the Parashari **principle** and "
        "says no verse has been located; please supply the verse if you want one recorded. No "
        "verse number was guessed.",
        "",
        f"How the view uses them (owner's decisions, 2026-12-06): at most "
        f"{MAX_COMMENTARIES_PER_VIEW} commentaries per answer, taken in this order: a timing "
        "rule's, a natal rule's, a running period's, a synthesis point's; each only when its "
        "condition holds for the chart and the answer. A synthesis point (and, since "
        "2026-12-12, a running period of the 10th or the 7th lord) is never shown where the "
        "natal rule of the house whose lord it speaks about is held or paused for that lord's "
        "placement (each such entry says where). A commentary on a provisional rule is shown "
        "wherever that rule is: since 2026-12-12 by default, as the rule is under the general "
        "approval. A commentary may stand in for its "
        "rule's plain words, but the view still names the rule. The whole view stays within "
        "400 words. A commentary is shown exactly as approved; an edit to a rule or to a "
        "condition makes the approval stale until you approve again.",
        "",
        "Flagged for your specific judgement (⚑): the debilitation (nīca), sign dignity, "
        "vargottama and kendra commentaries; each says why.",
        "",
        "## How to review",
        "",
        "For each commentary tick exactly one box:",
        "",
        "- **Approve**: the text is right as written, and its condition and source fit it.",
        f"- **Edit**: write your text on the `Edit:` line ({MIN_SENTENCES} to {MAX_SENTENCES} "
        "sentences; the same automated checks run on it, and engineering tells you if one "
        "fails).",
        "- **Reject**: the app never shows this commentary.",
        "",
        "Write anything else (a verse to cite, a doubt about the condition) on the `Notes:` "
        "line. Hand the pack back with the date of your decision and how it reached "
        "engineering; engineering records it with `--apply --approved-by reviewer`.",
        "",
        "## Summary",
        "",
        "| Type | Career | Marriage | All |",
        "| --- | --- | --- | --- |",
    ]
    for kind, heading in _TYPE_HEADINGS.items():
        career, marriage = counts.get(("career", kind), 0), counts.get(("marriage", kind), 0)
        lines.append(f"| {heading} | {career} | {marriage} | {career + marriage} |")
    total_career = sum(v for (domain, _kind), v in counts.items() if domain == "career")
    total_marriage = sum(v for (domain, _kind), v in counts.items() if domain == "marriage")
    lines += [
        f"| **All** | **{total_career}** | **{total_marriage}** | "
        f"**{total_career + total_marriage}** |",
        "",
        f"Open for your decision: {open_count}.",
        "",
        "Not drafted, on purpose: the 10th lord in the 7th house (the reviewed rule's wording is "
        "paused, v.72 मद) and in the 8th (withheld, v.76): the app shows no rule there, so no "
        "natal commentary; the eight held Marriage placements of the 7th lord (wording held for "
        "your review in the final review pack); a Career kāraka (the app shows none); Marriage "
        "timing (no timing rule exists).",
        "",
    ]
    number = 0
    for domain in ("career", "marriage"):
        lines += [f"## {_DOMAIN_LABELS[domain]}", ""]
        for kind, heading in _TYPE_HEADINGS.items():
            group = [s for s in catalogue if s.domain == domain and s.type == kind]
            if not group:
                continue
            lines += [f"### {heading}", ""]
            for situation in group:
                number += 1
                record = records.get(situation.situation_id)
                lines += [
                    f"#### K{number}. {_DOMAIN_LABELS[domain]} · {_TYPE_LABELS[kind]} · "
                    f"`{situation.situation_id}`",
                    "",
                    f"- **Situation:** {situation.title}",
                    f"- **Condition (deterministic):** {situation.condition.describe()}",
                ]
                if situation.rule_id is not None:
                    rule = rules.get(situation.rule_id)
                    lines.append(
                        f"- **Accompanies:** `{situation.rule_id}` ({situation.rule_version})"
                        + (" (provisional)" if situation.provisional else "")
                    )
                    if rule is not None:
                        lines.append(f"- **The rule as the answer shows it:** {rule.statement}")
                        paraphrase = paraphrases.get(rule.rule_id)
                        if paraphrase is not None and paraphrase.status == "OWNER_APPROVED":
                            lines.append(
                                "- **Its plain words (owner-approved, not independently "
                                f"certified):** {paraphrase.text}"
                            )
                if (exclusion := situation.exclusion()) is not None:
                    lines.append(f"- **Never shown with:** {exclusion}")
                if situation.note:
                    lines.append(f"- **Engineering's note:** {situation.note}")
                if (flag := specific_judgement(situation)) is not None:
                    lines.append(f"- **⚑ For your specific judgement:** {flag}")
                if record is None:
                    lines += ["- **Draft:** none", ""]
                    continue
                lines += [
                    "- **Source cited:** " + " · ".join(record.sources),
                    f"- **Status:** {_status_line(record)}",
                    "",
                    "**Draft:**",
                    "",
                    *_quote(record.text),
                    "",
                ]
                if record.status in OPEN_STATUSES:
                    lines += [
                        "- [ ] Approve",
                        "- [ ] Edit",
                        "- [ ] Reject",
                        "",
                        "Edit:",
                        "",
                        "Notes:",
                        "",
                    ]
    return "\n".join(lines).rstrip() + "\n"


# --- recording the reviewer's ticks -------------------------------------------------------------

_HEADING: Final = re.compile(r"^#### K\d+\. .*?`(?P<id>[^`]+)`", re.M)
_TICK: Final = re.compile(r"^- \[[xX]\] (?P<choice>Approve|Edit|Reject)\s*$", re.M)
_EDIT: Final = re.compile(r"^Edit:[ \t]*(?P<text>.*)$", re.M)
_NOTES: Final = re.compile(r"^Notes:[ \t]*(?P<text>.*)$", re.M)


@dataclass(frozen=True)
class Outcome:
    approved: tuple[str, ...]
    edited: tuple[str, ...]
    rejected: tuple[str, ...]
    refused: tuple[tuple[str, str], ...]
    unticked: tuple[str, ...]


def _blocks(sheet: str) -> dict[str, str]:
    matches = list(_HEADING.finditer(sheet))
    blocks: dict[str, str] = {}
    for index, match in enumerate(matches):
        end = matches[index + 1].start() if index + 1 < len(matches) else len(sheet)
        blocks[match.group("id")] = (
            sheet[match.end() : end].split("\n## ", 1)[0].split("\n### ", 1)[0]
        )
    return blocks


def apply_review(
    sheet: str,
    corpus: CommentaryCorpus,
    *,
    approved_by: Literal["reviewer", "owner"],
    approved_on: date,
    channel: str = "",
    situations: Sequence[CommentarySituation] | None = None,
) -> tuple[CommentaryCorpus, Outcome]:
    """The corpus with the pack's ticks recorded, and what happened."""
    catalogue = {s.situation_id: s for s in (situations or situation_catalogue())}
    records = {record.commentary_id: record for record in corpus.records}
    approved: list[str] = []
    edited: list[str] = []
    rejected: list[str] = []
    refused: list[tuple[str, str]] = []
    unticked: list[str] = []
    for commentary_id, block in _blocks(sheet).items():
        record = records.get(commentary_id)
        if record is None or record.status not in OPEN_STATUSES:
            continue
        if approved_by == "owner" and record.status != "DRAFT":
            continue
        choices = [match.group("choice") for match in _TICK.finditer(block)]
        if len(choices) != 1:
            unticked.append(commentary_id)
            continue
        choice = choices[0]
        if choice == "Reject":
            if approved_by == "owner":
                # Only the reviewer rejects a commentary; the owner's tick is left open.
                unticked.append(commentary_id)
                continue
            records[commentary_id] = record.model_copy(update={"status": "REJECTED"})
            rejected.append(commentary_id)
            continue
        text = record.text
        is_edit = choice == "Edit"
        if is_edit:
            match = _EDIT.search(block)
            text = " ".join((match.group("text") if match else "").split())
            if not text:
                refused.append((commentary_id, "edit_missing"))
                continue
        situation = catalogue.get(commentary_id)
        problem = (
            "unknown_situation"
            if situation is None
            else "stale_binding"
            if situation.binding_sha256() != record.binding_sha256
            else commentary_violation(text, situation)
        )
        if problem is not None:
            refused.append((commentary_id, problem))
            continue
        notes_match = _NOTES.search(block)
        notes = " ".join((notes_match.group("text") if notes_match else "").split())
        update: dict[str, object] = {"text": text}
        if approved_by == "reviewer":
            update |= {
                "status": "REVIEWER_APPROVED",
                "reviewer_approval": CommentaryReviewerApproval(
                    approved_on=approved_on, channel=channel, edited=is_edit, notes=notes
                ),
            }
        else:
            update |= {
                "status": "OWNER_APPROVED",
                "owner_approval": CommentaryOwnerApproval(approved_on=approved_on, edited=is_edit),
            }
        records[commentary_id] = CommentaryRecord.model_validate({**record.model_dump(), **update})
        (edited if is_edit else approved).append(commentary_id)
    updated = corpus
    if approved or edited or rejected:
        updated = CommentaryCorpus.model_validate(
            {
                **corpus.model_dump(),
                "version": f"v{int(corpus.version.removeprefix('v')) + 1}",
                "records": [records[r.commentary_id].model_dump() for r in corpus.records],
            }
        )
    return updated, Outcome(
        approved=tuple(approved),
        edited=tuple(edited),
        rejected=tuple(rejected),
        refused=tuple(refused),
        unticked=tuple(unticked),
    )


GENERAL_APPROVAL_NOTE: Final = (
    "NEXT-COMMENTARY-01: senior-astrologer commentaries written in advance, one per situation the "
    "app can show (Career and Marriage first), drafted in the engineering session without an API "
    "call. NEXT-COMMENTARY-02: the reviewer's general approval of the set for launch, recorded as "
    "REVIEWER_GENERAL_APPROVAL (labelled 'Approved by Pandit Shastri (general approval); "
    "itemised review after launch'); it unlocks the commentaries for the Astrologer's view when "
    "that is enabled, promotes no provisional rule, releases no held or paused verse and changes "
    "no guard. The itemised review after launch records REVIEWER_APPROVED or REJECTED per "
    "commentary. The owner's approval alone unlocks nothing. Review pack: "
    "docs/review/commentary-review.md; printable: docs/review/sitting-2-pack.pdf."
)


@dataclass(frozen=True)
class GeneralOutcome:
    recorded: tuple[str, ...]
    refused: tuple[tuple[str, str], ...]


def record_general_approval(
    corpus: CommentaryCorpus,
    *,
    approved_on: date,
    channel: str,
    situations: Sequence[CommentarySituation] | None = None,
) -> tuple[CommentaryCorpus, GeneralOutcome]:
    """NEXT-COMMENTARY-02: the reviewer's general approval of every open commentary (DRAFT or
    OWNER_APPROVED) recorded as ``REVIEWER_GENERAL_APPROVAL``.  A record that could not be shown
    anyway (a stale binding, an unlisted source, a failed check) is refused and named; a record
    the reviewer already decided item by item is left as it is."""
    catalogue = tuple(situations or situation_catalogue())
    approval = CommentaryReviewerGeneralApproval(approved_on=approved_on, channel=channel)
    recorded: list[str] = []
    refused: list[tuple[str, str]] = []
    records: list[CommentaryRecord] = []
    for record in corpus.records:
        if record.status not in {"DRAFT", "OWNER_APPROVED"}:
            records.append(record)
            continue
        problem = record_problem(record, catalogue)
        if problem is not None:
            refused.append((record.commentary_id, problem))
            records.append(record)
            continue
        records.append(
            CommentaryRecord.model_validate(
                {
                    **record.model_dump(),
                    "status": "REVIEWER_GENERAL_APPROVAL",
                    "general_approval": approval,
                }
            )
        )
        recorded.append(record.commentary_id)
    updated = corpus
    if recorded:
        updated = CommentaryCorpus.model_validate(
            {
                **corpus.model_dump(),
                "version": f"v{int(corpus.version.removeprefix('v')) + 1}",
                "note": GENERAL_APPROVAL_NOTE,
                "records": [record.model_dump() for record in records],
            }
        )
    return updated, GeneralOutcome(recorded=tuple(recorded), refused=tuple(refused))


def _write_corpus(corpus: CommentaryCorpus) -> None:
    (API_DATA / CORPUS_FILE).write_text(
        json.dumps(corpus.model_dump(mode="json"), indent=2, ensure_ascii=False) + "\n"
    )


def main(argv: Sequence[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description="Review pack for the astrologer's commentary.")
    parser.add_argument("--write", type=Path, help="render the review pack to this path")
    parser.add_argument("--apply", type=Path, help="record the ticks of this review pack")
    parser.add_argument("--approved-on", type=date.fromisoformat, help="the decision's date")
    parser.add_argument("--approved-by", choices=("reviewer", "owner"), default=None)
    parser.add_argument("--channel", default="", help="how the decision reached engineering")
    parser.add_argument(
        "--general-approval",
        action="store_true",
        help="record the reviewer's general approval of every open commentary",
    )
    args = parser.parse_args(argv)
    corpus = active_commentary_corpus()
    if args.general_approval:
        if args.apply is not None:
            parser.error("--general-approval and --apply are separate steps")
        if args.approved_on is None or len(args.channel.strip()) < 3:
            parser.error("--general-approval needs --approved-on YYYY-MM-DD and --channel")
        corpus, general = record_general_approval(
            corpus, approved_on=args.approved_on, channel=args.channel
        )
        _write_corpus(corpus)
        print(json.dumps(general.__dict__, indent=2, default=list))
    if args.apply is not None:
        if args.approved_on is None or args.approved_by is None:
            parser.error("--apply needs --approved-on YYYY-MM-DD and --approved-by")
        if args.approved_by == "reviewer" and len(args.channel.strip()) < 3:
            parser.error("--approved-by reviewer needs --channel (how the decision arrived)")
        corpus, outcome = apply_review(
            args.apply.read_text(),
            corpus,
            approved_by=args.approved_by,
            approved_on=args.approved_on,
            channel=args.channel,
        )
        _write_corpus(corpus)
        print(json.dumps(outcome.__dict__, indent=2, default=list))
    if args.write is not None:
        args.write.write_text(render(corpus))
    return 0


if __name__ == "__main__":
    sys.exit(main())
