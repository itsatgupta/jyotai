"""NEXT-YOGAS-01: the wording guard for the yogas JyotAI shows.

Every text shown about a yoga (its condition, how the chart meets it, the notes, the "In plain
words" walkthrough) passes :func:`yoga_wording_violation`:

* the new yoga guard (:data:`YOGA_VERDICT`): no strength verdict ("strong", "weak", "powerful",
  "full", "partial"), no word that cancels, spoils or weakens a yoga, no outcome the chart is said
  to deliver ("king", "rich", "wealthy", "fame", "success", "prosperity"), no certainty ("will
  give", "guarantee", "destined"), no score or ranking of yogas, and no fear-based yoga or word
  (Kemadruma, Daridra, Shakata, dosha, curse, poverty, loss);
* the existing guards: evaluative words (``evaluative_guard``), the ranking guard's comparative
  words (``comparison_guard.RANKING_LANGUAGE``), fear and fatalistic marriage wording
  (``marriage_guard``) and the children guards (``children_guard``).

A reading the expert reviewer approves is shown word for word and passes :func:`reading_violation`:
the same guards less the outcome words, which a reading attributes to its verse ("the verse links
it with ..."), and with the certainty words still barred.
"""

import re
from typing import Final

from astrologer.composition.children_guard import child_wording_violation
from astrologer.composition.comparison_guard import RANKING_LANGUAGE
from astrologer.composition.evaluative_guard import EVALUATIVE_LANGUAGE
from astrologer.composition.fear_guard import fear_sweep_violation
from astrologer.composition.marriage_guard import marriage_wording_violation

_STRENGTH_AND_CERTAINTY: Final = (
    r"strong\w*|weak\w*|powerful|potent|mighty|full|partial|complete|incomplete|"
    r"cancel\w*|spoil\w*|nullif\w*|negat\w*|broken|destroy\w*|"
    r"guarantee\w*|promis\w*|certain\w*|definite\w*|surely|destin\w*|fated?|"
    r"will\s+(?:give|bring|make|become|be|have|gain|get|rise|win|attain|enjoy|achieve)|"
    r"rank\w*|scores?|scored|scoring|points?|rating|grades?|graded|best|top|"
    r"kemadrum\w*|daridr\w*|shakat\w*|dosh\w*|curse\w*|doom\w*|danger\w*|death|deaths|die|dies|"
    r"poverty|penury|misfortun\w*|disaster\w*|ruin\w*|loss|losses|suffer\w*"
)
_OUTCOMES: Final = (
    r"kings?|royal\w*|rul(?:er|ers|ership)|emperor\w*|rich\w*|wealthy|fame|famous|success\w*|"
    r"prosper\w*|fortun\w*|affluen\w*|lucky|blessed|glory"
)
YOGA_VERDICT: Final = re.compile(rf"\b(?:{_STRENGTH_AND_CERTAINTY}|{_OUTCOMES})\b", re.IGNORECASE)
"""A strength, certainty, outcome, ranking or fear word about a yoga."""
READING_VERDICT: Final = re.compile(rf"\b(?:{_STRENGTH_AND_CERTAINTY})\b", re.IGNORECASE)
"""As :data:`YOGA_VERDICT`, less the outcome words a reading attributes to its verse."""


def _violation(text: str, verdict: re.Pattern[str]) -> str | None:
    for name, pattern in (
        ("yoga_wording", verdict),
        ("evaluative_wording", EVALUATIVE_LANGUAGE),
        ("ranking_wording", RANKING_LANGUAGE),
    ):
        if (found := pattern.search(text)) is not None:
            return f"{name}:{found.group().lower()}"
    if (word := marriage_wording_violation(text)) is not None:
        return f"marriage_wording:{word.lower()}"
    if (word := child_wording_violation(text)) is not None:
        return f"child_wording:{word.lower()}"
    return None


def yoga_wording_violation(text: str) -> str | None:
    """The first word in ``text`` that any yoga guard bars, as ``guard:word``, else None."""
    return _violation(text, YOGA_VERDICT)


def reading_violation(text: str) -> str | None:
    """As :func:`yoga_wording_violation`, for a reading (outcome words attributed to a verse)."""
    # NEXT-V11-REVIEWED: and the owner's fear rule (``fear_guard``).
    return _violation(text, READING_VERDICT) or fear_sweep_violation(text)
