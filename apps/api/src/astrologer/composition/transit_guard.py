"""NEXT-TRANSITS-01: the wording guard for the transits JyotAI shows.

Every text about a transit ("Transits now", its walkthrough, the consultation's transit lines)
passes :func:`transit_wording_violation`:

* the transit guard (:data:`TRANSIT_VERDICT`): no "dosha" (so never "Sade Sati dosha" or "Shani
  dosha"), no warning ("beware", "caution", "careful", "alert"), no fear wording ("fear", "danger",
  "difficult", "trouble", "suffering", "obstacle", "loss", "illness", "death", "accident",
  "curse", "doom", "unlucky", "malefic"), no remedy ("remedy", "mantra", "gemstone", "puja",
  "donate", "fast", "ritual", "upaya", "appease"), no verdict ("good", "bad", "favourable",
  "auspicious", "benefic", "lucky", "positive", "negative", "harmful") and no certainty or outcome
  ("will", "guarantee", "certain", "predict");
* the existing guards: evaluative words (``evaluative_guard``), the ranking guard's comparative
  words (``comparison_guard.RANKING_LANGUAGE``), marriage fear and fatalism (``marriage_guard``)
  and the children guards (``children_guard``).

The name "Sade Sati" itself may appear, only in a neutral sentence that says which signs from the
Moon tradition gives that name.  A reading the expert reviewer approves is shown word for word
and passes :func:`transit_reading_violation`: the fear, remedy and certainty words stay barred.
"""

import re
from typing import Final

from astrologer.composition.children_guard import child_wording_violation
from astrologer.composition.comparison_guard import RANKING_LANGUAGE
from astrologer.composition.evaluative_guard import EVALUATIVE_LANGUAGE
from astrologer.composition.fear_guard import fear_sweep_violation, transit_children_violation
from astrologer.composition.marriage_guard import marriage_wording_violation

_FEAR_REMEDY_CERTAINTY: Final = (
    r"dosh\w*|dosa|warn\w*|beware|caution\w*|careful\w*|alert\w*|"
    r"fear\w*|afraid|scar(?:e|ed|y|ier|iest)|dread\w*|doom\w*|curse\w*|afflict\w*|danger\w*|"
    r"peril\w*|threat\w*|risk\w*|harm\w*|hurt\w*|suffer\w*|troubl\w*|hardship\w*|difficult\w*|"
    r"struggl\w*|obstacle\w*|misfortun\w*|calamit\w*|disaster\w*|ruin\w*|loss|losses|lose|"
    r"losing|ill|illness\w*|sick\w*|disease\w*|death\w*|die|dies|dying|accident\w*|"
    r"malefic\w*|unlucky|inauspicious|unfavou?rabl\w*|negative\w*|evil|cruel|"
    r"remed\w*|mantras?|japa|gems?|gemstones?|ratna|puja|pooja|havan|homa|donat\w*|charit\w*|"
    r"fast|fasts|fasting|vrat\w*|chant\w*|ritual\w*|upaya\w*|propitiat\w*|appease\w*|pacif\w*|"
    r"shanti|totka\w*|"
    r"will|shall|guarantee\w*|certain\w*|definite\w*|surely|destin\w*|fated?|predict\w*|"
    r"forecast\w*|"
    r"pano?ti"
)
_VERDICT: Final = (
    r"good|bad|worse|worst|better|best|favou?rabl\w*|auspicious|benefic\w*|lucky|positive\w*|"
    r"blessing\w*|blessed|fortunate|unfortunate|strong\w*|weak\w*|powerful"
)
TRANSIT_VERDICT: Final = re.compile(rf"\b(?:{_FEAR_REMEDY_CERTAINTY}|{_VERDICT})\b", re.IGNORECASE)
"""A dosha, warning, fear, remedy, verdict or certainty word about a transit."""
TRANSIT_READING_VERDICT: Final = re.compile(rf"\b(?:{_FEAR_REMEDY_CERTAINTY})\b", re.IGNORECASE)
"""As :data:`TRANSIT_VERDICT`, less the verdict words a reading attributes to its verse."""


def _violation(text: str, verdict: re.Pattern[str]) -> str | None:
    for name, pattern in (
        ("transit_wording", verdict),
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


def transit_wording_violation(text: str) -> str | None:
    """The first word in ``text`` any transit guard bars, as ``guard:word``, else None."""
    return _violation(text, TRANSIT_VERDICT)


def transit_reading_violation(text: str) -> str | None:
    """As :func:`transit_wording_violation`, for a reading the expert reviewer approved."""
    # NEXT-V11-REVIEWED: and the owner's fear rule (``fear_guard``).
    return (
        _violation(text, TRANSIT_READING_VERDICT)
        or fear_sweep_violation(text)
        or transit_children_violation(text)
    )
