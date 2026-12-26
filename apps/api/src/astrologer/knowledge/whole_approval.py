"""NEXT-V11-REVIEWED: Pandit Shastri's approval of the review packs, given as a whole.

The owner relayed on 2026-12-23 that Pandit Shastri approved every item of the six packs (Sitting 2
with the Career timing readings and the 35 commentaries; matching; yogas; transits; divisional
charts; Hindi), and keeps his written confirmation.  No ticked pack reached engineering, so the
approval is recorded on every open item **as approved as a whole**: each record says so in its
``channel``, with the date, and the item's label becomes "Reviewed by Pandit Shastri".

What it does not do:

* a reading the owner's fear sweep holds (``knowledge.fear_sweep``) keeps the approval in its record
  and is held; what was already held for its wording stays held;
* the Career timing readings P1 (whose lord it is) and P6 (how its words divide) asked the reviewer
  a question the relay does not answer: :data:`UNSETTLED` keeps them, and the Hindi of their plain
  words, under the earlier label;
* an approved Hindi text with a guard word its listed exceptions do not allow is not recorded, and
  is named;
* no wording changes: P3 and P4 are shown with the corrected quotations the pack printed (corpus
  v3 of the timing readings), and P2, P5a and P5b as printed.

``python -m astrologer.knowledge.whole_approval --approved-on YYYY-MM-DD --channel TEXT``

NEXT-V124: his answer on P1 and P6 ("approved as written") is recorded with ``--settle``: both, and
the Hindi of their plain words, become ``REVIEWER_APPROVED`` with the answer's own date.

NEXT-V130: his confirmation of the Hindi of the 67 readings is recorded with
``--confirm-readings``.  A text whose English or Hindi a guard refuses, or that the fear rule holds,
is not recorded, and is named.
"""

import argparse
import json
import sys
from collections.abc import Sequence
from datetime import date
from pathlib import Path
from typing import Any, Final

from pydantic import BaseModel

from astrologer.composition.fear_guard import fear_sweep_violation
from astrologer.knowledge import (
    commentary,
    general_approval,
    hindi_expert_texts,
    matching_interpretation,
    transit_interpretation,
    varga_interpretation,
    yoga_interpretation,
)
from astrologer.knowledge.fear_sweep import HELD_BY, HELD_ON, HOLDS
from astrologer.knowledge.owner_approval import OPEN_FOR_REVIEW, ReadingHold, approve_whole
from astrologer.knowledge.reviewer_identity import REVIEWER_NAME

DATA: Final = Path(__file__).parent / "data"
UNSETTLED: Final[dict[str, str]] = {
    "provisional.bphs.timing.career.10th_lord.dasha.v1": (
        "P1: whether v.79's clause is about the tenth or the eighth lord"
    ),
    "provisional.bphs.timing.career.5th_lord.joined_10th_lord.md.v1": (
        "P6: how the words of v.83's second line divide"
    ),
}
"""The items whose question to the reviewer the relayed approval does not answer (answered on
2026-12-24: :func:`settle_register`, :func:`settle_hindi`)."""

SETTLED_SCOPE: Final = (
    "P1 and P6 approved as written: P1 stays with the tenth lord; P6 keeps its word split and "
    "wording. The Hindi of their plain words is approved as written too."
)

ITEM_SCOPE: Final = (
    "Every item of the review packs, approved as a whole. It does not settle P1's lord or P6's "
    "word split (kept under the general approval), and it does not cover what is held for its "
    "wording or by the owner's fear rule."
)


def _write(name: str, model: BaseModel) -> None:
    text = json.dumps(model.model_dump(mode="json"), indent=2, ensure_ascii=False)
    (DATA / name).write_text(text + "\n", encoding="utf-8")


def _next(version: str) -> str:
    return f"v{int(version.removeprefix('v')) + 1}"


def review_register(
    register: general_approval.GeneralApprovalRegister, *, approved_on: date, channel: str
) -> general_approval.GeneralApprovalRegister:
    """The register with every settled item ``REVIEWER_APPROVED``."""
    items = tuple(
        item
        if item.item_id in UNSETTLED
        else item.model_copy(update={"status": "REVIEWER_APPROVED"})
        for item in register.items
    )
    return general_approval.GeneralApprovalRegister(
        version=_next(register.version),
        approval=register.approval,
        review=general_approval.ItemReview(
            approved_on=approved_on, channel=channel, scope=ITEM_SCOPE
        ),
        items=items,
    )


def review_commentaries(
    corpus: commentary.CommentaryCorpus, *, approved_on: date, channel: str
) -> commentary.CommentaryCorpus:
    """The commentaries, each open one ``REVIEWER_APPROVED``."""
    approval = commentary.CommentaryReviewerApproval(approved_on=approved_on, channel=channel)
    records = tuple(
        record
        if record.status in {"REVIEWER_APPROVED", "REJECTED"}
        else record.model_copy(
            update={"status": "REVIEWER_APPROVED", "reviewer_approval": approval}
        )
        for record in corpus.records
    )
    return corpus.model_copy(update={"version": _next(corpus.version), "records": records})


def review_hindi(
    corpus: hindi_expert_texts.HindiExpertCorpus, *, approved_on: date, channel: str
) -> tuple[hindi_expert_texts.HindiExpertCorpus, dict[str, list[str]]]:
    """The Hindi record: each open text ``REVIEWER_APPROVED``, or ``HELD`` where the fear sweep
    holds its English; one of an unsettled item, or refused by its guard, is left as it is."""
    outcome: dict[str, list[str]] = {"reviewed": [], "held": [], "unsettled": [], "refused": []}
    approval = hindi_expert_texts.HindiApproval(
        reviewer=REVIEWER_NAME, approved_on=approved_on, channel=channel, edited=False
    )
    records = []
    for record in corpus.records:
        if record.status not in OPEN_FOR_REVIEW:
            records.append(record)
            continue
        update: dict[str, Any] = {"approval": approval}
        hold = HOLDS.get(record.source_id or "")
        problem = fear_sweep_violation(record.english)
        if hold is not None or problem is not None:
            kind = hold.kind if hold else str(problem).split(":")[0].removeprefix("fear_sweep_")
            why = hold.why if hold else f"The English says: {str(problem).split(':', 1)[1]}."
            update["status"] = "HELD"
            update["hold"] = ReadingHold(held_by=HELD_BY, held_on=HELD_ON, kind=kind, reason=why)
            outcome["held"].append(record.item_id)
        elif record.source_id in UNSETTLED:
            outcome["unsettled"].append(record.item_id)
            records.append(record)
            continue
        elif words := hindi_expert_texts.unexcepted_words(record.english, record.draft):
            outcome["refused"].append(f"{record.item_id}: {', '.join(words)}")
            records.append(record)
            continue
        else:
            update["status"] = "REVIEWER_APPROVED"
            update["hindi"] = record.draft
            update["hindi_sha256"] = hindi_expert_texts.sha256(record.draft)
            outcome["reviewed"].append(record.item_id)
        records.append(record.model_copy(update=update))
    changed = {"version": _next(corpus.version), "records": tuple(records)}
    return corpus.model_copy(update=changed), outcome


def settle_register(
    register: general_approval.GeneralApprovalRegister, *, approved_on: date, channel: str
) -> general_approval.GeneralApprovalRegister:
    """NEXT-V124: the register with the :data:`UNSETTLED` items reviewed, each with its own date."""
    review = general_approval.ItemReview(
        approved_on=approved_on, channel=channel, scope=SETTLED_SCOPE
    )
    items = tuple(
        item.model_copy(update={"status": "REVIEWER_APPROVED", "review": review})
        if item.item_id in UNSETTLED
        else item
        for item in register.items
    )
    return register.model_copy(update={"version": _next(register.version), "items": items})


def is_settled_hindi(record: hindi_expert_texts.HindiExpertRecord) -> bool:
    """The Hindi of P1's and P6's plain words (part 2 of the Hindi pack).  The Hindi of the two
    readings themselves (part 5) is confirmed with the other readings' Hindi."""
    return record.source_id in UNSETTLED and record.item_id.startswith("2.")


def settle_hindi(
    corpus: hindi_expert_texts.HindiExpertCorpus, *, approved_on: date, channel: str
) -> hindi_expert_texts.HindiExpertCorpus:
    """NEXT-V124: the Hindi record with those two texts ``REVIEWER_APPROVED`` as drafted."""
    approval = hindi_expert_texts.HindiApproval(
        reviewer=REVIEWER_NAME, approved_on=approved_on, channel=channel, edited=False
    )
    records = []
    for record in corpus.records:
        if is_settled_hindi(record):
            if words := hindi_expert_texts.unexcepted_words(record.english, record.draft):
                raise ValueError(f"{record.item_id}: {', '.join(words)}")
            record = record.model_copy(
                update={
                    "status": "REVIEWER_APPROVED",
                    "hindi": record.draft,
                    "hindi_sha256": hindi_expert_texts.sha256(record.draft),
                    "approval": approval,
                }
            )
        records.append(record)
    changed = {"version": _next(corpus.version), "records": tuple(records)}
    return corpus.model_copy(update=changed)


def confirm_readings(
    corpus: hindi_expert_texts.HindiExpertCorpus, *, approved_on: date, channel: str
) -> tuple[hindi_expert_texts.HindiExpertCorpus, list[str], list[str]]:
    """NEXT-V130: the Hindi record with the readings' Hindi ``REVIEWER_APPROVED`` as drafted, the
    items approved and the ones refused."""
    approval = hindi_expert_texts.HindiApproval(
        reviewer=REVIEWER_NAME, approved_on=approved_on, channel=channel, edited=False
    )
    records, approved, refused = [], [], []
    for record in corpus.records:
        if record.status in OPEN_FOR_REVIEW and hindi_expert_texts.is_reading_hindi(record):
            words = hindi_expert_texts.unexcepted_words(record.english, record.draft)
            problem = (
                "held by the fear rule"
                if record.source_id in HOLDS
                else fear_sweep_violation(record.english) or ", ".join(words)
            )
            if problem:
                refused.append(f"{record.item_id}: {problem}")
            else:
                approved.append(record.item_id)
                record = record.model_copy(
                    update={
                        "status": "REVIEWER_APPROVED",
                        "hindi": record.draft,
                        "hindi_sha256": hindi_expert_texts.sha256(record.draft),
                        "approval": approval,
                    }
                )
        records.append(record)
    if not approved:
        return corpus, approved, refused
    changed = {"version": _next(corpus.version), "records": tuple(records)}
    return corpus.model_copy(update=changed), approved, refused


def main(argv: Sequence[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description="Record the approval of the packs as a whole.")
    parser.add_argument("--approved-on", type=date.fromisoformat, required=True)
    parser.add_argument("--channel", required=True, help="how the decision reached engineering")
    parser.add_argument("--settle", action="store_true", help="record the answer on P1 and P6")
    parser.add_argument(
        "--confirm-readings", action="store_true", help="record his approval of the readings' Hindi"
    )
    args = parser.parse_args(argv)
    on, channel = args.approved_on, args.channel
    register = general_approval.active_general_approvals()
    if args.confirm_readings:
        confirmed, approved, refused = confirm_readings(
            hindi_expert_texts.load_corpus(), approved_on=on, channel=channel
        )
        if not approved and not refused:
            parser.error("the readings' Hindi is already confirmed")
        hindi_expert_texts.write_corpus(confirmed)
        print(json.dumps({"reviewed": len(approved), "refused": refused}, ensure_ascii=False))
        return 0
    if args.settle:
        if all(i.status == "REVIEWER_APPROVED" for i in register.items if i.item_id in UNSETTLED):
            parser.error("the answer on P1 and P6 is already recorded")
        hindi = settle_hindi(hindi_expert_texts.load_corpus(), approved_on=on, channel=channel)
        settled = settle_register(register, approved_on=on, channel=channel)
        _write(general_approval.REGISTER_FILE, settled)
        hindi_expert_texts.write_corpus(hindi)
        print(json.dumps({"settled": list(UNSETTLED)}, indent=2))
        return 0
    if register.review is not None:
        parser.error("the approval as a whole is already recorded")
    outcome: dict[str, Any] = {}
    for module, corpus in (
        (matching_interpretation, matching_interpretation.active_matching_interpretation()),
        (yoga_interpretation, yoga_interpretation.active_yoga_interpretation()),
        (transit_interpretation, transit_interpretation.active_transit_interpretation()),
        (varga_interpretation, varga_interpretation.active_varga_interpretation()),
    ):
        approval = module.ReviewerApproval(reviewer=REVIEWER_NAME, approved_on=on, channel=channel)
        updated, reviewed, held = approve_whole(corpus, approval)
        _write(module.CORPUS_FILE, updated)
        outcome[module.CORPUS_FILE] = {"reviewed": len(reviewed), "held": held}
    reviewed_register = review_register(register, approved_on=on, channel=channel)
    _write(general_approval.REGISTER_FILE, reviewed_register)
    ids = [item.item_id for item in reviewed_register.items if item.status == "REVIEWER_APPROVED"]
    outcome[general_approval.REGISTER_FILE] = {
        "reviewed": len([item for item in ids if item not in HOLDS]),
        "held": [item for item in ids if item in HOLDS],
        "kept_under_the_general_approval": UNSETTLED,
    }
    library = review_commentaries(
        commentary.active_commentary_corpus(), approved_on=on, channel=channel
    )
    _write(commentary.CORPUS_FILE, library)
    done = [r.commentary_id for r in library.records if r.status == "REVIEWER_APPROVED"]
    outcome[commentary.CORPUS_FILE] = {
        "reviewed": len([item for item in done if item not in HOLDS]),
        "held": [item for item in done if item in HOLDS],
    }
    hindi, hindi_outcome = review_hindi(
        hindi_expert_texts.load_corpus(), approved_on=on, channel=channel
    )
    hindi_expert_texts.write_corpus(hindi)
    outcome[hindi_expert_texts.RECORD.name] = {
        **hindi_outcome,
        "reviewed": len(hindi_outcome["reviewed"]),
    }
    print(json.dumps(outcome, ensure_ascii=False, indent=2))
    return 0


if __name__ == "__main__":
    sys.exit(main())
