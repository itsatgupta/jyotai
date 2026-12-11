# Next sitting with the expert reviewer: agenda

Created 2026-12-06 (NEXT-COMMENTARY-01); updated 2026-12-06 (NEXT-COMMENTARY-02: the general approval, the printable pack) and 2026-12-11
(NEXT-GENERAL-APPROVAL: it covers the review packs). Reviewer on record: Pandit Shastri (given name not
supplied), Acharya. Each item says what is asked, where the material is and how engineering
records the decision. Nothing on this agenda is decided by AI pre-review or by the project owner
alone: only the reviewer's decision promotes astrology content to REVIEWED, and only the reviewer's
approval unlocks a commentary.

Open items are numbered as in `docs/HANDOVER.md` ("Open items") and `docs/LAUNCH_CHECKLIST.md`.

## 1. The astrologer's commentary (item 32): itemised review after launch

- **Decided (2026-12-06):** Pandit Shastri gave **general approval** of all 35 commentaries for
  launch and will review each in detail once the app is live (written confirmation kept by the
  owner). Recorded as `REVIEWER_GENERAL_APPROVAL` (NEXT-COMMENTARY-02), not as REVIEWED: wherever a
  commentary is used it is labelled "Approved by Pandit Shastri (general approval); itemised review
  after launch", and the About page says what that means. It unlocks the commentaries for the
  Astrologer's view when that is enabled (it is off: the public launch is panel-only); it promotes
  no provisional rule, releases no held or paused verse and changes no guard.
- **What:** 35 commentaries written in advance, one per situation the app can show (Career 20,
  Marriage 15): (a) the natal rules the answer shows; (b) the two reviewed timing rules (v.87,
  v.140); (c) the running Mahadasha or Antardasha of the 10th lord, the 7th lord or Venus; (d)
  synthesis points (the 10th lord also rules the Lagna; own, exaltation or debilitation sign of the
  10th lord, the 7th lord and Venus; the 10th or 7th lord in a kendra or a trikona; Venus also the
  7th lord; the 7th lord vargottama).
- **Material:** the printable pack `docs/review/sitting-2-pack.pdf` (copy at
  `~/Desktop/jyotai-review/sitting-2-pack.pdf`; diffable copy `sitting-2-pack.md`): each
  commentary with its condition, the rule it accompanies, the source it cites, its text and space
  for the verdict (Approve / Edit / Reject). The Markdown pack `docs/review/commentary-review.md`
  holds the same entries with tick boxes for recording.
- **Asked for his specific judgement (flagged ⚑):** the debilitation (nīca) commentaries (K18, K28,
  K34: nīca-bhaṅga is not calculated), the sign-dignity ones (K16, K17, K26, K27, K32, K33; the
  glossary shows dignity as a fact only; Sitting 1 item 21), vargottama (K35: the first D9 reading,
  item 14) and the kendras (K19, K29).
- **Owner decisions he should know (2026-12-06):** at most two commentaries per answer (timing
  rule, natal rule, Dasha, synthesis, in that order), 400 words for the whole view; a commentary
  may stand in for its rule's plain words, the rule still named; a synthesis point never shows
  where that lord's own placement rule is held or paused (so the 7th lord's kendra commentary K29
  cannot show at all until a held 7th-lord rule is released).
- **Recording:** `cd apps/api && uv run python -m astrologer.knowledge.commentary_review --apply
  <the marked pack, transcribed into commentary-review.md> --approved-by reviewer --approved-on
  <date> --channel "<how it reached us>"`: an approval becomes REVIEWER_APPROVED ("Reviewed
  commentary"), an edit replaces the text, a rejection removes it. If the view is on by then, an
  edit needs the v7 gate again before it is deployed.

## 1a. In the same pack: the items his general approval covers (NEXT-GENERAL-APPROVAL, 2026-12-11)

The owner recorded on 2026-12-11 that the general approval covers all content in the review packs (written
confirmation kept by the owner). 40 more items are now shown by default under the general-approval label, and each has
Approve / Edit / Reject and space to write. Record:
`docs/admissions/jyotish.general-approval.review-packs.v1.md`.

- **Part 2, the Career timing readings P1–P6** (seven: P5 gives two). **Please start here.** He had held these on
  2026-11-24, and the wording is new: drafted by AI on 2026-12-11, not seen by him. Most needed: P1 (the edition's Hindi
  gives the clause to the 8th lord, its Sanskrit order to the 10th), the v.78 frame over v.79, the printed words of v.89
  (P3, P4), the split of दशाशुभास्यात् (P6; if अशुभा, reject), and his own wording for P5 if he prefers one.
- **The X18 reading:** a source verse (item 6), or it stays a labelled convention.
- **Part 3, item 13:** the 8 held Marriage rules of the 7th lord: wording, keep held, or reject. The general approval
  does not cover them.
- **Part 4:** the 14 provisional rules now shown (Wealth 8, Children 2, Marriage 1, Property 1, Education 1,
  Spirituality 1). **Part 5:** the 19 significations now shown.

## 2. Carried over

- **Item 12:** final expert review of every provisional rule and signification,
  `research/final-review/review-pack.md` (the shown ones are in the printable pack, 1a; the other 10
  held rules, Wealth 2, Children 5 and Education 3, only there).
- **Item 2:** the itemised verdicts on P1–P6 (1a); the Dasha corpus is still empty.
- **Item 3:** v.76 user wording (10th lord in the 8th, withheld) and v.72 मद (10th lord in the
  7th, paused).
- **Item 13:** Marriage: wording for the 8 held 7th-lord rules (1a), any marriage timing rule.
- **Item 14:** a D9 reading method for marriage, if any (see also item 1 above, vargottama).
- **Item 6:** a source verse for X18 (the running-period commentaries rest on X18; in the
  printable pack, 1a).
- **Items 16, 17, 22, 24, 26:** Wealth, Property, Children and Education decisions listed in the
  final review pack.
