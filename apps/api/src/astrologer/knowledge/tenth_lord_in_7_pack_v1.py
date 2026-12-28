"""NEXT-V170: the 10th lord in the 7th house, by Pandit Shastri's decision; release v13.

Since NEXT-ADMIT-02 (release v12, ``admit02_pack_v1``) this placement said only that a reviewed
indication exists with its wording pending source verification, because it was open whether मद in
v.72 names the 7th house.  On 2026-12-28 the project owner relayed Pandit Shastri's decision: the
placement "gives a profession related to business" (written confirmation kept by the owner).

* **The reading is his, not the verse's.**  v.72 speaks of the native's character and names no
  profession, so the reading cites his decision as its source, never the verse, and says so.  What
  मद means in v.72 is not used and stays recorded on the v12 passage.
* The wording (English here, Hindi in ``localization.expert_hindi``) was written from his decision
  by an AI agent in the engineering session of 2026-12-28, with the usual limits; it passes every
  guard.  He decided the content; he has not confirmed the wording word for word.
* Nothing else changes: the rule keeps its id, version and condition and points to a new
  interpretation record, and every v12 record stays in the registry.  The 10th lord in the 8th
  (v.76) stays withheld.

Record: ``docs/admissions/jyotish.career.10th-lord-in-7.admission.v1.md``.
"""

from datetime import UTC, date, datetime
from typing import Final

from astrologer.knowledge.admit02_pack_v1 import (
    ACTIVE_PRODUCTION_RELEASE as RELEASE_V12,
)
from astrologer.knowledge.admit02_pack_v1 import (
    RULE_IN_7,
)
from astrologer.knowledge.admit02_pack_v1 import (
    WITHHELD_WORDING_CLAUSES as WITHHELD_IN_V12,
)
from astrologer.knowledge.corpus import (
    ManifestRule,
    ProductionCorpusManifest,
    ProductionRelease,
    envelope_sha256,
)
from astrologer.knowledge.models import (
    ReviewCategory,
    ReviewedInterpretation,
    ReviewRecord,
    ReviewStatus,
    RightsStatus,
    SourceKind,
    SourcePassage,
    SourceRecord,
    SourceRegistry,
    TranslationApplicability,
)
from astrologer.knowledge.reviewer_identity import REVIEWER_NAME, REVIEWER_QUALIFICATION

DECIDED_ON: Final = date(2026, 12, 28)
CHANNEL: Final = (
    "relayed by the project owner (Atul) on 2026-12-28; written confirmation kept by the owner"
)
DECISION: Final = "gives a profession related to business"
RECORD: Final = "docs/admissions/jyotish.career.10th-lord-in-7.admission.v1.md"

# Decided on this one rule, by name and date: the answers show it under "Reviewed by Pandit
# Shastri" with this date (``application.review_types``).
REVIEWED_INDIVIDUALLY: Final[dict[str, date]] = {RULE_IN_7: DECIDED_ON}

# The rules whose wording the app still withholds, with the clause the glance uses.
WITHHELD_WORDING_CLAUSES: Final[dict[str, str]] = {
    rule_id: clause for rule_id, clause in WITHHELD_IN_V12.items() if rule_id != RULE_IN_7
}
WITHHELD_WORDING_RULE_IDS: Final = frozenset(WITHHELD_WORDING_CLAUSES)

STATEMENT_IN_7: Final = (
    "With the lord of your 10th house in the 7th house, your work is connected with business, "
    "trade or partnerships. This is Pandit Shastri's reading of the placement. It does not by "
    "itself establish a specific profession, promotion, income, or timing."
)

SOURCE_ID: Final = "jyotai.reviewer-readings.pandit-shastri"
PASSAGE_IN_7: Final = f"{SOURCE_ID}.10th-lord.7"
SOURCE_TITLE: Final = "Pandit Shastri's reading"
LOCATOR: Final = "His decision on the 10th lord in the 7th house"
PASSAGE_REFERENCE: Final = (
    "Relayed by JyotAI's owner, who keeps the written confirmation; not a quotation from a "
    "classical text."
)


def _review(category: ReviewCategory) -> ReviewRecord:
    return ReviewRecord(
        category=category,
        status=ReviewStatus.REVIEWED,
        reviewer=REVIEWER_NAME,
        reviewed_at=datetime(DECIDED_ON.year, DECIDED_ON.month, DECIDED_ON.day, tzinfo=UTC),
        notes=(
            f"Reviewer: {REVIEWER_NAME}; qualification: {REVIEWER_QUALIFICATION}. Channel: "
            f'{CHANNEL}. Decision: "{DECISION}". The wording is the preparer\'s draft of that '
            f"decision, not his words; he has not confirmed it word for word. Record: {RECORD}."
        ),
    )


INTERPRETATION_IN_7: Final = ReviewedInterpretation(
    interpretation_id=f"{PASSAGE_IN_7}.interpretation",
    interpretation_version="v1",
    passage_id=PASSAGE_IN_7,
    translation_applicability=TranslationApplicability.NOT_APPLICABLE,
    statement=STATEMENT_IN_7,
    scope_notes=(
        "D1/Rashi only; static contextual natal evidence. The reviewer's own reading, not a "
        "quotation: v.72 of the selected edition names no profession, and the meaning of मद in it "
        "is not used. No scoring, polarity, timing, or career prediction."
    ),
    review=_review(ReviewCategory.INTERPRETATION_REVIEW),
)

SOURCE_REGISTRY: Final = SourceRegistry(
    registry_version="jyotish-source-registry-v14",
    sources=(
        *RELEASE_V12.registry.sources,
        SourceRecord(
            source_id=SOURCE_ID,
            source_version="v1",
            kind=SourceKind.SECONDARY,
            title=SOURCE_TITLE,
            tradition="Vedic/Jyotish",
            original_language="Not recorded (relayed in English)",
            rights_status=RightsStatus.REFERENCE_ONLY,
            review_notes=f"Decisions of {REVIEWER_NAME} on readings of his own; {CHANNEL}.",
        ),
    ),
    passages=(
        *RELEASE_V12.registry.passages,
        SourcePassage(
            passage_id=PASSAGE_IN_7,
            source_id=SOURCE_ID,
            locator=LOCATOR,
            passage_reference=PASSAGE_REFERENCE,
            review=_review(ReviewCategory.SOURCE_VERIFICATION),
        ),
    ),
    translations=RELEASE_V12.registry.translations,
    interpretations=(*RELEASE_V12.registry.interpretations, INTERPRETATION_IN_7),
)

PRODUCTION_ENVELOPES: Final = tuple(
    envelope.model_copy(
        update={
            "interpretation_id": INTERPRETATION_IN_7.interpretation_id,
            "formalization_review": _review(ReviewCategory.FORMALIZATION_REVIEW),
        }
    )
    if envelope.rule.rule_id == RULE_IN_7
    else envelope
    for envelope in RELEASE_V12.envelopes
)

FACT_CONTRACT: Final = RELEASE_V12.fact_contract
PRODUCTION_MANIFEST: Final = ProductionCorpusManifest(
    manifest_id="jyotish.production.cumulative",
    manifest_version="v13",
    registry_version=SOURCE_REGISTRY.registry_version,
    fact_contract_id=FACT_CONTRACT.contract_id,
    fact_contract_version=FACT_CONTRACT.contract_version,
    rules=tuple(
        ManifestRule(
            rule_id=item.rule.rule_id,
            rule_version=item.rule.rule_version,
            envelope_sha256=envelope_sha256(item),
        )
        for item in sorted(
            PRODUCTION_ENVELOPES, key=lambda item: (item.rule.rule_id, item.rule.rule_version)
        )
    ),
)
ACTIVE_PRODUCTION_RELEASE: Final = ProductionRelease(
    release_id="jyotish.production.cumulative",
    release_version="v13",
    manifest=PRODUCTION_MANIFEST,
    registry=SOURCE_REGISTRY,
    fact_contract=FACT_CONTRACT,
    envelopes=PRODUCTION_ENVELOPES,
)
