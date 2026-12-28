"""NEXT-COMMENTARY-01: the astrologer's commentary library (Career and Marriage first).

The Astrologer's view (``composition.astro_view``) explains an answer from approved material
only, and with the rule paraphrases alone it has little to say beyond restating the facts.  This
library adds **commentaries written in advance**: for each situation the app can show and detect
deterministically, three to five sentences in the voice of a senior astrologer explaining to a
client what the situation means in practice and what to reflect on, grounded in Brihat Parashara
Hora Shastra and standard Parashari practice, each citing the verse or principle it rests on.

No new meaning is made at runtime.  A commentary reaches the view only when all of these hold:

* its status is ``REVIEWER_APPROVED``: approved by the independent reviewer (Pandit Shastri) with
  a review record no AI agent wrote (``reviewer_guard``).  The project owner's approval alone is
  recorded (``OWNER_APPROVED``) but **does not unlock** a commentary (owner decision in the
  NEXT-COMMENTARY-01 brief); ``DRAFT`` and ``REJECTED`` are never shown;
* it is bound to its situation as the app defines it today (the situation's condition and, for a
  rule, the rule's id, version and displayed statement): a changed condition or rule makes the
  record stale until it is reviewed again;
* its text passes :func:`commentary_violation` (every existing wording guard, no number, date,
  sign, nakshatra or planet or house the situation does not name, no prediction) and it cites one
  of the situation's sources;
* its situation's condition holds for the answer (:meth:`CommentaryLibrary.select`).

Four kinds of situation (``CommentaryType``): a reviewed or provisional natal rule the answer
shows, for the exact house the lord occupies (``natal_rule``); a reviewed timing rule that
matched (``timing_rule``); the Mahadasha or Antardasha running on the answer's date belonging to
a lord of the area's houses or to its kāraka (``dasha_role``); and a synthesis point detected
from the calculated facts (``synthesis``).  Every condition is code over the calculated facts
(:meth:`Condition.describe` gives it exactly, for the review pack).

The view shows an approved commentary verbatim, labelled "Reviewed commentary".  Approval of a
commentary admits no rule: a commentary on a provisional rule leaves the rule provisional.

NEXT-COMMENTARY-02 (owner's record of the reviewer's decision, 2026-12-06): Pandit Shastri gave
**general approval** of all 35 commentaries for launch and reviews each in detail once the app is
live.  Recorded as its own status, ``REVIEWER_GENERAL_APPROVAL`` (not ``REVIEWER_APPROVED``, and
nothing is REVIEWED by it), labelled "Approved by Pandit Shastri (general approval); itemised
review after launch" wherever a commentary is used.  It unlocks the commentaries for the view
(when the view is enabled); it promotes no provisional rule, releases no held or paused verse and
changes no guard.  The itemised review later moves each record to ``REVIEWER_APPROVED`` (labelled
"Reviewed commentary") or ``REJECTED``.  Owner decisions of the same day: at most two commentaries
per view, taken in the order timing rule, natal rule, running period (Dasha), synthesis point
(:data:`SELECTION_PRIORITY`); and a synthesis point never fires where the natal rule of the house
whose lord it speaks about is held or paused for the lord's placement
(:func:`held_or_paused_placements`).

NEXT-PANEL-FIX (owner decisions, Atul, 2026-12-12): (1) a commentary on a provisional rule holds
wherever the answer shows that rule: by default when the reviewer's general approval covers the
rule (today the 7th lord in the 12th, v.56), a draft one only with the toggle
(:attr:`CommentaryContext.provisional_rule_ids`), in the panel and the view alike; (2) a
running-period (Dasha) commentary about a house lord is held out wherever that lord sits in a
placement whose own natal rule is held or paused, as a synthesis point already is
(``CommentarySituation.lord_of``).  The Venus (kāraka) running period has no house, like the
Venus dignity points, and is not held out.

NEXT-PANEL-FIX-2 (owner decision, Atul, 2026-12-12): where Venus, the kāraka, is also the 7th lord
and sits in a placement whose own natal rule is held or paused, the Venus-kāraka running-period
commentaries and the Venus dignity commentaries are held out too, in the panel and the view
(``CommentarySituation.karaka_lord_of``): there they would speak about the same planet in the same
placement as the held rule.  Where Venus is not the 7th lord they are unchanged.
"""

import hashlib
import json
import logging
import re
from collections.abc import Iterable, Mapping, Sequence
from dataclasses import dataclass, field
from datetime import UTC, date, datetime
from functools import cache
from importlib import resources
from typing import Annotated, Final, Literal

from pydantic import BaseModel, ConfigDict, Field, model_validator

from astrologer.composition.children_guard import child_wording_violation
from astrologer.composition.comparison_guard import ranking_violation
from astrologer.composition.evaluative_guard import evaluative_violation
from astrologer.composition.fear_guard import fear_sweep_violation
from astrologer.composition.models import GENERAL_APPROVAL_LABEL as GENERAL_APPROVAL_LABEL
from astrologer.composition.models import REVIEWED_COMMENTARY_LABEL as REVIEWED_COMMENTARY_LABEL
from astrologer.composition.models import CommentaryLabel
from astrologer.composition.plain_words import (
    _CARDINAL_RE,
    _CERTAINTY_RE,
    _DIGITS_RE,
    _DOMAIN_GUARDS,
    _LIMITATION_POSTURE,
    _MONTH_RE,
    _MUST_BE_CITED,
    _NAKSHATRA_RE,
    _PLANET_RE,
    _SIGN_RE,
    _STRICT_BANNED,
    _entities,
)
from astrologer.knowledge.fear_sweep import held_rule_ids, is_held
from astrologer.knowledge.models import ReviewCategory, ReviewRecord, ReviewStatus
from astrologer.knowledge.owner_approval import (
    OWNER_APPROVED,
    OWNER_FINAL,
    reading_label,
    reviewed_on,
)
from astrologer.knowledge.plain_words_paraphrases import _FEAR, rule_catalogue
from astrologer.knowledge.provisional_pack_v7 import ACTIVE_PROVISIONAL_CORPUS
from astrologer.knowledge.reviewer_guard import ai_review_violation
from astrologer.knowledge.tenth_lord_in_7_pack_v1 import WITHHELD_WORDING_RULE_IDS

_LOGGER = logging.getLogger(__name__)

CORPUS_FILE: Final = "jyotish-commentary.json"
CORPUS_ID: Final = "jyotish.commentary"
# The labels shown with a commentary, by status (``composition.models``; the API sends the label
# with each commentary): REVIEWER_APPROVED, the reviewer approved this commentary itself,
# REVIEWED_COMMENTARY_LABEL; REVIEWER_GENERAL_APPROVAL, his general approval of the whole set for
# launch with the itemised review after launch, GENERAL_APPROVAL_LABEL (NEXT-COMMENTARY-02).
# What the general approval covers, as recorded (owner's record of 2026-12-06).
GENERAL_APPROVAL_SCOPE: Final = (
    "General approval of all 35 commentaries for launch; itemised review after launch. It unlocks "
    "the commentaries for the Astrologer's view when that is enabled. It does not promote any "
    "provisional rule, does not release any held or paused verse, and does not change any guard."
)
MIN_SENTENCES: Final = 3
MAX_SENTENCES: Final = 5
MAX_COMMENTARY_CHARS: Final = 900
# At most this many commentaries per view (owner decision, 2026-12-06; was three), so a view stays
# readable within its 400 words.
MAX_COMMENTARIES_PER_VIEW: Final = 2

CommentaryType = Literal["natal_rule", "timing_rule", "dasha_role", "synthesis"]
# The order a view takes the commentaries whose situation holds (owner decision, 2026-12-06):
# the timing rule, the natal rule, the running period (Dasha), the synthesis point.  Within a
# type, catalogue order.
SELECTION_PRIORITY: Final[tuple[CommentaryType, ...]] = (
    "timing_rule",
    "natal_rule",
    "dasha_role",
    "synthesis",
)
CommentaryStatus = Literal[
    "DRAFT",
    "OWNER_APPROVED",
    "REVIEWER_GENERAL_APPROVAL",
    "REVIEWER_APPROVED",
    "REJECTED",
    # NEXT-GENTLE-LIVE: only the gentler wording of a commentary the fear rule holds.
    "OWNER_APPROVED_REVIEW_PENDING",
    "OWNER_APPROVED_FINAL",
]
# The statuses that let the view show a commentary: the reviewer's own, item by item, or his
# general approval (NEXT-COMMENTARY-02).  The owner's approval alone never does.
UNLOCKING_STATUSES: Final = frozenset({"REVIEWER_APPROVED", "REVIEWER_GENERAL_APPROVAL"})
CommentaryDomain = Literal["career", "marriage"]
Dignity = Literal["own_sign", "exaltation_sign", "debilitation_sign"]

_DIGNITY_WORDS: Final[Mapping[str, str]] = {
    "own_sign": "one of its own signs",
    "exaltation_sign": "its sign of exaltation",
    "debilitation_sign": "its sign of debilitation",
}
_CLASS_HOUSES: Final[Mapping[str, tuple[int, ...]]] = {
    "kendra": (1, 4, 7, 10),
    "trikona": (1, 5, 9),
}


class _Frozen(BaseModel):
    model_config = ConfigDict(frozen=True, extra="forbid")


def _ordinal(number: int) -> str:
    suffix = (
        "th" if 10 <= number % 100 <= 20 else {1: "st", 2: "nd", 3: "rd"}.get(number % 10, "th")
    )
    return f"{number}{suffix}"


# --- what the conditions read -------------------------------------------------------------------


@dataclass(frozen=True)
class CommentaryContext:
    """What a condition reads, all of it calculated by code for one answer: the D1 derived facts
    (and, for an answer that shows D9 factors, the D9 facts), the rules the answer shows, the
    timing rules that matched, and the lords of the periods running on the answer's date."""

    domain: str
    facts: Mapping[str, object]
    shown_rule_ids: frozenset[str] = frozenset()
    # NEXT-PANEL-FIX: the provisional rules the answer shows: those under the reviewer's general
    # approval by default, a draft one only with the toggle on.
    provisional_rule_ids: frozenset[str] = frozenset()
    matched_timing_rule_ids: frozenset[str] = frozenset()
    running_md_lord: str | None = None
    running_ad_lord: str | None = None


def _lord(facts: Mapping[str, object], house: int) -> str | None:
    value = facts.get(f"jyotish.d1.house.{house}.lord")
    return value if isinstance(value, str) else None


def _placement(facts: Mapping[str, object], house: int) -> int | None:
    value = facts.get(f"jyotish.d1.house_lord.{house}.placement_house")
    return value if isinstance(value, int) and not isinstance(value, bool) else None


_PLACEMENT_RULE_ID: Final = re.compile(
    r"^bphs\.d1\.house_lord\.(\d{1,2})\.(?:equals|in)_(\d{1,2}(?:_or_\d{1,2})?)\.v\d+$"
)
_PLACEMENT_FACT: Final = re.compile(r"^jyotish\.d1\.house_lord\.(\d{1,2})\.placement_house$")


@cache
def held_or_paused_placements() -> Mapping[int, frozenset[int]]:
    """For each house lord, the placements whose own natal rule is held or paused, read from the
    corpora (NEXT-COMMENTARY-02, owner decision 2026-12-06: a synthesis point never fires there;
    NEXT-PANEL-FIX, 2026-12-12: nor does a running period of that lord):
    the reviewed rules whose wording is withheld (the 10th lord in the 8th, v.76; in the 7th too,
    until Pandit Shastri's decision of 2026-12-28, NEXT-V170) and the provisional rules whose
    wording is held (the 7th lord in the 1st, 2nd, 4th, 6th, 7th, 8th, 9th and 10th).
    NEXT-V11-REVIEWED: and the reviewed rules the owner's fear sweep holds (the 10th lord in the
    6th or 12th)."""
    found: dict[int, set[int]] = {}
    for rule_id in WITHHELD_WORDING_RULE_IDS | held_rule_ids():
        match = _PLACEMENT_RULE_ID.match(rule_id)
        if match is None:
            raise ValueError(f"a withheld rule this module cannot read: {rule_id}")
        placements = {int(house) for house in match.group(2).split("_or_")}
        found.setdefault(int(match.group(1)), set()).update(placements)
    for provisional in ACTIVE_PROVISIONAL_CORPUS.rules:
        if provisional.wording != "held":
            continue
        condition = provisional.rule.condition
        match = _PLACEMENT_FACT.match(condition.fact_id or "")
        if match is None or not isinstance(condition.expected_value, int):
            continue
        found.setdefault(int(match.group(1)), set()).add(condition.expected_value)
    return {house: frozenset(placements) for house, placements in found.items()}


class RuleShown(_Frozen):
    """The answer shows ``rule_id`` (a reviewed rule; a provisional one by default under the
    reviewer's general approval, a draft one only with the toggle on) and the lord of
    ``house_lord`` occupies ``placement_house``."""

    kind: Literal["rule_shown"] = "rule_shown"
    rule_id: str
    house_lord: int = Field(ge=1, le=12)
    placement_house: int = Field(ge=1, le=12)
    provisional: bool = False

    def holds(self, context: CommentaryContext) -> bool:
        shown = context.provisional_rule_ids if self.provisional else context.shown_rule_ids
        return (
            self.rule_id in shown
            and _placement(context.facts, self.house_lord) == self.placement_house
        )

    def describe(self) -> str:
        kind = (
            "the provisional rule (shown by default under the general approval; a draft one only "
            "with the provisional toggle on)"
            if self.provisional
            else "the reviewed rule"
        )
        return (
            f"the answer shows {kind} `{self.rule_id}` AND "
            f"`jyotish.d1.house_lord.{self.house_lord}.placement_house` = {self.placement_house}"
        )


class TimingRuleMatched(_Frozen):
    """The answer's reviewed timing status is MATCH with a window of ``rule_id``."""

    kind: Literal["timing_rule_matched"] = "timing_rule_matched"
    rule_id: str

    def holds(self, context: CommentaryContext) -> bool:
        return self.rule_id in context.matched_timing_rule_ids

    def describe(self) -> str:
        return (
            "the answer's reviewed timing status is MATCH with a window of the timing rule "
            f"`{self.rule_id}`"
        )


class RunningPeriodLord(_Frozen):
    """The Mahadasha (or Antardasha) running on the answer's date belongs to the lord of
    ``house`` or to the kāraka ``planet`` (exactly one of the two)."""

    kind: Literal["running_period_lord"] = "running_period_lord"
    level: Literal["mahadasha", "antardasha"]
    house: int | None = Field(default=None, ge=1, le=12)
    planet: str | None = None

    @model_validator(mode="after")
    def _one_target(self) -> "RunningPeriodLord":
        if (self.house is None) == (self.planet is None):
            raise ValueError("a running-period condition names a house lord or a kāraka")
        return self

    def holds(self, context: CommentaryContext) -> bool:
        lord = context.running_md_lord if self.level == "mahadasha" else context.running_ad_lord
        target = _lord(context.facts, self.house) if self.house is not None else self.planet
        return lord is not None and target is not None and lord == target

    def describe(self) -> str:
        period = (
            "the Mahadasha running on the answer's date"
            if self.level == "mahadasha"
            else "the Antardasha running on the answer's date"
        )
        target = (
            f"`jyotish.d1.house.{self.house}.lord`"
            if self.house is not None
            else f"{self.planet} (the kāraka JyotAI shows for the area)"
        )
        return f"the lord of {period} (as the panel states it) = {target}"


class SameLord(_Frozen):
    """One planet rules both houses."""

    kind: Literal["same_lord"] = "same_lord"
    house: int = Field(ge=1, le=12)
    other_house: int = Field(ge=1, le=12)

    def holds(self, context: CommentaryContext) -> bool:
        lord = _lord(context.facts, self.house)
        return lord is not None and lord == _lord(context.facts, self.other_house)

    def describe(self) -> str:
        return f"`jyotish.d1.house.{self.house}.lord` = `jyotish.d1.house.{self.other_house}.lord`"


class PlanetRulesHouse(_Frozen):
    """``planet`` is the lord of ``house``."""

    kind: Literal["planet_rules_house"] = "planet_rules_house"
    planet: str
    house: int = Field(ge=1, le=12)

    def holds(self, context: CommentaryContext) -> bool:
        return _lord(context.facts, self.house) == self.planet

    def describe(self) -> str:
        return f"`jyotish.d1.house.{self.house}.lord` = {self.planet}"


class SignDignity(_Frozen):
    """The lord of ``house`` (or ``planet``) is in its own sign, exaltation or debilitation
    sign (the app's calculated dignity facts)."""

    kind: Literal["sign_dignity"] = "sign_dignity"
    dignity: Dignity
    house: int | None = Field(default=None, ge=1, le=12)
    planet: str | None = None

    @model_validator(mode="after")
    def _one_subject(self) -> "SignDignity":
        if (self.house is None) == (self.planet is None):
            raise ValueError("a dignity condition names a house lord or a planet")
        return self

    def holds(self, context: CommentaryContext) -> bool:
        subject = _lord(context.facts, self.house) if self.house is not None else self.planet
        return (
            subject is not None
            and context.facts.get(f"jyotish.d1.planet.{subject}.{self.dignity}") is True
        )

    def describe(self) -> str:
        if self.house is not None:
            return (
                f"`jyotish.d1.planet.<L>.{self.dignity}` = true, where L = "
                f"`jyotish.d1.house.{self.house}.lord`"
            )
        return f"`jyotish.d1.planet.{self.planet}.{self.dignity}` = true"


class PlacementClass(_Frozen):
    """The lord of ``house`` occupies a kendra (1st, 4th, 7th, 10th) or a trikona (1st, 5th,
    9th), as the app's house-classification facts state."""

    kind: Literal["placement_class"] = "placement_class"
    house: int = Field(ge=1, le=12)
    classification: Literal["kendra", "trikona"]

    def holds(self, context: CommentaryContext) -> bool:
        placed = _placement(context.facts, self.house)
        return (
            placed is not None
            and context.facts.get(f"jyotish.d1.house.{placed}.{self.classification}") is True
        )

    def describe(self) -> str:
        houses = ", ".join(str(number) for number in _CLASS_HOUSES[self.classification])
        return (
            f"`jyotish.d1.house.<P>.{self.classification}` = true, where P = "
            f"`jyotish.d1.house_lord.{self.house}.placement_house` ({self.classification}: "
            f"houses {houses})"
        )


class Vargottama(_Frozen):
    """The D1 lord of ``house`` occupies the same sign in the D1 and the D9 (vargottama, as the
    answer's D9 factors state it)."""

    kind: Literal["vargottama"] = "vargottama"
    house: int = Field(ge=1, le=12)

    def holds(self, context: CommentaryContext) -> bool:
        lord = _lord(context.facts, self.house)
        placed = _placement(context.facts, self.house)
        if lord is None or placed is None:
            return False
        d1_sign = context.facts.get(f"jyotish.d1.house.{placed}.sign")
        d9_sign = context.facts.get(f"jyotish.d9.planet.{lord}.sign")
        if not isinstance(d1_sign, str) or not isinstance(d9_sign, str):
            return False
        return d1_sign.lower() == d9_sign.lower()

    def describe(self) -> str:
        return (
            f"`jyotish.d1.house.<P>.sign` = `jyotish.d9.planet.<L>.sign`, where "
            f"L = `jyotish.d1.house.{self.house}.lord` and P = "
            f"`jyotish.d1.house_lord.{self.house}.placement_house` (only for an answer that shows "
            "the D9 factors)"
        )


Condition = Annotated[
    RuleShown
    | TimingRuleMatched
    | RunningPeriodLord
    | SameLord
    | PlanetRulesHouse
    | SignDignity
    | PlacementClass
    | Vargottama,
    Field(discriminator="kind"),
]


# --- the situations ---------------------------------------------------------------------------

# The kinds of situation never shown where the house lord they speak about sits in a placement
# whose own natal rule is held or paused: synthesis points (owner decision, 2026-12-06) and running
# periods (NEXT-PANEL-FIX, owner decision, 2026-12-12).
_HELD_OUT_TYPES: Final = frozenset({"synthesis", "dasha_role"})


class CommentarySituation(_Frozen):
    """One situation the app can show and detect, with its exact condition and the sources a
    commentary on it may cite.  ``houses`` and ``planets`` are the houses (and their lords) and
    planets the commentary's text may name; ``about`` is how the view's models read what the
    commentary is about (no chart value)."""

    situation_id: str = Field(pattern=r"^(career|marriage)\.[a-z0-9_.]{3,80}$")
    domain: CommentaryDomain
    type: CommentaryType
    title: str = Field(min_length=3, max_length=120)
    about: str = Field(min_length=3, max_length=200)
    condition: Condition
    houses: tuple[int, ...] = ()
    planets: tuple[str, ...] = ()
    sources: tuple[str, ...] = Field(min_length=1)
    rule_id: str | None = None
    rule_version: str | None = None
    statement_sha256: str | None = Field(default=None, pattern=r"^[0-9a-f]{64}$")
    provisional: bool = False
    # Engineering's note for the reviewer (what approving it would mean).
    note: str = ""
    # NEXT-COMMENTARY-02: for a synthesis point, the house whose lord it speaks about (the 10th
    # for Career, the 7th for Marriage; None for a point about Venus's own sign).  The point never
    # fires where that lord's placement has a held or paused natal rule (owner decision,
    # 2026-12-06).  NEXT-PANEL-FIX: likewise for a running period of the 10th or the 7th lord
    # (owner decision, 2026-12-12; None for the Venus kāraka's).  Not part of the binding: it only
    # narrows when an approved text is shown.
    lord_of: int | None = Field(default=None, ge=1, le=12)
    # NEXT-PANEL-FIX-2: for a point about the kāraka (its running period, its sign dignity), the
    # house the kāraka may also rule (the 7th for Venus).  Where the kāraka is that house's lord
    # and sits where that house's own natal rule is held or paused, the point is held out as the
    # lord's own is (owner decision, 2026-12-12).  Not part of the binding either.
    karaka_lord_of: int | None = Field(default=None, ge=1, le=12)

    @model_validator(mode="after")
    def _one_karaka(self) -> "CommentarySituation":
        if self.karaka_lord_of is not None and (len(self.planets) != 1 or self.lord_of is not None):
            raise ValueError("a kāraka point names its one kāraka and no house lord")
        return self

    def holds(self, context: CommentaryContext) -> bool:
        return (
            context.domain == self.domain
            and self.condition.holds(context)
            and not self.held_out(context)
        )

    def _held_house(self) -> int | None:
        """The house whose held or paused placements this situation never fires in."""
        if self.type not in _HELD_OUT_TYPES:
            return None
        return self.lord_of if self.lord_of is not None else self.karaka_lord_of

    def held_out(self, context: CommentaryContext) -> bool:
        """True for a synthesis point or a running period whose house lord sits where that
        house's own natal rule is held or paused (or where the placement is not known): it never
        fires there.  NEXT-PANEL-FIX-2: likewise for a point about the kāraka where the kāraka is
        also that house's lord (or where that house's lord is not known)."""
        house = self._held_house()
        if house is None:
            return False
        if self.lord_of is None:
            lord = _lord(context.facts, house)
            if lord is not None and lord != self.planets[0]:
                return False
        placed = _placement(context.facts, house)
        return placed is None or placed in held_or_paused_placements().get(house, frozenset())

    def exclusion(self) -> str | None:
        """Where this synthesis point or running period never fires, for the review pack ("the
        10th lord in the 7th or 8th house (…)", "Venus as the 7th lord in the …"), or None."""
        house = self._held_house()
        if house is None:
            return None
        held = [
            _ordinal(number)
            for number in sorted(held_or_paused_placements().get(house, frozenset()))
        ]
        if not held:
            return None
        houses = held[0] if len(held) == 1 else ", ".join(held[:-1]) + " or " + held[-1]
        lord = (
            f"the {_ordinal(house)} lord"
            if self.lord_of is not None
            else f"{self.planets[0].title()} as the {_ordinal(house)} lord"
        )
        return f"{lord} in the {houses} house (that placement's own natal rule is held or paused)"

    def binding_sha256(self) -> str:
        """The hash a record is bound to: the domain, type, condition and rule binding.  A
        change to any of them makes an approved record stale."""
        payload = json.dumps(
            {
                "situation_id": self.situation_id,
                "domain": self.domain,
                "type": self.type,
                "condition": self.condition.model_dump(mode="json"),
                "rule": [self.rule_id, self.rule_version, self.statement_sha256],
                "provisional": self.provisional,
            },
            sort_keys=True,
        )
        return hashlib.sha256(payload.encode()).hexdigest()


# Sources the commentaries may cite: the selected edition's locators as the admitted records give
# them (``admit02_pack_v1`` passages, the timing registry, the provisional corpus and
# significations), the reviewer-approved project convention X18, and named Parashari principles
# for which no verse of the selected edition has been located in this repository (said so, never
# a guessed verse number).
_BHAVESHA_10: Final = "BPHS (selected edition), भावेशफलाध्यायः, अथ कर्मेशभावफलम्"
SOURCE_10TH_LORD: Final[Mapping[int, str]] = {
    1: f"{_BHAVESHA_10}, verse 71; PDF p. 193 (printed p. 195)",
    2: f"{_BHAVESHA_10}, verse 72; PDF p. 193 (printed p. 195)",
    3: f"{_BHAVESHA_10}, verse 72; PDF p. 193 (printed p. 195)",
    4: f"{_BHAVESHA_10}, verse 73; PDF p. 193",
    5: f"{_BHAVESHA_10}, verse 74; PDF p. 193",
    6: f"{_BHAVESHA_10}, verse 75; PDF p. 193",
    9: f"{_BHAVESHA_10}, verse 77; PDF p. 194",
    10: f"{_BHAVESHA_10}, verse 73; PDF p. 193",
    11: f"{_BHAVESHA_10}, verse 74; PDF p. 193",
    12: f"{_BHAVESHA_10}, verse 75; PDF p. 193",
}
SOURCE_TIMING_V87: Final = (
    "BPHS (selected edition), अथ दशाफलाध्यायः / Dasha-phala, verse 87 (reviewed timing rule "
    "bphs.timing.vimshottari.career.10th_lord.in_4.md.v1)"
)
SOURCE_TIMING_V140: Final = (
    "BPHS (selected edition), अथान्तर्दशादिफलविचाराध्यायः, verse 140; PDF p. 466 (printed "
    "p. 468) (reviewed timing rule "
    "bphs.timing.vimshottari.career.moon_md.venus_ad.own_or_exaltation.v1)"
)
SOURCE_MARRIAGE_V56: Final = (
    "BPHS (selected edition), भावेशफलाध्यायः, अथ सप्तमेशभावफलम्, verse 56; PDF p. 191 "
    "(printed p. 193) (provisional rule provisional.bphs.d1.house_lord.7.equals_12.marriage.v1)"
)
SOURCE_VENUS_KARAKA: Final = (
    "BPHS (selected edition), सूर्यादिग्रहाणां कारकत्वम्, verse 6; PDF p. 109 (printed p. 111); "
    "corroboration: अथ भावकारकमाह verse 37, PDF p. 108, and अथ स्थिरकारकमाह verse 33, PDF p. 107 "
    "(provisional signification provisional.signification.graha.venus.kalatra)"
)
SOURCE_X18: Final = (
    "JyotAI lordship principle X18 (a planet's period brings forward the houses it rules and "
    "occupies): project interpretive convention, reviewer-approved; no source verse identified "
    "(docs/admissions/jyotish.lordship-principle.x18.admission.v2.md)"
)
SOURCE_DIGNITY: Final = (
    "Parashari principle of sign dignity (svakṣetra own sign, uccha exaltation, nīca "
    "debilitation), as the app calculates it (astrology/derived_facts.py, approved conventions); "
    "no verse of the selected edition located in this repository yet: the reviewer may supply one"
)
SOURCE_KENDRA: Final = (
    "Parashari principle of the kendras (angular houses: 1st, 4th, 7th, 10th), as the app "
    "classifies houses (astrology/derived_facts.py); no verse of the selected edition located in "
    "this repository yet: the reviewer may supply one"
)
SOURCE_TRIKONA: Final = (
    "Parashari principle of the trikonas (trinal houses: 1st, 5th, 9th), as the app classifies "
    "houses (astrology/derived_facts.py); no verse of the selected edition located in this "
    "repository yet: the reviewer may supply one"
)
SOURCE_LAGNA_LORD: Final = (
    "Parashari principle that the Lagna lord stands for the person and that a planet ruling two "
    "houses joins their matters (house lordship as the app calculates it); no verse of the "
    "selected edition located in this repository yet: the reviewer may supply one"
)
SOURCE_VARGOTTAMA: Final = (
    "Parashari principle of vargottama (the same sign in the D1 and the D9 Navamsa), as the app "
    "calculates it (application/marriage_d9.py); no verse of the selected edition located in this "
    "repository yet: the reviewer may supply one"
)

_TENTH_RULES: Final[Mapping[int, str]] = {
    1: "bphs.d1.house_lord.10.equals_1.v1",
    2: "bphs.d1.house_lord.10.in_2_or_3.v1",
    3: "bphs.d1.house_lord.10.in_2_or_3.v1",
    4: "bphs.d1.house_lord.10.equals_4.v1",
    5: "bphs.d1.house_lord.10.in_5_or_11.v1",
    6: "bphs.d1.house_lord.10.in_6_or_12.v1",
    9: "bphs.d1.house_lord.10.equals_9.v1",
    10: "bphs.d1.house_lord.10.equals_10.v1",
    11: "bphs.d1.house_lord.10.in_5_or_11.v1",
    12: "bphs.d1.house_lord.10.in_6_or_12.v1",
}
TIMING_V87_RULE: Final = "bphs.timing.vimshottari.career.10th_lord.in_4.md.v1"
TIMING_V140_RULE: Final = "bphs.timing.vimshottari.career.moon_md.venus_ad.own_or_exaltation.v1"
MARRIAGE_V56_RULE: Final = "provisional.bphs.d1.house_lord.7.equals_12.marriage.v1"
# Placements of the 10th lord with no natal commentary: the 7th (the app showed no rule until
# NEXT-V170, and none has been written since) and the 8th (v.76, wording withheld).
TENTH_LORD_WITHOUT_RULE: Final = (7, 8)


@cache
def situation_catalogue() -> tuple[CommentarySituation, ...]:
    """Every situation a commentary may be written for, in the order a view takes them
    (natal rules, timing rules, running periods, synthesis points; Career, then Marriage)."""
    rules = {rule.rule_id: rule for rule in rule_catalogue()}

    def bound(rule_id: str) -> dict[str, object]:
        rule = rules[rule_id]
        return {
            "rule_id": rule.rule_id,
            "rule_version": rule.rule_version,
            "statement_sha256": rule.statement_sha256,
        }

    items: list[dict[str, object]] = []
    for house, rule_id in _TENTH_RULES.items():
        items.append(
            {
                "situation_id": f"career.natal.lord10_in_{house}",
                "domain": "career",
                "type": "natal_rule",
                "title": f"10th lord in the {_ordinal(house)} house (reviewed rule shown)",
                "about": "the placement of your 10th lord that the reviewed rule above describes",
                "condition": {
                    "kind": "rule_shown",
                    "rule_id": rule_id,
                    "house_lord": 10,
                    "placement_house": house,
                },
                "houses": tuple(dict.fromkeys((10, house))),
                "sources": (SOURCE_10TH_LORD[house],),
                **bound(rule_id),
            }
        )
    items.append(
        {
            "situation_id": "marriage.natal.lord7_in_12",
            "domain": "marriage",
            "type": "natal_rule",
            "title": "7th lord in the 12th house (provisional rule shown)",
            "about": "the placement of your 7th lord that the provisional item above describes",
            "condition": {
                "kind": "rule_shown",
                "rule_id": MARRIAGE_V56_RULE,
                "house_lord": 7,
                "placement_house": 12,
                "provisional": True,
            },
            "houses": (7, 12),
            "sources": (SOURCE_MARRIAGE_V56,),
            "provisional": True,
            "note": (
                "The rule itself is provisional (not yet reviewed item by item). Approving this "
                "commentary does not admit the rule. Since 2026-12-12 (the project owner's "
                "decision) the commentary shows wherever the rule shows: by default, as the rule "
                "is under your general approval, next to the provisional item."
            ),
            **bound(MARRIAGE_V56_RULE),
        }
    )
    items += [
        {
            "situation_id": "career.timing.v87_lord10_in_4_md",
            "domain": "career",
            "type": "timing_rule",
            "title": "Timing rule v.87 matched: the Dasha of a 10th lord placed in the 4th",
            "about": "the reviewed timing rule above, which matched the period it names",
            "condition": {"kind": "timing_rule_matched", "rule_id": TIMING_V87_RULE},
            "houses": (10, 4),
            "sources": (SOURCE_TIMING_V87,),
            **bound(TIMING_V87_RULE),
        },
        {
            "situation_id": "career.timing.v140_moon_md_venus_ad",
            "domain": "career",
            "type": "timing_rule",
            "title": "Timing rule v.140 matched: Moon Mahadasha, Venus Antardasha, Venus in its "
            "own or exaltation sign",
            "about": "the reviewed timing rule above, which matched the period it names",
            "condition": {"kind": "timing_rule_matched", "rule_id": TIMING_V140_RULE},
            "planets": ("moon", "venus"),
            "sources": (SOURCE_TIMING_V140,),
            **bound(TIMING_V140_RULE),
        },
    ]
    roles: list[tuple[str, str, int | None, str | None, str, tuple[int, ...], tuple[str, ...]]] = [
        ("career", "lord10", 10, None, "your 10th lord", (10,), ()),
        ("marriage", "lord7", 7, None, "your 7th lord", (7,), ()),
        ("marriage", "venus", None, "venus", "Venus, the kāraka for marriage", (), ("venus",)),
    ]
    for domain, role_id, role_house, planet, role, houses, planets in roles:
        for level in ("mahadasha", "antardasha"):
            period = "Mahadasha" if level == "mahadasha" else "Antardasha"
            items.append(
                {
                    "situation_id": f"{domain}.dasha.{level}_of_{role_id}",
                    "domain": domain,
                    "type": "dasha_role",
                    "title": f"The running {period} belongs to {role}",
                    "about": f"the running {period}, whose lord is {role}",
                    "condition": {
                        "kind": "running_period_lord",
                        "level": level,
                        "house": role_house,
                        "planet": planet,
                    },
                    "houses": houses,
                    "planets": planets,
                    "sources": (SOURCE_X18,)
                    if planet is None
                    else (SOURCE_X18, SOURCE_VENUS_KARAKA),
                    # NEXT-PANEL-FIX: never where that house lord's own placement rule is held;
                    # NEXT-PANEL-FIX-2: nor the kāraka's, where it is also the 7th lord there.
                    "lord_of": role_house,
                    "karaka_lord_of": 7 if planet == "venus" else None,
                }
            )
    dignity_titles = {
        "own_sign": "in one of its own signs",
        "exaltation_sign": "in its sign of exaltation",
        "debilitation_sign": "in its sign of debilitation",
    }
    items.append(
        {
            "situation_id": "career.synthesis.lord10_rules_lagna",
            "domain": "career",
            "type": "synthesis",
            "title": "The 10th lord also rules the Lagna",
            "about": "your 10th lord also ruling your Lagna",
            "condition": {"kind": "same_lord", "house": 10, "other_house": 1},
            "houses": (10, 1),
            "sources": (SOURCE_LAGNA_LORD,),
            "lord_of": 10,
        }
    )
    for domain, house in (("career", 10), ("marriage", 7)):
        for dignity, words in dignity_titles.items():
            items.append(
                {
                    "situation_id": f"{domain}.synthesis.lord{house}_{dignity}",
                    "domain": domain,
                    "type": "synthesis",
                    "title": f"The {_ordinal(house)} lord {words}",
                    "about": f"the sign dignity of your {_ordinal(house)} lord, {words}",
                    "condition": {"kind": "sign_dignity", "dignity": dignity, "house": house},
                    "houses": (house,),
                    "sources": (SOURCE_DIGNITY,),
                    "lord_of": house,
                    "note": (
                        "The glossary says sign dignity is shown as a calculated fact only and "
                        "used to judge or weigh nothing; approving this commentary lets the view "
                        "explain what the dignity means in practice, still without judging or "
                        "weighing (reviewer verdict, Sitting 1 item 21: dignity is a modifier)."
                    ),
                }
            )
        for classification, source in (("kendra", SOURCE_KENDRA), ("trikona", SOURCE_TRIKONA)):
            words = (
                "a kendra (angular house)" if classification == "kendra" else "a trikona (trine)"
            )
            # NEXT-COMMENTARY-02 (owner decision, 2026-12-06): never where the lord's own
            # placement rule is held or paused, so only in the class houses left over.
            held = held_or_paused_placements().get(house, frozenset())
            left = [number for number in _CLASS_HOUSES[classification] if number not in held]
            if not left:
                note = (
                    f"Every {classification} placement of the {_ordinal(house)} lord has a held "
                    "or paused natal rule, so this commentary cannot show (owner decision, "
                    "2026-12-06) until the reviewer releases one of those rules."
                )
            elif len(left) < len(_CLASS_HOUSES[classification]):
                shown = ", ".join(_ordinal(number) for number in left)
                note = (
                    f"Shown only with the {_ordinal(house)} lord in the {shown} "
                    f"house{'s' if len(left) > 1 else ''}: never where that placement's own "
                    "natal rule is held or paused (owner decision, 2026-12-06). It speaks only "
                    f"to the {classification} principle."
                )
            else:
                note = ""
            items.append(
                {
                    "situation_id": f"{domain}.synthesis.lord{house}_in_{classification}",
                    "domain": domain,
                    "type": "synthesis",
                    "title": f"The {_ordinal(house)} lord in {words}",
                    "about": f"your {_ordinal(house)} lord placed in {words}",
                    "condition": {
                        "kind": "placement_class",
                        "house": house,
                        "classification": classification,
                    },
                    "houses": (house,),
                    "sources": (source,),
                    "note": note,
                    "lord_of": house,
                }
            )
    items.append(
        {
            "situation_id": "marriage.synthesis.venus_rules_7th",
            "domain": "marriage",
            "type": "synthesis",
            "title": "Venus, the kāraka, is also the 7th lord",
            "about": "Venus, the kāraka for marriage, also being your 7th lord",
            "condition": {"kind": "planet_rules_house", "planet": "venus", "house": 7},
            "houses": (7,),
            "planets": ("venus",),
            "sources": (SOURCE_VENUS_KARAKA,),
            "lord_of": 7,
        }
    )
    for dignity, words in dignity_titles.items():
        items.append(
            {
                "situation_id": f"marriage.synthesis.venus_{dignity}",
                "domain": "marriage",
                "type": "synthesis",
                "title": f"Venus, the kāraka, {words}",
                "about": f"the sign dignity of Venus, the kāraka for marriage, {words}",
                "condition": {"kind": "sign_dignity", "dignity": dignity, "planet": "venus"},
                "planets": ("venus",),
                "sources": (SOURCE_DIGNITY, SOURCE_VENUS_KARAKA),
                # NEXT-PANEL-FIX-2: never where Venus is also the 7th lord in a held placement.
                "karaka_lord_of": 7,
                "note": (
                    "As for the 7th lord's dignity: the glossary shows dignity as a calculated "
                    "fact only; approving this lets the view explain it, without judging."
                ),
            }
        )
    items.append(
        {
            "situation_id": "marriage.synthesis.lord7_vargottama",
            "domain": "marriage",
            "type": "synthesis",
            "title": "The D1 7th lord is vargottama",
            "about": "your D1 7th lord being vargottama (the same sign in the D1 and the D9)",
            "condition": {"kind": "vargottama", "house": 7},
            "houses": (7,),
            "sources": (SOURCE_VARGOTTAMA,),
            "lord_of": 7,
            "note": (
                "Approving this would be JyotAI's first reviewed D9 reading (open item 14): the "
                "glossary says no reviewed method for reading the D9 has been approved yet."
            ),
        }
    )
    return tuple(CommentarySituation.model_validate(item) for item in items)


# --- the checks ---------------------------------------------------------------------------------

_SENTENCE_SPLIT: Final = re.compile(r"(?<=[.!?])\s+(?=[A-Z\"'(])")
_DEVANAGARI: Final = re.compile(r"[ऀ-ॿ]")
# Divisional-chart names are glossary terms ("D1", "D9"), not numbers.
_CHART_NAME: Final = re.compile(r"\bD(?:1|9)\b")
_ORDINAL: Final = re.compile(r"\b(1[0-2]|[1-9])(?:st|nd|rd|th)\b")
_PREDICTION: Final = re.compile(r"\b(?:will|shall|going\s+to|won't)\b", re.I)
_REVIEW_CLAIM: Final = re.compile(r"\breview(?:s|ed|er|ers)?\b|\bapproved\b", re.I)
_TIME_UNITS: Final = re.compile(
    r"\b(?:years?|months?|weeks?|decades?|age\s+of|by\s+the\s+age)\b", re.I
)


def _sentences(text: str) -> list[str]:
    return [part for part in _SENTENCE_SPLIT.split(text.strip()) if part.strip()]


def commentary_violation(text: str, situation: CommentarySituation) -> str | None:
    """Why ``text`` cannot be a commentary on ``situation``, or None.

    Shape: three to five sentences, at most 900 characters.  No new fact: no digit, number word,
    month or time unit, no sign or nakshatra name, no planet the situation does not name, no
    house or lord the situation does not name, no Devanagari (transliterations only).  No
    prediction ("will"), no claim of review or approval (the app labels the text), no source,
    verse, reviewer or timing phrase in the text (the source is its own field).  Every existing
    wording guard, strictly: banned terms, ranking, evaluative, certainty, children, each domain
    guard (marriage, wealth, property, education, children), and no fear-based wording."""
    text = " ".join(text.split())
    if not text:
        return "empty"
    if len(text) > MAX_COMMENTARY_CHARS:
        return "too_long"
    if not MIN_SENTENCES <= len(_sentences(text)) <= MAX_SENTENCES:
        return "sentence_count"
    # A house ordinal the situation names ("10th") or a chart name ("D9") is not a number (houses
    # are checked as entities below); any other digit is.
    digits = _ORDINAL.sub(
        lambda match: " " if int(match.group(1)) in situation.houses else match.group(),
        _CHART_NAME.sub(" ", text),
    )
    if _DIGITS_RE.search(digits) or _CARDINAL_RE.search(text):
        return "literal_number"
    if _MONTH_RE.search(text) or _TIME_UNITS.search(text):
        return "timing_wording"
    if _SIGN_RE.search(text) or _NAKSHATRA_RE.search(text):
        return "new_chart_name"
    for match in _PLANET_RE.finditer(text):
        if match.group().lower() not in situation.planets:
            return f"new_planet:{match.group().lower()}"
    allowed = {(kind, str(number)) for number in situation.houses for kind in ("H", "L")}
    if any(entity not in allowed for entity in _entities(text) if entity[0] in {"H", "L"}):
        return "new_house"
    if _DEVANAGARI.search(text):
        return "sanskrit_script"
    if (banned := _STRICT_BANNED.search(text)) is not None:
        return f"banned_term:{banned.group().lower()}"
    if (cited := _MUST_BE_CITED.search(text)) is not None:
        return f"uncited_source_or_timing:{cited.group().lower()}"
    if (ranking := ranking_violation(text)) is not None:
        return f"ranking_wording:{ranking.lower()}"
    if (evaluative := evaluative_violation(text)) is not None:
        return f"evaluative_wording:{evaluative.lower()}"
    for sentence in _sentences(text):
        certainty = _CERTAINTY_RE.search(sentence)
        if certainty and not _LIMITATION_POSTURE.search(sentence):
            return f"certainty_wording:{certainty.group().lower()}"
    if (prediction := _PREDICTION.search(text)) is not None:
        return f"prediction_wording:{prediction.group().lower()}"
    if (claim := _REVIEW_CLAIM.search(text)) is not None:
        return f"review_claim:{claim.group().lower()}"
    if child_wording_violation(text) is not None:
        return "children_wording"
    for domain, guard in _DOMAIN_GUARDS.items():
        if (bad := guard(text, ())) is not None:
            return f"domain_wording:{domain}:{bad.lower()}"
    if (fear := _FEAR.search(text)) is not None:
        return f"fear_wording:{fear.group().lower()}"
    # NEXT-V11-REVIEWED: the owner's fear rule (``composition.fear_guard``).
    return fear_sweep_violation(text)


# --- the corpus ---------------------------------------------------------------------------------


class CommentaryDraft(_Frozen):
    """Who drafted a commentary and how."""

    drafted_by: str = Field(min_length=1, max_length=200)
    model_id: str = Field(min_length=1, max_length=80)
    method: str = Field(min_length=1, max_length=80)
    drafted_on: date


class CommentaryOwnerApproval(_Frozen):
    """The project owner's approval: recorded, but it does not unlock a commentary."""

    approved_by: Literal["project owner"] = "project owner"
    approved_on: date
    edited: bool = False


class CommentaryReviewerApproval(_Frozen):
    """The independent reviewer's approval: the only one that unlocks a commentary.  The record
    must not name or cite an AI agent or a pre-review (``reviewer_guard``)."""

    reviewer: Literal["Pandit Shastri"] = "Pandit Shastri"
    qualification: Literal["Acharya"] = "Acharya"
    approved_on: date
    # How the decision reached engineering (e.g. "written verdicts relayed by Atul").
    channel: str = Field(min_length=3, max_length=300)
    edited: bool = False
    notes: str = Field(default="", max_length=2000)

    @model_validator(mode="after")
    def _a_human_review(self) -> "CommentaryReviewerApproval":
        record = self.review_record()
        if (problem := ai_review_violation(record)) is not None:
            raise ValueError(problem)
        return self

    def review_record(self) -> ReviewRecord:
        return ReviewRecord(
            category=ReviewCategory.INTERPRETATION_REVIEW,
            status=ReviewStatus.REVIEWED,
            reviewer=f"{self.reviewer}, {self.qualification}",
            reviewed_at=datetime(
                self.approved_on.year, self.approved_on.month, self.approved_on.day, tzinfo=UTC
            ),
            notes=" ".join(part for part in (self.channel, self.notes) if part) or None,
        )


class CommentaryReviewerGeneralApproval(_Frozen):
    """NEXT-COMMENTARY-02: the reviewer's general approval of the whole set of commentaries for
    launch, item-by-item review after launch (owner's record of the reviewer's decision,
    2026-12-06; the written confirmation is kept by the owner).  It unlocks a commentary for the
    view, labelled :data:`GENERAL_APPROVAL_LABEL`; it is not an item-by-item review, so nothing
    becomes REVIEWED by it (its review record is PROVISIONAL), and it promotes no rule, releases
    no held or paused verse and changes no guard.  Like every review record, it must not name or
    cite an AI agent or a pre-review."""

    reviewer: Literal["Pandit Shastri"] = "Pandit Shastri"
    qualification: Literal["Acharya"] = "Acharya"
    approved_on: date
    # How the decision reached engineering (e.g. "written confirmation kept by the owner").
    channel: str = Field(min_length=3, max_length=300)
    scope: str = Field(default=GENERAL_APPROVAL_SCOPE, min_length=3, max_length=1000)

    @model_validator(mode="after")
    def _a_human_decision(self) -> "CommentaryReviewerGeneralApproval":
        if (problem := ai_review_violation(self.review_record())) is not None:
            raise ValueError(problem)
        return self

    def review_record(self) -> ReviewRecord:
        return ReviewRecord(
            category=ReviewCategory.INTERPRETATION_REVIEW,
            status=ReviewStatus.PROVISIONAL,
            reviewer=f"{self.reviewer}, {self.qualification}",
            reviewed_at=datetime(
                self.approved_on.year, self.approved_on.month, self.approved_on.day, tzinfo=UTC
            ),
            notes=f"{self.channel} {self.scope}",
        )


class CommentaryRecord(_Frozen):
    """One commentary, bound to its situation."""

    commentary_id: str = Field(pattern=r"^(career|marriage)\.[a-z0-9_.]{3,80}$")
    commentary_version: str = Field(pattern=r"^v\d+$")
    domain: CommentaryDomain
    type: CommentaryType
    binding_sha256: str = Field(pattern=r"^[0-9a-f]{64}$")
    text: str = Field(min_length=1, max_length=MAX_COMMENTARY_CHARS)
    # The verses or principles the commentary rests on, each one of its situation's sources.
    sources: tuple[str, ...] = Field(min_length=1, max_length=3)
    status: CommentaryStatus
    drafted_by: CommentaryDraft
    owner_approval: CommentaryOwnerApproval | None = None
    reviewer_approval: CommentaryReviewerApproval | None = None
    # NEXT-COMMENTARY-02: the reviewer's general approval; kept as history once the itemised
    # review has decided the record (approved, edited or rejected).
    general_approval: CommentaryReviewerGeneralApproval | None = None

    @model_validator(mode="after")
    def _approvals_match_status(self) -> "CommentaryRecord":
        if (self.status == "REVIEWER_APPROVED") != (self.reviewer_approval is not None):
            raise ValueError(
                "a REVIEWER_APPROVED record (and only one) carries the reviewer approval"
            )
        if self.status == "OWNER_APPROVED" and self.owner_approval is None:
            raise ValueError("an OWNER_APPROVED record carries the owner approval")
        if self.status == "REVIEWER_GENERAL_APPROVAL" and self.general_approval is None:
            raise ValueError("a REVIEWER_GENERAL_APPROVAL record carries the general approval")
        return self

    @property
    def unlocked(self) -> bool:
        """Only the reviewer unlocks a commentary: his approval of it, or his general approval
        of the set (NEXT-COMMENTARY-02).  The owner's approval alone never does."""
        return self.status in UNLOCKING_STATUSES

    @property
    def label(self) -> CommentaryLabel:
        """The label shown wherever this commentary is used."""
        if self.status == "REVIEWER_APPROVED":
            return REVIEWED_COMMENTARY_LABEL
        if self.status in {OWNER_APPROVED, OWNER_FINAL}:
            return reading_label(self.status)
        return GENERAL_APPROVAL_LABEL

    @property
    def reviewed_on(self) -> str | None:
        """The date shown with the label once the reviewer approved it, else None."""
        return reviewed_on(self.status, self.reviewer_approval)


class CommentaryCorpus(_Frozen):
    corpus_id: Literal["jyotish.commentary"]
    version: str = Field(pattern=r"^v\d+$")
    language: Literal["en"]
    note: str
    records: tuple[CommentaryRecord, ...] = ()

    @model_validator(mode="after")
    def _unique(self) -> "CommentaryCorpus":
        ids = [record.commentary_id for record in self.records]
        if len(ids) != len(set(ids)):
            raise ValueError("one commentary record per situation")
        return self

    @property
    def release_id(self) -> str:
        return f"{self.corpus_id}@{self.version}"

    def content_sha256(self) -> str:
        payload = json.dumps(self.model_dump(mode="json"), sort_keys=True, ensure_ascii=False)
        return hashlib.sha256(payload.encode()).hexdigest()


def record_problem(
    record: CommentaryRecord, situations: Iterable[CommentarySituation]
) -> str | None:
    """Why ``record`` cannot be shown even if approved: no such situation, a stale binding, a
    source its situation does not list, or a failed check; None when it is sound."""
    situation = next(
        (item for item in situations if item.situation_id == record.commentary_id), None
    )
    if situation is None:
        return "unknown_situation"
    if (
        situation.binding_sha256() != record.binding_sha256
        or situation.domain != record.domain
        or situation.type != record.type
    ):
        return "stale_binding"
    if any(source not in situation.sources for source in record.sources):
        return "source_not_listed"
    return commentary_violation(record.text, situation)


@cache
def active_commentary_corpus() -> CommentaryCorpus:
    """The packaged commentary corpus (loaded once)."""
    text = resources.files("astrologer.knowledge.data").joinpath(CORPUS_FILE).read_text("utf-8")
    return CommentaryCorpus.model_validate(json.loads(text))


# --- the library the view reads -----------------------------------------------------------------


@dataclass(frozen=True)
class SelectedCommentary:
    """An unlocked commentary whose situation holds for an answer."""

    situation: CommentarySituation
    record: CommentaryRecord

    @property
    def text(self) -> str:
        return self.record.text


def _as_now(record: CommentaryRecord) -> CommentaryRecord:
    """NEXT-V126: ``record`` as shown: what it says of the app as it is now
    (``knowledge.review_status``).  The corpus keeps the text the reviewer approved."""
    from astrologer.knowledge.general_approval import active_general_approvals
    from astrologer.knowledge.review_status import commentary_as_now, source_as_now

    register = active_general_approvals()
    text = commentary_as_now(record.text)
    sources = tuple(source_as_now(register, source) for source in record.sources)
    if text == record.text and sources == record.sources:
        return record
    return record.model_copy(update={"text": text, "sources": sources})


def _gentler(record: CommentaryRecord) -> CommentaryRecord | None:
    """NEXT-GENTLE-LIVE: a commentary the owner's fear rule holds, in the gentler wording that may
    be shown (``knowledge.gentle_wordings``) and under that wording's own approval; else None."""
    from astrologer.knowledge.gentle_wordings import shown_wording

    if (gentle := shown_wording(record.commentary_id)) is None:
        return None
    approval = gentle.reviewer_approval
    return record.model_copy(
        update={
            "text": gentle.english,
            "status": gentle.status,
            "reviewer_approval": None
            if approval is None
            else CommentaryReviewerApproval(
                approved_on=approval.approved_on, channel=approval.channel, edited=approval.edited
            ),
        }
    )


@dataclass
class CommentaryLibrary:
    """The commentaries the reviewer unlocked (his approval of each, or his general approval of
    the set), loaded once.  With none unlocked, ``active`` is False and the view runs exactly as
    before (input, prompts and checks v5)."""

    corpus: CommentaryCorpus = field(default_factory=lambda: active_commentary_corpus())
    situations: Sequence[CommentarySituation] = field(default_factory=situation_catalogue)

    def __post_init__(self) -> None:
        by_id = {situation.situation_id: situation for situation in self.situations}
        self._approved: dict[str, CommentaryRecord] = {}
        for record in self.corpus.records:
            if not record.unlocked:
                continue
            if is_held(record.commentary_id):
                gentle = _gentler(record)
                if gentle is None:
                    continue
                record = gentle
            problem = record_problem(record, self.situations)
            if problem is not None:
                _LOGGER.warning(
                    "commentary_refused commentary_id=%s reason=%s", record.commentary_id, problem
                )
                continue
            if record.commentary_id in by_id:
                self._approved[record.commentary_id] = record

    @property
    def active(self) -> bool:
        """True once at least one commentary the reviewer unlocked can be shown."""
        return bool(self._approved)

    @property
    def approved_count(self) -> int:
        return len(self._approved)

    @property
    def release_id(self) -> str:
        return self.corpus.release_id

    def select(
        self, context: CommentaryContext, limit: int | None = MAX_COMMENTARIES_PER_VIEW
    ) -> tuple[SelectedCommentary, ...]:
        """The unlocked commentaries whose situation holds for ``context``, in the owner's order
        (:data:`SELECTION_PRIORITY`: timing rule, natal rule, running period, synthesis point;
        catalogue order within a type), at most ``limit`` (None: all of them)."""
        found: list[SelectedCommentary] = []
        for kind in SELECTION_PRIORITY:
            for situation in self.situations:
                if situation.type != kind:
                    continue
                record = self._approved.get(situation.situation_id)
                if record is None or not situation.holds(context):
                    continue
                found.append(SelectedCommentary(situation, _as_now(record)))
                if limit is not None and len(found) >= limit:
                    return tuple(found)
        return tuple(found)
