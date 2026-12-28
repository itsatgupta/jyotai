"""NEXT-V160: the reading of each house lord in each house (भावेशफल), 12 lords × 12 houses.

The selected edition's chapter on the results of the house lords (भावेशफलाध्यायः, the 13th chapter of
the पूर्वखण्ड, verses 1–91) says what each lord does in each house.  ``knowledge/data/
jyotish-house-lords.json`` has one record for each of the 144 placements, with its verse and PDF
page:

* ``REUSED``: the app already has one or more approved readings of the placement; they are shown
  unchanged, and the record only names them (``reuses``, checked against the rules' conditions);
* ``OWNER_APPROVED_FINAL``: a reading written for this record, in English and Hindi, labelled
  "Owner-approved, not independently certified" (the owner's sign-off is final, 2026-12-28).  Like
  the gentler wordings, it keeps what the verse says honestly, names a hard clause only as a theme
  to be mindful of, and says in ``left_out`` what it leaves out;
* ``HELD``: nothing honest is left under the owner's fear rule, or the wording is not verified, or
  the edition prints no verse (``why_held``).  Nothing is shown.

Every new reading passes every wording guard, in both languages, whatever its status
(:func:`problem_with`).  No chart is calculated here and no language model is involved.
"""

from collections.abc import Mapping
from functools import cache
from pathlib import Path
from typing import Final, Literal

from pydantic import BaseModel, ConfigDict, Field, model_validator

from astrologer.knowledge.gentle_wordings import english_violation, hindi_violation
from astrologer.knowledge.owner_approval import OWNER_FINAL, OwnerApproval

RECORD: Final = Path(__file__).parent / "data" / "jyotish-house-lords.json"
CORPUS_ID: Final = "jyotish.house-lords"
SOURCE_WORK: Final = "Brihat Parashara Hora Shastra (selected edition, bphs.selected-edition@v1)"
CHAPTER: Final = "भावेशफलाध्यायः (the results of the house lords)"
HOUSES: Final = range(1, 13)
Status = Literal["REUSED", "OWNER_APPROVED_FINAL", "HELD"]


class HouseLordReading(BaseModel):
    """One lord in one house."""

    model_config = ConfigDict(frozen=True, extra="forbid")

    lord: int = Field(ge=1, le=12)
    house: int = Field(ge=1, le=12)
    status: Status
    verse: int | None = Field(ge=1, le=91)
    """None: the edition prints no verse for the placement."""
    pdf_page: str | None
    sanskrit: str = ""
    translation: str = ""
    """The whole verse, its hard clauses included: for the owner's record, never shown."""
    reuses: tuple[str, ...] = ()
    english: str | None = None
    hindi: str | None = None
    left_out: str = ""
    why_held: str = ""
    owner_approval: OwnerApproval | None = None

    @property
    def reading_id(self) -> str:
        return f"bphs.d1.house_lord.{self.lord}.equals_{self.house}.bhavesha.v1"

    @model_validator(mode="after")
    def _is_consistent(self) -> "HouseLordReading":
        new = self.status == OWNER_FINAL
        if new != (self.english is not None and self.hindi is not None):
            raise ValueError("a new reading (and only one) has its English and its Hindi")
        if new != (self.owner_approval is not None):
            raise ValueError("a new reading (and only one) carries the owner's approval")
        if (self.status == "REUSED") != bool(self.reuses):
            raise ValueError("a reused placement names the readings it reuses")
        if (self.status == "HELD") != bool(self.why_held):
            raise ValueError("a held placement (and only one) says why")
        if self.status != "HELD" and (self.verse is None or self.pdf_page is None):
            raise ValueError("a shown reading cites its verse and page")
        return self


class HouseLordCorpus(BaseModel):
    model_config = ConfigDict(frozen=True, extra="forbid")

    corpus_id: Literal["jyotish.house-lords"] = CORPUS_ID
    version: str = Field(pattern=r"^v\d+$")
    source_work: str = SOURCE_WORK
    chapter: str = CHAPTER
    drafted_by: str
    records: tuple[HouseLordReading, ...]

    @model_validator(mode="after")
    def _covers_every_placement(self) -> "HouseLordCorpus":
        found = [(record.lord, record.house) for record in self.records]
        if found != [(lord, house) for lord in HOUSES for house in HOUSES]:
            raise ValueError("one record for each of the 144 placements, in order")
        return self

    def at(self, lord: int, house: int) -> HouseLordReading:
        """The record of ``lord`` in ``house``."""
        return self.records[(lord - 1) * 12 + house - 1]

    @property
    def release_id(self) -> str:
        return f"{self.corpus_id}@{self.version}"


@cache
def active_house_lords() -> HouseLordCorpus:
    """The packaged record (loaded once)."""
    return HouseLordCorpus.model_validate_json(RECORD.read_text("utf-8"))


def problem_with(record: HouseLordReading) -> str | None:
    """The first guard a new reading's English or Hindi fails, else None: the strictest set the app
    has (a gentler wording of a rule: ``gentle_wordings``)."""
    if record.english is None or record.hindi is None:
        return "no new reading"
    return english_violation(record.reading_id, "rule", record.english) or hindi_violation(
        record.hindi, record.english
    )


@cache
def new_readings() -> Mapping[tuple[int, int], HouseLordReading]:
    """The new readings an answer may show, by (lord, house)."""
    return {
        (record.lord, record.house): record
        for record in active_house_lords().records
        if record.status == OWNER_FINAL and problem_with(record) is None
    }


def reused_rule_ids() -> dict[tuple[int, int], tuple[str, ...]]:
    """The approved readings the app already has, by the one placement each condition names: the
    rules an answer can show and the held rules shown in a gentler wording."""
    from astrologer.knowledge.gentle_wordings import shown_wordings
    from astrologer.knowledge.plain_words_paraphrases import rule_catalogue
    from astrologer.knowledge.provisional_pack_v7 import ACTIVE_PROVISIONAL_CORPUS
    from astrologer.knowledge.tenth_lord_in_7_pack_v1 import ACTIVE_PRODUCTION_RELEASE

    shown = {rule.rule_id for rule in rule_catalogue()} | set(shown_wordings())
    rules = [
        *(envelope.rule for envelope in ACTIVE_PRODUCTION_RELEASE.envelopes),
        *(rule.rule for rule in ACTIVE_PROVISIONAL_CORPUS.rules),
    ]
    found: dict[tuple[int, int], list[str]] = {}
    for rule in rules:
        condition = rule.condition
        parts = (condition.fact_id or "").split(".")
        if rule.rule_id not in shown or parts[2:3] != ["house_lord"]:
            continue
        values = condition.expected_values or (condition.expected_value,)
        for house in values:
            if isinstance(house, int):
                found.setdefault((int(parts[3]), house), []).append(rule.rule_id)
    return {place: tuple(rule_ids) for place, rule_ids in found.items()}
