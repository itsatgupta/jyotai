"""NEXT-MATCHING-01 (owner decision, 2026-12-12): a sentence is said once.

Any sentence that would appear twice in one "In plain words" panel, or in one Astrologer's view, is
shown only the first time.  No approved text is changed: the rule decides only which sentences of
the stored texts the reader sees.  A text shown word for word with its label (a commentary) is
never shortened; its sentences count as said.
"""

import re
from collections.abc import Collection, Sequence
from typing import Final

# The sentence break of the panel's no-repeat rule (the same as the paraphrase checks and the
# tests that no panel repeats a sentence).
SENTENCE_BREAK: Final = re.compile(r"(?<=[.!?])\s+(?=[A-Z\"'(])")


def sentences(text: str, pattern: re.Pattern[str] = SENTENCE_BREAK) -> list[str]:
    """``text``'s sentences, stripped."""
    return [part.strip() for part in pattern.split(text.strip()) if part.strip()]


def _key(sentence: str) -> str:
    return " ".join(sentence.split())


def say_once(
    texts: Sequence[str],
    *,
    protected: Collection[int] = (),
    pattern: re.Pattern[str] = SENTENCE_BREAK,
) -> list[str]:
    """``texts`` in order, each without the sentences an earlier text (or an earlier sentence of
    the same text) already said; a text whose every sentence was said before becomes "".  A text
    whose index is in ``protected`` is kept whole, and its sentences count as said.  A text from
    which nothing is removed is returned unchanged (same spacing)."""
    said: set[str] = set()
    result: list[str] = []
    for index, text in enumerate(texts):
        parts = sentences(text, pattern)
        if index in protected:
            said.update(_key(sentence) for sentence in parts)
            result.append(text)
            continue
        kept: list[str] = []
        for sentence in parts:
            key = _key(sentence)
            if key in said:
                continue
            said.add(key)
            kept.append(sentence)
        result.append(text if len(kept) == len(parts) else " ".join(kept))
    return result
