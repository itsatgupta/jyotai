# Data inventory: birth details and questions

**Engineering inventory, 2026-11-29 (NEXT-LAUNCH-02; row 5 updated in NEXT-EXPLAIN-01; row 10 in NEXT-EXPLAIN-02; rows 10 and 10a in NEXT-EXPLAIN-03, 2026-12-02; owner preview flag in NEXT-EXPLAIN-PREVIEW, 2026-12-03). Groundwork for the owner's lawyer under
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
| 10 | Language-model provider | Nothing in production: `LLM_ENABLED` and `EXPLAINER_ENABLED` are off (checklist L3). If `LLM_ENABLED` is turned on: the deterministic answer text and evidence (chart-derived facts); never the question or the birth input (`senior_composer._packet`). If `EXPLAINER_ENABLED` is turned on ("In plain words"; since NEXT-EXPLAIN-03, packet v3): **references with their type and a fixed role**, e.g. `{period:p2}` "an Antardasha the answer names, with its dates", `{fact:lord10_in}` "where your tenth lord is placed: its sign and house", `{gloss:mahadasha}` "glossary entry"; **the text of the reviewed and provisional rules the answer shows**, each statement exactly as admitted (e.g. "With the D1 tenth-house lord in the sixth or twelfth house, this is contextual evidence for career matters …"), without the placement sentence that states the reader's own house or sign; **the text of the glossary entries the answer uses** (fixed definitions); the domain asked about, whether provisional items are allowed, which reference the "no date" paragraph must include, and the fixed instructions. A rule text can reveal which chart placements apply (a rule is shown only when its placement holds: a Career rule "tenth-house lord in the sixth or twelfth house" says the reader's 10th lord is in one of those two houses). **Not sent:** the answer's other text, dates, degrees, longitudes, the Lagna sign, signs, nakshatras, the reader's planet placements and house positions, the rules' placement sentences, the question, the birth input, held text or review-pack content. Tested over every domain, toggle off and on (`tests/test_explain_03.py`: outside the rule and glossary texts and the reference ids no digit, month, sign, nakshatra or planet name and no planet–house pairing; rule texts equal the admitted statements; no placement sentence and no other item text sent). The app renders every reference from the answer on the server; the user still sees the facts. (Until NEXT-EXPLAIN-03 the explainer sent the answer's sentences, Dasha dates and derivation steps such as the Lagna sign; that version never ran in production.) With `EXPLAINER_ENABLED` on, the API also keeps each explainer outcome (the accepted explanation text, which is chart-derived; no birth input, no question, no consultation id) in a bounded in-memory cache keyed by the answer's hash, so an identical answer is not sent to the provider twice (512 entries, lost on any restart) | No (derived facts if enabled) | No | Provider's policy; the cache until it is full or the process restarts | Gate: open item 7; owner decision. **Lawyer:** if either flag is turned on, the notice must name the provider as a recipient of chart-derived facts; "Delete my data" does not clear the explanation cache (it is not linked to a person or consultation) — confirm that is acceptable |
| 10a | Explainer provider: **Anthropic** (Claude Haiku 5.5, Messages API; NEXT-EXPLAIN-02, payload minimised in NEXT-EXPLAIN-03) | Nothing in production: `EXPLAINER_ENABLED` is off. Only when the explainer is on **and** `EXPLAINER_PROVIDER=anthropic`: the explainer payload of row 10, i.e. **references with their type and role**, **the rule texts shown in the answer** (admitted statements, which can reveal which chart placements apply) and **the glossary entries the answer uses**; no other answer text, no dates, degrees, longitudes, Lagna sign, signs, nakshatras, the reader's placements or house positions; the domain, the provisional flag and the fixed instructions. **No birth details** (date, time, place, coordinates, timezone, name) and **no question text**: tested (`test_packet_never_holds_the_question_birth_details_or_held_text`, `tests/test_explain_03.py`). Besides the rule texts, the payload reflects the answer's *shape*: how many sentences and periods it has, that a reviewed rule or a provisional item is shown, which glossary terms it uses, and for a comparison whether the "no date" paragraph must cite a comparison sentence (a reviewed timing indication applies in one of the years) rather than the timing status line. With knowledge of JyotAI's published rules this can narrow down a coarse chart feature (e.g. that one of the reviewed Career placements applies); it holds no value from which a birth date, time or place can be worked out, and many different charts send a byte-identical payload (measured for the Property question: 16 synthetic births, 12 different packets kept in the app, 1 payload sent; `test_different_charts_send_the_same_payload`). Sent over HTTPS with the key in `EXPLAINER_API_KEY` (a server secret, never logged). The reply (JSON paragraphs of references) is validated and cached as in row 10 | No | No | Anthropic's API data-retention policy [not verified: owner to confirm the plan's retention, training use and location of processing]; the in-memory cache as in row 10 | Off by default; gate: open item 7. **Lawyer (flag, NEXT-EXPLAIN-02, updated NEXT-EXPLAIN-03):** (a) the notice must name Anthropic as a recipient before the explainer is turned on (draft line: "the rule texts shown in your answer, which can reveal which chart placements apply; no birth details"); (b) whether rule texts that reveal which placements apply (chart-derived, though not birth details) need their own mention as personal data under the DPDP Act; (c) cross-border transfer (Anthropic processes outside India). The earlier flag on exact Dasha dates with the Lagna and nakshatra narrowing a birth date no longer applies: none of them is sent |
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
- **Flag (NEXT-EXPLAIN-02, updated NEXT-EXPLAIN-03):** the "In plain words" explainer can use
  Anthropic (row 10a). It is off in production; before it is turned on, the notice and the
  in-app consent text must name Anthropic, with a new consent version. Since NEXT-EXPLAIN-03
  Anthropic would receive references to parts of the answer with fixed role labels (e.g. "the
  sign of your tenth house"), the rule texts the answer shows (admitted statements, which can
  reveal which chart placements apply) and the glossary entries it uses; never birth details,
  the question, dates, the Lagna sign, the nakshatra or the reader's placements. Draft notice
  line: "the rule texts shown in your answer, which can reveal which chart placements apply; no
  birth details". Please confirm the wording, whether rule texts that reveal placements (and the
  answer's shape the payload reflects, row 10a) need a mention as personal data, and the
  cross-border transfer position. (The earlier question whether exact Dasha dates with the Lagna
  and nakshatra are personal data no longer arises for this recipient: none is sent.)
  **NEXT-EXPLAIN-PREVIEW (2026-12-03):** an owner-only preview exists. With `EXPLAINER_ENABLED`
  off, the explainer runs only for a request carrying the owner's preview token
  (`EXPLAINER_PREVIEW_TOKEN`, sent by a browser the owner opened once with `?preview=<token>`);
  only those requests send the row-10 payload to Anthropic. Every other visitor's request sends
  nothing to Anthropic. The in-app notice does not name Anthropic yet, so the preview is for the
  owner with synthetic births only; public enablement still waits for the notice change above.
  **NEXT-PLAINWORDS-01 (2026-12-03):** "In plain words" now has a deterministic form, built in
  the app from the answer with fixed texts and owner-approved paraphrases (`PLAIN_WORDS_ENABLED`,
  off; the preview token gets it): **no provider receives anything for it**, so turning it on for
  everyone needs no change to the notice. The preview token reaches Anthropic only when the
  owner's browser also asks for the live model (`?explainer=llm`); `EXPLAINER_ENABLED` no longer
  opens the live model to anyone. The 40 paraphrases were drafted offline by Anthropic's model
  from the admitted rule statements alone (no chart, no birth data, no question).
- Render, Vercel and Geoapify retention periods and their processing terms (rows 6–9).
- Whether IP addresses in provider logs (rows 6–8) need a retention statement from JyotAI.
- Grievance contact, data fiduciary identity, children's data (DPDP s.9), and consent records.
