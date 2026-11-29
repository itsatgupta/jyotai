# Admission record: reviewer's Sitting 1 + 2 written verdicts (NEXT-ADMIT-02): reviewer name (superseding record)

| Field | Value |
| --- | --- |
| Record ID | `jyotish.admit02.sitting-1-2.admission.v2` |
| Status | `ADMITTED` / `HELD` / `PAUSED` items exactly as in the superseded record (unchanged) |
| Supersedes | `jyotish.admit02.sitting-1-2.admission.v1` (`docs/admissions/jyotish.admit02.sitting-1-2.admission.v1.md`). That record is not edited. |
| Change | The reviewer's name only. |
| Recorded | 2026-11-29 (NEXT-LAUNCH-02), on the project owner's instruction |

## Change

| Field | Superseded record | This record |
| --- | --- | --- |
| Reviewer | Pandit ji (full name pending) | **Pandit Shastri** (given name not supplied) |

Source of the name: the project owner confirmed on 2026-11-29 that the reviewer's name is
"Pandit Shastri". No given name was supplied, and none is assumed. If the owner supplies one, a
further record supersedes this one.

The verbatim verdicts file keeps its name (`research/prereview/pandit-ji-verdicts-2026-11-24.md`, SHA-256 `52f58fe5…0ac32`) and is not edited; "Pandit ji" there is the honorific form used in the relayed text.

## Unchanged

Everything else in the superseded record applies as written: the source, text, condition and
approved wording; every decision, held or paused item and date; the qualification (Acharya); the
channel (written verdicts relayed by Atul, 2026-11-24; authorship of the written verdicts not independently confirmed); the verbatim statement; and "independence not recorded". No rule,
condition, wording, weight, release, manifest or benchmark changes with this record.

## In code

The released review records in `knowledge/admit02_pack_v1.py` (`ADMIT02_REVIEWER = "Pandit ji (full name pending)"`) keep the reviewer string they were released with:
released manifests are frozen and are not edited. Since NEXT-LAUNCH-02 the evidence disclosure
labels these rules "Independent reviewer (Pandit Shastri, Acharya)"
(`application/review_types.py`, name in `knowledge/reviewer_identity.py`).
