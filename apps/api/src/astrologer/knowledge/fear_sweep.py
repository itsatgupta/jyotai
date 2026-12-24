"""NEXT-V11-REVIEWED: the readings held by the owner's fear sweep, and why.

Owner's standing rule (Atul, 2026-12-23): any reading that predicts or suggests loss, expense,
illness or health effects, danger, enemies, conflict, separation, leaving home or country as a
misfortune, or anything about whether or how many children, is held **even if the expert reviewer
approved it**.  :data:`HOLDS` lists every reading the sweep of 2026-12-23 held, by its id, with
the kind and the reason; the word lists that find such wording are ``composition.fear_guard``
(English) and ``composition.hindi_guard`` (Hindi, ``fear_sweep``).

A held reading keeps its text and any approval in its record; it is shown nowhere:

* a reading of the matching, yoga, transit and divisional-chart packs has the status ``HELD``;
* an item of the general-approval register (:mod:`knowledge.general_approval`) is ``HELD``, with
  the beta toggle or without;
* a commentary is not in the library the answers read;
* a signification is left out of Period themes;
* a reviewed rule keeps its record and its place in the answer, with :data:`HELD_RULE_STATEMENT`
  in place of its wording, as v.76 (the 10th lord in the 8th) already is.
"""

from collections.abc import Mapping
from dataclasses import dataclass
from datetime import date
from typing import Final

HELD_ON: Final = date(2026, 12, 23)
HELD_BY: Final = "Project owner (Atul), standing fear rule"


@dataclass(frozen=True)
class Hold:
    kind: str
    """What the owner's rule names: loss, expense, health, danger, enemies, conflict, separation,
    leaving home, children."""
    why: str


_HINTS: Final = (
    "The text names the area and says JyotAI does not restate the result, so it suggests an "
    "unwelcome one"
)

HOLDS: Final[Mapping[str, Hold]] = {
    # The matching pack.
    "matching.koota.nadi.v1": Hold(
        "health, children",
        "Links the koota with health, constitution and the prospects of children.",
    ),
    # The yoga pack.
    "yoga.ruchaka.v1": Hold("enemies", 'Describes the person as "victorious over opponents".'),
    "yoga.sasa.v1": Hold("enemies", 'Describes the person as "shrewd about opponents".'),
    # The transit pack: Jupiter from the Moon.
    "transit.jupiter.moon_1.v1": Hold(
        "expense, leaving home",
        'Links the transit with "leaving one\'s country" and "heavy expense".',
    ),
    "transit.jupiter.moon_3.v1": Hold(
        "loss, separation, health",
        f"{_HINTS} for position, friendships, business and health.",
    ),
    "transit.jupiter.moon_4.v1": Hold(
        "danger", f"{_HINTS} for relatives and standing (the verse: sorrow through relations)."
    ),
    "transit.jupiter.moon_5.v1": Hold(
        "children", "Links the transit with children (the verse: obtaining children)."
    ),
    "transit.jupiter.moon_6.v1": Hold(
        "enemies, health", f"{_HINTS} for opponents, cousins and health."
    ),
    "transit.jupiter.moon_7.v1": Hold(
        "children", "Links the transit with happiness with one's children, so with having them."
    ),
    "transit.jupiter.moon_8.v1": Hold(
        "loss", f"{_HINTS} for journeys and money (the verse: loss of money)."
    ),
    "transit.jupiter.moon_10.v1": Hold(
        "danger, loss, children", f"{_HINTS} for property, position and children."
    ),
    "transit.jupiter.moon_11.v1": Hold(
        "children", "Links the transit with children (the verse: obtaining children)."
    ),
    "transit.jupiter.moon_12.v1": Hold(
        "loss, danger", f"{_HINTS} for property (the verse: grief and fear)."
    ),
    # The transit pack: Saturn from the Moon.
    "transit.saturn.moon_1.v1": Hold(
        "health, danger", f"{_HINTS} for health and family (the verse: disease, funeral rites)."
    ),
    "transit.saturn.moon_2.v1": Hold(
        "loss, children", f"{_HINTS} (the verse: trouble to wealth and children)."
    ),
    "transit.saturn.moon_4.v1": Hold(
        "loss, separation", f"{_HINTS} (the verse: loss of wife, relations and wealth)."
    ),
    "transit.saturn.moon_5.v1": Hold(
        "loss, children", f"{_HINTS} (the verse: loss of wealth and children)."
    ),
    "transit.saturn.moon_7.v1": Hold(
        "health, danger", f"{_HINTS} (the verse: the wife's suffering, fear on journeys)."
    ),
    "transit.saturn.moon_8.v1": Hold("loss", f"{_HINTS} (the verse: losses, and disease)."),
    "transit.saturn.moon_9.v1": Hold("loss", f"{_HINTS} (the verse: loss of money)."),
    "transit.saturn.moon_10.v1": Hold("loss", f"{_HINTS} (the verse: loss of honour)."),
    "transit.saturn.moon_12.v1": Hold(
        "expense, loss",
        f"{_HINTS} for work and expenses (the verse: fruitless business, theft, sickness).",
    ),
    # Sitting 2: a reading under general approval.
    "provisional.bphs.d1.house_lord.2.equals_5.wealth.v1": Hold(
        "children", 'Describes "wealth through children", so having them.'
    ),
    # Sitting 2: a reviewed Career rule.
    "bphs.d1.house_lord.10.in_6_or_12.v1": Hold(
        "enemies, conflict, expense",
        'Names "competition, disputes ... overcoming opposition" (6th) and "expenditure" (12th). '
        "One text covers both houses, so both are held.",
    ),
    # Sitting 2: the astrologer's commentaries.
    "career.natal.lord10_in_6": Hold(
        "conflict", 'Speaks of "service, effort and opposition" and "overcoming opposition".'
    ),
    "career.natal.lord10_in_12": Hold(
        "expense", "Explains the held rule for the 10th lord in the 6th or 12th house."
    ),
    "marriage.natal.lord7_in_12": Hold(
        "separation", 'Reads the marriage as "touched by distance", with "time spent apart".'
    ),
    # Period themes.
    "bphs.signification.bhava.6": Hold(
        "enemies, conflict", 'Lists "adversaries, opposition, competition" as themes of a period.'
    ),
    "bphs.signification.bhava.12": Hold("expense", 'Lists "expenditure" as a theme of a period.'),
}

# The wording a held rule shows, exactly as v.76's admitted statement words it.
_RULE_PLACEMENT: Final[Mapping[str, str]] = {
    "bphs.d1.house_lord.10.in_6_or_12.v1": (
        "With the D1 tenth-house lord in the sixth or twelfth house"
    ),
}
HELD_RULE_CLAUSE: Final = (
    "a reviewed indication exists for this placement; its wording is withheld pending further "
    "review"
)
HELD_RULE_STATEMENT: Final = (
    "{placement}, " + HELD_RULE_CLAUSE + ". This does not by itself establish a profession, "
    "promotion, income, or timing."
)


def is_held(item_id: str) -> bool:
    """Whether the owner's fear sweep holds this reading (by id)."""
    return item_id in HOLDS


def held_rule_ids() -> frozenset[str]:
    """The reviewed rules whose wording the sweep holds."""
    return frozenset(rule for rule in _RULE_PLACEMENT if is_held(rule))


def shown_rule_statement(rule_id: str, statement: str) -> str:
    """``statement``, or the held wording for a rule the sweep holds."""
    if rule_id not in held_rule_ids():
        return statement
    return HELD_RULE_STATEMENT.format(placement=_RULE_PLACEMENT[rule_id])


def held_rule_statements() -> frozenset[str]:
    """The held wordings the answers can show."""
    return frozenset(shown_rule_statement(rule, "") for rule in held_rule_ids())
