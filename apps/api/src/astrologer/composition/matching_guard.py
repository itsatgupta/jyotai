"""NEXT-MATCHING-01: the wording guard for kundli matching (Ashtakoot Guna Milan).

Every text the matching view shows (each koota's line, the total, the Mars placement facts, the
"In plain words" walkthrough and every reply to a question) passes
:func:`matching_wording_violation`:

* the new matching guard (:data:`MATCHING_VERDICT`): no verdict on a match ("compatible", "not
  compatible", "a good match", "well matched"), no advice to marry or not ("you should marry",
  "go ahead", "advisable"), no ranking of matches ("best match", "rank"), no threshold read into
  the total ("enough points", "minimum"), no dosha or Manglik verdict, no remedy, and no fear
  wording about a marriage;
* the existing guards: evaluative words (``evaluative_guard``), the comparative words of the
  ranking guard (``comparison_guard.RANKING_LANGUAGE``; its tally half, which bars "points" and
  "score", does not apply here: the points are the calculated content), fear and fatalistic
  marriage wording (``marriage_guard``) and the children guards (``children_guard``).

A reply that names a word in order to decline it is written without the word (the reply to "Is he
Manglik?" speaks of Mars, never of "Manglik"), so no text is exempt.
"""

import re
from typing import Final

from astrologer.composition.children_guard import child_wording_violation
from astrologer.composition.comparison_guard import RANKING_LANGUAGE
from astrologer.composition.evaluative_guard import EVALUATIVE_LANGUAGE
from astrologer.composition.fear_guard import fear_sweep_violation
from astrologer.composition.marriage_guard import marriage_wording_violation

MATCHING_VERDICT: Final = re.compile(
    r"\b(?:compatib\w*|incompatib\w*|"
    r"(?:good|bad|poor|great|excellent|perfect|ideal|strong|weak|average|decent|fine|ok|okay|"
    r"successful|unsuccessful|failed|right|wrong|lucky|unlucky)\s+"
    r"(?:match(?:es|ing)?|pair(?:ing)?|couple|combination|union|alliance)|"
    r"well[-\s]matched|ill[-\s]matched|mismatch\w*|suitab\w*|unsuitab\w*|"
    r"advisab\w*|inadvisab\w*|advis(?:e|es|ed|ing)\s+(?:you\s+)?(?:to|against|not)|"
    r"recommend\w*|(?:should|shouldn'?t|must|ought\s+to)\s+(?:not\s+)?(?:marry|wed|proceed)|"
    r"go\s+ahead|safe\s+to\s+marry|(?:can|can'?t|cannot)\s+marry|"
    r"auspicious|inauspicious|dosh\w*|manglik\w*|mangal\w*|kuja\w*|chevvai|"
    r"remed\w*|pujas?|poojas?|gemstones?|mantras?|rituals?|fasts?|"
    r"rank\w*|(?:best|better|worse|worst|top|highest|lowest)\s+(?:match\w*|score|total|points)|"
    r"(?:enough|sufficient|insufficient|minimum|passing)\s+(?:points|score|total|gunas?)|"
    r"pass\s+mark|threshold|cut-?off|"
    r"doom\w*|danger\w*|death|deaths|die|dies|divorc\w*|widow\w*|separation|childless\w*|"
    r"progeny|misfortun\w*|harm\w*|disaster\w*|curse\w*)\b",
    re.IGNORECASE,
)
"""A verdict, advice, ranking, threshold, dosha, remedy or fear word about a match."""


def matching_wording_violation(text: str) -> str | None:
    """The first word in ``text`` that any matching guard bars, as ``guard:word``, else None."""
    for name, pattern in (
        ("matching_wording", MATCHING_VERDICT),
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


def matching_reading_violation(text: str) -> str | None:
    """As :func:`matching_wording_violation`, for a reading: the owner's fear rule too
    (``fear_guard``, NEXT-V11-REVIEWED)."""
    return matching_wording_violation(text) or fear_sweep_violation(text)
