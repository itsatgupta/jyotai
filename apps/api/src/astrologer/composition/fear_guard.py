"""NEXT-V11-REVIEWED: the fear-sweep guard, the owner's standing rule on what a reading may say.

No reading JyotAI shows may predict or suggest loss, expense, illness or health effects, danger,
enemies, conflict, separation, leaving home or country as a misfortune, or anything about whether
or how many children, whoever approved it (owner's rule, 2026-12-23).  The earlier guards let some
of these through ("heavy expense", "leaving one's country", "prospects of children"), so
:func:`fear_sweep_violation` names them, for every reading, statement, commentary and quoted
translation.  A reading that says an area is there and that JyotAI "does not restate" its result
hints at the same thing, and is caught too.

What a sentence denies is not a prediction: a limit ("does not establish ... profit or loss",
"does not guarantee children, establish their number", "rather than to health") is set aside
before the check.  The Hindi words are ``hindi_guard.HINDI_GUARDS["fear_sweep"]``.

NEXT-V121 (owner, 2026-12-24).  **Calibration:** the rule holds predictions of misfortune for the
person, not a neutral signification of a house or of work; the exact wordings the owner restored
are :data:`NEUTRAL_SIGNIFICATIONS`, and every other use of their words is caught as before.
**Death and a fall from royal position** are named too, in English and Devanagari, and an author's
note in the evidence may not contain them even to deny them (:func:`evidence_note_violation`).
"""

import re
from typing import Final

FEAR_SWEEP: Final[dict[str, re.Pattern[str]]] = {
    name: re.compile(rf"\b(?:{words})\b", re.IGNORECASE)
    for name, words in {
        "loss": (
            r"loss|losses|lose|loses|losing|(?<!no letter )lost|depriv\w*|bereft|theft|stolen|"
            r"setbacks?"
        ),
        "expense": r"expens\w*|expenditures?|overspend\w*|squander\w*|debts?",
        "health": (
            r"health\w*|unhealthy|ill|illness\w*|ailment\w*|ailing|disease\w*|diseased|sick\w*|"
            r"fevers?|injur\w*|wounds?|bodily\s+constitution|physical\s+constitution|funeral\w*|"
            r"constitution\s+and\s+(?:the\s+)?(?:health|prospects)"
        ),
        "danger": (
            r"danger\w*|peril\w*|threat\w*|harm|harms|harmed|harmful\w*|hurt\w*|accidents?|fear|fears|"
            r"fearful|afraid|grief\w*|"
            r"griev\w*|sorrow\w*|miser(?:y|ies|able)|anxi\w*|troubl\w*|suffer\w*|distress\w*|"
            r"humiliat\w*|disgrac\w*|dishono\w*|imprison\w*"
        ),
        "enemies": (
            r"enem(?:y|ies)|enemy\w*|foes?|adversar\w*|opponents?|rivals?|rivalry|hostil\w*|"
            r"thorn\s+to\s+(?:his|her|their|one's)\s+(?:own\s+)?family"
        ),
        "conflict": (
            r"conflicts?|disputes?|quarrel\w*|fights?|fighting|litigation|lawsuits?|opposition|"
            r"discord\w*|strife|enmity"
        ),
        "separation": (
            r"separations?|separated|estrang\w*|apart\s+from\s+(?:each\s+other|the\s+(?:spouse|"
            r"partner|family))|time\s+(?:spent\s+)?apart|touched\s+by\s+distance|abandon\w*"
        ),
        "leaving_home": (
            r"exiled?|banish\w*|homeless\w*|"
            r"(?:leav(?:e|es|ing)|left|forsak\w*|driven\s+from)\s+(?:(?:his|her|their|your|one['’]s"
            r"|the)\s+)?(?:own\s+)?(?:native\s+)?(?:home|country|homeland|place|land|house)|"
            r"(?:without|loss\s+of)\s+(?:a\s+)?(?:home|position)"
        ),
        "children": (
            r"(?:prospects?|acquisition|obtain\w*|gain|birth|number|begetting|blessings?|lack|"
            r"happiness)\s+(?:of|from|with|through|by)\s+(?:the\s+|one['’]s\s+)?"
            r"(?:children|child|offspring|progeny|issue|sons?)|"
            r"(?:wealth|money|income|gains?)\s+(?:through|from|by)\s+(?:the\s+|one['’]s\s+)?"
            r"(?:children|offspring|progeny|sons?)|"
            r"how\s+many\s+children|(?:no|many|few|several|only)\s+(?:children|sons?|offspring)|"
            r"(?:having|bearing|conceiving|begets?|has|have|gets?)\s+(?:a\s+)?"
            r"(?:children|child|offspring|progeny|sons?)"
        ),
        "undisclosed": r"(?:does|do)\s+not\s+restate|not\s+restated",
    }.items()
}
"""Each kind the owner's rule names, and its English words."""

# NEXT-V121: the notes quote the verse's Sanskrit and the edition's Hindi, so these two kinds have
# their Devanagari words here too, as stems: मृत्यु also inside मृत्युगेह and मृत्युपति, मरण but
# not स्मरण (remembrance).
FEAR_SWEEP["death"] = re.compile(
    r"\b(?:deaths?|deadly|dead|die|dies|died|dying|demise)\b|"
    r"मृत्यु|मौत|(?<!स्)मरण|निधन|देहांत|देहान्त|मृतक",
    re.IGNORECASE,
)
FEAR_SWEEP["royal_fall"] = re.compile(
    r"\b(?:fall|falls|falling|fell|fallen|downfall|loss|removal|removed|deposed)\s+from\s+"
    r"(?:(?:a|the|his|her|their|one['’]s)\s+)?"
    r"(?:(?:royal|kingly|high)\s+(?:position|office|power|rank|status|authority)|"
    r"kingship|(?:the\s+)?throne|power)\b|"
    r"राज्याप?भ्रंश|राज्यच्युत|पदच्युत|"
    r"(?:राज्य|राजपद|राजगद्दी|सिंहासन|सत्ता)\s+(?:से|के|का|की)\s+"
    r"(?:पतन|स्खलन|भ्रंश|च्युत|गिर|हट|हानि|नाश)",
    re.IGNORECASE,
)

NEUTRAL_SIGNIFICATIONS: Final = re.compile(
    # The reviewed Career rule for the 10th lord in the 6th or 12th, and its plain words.
    r"\bcompetition, disputes, subordinate (?:or service environments|settings)\b"
    r"|\bexpenditure of effort\b"
    # The same rule and its commentary for the 6th house.
    r"|\bovercoming opposition\b|\bthe house of service, effort and opposition\b"
    # The themes of the 6th and 12th houses in a period.
    r"|\b6th house \(adversaries, opposition, competition\)"
    r"|\b12th house \(expenditure\)",
    re.IGNORECASE,
)
"""NEXT-V121: the significations of a house or of work the owner restored on 2026-12-24
(``knowledge.fear_sweep.RELEASED``), as exact wordings: nothing else is let through."""

_LIMIT: Final = re.compile(
    r"\b(?:(?:does|do|did|can|could)(?:\s+not|n['’]t)|cannot|(?:is|are)\s+not|never|nor)\s+"
    r"(?:(?:by\s+(?:itself|themselves)|on\s+its\s+own|necessarily)\s+)?"
    r"(?:establish\w*|guarantee\w*|say|says|state|show|read|reads|predict\w*|assess\w*|name|"
    r"provide|mean|indicate|a\s+(?:statement|prediction|promise)|about|determine|describe|"
    r"tell|count)\b[^.;!?]*"
    r"|\brather\s+than\s+(?:to\s+)?health\b",
    re.IGNORECASE,
)


# A transit is read for a period, so any word of children beside one suggests having them.
_CHILDREN_IN_A_TRANSIT: Final = re.compile(r"\b(?:child\w*|offspring|progeny)\b", re.IGNORECASE)


def transit_children_violation(text: str) -> str | None:
    """A word of children in a transit reading (the owner's rule on whether or how many), else
    None."""
    found = _CHILDREN_IN_A_TRANSIT.search(text)
    return None if found is None else f"fear_sweep_children:{found.group().lower()}"


def fear_sweep_violation(text: str) -> str | None:
    """The first thing in ``text`` the owner's fear rule bars, as ``kind:word``, else None."""
    remaining = NEUTRAL_SIGNIFICATIONS.sub(" ", _LIMIT.sub(" ", text))
    for name, pattern in FEAR_SWEEP.items():
        if (found := pattern.search(remaining)) is not None:
            return f"fear_sweep_{name}:{found.group().lower()}"
    return None


def names_death_or_royal_fall(text: str) -> str | None:
    """The first word of death or of a fall from royal position in ``text``, denied or not, else
    None (NEXT-V121)."""
    for name in ("death", "royal_fall"):
        pattern = FEAR_SWEEP.get(name)
        if pattern is not None and (found := pattern.search(text)) is not None:
            return f"fear_sweep_{name}:{found.group().lower()}"
    return None


def evidence_note_violation(text: str) -> str | None:
    """Why an author's note may not be shown in the evidence, else None: it names death or a fall
    from royal position, or anything else the owner's fear rule bars."""
    return names_death_or_royal_fall(text) or fear_sweep_violation(text)
