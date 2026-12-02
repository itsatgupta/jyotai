# JyotAI launch checklist

Created 2026-11-29 (NEXT-LAUNCH-01); updated 2026-11-29 (NEXT-LAUNCH-02: L1, L3, L5, L6, items 1 and 5; NEXT-EXPLAIN-01: L3, L6, L8, L9, items 7 and 29) and 2026-12-02 (NEXT-EXPLAIN-01 deploy: L3, L8, L9, L10, item 7; NEXT-EXPLAIN-02: L3, L6, L8, item 7). Every open item from `docs/HANDOVER.md`, marked **blocking**
or **not blocking** for a public launch, with its owner, plus the launch-only gates. "Blocking"
is engineering's recommendation; the owner (Atul) makes the launch decision and may record a
waiver here.

**`LLM_ENABLED` and `EXPLAINER_ENABLED` stay OFF for launch.** Production answers come from the
deterministic composer only (`provider_id` = `deterministic-detailed-answer-builder`, `model_id` =
`none`) and carry no `plain_words`; turning either language-model layer on needs open item 7 first.

## Launch-only gates

| # | Gate | Status | Blocking | Owner |
| --- | --- | --- | --- | --- |
| L1 | Rotate the Google and OpenAI API keys stored in the local `google-adk/.env` (their values were exposed to an AI session's context on 2026-11-29; they were never committed: the git-history scan found no keys) | **Owner decision (2026-11-29): keys not rotated.** The keys were created recently; the owner accepts the risk. Engineering recommends spending limits (or budget alerts) on both provider accounts | Waived by owner (risk accepted) | Atul |
| L2 | Secrets hygiene: `.env` / `.env.*` denied to agents (`.claude/settings.json`), `google-adk/` and every `.env` git-ignored, git history scanned (gitleaks 8.30.1, 223 commits, 0 findings) | Done (NEXT-LAUNCH-01) | — | Engineering |
| L3 | `LLM_ENABLED` and `EXPLAINER_ENABLED` off in Render production (verified by the live answer's `model_id` = `none` and the absence of `plain_words`) | Done: confirmed off in the Render settings by the owner (2026-11-29) and by the live answers' `model_id` = `none` after the NEXT-LAUNCH-02 deploy; again after the NEXT-EXPLAIN-01 deploy (2026-12-02: 20 live answers over 10 questions, toggle off and on, every `model_id` `none`, no `plain_words` field). Again after the NEXT-EXPLAIN-02 deploy (2026-12-02, Render `cceec37`: 20 live answers, every `model_id` `none`, no `plain_words` field; `/analyze` likewise). **Recheck on launch day** | **Blocking** (launch-day recheck) | Atul (Render settings), engineering (live check) |
| L4 | Health out of scope, distress reply with the Tele-MANAS line (14416), no evidence, no LLM call | Done (NEXT-LAUNCH-01) | — | Engineering |
| L5 | Owner reads the distress reply and the Health line verbatim and approves the wording (`application/health.py`) | **Approved** (2026-11-29): the owner approved the Health line and the distress reply as written | — | Atul |
| L6 | Legal and privacy review before a public launch: PCPNDT position (item 22c), the health and astrology disclaimers, birth data under India's DPDP Act 2023 | Drafts ready for the owner's lawyer (NEXT-LAUNCH-02, not legal advice): `docs/legal/PRIVACY_NOTICE.md`, `docs/legal/DISCLAIMER.md` (both DRAFT), `docs/legal/DATA_INVENTORY.md`. In the app: consent notice before the first chart, "Delete my data" (browser and server), disclaimer in the footer and on the About page; no birth details or question text in server logs (tested). NEXT-EXPLAIN-01 for the lawyer: the birth-details fingerprint is now keyed (HMAC-SHA256), worded "a pseudonymised (keyed) fingerprint of your birth details" (`DATA_INVENTORY.md` open points); the language-model provider would receive chart-derived facts if either LLM flag were turned on (row 10). NEXT-EXPLAIN-02 for the lawyer: Anthropic as the explainer provider (`DATA_INVENTORY.md` row 10a; draft notice line "chart-derived answer text, no birth details or question text, sent to Anthropic only when the explainer is on"), whether exact Dasha dates with the Lagna and nakshatra are personal data, cross-border transfer; the in-app notice is unchanged while the explainer is off. **Legal review itself still open** | **Blocking** | Atul (lawyer) |
| L7 | Empty-answer fallback live: watch the `empty_answer_fallback` log line (should stay at 0) after launch | Done (NEXT-LAUNCH-01); monitoring open | Not blocking | Engineering |
| L8 | Rollback target recorded in `HANDOVER.md` (Vercel and Render): **`832df13`** since the NEXT-EXPLAIN-02 deploy (2026-12-02; was `03ee078`, before that `77491db`). Never roll the web app back past `c312eee`: earlier web apps call the removed GET search, which now returns 410 | Done | — | Engineering |
| L9 | `CONSULTATION_FINGERPRINT_KEY` set in Render (≥ 32 random characters, e.g. `openssl rand -hex 32`; never in the repo). Unset, the API uses a per-process random key and logs `consultation_fingerprint_key_unset` | **Set by the owner** (owner's statement, 2026-12-02). Not verifiable from here (the value is never logged or returned); the API started at `832df13`, so the key is unset or ≥ 32 characters (a shorter one stops start-up). To confirm: no `consultation_fingerprint_key_unset` line in Render's logs after a deploy | Not blocking (the random-key fallback is as safe for a process-local store) | Atul (Render settings) |
| L10 | Render cold start: the first API call after idle took 38 s (`GET /health`, seen 2026-12-02), and 43 s at a second cold start the same day; warm calls under 1 s. A first-time visitor would wait that long for their first chart. Fix: a paid always-on Render instance, or a keep-alive ping (e.g. a scheduled `GET /health` every 10 minutes; check Render's terms for the free plan) | **Open: owner decides** | **Blocking** | Atul (decision), engineering (either fix) |

## Open items

| # | Item (short) | Blocking | Why | Owner |
| --- | --- | --- | --- | --- |
| 1 | Reviewer's name → superseding records | **Closed** (NEXT-LAUNCH-02): "Pandit Shastri" (given name not supplied), owner-confirmed 2026-11-29; superseding records for the five Part 0 records (part0b's current v2 → v3), the NEXT-ADMIT-02 sitting record and CALC-03; the app's evidence label reads "Independent reviewer (Pandit Shastri, Acharya)" | — | — |
| 2 | Held Part 1 items (P1–P6) and the empty Dasha slot | Not blocking | Held text is never shown; the slot stays empty | Reviewer, then engineering |
| 3 | v.76 wording (withheld) and v.72 मद (paused) | Not blocking | The app shows only the factual "wording is pending source verification" line | Reviewer (source), Atul (decision) |
| 4 | Item 23 label wording | Not blocking | Label choice only | Atul |
| 5 | CALC-03 details (charts, quantities, reference software, differences) | **Blocking** | CALC-02 is NO-GO for numerical certification and the Swiss Ephemeris data files / Moshier fallback are not yet validated; a public app's calculations need one documented independent numerical check. **Harness ready (NEXT-LAUNCH-02):** `docs/validation/CROSSCHECK.md` (add synthetic reference charts from Jagannatha Hora or similar to `docs/validation/reference/`, run `uv run python -m astrologer.validation.crosscheck`; 1′ longitudes, exact signs/nakshatras/D9/D10, 1 day Dasha dates). No independent chart added yet | Atul / reviewer (charts), engineering (harness) |
| 6 | Source verse for X18 | Not blocking | Labelled a project interpretive convention in the evidence | Reviewer |
| 7 | LLM real-model gate (ranking and evaluative guards on the full benchmark; the "In plain words" gate: `apps/api/tests/explain_gate.py` on the **production model**, full v31 benchmark, outside production) | Not blocking | `LLM_ENABLED` and `EXPLAINER_ENABLED` stay off. **The explainer is not blocking for launch.** Enabling it in production requires: the gate pass on the production model (0 validator failures reaching the user, 100% of paragraphs cited, 0 guard violations, every extracted claim supported, deterministic answers unchanged), plus owner and reviewer sign-off on `docs/review/explain-samples.md` and on the glossary (item 29). NEXT-EXPLAIN-02 built "facts by reference" (the model writes ids, the app renders dates, periods, placements and numbers) and reran the local pilot ("pilot, not the gate": 3/192 accepted, every check passing). Production model: **Claude Haiku 5.5** (owner, 2026-12-02). The gate of record **has not run**: it needs the owner's `EXPLAINER_API_KEY` on the engineering machine (`HANDOVER.md`, "Next explainer step") | Engineering (run), Atul and reviewer (sign-off) |
| 8 | Other domains: timing, comparisons, more rules | Not blocking | Answers state "No reviewed timing rule exists for …" | Reviewer (doctrine), engineering |
| 9 | Test-user feedback (`USER_RATING_PENDING`) | **Blocking** | No real user has rated an answer yet; one small test-user round before a public launch | Atul |
| 10 | Part 2 (polarity, dimensions → ranking) | Not blocking | No ranking is shown | Reviewer |
| 11 | Degree-based methods (combustion, orbs, avasthas, …) | Not blocking | None implemented; degrees are display facts only | Reviewer (method), Atul (decision) |
| 12 | Final expert review of every provisional rule | Not blocking | Provisional items are off by default, badged "Provisional — pending expert review" | Atul (author), reviewer (decision), engineering (records) |
| 13 | Marriage: held 7th-lord wording, provisional significations, timing rule | Not blocking | Held items are not shown; periods only | Reviewer, Atul |
| 14 | D9 interpretation for marriage | Not blocking | D9 shown as calculated facts only | Reviewer (method), Atul (decision) |
| 16 | Wealth: provisional second-lord rules, significations, timing rule | Not blocking | Provisional, off by default | Reviewer, Atul |
| 17 | Property: provisional 4th-lord rule, significations, kārakas, timing rule | Not blocking | Provisional, off by default | Reviewer, Atul |
| 18 | D4 not calculated | Not blocking | Not shown | Reviewer (method), engineering |
| 22 | Children guards: (a) पुत्र / सुत gloss; (c) legal review of the PCPNDT position | (a) Not blocking; (c) **Blocking** (see L6) | (a) display choice under review; (c) legal exposure of a public app | Reviewer (a), Atul (c) |
| 23 | D7 not calculated | Not blocking | Not shown | Reviewer (method), engineering |
| 24 | Children: provisional 5th-lord rules, significations, kārakas, timing rule | Not blocking | Provisional, off by default | Reviewer, Atul |
| 25 | D24 not calculated | Not blocking | Not shown | Reviewer (method), engineering |
| 26 | Education: provisional rules, Mercury as kāraka, houses, timing rule | Not blocking | Provisional, off by default | Reviewer, Atul |
| 28 | Combined questions with a children hard-guard part | **Closed** (owner decision, NEXT-LAUNCH-01: they stay whole, children line only; follow-up chips now shown after a combined answer) | — | — |
| 29 | Plain-words glossary (`docs/glossary/jyotish-glossary.v1.json`, PROVISIONAL, AI-drafted): owner and reviewer approval | Not blocking for launch; **required before enabling the explainer** (with item 7) | Used only by the explainer, which is off | Atul, reviewer |

## Summary

Blocking for launch (after NEXT-EXPLAIN-01): L3 (both LLM flags off: recheck on launch day), L10 (Render cold start: always-on instance or keep-alive, owner decides), L6 / item 22c
(legal and privacy review of the drafts in `docs/legal/`), item 5 (at least one independent
reference chart through the cross-check harness), item 9 (a test-user round). Resolved: L1
(owner decision, keys not rotated, risk accepted; spending limits recommended), L5 (wording
approved), item 1 (reviewer name recorded). Everything else is not blocking: held or
provisional content is not shown by default, and absent methods are stated as absent.
