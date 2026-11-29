"""The expert reviewer's name as recorded (NEXT-LAUNCH-02, open item 1 closed).

The project owner confirmed on 2026-11-29 that the reviewer's name is "Pandit Shastri"; no
given name was supplied.  The released review records keep the strings they were released with
(``career_part0_pack_v1.EXPERT_REVIEWER``, ``admit02_pack_v1.ADMIT02_REVIEWER``): released
manifests are frozen.  The superseding records below carry the name; display text reads it from
here.  No rule, condition, wording or release changes.
"""

from datetime import date
from typing import Final

REVIEWER_NAME: Final = "Pandit Shastri"
REVIEWER_GIVEN_NAME: Final[str | None] = None
REVIEWER_GIVEN_NAME_NOTE: Final = "given name not supplied"
REVIEWER_QUALIFICATION: Final = "Acharya"
REVIEWER_NAME_CONFIRMED_ON: Final = date(2026, 11, 29)
REVIEWER_NAME_CONFIRMED_BY: Final = "project owner"

# Superseded record -> superseding record (reviewer name only; the originals are not edited).
SUPERSEDING_RECORDS: Final[dict[str, str]] = {
    "docs/admissions/jyotish.career.10th-lord-in-1.admission.v1.md": (
        "docs/admissions/jyotish.career.10th-lord-in-1.admission.v2.md"
    ),
    "docs/admissions/jyotish.career.10th-lord-in-2-3-7.admission.v1.md": (
        "docs/admissions/jyotish.career.10th-lord-in-2-3-7.admission.v2.md"
    ),
    "docs/admissions/jyotish.career.10th-lord-in-8.admission.v1.md": (
        "docs/admissions/jyotish.career.10th-lord-in-8.admission.v2.md"
    ),
    "docs/admissions/jyotish.lordship-principle.x18.admission.v1.md": (
        "docs/admissions/jyotish.lordship-principle.x18.admission.v2.md"
    ),
    "docs/admissions/jyotish.signification.part0b.admission.v2.md": (
        "docs/admissions/jyotish.signification.part0b.admission.v3.md"
    ),
    "docs/admissions/jyotish.admit02.sitting-1-2.admission.v1.md": (
        "docs/admissions/jyotish.admit02.sitting-1-2.admission.v2.md"
    ),
    "docs/validation/CALC-03-expert-check.md": "docs/validation/CALC-03-expert-check.v2.md",
}


def reviewer_record_line() -> str:
    """One line for documents: name, given-name status, qualification and confirmation."""
    return (
        f"{REVIEWER_NAME} ({REVIEWER_GIVEN_NAME_NOTE}), {REVIEWER_QUALIFICATION}; name "
        f"confirmed by the {REVIEWER_NAME_CONFIRMED_BY} on {REVIEWER_NAME_CONFIRMED_ON.isoformat()}"
    )
