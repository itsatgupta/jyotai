# Approval record: the general approval of the review packs, v2 (NEXT-TIMING-FIX)

Supersedes `jyotish.general-approval.review-packs.v1.md` for the Career timing readings P1, P3, P4 and P6. The rest of v1
holds unchanged (the reviewer, the label, what the approval does and does not do).

| Field | Value |
| --- | --- |
| Record ID | `jyotish.general-approval@v2` (`apps/api/src/astrologer/knowledge/data/jyotish-general-approval.json`) |
| Decision | Owner (Atul), 2026-12-11: **P1, P3, P4 and P6 back to held**, out of the answers and panels, until Pandit Shastri confirms each one in his itemised review. **P2 and P5 stay shown** under the general approval |
| Reasons (owner's) | P1 may belong to the 8th lord; P3 and P4 were misquoted in the pack he approved; P6 he said in writing not to take live |
| Channel | The NEXT-TIMING-FIX brief (owner, 2026-12-11) |
| Readings corpus | `jyotish.provisional.career-timing@v2`: P1, P3, P4, P6 are v2 records with wording **held** (statement = the held notice; the drafted wording kept apart as `proposed_wording`, for the review pack only); P2, P5a, P5b are v1's records, unchanged |
| Register | 36 entries (was 40): v1's entries for P1, P3, P4 and P6 removed; every other entry byte for byte v1's (tested). Its `scope` names the four held readings |
| Not covered | 22 items (was 18): the 18 rules with held wording and the 4 held readings. `record` refuses each (`wording_held`) |

## What "held" means here

A held reading is never an item in any answer: not under the general approval, not as a DRAFT with "Show provisional
interpretations (beta)" on, not in the evidence and not in the "In plain words" panel. Its id, its proposed wording and its
own translation appear in no response (tested on synthetic charts that matched each reading in 2027, toggle off and on, and
over the whole benchmark v37: `responses_with_a_held_timing_reading` 0). The verse, reading, notes, condition and
confidence are v1's.

## The corrected quotes (checked again against the page images, PDF pp. 436–438, 2026-12-11)

| Item | The pack he approved quoted | The edition prints | The edition's Hindi |
| --- | --- | --- | --- |
| P1 (v.79) | वित्तं राज्यपतेर्नृपाश्रयम् (a corrected form; the pack did not say the Hindi names the 8th lord) | वित्तं राजपतेर्मुपाश्रयमथोलाभं हिलाभेशितुः । | अष्टमेश की दशा में राजा के आश्रय से धन का लाभ, लाभेश की दशा में लाभ … |
| P3 (v.89) | दशमस्थ धर्मेशदशा राज्यप्रदायिनी ॥ ८९ ॥ | मानस्ति तपोधीश दशा राज्यप्रदायिनी ॥ ८९ ॥ | दशमस्थित धर्मेश की दशा राज्य देने वाली होती है।।८९।। |
| P4 (v.89) | कर्मस्थानस्थ पञ्चमेशदशा सम्पत्करी भवेत् । | कर्मस्थानस्थ बुद्धीशदशा सम्पत्करी भवेत् । | कर्म भाव में बैठे हुये पंचमेश की दशा सम्पत्ति देने वाली होती है। |
| P6 (v.83) | … सुतेश्वरस्यापि दशा शुभा स्यात् ॥ ८३ ॥ (already split as शुभा) | तथैव मानाधिपसंयुतस्य सुतेश्वरस्यापि दशाशुभास्यात् ॥ ८३ ॥ | उसी प्रकार कर्मेश से युत पंचमेश की दशा भी शुभद होती है।।८३।। |

Read by engineering's AI agent from the page images, not by a person: the source stays unverified until the reviewer
confirms it.

**Found while checking (P5, still shown):** v.85 prints प्राहुज्योतिः (no repha); the record has प्राहुर्ज्योतिः. The sense is
the same ("they declare"). The record is not changed: a change would void the hash the general approval is bound to. The
pack asks the reviewer, and the record is corrected with his verdict.

## The exact questions (the pack's "Start here", `docs/review/sitting-2-pack.pdf`)

- **P1:** Whose Dasha does v.79 give "wealth through the king's shelter" to: the tenth lord's (राजपति, in the Sanskrit's
  order of lords) or the eighth lord's (अष्टमेश, as the edition's Hindi says)? If the tenth lord's: does the Dasha frame
  of v.78 govern v.79?
- **P3:** Does the printed मानस्ति तपोधीश mean "the ninth lord placed in the tenth" (मानस्थित-तपोधीश), so that v.89 gives
  राज्य in that ninth lord's Dasha?
- **P4:** Does the printed बुद्धीश mean the fifth lord, so that v.89 gives सम्पत् in the Dasha of the fifth lord placed in
  the tenth?
- **P6:** Is the printed दशाशुभास्यात् to be read दशा शुभा स्यात् ("is auspicious") or दशा अशुभा स्यात् ("is inauspicious")?

Each has Approve / Edit / Keep held / Reject and the wording proposed (drafted by AI, not shown in the app).

## To record his verdict

Approve or Edit: a new reading version with wording `shown` (his wording for Edit), recorded as his itemised review (the
reviewer's own record; `reviewer_guard`), then shown. Keep held: nothing changes. Reject: the reading leaves the corpus
in a new version. Nothing becomes shown again through the general approval.

## In code

`knowledge/career_timing_readings.py` (`CAREER_TIMING_READINGS_V2`, `HELD_READINGS`), `knowledge/general_approval.py`
(`wording_held`), `application/provisional.py` (a held reading is never an item), `knowledge/sitting2_pack.py` ("Start
here"). Tests: `tests/test_general_approval.py`, `tests/test_commentary_02.py` (the pack), benchmark v37.
