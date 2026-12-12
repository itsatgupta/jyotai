# Approval record: the general approval of the review packs, v3 (NEXT-PANEL-FIX)

Supersedes `jyotish.general-approval.review-packs.v2.md` for the Career timing readings P1, P3, P4 and P6. The rest of v1
holds unchanged (the reviewer, the label, what the approval does and does not do).

| Field | Value |
| --- | --- |
| Record ID | `jyotish.general-approval@v3` (`apps/api/src/astrologer/knowledge/data/jyotish-general-approval.json`) |
| Decision | Owner (Atul), 2026-12-12: **P1, P3, P4 and P6 shown again** under Pandit Shastri's general approval, as before NEXT-TIMING-FIX. The owner and Pandit Shastri check them after launch; they stay first in the review pack with their questions |
| Channel | The NEXT-PANEL-FIX brief (owner, 2026-12-12) |
| Readings corpus | `jyotish.provisional.career-timing@v3`: v1's seven records, unchanged (P1–P6, P5 giving two), so each carries v1's version and hash. Corpus v2 (the four held) stays defined in code for the record |
| Register | 40 entries, **byte for byte v1's** (tested); only its version and its `scope` differ. The scope now says that P1, P3, P4 and P6, held by the owner from 2026-12-11, are covered again by the owner's decision of 2026-12-12 and are checked first after launch |
| Not covered | 18 items (as in v1): the 18 rules with held wording. `record` refuses each (`wording_held`) |
| Approved on | 2026-12-11 (the general approval itself is unchanged; this record changes only which readings it covers) |

## What the reader sees

Each of P1, P3, P4 and P6 is shown again in a Career answer about a period whose chart matches it, with its calculated
periods, labelled "Approved by Pandit Shastri (general approval); itemised review after launch", exactly as on
2026-12-11 before the hold (benchmark v38: every journey, panel commentaries set aside, equals v36 byte for byte).
None has plain words in the "In plain words" panel: none was drafted (the sheet lists them as A44–A47, "No draft yet").

## What is still asked (the pack's "Start here", `docs/review/sitting-2-pack.pdf`)

The questions, the earlier quotes and the corrected quotes are those of `jyotish.general-approval.review-packs.v2.md`,
unchanged. Each entry now gives why it was held (the reasons below) and the wording the app shows, with the choices
**Approve / Edit / Hold / Reject** ("Hold": the app stops showing it until he confirms it).

| Item | Why it was held on 2026-12-11 (owner's reasons) |
| --- | --- |
| P1 (v.79) | The clause may belong to the eighth lord: the edition's Hindi gives it to the eighth lord, its Sanskrit order to the tenth |
| P3 (v.89) | The pack the reviewer approved quoted the verse wrongly (it did not give the words the edition prints) |
| P4 (v.89) | The pack the reviewer approved quoted the verse wrongly (it did not give the word the edition prints) |
| P6 (v.83) | The reviewer wrote on 2026-11-24 that it is not to go live on the inference that the printed word is शुभा |

## To record his verdict

Approve: the reading stays as it is, recorded as his itemised review (the reviewer's own record; `reviewer_guard`).
Edit: a new reading version with his wording, recorded the same way. Hold: a new readings corpus version with the
reading `held` (as corpus v2 did) and a new register version without it. Reject: the reading leaves the corpus in a new
version. Any changed reading is a DRAFT until a new register entry covers it.

## In code

- `knowledge/career_timing_readings.py`: `CAREER_TIMING_READINGS_V3` (active), `HOLD_REASONS`; v2 kept with `HELD_READINGS`.
- `knowledge/general_approval.py`: `SCOPE`; the register regenerated with
  `uv run python -m astrologer.knowledge.general_approval --approved-on 2026-12-11 --channel "…" --register-version v3`
  (the channel is the one recorded in v1 and v2).
- `knowledge/plain_words_paraphrases.py`: `rule_catalogue()` lists P2, P5a, P5b (A41–A43) before P1, P3, P4, P6 (A44–A47).
- `knowledge/sitting2_pack.py`: "Start here" (`FIRST_TIMING_QUESTIONS`, `first_timing_items`).
- Tests: `tests/test_general_approval.py`, `tests/test_commentary_02.py`, `tests/test_panel_fix.py`,
  benchmark v38 (`tests/test_consultation_quality_benchmark.py`).
