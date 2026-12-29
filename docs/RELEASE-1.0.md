# JyotAI 1.0 to 1.9

## Release 1.9.0 (tag `v1.9.0`)

2026-12-29. No Anthropic call. No calculation, rule, reading or guard changed, and no new prediction.

- **Answers read as an astrologer would explain them**, in English and Hindi: a direct first line, what in the chart it comes from in everyday words, what it
  means day to day, the current Mahadasha and Antardasha with their dates, one small step, and the offer of a personal consultation. Built by fixed rules from
  the calculated chart and the approved readings; no language model.
- **The readings, facts and evidence are one tap away**, unchanged, under "See the readings and facts behind this answer".
- **Three questions to ask next** under the latest answer; a tap asks at once. A question that names no part of life gets three to choose from.
- **Health** goes to a doctor, Tele-MANAS 14416 and 112, with no chart, no timing and no offer. The distress reply is word for word as it was.
- The voice and its samples are owner-approved, not independently certified. The sentences the samples did not show are in use and wait for the owner's check.

## Release 1.8.5 (tag `v1.8.5`)

2026-12-29. No Anthropic call. No calculation, rule, reading, reply or Hindi text changed.

- The site's address is **https://astroatul.com**: in the page's tags and share image, the messages the contact links open, the About page and the PDF's footer. `https://jyotai.vercel.app/` still serves the app.
- The birth form's fields stay in line when one of them shows an error.

## Release 1.8.4 (tag `v1.8.4`)

2026-12-29. No Anthropic call. No calculation, rule, reading or guard changed.

- The chart card is in Hindi on a Hindi page: "गणना की गई कुंडली · D1/राशि", and "लग्न" in place of "ASC".
- The other labels, status words, evidence headings and match lines that were still English on a Hindi page have Hindi now. The PDF had none.
- English pages are unchanged. Every Hindi text is owner-approved.

## Release 1.8.3 (tag `v1.8.3`)

2026-12-29. No Anthropic call. Web only.

- "What you get" on the home page: what the app gives, in short lines, in English and Hindi.
- A new chart opens at its results. The chart page's blocks take the full width again: no blank halves, no cut planet cards, titles under their labels.
- The zodiac wheel stands still, without controls, for readers who ask for reduced motion, and pauses when it is not seen.
- Every Hindi text is owner-approved.

## Release 1.8.2 (tag `v1.8.2`)

2026-12-29. No Anthropic call. Web only.

- The turning zodiac wheel is back on the home page, centred on the artwork's eclipse, with its controls in English and Hindi. Decorative only.

## Release 1.8.1 (tag `v1.8.1`)

2026-12-29. No Anthropic call. No calculation, rule, reading or guard changed.

- **The name is the first thing seen:** a clean gold "ASTROATUL" wordmark in the header, on the About page and on every PDF page; "AstroAtul"
  (एस्ट्रोअतुल) large on the home page; new icons, tab titles and share image.
- **Plain words on the home page**, in both languages. The technical method is on the About page.
- **A shorter PDF:** 12 to 14 pages for most charts, 15 for the busiest, instead of 17, with every section kept and made as fast as before.
- Benchmark **v62**: only the PDF's pages change. Every safety count is 0.
- The owner's sign-off of 1.8.0's texts is recorded. Three short texts wait for a tick (`docs/HANDOVER.md`, open items).

## Release 1.8.0 (tag `v1.8.0`)

2026-12-29. No Anthropic call. No calculation, rule, reading or guard changed.

- The app is now **AstroAtul** (astroatul.com; एस्ट्रोअतुल), a name-only change in every approved text (`docs/review/brand-rename.md`).
- The owner's logo and poster artwork: header, icons, home page, About page and PDF. Tagline: "Your chart, calculated exactly and explained simply".
- **"In short":** a summary of two to four plain sentences at the top of every section and PDF section, in English and Hindi.
- **"Personal consultation"** on the home page, the About page and the PDF's last page: a human service, apart from the app's answers.
- A new PDF: cover, contents, running header and footer, larger birth chart, clearer tables.
- Benchmark **v61**: 413 of 646 replies gain a summary, 16 of 16 PDFs their new pages; nothing else of v60 changes. Every safety count is 0.
- New texts: `docs/review/in-short-sheet.md`, approved by the owner on 2026-12-29.

## Release 1.7.0 (tag `v1.7.0`)

2026-12-28. **A free community service, ready for Pandit Shastri's hands-on test**, in English and Hindi. No calculation or guard changed; no AI model is
called.

- **10th lord in the 7th house:** Pandit Shastri's own reading, "Reviewed by Pandit Shastri · 28 Dec 2026", in the answers, "What the texts say for your
  chart", "Your house lords" and the PDF: *"With the lord of your 10th house in the 7th house, your work is connected with business, trade or
  partnerships. This is Pandit Shastri's reading of the placement. It does not by itself establish a specific profession, promotion, income, or
  timing."* The decision is his; the words were written by AI, and the tester guide asks him to confirm them. The 10th lord in the 8th stays held.
- **Free:** the footer and the About page say that JyotAI has no ads and takes no payments, and show the version.
- **"Personal consultation" and "Send feedback":** open the reader's own WhatsApp or email with a short message and no birth details. Hidden until the owner sets
  `CONSULT_WHATSAPP`, `CONSULT_EMAIL` and `OWNER_FEEDBACK_EMAIL` on Vercel. JyotAI stores nothing.
- **Privacy notice changed, so every browser is asked to agree once more** (`privacy-notice-draft-2026-12-28b`); flagged for the owner's lawyer.
- **The free server no longer sleeps** while the keep-alive runs (`HANDOVER.md`, "Keep-alive", with its limits).
- **Tester guide:** `docs/review/TESTER-GUIDE.md` and `.pdf`.
- **Owner sign-off recorded** (2026-12-28): the 18 fixed texts of 1.6.0. The 26 new Hindi texts (H1 22, H5 4): approved on 2026-12-29.
- **Changed journeys in the benchmark (v60):** the reading, or the lines that follow from it, and nothing else. 85 replies: main J02-04 J06-10 J16 J18-26 J28
  J30-34; comparison C01-04; bare comparison B05-08; children K26; consolidate F01, S01-06 S11 S16 S21 S26, X03; launch H24 H26, X03 X11, Y01-02 Y08 Y11;
  house lords and PDF V05 (both languages); what the texts say TS0327 0331 0335 0339 0343 0348 0350 0368 0370 0388 0390 0408 0410 0428 0430 0447 0449
  0450 0475 0514 0518 0522 0524 0525 0536 0542 0548 0550. The others differ only in the release's number and hash. 0 guard violations in
  either language, 0 held texts shown, 0 repeated and 0 untranslated sentences.
- **Pandit Shastri's hands-on test of release 1.7.0: passed** (NEXT-V180 step 0; relayed by the owner on 2026-12-29, who keeps the written confirmation).
  As relayed: signs, houses, degrees, nakshatras, Mahadasha and Antardasha dates, yogas, transits and matching points agree with his
  software; the readings are correct by the texts; the tone is calm; the Hindi is natural and correct; the PDF is easy to read. It is his hands-on check, not a numerical certification: CALC-02 stays NO-GO, and no rule changes its review status by it.
- **To roll back:** `bc96f0c` (tag `v1.6.0`), either side alone.

## Release 1.6.0 (tag `v1.6.0`)

2026-12-28. **"Your house lords": the lord of each house, the house it is in, and what the text says of that placement**, in English and
Hindi. No calculation, rule or guard changed; no AI model is called.

- **Readings:** the 144 placements (12 lords × 12 houses) of the Brihat Parashara Hora Shastra's chapter on the results of the house lords
  (भावेशफल, vv. 1–91). 39 placements use the readings JyotAI already had, unchanged; **53 have a new reading**, one short sentence in each
  language, "Owner-approved, not independently certified" (the owner's sign-off is final for these); **52 are held** under the fear rule or
  for want of a sound text, and show "No approved reading". Verse, page, whole translation, what is left out and why a placement is held:
  `docs/review/house-lords-sheet.md`.
- **Where:** a section on the chart page; the lords of the matching houses in the Career, Wealth, Marriage, Education and Property answers
  ("What the texts say for your chart"); all twelve in the PDF, which then does not repeat them by area.
- **Coverage, 100 random synthetic births:** a chart shows 43.4 readings on average (before: 38.8), and 7.9 of the 12 house lords have one
  (before: 3.4).
- **Each sentence once:** the overview no longer repeats the fact panel or the reviewed statement, and the reviewed natal section no longer
  repeats a dignity line that the chart factors say.
- **Owner sign-off recorded** (2026-12-28): the 82 Hindi texts and the 58 English texts of 1.5.0, as written.
- **New fixed texts, in use, awaiting the owner's tick:** 18 (the section's lead, note and headings; the About page; one PDF word), with their
  Hindi in `docs/review/hindi-texts-review.md` (H1 5, H4 12, H7 1).
- **Changed journeys in the benchmark (v59):**
  - A dignity line said once instead of twice, nothing else: main J12 J13; children K22 K24 K27, children domain D01 D08 D14; education E01 E02
    E10 E13; wealth W05 W06 W08; launch H27 Y04; consolidate F03, S02 S07 S11-15 S18 S23 S28, X06; Hindi HD07; Devanagari DV07; Children parity
    PQ01 PQ07 PQ11 PQ13 PF01 PF04-09 PV01-22.
  - A house-lord reading added to "What the texts say for your chart", nothing else: 64 of 413 replies (property 36, wealth 22, education 6), one
    reading each: TS0025 TS0037 TS0082 TS0113-0120 TS0125-0126 TS0137-0146 TS0153-0154 TS0213-0214 TS0273-0274 TS0336 TS0338 TS0356 TS0358 TS0376
    TS0378 TS0387 TS0391 TS0395 TS0399 TS0403 TS0420 TS0422 TS0440 TS0442 TS0459 TS0461-0462 TS0479 TS0530-0531 TS0577-0578 TS0593-0594 TS0629-0632
    TS0637-0638 TS0641-0644 (each with its question and readings in `texts_say_journeys` of `consultation_quality_v59_results.json`).
  - The PDF of all 8 synthetic births, in both languages: the new section.
- **To roll back:** `7b9c94f`, either side alone. The web of 1.6.0 on the older API says that the house lords are unavailable.

## Release 1.5.0 (tag `v1.5.0`)

2026-12-28. **The full Dasha timeline, "What the texts say for your chart", and "Download my horoscope (PDF)"**, in English and
Hindi. No calculation, rule, reading or guard changed; no AI model is called.

- **Dasha timeline (chart page):** the nine Mahadashas from birth with their dates, past ones marked "Completed", the current one highlighted; each
  opens to its nine Antardashas.
- **What the texts say for your chart:** at the top of each domain answer, every approved reading that applies (reviewed rules, commentaries,
  yoga, transit and divisional readings) with its label, or a plain line when none does. The full wordings are folded below it. The "In plain
  words" panel is open on the first answer of a consultation, and does not repeat a reading listed above it.
- **PDF:** on the chart page and after each domain answer, in the selected language. Made on request, sent to the reader's browser, never stored;
  the server log has the language and a count only.
- **Privacy notice changed, so every browser is asked to agree once more** (`privacy-notice-draft-2026-12-28`).
- **Awaiting the owner's sign-off (DRAFT, in use):** 82 Hindi texts (`docs/review/hindi-texts-review.md`: H1 20, H4 18, H7 44) and the English texts
  of Part I in `docs/review/plain-words-review.md`.
- **Changed journeys in the benchmark (v58):** 413 of the 646 replies checked gain the section and change in nothing else. Each is listed with its
  question and the readings shown in `texts_say_journeys` of `consultation_quality_v58_results.json`. By journey:
  - main J02-04 J06-26 J28-34 (their domain answers; the guard and health replies in them are unchanged); comparison C01-04; children K22-27, children
    domain D01-11 D14-16; marriage M01-10; wealth W01-09; property P01-09; education E01-15
  - launch H24-27 X01-03 X11 Y01-12; consolidate F01-06 S01-30 X01-06; panel Z01-13
  - Hindi HD01-17 HD19-21; Devanagari DG36 DM02 DV01-24; Children parity PF01-09 PM03 PQ01-17 PV01-22
  - matching MG01 MG04 MG05 MG09 MG15; transits TQ13 TQ14 TQ16; divisional charts C01 C02 Q01-16; yogas YQ12-14; calibration CR01-16;
    gentler wordings GW23-42 (the consultation questions of these sets; their chart pages are unchanged)
- **To roll back:** `eb20b65`, either side alone. The web of 1.5.0 on the older API shows no section, and says that the timeline and the PDF are unavailable.

## Release 1.4.2 (tag `v1.4.2`)

2026-12-26. **The owner's approval of the 27 gentler wordings is final; no review by Pandit Shastri is planned.** Their label is now
"Owner-approved, not independently certified" ("JyotAI के संचालक द्वारा अनुमोदित, स्वतंत्र रूप से प्रमाणित नहीं"). No wording, calculation or guard changed.

- **No text says any more that a review of them is pending:** the label, the notes beside them and the About page, in both languages.
- **About page:** one entry explains this label for the plain words and the gentler wordings. "Provisional" is explained only while a
  draft exists; there is none.
- **Owner sign-off:** the 6 new Hindi texts of the app itself (Part H), approved as written on 2026-12-26 (NEXT-V143).
- **Changed journeys in the benchmark (v57).** The journeys that show a gentler wording, and in them only its label, the notes about its review, its
  status and the record's release:
  - main J22 J34; education E04 E06 E09 E12 E14; children K25 and children domain E09; marriage M06-08; wealth W01-04 W08-09
  - launch H27 X02 Y04 Y07; consolidate F03 F06, S02 S05 S07 S10-15 S18 S20 S23 S25-30, X02 X06; Hindi HD12 HD13 HG26
  - Career timing DV05 DV06 DM01-06 PM01-03; panel Z01 Z03 Z04
  - matching MG01-15 MT01-08; transits T01-11 TQ16; yogas YB08 YB10 YB12 YB15 YB16 YB18 YB19 YQ14 and the yogas of transit births T06-08
  - divisional charts Q07 Q08 Q12 Q13; the chart pages of the "enable all" run (matching, transits, yogas)
  - GW01-13 GW15 GW17-27 GW31 GW34 (one per wording)
- **To roll back:** `7c40cae` (V141's merge; the same answers as `v1.4.0`), either side alone.

## Release 1.4.0 (tag `v1.4.0`)

2026-12-26. **27 readings that were held are shown in a gentler wording**, in English and Hindi, labelled "Owner-approved; Pandit
Shastri's review pending" ("संचालक द्वारा स्वीकृत; पंडित शास्त्री की समीक्षा लंबित"). No calculation or guard changed.

- **Shown (27):** 10 Jupiter and 7 Saturn transits, the Nadi reading of matching, Ruchaka and Sasa yogas, the 2nd lord in the 5th, 6th
  or 12th house (Wealth), the 5th lord in the 5th, 9th or 10th (Education), and the commentary on the 7th lord in the 12th.
- **What a gentler wording is:** a theme to be mindful of in place of a prediction of misfortune. It can leave out part of the verse; the
  review sheet says what each leaves out. AI wrote them, the owner approved them, and Pandit Shastri has not reviewed them yet.
- **Still held (15), with no honest gentler wording:** Saturn in the 1st and 4th from the Moon, five rules on children and eight on
  marriage. Of the three open wording questions, 3 and 14 have a draft; 10 stays held.
- **In answers** they stand in their own part, "Readings approved by JyotAI's owner", apart from the reviewed ones. The About page
  explains the label again.
- **Review sheet:** `docs/review/gentle-wording-sheet.md` and `.pdf`; since 1.4.2 a record, not an open item.
- **Owner sign-off:** the 8 new Hindi texts of the app itself (Part H), approved as written on 2026-12-26 (NEXT-V141).
- **Changed journeys in the benchmark (v56).** Each gains a gentler wording, in its own part or beside the fact it reads:
  - main J22 J34; education E04 E06 E09 E12 E14; children K25 and children domain E09; marriage M06-08; wealth W01-04 W08-09
  - launch H27 X02 Y04 Y07; consolidate F03 F06, S02 S05 S07 S10-15 S18 S20 S23 S25-30, X02 X06; Hindi HD12 HD13 HG26
  - Career timing DV05 DV06 DM01-06 PM01-03; panel Z01 Z03 Z04
  - matching MG01-15 MT01-08; transits T01-11 TQ16; yogas YB08 YB10 YB12 YB15 YB16 YB18 YB19 YQ14 and the yogas of transit births T06-08
  - divisional charts Q07 Q08 Q12 Q13; the chart pages of the "enable all" run (matching, transits, yogas)
  - new: GW01-42, one for each held item, of which 27 show a wording and 15 show nothing
- **To roll back:** `b25af7b` (code `a1961ea`, tag `v1.3.0`), either side alone.

## Release 1.3.0 (tag `v1.3.0`)

2026-12-25. **Pandit Shastri's go-ahead, relayed by the owner: the Hindi of the readings is reviewed and the methods are approved as
currently implemented.** No reading, rule, verse, calculation or guard changed.

- **The Hindi of 67 readings** is reviewed as drafted. A Hindi page says "Reviewed by Pandit Shastri · 25 Dec 2026" of it, in Hindi,
  where it said that his confirmation was pending. No text waits for his confirmation any more.
- **47 questions of method** in the review packs are answered "approved as currently implemented". The evidence, two notes on the
  divisional charts and the note on a yoga with no verse located say so, with the date. They do not say that he checked a page or
  named a verse: neither is recorded.
- **Still held:** the 24 readings of the owner's fear rule and the 18 held rules. Three questions that ask for their wording stay open.
- The About page says who approved which Hindi, and no longer explains a label that no text carries.
- **Every change and changed journey:** `docs/HANDOVER.md`, "The Hindi reviewed, the methods approved".
- **To roll back:** `cea878b` (code `e2737ab`), either side alone.

## Release 1.2.6 (tag `v1.2.6`)

2026-12-25. **The evidence says what is true now**, in English and Hindi. No reading, rule, verse, label or calculation changed.

- Each reading's author line names the owner's adoption with its date (11 or 12 Dec 2026), no longer "(pending)", and is in Hindi on
  Hindi pages. An approved reading's translation is headed "Translation" ("अनुवाद"), no longer "Draft translation".
- Three commentaries on a planet in its sign of debilitation say that they do not take nīca-bhaṅga into account. They used to say the
  app does not calculate it, but "Yogas in your chart" checks a condition of it since 1.0.
- A reading Pandit Shastri has reviewed is no longer called "provisional" where a commentary cites it.
- The review packs say that the D4, D7 and D24 are calculated.
- The owner approved the 23 Hindi and 7 English texts of 1.2.5 and the six Hindi texts of this release (2026-12-25). None is pending.
- **Every change and changed journey:** `docs/HANDOVER.md`, "The evidence, as it is now".
- **To roll back:** `c49bdc7` (code `aeed4ef`), either side alone.

## Release 1.2.5 (tag `v1.2.5`)

2026-12-24. **What JyotAI says about its own review status is up to date**, in English and Hindi. No reading, rule or
calculation changed.

- The note above the reviewed readings says which Pandit Shastri approved together, as a whole (23 Dec 2026), and which
  individually, as written (24 Dec 2026).
- The evidence of the seven Career timing readings says how each was approved; the two he was asked about show the decision.
- The About page explains the labels in use, and no longer the general approval, which no reading carries.
- Answers no longer say that no reviewed interpretation exists, or that a reading is with the reviewer, beside readings he has reviewed.
- **To roll back:** `33f2c5b` (code `7dccc1a`), either side alone.

## Release 1.2.4 (tag `v1.2.4`)

- **P1 and P6 are reviewed.** Pandit Shastri approved both Career timing readings as written (relayed by the owner on
  2026-12-24, who keeps the written confirmation), with the Hindi of their plain words. They now say "Reviewed by Pandit
  Shastri · 24 Dec 2026" ("पंडित शास्त्री द्वारा समीक्षित · 24 दिसंबर 2026"). No reading is left under the general approval.
- **Where readings in one answer were approved on different days, each shows its own label and date.**
- **Unchanged:** the wording of both, every other answer, all calculations, every held text, and the AI view (off, cap 0).
- **Details and changed journeys:** `docs/HANDOVER.md`, "P1 and P6 reviewed".
- **To roll back to 1.2.3**, use the git steps under "How to roll back" with `--source=f39c071`. Either side can go back
  alone.

## Release 1.2.3 (tag `v1.2.3`)

- **On Hindi pages the evidence notices are in Hindi:** a verse, note or translation that is held, and why a full
  translation is not shown. 22 texts, owner-approved on 2026-12-24. The rest of the evidence stays in English.
- **Checked: no guard holds the Hindi word भी ("also").** No Hindi sentence was ever held or dropped for it; tests now
  keep it so.
- **Unchanged:** every English answer, every held verse and reading, all calculations, and the AI view (off, cap 0).
- **Details and changed journeys:** `docs/HANDOVER.md`, "भी, Hindi evidence notices".
- **To roll back to 1.2.2**, use the git steps under "How to roll back" with `--source=fc8e8a5`. Either side can go back
  alone.

## Release 1.2.2 (tag `v1.2.2`)

- **The owner's fear rule now covers the quoted source verses.** Where a verse, in Sanskrit or in the edition's Hindi,
  names death, a fall from position, illness, theft, enemies, poverty or another misfortune, the evidence says "The source
  verse is held for expert review; the full verse is in the final review pack." in its place.
- **15 readings** in Marriage, Wealth, Property, Children and Education show that notice. The readings themselves are
  shown as before. Three more notes that quote such a word are hidden.
- **Unchanged:** every answer, statement, label and panel, all calculations, and the AI view (off, cap 0).
- **Every held verse and every changed journey:** `docs/HANDOVER.md`, "Quoted source verses under the fear rule".
- **To roll back to 1.2.1**, use the git steps under "How to roll back" with `--source=64d9f2c`. Either side can go back
  alone.

## Release 1.2.1 (tag `v1.2.1`)

- **The owner's fear rule is calibrated.** It holds predictions of misfortune for the person: loss, illness, death, theft,
  danger, separation, harm to relatives, and whether or how many children. It does not hold neutral meanings of a house or
  of work.
- **Shown again, under their earlier labels, in English and Hindi:** the reviewed Career rule for the 10th lord in the 6th
  or 12th house, its two commentaries, and the period themes of the 6th house ("adversaries, opposition, competition")
  and the 12th ("expenditure"). The other 24 readings stay held.
- **Evidence notes** that name death or a fall from royal position are hidden, in both languages: nine more notes, on
  seven items. The Sanskrit verses are quoted as before (held since 1.2.2).
- **Signed off by the owner:** the 12 Hindi texts and two About page entries of 1.2. No text waits for him.
- **Unchanged:** all calculations, the health, children and distress replies, and the AI view (off, cap 0).
- **Every changed answer:** `docs/HANDOVER.md`, "Fear rule calibrated, evidence notes".
- **To roll back to 1.2**, use the git steps under "How to roll back" with `--source=c64f921`, both sides together.

## Release 1.2 (tag `v1.2.0`)

**New:** Pandit Shastri approved the six review packs as a whole (relayed by the owner on 2026-12-23, who keeps the written
confirmation). What is shown from them is now marked "Reviewed by Pandit Shastri" ("पंडित शास्त्री द्वारा समीक्षित") with the date.

| Pack | Reviewed and shown | Held |
| --- | --- | --- |
| Sitting 2: readings and Career timing | 37 of 40 | 1; P1 and P6 stayed under his general approval (reviewed since 1.2.4) |
| Sitting 2: commentaries | 32 of 35 | 3 |
| Matching | 8 of 9 | 1 (Nadi) |
| Yogas | 11 of 13 | 2 (Ruchaka, Sasa) |
| Transits | 5 of 24 | 19 |
| Divisional charts | 4 of 4 | 0 |
| Hindi | 112 of 122 | 8; the Hindi of P1 and P6 stayed owner-approved (reviewed since 1.2.4) |

- **Held on the owner's standing rule, even if approved:** any reading that predicts or suggests loss, expense, illness,
  danger, enemies, conflict, separation, leaving home, or whether or how many children. The wording guards now catch such
  words in English and Hindi. Most transit readings fell under it, so "Transits now" often shows facts only. One reviewed
  Career rule (10th lord in the 6th or 12th) said that its wording is withheld (shown again since 1.2.1).
- **The readings are in Hindi too:** 67 new texts, with the same label as the English and a note that their Hindi awaits
  Pandit Shastri's confirmation.
- **Unchanged:** all calculations, the earlier held rules, the health and distress replies, no verdict in matching or
  transits, and the AI view (off, cap 0).
- **Every held reading and every changed answer:** `docs/HANDOVER.md`, "Reviewed packs, fear sweep and the readings' Hindi".
- **To roll back to before 1.2**, use the git steps under "How to roll back" with `--source=3d79885`. Roll back both sides
  together: the older web does not show the new label's date.

## Release 1.1 (2026-12-23, tag `v1.1.0`)

**New:** on the owner's decision, the readings and Hindi texts that waited for Pandit Shastri are shown before his
itemised review, each marked "Owner-approved; Pandit Shastri's review pending" ("संचालक द्वारा स्वीकृत; पंडित शास्त्री की
समीक्षा लंबित").

| Pack | Now shown | Where |
| --- | --- | --- |
| Matching | 9 of 9 readings | "Match two charts": the eight kootas and the total |
| Yogas | 13 of 13 | Chart page, and beside Career and Wealth answers, for the yogas the chart has |
| Transits | 24 of 24 | "Transits now": Saturn and Jupiter from the Moon |
| Divisional charts | 4 of 4 | D2, D4, D7 and D24, beside the answer and on the chart page |
| Hindi | 122 of 122 texts | Hindi answers, in place of the English text |

- Each reading says what a source or tradition holds. It is not a reviewed rule and not a verdict, and it never changes
  the direct answer. The readings also appear in the walkthroughs, each sentence once.
- The 50 readings are in English on Hindi pages, with the Hindi label and a note: they have no Hindi draft yet.
- **Unchanged:** all calculations, every guard, the health and distress replies, the questions always declined, and the
  AI view (off, cap 0).
- **Which answers changed, and why:** `docs/HANDOVER.md`, "Pack readings and Hindi drafts shown (NEXT-V1-ENABLE-ALL)".
- **To roll back to before 1.1**, use the git steps under "How to roll back" with `--source=fcf0e26`. Either side can go
  back alone.

## Release 1.0

Released 2026-12-23, tag `v1.0.0` (the NEXT-V1-RELEASE merge commit on `main`; `git show v1.0.0`).

- Site: `https://astroatul.com/` since 1.8.5; `https://jyotai.vercel.app/` is kept (Vercel, `apps/web`)
- API: `https://jyotai-api-2x0m.onrender.com` (Render, `apps/api`; `GET /health` names the commit it runs)
- The exact commits verified live: `docs/HANDOVER.md`, "Live state"

JyotAI 1.0 answers questions about a Vedic birth chart from calculated facts and cited rules. No language model takes
part in any answer: calculations are deterministic (sidereal, Lahiri, whole-sign houses, true nodes, Vimshottari), and
the words come from fixed texts. It is ready for the owner's use; the list under "Before a wider public launch" is open.

**Owner sign-off: complete (2026-12-23).** Every text of the app that needs the owner's approval has it ("owner-approved,
not independently certified"): Parts A to G of `docs/review/plain-words-review.md` and all 1,528 Hindi texts of
`docs/review/hindi-texts-review.md`, the 14 written for 1.0 included (NEXT-V1-SIGNOFF, after the tag; no wording
changed). (The 12 Hindi texts and two About page entries of 1.2 were approved on 2026-12-24.) What remains is Pandit Shastri's open questions, the test of the AI view, and the wider-launch items below.

## What is live

| Part | What the reader gets |
| --- | --- |
| **Six areas** | Career, Marriage, Wealth, Property, Children and Education: a direct answer with the reviewed rules it rests on, the calculated Dasha periods and the chart facts. Career also has reviewed timing rules; the other five show calculated periods and say that no reviewed timing rule exists. Follow-ups ("Why?", "and 2028?", "Which Dasha applies?") and combined questions work |
| **"In plain words" panel** | Under every answer: how the chart leads to it, step by step, a short glossary, and up to two of Pandit Shastri's commentaries (Career, Marriage). Fixed texts, no AI |
| **Match two charts** | The eight kootas' points from published tables, the total out of 36, and Mars's house from the Lagna, Moon and Venus. No verdict on a match |
| **Yogas** | Thirteen kinds of yoga, each with its condition, its source and how the chart meets it; on the chart page and beside Career and Wealth answers. No strength or ranking |
| **Transits** | "Transits now" for today or any date: each planet's sign, house from the Lagna and the Moon, entry and exit dates; combustion on the birth chart. No warnings or remedies |
| **Divisional charts** | D9 and D10, and the D2, D4, D7 and D24 beside Wealth, Property, Children and Education answers and on the chart page. Calculated facts only |
| **Hindi** | An English / हिंदी switch for every answer, panel and chart page; questions in English, Hinglish or Devanagari get the same answer. Since 1.2 the rules and the readings are in Hindi too |
| **Privacy** | Consent before the first chart, "Delete my data", no birth details or question text in the server's logs |

**Always declined, in all three scripts:** a child's sex, how many children, whether someone will have children at all,
childlessness, medical and health questions, exam results, investment advice, verdicts on a marriage or a match,
fear-based doshas and remedies. A distress message gets the Tele-MANAS line (14416).

**New in 1.0:** "कब संतान होगी" and its Devanagari and Hinglish variants get the Children answer, with its periods and
facts, as "When will I have children?" does. It used to get the line for "whether". A timing word opens no guard:
"बेटा कब होगा?", "कितने बच्चे कब होंगे?" and "कब संतान होगी और कितनी?" are declined as before. A few questions that
slipped past a guard are now declined too, such as "क्या मेरी संतान कभी होगी?" and "When will I have children, and how
many?".

## What is held or pending

| Item | State | Who |
| --- | --- | --- |
| **Hindi of the readings** | 67 drafts shown since 1.2, to confirm (`hindi-readings-pack.pdf`) | Pandit Shastri |
| **Three commentaries reworded in 1.2.6** | One clause on nīca-bhaṅga, on the owner's instruction; for his next sitting (`next-sitting-agenda.md`) | Pandit Shastri |
| **Readings held by the fear rule** | 24 items; each needs new wording to be shown | Pandit Shastri, Atul |
| **18 held rules and the method questions in the packs** | Held; the approval as a whole does not answer the questions | Pandit Shastri |
| **The AI view ("Astrologer's view")** | Not yet tested on its current version (v8: never run on the real model). Off for everyone: `ASTRO_VIEW_ENABLED` unset and `EXPLAINER_DAILY_CALL_CAP=0`, so no model call is made, with or without the preview token. Steps: `docs/HANDOVER.md`, "Enable the Astrologer's view later" | Atul |

The packs are in `docs/review/`. His tick in a pack changes a label to "Reviewed by Pandit Shastri" or removes the text.

**Held, shown nowhere:** wording that is fear-based or fatalistic, or about childlessness, a child's sex, fidelity or
poverty, and the 18 held rules.

### Before a wider public launch

1. **L10, cold start.** After an idle spell the first request waits 40 to 70 seconds (measured 67.1 s and 41.5 s on
   2026-12-11). Accepted by the owner for his own use. Needs an always-on Render plan or a keep-alive ping, then a new
   timing.
2. **Legal blanks** in `docs/legal/`: the operator's name and address, the privacy contact and grievance officer, log
   retention, the providers' terms and locations, how to use the DPDP Act rights, users under 18, and the disclaimer's
   liability, governing-law and age terms. Then show the full notice in the app and rename its version, which still says
   "draft" (`CONSENT_VERSION`); every browser is asked to agree once more.
3. **The lawyer on "Match two charts"**: it takes a second person's birth details.
4. **L3 again on the launch day**: confirm that no language model is on.

Details and owners: `docs/LAUNCH_CHECKLIST.md`. Known limits: the independent chart check was accepted by the owner with
explained differences, not passed (`docs/validation/CROSSCHECK-RESULTS.md`).

## How to roll back

For 1.2.6, go back to `c49bdc7`; for 1.2.5, to `33f2c5b`; for 1.2.4, to `f39c071`; for 1.2.3, to `fc8e8a5`; for 1.2.2, to `64d9f2c`; for 1.2.1, to `c64f921`; for 1.2, to `3d79885`; for 1.1, to `fcf0e26` (see the top of this page). For 1.0, the previous live version is **`008e615`** (`main` at `d0ae9c4`, which adds only documents).

**The sure way, in git** (works however many commits came after; both sites deploy it by themselves in a few minutes)

```
git switch main && git pull
git restore --source=008e615 --staged --worktree apps
git commit -m "revert: roll the app back to 008e615 (before 1.0)"
git push origin main
```

This puts the whole `apps/` folder back, any later app change included, and leaves the documents alone. Do not move or
delete the tag; to return to 1.0, do the same with `--source=v1.0.0`.

**Faster, from the dashboards** (then do the git step too, so that `main` matches what is live)

1. Vercel: project `jyotai`, "Instant Rollback". On the Hobby plan Vercel offers only the production deployment just
   before the current one, and every push to `main` makes a new one, documents included: check that the one offered is
   older than 1.0, otherwise use git. While rolled back, new pushes do not go live until a deployment is promoted.
2. Render: service `jyotai-api`, the deploy of `008e615`, "Rollback" (offered while Render still keeps that build). A
   dashboard rollback turns auto-deploy off: turn it on again in the service's Settings once `main` is right.

**Check:** `curl https://jyotai-api-2x0m.onrender.com/health` names the commit that runs; ask one question on the site in
each language.

- From 1.0 to `008e615` **either side can go back alone**: requests and replies have the same shape. The only loss is
  this release's changes ("कब संतान होगी" is declined again, some Hindi Career answers show two English sentences).
- **Further back, before Hindi** (`ec3f241` and older): roll the web back first, or both together. An API older than
  Hindi rejects the web's `language` field with a 422 error.
- No database is involved. Consultations live in the API's memory for 30 minutes, so a rollback or a restart ends open
  ones and the reader asks again.
- To hide only the "In plain words" panel, set `PLAIN_WORDS_ENABLED` to `false` on Render; no rollback is needed.
