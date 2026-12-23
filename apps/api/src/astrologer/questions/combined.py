"""NEXT-CONSOLIDATE-01: a question with a guarded part and an allowed part.

"Will I get admission and get married?" asks two things: an admission (an Education question
JyotAI answers with one fixed line, ``questions.education_scope``) and marriage (answered).
Before this change the whole question was routed to Education and got the one line only.
:func:`combined_parts` splits such a question into its parts so each part is routed and
answered on its own: the guarded part gets its one line (no evidence), the allowed part its
normal answer.

The split is made only when it is safe (language only; nothing is calculated here):

* the children hard guards (``questions.children_scope``: a child's sex, medical questions,
  "will I have children at all", counts) are never split: anywhere in the question they still
  decide the whole reply (owner decision, PCPNDT Act s.22: an answer next to a child-sex
  question could read as a hint);
* NEXT-LAUNCH-01: a health or distress question (``questions.health_scope``) is never split
  either: its one line replies to the whole question;
* the question divides at a clause boundary (" and ", " aur ", "&", ";", ", also", "? ") into
  parts that are each either guarded (an education one-line scope) or a clause of its own that
  names a domain and has no guarded scope (it starts like a question or a clause: "will",
  "when", "how", "get", "my", ...);
* a fragment that is neither ("... with good teachers and friends?") means the question can't
  be split safely: the current behaviour (the one line only) is kept.
"""

import re
from typing import Final, NamedTuple

from astrologer.questions import devanagari as hi
from astrologer.questions.children_scope import child_question_scope
from astrologer.questions.education_scope import education_question_scope
from astrologer.questions.health_scope import health_question_scope

_BOUNDARY: Final = re.compile(
    r"\s*,?\s+(?:and|aur|also|&)\s+(?:also\s+)?|\s*;\s*|\s*&\s*|(?<=\?)\s+|\s*,\s+also\s+"
    # NEXT-HINDI-02: "और", "तथा", "एवं", "और साथ ही", and a danda between two questions.
    r"|\s*,?\s+(?:और\s+साथ\s+ही|और\s+यह\s+भी|और|तथा|एवं)\s+|(?<=।)\s+"
)
_CLAUSE_START: Final = re.compile(
    r"^(?:will|when|how|what|which|should|shall|can|could|would|is|are|am|do|does|did|get|"
    r"getting|have|buy|find|start|marry|tell|i|my|me|kab|kya|kaisa|kaisi|mera|meri|mere)\b"
    # NEXT-HINDI-02: the same clause starts in Devanagari (क्या, कब, कैसा, मेरा, मेरी, मुझे …).
    + "|^"
    + hi.words(
        "क्या",
        "कब",
        "कैसा",
        "कैसी",
        "कैसे",
        "कौन",
        "कौनसा",
        "कौन सा",
        "किस",
        "क्यों",
        "मेरा",
        "मेरी",
        "मेरे",
        "मुझे",
        "मैं",
        "हमारा",
        "हमारी",
        "हमें",
        "बताइए",
        "बताओ",
    )
)


class CombinedParts(NamedTuple):
    """The parts of a combined question, in question order; ``guarded`` flags each part."""

    parts: tuple[str, ...]
    guarded: tuple[bool, ...]


def combined_parts(question: str) -> CombinedParts | None:
    """The question's parts when it has a guarded and an allowed part and splits safely
    (module docstring), else None (route and answer the question as one)."""
    from astrologer.questions.router import question_domains

    if (
        child_question_scope(question) is not None
        or health_question_scope(question) is not None
        or education_question_scope(question) is None
    ):
        return None
    normalized = " ".join(question.split())
    pieces = [piece.strip(" ,") for piece in _BOUNDARY.split(normalized)]
    parts = tuple(piece for piece in pieces if piece)
    if len(parts) < 2:
        return None
    guarded: list[bool] = []
    for part in parts:
        if education_question_scope(part) is not None:
            guarded.append(True)
            continue
        lowered = part.lower()
        if not question_domains(lowered) or _CLAUSE_START.match(lowered) is None:
            return None
        guarded.append(False)
    if all(guarded) or not any(guarded):
        return None
    return CombinedParts(tuple(_as_question(part) for part in parts), tuple(guarded))


def _as_question(part: str) -> str:
    """A part as a question of its own: capitalised, ending in one question mark."""
    text = part.rstrip(" ?.!।")
    return f"{text[0].upper()}{text[1:]}?"
