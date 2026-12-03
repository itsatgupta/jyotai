# NEXT-PLAINWORDS-02: "In plain words" panel with the preview token

The opened deterministic panel (no language model; every panel `model_id` `none`), reached with the
owner's preview token while `PLAIN_WORDS_ENABLED` is off, after the owner approved all 40
paraphrases (corpus `jyotish.plain-words.paraphrases@v3`, 2026-12-03, "owner-approved, not
independently certified"). One answer per domain, 390 x 844 and 1440 x 900, light and dark
(`<domain>-<width>-<theme>.png`, device scale 2).

Taken 2026-12-03 on a local build of branch `next-plainwords-02` (local API with a throwaway local
token, flags off, no provider key) with
`PREVIEW_TOKEN=… node apps/web/scripts/visual/plain-words-screenshots.mjs <outDir>`. The script
checks that the token left the address bar, the "Preview: In plain words" badge shows, the panel
shows an owner-approved paraphrase and the page is no wider than the viewport (24 of 24, no
problem), then hides the badge and the sticky composer, both fixed, so neither covers panel text.
The provisional toggle is on.

Synthetic births only: 12:00 UTC, latitude 0, longitude 0; answer date 3 Dec 2026.

| Domain | Birth date | Question | Paraphrases shown (review sheet number) |
| --- | --- | --- | --- |
| Career | 1955-11-25 | How is my career in 2027? | A4, 10th lord in the 9th (round 2) |
| Marriage | 1957-09-11 | When will I get married? | A39, 7th lord in the 12th (provisional) |
| Wealth | 1956-07-28 | What does my chart say about wealth? | A7; A31, 2nd lord in the 5th (round 2, provisional); A40 (provisional) |
| Property | 1956-07-28 | What does my chart say about property? | A34, 4th lord in the 2nd (provisional) |
| Children | 1955-05-04 | When will I have children? | A13, 5th lord in the 11th (round 2, engineering's last sentence) |
| Education | 1957-09-11 | What does my chart say about my education? | A10; A9 |

The live check after the deploy is in `docs/HANDOVER.md`.
