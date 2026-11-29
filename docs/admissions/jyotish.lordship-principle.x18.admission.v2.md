# Principle admission record: X18 lordship principle (Period themes): reviewer name (superseding record)

| Field | Value |
| --- | --- |
| Record ID | `jyotish.lordship-principle.x18.admission.v2` |
| Status | `ADMITTED` (unchanged) |
| Supersedes | `jyotish.lordship-principle.x18.admission.v1` (`docs/admissions/jyotish.lordship-principle.x18.admission.v1.md`). That record is not edited. |
| Change | The reviewer's name only. |
| Recorded | 2026-11-29 (NEXT-LAUNCH-02), on the project owner's instruction |

## Change

| Field | Superseded record | This record |
| --- | --- | --- |
| Reviewer | Pandit ji (full name pending) | **Pandit Shastri** (given name not supplied) |

Source of the name: the project owner confirmed on 2026-11-29 that the reviewer's name is
"Pandit Shastri". No given name was supplied, and none is assumed. If the owner supplies one, a
further record supersedes this one.

This record is about the **admission record** of X18 v1. It is not the X18 rule version v2 (`jyotish.lordship-principle.x18@v2`, the compact form), which is recorded in `jyotish.admit02.sitting-1-2.admission.v1` and its superseding record `jyotish.admit02.sitting-1-2.admission.v2`.

## Unchanged

Everything else in the superseded record applies as written: the source, text, condition and
approved wording; every decision, held or paused item and date; the qualification (Acharya); the
channel (verbal, relayed by Atul, 2026-11-23; general approval "as proposed"); the verbatim statement; and "independence not recorded". No rule,
condition, wording, weight, release, manifest or benchmark changes with this record.

## In code

The released review records in `knowledge/career_part0_pack_v1.py` (`EXPERT_REVIEWER = "Pandit ji"`) keep the reviewer string they were released with:
released manifests are frozen and are not edited. Since NEXT-LAUNCH-02 the evidence disclosure
labels these rules "Independent reviewer (Pandit Shastri, Acharya)"
(`application/review_types.py`, name in `knowledge/reviewer_identity.py`).
