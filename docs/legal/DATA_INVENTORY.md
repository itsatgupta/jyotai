# Data inventory: birth details and questions

**Engineering inventory, 2026-11-29 (NEXT-LAUNCH-02; row 5 updated in NEXT-EXPLAIN-01; row 10 in NEXT-EXPLAIN-02). Groundwork for the owner's lawyer under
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
| 10 | Language-model provider | Nothing in production: `LLM_ENABLED` and `EXPLAINER_ENABLED` are off (checklist L3). If `LLM_ENABLED` is turned on: the deterministic answer text and evidence (chart-derived facts); never the question or the birth input (`senior_composer._packet`). If `EXPLAINER_ENABLED` is turned on (NEXT-EXPLAIN-01, "In plain words"): the finished answer's sentences, evidence, limits, calculated derivation steps (Lagna sign, house signs and lords, the domain lords' and kārakas' signs and houses, the Moon's nakshatra at birth) and the glossary; never the question, the birth input, held text or review-pack content (`plain_words_input.build_plain_words_packet`, tested). With `EXPLAINER_ENABLED` on, the API also keeps each explainer outcome (the accepted explanation text, which is chart-derived; no birth input, no question, no consultation id) in a bounded in-memory cache keyed by the answer's hash, so an identical answer is not sent to the provider twice (512 entries, lost on any restart) | No (derived facts if enabled) | No | Provider's policy; the cache until it is full or the process restarts | Gate: open item 7; owner decision. **Lawyer:** if either flag is turned on, the notice must name the provider as a recipient of chart-derived facts; "Delete my data" does not clear the explanation cache (it is not linked to a person or consultation) — confirm that is acceptable |
| 10a | Explainer provider: **Anthropic** (Claude Haiku 5.5, Messages API; NEXT-EXPLAIN-02) | Nothing in production: `EXPLAINER_ENABLED` is off. Only when the explainer is on **and** `EXPLAINER_PROVIDER=anthropic`: the same explainer packet as row 10, i.e. **chart-derived answer text** (the answer's sentences and Dasha periods with their dates, reviewed rule text, limits, calculated derivation steps such as the Lagna sign, house signs and lords, the Moon's nakshatra at birth) and the glossary, with the fixed instructions. **No birth details** (date, time, place, coordinates, timezone, name) and **no question text**: tested (`test_packet_never_holds_the_question_birth_details_or_held_text`). Sent over HTTPS with the key in `EXPLAINER_API_KEY` (a server secret, never logged). The reply (JSON paragraphs of references) is validated and cached as in row 10 | No | No | Anthropic's API data-retention policy [not verified: owner to confirm the plan's retention, training use and location of processing]; the in-memory cache as in row 10 | Off by default; gate: open item 7. **Lawyer (flag, NEXT-EXPLAIN-02):** (a) the notice must name Anthropic as a recipient of chart-derived answer text before the explainer is turned on; (b) chart-derived facts are not birth details, but exact Dasha dates together with the Lagna and the Moon's nakshatra can narrow down a birth date (to a range of years) and a birth-time window (about two hours): decide whether they count as personal data under the DPDP Act; (c) cross-border transfer (Anthropic processes outside India) |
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
- **Flag (NEXT-EXPLAIN-02):** the "In plain words" explainer can use Anthropic (row 10a). It is
  off in production; before it is turned on, the notice and the in-app consent text must name
  Anthropic ("chart-derived answer text, no birth details or question text, sent to Anthropic
  only when the explainer is on"), with a new consent version. Please confirm the wording,
  whether chart-derived facts (exact Dasha dates, Lagna, nakshatra) are personal data, and the
  cross-border transfer position.
- Render, Vercel and Geoapify retention periods and their processing terms (rows 6–9).
- Whether IP addresses in provider logs (rows 6–8) need a retention statement from JyotAI.
- Grievance contact, data fiduciary identity, children's data (DPDP s.9), and consent records.
