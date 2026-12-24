"""NEXT-GENERAL-APPROVAL: the Career timing readings P1–P6 (corpus
``jyotish.provisional.career-timing``), provisional, never REVIEWED.

**NEXT-TIMING-FIX (owner decision, Atul, 2026-12-11; corpus v2):** P1, P3, P4 and P6 are **held**
until Pandit Shastri confirms them in his itemised review.  P1's clause may belong to the eighth
lord; P3 and P4 were misquoted in the pack he approved; P6 he said in writing not to take live.  A
held reading shows nothing anywhere, whatever the toggle or an approval says: its statement is the
held notice, and its drafted wording is kept apart (``proposed_wording``) for the review pack only.
P2 and P5 are v1's records, unchanged, and stay shown under the general approval.

**NEXT-PANEL-FIX (owner decision, Atul, 2026-12-12; corpus v3):** P1, P3, P4 and P6 are **shown
again** under the reviewer's general approval, as before NEXT-TIMING-FIX: corpus v3 holds v1's
seven records unchanged, so each is covered by its v1 register entry again (register v3).  The
project owner and Pandit Shastri check the four after launch; the review pack still asks about
them first, with the questions and the reasons they were held (:data:`HOLD_REASONS`).  Corpus v2
stays defined, for the record and its tests.

P1–P6 are the Dasha-for-Career verses of the Part 1 packet
(``research/next_dasha_01_review/review-packet.md``): BPHS selected edition,
अथ दशाफलाध्यायः, vv. 79, 83, 85 and 89.  The reviewer's itemised verdicts of 2026-11-24 held them
(source verification; P5 wording).  On 2026-12-11 the project owner recorded that Pandit Shastri's
general approval covers all content in the review packs, so they are shown under that approval
(``knowledge.general_approval``), labelled, with his itemised review after launch.  They stay in
their own corpus: no reviewed timing release, claim ledger or reviewed sentence reads them.

**Text.**  On 2026-12-11 engineering read the three pages from the page images (PDF pp. 436–438).
``original_text`` is what the edition prints, not a corrected form (Sitting 2 item 27: do not
silently correct).  Three things differ from the packet, which worked from the PDF's text layer:

* v.79: the edition's Hindi gives "wealth through the king's shelter" to the *eighth* lord
  (अष्टमेश), not to the tenth as the packet says.  The Sanskrit lists the lords in order (8th, 9th,
  राजपति, 11th, 12th), which gives the clause to the tenth, so P1 follows the Sanskrit and says so;
* v.89: the edition prints मानस्ति तपोधीश (P3) and बुद्धीश (P4), not दशमस्थ धर्मेश and पञ्चमेश;
* v.83: the verse number is clear, and the edition's Hindi reads दशाशुभास्यात् as शुभ (P6).

This reading is the preparer's, not a source verification by a person: that stays open for the
itemised review.

**Wording.**  Every statement below was drafted from the verse by an AI agent (the packet held
translations, and proposed wording only for P1 and P2); the reviewer has not seen it.  P5 and P6
have शुभ as their only result.  The wording guard bars its English rendering in any statement, and
the reviewer ruled that शुभ is a modifier and never Career evidence by itself (Sitting 2 items 16
and 21), so those statements quote the Sanskrit word and claim no result for work.

**Conditions.**  Houses from the D1 Lagna (Sitting 2 item 18).  P1 and P2: the lord's Mahadasha
(primary) and its Antardashas (secondary), as the pack proposes (item 17).  P3–P6: the Mahadasha
only, as each verse names the lord's Dasha.  P5 needs both placements and gives two separate
readings (item 16).  P6: "joined" means the same sign (item 19); it does not apply when one planet
rules both houses.  Several readings in one period stay separate (item 22).
"""

from collections.abc import Mapping
from datetime import UTC, datetime
from typing import Final, Literal

from pydantic import BaseModel, ConfigDict, Field, model_validator

from astrologer.composition.children_guard import CHILD_GLOSS_CONVENTION
from astrologer.knowledge.provisional import (
    HELD_STATEMENT,
    PROVISIONAL_AUTHOR_AI_DRAFTED,
    PROVISIONAL_RULE_PREFIX,
    ProvisionalConfidence,
    ProvisionalJustification,
)
from astrologer.knowledge.provisional_pack_v1 import _SOURCE_WORK
from astrologer.knowledge.wording_checks import strict_statement_violation

_RECORDED_AT: Final = datetime(2026, 12, 11, 12, tzinfo=UTC)
_CHAPTER: Final = "अथ दशाफलाध्यायः (Dasha-phala)"
_LIMIT_WORK: Final = (
    "It does not establish a job, a promotion, an office, an income or any specific event or date."
)
_LIMIT_GAIN: Final = (
    "It does not establish an amount, a salary change, a promotion or any specific event or date."
)
_CONTEXT: Final = (
    "This is broad context for the period, subject to the condition of this lord and the whole "
    "chart."
)
_QUALITY: Final = (
    "a word for the quality of the period (its translation is in the evidence). The text names no "
    "result for work or status, so this is context only."
)
_CONVENTIONS: Final = (
    "Sidereal Lahiri; D1 Whole Sign houses counted from the Lagna; classical seven-planet sign "
    "rulers (Rahu and Ketu rule no sign); Vimshottari Dasha with a 365.25-day year.",
    "Mahadasha primary, Antardasha secondary (the reviewer's Sitting 2 item 17).",
    "v.80 qualifies every house-lord Dasha by the lord's condition. JyotAI has no strength model, "
    "so the lord's sign dignity is stated as a calculated fact only and changes nothing.",
    "Several readings in one period are shown separately and never combined (Sitting 2 item 22).",
)
_PAGE_NOTE: Final = (
    "Read from the page image by the preparer on 2026-12-11; the source is not yet verified by "
    "the reviewer."
)
CAREER_TIMING_WORDING_NOTE: Final = (
    "The statement was drafted by an AI agent from the verse under the general approval; the "
    "reviewer has not yet seen this wording."
)


class _Frozen(BaseModel):
    model_config = ConfigDict(frozen=True, extra="forbid")


class CareerTimingReading(_Frozen):
    """One P1–P6 reading: a natal condition on D1 house lords and the Dasha it speaks of."""

    tier: Literal["provisional"] = "provisional"
    reading_id: str = Field(pattern=r"^provisional\.[a-z][a-z0-9_.]{0,120}$")
    reading_version: str = Field(pattern=r"^v\d+$")
    # The packet's code (P1–P6; P5 gives two readings, one per lord).
    code: str = Field(pattern=r"^P[1-6][ab]?$")
    # The house whose lord's Dasha the verse speaks of.
    house: int = Field(ge=1, le=12)
    # Required D1 placements: (house whose lord, house it occupies).
    placements: tuple[tuple[int, int], ...] = ()
    # P6: the Dasha lord is in the same sign as the lord of this house (another planet).
    joined_with: int | None = Field(default=None, ge=1, le=12)
    antardasha_secondary: bool = False
    statement: str = Field(min_length=1, max_length=2000)
    justification: ProvisionalJustification
    # NEXT-TIMING-FIX: "held" shows nothing (``statement`` is the held notice), as for a
    # provisional rule; the wording proposed to the reviewer stays in ``proposed_wording``.  The
    # three fields are dumped only on a held reading, so a shown one keeps its recorded hash.
    wording: Literal["shown", "held"] = Field(
        default="shown", exclude_if=lambda value: value == "shown"
    )
    held_reason: str | None = Field(
        default=None, min_length=1, max_length=1000, exclude_if=lambda value: value is None
    )
    proposed_wording: str | None = Field(
        default=None, min_length=1, max_length=2000, exclude_if=lambda value: value is None
    )

    @model_validator(mode="after")
    def _is_admissible(self) -> "CareerTimingReading":
        if not self.reading_id.startswith(PROVISIONAL_RULE_PREFIX):
            raise ValueError("a timing reading is provisional")
        if (self.wording == "held") != (self.statement == HELD_STATEMENT):
            raise ValueError("a held timing reading (and only one) displays the held statement")
        if (self.wording == "held") != (self.held_reason is not None) or (
            self.wording == "held"
        ) != (self.proposed_wording is not None):
            raise ValueError(
                "a held timing reading (and only one) records why, and the proposed wording"
            )
        if (bad := strict_statement_violation(self.proposed_wording or self.statement)) is not None:
            raise ValueError(f"{self.reading_id}: {bad}")
        return self

    def lord(self, facts: Mapping[str, object]) -> str | None:
        """The planet whose Dasha this reading speaks of when its natal condition holds on the
        chart's D1 facts; None when it does not hold or a fact is missing (UNKNOWN is never
        reported as a negative)."""
        lord = facts.get(f"jyotish.d1.house.{self.house}.lord")
        if not isinstance(lord, str):
            return None
        for ruled, occupied in self.placements:
            placed = facts.get(f"jyotish.d1.house_lord.{ruled}.placement_house")
            if isinstance(placed, bool) or placed != occupied:
                return None
        if self.joined_with is not None:
            other = facts.get(f"jyotish.d1.house.{self.joined_with}.lord")
            if not isinstance(other, str) or other == lord:
                return None
            here = facts.get(f"jyotish.d1.planet.{lord}.placement_house")
            there = facts.get(f"jyotish.d1.planet.{other}.placement_house")
            if not isinstance(here, int) or here != there:
                return None
        return lord

    def fact_ids(self, lord: str, facts: Mapping[str, object]) -> tuple[str, ...]:
        """The D1 facts the matched condition reads."""
        ids = [f"jyotish.d1.house.{self.house}.lord"]
        ids += [f"jyotish.d1.house_lord.{ruled}.placement_house" for ruled, _ in self.placements]
        if self.joined_with is not None:
            other = facts.get(f"jyotish.d1.house.{self.joined_with}.lord")
            ids += [
                f"jyotish.d1.house.{self.joined_with}.lord",
                f"jyotish.d1.planet.{lord}.placement_house",
                f"jyotish.d1.planet.{other}.placement_house",
            ]
        return tuple(ids)


class CareerTimingReadingCorpus(_Frozen):
    corpus_id: Literal["jyotish.provisional.career-timing"] = "jyotish.provisional.career-timing"
    corpus_version: str = Field(pattern=r"^v\d+$")
    readings: tuple[CareerTimingReading, ...] = ()

    @model_validator(mode="after")
    def _unique(self) -> "CareerTimingReadingCorpus":
        ids = [reading.reading_id for reading in self.readings]
        if len(ids) != len(set(ids)):
            raise ValueError("one record per timing reading")
        return self

    @property
    def release_id(self) -> str:
        return f"{self.corpus_id}@{self.corpus_version}"


def _justification(
    *,
    locator: str,
    original: str,
    translation: str,
    reasoning: str,
    confidence: ProvisionalConfidence,
    notes: str,
    conventions: tuple[str, ...] = (),
) -> ProvisionalJustification:
    return ProvisionalJustification(
        source_work=_SOURCE_WORK,
        locator=f"{_CHAPTER}, {locator}",
        original_text=original,
        draft_translation=translation,
        interpretive_reasoning=reasoning,
        conventions=(*_CONVENTIONS, *conventions),
        confidence=confidence,
        author=PROVISIONAL_AUTHOR_AI_DRAFTED,
        recorded_at=_RECORDED_AT,
        transcription_notes=f"{notes} {_PAGE_NOTE} {CAREER_TIMING_WORDING_NOTE}",
    )


_V79: Final = "वित्तं राजपतेर्मुपाश्रयमथोलाभं हिलाभेशितुः ।"
_V79_LOCATOR: Final = "verse 79 (second line); PDF p. 436 (printed p. 438)"
_V79_FRAME: Final = (
    "v.79 continues the list v.78 opens with लग्नेशस्य दशा ('the Dasha of the first lord') and "
    "closes with 'arising from the lords of the houses beginning with the first'; the edition's "
    "Hindi repeats 'in the Dasha of' for the lords it names in v.79, so the Dasha frame is read "
    "as governing the whole verse."
)
_V85: Final = "सुखेशो मानभावस्थो मानेशो सुखराशिगः । तयोर्दशां शुभां प्राहुर्ज्योतिः शास्त्रविदोजनाः ॥ ८५ ॥"
_V85_LOCATOR: Final = "verse 85; PDF p. 437 (printed p. 439)"
_V85_TRANSLATION: Final = (
    "When the lord of the fourth is in the tenth house and the lord of the tenth is in the "
    "fourth, those who know the science of jyotisha call the Dashas of both auspicious (शुभ)."
)
_V85_REASONING: Final = (
    "तयोः ('of those two') names both lords, so both placements are required and each lord's Dasha "
    "is a separate reading (the reviewer's Sitting 2 item 16). शुभ describes the quality of the "
    "period; it is a modifier and never Career evidence by itself (item 21), so no result for "
    "work is stated."
)
_V85_NOTES: Final = "The edition's Hindi agrees: both Dashas are शुभद."
_EXCHANGE: Final = ((4, 10), (10, 4))

CAREER_TIMING_READINGS_V1: Final = CareerTimingReadingCorpus(
    corpus_version="v1",
    readings=(
        CareerTimingReading(
            reading_id="provisional.bphs.timing.career.10th_lord.dasha.v1",
            reading_version="v1",
            code="P1",
            house=10,
            antardasha_secondary=True,
            statement=(
                "For the Dasha of the tenth-house lord, the text names wealth (वित्त) through the "
                "king's shelter (नृपाश्रय), read here as support from people or institutions in "
                f"authority. {_CONTEXT} {_LIMIT_WORK}"
            ),
            justification=_justification(
                locator=_V79_LOCATOR,
                original=_V79,
                translation="[The Dasha] of the lord of kings (राजपति, read as the tenth lord) "
                "gives wealth through the king's shelter.",
                reasoning=(
                    f"{_V79_FRAME} The Sanskrit names the lords in order: eighth (मृत्युपति), ninth "
                    "(धर्मेश), राजपति, eleventh (लाभेश), twelfth (व्ययेश); राजपति therefore stands "
                    "in the tenth lord's place. Modern rendering of royal shelter as authority: "
                    "the reviewer's Sitting 2 item 23."
                ),
                confidence=ProvisionalConfidence.MEDIUM,
                notes=(
                    "The edition prints राजपतेर्मुपाश्रयम्, read as राज्यपतेर्नृपाश्रयम्. Its Hindi "
                    "differs from its Sanskrit: it gives 'wealth through the king's shelter' to "
                    "the Dasha of the eighth lord (अष्टमेश) and names no ninth or tenth lord, which "
                    "looks like a line dropped in the Hindi. The Sanskrit order is followed; the "
                    "reviewer is asked to decide."
                ),
            ),
        ),
        CareerTimingReading(
            reading_id="provisional.bphs.timing.career.11th_lord.dasha.v1",
            reading_version="v1",
            code="P2",
            house=11,
            antardasha_secondary=True,
            statement=(
                "For the Dasha of the eleventh-house lord, the text names gain (लाभ), read here as "
                f"gains or benefits. {_CONTEXT} {_LIMIT_GAIN}"
            ),
            justification=_justification(
                locator=_V79_LOCATOR,
                original=_V79,
                translation="…and [the Dasha] of the lord of the eleventh (लाभ) gives gain.",
                reasoning=(
                    f"{_V79_FRAME} लाभ is rendered as gains or benefits and the question chooses "
                    "the area (the reviewer's Sitting 2 item 23)."
                ),
                confidence=ProvisionalConfidence.HIGH,
                notes="The edition's Hindi agrees: gain in the Dasha of the eleventh lord.",
            ),
        ),
        CareerTimingReading(
            reading_id="provisional.bphs.timing.career.9th_lord.in_10.md.v1",
            reading_version="v1",
            code="P3",
            house=9,
            placements=((9, 10),),
            statement=(
                "With the D1 ninth-house lord in the tenth house, the text describes this lord's "
                "Dasha as giving राज्य, read here as authority, office or status. "
                f"{_CONTEXT} {_LIMIT_WORK}"
            ),
            justification=_justification(
                locator="verse 89 (second line); PDF p. 438 (printed p. 440)",
                original="मानस्ति तपोधीश दशा राज्यप्रदायिनी ॥ ८९ ॥",
                translation="The Dasha of the ninth lord (तपोधीश) placed in the tenth (मान) gives "
                "राज्य (rule, authority).",
                reasoning=(
                    "The verse names the Dasha of the ninth lord and its placement in the tenth. "
                    "राज्य is rendered as authority, office or status (the reviewer's Sitting 2 "
                    "items 2, 20 and 23), never as a government job."
                ),
                confidence=ProvisionalConfidence.HIGH,
                notes=(
                    "The edition prints मानस्ति तपोधीश, probably for मानस्थित-तपोधीश (placed in the "
                    "tenth); its Hindi agrees (दशमस्थित धर्मेश). The earlier project reading "
                    "'दशमस्थ धर्मेशदशा' is not what the page prints."
                ),
            ),
        ),
        CareerTimingReading(
            reading_id="provisional.bphs.timing.career.5th_lord.in_10.md.v1",
            reading_version="v1",
            code="P4",
            house=5,
            placements=((5, 10),),
            statement=(
                "With the D1 fifth-house lord in the tenth house, the text describes this lord's "
                "Dasha as giving सम्पत्, read here as prosperity, wealth or resources. "
                f"{_CONTEXT} {_LIMIT_GAIN}"
            ),
            justification=_justification(
                locator="verse 89 (first line); PDF p. 438 (printed p. 440)",
                original="कर्मस्थानस्थ बुद्धीशदशा सम्पत्करी भवेत् ।",
                translation="The Dasha of the lord of the house of intellect (बुद्धीश, the fifth "
                "lord) placed in the tenth house brings prosperity (सम्पत्).",
                reasoning=(
                    "The verse names the Dasha of the fifth lord and its placement in the tenth. "
                    "सम्पत् is rendered as prosperity, wealth or resources (the reviewer's Sitting "
                    "2 item 23)."
                ),
                confidence=ProvisionalConfidence.HIGH,
                notes=(
                    "The edition prints बुद्धीश; its Hindi agrees (पंचमेश). The earlier project "
                    "reading 'पञ्चमेशदशा' is not what the page prints."
                ),
            ),
        ),
        CareerTimingReading(
            reading_id="provisional.bphs.timing.career.exchange_4_10.4th_lord.md.v1",
            reading_version="v1",
            code="P5a",
            house=4,
            placements=_EXCHANGE,
            statement=(
                "With the D1 fourth-house lord in the tenth house and the tenth-house lord in the "
                "fourth house, the text calls the Dasha of the fourth-house lord शुभ, "
                f"{_QUALITY} {_LIMIT_WORK}"
            ),
            justification=_justification(
                locator=_V85_LOCATOR,
                original=_V85,
                translation=_V85_TRANSLATION,
                reasoning=_V85_REASONING,
                confidence=ProvisionalConfidence.MEDIUM,
                notes=_V85_NOTES,
            ),
        ),
        CareerTimingReading(
            reading_id="provisional.bphs.timing.career.exchange_4_10.10th_lord.md.v1",
            reading_version="v1",
            code="P5b",
            house=10,
            placements=_EXCHANGE,
            statement=(
                "With the D1 fourth-house lord in the tenth house and the tenth-house lord in the "
                "fourth house, the text calls the Dasha of the tenth-house lord शुभ, "
                f"{_QUALITY} {_LIMIT_WORK}"
            ),
            justification=_justification(
                locator=_V85_LOCATOR,
                original=_V85,
                translation=_V85_TRANSLATION,
                reasoning=f"{_V85_REASONING} v.87 (the tenth lord in the fourth) is a separate "
                "rule and is shown on its own.",
                confidence=ProvisionalConfidence.MEDIUM,
                notes=_V85_NOTES,
            ),
        ),
        CareerTimingReading(
            reading_id="provisional.bphs.timing.career.5th_lord.joined_10th_lord.md.v1",
            reading_version="v1",
            code="P6",
            house=5,
            joined_with=10,
            statement=(
                "With the D1 fifth-house lord in the same sign as the tenth-house lord, the text, "
                "as the edition's Hindi reads it, calls the Dasha of the fifth-house lord शुभ, "
                f"{_QUALITY} {_LIMIT_WORK}"
            ),
            justification=_justification(
                locator="verse 83 (second line); PDF p. 437 (printed p. 439)",
                original="तथैव मानाधिपसंयुतस्य सुतेश्वरस्यापि दशाशुभास्यात् ॥ ८३ ॥",
                translation="Likewise, the Dasha of the fifth lord joined with the lord of the "
                "tenth (मान) is also auspicious (शुभ).",
                reasoning=(
                    "The printed दशाशुभास्यात् can be split as दशा शुभा स्यात् (auspicious) or दशा "
                    "अशुभा स्यात् (the opposite). शुभा is read because of तथैव ('likewise', after a "
                    "first line that names gains) and because the edition's Hindi says शुभद. The "
                    "reviewer held this inference on 2026-11-24 and is asked to decide it. शुभ is "
                    "a modifier and never Career evidence by itself (Sitting 2 item 21), so no "
                    "result for work is stated."
                ),
                confidence=ProvisionalConfidence.LOW,
                notes="The verse number is printed clearly as ८३.",
                conventions=(
                    "'Joined' means the same sign, with no separate degree-orb requirement for "
                    "rule matching (the reviewer's Sitting 2 item 19). One planet that rules both "
                    "houses is not read as joined with itself.",
                    CHILD_GLOSS_CONVENTION,
                ),
            ),
        ),
    ),
)

# NEXT-TIMING-FIX: why each reading was held (owner decision, 2026-12-11).  NEXT-PANEL-FIX: the
# same reasons are what the review pack asks the reviewer to settle first (they are shown again).
HOLD_REASONS: Final[Mapping[str, str]] = {
    "P1": "The clause may belong to the eighth lord: the edition's Hindi gives it to the eighth "
    "lord, its Sanskrit order to the tenth.",
    "P3": "The pack the reviewer approved quoted the verse wrongly (it did not give the words the "
    "edition prints).",
    "P4": "The pack the reviewer approved quoted the verse wrongly (it did not give the word the "
    "edition prints).",
    "P6": "The reviewer wrote on 2026-11-24 that it is not to go live on the inference that the "
    "printed word is शुभा.",
}
_HELD_UNTIL: Final = (
    "Held by the project owner on 2026-12-11 until the reviewer confirms it in his itemised review."
)
# Corpus v2's ``held_reason`` of each held reading.
HELD_READINGS: Final[Mapping[str, str]] = {
    code: f"{reason} {_HELD_UNTIL}" for code, reason in HOLD_REASONS.items()
}


def _held(reading: CareerTimingReading) -> CareerTimingReading:
    """``reading`` with its wording held: a new version, the drafted wording kept for the pack."""
    return CareerTimingReading.model_validate(
        {
            **reading.model_dump(),
            "reading_version": "v2",
            "statement": HELD_STATEMENT,
            "wording": "held",
            "held_reason": HELD_READINGS[reading.code],
            "proposed_wording": reading.statement,
        }
    )


CAREER_TIMING_READINGS_V2: Final = CareerTimingReadingCorpus(
    corpus_version="v2",
    readings=tuple(
        _held(reading) if reading.code in HELD_READINGS else reading
        for reading in CAREER_TIMING_READINGS_V1.readings
    ),
)

# NEXT-PANEL-FIX (owner decision, 2026-12-12): P1, P3, P4 and P6 shown again under the general
# approval, as before NEXT-TIMING-FIX: v1's seven records, unchanged (so their register entries and
# hashes are v1's).
CAREER_TIMING_READINGS_V3: Final = CareerTimingReadingCorpus(
    corpus_version="v3", readings=CAREER_TIMING_READINGS_V1.readings
)

ACTIVE_CAREER_TIMING_READINGS: Final = CAREER_TIMING_READINGS_V3
