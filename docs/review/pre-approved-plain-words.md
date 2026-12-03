# Design note: pre-approved plain-English paraphrases for "In plain words"

Status: **built in NEXT-PLAINWORDS-01** (2026-12-03), deployed with `PLAIN_WORDS_ENABLED` off; the
40 paraphrases are drafts awaiting the owner's review in `docs/review/plain-words-review.md`.
Method as built: `docs/ASTROLOGY_METHOD.md`, "NEXT-PLAINWORDS-01". Written as a design note
(NEXT-EXPLAIN-PREVIEW-02, 2026-12-03); no doctrine; a presentation and governance proposal for
the owner's decision. Differences from this note as built: the walkthrough is friendly prose
(not "First, … Next, …"), the Dasha walkthrough also names the periods running on the answer's
date, paraphrases are two to four sentences, and the companion corpus is
`jyotish.plain-words.paraphrases` keyed by rule id and statement SHA-256.

## The idea

Today the "In plain words" panel is written per answer by a live model (Claude Haiku 5.5) and
accepted only when a fail-closed validator passes it. Most of the panel is already deterministic
in substance (the model writes references; the app renders every fact), and the only part that
needs language skill is saying what each **rule** means in plain English.

Proposal: for every rule the app can show, draft a plain-English paraphrase **offline** with an
LLM, have the owner approve (or edit) it **once**, and store it with the rule. The explainer then
assembles the panel without a live model:

1. **Derivation** (deterministic template over the packet's facts, which exist today):
   "Let us read the chart step by step. First, your Lagna is Pisces. Next, your 10th house is
   Sagittarius. …", then the Dasha steps and "The answer names <periods with their dates>".
2. **Terms**: up to three glossary entries the answer uses, chosen by a fixed priority per
   domain (e.g. Career: house lord, Mahadasha, Antardasha), shown verbatim (the glossary itself
   needs the owner's sign-off either way, open item 29).
3. **Rules**: for each rule the answer shows, its admitted text exactly as today, then
   "In plain words: <approved paraphrase>".
4. **No date or ranking**: the fixed glossary entry and the answer's timing line.
5. **Provisional** (toggle on): the item, its approved paraphrase if any, and the provisional
   entry.

The live LLM becomes optional: off by default; if kept, only behind the owner's preview.

## What would need a paraphrase

Counted from the active corpora (`jyotish.production.cumulative@v12`,
`jyotish.timing.production.career@v3`, `jyotish.provisional@v7`,
`jyotish.provisional.signification@v6`):

| Domain | Reviewed natal rules shown | Reviewed timing rules | Provisional rules shown | Paraphrases needed |
| --- | --- | --- | --- | --- |
| Career | 7 (+2 withheld: 10th lord in 7th, in 8th) | 2 | 0 | 9 |
| Wealth | 4 | 0 | 8 (+2 held) | 12 |
| Spirituality | 4 | 0 | 1 | 5 |
| Education | 3 | 0 | 1 (+3 held) | 4 |
| Children | 2 | 0 | 2 (+5 held) | 4 |
| Business | 1 | 0 | 0 | 1 |
| Travel | 1 | 0 | 0 | 1 |
| Friends | 1 | 0 | 0 | 1 |
| General | 1 | 0 | 0 | 1 |
| Property | 0 | 0 | 1 | 1 |
| Marriage | 0 | 0 | 1 (+8 held) | 1 |
| **Total** | **24** (+2 withheld) | **2** | **14** (+18 held) | **40** |

Withheld and held rules show only a notice, so they need no paraphrase until their wording is
released. Optional: the 19 provisional significations (Marriage 2, Wealth 4, Property 8,
Children 2, Education 3) are single glossed terms ("spouse", "family"); they read plainly as
they are and are not counted above. Statement length: reviewed rules average 326 characters
(longest 621), provisional ones 151 (longest 250).

## The record

Each paraphrase is a small sub-record of its rule:

- `text`: the approved paraphrase (one to three sentences, no number, date, planet, sign or
  house the rule text does not have; checked by the existing wording guards and the explainer's
  vocabulary checks at load time);
- `rule_id`, `rule_version` and `statement_sha256`: bound to the exact admitted statement; if the
  statement changes (a new rule version, a reviewer's Change), the loader refuses the stale
  paraphrase and the panel shows the rule text alone until a new one is approved;
- `drafted_by`: model id, drafting prompt version, date; `approved_by`: "project owner",
  `approved_on`: date;
- `label`: "owner-approved, not independently certified" (owner decision, 2026-12-02); it becomes
  "reviewed" only if the independent reviewer (Pandit Shastri) also approves it.

The admitted rule text is never changed or replaced: it is still quoted byte for byte, and the
paraphrase is a separate, labelled line under it. Storage: the reviewed rules' admitted
interpretation objects are frozen releases, so the cleanest form of "stored in the rule's
record" is a versioned companion corpus keyed by `interpretation_id` (or provisional `rule_id`)
and `statement_sha256`, joined when the corpus loads (the same pattern as the signification
domain tags). Adding a field to the release objects themselves would need new release versions
of every pack.

## Owner's review time

- Read each rule's statement (about 300 characters) and the draft paraphrase, then approve,
  edit or reject: about 2 to 4 minutes each, so 80 to 160 minutes for the 40; plus a second look
  at the ones sent back for redrafting (assume one in five, about 20 minutes): **about 1.5 to 3
  hours in all**, best in two sittings.
- The glossary sign-off (23 entries, open item 29) is needed in both designs: about 45 to 60
  minutes.
- Later: one paraphrase per new or changed rule, a few minutes each.

## Comparison with the live LLM

| | Pre-approved paraphrases (no live LLM) | Live LLM per answer (today, preview only) |
| --- | --- | --- |
| Coverage | Every domain answer gets a panel: the derivation and terms always, a paraphrase for every rule shown once its paraphrase is approved (40 of 40 after the review) | Only answers whose model output passes the validator: 37.8% of model calls in gate run 6 (71 of 188), 5 of 20 (25%) in the live preview on 2026-12-03 (Career 4 of 4, Wealth 1 of 2, none for Marriage, Property, Children or Education); the rest show no panel |
| Quality risk | Fixed texts, each read and approved by the owner once; no drift between answers; the risk sits in 40 short texts, all reviewable, and in the deterministic templates (testable) | Validator-bounded (the model cannot write a fact), but the wording differs per answer and no person reads each one; gate samples showed misleading framing (rule mislabelled), glossary dumps, counting and broken grammar before each new rule was added |
| Cost | One-off drafting: 40 short calls (about 60,000 input tokens in all; about $0.01 at the Haiku 5.5 list price in `anthropic_messages.PRICE_PER_MILLION_TOKENS`, more for a larger drafting model) plus the owner's 1.5 to 3 hours; then nothing per answer | About $0.0008 per model call (gate run 6: $0.000813; live: $0.0163 for 20 calls), $0.0022 per accepted explanation in the gate and $0.0033 live; at the default cap of 500 model calls per day per process, at most about $0.42 per day |
| Latency | None added | The model call runs inside the request: p50 2.4 s and p95 3.1 s in gate run 6 (2.3 s and 3.2 s live), up to the 12 s deadline |
| Privacy | Nothing leaves the app per answer: no provider to name in the privacy notice for the explainer (DATA_INVENTORY row 10a, checklist L6 explainer flag fall away) | Rule texts the answer shows (which can reveal placements) and the answer's shape go to Anthropic per answer; the notice must name Anthropic before public enablement |
| Governance | Paraphrases of astrology content approved by the owner alone are labelled "owner-approved, not independently certified"; the reviewer can certify all 40 in one sitting | Per-answer text is never reviewed; sign-off is on samples only |
| Failure mode | Missing paraphrase: the rule text alone (as today without the panel) | Rejected or late output: no panel; a provider outage: no panel |

## Recommendation

Build the pre-approved path for public use and keep the live LLM as an owner-only preview (or
retire it): it gives every answer a panel, removes the per-answer provider and its privacy
notice, adds no latency, and turns an open-ended per-answer quality risk into 40 texts the owner
can read in an afternoon. The live model's acceptance has stayed below 40% in six gate runs
(prompts v3 to v7, validators v2 to v4: 8.0%, 35.6%, 9.6%, 37.3%, 38.8%, 37.8%) and was 25% live, with
each reading of the samples surfacing a new class of defect.

Engineering scope if approved (not started): an offline drafting script (the existing Anthropic
transport, synthetic inputs only: rule statements, no chart), the companion corpus and loader
with the statement-hash binding and wording-guard tests, a deterministic composer that fills the
existing `PlainWordsExplanation` contract (`model_id` "none", so the web panel is unchanged), a
review sheet for the owner (rule text, draft, approve/edit/reject), and tests over every domain.
