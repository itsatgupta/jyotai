"""NEXT-VARGAS-01: the wording guard for the divisional charts JyotAI shows (D2, D4, D7, D24).

Every text shown about a divisional chart (the facts in a Wealth, Property, Children or Education
answer, the chart page's notes and methods, and the "In plain words" walkthrough of how each sign
is worked out) passes :func:`varga_wording_violation`:

* the new varga guard (:data:`VARGA_VERDICT`): no strength or verdict ("strong", "weak",
  "powerful"), no outcome the chart is said to deliver ("rich", "wealthy", "success", "gain"; a
  promise of children is caught by the Children guard), no certainty ("will give", "guarantee",
  "destined"), no score or ranking, no fear word (dosha, curse, loss, death), and **no word that
  names a sex** ("male", "female", "masculine", "feminine"): in tradition odd and even signs
  are called male and female, and the D7 is read for children, so naming that would hint at a
  child's sex (owner decision, NEXT-CHILDREN-GUARD-01; PCPNDT Act s.22);
* no count of children ("two children") and no "how many" (the D7's count readings are out of
  scope);
* the existing guards: evaluative words, the ranking guard's comparative words, fear and
  fatalistic marriage wording, the children guards (child-sex, childlessness and loss words) and
  the Children answer's own guard (no medical, fatalistic or promising wording).

A reading the expert reviewer approves is shown word for word and passes
:func:`varga_reading_violation`: the same guards less the outcome words a reading attributes to
its verse ("the text names the D2 for wealth"), with certainty, sex and count words still barred.
"""

import re
from typing import Final

from astrologer.composition.children_domain_guard import children_domain_violation
from astrologer.composition.children_guard import child_wording_violation
from astrologer.composition.comparison_guard import RANKING_LANGUAGE
from astrologer.composition.evaluative_guard import EVALUATIVE_LANGUAGE
from astrologer.composition.fear_guard import fear_sweep_violation
from astrologer.composition.marriage_guard import marriage_wording_violation

_VERDICT_AND_CERTAINTY: Final = (
    r"strong\w*|weak\w*|powerful|potent|mighty|"
    r"guarantee\w*|promis\w*|certain\w*|definite\w*|surely|destin\w*|fated?|"
    r"will\s+(?:give|bring|make|become|be|have|gain|get|rise|win|attain|enjoy|achieve|own|buy)|"
    r"rank\w*|scores?|scored|scoring|points?|rating|grades?|graded|best|top|"
    r"dosh\w*|curse\w*|doom\w*|danger\w*|death|deaths|die|dies|"
    r"poverty|penury|misfortun\w*|disaster\w*|ruin\w*|loss|losses|suffer\w*"
)
_SEX_AND_COUNT: Final = (
    r"male|males|female|females|masculine|feminine|"
    r"how\s+many|(?:\d+|one|two|three|four|five|six|several|many|few)\s+(?:children|kids|"
    r"issues?|progeny|offspring)"
)
_OUTCOMES: Final = (
    r"rich\w*|wealthy|fame|famous|success\w*|prosper\w*|fortunate\w*|affluen\w*|lucky|blessed|"
    r"glory|gains?|gained|profit\w*"
)
VARGA_VERDICT: Final = re.compile(
    rf"\b(?:{_VERDICT_AND_CERTAINTY}|{_SEX_AND_COUNT}|{_OUTCOMES})\b", re.IGNORECASE
)
"""A verdict, certainty, outcome, ranking, fear, sex or count word about a divisional chart."""
VARGA_READING_VERDICT: Final = re.compile(
    rf"\b(?:{_VERDICT_AND_CERTAINTY}|{_SEX_AND_COUNT})\b", re.IGNORECASE
)
"""As :data:`VARGA_VERDICT`, less the outcome words a reading attributes to its verse."""


def _violation(text: str, verdict: re.Pattern[str]) -> str | None:
    for name, pattern in (
        ("varga_wording", verdict),
        ("evaluative_wording", EVALUATIVE_LANGUAGE),
        ("ranking_wording", RANKING_LANGUAGE),
    ):
        if (found := pattern.search(text)) is not None:
            return f"{name}:{found.group().lower()}"
    if (word := marriage_wording_violation(text)) is not None:
        return f"marriage_wording:{word.lower()}"
    if (word := child_wording_violation(text)) is not None:
        return f"child_wording:{word.lower()}"
    if (word := children_domain_violation(text)) is not None:
        return f"children_domain_wording:{word.lower()}"
    return None


def varga_wording_violation(text: str) -> str | None:
    """The first word in ``text`` that any varga guard bars, as ``guard:word``, else None."""
    return _violation(text, VARGA_VERDICT)


def varga_reading_violation(text: str) -> str | None:
    """As :func:`varga_wording_violation`, for a reading (outcome words attributed to a verse)."""
    # NEXT-V11-REVIEWED: and the owner's fear rule (``fear_guard``).
    return _violation(text, VARGA_READING_VERDICT) or fear_sweep_violation(text)
