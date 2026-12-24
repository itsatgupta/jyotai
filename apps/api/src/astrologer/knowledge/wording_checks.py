"""NEXT-GENERAL-APPROVAL: every wording guard, applied strictly to one displayed statement.

A statement shown under the reviewer's general approval has not been read by him line by line, so
it must pass every guard the app has, not only its own domain's: ranking, evaluative, the banned
terms, certainty (unless the sentence is a limit), children (sex, childlessness, loss), every
domain guard, fear-based wording and any claim to be reviewed.  No guard is changed here; this
only runs them together.
"""

import re
from typing import Final

from astrologer.composition.children_guard import child_wording_violation
from astrologer.composition.comparison_guard import ranking_violation
from astrologer.composition.evaluative_guard import evaluative_violation
from astrologer.composition.fear_guard import fear_sweep_violation
from astrologer.composition.plain_words import (
    _CERTAINTY_RE,
    _DOMAIN_GUARDS,
    _LIMITATION_POSTURE,
    _STRICT_BANNED,
)
from astrologer.knowledge.plain_words_paraphrases import _FEAR, _sentences

_REVIEW_CLAIM: Final = re.compile(
    r"\b(?:reviewed|approved|admitted|certified|verified)\b", re.IGNORECASE
)


def quoted_translation_violation(text: str) -> str | None:
    """Why a verse's translation may not be shown in the evidence, or None.  A translation is
    quoted source text, so its own words of quality ("auspicious") may stand; a fear-based or
    fatalistic clause (poverty, loss, death, fate and the like, every domain's list) or one about
    a child's sex or childlessness may not."""
    for domain, guard in _DOMAIN_GUARDS.items():
        if (bad := guard(text, ())) is not None:
            return f"domain_wording:{domain}:{bad.lower()}"
    if (match := _FEAR.search(text)) is not None:
        return f"fear_wording:{match.group().lower()}"
    if (bad := child_wording_violation(text)) is not None:
        return f"children_wording:{bad.lower()}"
    # NEXT-V11-REVIEWED: the owner's fear rule (``composition.fear_guard``).
    return fear_sweep_violation(text)


def strict_statement_violation(text: str) -> str | None:
    """Why ``text`` may not be shown, as ``guard:word``, or None when every guard passes."""
    if (match := _REVIEW_CLAIM.search(text)) is not None:
        return f"review_claim:{match.group().lower()}"
    if (match := _STRICT_BANNED.search(text)) is not None:
        return f"banned_term:{match.group().lower()}"
    if (bad := ranking_violation(text)) is not None:
        return f"ranking_wording:{bad.lower()}"
    if (bad := evaluative_violation(text)) is not None:
        return f"evaluative_wording:{bad.lower()}"
    for sentence in _sentences(text):
        certainty = _CERTAINTY_RE.search(sentence)
        if certainty is not None and not _LIMITATION_POSTURE.search(sentence):
            return f"certainty_wording:{certainty.group().lower()}"
    if (bad := child_wording_violation(text)) is not None:
        return f"children_wording:{bad.lower()}"
    for domain, guard in _DOMAIN_GUARDS.items():
        if (bad := guard(text, ())) is not None:
            return f"domain_wording:{domain}:{bad.lower()}"
    if (match := _FEAR.search(text)) is not None:
        return f"fear_wording:{match.group().lower()}"
    # NEXT-V11-REVIEWED: the owner's fear rule (``composition.fear_guard``).
    return fear_sweep_violation(text)
