"""NEXT-HINDI-01: every admitted text an answer may quote, so the Hindi layer keeps it in English.

A follow-up reply can quote an admitted rule text without carrying the field it comes from;
this registry (the active admitted release and the active timing release: each statement,
reviewed statement and display text, and each of their sentences) marks such a text as
expert-held wherever it appears.  Read once per process; nothing here is translated.
"""

import re
from functools import cache
from typing import Any, Final

from astrologer.knowledge import ACTIVE_PRODUCTION_RELEASE
from astrologer.knowledge.fear_sweep import held_rule_statements
from astrologer.timing_rules.registry import get_active_timing_release

_KEYS: Final = (
    "statement",
    "reviewed_statement",
    "reviewed_interpretation",
    "display_text",
    "permitted_wording",
)
_SENTENCE: Final = re.compile(r"(?<=[.!?])\s+(?=[A-Z\"'(])")


def _collect(value: Any, out: set[str], key: str = "") -> None:
    if isinstance(value, str):
        if key in _KEYS and len(value) >= 20:
            out.add(value)
            out.update(_SENTENCE.split(value))
    elif isinstance(value, dict):
        for name, item in value.items():
            _collect(item, out, name)
    elif isinstance(value, list | tuple):
        for item in value:
            _collect(item, out, key)


@cache
def admitted_texts() -> frozenset[str]:
    """Every admitted text (and sentence of one) the active releases hold."""
    out: set[str] = set()
    _collect(ACTIVE_PRODUCTION_RELEASE.model_dump(mode="json"), out)
    _collect(get_active_timing_release().model_dump(mode="json"), out)
    # The held wording a rule under the owner's fear sweep shows instead of its own.
    _collect(list(held_rule_statements()), out, "statement")
    return frozenset(out)
