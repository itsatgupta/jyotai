# Approval record: the reviewer's general approval of the review packs (NEXT-GENERAL-APPROVAL)

| Field | Value |
| --- | --- |
| Record ID | `jyotish.general-approval@v1` (`apps/api/src/astrologer/knowledge/data/jyotish-general-approval.json`) |
| Status of every item | `REVIEWER_GENERAL_APPROVAL`. **Nothing is REVIEWED**; each item keeps its PROVISIONAL record |
| Reviewer | Pandit Shastri (given name not supplied), Acharya |
| Decision | His general approval covers all content in the review packs, not only the 35 commentaries |
| Channel | The project owner's statement (Atul), 2026-12-11; the written confirmation is kept by the owner. Engineering has not seen it |
| Label shown to users | "Approved by Pandit Shastri (general approval); itemised review after launch" |
| Next | His itemised review after launch (`docs/review/sitting-2-pack.pdf`) moves each item to REVIEWED or removes it |

## Covered: 40 items, shown by default

| Area | Rules | Significations | Timing readings | Total |
| --- | --- | --- | --- | --- |
| Career | 0 | 0 | 7 (P1, P2, P3, P4, P5 for each lord, P6) | 7 |
| Marriage | 1 | 2 | 0 | 3 |
| Wealth | 8 | 4 | 0 | 12 |
| Property | 1 | 8 | 0 | 9 |
| Children | 2 | 2 | 0 | 4 |
| Education | 1 | 3 | 0 | 4 |
| Spirituality (in the same pack) | 1 | 0 | 0 | 1 |
| **Total** | **14** | **19** | **7** | **40** |

Each entry holds the SHA-256 of the item's whole record. If the item changes, the entry no longer
applies and the item is a DRAFT again (shown only with the beta toggle).

## What the reviewer had said about P1–P6 before

His written verdicts of 2026-11-24 **held** all six: P1 and P2 until the v.78 Dasha frame is resolved from
the Sanskrit page; P3 until the text is verified; P4 a conditional yes if the text is confirmed; P5 agreed as two
separate claims, with no wording; P6 "provisionally auspicious", **not to go live on that inference**. They are shown
now because the owner recorded that the later general approval covers them. The questions he asked to have settled are
still open and are asked again in the pack.

**The wording of all seven readings was drafted by AI on 2026-12-11, after the approval.** He has not seen it. The pack
and the evidence in the app say so.

## The printed text (read from the page images on 2026-12-11, PDF pp. 436–438)

Read by engineering's AI agent, not by a person: the source stays unverified until the reviewer confirms it. Three
readings in the earlier pack came from the PDF's text layer and were wrong:

| Item | Earlier pack | The page |
| --- | --- | --- |
| P1, v.79 | "the Hindi assigns wealth through royal shelter to the 10th lord" | The Hindi names the **8th** lord (अष्टमेश). The Sanskrit lists 8th, 9th, राजपति, 11th, 12th, which puts the clause at the 10th. The reading follows the Sanskrit and says so |
| P3, v.89 | दशमस्थ धर्मेशदशा राज्यप्रदायिनी | मानस्ति तपोधीश दशा राज्यप्रदायिनी (Hindi agrees: the 9th lord in the 10th) |
| P4, v.89 | कर्मस्थानस्थ पञ्चमेशदशा… | कर्मस्थानस्थ बुद्धीशदशा… (Hindi agrees: the 5th lord) |

Also: v.79's Hindi repeats "in the Dasha of" for the lords it names (P1, P2); v.83's number is printed clearly and its
Hindi reads शुभद (P6), though the Sanskrit दशाशुभास्यात् can still be split either way. The candidate record for v.89
(`NinthLordInTenthTimingSourceRecord`) is frozen and keeps its earlier reading; it is not used.

## Not covered, unchanged

- **18 rules with held wording:** Marriage 8 (the 7th lord in the 1st, 2nd, 4th, 6th, 7th, 8th, 9th, 10th: judgements
  of conduct or fidelity, or a spouse's health), Children 5 (2nd, 5th, 6th, 8th, 12th: a number of children, a
  child's sex, or the denial or loss of children), Education 3 (5th: insulting and alarming; 9th and 10th: the verse may
  speak of the child, not the native, and no wording exists), Wealth 2 (6th, 12th: loss of wealth, poverty).
- **v.76** (the 10th lord in the 8th, withheld) and **v.72** for the 7th house (paused).
- The children hard guards, the health and distress replies, every out-of-scope line and every wording guard.
- **X18** keeps the label his own itemised verdicts gave it ("Project interpretive convention, reviewer-approved; no
  source verse identified"), which says more than a general approval. Its source verse is still open (item 6).

## In code

`knowledge/general_approval.py` (register, recorder, status), `knowledge/career_timing_readings.py` (P1–P6),
`knowledge/wording_checks.py` (every guard run strictly), `application/provisional.py` (display). Tests:
`apps/api/tests/test_general_approval.py`; benchmark v36.
