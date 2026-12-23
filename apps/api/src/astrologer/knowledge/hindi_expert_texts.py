"""NEXT-HINDI-02: the record of the Hindi drafts of the expert-held texts, and its approval path.

Every expert-held text a Hindi answer keeps in English (the admitted rule texts, their plain-words
paraphrases and the astrologer's commentaries: ``knowledge.hindi_review_pack.parts``) has one
record in ``knowledge/data/jyotish-hindi-expert-texts.json``: its English as shown, its Hindi
draft (``localization.expert_hindi``), each bound to its SHA-256, and a status:

* ``DRAFT``: shown nowhere (the answer shows the English with one Hindi note);
* ``REVIEWER_APPROVED``: approved by the reviewer (Pandit Shastri) as drafted or with his edit; a
  Hindi answer then shows this Hindi instead of the English and the note;
* ``REJECTED``: the answer keeps the English with the note.

:func:`apply_review` records the reviewer's ticks from the pack
(``docs/review/hindi-review-pack.md``; ``python -m astrologer.knowledge.hindi_review_pack --apply
PACK --approved-on YYYY-MM-DD --channel TEXT``): Approve, Edit (his wording after ``Edit:``) or
Reject, one tick per item.  The pack's first printing is read too:
"स्वीकृत (Approve)",
"बदलाव चाहिए (Change requested)" with
"आपके शब्द (Your wording):".
An approved or edited Hindi may contain a Hindi guard word only where the item's
approved exception allows it (``localization.expert_hindi_exceptions``); otherwise it is refused
and named.  A record whose English or Hindi no longer matches its hash, or whose Hindi has a guard
word no exception allows, is not shown (:func:`approved_hindi`).  Nothing is approved here.
"""

import hashlib
import json
import re
from collections.abc import Mapping
from dataclasses import dataclass
from datetime import date
from functools import cache
from pathlib import Path
from typing import Final, Literal

from pydantic import BaseModel, ConfigDict

from astrologer.composition.hindi_guard import hindi_guard_violations
from astrologer.knowledge.reviewer_identity import REVIEWER_NAME
from astrologer.localization.expert_hindi_exceptions import allowed_words

RECORD: Final = Path(__file__).parent / "data" / "jyotish-hindi-expert-texts.json"
CORPUS_ID: Final = "jyotish.hindi.expert-texts"
Status = Literal["DRAFT", "REVIEWER_APPROVED", "REJECTED"]


def sha256(text: str) -> str:
    return hashlib.sha256(text.encode()).hexdigest()


class HindiApproval(BaseModel):
    model_config = ConfigDict(frozen=True, extra="forbid")

    reviewer: str
    approved_on: date
    channel: str
    edited: bool
    notes: str = ""


class HindiExpertRecord(BaseModel):
    """One expert-held text and its Hindi."""

    model_config = ConfigDict(frozen=True, extra="forbid")

    item_id: str
    """The pack's item ("1.2": part 1, item 2)."""
    source_id: str | None
    """The rule, paraphrase or commentary id the text belongs to."""
    english: str
    english_sha256: str
    draft: str
    draft_sha256: str
    status: Status = "DRAFT"
    hindi: str | None = None
    """The approved Hindi (the draft, or the reviewer's edit); None until approved."""
    hindi_sha256: str | None = None
    approval: HindiApproval | None = None


class HindiExpertCorpus(BaseModel):
    model_config = ConfigDict(frozen=True, extra="forbid")

    corpus_id: Literal["jyotish.hindi.expert-texts"] = CORPUS_ID
    version: str
    reviewer: str = REVIEWER_NAME
    records: tuple[HindiExpertRecord, ...]


def build_corpus() -> HindiExpertCorpus:
    """Every item of the Hindi pack as a ``DRAFT`` record (the record's first version)."""
    from astrologer.knowledge.hindi_review_pack import parts
    from astrologer.localization.expert_hindi import DRAFTS

    records = []
    for part_id, _, items in parts():
        for index, (source_id, english) in enumerate(items, 1):
            draft = DRAFTS[english]
            records.append(
                HindiExpertRecord(
                    item_id=f"{part_id}.{index}",
                    source_id=None if source_id == "None" else source_id,
                    english=english,
                    english_sha256=sha256(english),
                    draft=draft,
                    draft_sha256=sha256(draft),
                )
            )
    return HindiExpertCorpus(version="v1", records=tuple(records))


def load_corpus(path: Path | None = None) -> HindiExpertCorpus:
    return HindiExpertCorpus.model_validate_json((path or RECORD).read_text())


def write_corpus(corpus: HindiExpertCorpus, path: Path | None = None) -> None:
    payload = corpus.model_dump(mode="json")
    (path or RECORD).write_text(json.dumps(payload, ensure_ascii=False, indent=2) + "\n")


def unexcepted_words(english: str, hindi: str) -> tuple[str, ...]:
    """The Hindi guard words in ``hindi`` that no approved exception for ``english`` allows."""
    allowed = allowed_words(sha256(english))
    return tuple(
        dict.fromkeys(word for word in hindi_guard_violations(hindi) if word not in allowed)
    )


@dataclass(frozen=True)
class ApprovedHindi:
    item_id: str
    hindi: str
    allowed: frozenset[str]
    """The guard words its approved exceptions allow."""


def approved_from(corpus: HindiExpertCorpus) -> dict[str, ApprovedHindi]:
    """English → approved Hindi, for every ``REVIEWER_APPROVED`` record still bound to its texts
    (both hashes match) whose Hindi has no guard word outside its exceptions."""
    found: dict[str, ApprovedHindi] = {}
    for record in corpus.records:
        if record.status != "REVIEWER_APPROVED" or record.hindi is None:
            continue
        if record.english_sha256 != sha256(record.english):
            continue
        if record.hindi_sha256 != sha256(record.hindi):
            continue
        if unexcepted_words(record.english, record.hindi):
            continue
        found[record.english] = ApprovedHindi(
            item_id=record.item_id,
            hindi=record.hindi,
            allowed=allowed_words(record.english_sha256),
        )
    return found


@cache
def approved_hindi() -> Mapping[str, ApprovedHindi]:
    """The approved Hindi of the expert-held texts, read once per process (none yet)."""
    if not RECORD.exists():
        return {}
    return approved_from(load_corpus())


# --- recording the reviewer's ticks ---------------------------------------------------------------

_HEADING: Final = re.compile(r"^### (?P<item>\d+\.\d+) `(?P<source>[^`]*)`", re.M)
_ENGLISH: Final = re.compile(r"^English \(as shown\): (?P<text>.+)$", re.M)
_TICK: Final = re.compile(
    r"^- \[[xX]\] (?P<choice>Approve|Edit|Reject|स्वीकृत \(Approve\)|"
    r"बदलाव चाहिए \(Change requested\))",
    re.M,
)
_WORDING: Final = re.compile(
    r"^(?:Edit(?: \(आपके शब्द\))?|आपके शब्द \(Your wording\)):[ \t]*(?P<same>.*)\n"
    r"(?:[ \t]*\n)*(?P<next>(?![-#]|Notes|English|हिंदी)[^\n]*)?",
    re.M,
)
_NOTES: Final = re.compile(r"^Notes(?: \(टिप्पणी\))?:[ \t]*(?P<text>.*)$", re.M)
_CHOICES: Final[dict[str, str]] = {
    "Approve": "approve",
    "स्वीकृत (Approve)": "approve",
    "Edit": "edit",
    "बदलाव चाहिए (Change requested)": "edit",
    "Reject": "reject",
}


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
        blocks[match.group("item")] = sheet[match.end() : end].split("\n## ", 1)[0]
    return blocks


def _wording(block: str) -> str:
    found = _WORDING.search(block)
    if found is None:
        return ""
    text = found.group("same").strip() or (found.group("next") or "").strip()
    return " ".join(text.split())


def apply_review(
    sheet: str,
    corpus: HindiExpertCorpus,
    *,
    approved_on: date,
    channel: str,
) -> tuple[HindiExpertCorpus, Outcome]:
    """The record with the reviewer's ticks from ``sheet``, and what happened.  An item needs
    exactly one tick; its block's English must be the record's (else it is refused as stale)."""
    if not channel.strip():
        raise ValueError("--channel: how the reviewer's decision reached engineering")
    records = {record.item_id: record for record in corpus.records}
    approved: list[str] = []
    edited: list[str] = []
    rejected: list[str] = []
    refused: list[tuple[str, str]] = []
    unticked: list[str] = []
    for item_id, block in _blocks(sheet).items():
        record = records.get(item_id)
        if record is None or record.status != "DRAFT":
            continue
        choices = [_CHOICES[match.group("choice")] for match in _TICK.finditer(block)]
        if len(choices) != 1:
            unticked.append(item_id)
            continue
        english = _ENGLISH.search(block)
        if english is None or english.group("text").strip() != record.english:
            refused.append((item_id, "stale: the English in the pack is not the record's"))
            continue
        choice = choices[0]
        if choice == "reject":
            records[item_id] = record.model_copy(update={"status": "REJECTED"})
            rejected.append(item_id)
            continue
        hindi = record.draft
        if choice == "edit":
            hindi = _wording(block)
            if not hindi:
                refused.append((item_id, "change requested without the reviewer's wording"))
                continue
            if not re.search(r"[\u0900-\u097f]", hindi) or re.search(r"[०-९]", hindi):
                refused.append((item_id, "the wording must be Hindi with Western digits"))
                continue
        words = unexcepted_words(record.english, hindi)
        if words:
            refused.append(
                (item_id, "guard words without an approved exception: " + ", ".join(words))
            )
            continue
        notes = _NOTES.search(block)
        records[item_id] = record.model_copy(
            update={
                "status": "REVIEWER_APPROVED",
                "hindi": hindi,
                "hindi_sha256": sha256(hindi),
                "approval": HindiApproval(
                    reviewer=REVIEWER_NAME,
                    approved_on=approved_on,
                    channel=channel.strip(),
                    edited=choice == "edit",
                    notes=" ".join((notes.group("text") if notes else "").split()),
                ),
            }
        )
        (edited if choice == "edit" else approved).append(item_id)
    updated = corpus
    if approved or edited or rejected:
        updated = corpus.model_copy(
            update={
                "version": f"v{int(corpus.version.removeprefix('v')) + 1}",
                "records": tuple(records[record.item_id] for record in corpus.records),
            }
        )
    return updated, Outcome(
        approved=tuple(approved),
        edited=tuple(edited),
        rejected=tuple(rejected),
        refused=tuple(refused),
        unticked=tuple(unticked),
    )
