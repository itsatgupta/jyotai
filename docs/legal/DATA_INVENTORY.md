# Data inventory: birth details and questions

**Engineering inventory, 2026-11-29 (NEXT-LAUNCH-02; row 5 updated in NEXT-EXPLAIN-01; row 10 in NEXT-EXPLAIN-02; rows 10 and 10a in NEXT-EXPLAIN-03, 2026-12-02; owner preview flag in NEXT-EXPLAIN-PREVIEW, 2026-12-03; rows 10 and 10a and the flag in NEXT-ASTRO-VIEW-01, 2026-12-05: the Astrologer's view replaces the retired live explainer). Groundwork for the owner's lawyer under
India's Digital Personal Data Protection Act 2023; not legal advice.** It lists every place
JyotAI sends, stores, logs or caches a person's birth details (date, time, place, coordinates,
timezone, optional name) or question text. Verified from the code on this date; rows marked
"not verified" depend on a provider's own behaviour.

| # | Where | What is held | Birth details? | Question text? | How long | Control |
| --- | --- | --- | --- | --- | --- | --- |
| 1 | Browser memory (the open page, React state) | Birth details, calculated chart, answers, the questions asked | Yes | Yes | Until the tab is closed or reloaded | "Delete my data" clears it at once |
| 2 | Browser `localStorage` | `jyotai-theme`, `jyotai-show-provisional`, `jyotai-consent` (the notice version agreed to) | No | No | Until "Delete my data" or the browser's own clearing | "Delete my data" removes every `jyotai-` key |
| 3 | Browser `sessionStorage`, cookies, IndexedDB | Nothing | — | — | — | Not used |
| 4 | Network, browser → API (Render, HTTPS) | `POST` bodies of `/context/snapshot`, `/insights/dashboard`, `/consultation`, `/analyze`: birth details, as-of instant, question; `/locations/search`: the place text | Yes | Yes | In transit; processed in memory for that request only | The place search moved from a URL query to a `POST` body (NEXT-LAUNCH-02) |
| 5 | API process memory: consultation store (`ConsultationStore`) | A pseudonymised (keyed) fingerprint of the birth fields: HMAC-SHA256 under a server secret (`CONSULTATION_FINGERPRINT_KEY`, never logged; a per-process random key if unset), name and place name excluded (NEXT-EXPLAIN-01; was a plain SHA-256, which anyone could recompute by trying likely birth details). Still treat it as personal data: whoever holds the key can link it to the birth details, the as-of instant, the last answer (chart-derived facts such as placements and Dasha dates) and its routing. No question text: a combined question's part text is dropped before storing (NEXT-LAUNCH-02) | Fingerprint only; derived facts | No | 30 minutes from the last turn, at most 500 records, lost on any restart or deploy | `POST /api/v1/consultation/forget` ("Delete my data") deletes them at once |
| 6 | API logs (Render, stdout) | Uvicorn access line: client IP, method, path (query string removed), status. Application lines: domain, counts, rule ids, guard matches, timing status | No (tested) | No (tested) | Render's log retention for the plan (not verified) | `AccessLogQueryFilter`; unhandled errors logged without their message (`ContentFreeErrorMiddleware`); tests `tests/test_launch_02_privacy.py`, including a real Uvicorn server |
| 7 | Render platform request logs | Request metadata Render records itself (IP, path, status; not verified) | No (no birth detail or question is in any URL) | No | Render's retention (not verified) | Nothing personal in URLs |
| 8 | Vercel (static web app) | Requests for the page and its assets; Vercel's own request logs (IP, path; not verified) | No | No | Vercel's retention (not verified) | The browser calls the API on Render directly; no API traffic passes Vercel. No Vercel Analytics or Speed Insights installed |
| 9 | Geoapify (place search) | The place text as typed (3+ characters, after a short pause), sent from the API server with JyotAI's key | Place text only, not date, time or name | No | Geoapify's policy (not verified) | Disclosed in the consent notice and under the form |
| 10 | Language-model provider | Nothing in production for visitors: `LLM_ENABLED` and `ASTRO_VIEW_ENABLED` are off (checklist L3); the owner's preview token (synthetic births only) gets the Astrologer's view (row 10a). If `LLM_ENABLED` is turned on: the deterministic answer text and evidence (chart-derived facts); never the question or the birth input (`senior_composer._packet`). The retired live "In plain words" explainer (NEXT-EXPLAIN-01 to -PREVIEW-02; its references-and-roles payload, NEXT-EXPLAIN-03) was removed from the code in NEXT-ASTRO-VIEW-01; `EXPLAINER_ENABLED` opens nothing. The deterministic panel (`PLAIN_WORDS_ENABLED`) sends nothing to any provider | No (derived facts if enabled) | No | Provider's policy | Gate: open item 7; owner decision. **Lawyer:** if `LLM_ENABLED` is turned on, the notice must name the provider |
| 10a | Astrologer's view provider: **Anthropic** (Claude Sonnet 5.5 as writer and as judge, Messages API; NEXT-ASTRO-VIEW-01) | Nothing for visitors while `ASTRO_VIEW_ENABLED` is off (default; production off). With it on, for every request that gets the panel; with it off, only for the owner's preview token. Sent: **chart-derived answer text**: the deterministic panel as the reader sees it (the Lagna sign, house signs, house lords and their placements by sign and house, the kārakas' placements, the Moon's nakshatra and its lord, the first Mahadasha, the Mahadasha and Antardasha running on the answer's date and the periods the answer names, **each with its dates**, the answer's date, the timing note), the statements of the reviewed (and, toggle on, provisional) rules the answer shows with their owner-approved paraphrases, fact, period and name references with the text each renders, each period lord's houses and placement, the area asked about, whether provisional items are included, and the fixed instructions with the owner-approved glossary; the judge call also receives the draft view's sentences. **No birth details** (date, time, place, coordinates, timezone, name), **no question text**, no held text, no review-pack content, no provisional justifications: tested over the six domains, toggle off and on (`tests/test_astro_view_01.py`). Sent over HTTPS with the key in `EXPLAINER_API_KEY` (a server secret, never logged). The API keeps each view outcome (the accepted view, chart-derived text; no birth input, question or consultation id) in a bounded in-memory cache keyed by the input's hash (512 entries, lost on any restart) | No | No | Anthropic's API data-retention policy [not verified: owner to confirm the plan's retention, training use and location of processing]; the cache until full or restart | Off for visitors; gate in `docs/review/astro-view-gate-results.json`. **Lawyer (flag, NEXT-ASTRO-VIEW-01):** (a) the notice must name Anthropic as a recipient of chart-derived answer text before the view is turned on for everyone (draft line in `PRIVACY_NOTICE.md`), with a new consent version; (b) **exact Dasha dates together with the Lagna and the Moon's nakshatra can narrow down a birth date and time** (the period boundaries follow from the birth moment): personal data under the DPDP Act? NEXT-EXPLAIN-03 had removed them from the old explainer's payload; the owner's brief sends the panel as the reader sees it. Engineering option if wanted: send period references without their dates (the app renders the dates anyway); (c) cross-border transfer (Anthropic processes outside India); (d) "Delete my data" does not clear the view cache (not linked to a person or consultation) — confirm that is acceptable |
| 11 | Analytics, telemetry, advertising | Nothing | — | — | — | None installed |
| 12 | Error responses | A 422 response repeats an invalid field back to the sender's own browser; it is not logged | Sender only | Sender only | Not stored | — |
| 13 | Browser console | `API validation failed` / `API request failed` with route, status and field names only | No | No | Browser session | `lib/api.ts`, tested |
| 14 | Repository and tests | Synthetic births only; reference charts for the cross-check harness must be marked synthetic (the harness rejects others) | Synthetic only | Synthetic only | Git history | `AGENTS.md`; `validation/crosscheck.py` |

## What "Delete my data" does

1. In the browser: clears the birth details, chart, answers and questions from memory, removes
   every `jyotai-` key from `localStorage` and `sessionStorage`, and resets the theme and the
   provisional toggle to their defaults. The consent notice is shown again.
2. On the server: sends every consultation id this page was issued to
   `POST /api/v1/consultation/forget`, which deletes those records at once. A consultation that
   answers after the page moved on (a new profile, a new consultation or a deletion) is deleted
   as soon as it arrives.
3. If the server cannot be reached, the browser is still cleared and the page says the server's
   records hold no question text and are deleted on their own within 30 minutes.

It cannot delete what third parties keep under their own policies (rows 6–9: provider request
logs and Geoapify). None of those holds birth date, time, name or question text.

## Open points for the lawyer

- **Flag (NEXT-EXPLAIN-01):** the consultation store's birth-field fingerprint is now keyed
  (HMAC-SHA256 under a server secret) instead of a plain hash, and the notice and the in-app
  consent text now say "a pseudonymised (keyed) fingerprint of your birth details" (was "a
  one-way fingerprint"). Please confirm the wording, whether a pseudonymised fingerprint is
  still personal data that needs its own mention under the DPDP Act, and whether the change
  needs every browser to agree again (owner decision, NEXT-EXPLAIN-01: yes, once; the
  consent version is now `privacy-notice-draft-2026-11-29b`). Chart-derived facts in the same row (row 5): own mention?
- **Flag (NEXT-ASTRO-VIEW-01, 2026-12-05; replaces the NEXT-EXPLAIN-02/03 explainer flag):** the
  "Astrologer's view" (row 10a) sends Anthropic chart-derived answer text: the panel as the reader
  sees it (Lagna, house signs and lords and their placements, the Moon's nakshatra, Dasha periods
  **with their dates**), the rule texts the answer shows and their owner-approved paraphrases;
  never birth details or the question. It is off for visitors (`ASTRO_VIEW_ENABLED`); the
  owner's preview token gets it (synthetic births only, the in-app notice does not name
  Anthropic). Before it is turned on for everyone: the notice and the in-app consent text must
  name Anthropic (draft line in `PRIVACY_NOTICE.md`) with a new consent version. Please confirm:
  the wording; whether chart-derived text that includes exact Dasha dates with the Lagna and the
  Moon's nakshatra (which can narrow down a birth date and time) is personal data needing its own
  mention under the DPDP Act, or should be minimised (engineering can send periods without their
  dates); the cross-border transfer position; and the in-memory view cache that "Delete my data"
  does not clear. History: the live explainer (NEXT-EXPLAIN-01 to -PREVIEW-02) sent references
  with role labels, rule texts and glossary entries only; it was retired from the code. The
  deterministic panel (`PLAIN_WORDS_ENABLED`, on in production since at least 2026-12-05) sends
  nothing to any provider; the 40 paraphrases were drafted offline by Anthropic's model from the
  admitted rule statements alone (no chart, no birth data, no question).
- Render, Vercel and Geoapify retention periods and their processing terms (rows 6–9).
- Whether IP addresses in provider logs (rows 6–8) need a retention statement from JyotAI.
- Grievance contact, data fiduciary identity, children's data (DPDP s.9), and consent records.
