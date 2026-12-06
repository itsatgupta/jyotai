# Next sitting with the expert reviewer: agenda

Created 2026-12-06 (NEXT-COMMENTARY-01). Reviewer on record: Pandit Shastri (given name not
supplied), Acharya. Each item says what is asked, where the material is and how engineering
records the decision. Nothing on this agenda is decided by AI pre-review or by the project owner
alone: only the reviewer's decision promotes astrology content to REVIEWED, and only the reviewer's
approval unlocks a commentary.

Open items are numbered as in `docs/HANDOVER.md` ("Open items") and `docs/LAUNCH_CHECKLIST.md`.

## 1. New: the astrologer's commentary (item 32)

- **What:** 35 commentaries written in advance, one per situation the app can show (Career 20,
  Marriage 15): (a) the natal rules the answer shows, per house (the 10th lord in ten houses; the
  provisional 7th lord in the 12th); (b) the two reviewed timing rules (v.87, v.140); (c) the
  running Mahadasha or Antardasha belonging to the 10th lord, the 7th lord or Venus; (d) synthesis
  points (the 10th lord also rules the Lagna; own, exaltation or debilitation sign of the 10th
  lord, the 7th lord and Venus; the 10th or 7th lord in a kendra or a trikona; Venus also the 7th
  lord; the 7th lord vargottama).
- **Material:** `docs/review/commentary-review.md` (status DRAFT): for each, the exact condition,
  the rule it accompanies, the source cited, the draft, and Approve / Edit / Reject boxes.
- **Asked of the reviewer:** tick one box per commentary; supply a verse where a draft cites only a
  principle (sign dignity, kendra, trikona, vargottama, the Lagna lord) if one should be recorded.
- **Decisions the reviewer may want to take first** (engineering's notes in the pack): the
  dignity commentaries explain what a dignity means in practice (the glossary says dignity is shown
  as a fact only; Sitting 1 item 21 made it a modifier); the vargottama commentary would be the
  first reviewed D9 reading (item 14); the kendra commentaries also fire where the house-specific
  rule is paused or held; the 7th-lord-in-the-12th commentary sits next to a provisional rule
  (approving it does not admit the rule).
- **Recording:** `cd apps/api && uv run python -m astrologer.knowledge.commentary_review --apply
  <handed-back pack> --approved-by reviewer --approved-on <date> --channel "<how it reached us>"`.
  Then engineering runs the view's v6 real gate (with a spend cap) and regenerates its samples for
  the owner's sign-off before any approved commentary reaches a user.

## 2. Carried over

- **Item 12:** final expert review of every provisional rule and signification,
  `research/final-review/review-pack.md`.
- **Item 2:** held Part 1 items (source verification for P1, P2, P3, P4, P6; reviewer wording for
  P5); the Dasha corpus is still empty.
- **Item 3:** v.76 user wording (10th lord in the 8th, withheld) and v.72 मद (10th lord in the
  7th, paused).
- **Item 13:** Marriage: wording for the 8 held 7th-lord rules, the 3 provisional Marriage
  significations, any marriage timing rule.
- **Item 14:** a D9 reading method for marriage, if any (see also item 1 above, vargottama).
- **Item 6:** a source verse for X18 (the running-period commentaries rest on X18).
- **Items 16, 17, 22, 24, 26:** Wealth, Property, Children and Education decisions listed in the
  final review pack.
