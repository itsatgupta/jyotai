"""NEXT-V121: the Hindi of the readings the owner released from the fear rule (2026-12-24).

A released reading (``knowledge.fear_sweep.RELEASED``) is shown again as soon as it leaves the list
of holds, under the approval its record always kept.  Its Hindi has a record of its own whose
status was ``HELD``; this puts back the status that approval gives, "Reviewed by Pandit Shastri".
It approves nothing: a text the reviewer did not approve, or one the English or the Hindi guard
still names, is refused.

    uv run python -m astrologer.knowledge.fear_release
"""

import json
import sys

from astrologer.composition.fear_guard import fear_sweep_violation
from astrologer.knowledge.fear_sweep import RELEASED
from astrologer.knowledge.hindi_expert_texts import (
    HindiExpertCorpus,
    load_corpus,
    unexcepted_words,
    write_corpus,
)


def release_hindi(corpus: HindiExpertCorpus) -> tuple[HindiExpertCorpus, list[str], list[str]]:
    """The record with the released texts ``REVIEWER_APPROVED`` again, the items released and the
    ones refused; unchanged (version too) when there is nothing to release."""
    sources = {text for release in RELEASED.values() for text in release.texts}
    released: list[str] = []
    refused: list[str] = []
    records = []
    for record in corpus.records:
        if record.status == "HELD" and record.source_id in sources:
            problems = list(unexcepted_words(record.english, record.draft))
            if (violation := fear_sweep_violation(record.english)) is not None:
                problems.append(violation)
            if record.approval is None:
                problems.append("not approved by the reviewer")
            if problems:
                refused.append(f"{record.item_id}: {', '.join(problems)}")
            else:
                released.append(record.item_id)
                record = record.model_copy(
                    update={
                        "status": "REVIEWER_APPROVED",
                        "hindi": record.draft,
                        "hindi_sha256": record.draft_sha256,
                        "hold": None,
                    }
                )
        records.append(record)
    if not released:
        return corpus, released, refused
    version = f"v{int(corpus.version.removeprefix('v')) + 1}"
    update = {"version": version, "records": tuple(records)}
    return corpus.model_copy(update=update), released, refused


def main() -> int:
    corpus, released, refused = release_hindi(load_corpus())
    if released:
        write_corpus(corpus)
    print(json.dumps({"released": released, "refused": refused}, ensure_ascii=False, indent=2))
    return 1 if refused else 0


if __name__ == "__main__":
    sys.exit(main())
