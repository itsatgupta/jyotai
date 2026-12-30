# Data inventory: birth details and questions

**Engineering inventory, 2026-11-29 (NEXT-LAUNCH-02; row 5 updated in NEXT-EXPLAIN-01; row 10 in NEXT-EXPLAIN-02; rows 10 and 10a in NEXT-EXPLAIN-03, 2026-12-02; owner preview flag in NEXT-EXPLAIN-PREVIEW, 2026-12-03; rows 10 and 10a and the flag in NEXT-ASTRO-VIEW-01, 2026-12-05; row 10a flag (b) extended in NEXT-COMMENTARY-01, 2026-12-06: the reviewed commentaries: the Astrologer's view replaces the retired live explainer; row 10a, rows 1 and 4, the flag and "Delete my data" again the same day, owner decision of 2026-12-05: no chart value is sent, and the view loads after the answer; rows 1, 4, 6 and 9, "Delete my data" and the flag in NEXT-MATCHING-01, 2026-12-13: a second person's birth details for "Match two charts"; rows 4, 6 and 12a, "Delete my data" and the flag in NEXT-V150, 2026-12-28: "Download my horoscope (PDF)"; row 12b and the flag in NEXT-V170, 2026-12-28: the links to WhatsApp and email, and the keep-alive). Groundwork for the owner's lawyer under
India's Digital Personal Data Protection Act 2023; not legal advice.** It lists every place
AstroAtul sends, stores, logs or caches a person's birth details (date, time, place, coordinates,
timezone, optional name) or question text. Verified from the code on this date; rows marked
"not verified" depend on a provider's own behaviour.

| # | Where | What is held | Birth details? | Question text? | How long | Control |
| --- | --- | --- | --- | --- | --- | --- |
| 1 | Browser memory (the open page, React state) | Birth details, calculated chart, answers, the questions asked; the Astrologer's views fetched for them (owner preview, or `ASTRO_VIEW_ENABLED`). **NEXT-MATCHING-01:** while the "Match two charts" view is open, the second person's date, time, place (coordinates, timezone) and optional name, the match and the questions asked beside it | Yes | Yes | Until the tab is closed or reloaded; the second person's details and the match also when the match view is left | "Delete my data" clears it at once (the fetched views and the match too) |
| 2 | Browser `localStorage` | `jyotai-theme`, `jyotai-show-provisional`, `jyotai-consent` (the notice version agreed to) | No | No | Until "Delete my data" or the browser's own clearing | "Delete my data" removes every `jyotai-` key |
| 3 | Browser `sessionStorage`, cookies, IndexedDB | Nothing | — | — | — | Not used |
| 4 | Network, browser → API (Render, HTTPS) | `POST` bodies of `/context/snapshot`, `/insights/dashboard`, `/consultation`, `/analyze`: birth details, as-of instant, question; `/matching` (NEXT-MATCHING-01): both people's birth details (and their optional names), the side of the tables each is read on, and an optional question; nothing is stored: the match is calculated and returned; `/dasha/timeline` (NEXT-V150): birth details and as-of instant, only periods returned; `/in-short` (NEXT-V180): the same, only the summaries of the chart and the periods returned; `/horoscope/pdf` (NEXT-V150): birth details with the optional name and place name, as-of instant and language, and the PDF returned to the same browser (`Cache-Control: no-store`); `/locations/search`: the place text; `/astro-view`: an answer's single-use view ticket (random, no personal data) | Yes | Yes | In transit; processed in memory for that request only | The place search moved from a URL query to a `POST` body (NEXT-LAUNCH-02); the view ticket travels in the body (NEXT-ASTRO-VIEW-01) |
| 5 | API process memory: consultation store (`ConsultationStore`) | A pseudonymised (keyed) fingerprint of the birth fields: HMAC-SHA256 under a server secret (`CONSULTATION_FINGERPRINT_KEY`, never logged; a per-process random key if unset), name and place name excluded (NEXT-EXPLAIN-01; was a plain SHA-256, which anyone could recompute by trying likely birth details). Still treat it as personal data: whoever holds the key can link it to the birth details, the as-of instant, the last answer (chart-derived facts such as placements and Dasha dates) and its routing. No question text: a combined question's part text is dropped before storing (NEXT-LAUNCH-02) | Fingerprint only; derived facts | No | 30 minutes from the last turn, at most 500 records, lost on any restart or deploy | `POST /api/v1/consultation/forget` ("Delete my data") deletes them at once |
| 6 | API logs (Render, stdout) | Uvicorn access line: client IP, method, path (query string removed), status. Application lines: domain, counts, rule ids, guard matches, timing status; for a match only `matching_answered kootas=8 question=<kind> panel=<bool>` (no birth detail, name or question: tested, `tests/test_matching_01.py`); for a PDF only `horoscope_made language=<en or hi> readings=<count>` (NEXT-V150: no birth detail, name or date; the PDF library's own log of letters its fonts lack is silenced, since it could repeat a letter of a name; tested, `tests/test_v150_horoscope_pdf.py`) | No (tested) | No (tested) | Render's log retention for the plan (not verified) | `AccessLogQueryFilter`; unhandled errors logged without their message (`ContentFreeErrorMiddleware`); tests `tests/test_launch_02_privacy.py`, including a real Uvicorn server |
| 7 | Render platform request logs | Request metadata Render records itself (IP, path, status; not verified) | No (no birth detail or question is in any URL) | No | Render's retention (not verified) | Nothing personal in URLs |
| 8 | Vercel (static web app) | Requests for the page and its assets; Vercel's own request logs (IP, path; not verified) | No | No | Vercel's retention (not verified) | The browser calls the API on Render directly; no API traffic passes Vercel. No Vercel Analytics or Speed Insights installed |
| 9 | Geoapify (place search) | The place text as typed (3+ characters, after a short pause), sent from the API server with AstroAtul's key; for a match, the second person's place text too | Place text only, not date, time or name | No | Geoapify's policy (not verified) | Disclosed in the consent notice and under the form |
| 10 | Language-model provider | Nothing in production for visitors: `LLM_ENABLED` and `ASTRO_VIEW_ENABLED` are off (checklist L3); the owner's preview token (synthetic births only) gets the Astrologer's view (row 10a). If `LLM_ENABLED` is turned on: the deterministic answer text and evidence (chart-derived facts); never the question or the birth input (`senior_composer._packet`). The retired live "In plain words" explainer (NEXT-EXPLAIN-01 to -PREVIEW-02; its references-and-roles payload, NEXT-EXPLAIN-03) was removed from the code in NEXT-ASTRO-VIEW-01; `EXPLAINER_ENABLED` opens nothing. The deterministic panel (`PLAIN_WORDS_ENABLED`) sends nothing to any provider | No (derived facts if enabled) | No | Provider's policy | Gate: open item 7; owner decision. **Lawyer:** if `LLM_ENABLED` is turned on, the notice must name the provider |
| 10a | Astrologer's view provider: **Anthropic** (Claude Sonnet 5.5 as writer and as judge, Messages API; NEXT-ASTRO-VIEW-01) | Nothing for visitors while `ASTRO_VIEW_ENABLED` is off (default; production off). With it on, for every request that gets the panel; with it off, only for the owner's preview token. **No chart value is sent (owner decision, 2026-12-05):** the writer and the judge get the deterministic panel in its **reference form**: its fixed texts with every value from the chart (the Lagna sign, house signs, house lords and where they are placed, the kārakas' placements, the birth nakshatra and its lord, the first Mahadasha, the answer's date and every Dasha period with its dates) replaced by an id such as `{fact:lagna_sign}`, each with a fixed role that holds no value ("the sign of your Lagna (the rising sign)"); every sentence about a lord or a kāraka in one fixed shape, so its form says nothing about the chart. Also sent: the statements of the reviewed (and, toggle on, provisional) rules the answer shows with their owner-approved paraphrases (fixed texts; see the flag), names that hold no chart value ("the 10th house", "the 10th lord", planet names), the houses the app reads for the area ("AstroAtul reads career from your 10th house and its lord"), the area asked about, whether provisional items are included, and the fixed instructions with the owner-approved glossary; the judge also receives the draft in the same reference form, and a rewrite request the writer's own draft. The app fills in the values only after the checks and the judge, for display. **No birth details** (date, time, place, coordinates, timezone, name), **no question text**, no chart value, no held text, no review-pack content, no provisional justifications: tested over three synthetic births, the six domains, toggle off and on, every first draft, rewrite and judge request (`tests/test_astro_view_01.py::test_no_chart_value_reaches_a_model`), and checked again before every call (a request holding a chart value is not sent: `payload_holds_a_chart_value`) and in the gate (`requests_with_a_chart_value`, must be 0). Sent over HTTPS with the key in `EXPLAINER_API_KEY` (a server secret, never logged). The API keeps: (i) each accepted draft **in reference form** (no chart value, no birth input, question or consultation id) in a bounded in-memory cache keyed by the hash of what the models read (512 entries, lost on any restart), rendered with each answer's own values; (ii) each answer's pending view (rendered, so chart-derived) under a single-use random ticket until the page fetches it, at most 10 minutes, 2,048 tickets, lost on any restart | No | No | Anthropic's API data-retention policy [not verified: owner to confirm the plan's retention, training use and location of processing]; the cache until full or restart; a ticket until fetched or 10 minutes | Off for visitors; gate in `docs/review/astro-view-gate-results.json`. **Lawyer (flag, NEXT-ASTRO-VIEW-01, narrowed 2026-12-05):** (a) the notice must name Anthropic before the view is turned on for everyone (draft line in `PRIVACY_NOTICE.md`), with a new consent version; (b) **the rule texts and paraphrases the answer shows can reveal which placement or period applies** (for example a rule about "the tenth-house lord in the seventh house", or a timing rule about "a Moon Mahadasha and Venus Antardasha"), and which texts are sent depends on the chart; no sign, nakshatra, date or other chart value is sent: personal data under the DPDP Act? (c) cross-border transfer (Anthropic processes outside India). Dropped since the owner's decision of 2026-12-05: exact Dasha dates with the Lagna and nakshatra (no longer sent) and the view cache that "Delete my data" did not clear (it now holds no chart value; the per-answer view is single-use and kept at most 10 minutes). **NEXT-COMMENTARY-01 (2026-12-06; nothing sent yet):** once the expert reviewer approves astrologer's commentaries, the view also sends the full text of up to three reviewed commentaries whose situation holds for the chart (fixed texts written in advance, no chart value), so, like the rule texts in (b), **which commentaries are sent can reveal a placement, a sign dignity (own, exaltation or debilitation sign), a kendra or trikona placement, vargottama, or that the running Mahadasha or Antardasha belongs to the 10th or 7th lord or to Venus**; same question for the lawyer as (b). Until the reviewer approves one, no commentary is sent (every record is DRAFT) |
| 11 | Analytics, telemetry, advertising | Nothing but row 11a | — | — | — | None installed |
| 11a | Visit count in the footer (NEXT-VISITS): **Abacus** (`abacus.jasoncameron.dev`, a free public counting service) | One public number, `astroatul.com/visits`. Each time the page is opened the browser sends an empty `POST /api/v1/visits` to the API, which asks Abacus to add one; no address, browser, page or language is passed on. The access line of row 6 records the request like any other | No | No | The number: as long as Abacus keeps it | No account or key; only the deployed server counts; tested, `tests/test_visits.py` |
| 12 | Error responses | A 422 response repeats an invalid field back to the sender's own browser; it is not logged | Sender only | Sender only | Not stored | — |
| 12a | "Download my horoscope (PDF)" (NEXT-V150) | Made in the API's memory when the reader presses the button (no language model, no provider, no temporary file), sent in the reply and discarded. The file holds the birth details as entered (name and place name included), the charts, the Dasha periods, transits and the approved readings; its metadata names no one | Yes (the file) | No | On the server: that request only. On the reader's device: until they delete the file | Never stored or cached by AstroAtul; the file name holds no personal detail (`jyotai-horoscope.pdf`); "Delete my data" cannot reach a saved file, and the notice says so |
| 12b | "Personal consultation" and "Send feedback" (NEXT-V170) | Nothing in AstroAtul: plain links (`https://wa.me/…`, `mailto:…`) that open the reader's own WhatsApp or email app. The pre-filled text names the app; the feedback one adds the app version, a fixed page name and the language. Each link is shown only when its contact is set (`CONSULT_WHATSAPP`, `CONSULT_EMAIL`, `OWNER_FEEDBACK_EMAIL`; the values are public, in the page itself) | No (tested: `apps/web/src/components/SiteLinks.test.tsx`) | No | Not stored by AstroAtul. A message the reader sends stays with WhatsApp or the email providers, and with the owner | The reader edits and sends it, or not. "Delete my data" cannot reach a sent message |
| 12c | Keep-alive (NEXT-V170) | A GitHub Actions job requests the API's `/health` about every 10 minutes; no secret, no user, no birth data | No | No | GitHub's log of the run (a status and a commit id) | `.github/workflows/keep-alive.yml` |
| 13 | Browser console | `API validation failed` / `API request failed` with route, status and field names only | No | No | Browser session | `lib/api.ts`, tested |
| 14 | Repository and tests | Synthetic births only; reference charts for the cross-check harness must be marked synthetic (the harness rejects others) | Synthetic only | Synthetic only | Git history | `AGENTS.md`; `validation/crosscheck.py` |

## What "Delete my data" does

1. In the browser: clears the birth details, chart, answers and questions (and any Astrologer's
   view fetched for them, and, NEXT-MATCHING-01, the second person's details and the match) from memory, removes
   every `jyotai-` key from `localStorage` and `sessionStorage`, and resets the theme and the
   provisional toggle to their defaults. The consent notice is shown again.
2. On the server: sends every consultation id this page was issued to
   `POST /api/v1/consultation/forget`, which deletes those records at once. A consultation that
   answers after the page moved on (a new profile, a new consultation or a deletion) is deleted
   as soon as it arrives.
3. If the server cannot be reached, the browser is still cleared and the page says the server's
   records hold no question text and are deleted on their own within 30 minutes.

It cannot delete a horoscope PDF the reader has saved (row 12a), nor what third parties keep under their own policies (rows 6–9: provider request
logs and Geoapify). None of those holds birth date, time, name or question text.

## Open points for the lawyer

- **Flag (NEXT-VISITS, 2026-12-30): the visit count (row 11a).** The notice said "no analytics"; it now says that one total
  is counted with nothing about the visitor, and the version is new (`privacy-notice-draft-2026-12-30`: every browser agrees
  once more). The page is counted when it opens, before the reader agrees to the notice. Please confirm the wording and that order.

- **Flag (NEXT-V170, 2026-12-28): links to WhatsApp and email.** "Personal consultation" and "Send feedback" open the
  reader's own WhatsApp or email app with a short pre-filled message (no birth detail, name or question). AstroAtul sends
  and stores nothing; pressing the WhatsApp link does open WhatsApp's site with that fixed message in the address. A
  reader who sends a message gives the owner their phone number or email address and whatever they write, possibly
  birth details for a consultation. The notice and the in-app form say so, with a new version
  (`privacy-notice-draft-2026-12-28b`: every browser agrees once more). Please confirm the wording, how long the owner
  may keep such messages, and whether consultations arranged this way need a notice of their own.

- **Flag (NEXT-V150, 2026-12-28): "Download my horoscope (PDF)".** On request, the API makes a PDF of the reader's own
  chart in memory and sends it to the reader's own browser only; no copy, cache or log of its content is kept, and no
  provider receives anything. The saved file holds the reader's birth details and stays on their device. The notice and
  the in-app form say so, and the notice version is new (`privacy-notice-draft-2026-12-28`: every browser agrees once
  more). Please confirm the wording, and whether the PDF itself should carry anything more than its disclaimer.

- **Flag (NEXT-MATCHING-01, 2026-12-13): a second person's birth details.** "Match two charts" lets the reader enter
  another person's date, time and place of birth (and a name, optional). They are handled exactly as the reader's own:
  kept only in the open view of the browser tab (cleared when the view is left, the tab is closed or reloaded, or with
  "Delete my data"), sent once per match to the API over HTTPS, calculated and returned, **never stored on the server,
  not even in memory, and never logged**; the place text goes to Geoapify for the coordinates; no language model or
  other provider receives anything. The consent notice says so, and the notice version is new
  (`privacy-notice-draft-2026-12-13`: every browser agrees once more); before each match the reader ticks "I have this
  person's permission to enter their birth details …". Please confirm: whether the reader's tick is enough under the
  DPDP Act for the second person's data (the second person sees no notice), or whether more is needed (a notice the
  reader passes on, a different basis); whether the wording of the notice and of the tick is right; and whether the
  match itself (Ashtakoot points, Mars's house from the Lagna, Moon and Venus; no verdict, no advice) raises any other
  point (for example the bride's-side and groom's-side wording of the traditional tables).

- **Flag (NEXT-EXPLAIN-01):** the consultation store's birth-field fingerprint is now keyed
  (HMAC-SHA256 under a server secret) instead of a plain hash, and the notice and the in-app
  consent text now say "a pseudonymised (keyed) fingerprint of your birth details" (was "a
  one-way fingerprint"). Please confirm the wording, whether a pseudonymised fingerprint is
  still personal data that needs its own mention under the DPDP Act, and whether the change
  needs every browser to agree again (owner decision, NEXT-EXPLAIN-01: yes, once; the
  consent version is now `privacy-notice-draft-2026-11-29b`). Chart-derived facts in the same row (row 5): own mention?
- **Flag (NEXT-ASTRO-VIEW-01, 2026-12-05; replaces the NEXT-EXPLAIN-02/03 explainer flag;
  narrowed the same day by the owner's decision that no chart value is sent):** the
  "Astrologer's view" (row 10a) sends Anthropic the deterministic panel in reference form (fixed
  texts, every chart value replaced by an id with a role that holds no value: no Lagna sign, no
  house sign, lord or placement, no nakshatra, no Dasha period or date), the rule texts the answer
  shows and their owner-approved paraphrases, and fixed names ("the 10th house"); never birth
  details, the question or a chart value; the app fills in the values after the checks. It is
  off for visitors (`ASTRO_VIEW_ENABLED`); the owner's preview token gets it (synthetic births
  only; the in-app notice does not name Anthropic). Before it is turned on for everyone: the
  notice and the in-app consent text must name Anthropic (draft line in `PRIVACY_NOTICE.md`) with
  a new consent version. Please confirm: the wording; whether **the choice of rule texts**, which
  depends on the chart and can show which placement or period applies (a rule about "the
  tenth-house lord in the seventh house"), is personal data needing its own mention under the DPDP
  Act; and the cross-border transfer position. No longer open: exact Dasha dates with the Lagna
  and nakshatra (not sent since 2026-12-05) and the view cache "Delete my data" did not clear (it
  now holds drafts without chart values; each answer's rendered view waits under a single-use
  ticket for at most 10 minutes and the page's copy is cleared by "Delete my data"). History: the
  live explainer (NEXT-EXPLAIN-01 to -PREVIEW-02) sent references with role labels, rule texts and
  glossary entries only; it was retired from the code. The deterministic panel
  (`PLAIN_WORDS_ENABLED`, on in production since at least 2026-12-05) sends nothing to any
  provider; the 40 paraphrases were drafted offline by Anthropic's model from the admitted rule
  statements alone (no chart, no birth data, no question).
- Render, Vercel and Geoapify retention periods and their processing terms (rows 6–9).
- Whether IP addresses in provider logs (rows 6–8) need a retention statement from AstroAtul.
- Grievance contact, data fiduciary identity, children's data (DPDP s.9), and consent records.
