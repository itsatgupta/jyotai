"""NEXT-ADFIXES: no approved Hindi text says a word and then the same word in a bracket, as
"धनवान् (धनवान्)" did.  The seven texts changed lose those brackets and nothing else; the draft in
the record stays the text as Pandit Shastri approved it."""

import re

from before_v11 import hindi_v8

from astrologer.knowledge.hindi_expert_texts import approved_hindi, load_corpus, sha256

_REPEATED = re.compile(r"(?<![\u0900-\u097f])([\u0900-\u097f]+) \(\1\)")
CHANGED = {"2.27", "2.28", "2.30", "2.33", "2.37", "2.41", "5.10"}


def without_repeats(text: str) -> str:
    """A draft as it is shown: without a bracket that repeats the word before it."""
    return _REPEATED.sub(r"\1", text)


def test_no_approved_hindi_repeats_a_word_in_a_bracket() -> None:
    shown = approved_hindi().values()
    assert shown
    assert [item.item_id for item in shown if _REPEATED.search(item.hindi)] == []


def test_only_the_repeating_brackets_are_gone() -> None:
    before = {record.item_id: record for record in hindi_v8().records}
    corpus = load_corpus()
    assert corpus.version == "v9"
    assert {r.item_id for r in corpus.records if r != before[r.item_id]} == CHANGED
    for record in corpus.records:
        if record.item_id not in CHANGED:
            continue
        assert record.hindi == without_repeats(record.draft) != record.draft
        assert record.hindi_sha256 == sha256(record.hindi)
        assert record.approval is not None and not record.approval.edited
        assert "NEXT-ADFIXES" in record.approval.notes
        # The text shown is this one: its hash and guards hold.
        assert approved_hindi()[record.english].hindi == record.hindi
