# AI Astrologer API

Backend foundation for the AI Astrologer application.

## Local development

From this directory:

```bash
uv sync --extra dev
uv run pytest
uv run ruff check .
uv run mypy src
uv run uvicorn astrologer.main:app --reload
```

The service exposes `GET /health` for a lightweight availability check. It returns
`{"status": "ok", "commit": <sha>}`, where `commit` is Render's `RENDER_GIT_COMMIT`
(set at build time and runtime) or `"unknown"` when that variable is absent.

## Internal D9/D10 structural facts

`VargaStructuralFactsEngine` in `astrologer.astrology.varga_derived_facts` projects
completed deterministic D9 or D10 charts into scope-specific house signs, planet
signs, planet placement houses, and same-sign equality facts. Call `calculate(chart,
ChartScope.D9_NAVAMSA)` or `calculate(chart, ChartScope.D10_DASAMSA)` with the matching
Varga chart. Each scope has its own `jyotish-d9-derived-facts-v1` or
`jyotish-d10-derived-facts-v1` methodology and exact `jyotish.d9.structural@v1` or
`jyotish.d10.structural@v1` fact contract. The ordered bundle records the input Varga
methodology, D1 source methodology, inherited ephemeris provenance, and fact count.
Varga longitudes are divisional coordinates, not new astronomical positions. These
facts are internal only; no active release, evidence path, or answer path consumes them.

The application configures the `astrologer` logger at `INFO`. Its diagnostics are
written to stderr when Uvicorn's default logging configuration leaves the root
logger without a handler. Diagnostics deliberately exclude birth data, question
text, chart data, and credentials.

It also exposes stateless deterministic calculation routes:

- `POST /api/v1/charts/calculate` for D1/D2/D9/D10.
- `POST /api/v1/context/snapshot` with `{ "birth_input": {...}, "as_of":
  "<timezone-aware datetime>" }` for D1, D9, D10, active Dasha, a transit
  snapshot, and D1 derived facts. It performs no interpretation or rule
  evaluation.

- `POST /api/v1/analyze` with `{ "birth_input": {...}, "as_of":
  "<timezone-aware datetime>", "question": "..." }` returns the deterministic context,
  language-only routing result, complete governed evidence package, and separate exact-domain
  selection results for routable atomic intents, plus a deterministic detailed answer.

- `POST /api/v1/consultation` also returns short-lived, profile-bound conversation state.
  A Career calendar-year answer carries `career_answer_plan` with selected fact and claim IDs,
  reviewed source locators, timing references, calculated Mahadasha/Antardasha intersections,
  limitations, and answerability. `consultation_sections` are deterministic prose generated
  from that plan. The main Dasha chronology uses local calendar dates; the plan retains exact
  UTC half-open source and overlap intervals. Calculated periods do not imply Career events.
  Follow-up references remain bound to the original turn and approved claims.
- Each planned Dasha segment also carries `dasha_linkages` (`jyotish.dasha_linkage.v1`):
  deterministic facts for the Mahadasha and Antardasha lords — ruled houses, placement house
  and sign, own/exaltation sign (seven classical planets only), 10th-lord and 10th-house
  relationships, same sign as the 10th lord, and `ad_house_from_md`. Every house is counted
  from the D1 Lagna (Whole Sign) only; `ad_house_from_md` is a plain inclusive sign count from
  the MD lord's sign, with no relationship label. Rahu/Ketu rule no sign under the classical
  seven-planet lordship convention (empty tuple plus a convention note), and their aspect facts
  are `UNKNOWN` because the seven-planet aspect convention does not model them — never "no
  aspect". A `dasha_context` consultation section (also returned by the "Which Dasha
  applies?" follow-up) renders only fact-ID-backed sentences plus one fixed framing line,
  grouped into one dated block per Mahadasha and per Antardasha; it names the 10th lord from
  the existing `jyotish.d1.house.10.lord` fact (carried as `tenth_lord` on each linkage) and
  collapses each lord's calculated-FALSE 10th-house relationships into one multi-fact
  sentence, while UNKNOWN facts keep their own sentence.
  `dasha_interpretation` is a review-gated slot filled only by rules admitted through
  `admit_dasha_interpretation_corpus` (the shared production admission path); the production
  corpus `jyotish.dasha_interpretation.career@v1` is empty.

The frozen 34-journey consultation fixture is `tests/fixtures/consultation_quality_v1.json`.
Results v1 through v4 remain historical baselines; `consultation_quality_v5_results.json`
captures the descriptive consultation comparison (v5 adds the calculated Dasha context
section; it is descriptive coverage, not new astrological coverage). Reproduce it with
`uv run python tests/consultation_quality_benchmark.py --output /private/tmp/new-results.json`
from `apps/api`, then compare the generated result with the versioned fixture. The editorial
substantive classification is unchanged; a clearer presentation is not counted as new
astrological coverage.

The optional senior narrative receives only governed display evidence, source metadata, domain
framing, deterministic limitations, and a closed phrase catalog. It does not receive the birth
input, original question, raw chart, or timing windows. Each accepted section must use an exact
approved phrase and reference the required selected evidence IDs. Invalid or unavailable provider
output is discarded as a whole; the deterministic detailed answer remains the fallback.

`CORS_ALLOWED_ORIGINS` is an optional JSON array of exact frontend origins. Leave it empty for
local Vite proxy development; do not configure wildcard production origins.

`PLAIN_WORDS_ENABLED` (default `false`; **off in production**; NEXT-PLAINWORDS-01) shows the
deterministic "In plain words" panel under every domain answer: fixed texts built from the
answer (walkthroughs, at most three glossary entries, a timing note) and the rule paraphrases the
owner approved (`knowledge/data/jyotish-plain-words-paraphrases.json`); no language model, nothing
sent to any provider. With it off, a request carrying the preview token (below) gets the panel.
Owner review sheet: `docs/review/plain-words-review.md` (`python -m
astrologer.knowledge.plain_words_review --write/--apply`); offline drafting:
`tests/plain_words_draft.py`.

`EXPLAINER_ENABLED` (default `false`) **is ignored since NEXT-PLAINWORDS-01**: the live
language-model explainer below runs only for a request carrying the preview token and
`X-JyotAI-Preview-Explainer: llm`. Before that it turned on the "In plain words"
explainer under each domain answer (NEXT-EXPLAIN-01). It is separate from `LLM_ENABLED` and
uses the same `LLM_*` transport settings. The model reads only the structured answer, the
calculated derivation steps and the provisional glossary (`docs/glossary/jyotish-glossary.v2.json`);
a validator rejects the whole explanation on any uncited claim, number, date or pairing not in
the input, new interpretation, ranking, certainty or guard violation, and logs
`plain_words_rejected reason=… total=N`. Guarded paths (health, distress, children hard guards,
out-of-scope replies) never call it. The real-model gate (open item 7) applies before enabling it.

NEXT-EXPLAIN-PREVIEW adds three more (steps to switch on, preview and switch off:
`docs/HANDOVER.md`, "Explainer switches"):

- `EXPLAINER_API_KEY` (server only, never logged): the Anthropic key, used with
  `EXPLAINER_PROVIDER=anthropic` (the default provider is the `LLM_*` transport).
- `EXPLAINER_PREVIEW_TOKEN` (server only, never logged; 32–256 characters from A–Z a–z 0–9 . _ ~ -):
  a request whose `X-JyotAI-Preview` header equals it gets the deterministic panel, and with
  `X-JyotAI-Preview-Explainer: llm` as well the live explainer (the owner's preview; the web app
  sends the headers after being opened once with `?preview=<token>`, plus `&explainer=llm`). It also opens `GET /health/explainer` (mode and today's counts; 404
  without it). Every other request is served exactly as with the explainer off.
- `EXPLAINER_DAILY_CALL_CAP` (default 500; 0 sends nothing): real model calls per UTC day, cache
  hits not counted, per process. At the cap the explainer sends nothing until the next UTC day
  and answers come without an explanation. One `explainer_daily …` log line per day (and at
  shutdown) with the counts and the estimated cost, no user data.

`CONSULTATION_FINGERPRINT_KEY` (server only, at least 32 characters, e.g. `openssl rand -hex
32`) keys the consultation store's birth-details fingerprint (HMAC-SHA256). It is never logged.
Unset, each process uses a random key and logs `consultation_fingerprint_key_unset` (the store
is process-local, so follow-ups still work).

## Birthplace autocomplete

Set `GEOAPIFY_API_KEY` only in the FastAPI/Render environment to enable
`POST /api/v1/locations/search` with the JSON body `{"q": "Gurgaon"}` (the old `GET ?q=` form
returns 410 Gone since NEXT-EXPLAIN-01). The browser never receives this key; the endpoint
returns only a display label, coordinates, IANA timezone, and provider ID. Geoapify receives
the typed place query only, not the complete birth profile. Do not log location request bodies.

One search sends two or three requests to Geoapify (towns worldwide, places in India, and everything
when those are not enough). `locations/ranking.py` orders the results: exact name, how well known the
place is, and a preference for India.

A Hindi city name listed in `locations/data/hindi-city-names.json` is searched by its English name
(`locations/hindi_names.py`); part of one sends up to four requests. The file names its sources:
Wikidata (CC0) and GeoNames (CC BY 4.0).
