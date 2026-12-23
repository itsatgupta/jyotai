# JyotAI 1.0 and 1.1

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

- Site: `https://jyotai.vercel.app/` (Vercel, `apps/web`)
- API: `https://jyotai-api-2x0m.onrender.com` (Render, `apps/api`; `GET /health` names the commit it runs)
- The exact commits verified live: `docs/HANDOVER.md`, "Live state"

JyotAI 1.0 answers questions about a Vedic birth chart from calculated facts and cited rules. No language model takes
part in any answer: calculations are deterministic (sidereal, Lahiri, whole-sign houses, true nodes, Vimshottari), and
the words come from fixed texts. It is ready for the owner's use; the list under "Before a wider public launch" is open.

**Owner sign-off: complete (2026-12-23).** Every text of the app that needs the owner's approval has it ("owner-approved,
not independently certified"): Parts A to G of `docs/review/plain-words-review.md` and all 1,528 Hindi texts of
`docs/review/hindi-texts-review.md`, the 14 written for 1.0 included (NEXT-V1-SIGNOFF, after the tag; no wording
changed). (Release 1.1 adds 8 Hindi texts and one About page entry that await it.) What remains is Pandit Shastri's packs, the test of the AI view, and the wider-launch items below.

## What is live

| Part | What the reader gets |
| --- | --- |
| **Six areas** | Career, Marriage, Wealth, Property, Children and Education: a direct answer with the reviewed rules it rests on, the calculated Dasha periods and the chart facts. Career also has reviewed timing rules; the other five show calculated periods and say that no reviewed timing rule exists. Follow-ups ("Why?", "and 2028?", "Which Dasha applies?") and combined questions work |
| **"In plain words" panel** | Under every answer: how the chart leads to it, step by step, a short glossary, and up to two of Pandit Shastri's commentaries (Career, Marriage). Fixed texts, no AI |
| **Match two charts** | The eight kootas' points from published tables, the total out of 36, and Mars's house from the Lagna, Moon and Venus. No verdict on a match |
| **Yogas** | Thirteen kinds of yoga, each with its condition, its source and how the chart meets it; on the chart page and beside Career and Wealth answers. No strength or ranking |
| **Transits** | "Transits now" for today or any date: each planet's sign, house from the Lagna and the Moon, entry and exit dates; combustion on the birth chart. No warnings or remedies |
| **Divisional charts** | D9 and D10, and the D2, D4, D7 and D24 beside Wealth, Property, Children and Education answers and on the chart page. Calculated facts only |
| **Hindi** | An English / हिंदी switch for every answer, panel and chart page; questions in English, Hinglish or Devanagari get the same answer. Since 1.1 the reviewed rules are in Hindi too, marked as awaiting Pandit Shastri's review; the pack readings are in English |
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
| **Matching pack** | 9 readings shown since 1.1, his itemised review pending; one question per koota table | Pandit Shastri |
| **Yoga pack** | 13 readings shown since 1.1, his itemised review pending; one question per condition | Pandit Shastri |
| **Transit pack** | 24 readings shown since 1.1, his itemised review pending; seven questions | Pandit Shastri |
| **Divisional chart pack** | 4 readings shown since 1.1, his itemised review pending; six questions on the methods | Pandit Shastri |
| **Hindi pack** | 122 Hindi texts shown since 1.1, his itemised review pending | Pandit Shastri |
| **Sitting 2 pack** | Itemised review of what is shown under his general approval (labelled so in the app), the Career timing readings P1, P3, P4 and P6 first; 18 rules stay held | Pandit Shastri |
| **The AI view ("Astrologer's view")** | Not yet tested on its current version (v8: never run on the real model). Off for everyone: `ASTRO_VIEW_ENABLED` unset and `EXPLAINER_DAILY_CALL_CAP=0`, so no model call is made, with or without the preview token. Steps: `docs/HANDOVER.md`, "Enable the Astrologer's view later" | Atul |

The packs are in `docs/review/` (`matching-`, `yoga-`, `transit-`, `varga-`, `hindi-review-pack.pdf`, `sitting-2-pack.pdf`).
His tick in a pack changes a label to "Reviewed by Pandit Shastri" or removes the text.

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

For 1.1, go back to `fcf0e26` (see the top of this page). For 1.0, the previous live version is **`008e615`** (`main` at `d0ae9c4`, which adds only documents).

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
