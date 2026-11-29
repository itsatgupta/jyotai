# Signification admission record: packet 0b terms: reviewer name (superseding record)

| Field | Value |
| --- | --- |
| Record ID | `jyotish.signification.part0b.admission.v3` |
| Status | `ADMITTED` (unchanged) |
| Supersedes | `jyotish.signification.part0b.admission.v2` (`docs/admissions/jyotish.signification.part0b.admission.v2.md`). That record is not edited. |
| Change | The reviewer's name only. |
| Recorded | 2026-11-29 (NEXT-LAUNCH-02), on the project owner's instruction |

## Change

| Field | Superseded record | This record |
| --- | --- | --- |
| Reviewer | Pandit ji (full name pending) (v2 carries v1's review record unchanged) | **Pandit Shastri** (given name not supplied) |

Source of the name: the project owner confirmed on 2026-11-29 that the reviewer's name is
"Pandit Shastri". No given name was supplied, and none is assumed. If the owner supplies one, a
further record supersedes this one.

v2 superseded v1 (the 6th-house term शत्रु removed); that change stands. v1 and v2 are not edited. The released corpus stays `jyotish.signification.production@v2` / `@v3` as before.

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
