# JyotAI launch checklist

Created 2026-11-29 (NEXT-LAUNCH-01). Every open item from `docs/HANDOVER.md`, marked **blocking**
or **not blocking** for a public launch, with its owner, plus the launch-only gates. "Blocking"
is engineering's recommendation; the owner (Atul) makes the launch decision and may record a
waiver here.

**`LLM_ENABLED` stays OFF for launch.** Production answers come from the deterministic composer
only (`provider_id` = `deterministic-detailed-answer-builder`, `model_id` = `none`); turning the
language-model layer on needs open item 7 first.

## Launch-only gates

| # | Gate | Status | Blocking | Owner |
| --- | --- | --- | --- | --- |
| L1 | Rotate the Google and OpenAI API keys stored in the local `google-adk/.env` (their values were exposed to an AI session's context on 2026-11-29; they were never committed: the git-history scan found no keys) | Open | **Blocking** | Atul |
| L2 | Secrets hygiene: `.env` / `.env.*` denied to agents (`.claude/settings.json`), `google-adk/` and every `.env` git-ignored, git history scanned (gitleaks 8.30.1, 223 commits, 0 findings) | Done (NEXT-LAUNCH-01) | — | Engineering |
| L3 | `LLM_ENABLED` off in Render production (verified by the live answer's `model_id` = `none`) | Done, re-check at launch | **Blocking** | Engineering |
| L4 | Health out of scope, distress reply with the Tele-MANAS line (14416), no evidence, no LLM call | Done (NEXT-LAUNCH-01) | — | Engineering |
| L5 | Owner reads the distress reply and the Health line verbatim and approves the wording (`application/health.py`) | Open | **Blocking** | Atul |
| L6 | Legal and privacy review before a public launch: PCPNDT position (item 22c), the health and astrology disclaimers, birth data under India's DPDP Act 2023 (a privacy notice; the API keeps no birth input in the consultation store, records expire after 30 minutes) | Open | **Blocking** | Atul |
| L7 | Empty-answer fallback live: watch the `empty_answer_fallback` log line (should stay at 0) after launch | Done (NEXT-LAUNCH-01); monitoring open | Not blocking | Engineering |
| L8 | Rollback target recorded in `HANDOVER.md` (Vercel and Render) | Done | — | Engineering |

## Open items

| # | Item (short) | Blocking | Why | Owner |
| --- | --- | --- | --- | --- |
| 1 | Reviewer's full name → superseding records (five admission records, CALC-03) | Not blocking | The records say "full name pending" and the app names the reviewer only as "Pandit ji, Acharya"; nothing shown is untrue. Recommended before any public claim of independent review | Atul (obtain), engineering (records) |
| 2 | Held Part 1 items (P1–P6) and the empty Dasha slot | Not blocking | Held text is never shown; the slot stays empty | Reviewer, then engineering |
| 3 | v.76 wording (withheld) and v.72 मद (paused) | Not blocking | The app shows only the factual "wording is pending source verification" line | Reviewer (source), Atul (decision) |
| 4 | Item 23 label wording | Not blocking | Label choice only | Atul |
| 5 | CALC-03 details (charts, quantities, reference software, differences) | **Blocking** | CALC-02 is NO-GO for numerical certification and the Swiss Ephemeris data files / Moshier fallback are not yet validated; a public app's calculations need one documented independent numerical check | Atul / reviewer |
| 6 | Source verse for X18 | Not blocking | Labelled a project interpretive convention in the evidence | Reviewer |
| 7 | LLM real-model gate (ranking and evaluative guards on the full benchmark) | Not blocking | `LLM_ENABLED` stays off; blocks turning the LLM on, not launch | Engineering (run), Atul (approve) |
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

## Summary

Blocking for launch: L1 (rotate the exposed keys), L3 (LLM off, re-check), L5 (owner approves
the health and distress wording), L6 / item 22c (legal and privacy review), item 5 (independent
numerical calculation check), item 9 (a test-user round). Everything else is not blocking: held
or provisional content is not shown by default, and absent methods are stated as absent.
