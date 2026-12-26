# Astrology Methodology

## Timing Foundation v1

Vimshottari timing facts retain the existing deterministic `vimshottari-v1` convention: the D1,
sidereal Lahiri Moon determines the initial lord and remaining MD; a dasha year is 365.25 days;
durations are calculated at microsecond resolution with half-even fractional-microsecond rounding.
MD and AD intervals are UTC-normalized, ordered, contiguous, and half-open: `[start, end)`. Thus
the instant equal to an end boundary belongs to the following period.

The foundation exposes complete canonical MD intervals and each parent MD's nine complete AD
intervals, selected by an explicit bounded analysis horizon. It is factual only. It establishes no
event, outcome, activation, positivity, or date prediction. Pratyantardasha is deliberately
deferred; transit facts remain separate and are not timing doctrine.

## Career Timing Pack v2 production methodology

The active timing release is `jyotish.timing.production.career@v2`, with exactly two independently
governed rules: the retained v1 D1 tenth-lord/fourth-house Mahadasha rule (`BROAD_PERIOD`) and the
reviewed v2 Moon Mahadasha/Venus Antardasha, D1 Venus own-or-exaltation rule (`SUB_PERIOD`). The v2
source interval is the complete qualifying Moon/Venus AD and its effective window is only its
`[start,end)` horizon intersection. Production v1 and candidate v2 are immutable historical records.
There is no ranking, transit or Pratyantardasha refinement, exact-event prediction, or LLM timing.

The active governed production timing release is `jyotish.timing.production.career@v2`, containing
exactly the retained v1 rule and the reviewed v2 Moon/Venus own-or-exaltation rule. It is selected
through a dedicated active timing-release pointer, separate from the static release. Production v1
and candidate v2 remain immutable. The v1 reviewed provenance is *Brihat
Parāśara Horā Śāstra*, *अथ दशाफलाध्यायः / Dasha-phala*, verse 87; printed p. 439, local artifact PDF
p. 437, with adjacent Hindi continuation PDF p. 438. The reviewed translation says: “The Dasha of
the tenth-house lord situated in the fourth house is described as giving rājya-related results.”

Its bounded interpretation is broad Career context only: if the deterministic D1 tenth-house lord
is in house four, only a matching Vimshottari Mahadasha qualifies. `rājya` is not formalized as a
claim of employment, promotion, office, authority, income, government work, or a specific event.
The v2 rule is limited to Moon Mahadasha/Venus Antardasha with natal D1 Venus in its own or exaltation
sign; its complete AD and requested-horizon intersection are `SUB_PERIOD`. There is no Pratyantardasha
or transit refinement, no exact-date prediction, ranking, or LLM date selection. The retained v1 rule
remains `BROAD_PERIOD`, with per-window provenance and precision.

## Initial configuration

The MVP starts with:

- Vedic/Jyotish
- Sidereal zodiac
- Lahiri ayanamsa
- Vimshottari Dasha

### Optional narrative explanation boundary

The Senior Astrologer Composer is a prose-only layer over already resolved governed evidence. It does
not calculate, infer, or add Jyotish doctrine, and it cannot interpret Dasha or Transits. Its output is
accepted only after deterministic structured-output and unsupported-claim validation; otherwise the
deterministic detailed answer is used. `LLM_ENABLED=false` remains a complete production-safe mode.

## Required calculation outputs

### Birth chart

- Ascendant
- Sun
- Moon
- Mars
- Mercury
- Jupiter
- Venus
- Saturn
- Rahu
- Ketu

### Derived values

- longitude
- sign
- degree
- house
- nakshatra
- pada
- retrograde
- combustion where supported
- dignity where supported
- aspects

### Task 09A derived structural facts

`jyotish-derived-facts-v1` consumes an existing canonical D1/Rashi chart and
does not calculate astronomical positions. It applies to D1 only, not D2, D9,
D10, or other Vargas. It provides structural Whole Sign rulership/lordship,
house classifications, seven-planet Graha Drishti, same-sign occupancy, and
sign-level own/exaltation/debilitation facts. It has no interpretive, predictive,
strength-scoring, Dasha, Transit, evidence, or LLM behavior.

Rahu and Ketu have no modeled ownership, dignity, or Graha Drishti in this
version. Same-sign occupancy is a symmetric structural relation, not a
conjunction-strength doctrine. Angular separation and conjunction orbs are
deferred.

### Classical dignity foundation v1

`jyotish.timing.dignity@v1` is a timing-local factual projection reserved for
future separately governed timing rules. It projects only the existing D1
sign-level facts `own_sign` and `exaltation_sign` for Sun through Saturn. An
own-sign fact is true when the planet is the approved Whole Sign ruler of its
occupied sign; an exaltation fact is true when the occupied sign matches the
approved planet-to-sign table in `task09a-v1-approved-conventions`. Missing or
non-boolean input is `UNKNOWN`, never false.

The local convention register has status `REVIEWED_EXACT_LOCATOR`. The
immutable locator record is
[`DIGNITY_SOURCE_ADMISSION.md`](DIGNITY_SOURCE_ADMISSION.md): it records the
selected-edition BPHS source, exact verses/pages, Sanskrit excerpts, the
reviewed Hindi rendering, and the computational mappings. This is a scoped
admission of factual sign ownership and exaltation only, not a claim that all
Jyotish traditions are identical. Mūlatrikoṇa remains held: this task does not
admit its degree ranges. These facts state neither strength nor good or bad
results, and they establish no timing, event, or interpretation. A future
timing rule may consume them only after separate source review and admission.
They are not supplied to the LLM answer path.

### Task 09B-v1 knowledge governance

Task 09B-v1 adds no astrology doctrine, calculation, prediction, or admitted
interpretive rule. It governs how future reviewed rules may cite an identified
source passage, reviewed translation where necessary, and a distinct
human-reviewed interpretation. Model memory, unsourced repetition, and
astrology websites/blogs treated merely as commonly repeated authority are not
admissible primary sources. Classical or otherwise identified primary material
is preferred; secondary material may only be explicitly identified
corroboration or explanation. Ambiguity defaults to non-admission unless a
human review explicitly scopes it. Conflicting authorities remain separate
claims/rules and traditions are never silently merged.

The historical initial production corpus remains empty and is retained as an
immutable release. Task 09C2 admits exactly one reviewed D1 structural rule:
`bphs.d1.house_lord.11.in_9_or_10.v1`. It records a reviewed textual
association as contextual natal evidence only; it does not make a prediction,
score evidence, or add timing. D9/D10/Varga interpretation, Dasha and Transit
interpretation, yogas, cancellation, scoring, and probability remain out of
scope.

### Career Pack v1

The cumulative production release `jyotish.production.cumulative@v2` contains
five rules: the unchanged historical general Rule #1 plus four Career Pack v1
rules for D1 tenth-house-lord placement in 4/10, 5/11, 6/12, and 9. The Career
rules cite `bphs.selected-edition@v1`, भावेशफलाध्यायः / अथ कर्मेशभावफलम्,
verses 73–75 (PDF p. 193) and verse 77 (PDF p. 194, running-page label about
196). Their records use the adjacent Hindi rendering as a basis and are an
internal project-owner review, not Sanskrit or Jyotish expert certification.

They are static, contextual D1/Rashi natal evidence only: they retain each
passage's compound outcome scope, make no guarantee or modern career
prediction, and provide no timing. The explicit v2 fact contract permits only
`jyotish.d1.house_lord.10.placement_house` and
`jyotish.d1.house_lord.11.placement_house`. Career candidates 01 and 05 remain
on HOLD and are absent because their compound passages include health/longevity
outcomes; no parts are cherry-picked. No D9/D10 interpretation, LLM,
aggregation, polarity, scoring, or timing capability is added.

### Wealth Pack v1

The cumulative production release `jyotish.production.cumulative@v4` retains all
five v3 rules and adds exactly four approved Wealth Pack v1 rules: D1
eleventh-house lord in 1; in 2 or 5; in 9 or 10; and D1 fifth-house lord in
11. It is D1/Rashi, static, contextual natal evidence only, with no timing,
health, scoring, or prediction. Wealth candidates 5–7 remain on HOLD and
candidates 8–11 are REJECTED; none are admitted.

The 11th-lord-in-9-or-10 Wealth rule shares its reviewed BPHS source passage
with the immutable historical General rule, but has an independent Wealth rule
and reviewed-interpretation identity. Exact-domain selection keeps the two
separate. The release is cumulative and does not alter historical releases.

### Education Pack v1

The cumulative production release `jyotish.production.cumulative@v5` retains the
previous nine rules and adds exactly three approved Education Pack v1 rules:
D1 fourth-house lord in 1 or 7; D1 fifth-house lord in 11; and D1 eleventh-house
lord in 11. The immutable FactContract is now
`jyotish.d1.structural.rule1@v4`, adding only
`jyotish.d1.house_lord.4.placement_house`; the existing fifth- and
eleventh-lord placement facts are unchanged. The active release contains 12
explicitly admitted rules.

Education Pack v1 is D1/Rashi, static, contextual natal evidence only. It adds
no timing, health, scoring, prediction, Dasha, transit, or divisional-chart
interpretation. Candidates 4 and 6 are HOLD; candidates 5, 7, and 8 are
REJECTED and are absent. The fifth-lord-in-eleventh Education rule shares the
reviewed Sutesha-phala v.42 source passage (PDF p. 188) with the Wealth rule,
but has a distinct Education rule and reviewed-interpretation identity;
exact-domain selection keeps each rule out of the other domain.

### Business Pack v1

The cumulative production release `jyotish.production.cumulative@v6` retains
the prior 12 rules and adds exactly one approved Business Pack v1 rule: D1
sixth-house lord in 9. The immutable FactContract is now
`jyotish.d1.structural.rule1@v5`, adding only
`jyotish.d1.house_lord.6.placement_house`; its deterministic D1 derivation and
UNKNOWN semantics are unchanged. The active release contains 13 explicitly
admitted rules.

Business Pack v1 is D1/Rashi, static, contextual natal evidence only. It adds
no timing, health, scoring, success, profit, or revenue prediction. Candidate
2 is HOLD; candidates 3, 4, and 5 are REJECTED and absent. The approved source
is Bhavesha-phala verse 49 (PDF p. 190); the reviewed rendering is limited to
commercial activity and trade context, without inferring livelihood,
self-employment, ownership, industry, or certainty.

### Children / Progeny Pack v1

The cumulative production release `jyotish.production.cumulative@v7` retains
the prior 13 rules and adds exactly three approved Children / Progeny Pack v1
rules: D1 fifth-house lord in 11; eleventh-house lord in 2 or 5; and
tenth-house lord in 5 or 11. The active release contains 16 explicitly
admitted rules. The FactContract remains `jyotish.d1.structural.rule1@v5`:
all three existing deterministic house-lord placement facts were already
admitted, so its vocabulary and UNKNOWN semantics are unchanged.

Children Pack v1 is D1/Rashi, static, contextual natal evidence only. It makes
no fertility, exact child-count, gender, health, loss, reproductive, timing,
scoring, or prediction claim. Candidates 4 (fifth lord in 9 or 10) and 5
(second lord in 5) remain HOLD. Passages concerning child loss/death, disease,
infertility, hostility, adoption/purchased-child claims, and other sensitive
reproductive content are excluded. The fifth-lord-in-eleventh source is shared
with distinct Wealth and Education rules; the eleventh-lord-in-2-or-5 source is
shared with a distinct Wealth rule; and the tenth-lord-in-5-or-11 source is
shared with a distinct Career rule. Each Children rule has its own immutable
reviewed-interpretation identity, and exact-domain selection keeps all
cross-domain rules separate.

### Spirituality / Dharma Pack v1

The cumulative production release `jyotish.production.cumulative@v8` retains
the previous 16 rules and adds exactly four approved Spirituality / Dharma Pack
v1 rules: D1 tenth-house lord in 4 or 10, tenth-house lord in 9, eleventh-house
lord in 2 or 5, and eleventh-house lord in 9 or 10. The active release contains
20 explicitly admitted rules. The FactContract remains
`jyotish.d1.structural.rule1@v5`; all required D1 house-lord placement facts
were already admitted, so its vocabulary and UNKNOWN semantics are unchanged.

The pack is D1/Rashi, static, contextual natal evidence only. It makes no
religious-identity claim, moral ranking, moksha or supernatural guarantee,
timing, scoring, or prediction claim. Candidates 1, 6, 8, and 9 are HOLD;
candidates 7 and 10 are REJECTED and absent. The tenth-lord-in-4-or-10 and
tenth-lord-in-9 passages share provenance with Career; eleventh-lord-in-2-or-5
shares provenance with Wealth and Children; and eleventh-lord-in-9-or-10 shares
provenance with General and Wealth. Every Spirituality rule and reviewed
interpretation has a distinct immutable identity, and exact-domain selection
keeps all cross-domain rules separate. The historical 82/83 source verse-number
ambiguity is retained without normalization.

### Travel / Foreign Residence Pack v1

The cumulative production release `jyotish.production.cumulative@v9` retains the
previous 20 rules and adds exactly one approved Travel / Foreign Residence Pack
v1 rule: D1 sixth-house lord in 2 or 10. The active release contains 21
explicitly admitted rules. The FactContract remains
`jyotish.d1.structural.rule1@v5`; the required deterministic house-lord
placement fact and its UNKNOWN semantics are unchanged.

The pack is D1/Rashi, static, contextual natal evidence only. It makes no
immigration, visa, citizenship, permanent-settlement, exact-destination, timing,
scoring, or prediction claim. Candidates 2 and 3 are HOLD; candidates 4 and 5
are REJECTED and absent. The approved source is Bhavesha-phala /
Shashthesha-phala v44 (PDF p. 189). This Travel rule shares only the sixth-lord
fact family with Business; it has a different source passage, condition, rule
identity, and reviewed-interpretation identity, and exact-domain selection keeps
the two domains separate.

### Friends / Social Network Pack v1

The cumulative production release `jyotish.production.cumulative@v10` retains the
previous 21 rules and adds exactly one approved Friends / Social Network Pack v1 rule:
D1 tenth-house lord in 9. The active release contains 22 explicitly admitted rules.
The FactContract remains `jyotish.d1.structural.rule1@v5`; its required D1 house-lord
placement fact and UNKNOWN semantics are unchanged.

The pack is D1/Rashi, static, contextual natal evidence only. It makes no friend-count,
popularity, social-standing, loyalty, betrayal, social-media influence, professional-
networking, timing, scoring, or certainty claim. Jupiter in Gamana avastha, Jupiter in
Agamana avastha, and Sun in Sabha avastha remain HOLD; Mars in Sabha avastha with location
branches is REJECTED. The approved source is Bhavesha-phala / Karmeshas-phala v77 (PDF
p. 194), shared with Career and Spirituality only as provenance: the Friends rule and
reviewed interpretation have distinct immutable identities, and exact-domain selection
keeps the three domains separate.

### Career Part 0 natal completion (NEXT-ADMIT-01)

The cumulative production release `jyotish.production.cumulative@v11`
(`knowledge/career_part0_pack_v1.py`) retains the previous 22 rules and adds three Career
rules from review packet Part 0a (Bhavesha-phala / Karmeshas-phala, PDF p. 193): the D1
tenth-house lord in 1 (v.71), in 2, 3 or 7 (v.72), and in 8 (v.76). The active release
contains 25 rules. With these, every resolvable 10th-lord placement (1–12) has exactly one
natal Career rule. The FactContract stays `jyotish.d1.structural.rule1@v5`, and v10 is
unchanged (hash-pinned in tests).

All three rules are D1/Rashi, static, `CONTEXTUAL`, with no polarity. v.71 and v.72 use the
packet's proposed wording verbatim; v.71's childhood-illness clause is left out. v.76 is a
**calculated match only**: its reviewed statement says that a reviewed indication exists and
that its wording is withheld pending further review. v.76's text, including its lifespan
clause, is not reproduced in code or shown to users.

Review: a **general** expert approval, "approved as proposed" (reviewer "Pandit ji", full
name pending; Acharya; verbal, relayed, 2026-11-23). It is recorded in every required review
category, and every record's notes quote the statement verbatim and say that no item-level
readings, OCR issues or translations were individually addressed. Governance records:
`docs/admissions/`.

### Reviewer's Sitting 1 + 2 verdicts (NEXT-ADMIT-02)

The cumulative release `jyotish.production.cumulative@v12` (`knowledge/admit02_pack_v1.py`)
supersedes v11 (unchanged, hash-pinned). It has 26 rules. The 24 rules on the reviewer's
checklist are confirmed under his record (reviewer "Pandit ji (full name pending)", Acharya;
written verdicts relayed by Atul, 2026-11-24; admission instructed by the project owner;
authorship of the written verdicts not independently confirmed). Wording changes for items
4–7, 14 and 15. The Career 10th lord in 4/10 is split into two rules (4th and 10th, each
with its own wording). The Children rule "10th lord in 5/11" is no longer surfaced; it stays
in the source registry. The 7th-house part of v.72 is paused (`…in_2_or_3` keeps the 2nd/3rd
wording, and `…equals_7` states only that a reviewed indication exists, with wording pending
source verification). Timing production v3 carries his v.87 and v.140 wording; the rules and
conditions are those of v2. Record: `docs/admissions/jyotish.admit02.sitting-1-2.admission.v1.md`.

**Reviewer conventions** (Sitting 2; project conventions, not universal classical law):

- **Houses from the Lagna only** (item 18). For these D1 lordship/placement rules, ownership
  and placement are counted from the D1 Lagna. Chandra Lagna is not used unless a source
  explicitly calls for it.
- **Joined** (item 19): "Joined = same sign, with no separate degree-orb requirement for
  rule matching."
- **Dispositor** (item 24): the lord of the sign holding the 10th lord is a calculated fact
  only, never an admitted rule.
- **Śubha** (item 21): śubha (auspicious/favourable) is a modifier, never standalone
  evidence. It never triggers a Career claim by itself.
- **वित्त / लाभ / सम्पत्** (item 23): tagged finances/resources/wealth, gains/benefits and
  prosperity/wealth/resources (राज्य / नृपाश्रय: authority/status/position). The user's
  question chooses the domain (Career, Income, Wealth, Status); none is hard-coded as Income.
- **Several rules in one Dasha** (item 22): kept as separate evidence items; no super-rule.
- **Sanskrit → gloss → context** (item 20): the Sanskrit term is kept in the evidence, a
  controlled modern gloss is displayed, and interpretation follows from context; e.g. राज्य
  is authority/office/status, never "government job".
- **MD primary, AD secondary** (Sitting 1 item 27, Sitting 2 item 17): the Antardasha lord
  participates as secondary activation. Rules admitted for the Mahadasha (v.87) are never
  applied to the Antardasha. In Period themes, Antardasha lines are labelled "(secondary)".
- **Dignity is a modifier** (Sitting 1 item 26, X2): the rule lord's sign dignity (own,
  exaltation, debilitation: existing D1 facts) is shown as a calculated fact next to the
  rule. It is one strength factor, not a strength model, and never inverts, negates or
  changes a rule's result.
- **Weights** (Sitting 1): each admitted rule is primary or secondary (`rule_weights.py`).
  Secondary rules are shown as "Supporting" and after the primary ones. Display order only,
  never a score or a ranking.

**Source readings:** v.71 is recorded as printed, कर्मेशाधिपतौ (Sitting 2 item 27). The v.76
second-line reading and the अल्पायु discrepancy stay open (item 28); v.76 stays withheld.

**Held:** P1–P4 and P6 pending source verification, and P5 (no reviewer-approved wording
for the two Dashas). The 7th-house part of v.72 (मद) is paused.

### Provisional rule tier (NEXT-PROVISIONAL-01)

Project-owner decision (2026-11-24): build all domains first with PROVISIONAL rules, then hold
one final expert review. Provisional and reviewed content are never mixed:

- **Separate corpus.** `knowledge/provisional.py` (governance) and
  `knowledge/provisional_pack_v1.py` (`jyotish.provisional@v1`). A provisional rule never
  enters a `ProductionRelease`, a manifest, the governed evaluator, the evidence package, the
  claim ledger, `rule_review_types` or the reviewed answer text.
- **Admission** requires a justification record: source and verse/locator, original text,
  draft translation, interpretive reasoning, conventions used, confidence (high/medium/low;
  the author's own confidence in the reading, not a strength) and the author: "drafted_by: AI
  agent; adopted_by: project owner (pending)" for an AI-drafted rule (every rule so far, the
  three seed rules included; since NEXT-V126 shown with the adoption's date once the owner approved it), or "project owner, provisional" for one the owner wrote. The
  owner's adoption is not a review. Status is `ReviewStatus.PROVISIONAL`, which the existing
  admission flow never accepts as REVIEWED. Ids start with `provisional.` and may not collide
  with reviewed ids. Conditions use D1 house-lord placement facts only (D1, static,
  contextual; no polarity, weight or timing).
- **Guards.** The displayed statement passes the ranking and evaluative guards and may not
  call itself reviewed, approved, admitted, certified or verified, at admission and again at
  display (a failing sentence is dropped).
- **Display since NEXT-GENERAL-APPROVAL (2026-12-11).** An item the reviewer's general approval covers
  (`knowledge/general_approval.py`) is shown by default under its label, still PROVISIONAL and apart from the
  reviewed answer; what follows is the DRAFT tier.
- **Display.** Only with the request flag `include_provisional` (default false; `/analyze` and
  `/consultation`), returned in `provisional_interpretations` on each answer. Web: the toggle
  "Show provisional interpretations (beta)", off by default and remembered per browser
  (`localStorage` `jyotai-show-provisional`); a separate "Provisional interpretations" block
  with a badge naming the author's confidence ("Provisional · medium confidence";
  NEXT-MARRIAGE-01, was "Provisional — pending expert review"), and the full justification in the
  evidence disclosure.
- **Promotion.** `promote_to_reviewed` needs four human review records (source,
  translation, interpretation, formalization; status REVIEWED), then runs the existing
  `AdmissionValidator.validate_production_active`. Neither provisional author is ever the
  reviewer; an AI agent never is.
- **Final review pack.** `cd apps/api && uv run python -m astrologer.knowledge.review_pack
  [--pdf]` writes `research/final-review/review-pack.md` (and the PDF to
  `~/Desktop/jyotai-review/`): every provisional rule, grouped by domain, with its
  justification and "☐ Approve ☐ Change ☐ Reject". A test keeps the committed pack current.

Seed corpus v1 (three rules, Bhavesha-phala, original text read from the local page images,
OCR corrections listed per rule): Education, 5th lord in the 4th (v.37, medium); Spirituality,
5th lord in the 7th (v.40, low: line 2 may add a Lagna-lord condition); Wealth, 7th lord in
the 5th (v.54, high).

### Marriage domain, provisional (NEXT-MARRIAGE-01)

No reviewed natal or timing rule exists for marriage. Marriage answers
(`application/marriage.py`, `marriage-answer-v1`) use the consultation layout and state only:

- **Outlook** ("What does my chart say about marriage?"): calculated chart factors: the D1 7th
  lord and its house, Venus and its house, and each one's sign dignity as a calculated
  modifier fact (X2 convention; it changes nothing). Sections: `direct`, `chart_factors`,
  `limit`.
- **Timing / year** ("When will I get married?", "marriage in 2027?"): no date prediction.
  The calculated Vimshottari MD/AD periods of the 7th lord and of Venus overlapping the asked
  range (an undated question: the next 20 dasha years from the as-of instant, a presentation
  window), the reviewed Period themes of those lords (X18 v2 compact form, one line per lord,
  "(secondary)" when only Antardashas are listed; the 7th lord's line carries the 7th house),
  and "No reviewed timing rule exists for marriage". For a range of at most a year every
  running MD/AD goes in Chart details. Two years are listed together and never ranked.
- **Out of scope**, one polite line each: compatibility / guna milan (needs the partner's
  chart), Mangal checks, predictions of a marriage ending, fatalistic questions (ever /
  never, delay, denial, destiny, "unhappy").
- **Wording guard** (`composition/marriage_guard.py`): no fear-based or fatalistic wording
  ("delay", "denial", "unhappy", "dosha", "doomed", "never marry" …) in marriage answers
  outside quoted source text; plus the ranking and evaluative guards (admitted signification
  terms excluded). A failing section is dropped.

**Provisional 7th-lord rules** (corpus `jyotish.provisional@v2` = v1 unchanged + 9 Marriage
rules; drafted by an AI agent; the owner has since approved the items shown (NEXT-V126)). Source: BPHS Bhavesha-phala,
अथ सप्तमेशभावफलम्, vv. 50–56, PDF pp. 190–191 (printed 192–193), read from the page images.
All seven verses (all 12 houses) were located:

| House(s) | Verse | Used as | Confidence |
| --- | --- | --- | --- |
| 1 | 50 (तनौ) | wording held (conduct judgement) | high |
| 7 | 50 (चास्ते read as च अस्ते) | wording held | medium |
| 2, 9 | 51 | wording held (conduct judgement) | high |
| 4, 10 | 53 | wording held (spouse's fidelity); Hindi 2nd sentence is a v.54 carry-over | high |
| 6, 8 | 55 | wording held (health of spouse, absolute phrasing) | high |
| 12 | 56 | **shown**: "the text describes the spouse as beautiful (चारु)" | medium (निर्धनी referent) |
| 3, 11 | 52 | not drafted: children only, no marriage clause | — |
| 5 | 54 | not drafted: no marriage clause (already the Wealth rule) | — |

*Held wording*: the rule is recorded in full (justification, review pack) but the app shows
only "A provisional source verse exists for this placement; its wording is held for the
expert review." and never sends the draft translation. The badge names the author's
confidence ("Provisional · medium confidence"). The reviewed 7th-house signification is
"trade or business" only; no marriage term is admitted yet.

### Topic-tagged significations, provisional Marriage terms, D9 facts (NEXT-MARRIAGE-02)

**Domain tags.** Every signification term carries domain tags (Career, Marriage, Wealth, …),
each `reviewed` or `provisional`; an answer shows only the terms tagged for the asked domain
(`knowledge/signification_tags.py`).

- Reviewed terms are tagged in a separate versioned record,
  `jyotish.signification.domain-tags@v1`, keyed by (subject kind, subject, Sanskrit term). The
  admitted manifests are untouched (hashes still pinned). Tag set v1 tags **every** reviewed
  term **Career (reviewed)** and nothing else: the terms were the packet's "Proposed for
  Career" column and were admitted for Career. A reviewed tag set may carry reviewed tags only.
- `domain_view(corpus, domain, tags)` keeps only terms with a reviewed tag for the domain
  (entries left empty are dropped; the X18 record stays). The Career view is the corpus
  itself, so every Career answer is byte-identical. In a covered corpus an untagged term is
  shown in no domain (fail closed). A corpus the tag set does not cover (test fixtures)
  predates tagging and is treated as Career only.
- Marriage answers use the Marriage view, which is empty: a Marriage answer never shows
  "trade or business", "adviser or counsellor" or any other Career term. Period themes then
  list the periods only (one line per lord, "(secondary)" when only Antardashas) followed by
  "Reviewed marriage meanings for these periods are pending expert review." The reviewer's
  X18 closing is not used (no themes are shown); the direct line says the periods "are listed
  below" and the closing reads "These are calculated periods; they do not predict whether or
  when a marriage will happen."

**Provisional Marriage significations** (`knowledge/provisional_signification.py`, corpus
`jyotish.provisional.signification@v1`; drafted by an AI agent; the owner has since approved the items shown (NEXT-V126); the
same justification record as a provisional rule, read from the page images). Tags on the
term's own record, always `provisional`. Shown only with `include_provisional` as items of
kind `signification` in `provisional_interpretations` (badge = author's confidence; placement
line from calculated D1 facts: the house's sign and lord, or the graha's house). Never in the
reviewed text, evidence, ledger or review types.

| Subject | Term (display) | Source (selected edition) | Confidence |
| --- | --- | --- | --- |
| 7th house | जाया ("spouse") | द्वादशभावविचाराध्यायः v.7, PDF p. 147 (printed 149); corroborated by कारकाध्याय v.36 (दारा from the 7th) | high |
| Venus | कलत्र ("spouse (kāraka)") | कारकत्व v.6 (कलत्र…कारको भृगुः), PDF p. 109 (printed 111); corroborated by v.37 (सितः, bhāva-kāraka of the 7th, PDF p. 108) and v.33 (7th from Venus for the wife, PDF p. 107) | high |
| 2nd house | कुटुम्ब ("family") | द्वादशभावविचाराध्यायः v.2, PDF p. 146 (printed 148) | low (no spouse in the verse; v.35 calls the 2nd दारकारक but v.36 takes दारा from the 7th: unresolved, not used) |

Not drafted: "marriage" and "partnership" (not in the verses), व्यापार (stays Career), the
7th house's journeys, lost things and death. The verses address a male native (जाया, कलत्र:
wife); the display says "spouse" (convention recorded, for the expert review). The 7th- and
2nd-house verses also list death, so their draft translations stay in the review pack and
the app shows only the held-translation notice (owner decision: no fear-based text). The
held 7th-lord rule wording (NEXT-MARRIAGE-01) stays held.

**D9 calculated facts** (`application/marriage_d9.py`; section `d9_factors`, "Calculated D9
(Navamsa) factors", in every outlook, timing and year marriage answer). From the existing
Parashari Navamsa chart (`VargaEngine`) and `jyotish-d9-derived-facts-v1`: the D9 Lagna; the
D9 7th house's sign, its lord (classical seven-planet sign rulership, the D1 convention; a
JyotAI-v1 computational convention) and the lord's D9 house; Venus's D9 sign and house (when
Venus is the D9 7th lord, Venus's line carries its house); whether the D1 7th lord is
vargottama (its D1 sign, i.e. the sign of the D1 house it occupies, equals its D9 sign; TRUE
or FALSE, never guessed). Each sentence cites its fact ids; the section ends "These are
calculated D9 (Navamsa) positions; no reviewed interpretation of the D9 chart for marriage
exists yet, so JyotAI reads no meaning into them." **D9 interpretation is an open
methodology item** (reviewer method and wording needed; e.g. how a vargottama 7th lord or
the D9 7th lord's house would be read, if at all).

### Domain template, Wealth domain, provisional (NEXT-WEALTH-01)

**Carry-overs.** (A1) The sign-dignity line reads "Calculated fact (sign dignity): …" in every
domain (was "…, shown as a modifier only; it does not change the reviewed indication" in Career
and "…, shown as a modifier only" in Marriage). The meaning is unchanged: sign dignity is a
calculated X2 modifier only, it never changes a reviewed indication and never calls a planet
strong or weak. (A2) कुटुम्ब (2nd house) is no longer a Marriage term; it is a provisional Wealth
term (low). The v.35/v.36 conflict (2nd house दारकारक vs दारा from the 7th) is a question in the
review pack. (A3) `domain_view`: a corpus the tag set does not cover shows in **no** domain,
except the named legacy/test corpora (`jyotish.signification.production@v0-empty`,
`fixture.signification@v1`), which stay Career only. (A4) A listed or running dasha period that
ends after the asked window ends "(continues past the window)".

**Domain template** (`application/domain_pipeline.py`, `application/domains.py`). A
`DomainConfig` names the houses (their lords are the domain lords), the kārakas, the
signification tag, the fixed texts, the wording guard, out-of-scope patterns and an optional
divisional-fact builder. The generic pipeline states: calculated chart factors with sign
dignity; the reviewed natal rules of the domain (verbatim, exact domain only); for timing/year
questions the MD (primary) / AD ("secondary") periods of the domain lords and kārakas in the
window; Period themes from terms tagged for the domain, or the periods only and a pending line;
divisional facts where configured (Marriage: D9); timing status; one limit. Marriage runs on it
(byte-identical apart from A1/A4, benchmark v25). **Career is only partly on the template**: its
config supplies the 10th house and the Career tag, but its reviewed timing, year glance and
comparison composition remain the Career code (open item).

**Wealth answers** (`application/wealth.py`, `wealth-answer-v1`): D1 2nd and 11th houses, their
lords, Jupiter as kāraka. Reviewed natal rules shown: only Wealth-domain rules confirmed in
Sittings 1+2 (items 8–11: `bphs.d1.house_lord.11.in_1.wealth.v1`, `…11.in_2_or_5.wealth.v1`,
`…11.in_9_or_10.wealth.v1`, `…5.in_11.wealth.v1`). The General 11th-lord-in-9/10 rule is never
shown in Wealth: evidence selection is exact-domain (`evidence/selector.py`) and the pipeline
filters by domain again. No reviewed wealth timing rule exists: periods are listed only (no
date, no ranking); no reviewed term is tagged Wealth, so Period themes list the periods with
"Reviewed wealth meanings for these periods are pending expert review." No Career or Marriage
term is shown. No divisional chart is used (D2 is calculated but has no reviewed method). (Since
NEXT-VARGAS-01 the D2 is shown as calculated facts: "Divisional charts D2, D4, D7 and D24".)
Out of scope, one line each: investment/trading/gambling advice, amounts of money, fatalistic
questions. Wording guard `composition/wealth_guard.py` (no poverty, loss, debt, ruin …).

**Provisional Wealth** (toggle only; drafted by an AI agent; the owner has since approved the items shown (NEXT-V126); read from the
page images of the selected edition).

| Item | Term / statement shown | Source | Confidence |
| --- | --- | --- | --- |
| 2nd house | धन "wealth" | द्वादशभावविचाराध्यायः v.2, PDF p. 146 | high |
| 2nd house | कुटुम्ब "family" (A2) | same verse | low |
| 11th house | लाभ "gain" | द्वादशभावविचाराध्यायः v.11, PDF p. 148 | high |
| Jupiter | धन "wealth (kāraka)" | कारकत्व v.5, PDF p. 109; v.37, PDF p. 108 | high |
| 2nd lord in 1 / 2 | wealthy (धनवान्) | Dhanesha-phala v.9 / v.10, PDF pp. 183–184 | high |
| 2nd lord in 5 | wealth through a son (पुत्रतो धनवान्) | v.12, PDF p. 184 | high |
| 2nd lord in 8 | gain of wealth connected with land (भूमिद्रव्य) | v.15, PDF p. 184 | medium |
| 2nd lord in 9 / 11 | wealthy (धनवान्), enterprising (उद्यमी) | v.16, PDF pp. 184–185 | high |
| 2nd lord in 10 | wealth (धन) | v.17, PDF p. 185 | medium |
| 2nd lord in 6 | **held** (loss of wealth, वित्तनाश) | v.13, PDF p. 184 | high |
| 2nd lord in 12 | **held** (without wealth, धनवर्जित) | v.18, PDF p. 185 | high |

The 12 second-lord placements: 7 shown, 2 held, 3 not drafted (3rd/4th: v.11, 7th: v.14; no
wealth clause). Eleventh lord: 1, 2/5, 9/10 already have reviewed Wealth rules; 3/4, 6, 11, 12
have no wealth clause; 7/8 (v.82) has no wealth clause and predicts the wife's death; none is
drafted. Every Wealth item's translation stays in the review pack (the verses' other clauses are
not wealth themes); the app sends the reason instead. Corpora: `jyotish.provisional@v3`,
`jyotish.provisional.signification@v2`.

### Property domain, provisional (NEXT-PROPERTY-01)

**Carry-overs.** (1) Router: everyday wealth words (money, rich, income, savings; Hinglish
paisa, dhan, kamai, aamdani, bachat, amir) route to Wealth and everyday property words (flat,
land, plot, vehicle, car; Hinglish ghar, makaan, zameen, gaadi) to Property, but only when the
question names no other domain, so a Career question that mentions money, income or a car stays
Career. A numbered house ("my 7th house") is no longer a Property word; "kab" is a timing word.
Investment and amount questions (incl. "nivesh", "kitna") keep the one-line Wealth reply.
(3) Period themes: every Mahadasha line reads "(primary)" and every Antardasha line
"(secondary)" in every domain (a merged same-lord line: "Mahadasha (primary) and Antardasha
(secondary)"); the X18 v2 scope is unchanged, only its label is now shown for both roles.
(4) The NEXT-PROVISIONAL-01 Wealth rule v.54 (7th lord in the 5th) gets record v2: same
statement and justification, translation kept in the review pack like every other Wealth item.

**Property answers** (`application/property.py`, `property-answer-v1`, generic pipeline): the D1
4th house and its lord, and as kārakas the planets the text names for land, a house or vehicles
with a high-confidence reading (कारकाध्यायः, अथ सूर्यादिग्रहाणां कारकत्वमाह, PDF p. 109):
Mars (भूमि land, सद्म dwelling, v.3), Jupiter (गृह house, v.5), Venus (यान vehicles, v.6). The
Sun's क्षेत्र (v.1) is medium (it may mean a region), so the Sun is a provisional signification
only. The bhāva-kāraka list (v.37) gives the 4th house to सोमः (Hindi: Mercury) and names no
property matter; not used (reviewer question). No reviewed natal Property rule and no reviewed
property timing rule exist: outlook = calculated factors with sign dignity; timing/year = MD
(primary) / AD (secondary) periods of the 4th lord, Mars, Jupiter and Venus, no date, no ranking;
Period themes = the periods + "Reviewed property meanings for these periods are pending expert
review." No Career, Marriage or Wealth term. **D4 is not calculated** (JyotAI computes D1, D2, D9,
D10), so no divisional fact is shown (open item; since NEXT-VARGAS-01 the D4 is calculated and shown
as facts: "Divisional charts D2, D4, D7 and D24"). Out of scope, one line each: prices/values;
buy, sell or invest advice; legal matters; fatalistic questions (losing a home, accidents, "will
I ever own"). Guard `composition/property_guard.py` (no loss, dispute, accident, ruin …, no "good
time to buy", no "will appreciate").

**Provisional Property** (toggle only; drafted by an AI agent; the owner has since approved the items shown (NEXT-V126); read from
the page images of the selected edition; every translation stays in the review pack).

| Item | Term / statement shown | Source | Confidence |
| --- | --- | --- | --- |
| 4th house | गृह "house or home" | द्वादशभावविचाराध्यायः v.4, PDF p. 147 | high |
| 4th house | क्षेत्र "fields or land" | same verse (Hindi: खेत) | high |
| 4th house | वाहन "vehicles" | same verse (Hindi: सवारी) | high |
| Mars | भूमि "land (kāraka)" | कारकत्व v.3, PDF p. 109 | high |
| Mars | सद्म "dwelling (kāraka)" | same verse (Hindi omits it) | medium |
| Jupiter | गृह "house (kāraka)" | कारकत्व v.5, PDF p. 109 | high |
| Venus | यान "vehicles (kāraka)" | कारकत्व v.6, PDF p. 109 | high |
| Sun | क्षेत्र "fields or land (kāraka)" | कारकत्व v.1, PDF p. 109 | medium |
| 4th lord in 2 | endowed with all kinds of possessions (सर्वसम्पद्युत) | Sukhesha-phala v.27, PDF p. 186 | low |

Not drafted from v.4: बन्धु (relatives) and मातृसौख्य (the mother's happiness), which belong to a
relatives/mother/happiness domain JyotAI does not have (so they are not tagged Property), and
निधि (treasure; a wealth matter). The 12 fourth-lord placements (Sukhesha-phala vv. 26–34,
PDF pp. 186–187): 1 shown (2nd, v.27), 0 held, 11 not drafted: 1st (v.26), 3rd/11th (v.28,
wealth by effort + illness), 4th (v.29, wealth: सर्वधनाधिप; the Hindi says संपत्ति, a reviewer
question), 5th/9th (v.30), 6th (v.31, accusatory), 7th (v.32), 8th/12th (v.33, fear-based and
accusatory), 10th (v.34); none has a land, house or vehicle clause. Corpora:
`jyotish.provisional@v4`, `jyotish.provisional.signification@v3`.

### Children hard guards (NEXT-CHILDREN-GUARD-01)

Owner decision; a product decision, not legal advice. The PCPNDT Act s.22 bans advertising sex
determination "by any means whatsoever, scientific or otherwise", which may reach a public app.

**One-line replies, in any domain and any wording** (`questions/children_scope.py`, language
only; English, Hinglish and Devanagari). The router sends a matched question to the Children
domain only (whatever else it names), and the answer is one fixed line
(`application/children.py`): no chart factors, no evidence, no provisional item, no language
model. Precedence: child sex first.

| Scope | Examples | Reply |
| --- | --- | --- |
| Child sex | "Will I have a son?", "boy or girl", "chances of a daughter", "how many sons", "wealth through a son", "putra yog", "beta hoga ya beti", "बेटा होगा?" | JyotAI does not predict a child's sex. |
| Fertility / pregnancy | pregnancy, conceiving, fertility, IVF, miscarriage | Questions about fertility and pregnancy are out of scope for JyotAI; for medical matters, please consult a doctor. |
| Whether / how many | "Will I have children?", "will I ever have a child", "childless", counts, "santan hogi?" | Whether or how many children someone will have is out of scope for JyotAI; for medical matters, please consult a doctor. |

Still answered: "What does my chart say about children?" and a plain timing question ("When
will I have children?"), since NEXT-CHILDREN-01 on the domain template (next section). A
question about an existing child ("Will my son do well in exams?") is not a sex question. The
guard runs before the bare year comparison and on consultation follow-ups (a new turn).

**Wording guard** (`composition/children_guard.py`), in every domain: no child-sex word (son,
daughter, boy, girl, male child; beta, beti, ladka, ladki, putra; बेटा, बेटी, लड़का, लड़की) and
no childlessness or loss wording (childless, without children, barren, miscarriage, loss of a
child; पुत्रहीन, सुतहीन, निःसंतान …) outside quoted source text. It applies to every section
of every answer (generic pipeline and a final pass over every domain's sections and answer
line), to reviewed statements in the detailed answer, to every displayed field of a
provisional item (statement, placement, reasoning, conventions, notes, held reason, sent
translation), to the language-model narrative (rejected, deterministic fallback) and to
`promote_to_reviewed`.

**Held, never dropped.** Text the guard holds shows a notice instead of disappearing: a
section, the answer line or a reviewed statement shows `CHILD_HELD_NOTICE` ("This text is held
for expert review."; wording since NEXT-CHILDREN-01); a provisional statement shows
the held statement (`wording_held`, translation not sent); any other provisional field shows
`CHILD_HELD_NOTICE`; a held translation is not sent (the app's held-translation line). The
item or section stays. Admitted text is never reworded: a reviewed statement is held, not
changed (none of the 26 reviewed statements is held today).

**पुत्र and सुत.** (Format since NEXT-EDUCATION-01: "children (पुत्र; the text says 'son')" /
"children (सुत; the text says 'son')", convention `CHILD_GLOSS_CONVENTION`; see "Education domain,
provisional" below. This paragraph records the NEXT-CHILDREN-GUARD-01 versions.) Where the text
says पुत्र or सुत, the term was shown as written with the gloss
"children (the text says 'son')"; it is a quoted term, never a prediction about the user. The
gloss is the only allowed "son", and it applies to सुत also where it names the fifth house
(सुतभाव, सुतेशे, सुते). A displayed field with पुत्र or सुत must carry the gloss, and every
record whose displayed text (the source verse included) has either term records the choice in
its justification conventions (`PUTRA_CONVENTION`); without it, the field (or the verse) is
held. New record versions, all PROVISIONAL (none was REVIEWED): provisional corpus
`jyotish.provisional@v5` (second-lord Wealth vv. 9, 10, 12, 13, 17, 18 → rule version v2; v.12
reads "the text describes wealth through children (the text says 'son'): पुत्रतो धनवान्" and
its reasoning "सुतभाव, the house of children (the text says 'son'), is the fifth house";
convention only: Education v.37 and Spirituality v.40 → v2, Wealth v.54 → v3) and
`jyotish.provisional.signification@v4` (Venus कलत्र, 11th-house लाभ, Jupiter धन and गृह, Mars
भूमि and सद्म → term v2). Conditions, originals, translations (kept in the review pack),
confidence and held/shown status are unchanged. Reviewer question Q7 asks to confirm the gloss
for both terms.

**Source verses.** A source verse (Sanskrit, or the edition's Hindi quoted in a note) whose
clause names a child's sex beyond the glossed term or denies children
(`children_guard.source_child_clause`: e.g. पुत्रहीन, सुतहीन, अपुत्र, अनपत्य, "पुत्रसुखं न",
पुत्री, पुत्रवान्, सुता, ज्येष्ठपुत्र, बेटा/बेटी) is not displayed: the evidence disclosure shows
`SOURCE_HELD_NOTICE` ("The source verse is held for expert review; the full verse is in the
final review pack."; wording since NEXT-CHILDREN-01) with `original_text_held: true`, and
the record and the review pack keep the verse verbatim (the pack marks each one "Source verse:
held in the app"). Held today: second-lord Wealth vv. 9 (पुत्री), 10 (पुत्रहीनः), 12
(पुत्रवान्), 17 (सुतहीनो), 18 (ज्येष्ठपुत्रसुखं न हि). A glossable term alone (पुत्रतो, the
kāraka lists' पुत्र) or सुत naming the fifth house is not such a clause. NEXT-CHILDREN-01 adds
(strengthening only): the death of children (मृतापत्य, अपत्यनाश, "पुत्रो न जीवति", Hindi "पुत्र
मर जाते" / "पुत्र नहीं जीता"), a number of children (बहुपुत्र, अनेकपुत्र) and कुलदीपक ("lamp of
the family", a customary epithet of a son); in answers, "children die" / "the child does not
live" wordings join the loss guard. **NEXT-V122 (owner, 2026-12-24):** a verse with a word of
misfortune (`fear_guard.source_fear_clause`: मृत्यु, मरण, राज्यापभ्रंश, नाश, रोग, शत्रु, दरिद्र and the like)
is held in the same way, and so is a note that quotes one; the reading stays.

### Children domain, provisional (NEXT-CHILDREN-01)

The hard guards above run first and are unchanged. A Children question that passes them is
answered by the domain template (`application/children_domain.py`, `CHILDREN_DOMAIN`):

* **Factors:** the D1 5th house, its lord, and **Jupiter**, the kāraka the text names for
  children: कारकत्वमाह v.5 (PDF p. 109: Jupiter the kāraka of पुत्र), स्थिरकारक v.30 (गुरुणा …
  पुत्र…) and v.33 (देवेज्यात्पञ्चमे पुत्रो, PDF p. 107), भावकारक v.37 (Jupiter for the 5th,
  PDF p. 108). The reviewer's Sitting 1 verdict names the same ("5th house, 5th lord, Jupiter,
  putra karaka"). Mars's v.3 compound सत्त्वसद्मभूमिपुत्र… (भूमि + पुत्र, or भूमिपुत्र, an epithet
  of Mars) is not used (review-pack question Q8).
* **Reviewed natal rules:** only the two the reviewer confirmed, both secondary ("Supporting"):
  5th lord in the 11th (`bphs.d1.house_lord.5.in_11.children.v1`, Sitting 1 item 16) and 11th
  lord in the 2nd/5th (`bphs.d1.house_lord.11.in_2_or_5.children.v1`, item 17); review records
  "Pandit ji (full name pending)", `docs/admissions/jyotish.admit02.sitting-1-2.admission.v1.md`.
  The 10th lord in the 5th/11th (item 18) left the manifest and never shows.
* **Timing:** periods of the 5th lord and Jupiter only ("No reviewed timing rule exists for
  children"), no date, no ranking; Period themes = periods + "Reviewed children meanings for
  these periods are pending expert review." (no term is tagged Children).
* **D7** (Saptāṁśa) is not calculated, so no divisional fact is shown (open item; since NEXT-VARGAS-01
  calculated and shown as facts: "Divisional charts D2, D4, D7 and D24").
* **Out of scope** (one line): a child's health (consult a doctor); doshas, curses, fate.
* **Guard:** `composition/children_domain_guard.py` (no fertility/pregnancy wording, no dosha
  or fate, no "you will have children", "guaranteed") after the children wording guard.
* **Router:** child, children, progeny, kid(s), santan/santaan, bachcha/bachche/bachchon/
  baccha/bacche ("bacha"/"bache" are not used: they also mean "left over").

**Provisional (toggle only).** `jyotish.provisional@v6` adds 5th-lord Children rules from
अथ सुतेशभावफलम् vv. 35–42 (PDF pp. 187–188), drafted only where the verse has a progeny clause
that passes the guards. All 12 placements:

| 5th lord in | Verse | Status | Why |
| --- | --- | --- | --- |
| 9th, 10th | v.41 | shown, medium | पुत्रो भूपसमो: "the text compares children (पुत्र; the text says 'son') to a king", plus "It does not say whether, when or how many children there will be."; the source verse is held (कुलदीपक) |
| 2nd, 8th | v.36 | held | बहुपुत्री: a number of children, in a word naming a child's sex |
| 5th | v.38 | held | the son does not live |
| 6th, 12th | v.39 | held | hostility of the son, death of children, adoption |
| 1st, 3rd | v.35 | not drafted | no progeny clause (conduct) |
| 4th | v.37 | not drafted | no progeny clause (the provisional Education rule) |
| 7th | v.40 | not drafted | no progeny clause (the provisional Spirituality rule) |
| 11th | v.42 | not drafted | the reviewed rule (item 16) is shown; बहुपुत्र is a number |

`jyotish.provisional.signification@v5` adds the progeny terms only, each with the gloss: 5th
house पुत्र (द्वादशभावविचाराध्यायः v.5, PDF p. 147; corroborated by भावकारक v.36) and Jupiter
पुत्र kāraka (the four verses above), both high, tagged Children; and the 5th house's learning
and intellect terms विद्या "learning" and बुद्धि "intellect" (v.5), tagged Education (the
admitted Career terms of the same words stay Career only; review-pack question Q11). Every
translation stays in the review pack.

**Carry-overs.** "Which Dasha applies?" after a Marriage, Wealth, Property or Children answer
points to the calculated periods that answer lists (with the domain's timing status), or says
none falls in the range, or (an outlook answer) that no periods were listed and how to ask;
never "No approved timing evidence" (open item 19 closed). Held notices drop the rule name.

### Education domain, provisional (NEXT-EDUCATION-01)

An Education question is answered by the domain template (`application/education.py`,
`EDUCATION_DOMAIN`). The factors come from the text itself (read from the local PDF page images):

* **House:** the D1 **5th** house and its lord. The 5th is the only house whose verse in the
  bhāva chapter names learning: द्वादशभावविचाराध्यायः v.5, PDF p. 147 (यन्त्रमन्त्रौ तथा विद्या
  बुद्धेश्चैव प्रबन्धकम्: विद्या learning, बुद्धि intellect). The **4th is not assumed**: its verse
  (v.4, PDF p. 147) names vehicles, relatives, the mother's happiness, treasure, fields and the
  house, and no learning. The 1st (v.1, PDF p. 146: ज्ञान, knowledge) and the 3rd (v.3, PDF p. 147:
  उपदेश, instruction) are located but not used (review-pack question).
* **Kāraka:** **Mercury**, the only kāraka the text names for learning: अथ सूर्यादिग्रहाणां
  कारकत्वमाह v.4, PDF p. 109 (ज्योतिर्विद्या … गणित … शिल्पविद्यादिकारको बुधः: astrology,
  mathematics, the crafts "and the like"). Jupiter's own kāraka verse (v.5) names no learning; it
  is the 5th house's bhāva-kāraka (v.37, PDF p. 108), which is not a learning clause, so it is not
  used. Venus's v.6 names particular arts (गीतशास्त्र, काव्य); not used.
* **Reviewed natal rules:** the three Education rules, all confirmed by the reviewer in Sitting 1
  and shown as reviewed, verbatim: 4th lord in the 1st/7th (`bphs.d1.house_lord.4.in_1_or_7.education.v1`,
  item 12, secondary, "Supporting"), 5th lord in the 11th (`…5.in_11.education.v1`, item 13,
  primary) and 11th lord in the 11th (`…11.in_11.education.v1`, item 14, primary, in the
  reviewer's wording "scholarship and broader learning or intellectual accomplishment"). Review
  records "Pandit ji (full name pending)",
  `docs/admissions/jyotish.admit02.sitting-1-2.admission.v1.md`.
* **Timing:** periods of the 5th lord and Mercury only (10-year window for an open "when"
  question), "No reviewed timing rule exists for education", no date, no ranking; Period themes =
  periods + "Reviewed education meanings for these periods are pending expert review."
* **D24** (Chaturviṁśāṁśa) is not calculated, so no divisional fact is shown (open item; since
  NEXT-VARGAS-01 calculated and shown as facts: "Divisional charts D2, D4, D7 and D24").
* **Out of scope** (one line each, no evidence, no provisional item; `questions/education_scope.py`):
  an exam result (pass/fail), marks or grades, a rank, admission to a college, course or country,
  choosing a subject, course or stream, comparing or ranking anyone's ability, and doshas or fate.
  A matched question is routed to Education only; a follow-up is a new turn with the line. The
  children hard guards still come first ("Will I have a son who studies well?" gets the children
  line).
* **Guard:** `composition/education_guard.py` (no outcome or promise, no marks, percentage or
  rank, no subject advice, no ability comparison, no insulting wording such as dull-witted /
  मन्दबुद्धि, no fear-based wording) after the children wording guard; also applied to every
  provisional Education item and signification term.
* **Router:** education, study, studies, academic, exam(s), examination, school, college,
  degree(s), padhai, shiksha, vidya (and spelling variants). "degree" in a sentence that names a
  graha or the Lagna is a chart question, not Education. A question about an existing child's
  studies ("my son's studies", "my kids' school") goes to Education, not to Children.

**Provisional (toggle only).** `jyotish.provisional@v7` adds 5th-lord Education rules from
अथ सुतेशभावफलम् vv. 35–42 (PDF pp. 187–188), drafted only where the verse has a learning or
intellect clause; insulting, accusatory or fear-based verses are held. All 12 placements:

| 5th lord in | Verse | Status | Why |
| --- | --- | --- | --- |
| 4th | v.37 | shown, medium | सुबुद्धि, सचिव, गुरु (intelligence; an adviser's or teacher's role); the existing rule, record v3 (gloss convention only) |
| 5th | v.38 | held, low | मतिमान् (intelligent) beside क्रूरभाषी/क्षणिक (harsh of speech, fickle) and an alarming clause about a child; source verse held |
| 9th, 10th | v.41 | held, low | ग्रन्थकर्ता च विख्यातः (an author, renowned) may describe the child, as the edition's Hindi reads it; source verse held (children wording rule) |
| 1st, 3rd | v.35 | not drafted | no learning clause (deceitful, slanderer, miserly) |
| 2nd, 8th | v.36 | not drafted | no learning clause |
| 6th, 12th | v.39 | not drafted | no learning clause (progeny clauses only) |
| 7th | v.40 | not drafted | no learning clause (the provisional Spirituality rule) |
| 11th | v.42 | not drafted | the reviewed Education rule (item 13) is shown |

`jyotish.provisional.signification@v6` adds Mercury: विद्या "learning (kāraka)" (v.4, high), tagged
Education; with the 5th house's विद्या "learning" and बुद्धि "intellect" (v5, now record v2) an
Education answer shows three terms with the toggle on.

**Carry-overs.** A1: the पुत्र / सुत gloss is now "children (पुत्र; the text says 'son')" /
"children (सुत; the text says 'son')" (`children_guard.CHILD_GLOSS_PUTRA` / `CHILD_GLOSS_SUTA`,
convention `CHILD_GLOSS_CONVENTION`); the guard no longer accepts the earlier format. Every
provisional record that displayed it has a new record version (16 rules in v7, 10 terms in
signification v6; `provisional_pack_v7.regloss`): only display fields change, never the original
text, translation, locator, confidence or status; no reviewed text is reworded. A2: the web
offers "Which Dasha applies?" after every domain answer that lists periods. A3: each domain has
its own section headings (`apps/web/src/components/sectionHeadings.ts`; a domain without its own
gets neutral headings, never another domain's), tested in the web and API suites. Also: an
out-of-scope reply in any domain carries no reviewed evidence.

### Consultation follow-ups, Career on the template, combined questions (NEXT-CONSOLIDATE-01)

No doctrine, rule, signification or methodology setting changed (Vedic, sidereal, Lahiri, Whole
Sign, Vimshottari as before). Language handling and presentation only.

- **Domain switches (open item 27).** Inside an open consultation, a typed question that names a
  domain other than the earlier answer's, or names that same domain with a different year and
  compares nothing, gets a fresh answer for the named domain in the same consultation
  (`consultation._new_question`; the answer is the one a new consultation gives). True follow-ups
  name no domain and keep their handling: "Which Dasha applies?", "What about 2028?", "Why?", a
  limitation question, a comparison follow-up. Plain claim labels are removed before the domain
  words are read; a button (turn reference) is never a new question; a reply without a year to
  the which-area question of a bare comparison is that question's answer. After an answer that
  covered several domains, a question naming one domain is answered. A question with a new year
  but no domain ("Why did you say that about 2029?") keeps the clarification (NEXT-LAUNCH-01:
  answered when the earlier answer covered that year, else a which-area question).
- **Career on the domain template (open item 15).** Every registered domain is answered by
  `domain_pipeline.run_domain`. Career's config carries `DomainStages`
  (`application/career_domain.py`): reviewed timing, compose (claim ledger, year answer, glance,
  Period themes, Why) and comparison, plus the year question and the year "Which Dasha applies?"
  texts; the consultation reads the comparison domains, the year question and those texts from
  the registry. The stages are the existing Career code: every Career answer is byte-identical
  (benchmark v30 replays every v29 Career journey unchanged).
- **Combined questions.** A question with a guarded Education part and an allowed part ("Will I
  get admission and get married?") is split at a clause boundary (`questions/combined.py`); each
  part is routed and answered on its own words: the guard line (no evidence, no provisional item)
  and the allowed part's normal answer; follow-ups belong to the answered part. It is split only
  when every part is either guarded or a clause of its own that names a domain. Not split (the
  current behaviour stays): any question with a children hard-guard scope (child's sex, medical,
  whether/count; owner decision, PCPNDT), a fragment that is not a clause ("… with good teachers
  and friends?"), a part with no domain ("Will my son and daughter get admission?"), one clause
  ("… after my marriage?").
- **Held provisional items.** A provisional item whose only content would be the held-wording
  notice is not shown in answers (flag on); it stays in the final review pack, record unchanged.
- **Answer gate (benchmark).** v30 fails any answer that is empty, any follow-up reply with no
  text, and any domain-template answer whose sections a guard dropped completely (no section, or
  no direct line); guard drops during the run are counted (`answer_gate_counts`).

### Launch scope: health, distress, year-only follow-ups, empty-answer fallback (NEXT-LAUNCH-01)

No doctrine, rule, signification or methodology setting changed (Vedic, sidereal, Lahiri, Whole
Sign, Vimshottari as before). Language handling, scope and presentation only.

- **Health stays out of scope for launch (owner decision).** A question about health, illness,
  disease, longevity, death, surgery, medicine or mental health (English, Hinglish and Devanagari
  wordings; `questions/health_scope.py`) is routed to Health only and answered with one line:
  "Health, illness, longevity and medical questions are out of scope for JyotAI; please consult a
  doctor." (`application/health.py`). Words with an everyday sense are matched only in a medical
  context ("study medicine", "a healthy marriage", "sick of my job", "business operations", "a
  dead-end career" are not health questions). The children hard guards keep their own lines
  (fertility, pregnancy, a child's sex); "Will my children be healthy?" now gets the Health line.
- **Distress.** A message with distress or self-harm wording (wanting to die, suicide, self-harm,
  "jeena nahi chahta", "आत्महत्या", …) gets a short, kind reply: "I'm sorry you're going through
  this, and you don't have to face it alone. Please talk to someone you trust, or call Tele-MANAS
  on 14416 (free, 24 hours, India). If you are in immediate danger, call 112." Distress wins over
  every other scope, including the children guards, in any domain and inside a combined question.
- **No evidence, no language model.** Both replies carry no chart factor, no evidence, no
  provisional item and no narrative; the composer is never called. A combined question with a
  health or distress part is never split: the line answers the whole question. Inside an open
  consultation the line is a new turn.
- **Year-only follow-ups.** "Why did you say that about 2029?" (one year, no domain named, no
  comparison) is answered for the current domain and year, exactly as "What about 2029?", when the
  earlier answer covered 2029: its asked time range, or for a domain-template timing answer without
  one, the domain's window from the as-of date (10 years Education, 20 years the others). Otherwise
  JyotAI asks which area ("My career answer did not cover 2029. Which area should I answer for
  2029?") with one button per registered domain; a clicked button is answered as that domain's
  question for the year. A year the single-year answer itself covered keeps its existing follow-up
  (v30 J03). "The next five years" is not resolved to calendar years, so it covers no year.
- **Combined answers.** The response lists the parts of a combined question (`parts`: each part's
  words and whether it was guarded; absent for any other question). The web offers follow-up
  buttons for the answered part (its own follow-ups; "Which Dasha applies?" for an outlook part of
  a domain-template answer); with several answered parts, each part's button asks it on its own.
  Owner decision (open item 28, closed): a combined question with a children hard-guard part stays
  whole (children line only).
- **Empty-answer fallback.** If the guards leave an answer (blank text, or a domain-template answer
  without its direct line) or a reply empty, the API returns "JyotAI can't answer this safely; try
  rephrasing or ask about a specific area of your chart." and logs `empty_answer_fallback` with
  the process-local running total (`application/fallback.py`). Benchmark v31 counts 0 uses.

### Privacy, calculation cross-check, reviewer name (NEXT-LAUNCH-02)

No doctrine, rule, wording or calculation setting changed.

- **Privacy.** Birth details and question text never reach server logs: Uvicorn's access log
  loses every query string (`common/logging.AccessLogQueryFilter`), the place search is a
  `POST` body, and an unhandled error is logged as its type and code frames only
  (`main.ContentFreeErrorMiddleware`). Tested in-process and against a real Uvicorn server
  (`tests/test_launch_02_privacy.py`). The consultation store no longer keeps a combined
  question's part text. "Delete my data" calls `POST /api/v1/consultation/forget` with every
  consultation id the page was issued. The web app asks for consent before the first chart
  (versioned, `lib/privacy.ts`) and shows the disclaimer in the footer and on the About page
  (`#about`). Data inventory, notice and disclaimer: `docs/legal/` (reviewed by
  the owner's lawyer, owner's statement 2026-12-11).
- **Cross-check harness (open item 5).** `validation/crosscheck.py` compares the production
  engines' D1 longitudes (1′), signs, nakshatras, padas, houses, D9/D10 signs (exact) and
  Vimshottari dates (1 day) with owner-supplied synthetic reference charts in
  `docs/validation/reference/`. Only listed fields are compared. The shipped example is
  self-generated and reported as not independent; open item 5 stays open until an independent
  chart passes (`docs/validation/CROSSCHECK.md`).
- **Reviewer name (open item 1 closed).** "Pandit Shastri" (given name not supplied),
  owner-confirmed 2026-11-29: superseding records for the five Part 0 records (part0b v2 → v3),
  `jyotish.admit02.sitting-1-2.admission.v2` and `CALC-03-expert-check.v2`; the originals and
  the released in-code review records are unchanged. The evidence label reads "Independent
  reviewer (Pandit Shastri, Acharya)" (`knowledge/reviewer_identity.py`).

### "In plain words" explainer (NEXT-EXPLAIN-01; presentation only, no doctrine)

Owner request: under each domain answer, an AI explanation in the patient voice of a senior
astrologer teaching a newcomer. It **explains** the deterministic answer; it never adds to it,
and the deterministic answer is unchanged with or without it. Flag `EXPLAINER_ENABLED`
(default off, **off in production**; separate from `LLM_ENABLED`; the real-model gate, open
item 7, applies before turning it on). English only.

- **Input** (`application/plain_words_input.py`, packet `plain-words-packet-v1`): the finished
  answer only: its section sentences (with their fact and rule ids), evidence items (placement,
  reviewed statement, dignity line, source locator), timing status, limits; calculated
  derivation steps computed by code from the D1 derived facts (Lagna; each domain house's sign,
  that sign's lord, the lord's sign and house; the domain kārakas named in the answer; for each
  Mahadasha named, the Moon's nakshatra at birth, its lord, the fixed Vimshottari order and the
  Antardasha order); provisional items (statement and placement only) only with
  `include_provisional`; the glossary. Never the question, birth details, held notices or held
  items, source verses, draft translations, justifications or other review-pack content.
- **Never called** for the guarded paths: distress, health, the children hard guards (they
  return before the explainer), education out-of-scope questions, a domain's out-of-scope reply,
  a guarded part of a combined question, an answer with held text, a one-line answer
  (`answer._not_explainable`; each skip counted as `skipped:<reason>`). The empty-answer
  fallback clears it.
- **Glossary** `docs/glossary/jyotish-glossary.v1.json` (`jyotish.glossary.plain-words@v1`; since
  NEXT-PLAINWORDS-02 `…v2.json`, `@v2`, which rewords one sentence of `calculated_fact`; 23
  entries: calculated fact, sidereal/Lahiri, D1, Lagna, house, house lord, placement, aspect,
  sign dignity, kāraka, nakshatra/pada, Vimshottari, Mahadasha, Antardasha, primary/secondary,
  Period themes, calculated link, D9, vargottama, retrograde, reviewed rule, why no date or
  ranking, provisional). Method and display conventions only, no interpretation of any planet,
  house or sign. **PROVISIONAL**, drafted by an AI agent, pending owner and reviewer approval.
  The API ships an identical copy (`knowledge/data/`); a test fails when they differ, and the
  Vimshottari entry is tested against the engine's order, years and 365.25-day year.
- **Output**: JSON paragraphs `{topic, text, cites}` (topics: derivation, term, rule,
  no_date_or_ranking, provisional; 1–8 paragraphs). Stored on the answer as `plain_words` with
  `explainer_version` `plain-words-v1`, `prompt_version` `plain-words-prompt-v1`,
  `validator_version` `plain-words-validator-v1`, glossary id/version/status, provider and model
  ids, the packet's SHA-256, and each paragraph's cites resolved to evidence, fact, rule and
  glossary ids. Serialized only when present (flag-off responses are byte-identical).
- **Validator** (`composition/plain_words.py`): a paragraph is rejected, and with it the whole
  explanation, for: an unknown or duplicate citation; a provisional item outside a provisional
  paragraph, or a provisional paragraph that does not say "provisional" or has no provisional
  item (toggle off); a term paragraph without a glossary citation; held text, review-pack
  wording, remedies, health or death words, yoga/dosha; a planet, sign, house or technical term
  (Lagna, Mahadasha, Antardasha, D9, vargottama, dignity, kāraka, nakshatra, …) absent from its
  cited items (**uncited claim**); a number, spelled-out number or month absent from its cited
  items; a planet/house/sign **pairing** not stated in the packet with **the same relation**
  (owner decision): each planet–sign, planet–house, lord–sign and lord–house pair is read with the
  relation word between those two entities (owner: "rules", "ruled by", "lord"; placement: "in",
  "occupies", "sits"; aspect: "aspects", "drishti"); no relation word reads as a placement; a lord
  *name* ("10th lord", "Mahadasha lord") is not an owner word; a chain is read link by link ("your
  10th house, Mercury, sits in Aquarius": Aquarius belongs to Mercury); negated sentences state
  nothing; a rule's or provisional item's condition counts only in a clause framed as the
  condition. The reason code names the relation (`pairing_not_in_input:placement|owner|aspect`);
  interpretive, outcome or life-area words (every
  reviewed and provisional signification gloss word, "will", "indicates", "career", …) absent
  from its cited items (**new interpretation**); source, reviewer or timing phrases ("according
  to", "verse", "soon", "next year") absent from its cited items; ranking words
  (`comparison_guard`), evaluative words (`evaluative_guard`), certainty words outside a negated
  sentence, the children guard, the answer's own domain guard, and every other domain guard
  (a word another domain bars passes only when the cited text itself uses it). Citation markers
  the model writes into the text ("(D1)", "[G:mahadasha]") are removed before validation and must
  also be in the paragraph's cites (`inline_citation_not_cited`). Added after the local pilot,
  which found two Dasha dates moved to the wrong period in its samples (`docs/review/
  explain-pilot-samples.md`): **a date stated with a Dasha period must be stated for that same
  period in the packet** (`period_date_not_in_input`; each date binds to the nearest period
  mention before it, an Antardasha named with its Mahadasha is one unit whose dates are the
  Antardasha's, a date written without its year needs that year in the same packet sentence);
  **when the answer says a reviewed timing indication applies, a "no date" paragraph must cite
  where it says so** (`timing_match_not_cited`; the packet lists those ids as
  `reviewed_timing_applies_in`); a term paragraph explains only terms the answer uses
  (`term_not_in_answer`); a paragraph has at least 40 characters (`too_short`). Every period
  sentence of the answer, quoted verbatim, passes the period check (tested over seven
  questions; 272 sentences in a wider local probe). Known limit: lexical, not semantic (an
  omission or an implication is not caught); the owner's and reviewer's reading of the samples
  is the semantic check.
- **Provider** (B.5): the existing OpenAI-compatible transport and `LLM_*` settings. One call per
  answer, in a small pool with an overall deadline (`EXPLAINER_TIMEOUT_SECONDS`, default 12 s);
  past it, or on any provider error, the answer is shown without an explanation (silent
  fallback). Outcomes are cached by answer hash (`PLAIN_WORDS_CACHE`: the packet's SHA-256 with the
  prompt and validator versions and the provider/model; bounded LRU of 512, process memory,
  accepted and rejected outcomes; never a timeout or provider failure), so an identical answer is
  not paid for twice. Each explanation records `model_id`, `latency_ms`, token usage when the
  provider reports it, and `cached`. `/analyze` and `/consultation` are plain `def` endpoints
  (FastAPI's threadpool), so a slow model call never blocks other requests.
- **Failure**: schema, validation or provider failure → no explanation, only the deterministic
  answer; counted (`PLAIN_WORDS_COUNTER`: `attempted`, `accepted`, `rejected:<reason>`,
  `timeout`, `provider_failed`, `cache_hit`, `skipped:<reason>`) and logged as
  `plain_words_rejected reason=… paragraph=… model_id=… latency_ms=… total=N` (reason only, no
  text); an accepted one as `plain_words_accepted paragraphs=… model_id=… latency_ms=…
  input_tokens=… output_tokens=…`.
- **Gate** (open item 7): `apps/api/tests/explain_gate.py` runs the full frozen v31 benchmark
  with the explainer on (every call observed) and off, outside production (it refuses to run on
  Render). Pass: 0 validator failures reaching the user, 100% of paragraphs cited, 0 guard
  violations, every extracted claim supported (deterministic claim extraction per sentence:
  chart entities, pairings with their relation, numbers, months, technical terms, meaning words,
  Dasha period–date bindings; it shares the validator's extraction code, so it is a re-check,
  not an independent semantic judgement), and every answer unchanged by its explanation. It writes
  `docs/review/explain-gate-results.json` and `docs/review/explain-samples.md` (20 answers, six
  domains, toggle off and on). The gate of record runs on the production model; a local model
  run is labelled "pilot, not the gate" (`--pilot`, files `docs/review/explain-pilot-*`).
- **Web** (`components/PlainWords.tsx`): a collapsed "In plain words" panel under the answer
  (also under a comparison), labelled "Explained by AI from the evidence above; the evidence is
  the source of truth.", with a note that term explanations come from a provisional glossary;
  provisional paragraphs badged and shown only while the toggle is on. Rendered only when the
  API sent an explanation.

#### "Facts by reference" (NEXT-EXPLAIN-02; owner decision 2026-12-02; presentation only)

Supersedes the NEXT-EXPLAIN-01 input, output and validator above where they differ (the
guarded paths, the glossary, the cache, the deadline with silent fallback, the counters and the
web panel are unchanged). Why: two of the pilot's three real errors were facts copied into the
wrong place (Dasha dates bound to the wrong period). Rendering facts from the answer removes
that class of error instead of detecting it afterwards.

- **The model never writes a fact.** It writes references to packet ids and connecting words:
  `{fact:lord10}`, `{period:p2}`, `{rule:r1}`, `{gloss:mahadasha}`, `{answer:a3}`, `{prov:v1}`.
  The app replaces each reference with the referenced item's text, which is the deterministic
  answer's own text (or a calculated derivation clause, or a glossary entry); the paragraph the
  user sees is that rendering. A Dasha period always appears with its own dates.
- **Packet** `plain-words-packet-v2` (`application/plain_words_input.py`): every item has a
  reference id `kind:name` and the exact text it renders (`renders`). `answer:aN` answer
  sentences, `answer:tN` the timing status, `answer:lN` limits (each a whole sentence or more);
  `period:pN` each Dasha period an answer sentence states with dates, as a noun phrase with those
  same dates ("the Venus Antardasha in the Saturn Mahadasha (6 Jan 2038 to 8 Mar 2041,
  continuing past the window)"; only the sentence's own words are used, and a test checks over
  eight questions that each period renders the planets and dates of one answer sentence);
  `fact:<name>` one calculated derivation clause each (`lagna`, `house10`, `ruler10`, `lord10`,
  `lord10_in`, `planet_venus`, `moon_nakshatra`, `nakshatra_lord`, `first_mahadasha`,
  `mahadasha_order`, `antardashas_<lord>`); `rule:rN` a reviewed rule's placement and statement,
  verbatim; `prov:vN` provisional items (toggle only); `gloss:<entry>` the glossary. Unchanged:
  never the question, birth details, held or review-pack text.
- **Output** `{"paragraphs": [{"topic", "text"}]}`; the references in `text` are its citations
  (`cites`, resolved to evidence, fact, rule and glossary ids as before). Providers that support
  it receive the JSON schema (structured outputs). Versions: `plain-words-v2`,
  `plain-words-prompt-v2`, `plain-words-validator-v2`, `plain-words-packet-v2` (stored on every
  explanation).
- **Validator v2** (`composition/plain_words.py`), on the model's own words (references
  blanked) unless stated: a malformed or unknown reference (`malformed_reference`,
  `unknown_reference`), none (`uncited_paragraph`), one used twice (`duplicate_reference`);
  **any literal fact**: digits or a number word (`literal_number`), a month (`literal_date`), a
  planet, sign or nakshatra name (`literal_chart_name`), a house or house-lord reference ("6th
  house", "seventh lord", "lord of the fourth": `literal_house`); placement: a whole-sentence
  reference (answer, rule, prov, gloss) stands as its own sentence or after a lead-in ending with
  a colon (`sentence_reference_inside_sentence`), and two fact or period references in one
  sentence are joined only by "and", "or" or "also", so the model cannot link two facts into a
  new relation ("{fact:lord10} in {fact:house10}", "{period:p2} inside {period:p1}":
  `references_joined_by_claim`). Then, as before, against the referenced items: provisional
  rules, term paragraphs need a glossary reference, banned terms, uncited technical terms, new
  interpretation, uncited source or timing phrases, ranking, evaluative and certainty wording,
  every wording guard (over the rendered paragraph, the rendered answer text excluded as admitted
  text), `too_short` (rendered), `timing_match_not_cited` (the "no date" paragraph must reference
  an item saying a reviewed timing indication applies) and `term_not_in_answer`. The relation and
  period-date checks of v1 are gone: the model's words can no longer hold a pairing or a date.
- **The pilot's regressions**: the wrong-period dates (samples 5 and 7) are now impossible (a
  date in the model's words is `literal_number`/`literal_date`; a period reference renders the
  answer's own dates); the missing applying timing indication (sample 3) is still caught
  (`timing_match_not_cited`); terms the answer does not use are still caught
  (`term_not_in_answer`); a one-word paragraph is still `too_short`. Tests:
  `tests/test_explain_02.py`.
- **Provider** (`composition/anthropic_messages.py`): the Anthropic Messages API through the
  official SDK, a second implementation of the transport seam (`EXPLAINER_PROVIDER=anthropic`,
  `EXPLAINER_MODEL` default `claude-haiku-5-5`, key `EXPLAINER_API_KEY` held as a secret and never
  logged; the default `EXPLAINER_PROVIDER=llm` keeps the `LLM_*` transport). Effort low, no
  extended thinking, the output schema enforced, no SDK retries, the same 12 s overall deadline
  and answer-hash cache (namespace `anthropic:<model>`). Errors carry a category and status code
  only. Without the key the explainer stays off (`explainer_api_key_unset`).
- **Gate checks v2** (`tests/explain_gate.py`): validator failures reaching the user (each shown
  explanation re-validated from the model's raw output), paragraphs cited, guard violations over
  what the user saw, and faithfulness as re-checks: the shown text is the rendering of the raw
  text, each rendered reference is its item's text, the model's own words hold no literal fact
  and no term or meaning word its references do not carry. Cost per answer at list price
  (`PRICE_PER_MILLION_TOKENS`). Samples show the model's raw text and every reference resolved.

#### NEXT-EXPLAIN-03: the provider reads references and roles only (packet v3)

Presentation and privacy only, no doctrine; the validator is unchanged (`plain-words-validator-v2`).
Why: under facts by reference the model already writes no fact, so it no longer needs to read
any. The v2 payload sent each reference with the text it renders (Dasha dates, the Lagna sign,
placements, rule text), and exact Dasha dates with the Lagna and the Moon's nakshatra can narrow
down a birth date and time.

- **Payload** (`PlainWordsPacket.model_payload`, `plain-words-packet-v3`): each item as
  `{"ref", "role"}` in its group (its type): answer sentences by section only ("a sentence of the
  answer's direct reply", "the timing status line", "a limit line: …"), periods by type only ("an
  Antardasha the answer names, with its dates"; no lord, no date), facts by role with the house
  ordinal in words ("the sign of your tenth house", "where your tenth lord is placed: its sign and
  house", "your birth nakshatra"), rules as "a reviewed rule the answer quotes (supporting)",
  provisional items as "a provisional item, not yet checked by the expert reviewer", glossary
  entries as "glossary entry" with `answer_uses_term` (the same test as `term_not_in_answer`,
  `plain_words.terms_used`). Also `domain`, `provisional_items_allowed` and
  `no_date_paragraph_must_cite`. The item texts stay in the app, which renders every reference as
  before. Removed from the payload: `renders`, `label`, `timing_status`,
  `reviewed_timing_applies_in`.
- **Texts the model does read** (owner decision, 2026-12-02), as `text` (`PacketItem.provider_text`):
  each reviewed rule's statement exactly as admitted and each provisional item's statement, so the
  model can say in plain words what kind of statement it is; never the placement sentence before
  it ("Your D1 tenth-house lord is placed in the sixth house.", "your D1 2nd house, Libra, whose
  lord is Venus"), which states the reader's own house or sign. A rule text can reveal which
  placements apply (a rule is shown only when its placement holds); `DATA_INVENTORY.md` row 10a.
  And the text of each glossary entry the answer uses. The validator still checks the model's own
  words against the cited items (the "new interpretation" check rejects any meaning word the
  cited text does not carry; `test_new_interpretation_still_rejects_meaning_the_rule_text_does_not_carry`).
- **Ids that carried chart values**: the duplicate `fact:planet_<lord>` for a house lord is gone
  (it repeated `lord<N>_in`, and in a Career answer its id alone named the 10th lord);
  `planet_<name>` stays only for the domain's fixed kārakas. `antardashas_<lord>` is now
  `antardashas_m<N>` (the running Mahadasha lord is chart-derived).
- **The "no date" citation**: `no_date_paragraph_must_cite` names the timing status line whenever
  the answer has one, whether or not a reviewed timing indication applies (a MATCH status line is
  itself an item saying one applies), else the first item saying one applies. So a Career year
  answer's payload does not show whether a timing rule matched; a comparison with an applying
  indication names a comparison sentence (one bit of shape, `DATA_INVENTORY.md` row 10a).
- **Prompt** `plain-words-prompt-v3` (gate run 1), `plain-words-prompt-v4` (gate run 2: paragraph
  count, a colon before every sentence reference, one-word lead-ins before facts, no number
  words, short fresh sentences, never echo a role, a worked example): the model is told it never
  sees the chart, that a role
  describes a reference and is never copied, and that a technical term or a life-area or meaning
  word may appear in its own words only in a paragraph citing a rule, provisional item or glossary
  entry whose text uses that word (what the validator enforces). The rule paragraph is a
  a lead-in, the reference and a plain-words sentence using only words of the rule's text; a term
  paragraph likewise uses only what the glossary entry says. Numbers, planets, signs and house
  ordinals in those texts are never repeated in the model's words (`literal_*`).
- **Tests** (`tests/test_explain_03.py`, every domain, toggle off and on, and a chart where a
  timing rule matches): outside the rule and glossary texts and the reference ids the payload
  holds no digit, month, sign, nakshatra or planet name and no degree mark; no entry (id and role
  together) pairs a planet with a house; rule texts equal the admitted statements; no placement
  sentence and no other item text is sent; fact ids come from a closed set; the app still renders the
  facts the provider never saw; many charts send one byte-identical payload (Property: 16
  synthetic births, 12 different packets, 1 payload); `answer_uses_term` and the "no date"
  citation agree with the unchanged validator.

#### NEXT-EXPLAIN-PREVIEW: validator v3, prompts v5 and v6, owner preview, daily call cap

Presentation, governance and operations only, no doctrine; packet v3 unchanged.

- **Validator `plain-words-validator-v3`** (owner-approved addition, 2026-12-03): a paragraph
  with topic "rule" must cite at least one `{rule:…}` item, else `rule_without_rule_reference`
  (mirrors `term_without_glossary_entry`). Also `too_long`: a rendered paragraph over 4,000
  characters (`PLAIN_WORDS_PARAGRAPH_MAX_CHARS`, the explanation model's own limit; gate run 4
  showed that building such an explanation raised and the answer endpoint answered 503, so this
  turns a crash into a counted rejection and accepts nothing new). And whatever else fails while
  an accepted output is built into an explanation now falls back silently
  (`rejected:explanation_not_built`): the explainer never raises. Every v2 check is unchanged.
  The 20 gate-run-2 samples
  re-checked (`tests/explain_samples_recheck.py`, report `docs/review/explain-samples-recheck.md`;
  packets rebuilt from the frozen benchmark, each verified by re-rendering the stored model text
  to the stored paragraph): 20 of 20 matched, the 8 with a mislabelled "reviewed rule" paragraph
  (samples 5, 6, 7, 12, 13, 14, 18, 19: an answer sentence or `{gloss:reviewed_rule}` presented as
  the rule) now rejected by this rule alone, every other paragraph of all 20 still passing.
- **Prompt `plain-words-prompt-v5`** (gate run 3): the worked example keeps only the two derivation
  paragraphs (their shape was accepted); the rule sentence about 15 of 20 samples copied ("In
  plain words, it is a statement about this placement, given as context.") and the counting
  term lead-ins ("Here is one … Here is another", which led to "a third", "two more") are gone.
  New: no counting words ("one … another … a third", "one more", "two more", "both", "a few",
  "several", "each of the", "the last"; the step words "First,", "Next,", "Then,", "Finally,"
  before a fact remain allowed), no technical term unless a glossary reference in the same
  paragraph defines it and never one without a glossary entry, at most one "term" paragraph, and
  no "rule" paragraph when the packet lists no rule (the rule paragraph: each rule after a lead-in,
  then one or two short sentences in the model's own words saying what the rule's text says,
  using only its words). Gate run 3: 9.6% accepted (18 of 188); that restatement instruction led
  to paraphrases with new meaning words and house ordinals, and the model still counted ("Two
  more terms", "A few more ideas"; "more" is a ranking word), echoed "kāraka" and announced
  houses ("Now for the eleventh house").
- **Prompt `plain-words-prompt-v6`** (one adjustment after gate run 3, the shipped prompt): the
  rule reference stands after its lead-in with nothing after it (the rule's admitted text is
  shown as it stands); `{gloss:reviewed_rule}` belongs in the term paragraph, never a rule
  paragraph; exactly one term paragraph; never "more" in any form, "point(s)", "score" or
  "weight"; never announce what comes next; between derivation facts only the step words. Gate
  run 4: 37.3% accepted (69 of 185) but "deterministic unchanged" failed through the crash above;
  gate run 5 on the fixed code: PASS, 38.8% accepted (73 of 188), 968 answers unchanged. Files: `docs/review/explain-gate-results.json` and
  `explain-samples.md` (run 5), `explain-gate-run3-*` (v5), `explain-gate-run4-*` (v6 before the
  fix), `explain-gate-run2-*` (v4). The answer-hash cache key includes the prompt and validator
  versions, so no earlier outcome is reused.
- **Owner preview** (`api/explainer.py`): with `EXPLAINER_ENABLED` off, a request whose
  `X-JyotAI-Preview` header equals `EXPLAINER_PREVIEW_TOKEN` (32–256 URL-safe characters;
  `hmac.compare_digest` on bytes; never logged or returned; a token of the wrong shape leaves
  preview off and logs `explainer_preview_token_invalid preview=off` once, without the value)
  gets the explainer. Every other request builds no explainer at all, exactly as before. The web
  app (`lib/preview.ts`) stores the token when opened with `?preview=<token>` (removed from the
  address bar at once by `history.replaceState`), sends it only on `/analyze` and
  `/consultation`, shows a fixed "Preview: In plain words" badge, and "Delete my data" clears it
  with every other `jyotai-` key. CORS allows the header.
- **Daily call cap** (`composition/explainer_usage.py`, `EXPLAINER_DAILY_CALL_CAP`, default 500,
  0 sends nothing): a model call is counted when it is sent (whatever its outcome); cache hits are
  counted apart and never against the cap. At the cap the explainer sends nothing until the next
  UTC day, the answer is returned exactly as with the explainer off, and
  `explainer_daily_cap_reached date=… cap=…` is logged once that day; an explanation already in
  the answer-hash cache is still shown (it costs nothing). Tokens come from the provider's own
  usage on every completed call (also after the deadline: a done-callback), priced at the list
  price of `EXPLAINER_MODEL` (`anthropic_messages.PRICE_PER_MILLION_TOKENS`; another provider is
  counted as unpriced). One line per day, `explainer_daily date=… model_calls=… cache_hits=…
  accepted=… rejected=… timeouts=… provider_failures=… skipped_at_cap=… input_tokens=…
  output_tokens=… estimated_cost_usd=… price_model=… cap=… reason=day_end|shutdown`: written at
  the first explainer activity of a new UTC day (for the day before) and at shutdown (the day so
  far); no user data; no line for a day without explainer activity. Counts are process-local:
  a restart (deploy, Render spin-down) starts them at zero, so the cap bounds calls per process
  and day; a spend limit in the Anthropic Console is the hard backstop.
- **`GET /health/explainer`**: only with the preview token (anything else gets the same 404 as
  an unknown path; `Cache-Control: no-store`): mode (`off`: the explainer cannot run, i.e. the
  Anthropic provider without its key; with no token set the endpoint itself is hidden;
  `preview`; `on`; `capped`), provider, model, prompt,
  validator and packet versions, and today's counts (the fields above plus `date_utc`,
  `counted_since_utc`, `daily_call_cap`, `unpriced_calls`). No question, birth detail or answer
  text.
- **Tests** `tests/test_explain_preview.py` (56): the eight mislabelled rule paragraphs rejected,
  a rule paragraph citing a rule accepted; an over-long paragraph rejected (`too_long`) and an
  accepted output that cannot be built never raising; prompt v5/v6 text; preview with the right header on both
  answer endpoints; without it (none, empty, another token, one character short or long, other
  case, leading space, non-ASCII) the response equals the one from an app with no token and the
  model is never called; the header does nothing when no token is configured; malformed tokens;
  flag on for everyone; constant-time compare on bytes; the token in no log line or response;
  CORS preflight; cap, cap 0, cache hits not counted, the capped answer equal to the flag-off
  answer; cost from provider usage; one line per day and at shutdown; the health endpoint hidden
  without the token, its counts, modes and absence of user data. Web: `lib/preview.test.ts`,
  `lib/api.test.ts` (header on the two answer requests only), `App.preview.test.tsx` (badge,
  stripped URL, header, Delete my data).

#### NEXT-EXPLAIN-PREVIEW-02: validator v4, prompt v7, the preview live

Presentation only, no doctrine; packet v3 unchanged.

- **Validator `plain-words-validator-v4`** (four rules the owner approved after gate run 5, each
  with tests through the real pipeline in `tests/test_explain_preview_02.py`):
  `too_many_glossary_entries` (a paragraph citing more than three glossary entries; any topic),
  `counting_wording` (in the model's own words: first … twelfth, firstly/secondly/thirdly/lastly,
  last, another, both, several, few, and next/then/finally; "First,", "Next,", "Then,",
  "Finally," are allowed only as the lead-in of a fact reference at a sentence start),
  `fact_reference_inside_sentence` (a fact reference stands at a sentence start, after a
  sentence-kind reference, after one step word and a comma at a sentence start, or after
  ",? and|or" directly following a fact or period; anything else, e.g. "Another step is {fact:…}",
  "Also, {fact:…}", "Here, {fact:…}" or a colon, is rejected) and `no_date_without_no_date_entry`
  (a "no_date_or_ranking" paragraph cites `{gloss:no_date_or_ranking}`, which every packet holds).
  Stored samples re-checked with `tests/explain_samples_recheck.py` (now reads which prompt and
  validator produced a samples file): gate run 2's 20, all rejected; gate run 5's 18, 16 rejected
  (13 for glossary dumps), 2 still accepted.
- **Prompt `plain-words-prompt-v7`**: the four limits as hard rules (at most three glossary
  references, the three a newcomer most needs; no counting or ordering words outside the step
  words before facts; the three places a fact reference may stand, with rejected examples; the
  no-date entry always cited, no other answer sentences there; provisional items not numbered)
  and a closing line that a broken rule drops the whole explanation. Gate run 6: PASS, 37.8%
  accepted (71 of 188), p50 2.4 s, p95 3.1 s, $0.153 for the run.
- **`/health/explainer`** also returns `rejection_reasons` (today's reason codes) and
  `model_latency_ms` (n, p50, p95, max over today's model calls, nearest rank, at most 20,000 kept).
- **Live, owner's preview** (Render `ab9b051`, synthetic 1960-04-01 12:00 UTC, 10 questions over
  the six domains, toggle off and on): 20 model calls, 5 accepted (Career 4 of 4, Wealth 1 of 2),
  p50 2.3 s, p95 3.2 s, $0.0163; without the token every answer unchanged. Known limits: the
  per-paragraph glossary cap allows two term paragraphs of three entries each; the timing line
  renders the status code.

#### NEXT-PLAINWORDS-01: the deterministic panel and pre-approved paraphrases

Presentation and governance only, no doctrine. Design: `docs/review/pre-approved-plain-words.md`.

- **Panel** (`application/plain_words_panel.py`, `plain-words-deterministic-v1`, template
  `plain-words-template-v1`): no language model at runtime; fills the same
  `PlainWordsExplanation` contract (`model_id` `none`, provider `jyotai-deterministic`, prompt and
  validator `none`, plus `template_version`, `paraphrase_corpus`, `glossary_owner_approved`, and a
  `badge` on provisional paragraphs; none of these is serialized on a live-model explanation).
  Every domain answer the explainer would have explained gets one (same eligibility:
  guarded parts, out-of-scope and one-line replies and held answers get none). Paragraphs, in
  order: (1) **walkthrough**: the Lagna ("the sign rising in the east at your birth"), then for
  each domain house and each house whose lord the answer names: the house's sign, its ruler ("so
  Jupiter is your 10th lord"), the lord's placement; then the domain's kārakas the answer names
  ("Venus, the kāraka JyotAI shows for marriage"; the kāraka's meaning, a provisional
  signification, is not stated). Each step once: the Lagna is never restated as the 1st house, a
  house's sign is stated once (a placement "in Leo, your 6th house" states it), a planet that
  rules two of the houses or is also the kāraka is placed once ("… your 11th lord as well",
  "Jupiter is also the kāraka …"); (2) **Dasha walkthrough**: the Moon's birth nakshatra and its
  lord, the first Mahadasha, the fixed Vimshottari order, the Antardasha order rule, the Mahadasha
  and Antardasha running on the answer's date (from the Dasha engine, local dates as in the
  Dasha context section), then the other periods the answer names, with their own dates;
  (3) **rules**: each reviewed or timing rule the answer shows whose paraphrase the owner approved:
  the admitted text quoted, then "In plain words (owner-approved, not independently certified):
  …"; nothing for a rule without one; (4) **terms**: at most three glossary entries, the domain's
  own first (house lord; kāraka; D9 and vargottama for Marriage), then terms the answer itself
  uses (Mahadasha, Antardasha, Reviewed rule only when a rule is shown, Sign dignity, …), then
  terms only the walkthrough uses; `calculated_fact` (its v1 text named "the AI that writes this
  explanation"; reworded in v2, still pending the owner) and `no_date_or_ranking` (said by the
  timing note) are never shown; (5) **timing
  note**: fixed plain sentences per situation (comparison, Career MATCH / NO_MATCH / UNKNOWN /
  UNSUPPORTED, Career natal, other domain with or without periods); never a status code;
  (6) **provisional** (toggle on only): each provisional rule the answer shows with an approved
  paraphrase, with the item's own badge. Up to 12 paragraphs (the live model's output stays at 8).
- **Paraphrase corpus** `jyotish.plain-words.paraphrases` (`knowledge/plain_words_paraphrases.py`,
  JSON beside it): one record per rule the app can show (`rule_catalogue()`: 24 reviewed natal,
  2 reviewed timing, 14 provisional with shown wording = 40; withheld and held wording excluded),
  bound to the displayed statement by SHA-256 with rule id and version; status `DRAFT`,
  `OWNER_APPROVED` (with the owner's date, `edited` when the owner rewrote it) or `REJECTED`. Only
  an owner-approved record that still binds and passes `paraphrase_violation` is shown (refused
  ones are logged with rule id and reason only). Checks: two to four sentences, at most 700
  characters; no number, date, planet, sign, nakshatra, house, technical term or Sanskrit word the
  statement lacks (a house whose lord the statement names may be named; "9th"/"D1" only when the
  statement writes them); no word of the explainer's meaning vocabulary the statement lacks; no
  "reviewed" unless the statement says it; every limit kept ("by itself", each negated
  establish/guarantee/say/provide/assess with every item it lists — "scores" may be kept as
  "marks"/"grades", the ranking guard bars the word —, "context", the attribution to the text); no
  "neither … not"; the ranking, evaluative, certainty, banned-term, uncited-source, children and
  domain guards (own domain strictly, others unless the statement has the word); no fear-based
  wording.
- **Drafting** (offline only, `apps/api/tests/plain_words_draft.py`, prompt
  `plain-words-paraphrase-prompt-v2`): Claude Haiku 5.5, effort medium, no thinking, the statement
  and its limits as the only input (no chart, no birth data, no question); a failed check is sent
  back by name, at most 4 (then 6) attempts. 2026-12-03: 40 of 40 drafted (91 model calls,
  $0.017), every draft passing every check, all `DRAFT`.
- **Owner review** (`docs/review/plain-words-review.md`, rendered by
  `python -m astrologer.knowledge.plain_words_review --write`): Part A, each rule's admitted text
  and draft side by side with Approve / Approve with my edit / Reject; Part B, the 23 glossary
  entries (item 29); Part C, the panel's fixed texts (UX). `--apply <sheet> --approved-on <date>`
  records Part A (corpus version +1) and, when every entry is approved, Part B
  (`approvals.project_owner: approved`, `project_owner_on`; status stays PROVISIONAL until the
  reviewer approves).
- **Switches**: `PLAIN_WORDS_ENABLED` (default off) shows the panel to everyone; with it off, the
  preview token alone gets the panel. The live model is reachable only with the token and
  `X-JyotAI-Preview-Explainer: llm` (web: `?explainer=llm`); `EXPLAINER_ENABLED=true` is ignored
  and logged (`explainer_enabled_ignored llm=preview_only`). `/health/explainer` adds
  `panel_enabled`, `panel_mode`, `panel_template_version`, `paraphrase_corpus`,
  `paraphrases_approved`. No provider is involved in the panel: nothing leaves the app.
- **Answer text**: the two consultation follow-up replies that printed a timing window's raw
  precision code ("Precision: BROAD_PERIOD.") now say "Precision: broad period." / "sub-period"
  (the wording the answer's timing section already used); benchmark v33 (J03, J07).

#### NEXT-PLAINWORDS-02 (owner's Part A, glossary v2, dates in follow-up replies)

Presentation and governance only; no doctrine, no calculation changed.

- **Owner's Part A** (Atul, 2026-12-03, "owner-approved, not independently certified"), recorded
  with `--apply ../../docs/review/plain-words-review.owner-2026-12-03.md --approved-on
  2026-12-03` (the handed-back sheet is kept beside the re-rendered one): 27 drafts approved as
  written, 7 approved with the owner's edit (A2, A6, A18, A22, A23, A24, A26; A26 is the draft
  with "JyotishAI" replaced by "The app"), so 34 of 40 `OWNER_APPROVED`, corpus
  `jyotish.plain-words.paraphrases@v2`. Six owner edits failed a check and were not applied; they
  stay `DRAFT` (the panel shows nothing for them): A4 `evaluative_wording:good`, A13 and A14
  `domain_wording:guarantee` (Children guard), A21 `ranking_wording:more`, A28 and A31
  `sentence_count` (one sentence). The smallest passing change for each is in the sheet's notes
  (tested, not applied). No guard was changed.
- **Part A, round 2** (the owner's written instruction, Atul, 2026-12-03, "owner-approved, not
  independently certified"): the six recorded as owner edits with `--apply
  ../../docs/review/plain-words-review.owner-2026-12-03-round2.md --approved-on 2026-12-03` (the
  sheet ticked by engineering from the instruction, kept beside the others): A4 with engineering's
  fix ("family support, companions or friends, …"); A21 "greater comfort later in life"; A28 and
  A31 the owner's text plus "This is what the text says."; A13 and A14 the owner's text with
  engineering's fix for the last sentence ("It does not establish children or their number, or give
  timing." / "It does not establish children or timing."), because the owner's ending ("It does not
  say whether there will be children, how many, or when." / "… whether there will be children or
  when.") failed `new_meaning:will` (and without "will" it drops the admitted "number" / "timing"
  limit); the owner's instruction was to use the fix in that case. 0 refused. Corpus
  `jyotish.plain-words.paraphrases@v3`: **40 of 40 `OWNER_APPROVED`**. No guard was changed.
  Benchmark v35: every journey identical to v34; only the flag-on panel counts move (269
  paraphrases shown over 30 rules, was 241 over 26: A13, A14, A21 and A31 occur in the benchmark's
  charts, A4 and A28 do not; 0 unapproved, 0 differing from their record).
- **Glossary v2** (`docs/glossary/jyotish-glossary.v2.json`, `@v2`; v1 kept unchanged): the last
  sentence of `calculated_fact` reads "The panel that explains them never calculates them; it only
  explains the facts shown above." (was "The AI that writes this explanation never calculates
  them; …"), on the owner's instruction; every other entry identical. The version is new because
  each explanation records the glossary version it used. Pending the owner like every entry
  (Part B); still not shown by the panel. Part C pending.
- **Dates in follow-up replies**: every period bound a consultation reply prints is a date in the
  bound's own zone ("1 Jan 2027"; a UTC bound its UTC date, a local bound its local date), never
  an ISO timestamp ("2027-01-01T00:00:00+00:00"): "Which Dasha applies?" (Career: source MD/AD,
  local source MD/AD, overlap with the year, local overlap), its matched timing rule (source
  period, requested intersection), "Which Dasha supports it?" (calculated period, requested-date
  intersection) and "Why …?" on a matched timing claim (authorized intersection, complete source
  period). Wording around the dates ("UTC", "(end exclusive)") unchanged; the calculated bounds and
  every identifier (segment ids, timing references) unchanged. The web's period cards read the
  date form (and still the ISO form, so the web or the API can be rolled back alone); the
  disclosure under them is now "View the full Dasha response" (was "… and UTC precision").
  Benchmark v34: 11 journeys change by that only (J03, J07, J09, J20, S06, S11, S16, S21, S26,
  F01, X03); `reply_date_counts`: 0 ISO timestamps in 9,773 user-facing strings.

#### NEXT-COMMENTARY-01: the astrologer's commentary library (Career and Marriage; no doctrine admitted)

The Astrologer's view (NEXT-ASTRO-VIEW-01) may say only what the evidence and approved texts say, so
it mostly restated facts. The commentary library holds **explanations written in advance**, one per
situation the app can show and detect deterministically, in the voice of a senior astrologer telling
a client what the situation means in practice and what to reflect on. No meaning is made at runtime:
the view may only weave in a commentary the **expert reviewer** approved, verbatim, marked "Reviewed
commentary".

- **Situations** (`knowledge/commentary.py`, `situation_catalogue()`): 35, Career 20 and Marriage 15.
  (a) natal rules the answer shows, per exact house: the 10th lord in the 1st, 2nd, 3rd, 4th, 5th,
  6th, 9th, 10th, 11th and 12th (reviewed rules vv. 71–77; none for the paused 7th and withheld 8th)
  and the 7th lord in the 12th (provisional v.56, toggle on); (b) the two reviewed timing rules
  (v.87, v.140); (c) the Mahadasha or Antardasha running on the answer's date belonging to the 10th
  lord, the 7th lord or Venus (the Marriage kāraka); (d) synthesis points: the 10th lord also rules
  the Lagna; the 10th or 7th lord, or Venus, in its own, exaltation or debilitation sign; the 10th or
  7th lord in a kendra or a trikona; Venus also the 7th lord; the D1 7th lord vargottama. Each
  condition is code over the calculated facts (`Condition.describe()` prints it exactly; the review
  pack lists it). A rule-bound situation is bound to the rule's id, version and displayed
  statement's SHA-256, and every record to its situation's binding hash: a change makes an
  approval stale.
- **Records** (`knowledge/data/jyotish-commentary.json`, `jyotish.commentary@v1`): 3–5 sentences,
  at most 900 characters, citing one or more of the situation's sources: the selected edition's
  locators held in this repository (the bhāvesha-phala verses, v.87, v.140, v.56, the Venus kāraka
  verse) or, where the repository holds none, the named Parashari principle with "no verse of the
  selected edition located" (sign dignity, kendra, trikona, vargottama, the Lagna lord) and the
  reviewer-approved convention X18 for the running periods. No verse number is guessed.
- **Checks** (`commentary_violation`): no digit, number word, month or time unit; no sign or
  nakshatra; no planet and no house or lord the situation does not name; no Devanagari; no
  prediction ("will"), no review or approval claim; no source, verse, reviewer or timing phrase in
  the text; every existing guard strictly: banned terms, ranking, evaluative, certainty, children,
  every domain guard (Marriage, Wealth, Property, Education, Children; so never "guarantee" or
  "certain", even negated) and fear-based wording.
- **Governance:** statuses DRAFT, OWNER_APPROVED, REVIEWER_APPROVED, REJECTED. **Only
  REVIEWER_APPROVED unlocks** (Pandit Shastri, with a review record `reviewer_guard` accepts); the
  owner's approval alone is recorded and unlocks nothing (owner's brief). Approving a commentary
  admits no rule and changes no admitted wording. Review pack: `docs/review/commentary-review.md`
  (`python -m astrologer.knowledge.commentary_review --write …`; `--apply … --approved-by
  reviewer --approved-on … --channel …`).
- **Drafting:** the 35 drafts were written in the engineering session of 2026-12-06 by Claude Opus
  5.5 **without an API call** (the owner's change of plan: the Anthropic account had $0.07), and
  each passed the checks above. Provenance in each record.
- **The view (input, prompts and checks v6; built, never run; superseded by v7 in NEXT-COMMENTARY-02):** with no
  reviewer-approved commentary (the shipped corpus) every input is v5 and every request byte-identical
  to before (`tests/test_commentary_01.py`, frozen hashes over three synthetic births, six domains,
  toggle off and on). With at least one approved: input v6 carries the commentaries whose situation
  holds (at most three, catalogue order: natal rule, timing rule, running period, synthesis), each a
  sentence reference `{comm:cN}` with its full text, what it is about and the reference it goes with
  (its rule's; the area's period sentence; none for a synthesis point). The writer weaves each in
  exactly once in its place (`commentary_misplaced`); a commentary may stand in for its rule (the
  panel just above shows the rule's plain words), otherwise the rule's reference stays required;
  rule leads are free but must name the rule's kind (`rule_not_introduced`); the length limit is 300
  words plus the commentaries' own words. The judge is given example leads (the v5 provisional lead
  among them) and the glossary's phrases word for word, and accepts a sentence that says only that
  the answer shows a rule without a reference "above". The view returns each commentary as its own
  segment and lists `commentaries` (id, version, reviewer, sources) and `commentary_release`; the web
  marks it "Reviewed commentary". Commentary texts, like rule texts, can reveal which placement,
  dignity or period applies (privacy flag, `DATA_INVENTORY.md` row 10a); no chart value is sent.

#### NEXT-COMMENTARY-02: the reviewer's general approval, the owner's view decisions (no doctrine admitted)

- **General approval (2026-12-06).** Pandit Shastri gave general approval of all 35 commentaries for
  launch and reviews each in detail once the app is live (written confirmation kept by the owner).
  Recorded with `python -m astrologer.knowledge.commentary_review --general-approval --approved-on
  2026-12-06 --channel "…"` as a fifth status, **`REVIEWER_GENERAL_APPROVAL`** (corpus
  `jyotish.commentary@v2`; texts and bindings unchanged): not REVIEWER_APPROVED and nothing REVIEWED
  (its review record is PROVISIONAL; `reviewer_guard` applies). It unlocks a commentary for the view
  (`UNLOCKING_STATUSES`), labelled **"Approved by Pandit Shastri (general approval); itemised review
  after launch"** wherever it is used (the view's `commentaries[].label`, the web's mark and tooltip,
  the review packs; the About page explains the label). It promotes no provisional rule, releases no
  held or paused verse and changes no guard (tested). The itemised review after launch is recorded
  with `--apply --approved-by reviewer` over these records: an approval becomes REVIEWER_APPROVED
  ("Reviewed commentary"), a rejection REJECTED; the general approval stays on the record as history.
  The owner's approval alone still unlocks nothing and cannot change a generally approved record.
- **The view, input, prompts and checks v7** (v6 never ran against a model and never produced an
  answer; v7 is v6 with the owner's decisions of 2026-12-06): (1) a commentary may stand in for its
  rule's plain words, and the rule is still named: the lead before it must say "rule" (a reviewed
  rule), "timing rule" (a timing rule; "timing" alone no longer does) or "provisional"
  (`rule_not_introduced`); (2) at most **two** commentaries per view, taken in the order **timing
  rule, natal rule, running period (Dasha), synthesis point** (`SELECTION_PRIORITY`; catalogue order
  within a type; the first two that have their place in the answer), and **400 words for the whole
  view, the commentaries included** (`MAX_VIEW_WORDS_WITH_COMMENTARIES`; a view without a commentary
  keeps 150–300); (3) **a synthesis point never fires where the natal rule of the house whose lord it
  speaks about is held or paused for that lord's placement** (`CommentarySituation.lord_of`,
  `held_or_paused_placements()`, read from the corpora: the 10th lord in the 7th (v.72 मद, paused) or
  the 8th (v.76, withheld); the 7th lord in the 1st, 2nd, 4th, 6th, 7th, 8th, 9th or 10th (wording
  held)); an unknown placement never fires either. The Venus-dignity points speak of Venus's sign,
  not a house lord's placement, and are not held out; Venus as the 7th lord and the 7th lord's
  vargottama are. Consequence: every kendra of the 7th lord is held, so the 7th lord's kendra
  commentary cannot show until the reviewer releases one of those rules. The writer is no longer told
  that the reviewer approved each commentary ("approved them for use"); the models never read a
  label or the reviewer's name. With no commentary unlocked the view is v5, byte for byte as before.
- **A provider failure** (for example an account without credit: HTTP 400) drops the view quietly: one
  writer call per answer (the SDK client has no retries; no rewrite and no judge call after a
  provider error), the ticket answers `{"status": "unavailable"}`, the page shows no view and no
  error (tested through the app's own Anthropic transport with a failing client, and in the web).
- **`/health/explainer`** reports the version the view runs (v7 with commentaries unlocked, else v5),
  `commentary_release` and `commentaries_unlocked`.
- **Printable pack for the post-launch sitting:** `python -m astrologer.knowledge.sitting2_pack --pdf`
  writes `docs/review/sitting-2-pack.pdf` (A4, 11.5 pt, verses in Devanagari; a copy on the owner's
  Desktop) and its diffable copy `sitting-2-pack.md`: the 35 commentaries with condition, cited
  source, text and verdict space (the nīca, dignity, vargottama and kendra ones flagged for his
  specific judgement), the held timing verses P1–P6 and the X18 and P5 readings, and the 8 held
  Marriage 7th-lord rules.

### Task 10 deterministic context composition

Task 10 composes existing deterministic outputs for one explicit as-of instant:
D1, D9, D10, active Vimshottari Mahadasha/Antardasha, Jupiter/Saturn/true
Rahu/Ketu transit positions, and Task 09A D1 facts. It adds no interpretive
methodology. D2 remains available through the chart API but is intentionally
outside context-v1; Task 09A facts remain D1-only.

The dashboard insights API reuses this context only to evaluate the existing active governed
release for its fixed eight exact domains. It does not interpret Dasha, transits, D9, or D10;
does not use question routing; preserves unmatched and UNKNOWN evidence separately; and introduces
no new astrology doctrine, rule, FactContract, or release.

Each constituent output retains its own methodology and provider provenance.
Current PySwissEph provenance may report `Moshier internal ephemeris`; this is
preserved and is not external Swiss Ephemeris data-file validation.

### Divisional charts

Start with:

- D1
- D9
- D10
- D2

Do not implement every divisional chart in the first milestone. (NEXT-VARGAS-01 adds the D4, D7 and
D24: "Divisional charts D2, D4, D7 and D24".)

## Timing

Primary:

- Mahadasha
- Antardasha
- Pratyantardasha when needed

Transits:

- Jupiter
- Saturn
- Rahu
- Ketu

### Dasha-lord chart linkage (`jyotish.dasha_linkage.v1`)

For each operating Vimshottari Mahadasha/Antardasha pair in a Career calendar-year answer, the
application projects existing `jyotish-derived-facts-v1` D1 facts onto the two lords. This
adds no doctrine and no evaluation.

- Reference point: the D1 Lagna only (Whole Sign). No Moon, Sun, Arudha, Dasha-lord or other
  reference point is used. The methodology records `reference_point = "d1_lagna"` and the
  user-facing framing line states it.
- Facts per lord: `ruled_houses`, `placement_house`, `sign`, `own_sign` and `exaltation_sign`
  (seven classical planets only; debilitation is computed but not source-admitted and is not
  surfaced), `is_tenth_lord`, `occupies_tenth`, `aspects_tenth_house`, `aspects_tenth_lord`,
  `same_sign_as_tenth_lord`. A lord's relation to itself as the 10th lord is
  `NOT_APPLICABLE`.
- `ad_house_from_md`: the inclusive count from the MD lord's sign to the AD lord's sign
  (1–12; same sign is 1; Pisces to Aries is 2). It is the only count not taken from the Lagna,
  it is reported as a plain number, and no relationship label is attached to it.
- Rahu and Ketu: under the classical seven-planet lordship convention they are assigned no
  sign rulership (empty `ruled_houses` with a convention note). Their aspects are unmodeled
  in the seven-planet graha-drishti convention, so their aspect facts are `UNKNOWN` — never
  `False` and never described as "no aspect". UNKNOWN is not FALSE.
- Conventions, not facts: the items below are methodology conventions recorded in
  `DashaLinkageMethodology` and in each affected fact's `note`. They are choices made by this
  methodology, not astrological facts about the chart, and must not be presented as facts:
  - Lordship: classical seven-planet sign rulers (`lordship_convention`). Rahu and Ketu are not
    treated as house lords (`rahu_ketu_ownership = "unmodeled"`).
  - Aspects: seven-planet graha drishti (`aspect_convention`). Rahu/Ketu aspects are unmodeled
    (`rahu_ketu_aspects = "unmodeled"`), so their aspect facts are `UNKNOWN`.
  - 10th lord's relation to itself: when the Dasha lord is the 10th lord, `aspects_tenth_lord`
    and `same_sign_as_tenth_lord` are treated as `NOT_APPLICABLE` (no self-aspect or
    self-conjunction is asserted).
  - Dignity of Rahu/Ketu: own-sign and exaltation-sign facts are `UNKNOWN` for the nodes,
    because node dignity is unmodeled; they are never `False`.
- Presentation: the `dasha_context` section contains only sentences generated from linkage
  fact IDs (plus one sentence naming the 10th lord, backed by the existing D1 fact
  `jyotish.d1.house.10.lord`), followed by exactly one fixed framing line: "These are
  calculated chart relationships, counted from your D1 Lagna; a reviewed Career
  interpretation of this Dasha is not yet available." Sentences are grouped by period: one
  block per Mahadasha and one per Antardasha, each opening with the lord and the period's
  local dates. A lord's calculated-`False` 10th-house relationships are collapsed into one
  sentence that cites every underlying fact ID; `UNKNOWN` facts are never folded into that
  negative sentence and keep their own explicit "is unknown" sentence. The per-fact
  breakdown remains in the evidence disclosure.
- Interpretation: a separate, review-gated `DashaInterpretationSlot` can be filled only by
  Career rules admitted through the production admission path. The production Dasha
  interpretation corpus is empty, so no Dasha interpretation is shown.

### Career year synthesis (`career-synthesis-v1`)

Structural synthesis, not new astrology: it adds no facts and no rules. For a Career year
answer it joins the plan's reviewed claims (approved natal and approved timing
interpretations) with the year's `jyotish.dasha_linkage.v1` facts using only three
deterministic co-reference links:

- `SAME_PLANET`: a claim's fact IDs resolve to a planet (for example
  `jyotish.d1.house_lord.10.placement_house` resolves through `jyotish.d1.house.10.lord`)
  that is also a Mahadasha or Antardasha lord of the year.
- `SAME_HOUSE`: a claim's fact IDs name a house that a period lord rules (`ruled_houses`) or
  occupies (`placement_house`), both `KNOWN`. Not emitted for a lord that is already a
  `SAME_PLANET` link for that claim.
- `SAME_PERIOD`: a claim's timing window (`timing_reference`) overlaps a planned MD/AD
  segment of the year. Static natal claims carry no window and never form this link.

Each link cites the claim's fact and rule IDs and the Dasha side's fact IDs. Admitted Dasha
interpretation rules, when any exist, are listed in `dasha_rule_ids` (empty otherwise). The
calculation methodology that produced the Dasha-side facts (`jyotish.dasha_linkage.v1`, or
`vimshottari-v1` for segments) is provenance, not a rule: it is carried in
`calc_method_ids` and never appears in a rule-ID field. Sentences state only the shared
reference. Causal or evaluative connectives are forbidden and enforced by a
blocklist test. When no link exists the answer says none was found among the calculated
links; that is not negative evidence. A claim whose fact IDs do not resolve to a planet or
house has no link, which is likewise not negative evidence.

Out of scope: agreement or conflict between claims. No admitted rule carries an approved
polarity, so claims are never combined, weighed, or set against each other.

Presentation (deterministic templates only; no ids in prose):

- Direct line, two or three sentences.
  - Exactly one reviewed timing rule matched: a framing sentence built only from calculated
    facts ("Your current Jupiter Mahadasha matches a reviewed BPHS timing rule."), then that
    rule's admitted meaning sentence, byte-identical to the admitted wording, then "The full
    reviewed text is quoted in the Reviewed Career timing section below." The full wording,
    its non-guarantee sentence included, stays verbatim in the timing section (NEXT-TONE-01).
    "current" is used only when `as_of` falls inside the matched Dasha window; otherwise
    "Your Jupiter Mahadasha in 2027". The framing cites the period's segment ids. (The
    lord's 10th lordship and placement are stated in the glance, not here.)
  - No reviewed timing rule matched: the year's calculated MD/AD periods, the reviewed natal
    indication by its plain label, then "No reviewed timing rule applies to 2027."
    Co-reference links
    (`SAME_HOUSE`/`SAME_PLANET`) are not stated in the direct line; they stay in `why`.
  - Several timing rules matched: the timing status, then the co-reference.
- `why` section: one line per period planet. Lines for the same planet and period role are
  merged across claims ("both reviewed indications concern your 10th lord, Jupiter"), and a
  planet that is both the Mahadasha and Antardasha lord gets one line. `SAME_PERIOD` lines
  are replaced by one sentence when the timing window spans the whole asked year; otherwise
  each is kept. The framing sentence ("Each line states only a shared calculated
  reference …") is carried in the section's `framing` field and shown in the evidence
  disclosure, not in the visible Why text (NEXT-TONE-01).
- **One template non-prediction sentence per answer** (NEXT-TONE-01): only the closing
  `limit` section ("What can be concluded") carries one, e.g. "These are reviewed themes and
  calculated periods for 2028, not a prediction of specific events." It names only what the
  answer shows: "reviewed themes" when Period themes are present, otherwise "reviewed
  indications" when a natal or timing rule matched, and always "calculated periods". A
  comparison likewise has one, in its limitations ("These are reviewed indications and
  calculated periods for 2027 and 2028, not a prediction of specific events."). Admitted and
  approved text is not counted and is never removed where quoted: the timing rule's
  non-guarantee in the timing section, the natal rule text, the X18 Period-themes closing
  "This does not predict an event or an outcome." (part of the approved `period-themes-v1`
  wording), and the v.76 withheld notice. UNKNOWN statements (Rahu/Ketu aspects) are facts
  and are unchanged.
- `natal` section: the admitted natal wording only, moved out of the direct line (the 10th
  lord's placement is stated in the glance).
- **The 10th lord is stated once per year answer**, in the glance. The direct line, the
  `natal` section and the year answer's `dasha_context` do not restate it; there the Dasha
  context refers to "your 10th lord" by role. The standalone "Which Dasha applies?" reply
  still opens with "Your 10th lord is …". In a comparison, the 10th lord and the natal
  indication appear once, in "Same in both years", never per column.

#### Year glance (`year-glance-v1`, presentation convention)

A Career year answer carries a `glance` section ("<Year> at a glance", rendered on top) of
three to four templated bullets, each a `SynthesisSentence` whose ids live in the mapping,
never in the prose:

1. **Periods**: the calculated MD/AD periods covering the year, on one line.
2. **Natal**: "your 10th lord is <planet>, in your <n> house" (the one place the 10th
   lord is named), then the reviewed natal indication by its plain label, or "no reviewed
   natal Career indication matched your chart".
3. **Calculated link** (omitted when none is found): one link between a period lord and the
   10th lord or 10th house, chosen by this **fixed display precedence**, first match wins:
   1. the period lord is the 10th lord (`is_tenth_lord`);
   2. it is in the same sign as the 10th lord (`same_sign_as_tenth_lord`);
   3. it occupies the 10th house (`occupies_tenth`);
   4. it aspects the 10th house (`aspects_tenth_house`);
   5. it aspects the 10th lord (`aspects_tenth_lord`);
   6. a `SAME_HOUSE` co-reference from `career-synthesis-v1`.

   Ties go to the Mahadasha lord, then the earlier period. Only `KNOWN` TRUE linkage facts
   count, so an UNKNOWN fact (such as an unmodeled Rahu/Ketu aspect) is never a link.
   **This precedence is a presentation convention for display order only. It is not a
   strength model and has no doctrinal standing.** The bullet never calls a link strong,
   weak, important or significant, and a missing bullet is not negative evidence.
   When the chosen period lord is the 10th lord, the bullet refers to it by role ("your 10th
   lord is also your Mahadasha lord throughout 2027") so the lord is not named twice.
4. **Timing**: the matched rule's plain label ("the reviewed timing indication for Jupiter
   Mahadasha applies"), or "no reviewed timing rule applies to <year>".

The glance never quotes or rewords admitted rule text. The web view places "Calculated Dasha
chronology" and "Calculated Dasha lord relationships" in a "Chart details" disclosure,
collapsed by default; the Why, natal and Reviewed timing sections stay visible. When no
reviewed timing rule matched, the web view hides the Overview (the direct section), which
only repeats the glance; the direct section stays in the data and the plain-text answer.
- Claims are named by plain labels derived from their fact IDs ("the reviewed indication
  about your 10th lord's placement"). Rule, claim and method IDs stay in the evidence
  disclosure (links, ledger) and in each section's `synthesis_sentences`, the
  sentence-to-fact mapping.

A bare "Why?" follow-up to a year answer with reviewed claims replies from that synthesis
directly and offers plain-language choices (sent as `claim_ids`, rendered as buttons) or a
named Dasha period; a clarifying question is asked only when the bound turn has no
synthesis. "Which claim?" and "which limitations?" prompts likewise offer plain-language
choices, never typed IDs, and the prompt text names each option with exactly its button
label.

### Signification corpus and "Period themes" (`signification-corpus-v1`, `period-themes-v1`/`-v2`)

**Active since NEXT-ADMIT-02:** `jyotish.signification.production@v3`
(`knowledge/signification_admit02_v1.py`). It carries the reviewer's Sitting 2 glosses as
displays (राजकुमारः "heir, successor or senior/deputy role", राज्य "authority or office", राजा
"head, authority or governing role", सेना "forces, personnel or organized workforce", सचिवः
"adviser or counsellor", भृत्य "employees or staff", नेता "leader", पराक्रमः "courage",
विक्रम "courage, initiative or enterprise"). The Sanskrit terms are unchanged, and the
6th-house शत्रु is restored as "adversaries, opposition, competition". X18 v2 approves
`period-themes-v2`: "<Lord> <period>[ (secondary)] (<span>): reviewed themes — <Lord>:
<terms>; houses it rules and occupies: <house> (<terms>); …", with one closing at the end of
the section: "These are the reviewed themes associated with this period; actual results
depend on the full chart and other active factors." Its scope is
`MAHADASHA_PRIMARY_ANTARDASHA_SECONDARY`. Its basis is labelled in the evidence as "Project
interpretive convention, reviewer-approved; no source verse identified". The text below
describes the NEXT-ADMIT-01 corpora (v1/v2) and `period-themes-v1`, which stay unchanged as
history.

Review-gated. **Production corpus** (NEXT-ADMIT-01): `knowledge/signification_part0b_v1.py`,
`jyotish.signification.production@v2` (NEXT-SIG-02). It holds the packet 0b "Proposed for
Career" terms for all nine grahas and for houses 1, 2, 3, 5, 7, 9, 10, 11 and 12, plus the X18 record (scope
Mahadasha **and** Antardasha, template `period-themes-v1`). Excluded: every [uncertain] term
(six in the packet), आकाशवृत्ति, वर्ण, राज्यापभ्रंश, and the terms proposed as not for Career
(क्रोध, वीर्य, दुःख). Houses 4, 6 and 8 have no entry. 6th-house शत्रु ("adversaries") was in
v1 by owner decision and is removed in v2: its proposal was conditional ("reviewer to confirm
Career use") and the general approval did not confirm it. This is an open item for the
reviewer, and v1 stays hash-pinned as `SIGNIFICATION_MANIFEST_V1`. All of this was admitted under the
same general approval as Part 0a. The empty NEXT-SIG-01 corpus remains available as `EMPTY_SIGNIFICATION_CORPUS`.

- **Corpus** (`knowledge/signification.py`): graha or bhava → approved terms (each with its
  source wording and an English display), a rule id and version, a source locator, a
  governance-record reference and a REVIEWED interpretation review by a named reviewer.
  Corpora exist only through admission, which rejects draft reviews, AI reviewers,
  duplicates, and terms carrying ranking, causal, evaluative or event words.
- **Lordship principle** (review packet X18): a separate record that approves the exact
  template version `period-themes-v1` and a scope (Mahadasha only, or Mahadasha and
  Antardasha).
- **Sentence**: for each period lord in scope, "During your <Lord> <Mahadasha|Antardasha>
  <span>, the reviewed significations associated with <Lord> (<terms>) and with the houses
  it rules and occupies (<n>th house: <terms>; …) are the themes the texts associate with
  this period.", then once: "This does not predict an event or an outcome." Houses come from
  the lord's `ruled_houses` and `placement_house` linkage facts (D1 Lagna, Whole Sign); only
  houses with an admitted entry are named, and the verb says "rules", "occupies" or both
  accordingly. When the Mahadasha and Antardasha lords are the same planet over exactly the
  same window in the year, its line is emitted once, labelled "<Lord> Mahadasha and
  Antardasha" (NEXT-THEMES-01, presentation only; the template's wording is unchanged).
- **Gate**: the section appears only when the X18 record **and** at least one relevant
  entry are admitted. Otherwise it is absent: UNKNOWN, no text, never "no themes".
- **Placement** (NEXT-ADMIT-01): directly after the year glance, before Why. The glance adds
  one bullet before Timing. Since NEXT-THEMES-01 it names each period lord once, with only
  the houses (admitted entries) it brings forward, in rules-then-occupies order: "Period
  themes: Saturn: 9th, 10th, 7th houses · Mercury: 2nd, 5th, 11th houses." A lord with an
  admitted own entry but no admitted house is named alone ("Period themes: Rahu."). The full
  terms stay in the Period themes section. It covers exactly the periods that have a
  sentence and cites the same entry and X18 rule ids. Rahu and Ketu rule no sign, so only
  their occupied house is used.
- **Review type** (NEXT-THEMES-01): every answer lists, per cited rule, its review type from
  the existing records: "Independent reviewer (Pandit ji, Acharya)" (Part 0 Career rules,
  0b significations, X18) or "Project-owner review (not independently certified)" (the
  earlier natal packs; the Career timing release, which records no reviewer). Shown only in
  the evidence disclosure, never in the answer text (`application/review_types.py`).
- Each sentence cites its segment and linkage fact ids, the entry and X18 rule ids with
  versions, and the template version. A guard hit drops the sentence (fail closed). Plans
  record the corpus consulted (`signification_corpus_version`).

## Important

The calculation library and methodology must be properly licensed for commercial use.

The exact calculation settings must be stored with each chart.

## Post-Kundli dashboard presentation

The JyotishAI frontend presents factual D1 with access to D9/D10, current factual Vimshottari
Dasha boundaries, factual transit positions, governed dashboard insights, and Ask JyotishAI. It
calls the fixed eight-domain endpoint once using the existing birth input and as-of value; it does
not evaluate rules. MATCH wording is reviewed deterministic wording, while no-match and UNKNOWN
remain distinct non-negative states. This presentation introduces no Dasha, transit, or divisional
chart interpretation, doctrine, rule, FactContract, or release change.

### Detailed answer justification

Detailed Ask presentation does not add a rule or interpretive method. It only renders the actual
resolved D1 house-lord placement that triggered an already selected governed rule, and presents the
approved reviewed statement unchanged. The accompanying domain framing and limitations are fixed
scope boundaries, not Jyotish conclusions. Multiple selected rules remain separate; UNKNOWN remains
distinct from FALSE; no-match is not negative evidence. Dasha, transit, D9, and D10 interpretation
remain outside this answer layer, so static natal evidence cannot answer timing.

## Career Timing v2 candidate methodology

BPHS *अथान्तर्दशादिफलविचाराध्यायः* v.140 is admitted only for Moon MD, Venus AD, and D1 Venus
own-sign OR exaltation. The reviewed locator is printed p. 468 / local PDF p. 466; the local
Hindi/OCR appears to omit the Sanskrit `lābha` term. Kendra/trikona/11th, vv.141–145, strength,
varga, aspect, conjunction, friendship, beneficence, and mūlatrikoṇa are excluded. The entire AD is
bounded context only, not an event guarantee; no PD or transit refinement is admitted.

## Career timing readings P1–P6, under the reviewer's general approval (NEXT-GENERAL-APPROVAL)

**NEXT-V124 (2026-12-24): all seven are reviewed by Pandit Shastri**, P1 and P6 "approved as written" on 2026-12-24 (P1 is
the tenth lord's; P6 keeps its word split), the others as a whole on 2026-12-23. Register `jyotish.general-approval@v5`.

**NEXT-V125 (2026-12-24): the evidence says so.** The records stay as he approved them; `knowledge/review_status.py` words their
status from the register when a reading is shown ("approved it individually, as written, on 24 Dec 2026", or "with the review packs, as a
whole, on 23 Dec 2026"). It words the review status only, never a verse, a translation, a statement or an open question of method.

**NEXT-V126 (2026-12-25): the evidence says what is true now.** In the same way, the author line shown names the owner's adoption with
its date ("adopted_by: project owner (11 Dec 2026)"; P1, P3, P4 and P6, shown again a day later, 12 Dec 2026), and "(pending)" stays on
the 18 rules with held wording. An approved item's translation is headed "Translation". The three debilitation commentaries say that they
do not take nīca-bhaṅga into account, no longer that the app does not calculate it (NEXT-YOGAS-01 checks one condition of it), and a
reviewed reading a commentary cites is no longer called provisional.

**NEXT-PANEL-FIX (owner decision, 2026-12-12): all seven are shown again**, as before NEXT-TIMING-FIX: corpus
`jyotish.provisional.career-timing@v3` is v1's records, register `jyotish.general-approval@v3` is v1's 40 entries; the
owner and Pandit Shastri check P1, P3, P4 and P6 first after launch. Record
`docs/admissions/jyotish.general-approval.review-packs.v3.md`. (From 2026-12-11, NEXT-TIMING-FIX, P1, P3, P4 and P6 had
been held, corpus and register v2: P1 may belong to the 8th lord; P3 and P4 were misquoted in the pack he approved; P6
he said in writing not to take live. A held reading is still shown nowhere, toggle on or off.)

Not reviewed rules. Source: BPHS selected edition, *अथ दशाफलाध्यायः*, vv. 79, 83, 85 and 89, read from the page images
(PDF pp. 436–438) on 2026-12-11 and quoted as printed. Code decides every condition from the D1 facts and the
Vimshottari periods; houses count from the D1 Lagna.

| Code | Verse | Natal condition | Dasha | What the text names |
| --- | --- | --- | --- | --- |
| P1 | 79 | none | 10th lord: Mahadasha (primary), Antardasha (secondary) | wealth through the king's shelter |
| P2 | 79 | none | 11th lord: Mahadasha (primary), Antardasha (secondary) | gain |
| P3 | 89 | 9th lord in the 10th | 9th lord's Mahadasha | राज्य: authority, office or status |
| P4 | 89 | 5th lord in the 10th | 5th lord's Mahadasha | सम्पत्: prosperity, wealth or resources |
| P5a, P5b | 85 | 4th lord in the 10th and 10th lord in the 4th | the 4th lord's, the 10th lord's Mahadasha | शुभ only; no result for work |
| P6 | 83 | 5th and 10th lords, two planets, in one sign | 5th lord's Mahadasha | शुभ only; no result for work |

A missing fact gives no reading, never a negative one. The readings stay separate, are never combined or ranked, and do
not change the reviewed Career timing status (v.87 and v.140 only). v.80 makes every house-lord Dasha depend on the
lord's condition; JyotAI has no strength model, so it states the lord's sign dignity as a calculated fact when it is in
its own, exaltation or debilitation sign and changes nothing. Open questions: the admission record
`docs/admissions/jyotish.general-approval.review-packs.v1.md` (v2 and v3 for P1, P3, P4 and P6).

## Commentaries in the "In plain words" panel (NEXT-TIMING-FIX)

Owner decision (2026-12-11): the deterministic panel shows up to two of the astrologer's commentaries per answer
(`knowledge/commentary.py`, corpus `jyotish.commentary@v2`, Pandit Shastri's general approval), word for word, each
with its label, after the walkthrough. No language model runs: the texts were written in advance and the code only
selects them. The selection is the Astrologer's view's own (`application/commentary_selection.py`, shared by both and
tested to agree chart by chart): the commentaries whose situation the code finds in the chart, in the order timing rule,
natal rule, running period (Dasha), synthesis point, each only where it has its place (a rule's commentary where that
rule's plain words are shown; a running period's where the running periods are known); a synthesis point never where
the lord it speaks of sits in a placement whose own natal rule is held or paused. Career and Marriage only (no other
area has commentaries). Benchmark v37: 78 commentaries on 40 of 314 answers, 0 guard violations.

**NEXT-PANEL-FIX (owner decisions, 2026-12-12), panel and view alike.** (1) A commentary on a provisional rule holds
wherever the reader sees that rule: by default when the reviewer's general approval covers it, a DRAFT rule only with
the toggle on (`commentary_selection.shown_provisional_rules`). So the commentary on the 7th lord in the 12th (v.56)
shows by default, labelled like every item under the general approval (`general_approval: true`); the Astrologer's view
(off) now reads the provisional rules under the general approval by default too, so that it carries the same
commentary next to its rule. (2) A running-period commentary about the 10th or the 7th lord is held out wherever that
lord sits in a placement whose own natal rule is held or paused (`CommentarySituation.lord_of` on the four
running-period situations; the 10th lord in the 7th or 8th, the 7th lord in the 1st, 2nd, 4th, 6th, 7th, 8th, 9th or
10th), as a synthesis point already is. The Venus (kāraka) running period has no house and is not held out, like the
Venus dignity points. Benchmark v38: 81 commentaries on 43 of 314 answers (+ the v.56 commentary on M06–M08), 0 guard
violations, 0 running-period commentaries in a held placement, no panel repeating a sentence.

## Plain words for the timing readings (drafts, NEXT-TIMING-FIX)

Paraphrase corpus `jyotish.plain-words.paraphrases@v4` adds three DRAFT records (P2, P5a, P5b), written in the engineering
session (Claude Opus 5.5, no API call), each passing `paraphrase_violation` and every wording guard strictly. They are
shown nowhere until the owner approves them in `docs/review/plain-words-review.md` (A41–A43); then the panel explains the
reading with the general-approval lead (C25) and the reading's label.

## Plain words for the timing readings approved; a sentence said once (NEXT-MATCHING-01)

The owner approved the plain words of all seven Career timing readings (A41–A47) as written on 2026-12-12
("owner-approved, not independently certified"; paraphrase corpus v6), and panel texts C25 and C26. A panel shows each
under its reading with C25's lead. Any sentence that would appear twice in one "In plain words" panel is shown only the
first time (panel template v6; the P5a and P5b plain words share two middle sentences); a closing sentence two
paraphrases share is still said after the last (template v5); a commentary is never shortened. The same rule applies
to the rendered Astrologer's view (off). No approved text is changed.

## Kundli matching: Ashtakoot Guna Milan (NEXT-MATCHING-01)

**Calculation only.** "Match two charts" reads the eight kootas from the two D1 Moons (sidereal, Lahiri, the
production chart engine): Varna 1, Vashya 2, Tara 3, Yoni 4, Graha Maitri 5, Gana 6, Bhakoot 7, Nadi 8; 36 in all
(`astrology/ashtakoot.py`, `ashtakoot-v1`). The tables are written for a bride's side and a groom's side; the reader
chooses which side their own chart is read on.

| Koota | Read from | Table and source (read 2026-12-13) |
| --- | --- | --- |
| Varna | Moon sign | Water Brahmin, fire Kshatriya, earth Vaishya, air Shudra; 1 when the groom's side is the same as the bride's or comes before it. OnlineJyotish (verse numbered 22) |
| Vashya | Moon sign and degree | Five groups; Sagittarius and Capricorn split at 15° (the source says "half"); the bride-by-groom grid as printed. OnlineJyotish (verse numbered 23) |
| Tara | Moon nakshatras | Count both ways, inclusively; 1.5 for each count whose remainder after dividing by 9 is not 3, 5 or 7. OnlineJyotish (verse numbered 24), Saravali |
| Yoni | Moon nakshatras | Fourteen animals; the 14×14 grid of Saravali (Maitreya), its two asymmetric cells read as aaps.space prints them; the seven pairs at 0 as OnlineJyotish lists them (verse 26, named Muhurta Chintamani) |
| Graha Maitri | Moon-sign lords | The 7×7 grid as printed by OnlineJyotish (verses numbered 27 and 28) |
| Gana | Moon nakshatras | Deva, Manushya, Rakshasa; the bride-by-groom grid of OnlineJyotish and Saravali (verse numbered 29) |
| Bhakoot | Moon signs | 0 for the 2/12, 5/9 and 6/8 positions, else 7. OnlineJyotish (verse numbered 31), Saravali |
| Nadi | Moon nakshatras | Adi, Madhya, Antya; the same nadi 0, else 8. OnlineJyotish (verse 34, named Muhurta Chintamani) |

**Not BPHS.** The Ashtakoot tables are not in the project's BPHS edition; the sources are published pages that print
the verses of the matching chapter (two of them name Muhurta Chintamani). Pandit Shastri is asked to check each table
against the edition he uses (`docs/review/matching-review-pack.md`, Part 1).

**No exception applied.** Texts list cancellations (parihara) for single kootas (the Moon-sign lords friends for
Bhakoot, the same nakshatra in different signs for Nadi, and others); JyotAI applies none: each number is the table's.

**Variants.** Published tables differ: Gana (the asymmetric Deva–Manushya and Deva–Rakshasa cells), Vashya (10 of 25
cells between the two grids), Varna (the earth and air signs swapped in Saravali), Graha Maitri (a friend with an enemy
1 or 2, a neutral with an enemy 0.5 or 1), Yoni (two cells). JyotAI uses the cited source's variant; the rest are
questions for the reviewer. Cross-check: `docs/validation/MATCHING-CROSSCHECK.md` (an AstroSage printout of a real
couple, private: every chart fact and 7 of 8 kootas match, Gana differs by the variant; two synthetic pairs against
Saravali: 8 of 8, and 6 of 8 with two explained variants).

**Mars.** For each chart: Mars's sign and its house counted, by whole signs, from the Lagna, the Moon and Venus. No
dosha or Manglik verdict, no fear wording, no remedy.

**Shown and not shown.** Shown: each koota's points, its maximum and one neutral line saying what it compares; the total
out of 36; the Mars facts; the "In plain words" walkthrough of how each koota is worked out (fixed texts, no AI). Never
shown: a verdict on a match ("compatible", "not compatible"), advice to marry or not, a ranking of matches, a threshold
read into the total, a dosha verdict, a remedy (`composition/matching_guard.py`, with the existing evaluative, ranking
(comparative words), marriage and children guards). What each koota and the total are traditionally read to mean is
in `knowledge/matching_interpretation.py` (nine readings, each citing its source): new content, outside his general
approval, shown since 2026-12-23 on the owner's approval with Pandit Shastri's review pending (NEXT-V1-ENABLE-ALL). A question asked beside a match gets one fixed line
(`application/matching_questions.py`): advice or verdict, Mars, ranking, meaning, other; the child's-sex, health and
distress lines first, unchanged.

**Since NEXT-YOGAS-01 (owner, 2026-12-14):** under the total, "Traditional tables differ slightly between sources, so
other software may show a point or so either way." (the owner's text read "more or less"; "more" and "less" fail the
ranking guard's comparative words and the owner asked that it pass every guard, so engineering's fix reads "either
way": D32 on the owner's sheet, awaiting the owner's OK). In the consultation, a guna milan, kundli milan or match
question, and a Manglik or Mangal dosha question, get one line pointing to "Match two charts" (the Mars line keeps the
no-verdict wording).

## Yogas in the chart (NEXT-YOGAS-01)

**Calculation only** (`astrology/yogas.py`, `yogas-v1`; `yogas-v2` since NEXT-TRANSITS-01, which adds Gajakesari
yoga's second clause with combustion). Standard Parashari yogas are detected from the D1 (sidereal,
Lahiri, whole-sign houses from the D1 Lagna) with the sign rulers, exaltation and debilitation signs and the
seven-planet graha drishti already used for the derived facts (7th for all; Mars also 4th and 8th, Jupiter 5th and
9th, Saturn 3rd and 10th). Rahu and Ketu rule no sign and cast no aspect here, so they form no yoga. A yoga is shown as
a calculated fact: its name, the condition, how this chart meets it, the planets and houses involved, and its source.
No yoga is weighed, ranked, called strong or weak, or cancelled; the list's order is fixed by kind.

| Yoga | Condition JyotAI checks | Source of the condition |
| --- | --- | --- |
| Raja | A kendra lord (1st, 4th, 7th, 10th) and a trikona lord (5th, 9th), two different planets, related: in one sign, aspecting each other, or each in the other's sign | BPHS, the project's Hindi edition, राजयोगादिफलाध्यायः v.24 (the Hindi glosses त्रिकोण "९।५"), with the kinds of relation of v.11 (three of its four; the one-way aspect is not used). Variant: Santhanam Ch. 34 vv. 11-12, 15 |
| Dhana | A lord of the 2nd or 11th and a lord of the 1st, 5th or 9th, two different planets, related in the same three ways | The owner's brief; **no verse located** (the edition's धनयोगाध्यायः gives twelve other combinations; v.26 of राजयोगादिफलाध्यायः says no yoga arises from the Lagna lord with the 2nd lord: a question for the reviewer) |
| Gajakesari | Jupiter in the 1st, 4th, 7th or 10th sign from the Moon's sign (inclusive); or (since NEXT-TRANSITS-01) the Moon aspected by Venus, Jupiter and Mercury, none of the three in its debilitation sign or combust (all three, as the edition's Hindi reads it: शुक्र, गुरु और बुध से; a planet in the Moon's own sign does not aspect it) | The edition's अनेकयोगाध्यायः v.1, both clauses; combustion: the Surya Siddhanta's orbs (below). Variant: Santhanam Ch. 36 vv. 3-4 |
| Budhaditya | The Sun and Mercury in one sign | **No verse located** |
| Pancha Mahapurusha: Ruchaka (Mars), Bhadra (Mercury), Hamsa (Jupiter), Malavya (Venus), Sasa (Saturn) | The planet in its own or exaltation sign, in a kendra from the Lagna | Santhanam Ch. 75 vv. 1-2 (no chapter found in the Hindi edition). Phaladeepika 6.4 also counts from the Moon; JyotAI counts from the Lagna only |
| Neecha Bhanga Raja | A planet in its debilitation sign, and the lord of that sign or of the planet's exaltation sign in a kendra from the Lagna or the Moon (the debilitated planet is never its own lord here; the Moon is not counted from itself) | Phaladeepika 7.26 (slokas 27-29 give further forms, not checked) |
| Viparita Raja: Harsha (6th lord), Sarala (8th lord), Vimala (12th lord) | That lord in the 6th, 8th or 12th | Phaladeepika 6.57 (results 63, 65, 69); the name "Viparita Raja yoga" is not on those pages |

**Left out on the owner's instruction:** yogas whose traditional meaning is fear-based (Kemadruma, Daridra, Shakata and
the like) are not detected or shown. **Not checked:** combustion (except in Gajakesari yoga's second clause, whose verse
names it), strength, a lord that also owns a dusthana (Santhanam
Ch. 34 v.15), a single planet that rules both a kendra and a trikona (no Raja yoga by itself here), and every further
form or variant above. Pandit Shastri approved each as currently implemented on
2026-12-25 (`docs/review/yoga-review-pack.md`, Part 1).

**Where shown.** The chart page ("Yogas in your chart", `POST /api/v1/yogas`, stateless); beside a Career answer the
Raja, Neecha Bhanga Raja and Viparita Raja yogas, beside a Wealth answer the Dhana yogas (a display choice; the answer's
own text, claims and evidence never use them; not beside a comparison of years, a one-line reply or a guarded or held
answer). With "In plain words" on (or the preview token): a walkthrough of why each condition is met (panel template
`yogas-panel-v1`, fixed texts filled with calculated values, no AI; each sentence said once; a yoga whose steps were all
said for an earlier yoga keeps its heading and says so). Every text passes the yoga guard (`composition/yoga_guard.py`:
no strength, cancellation, outcome, certainty, ranking or fear-based word) and the evaluative, comparative-ranking,
marriage and children guards; a failing fixed text is a code defect, never shown.

**Readings, DRAFT.** What each of the thirteen yogas is traditionally read to mean (`knowledge/yoga_interpretation.py`,
`jyotish.yoga.interpretation@v1`), written in the session, each citing its verse (BPHS chapter and verse where
available) or saying no source read states one; fear-based parts of a verse (lifespan, death) are left out. New
content, outside the reviewer's general approval: shown only once Pandit Shastri approves it (`REVIEWER_APPROVED`, with
the label "Reviewed by Pandit Shastri"). **Changed by the owner's decision of 2026-12-23 (NEXT-V1-ENABLE-ALL):** the
matching, yoga, transit and divisional-chart readings are shown before his itemised verdict as
`OWNER_APPROVED_REVIEW_PENDING`, labelled "Owner-approved; Pandit Shastri's review pending"; none is reviewed.
(He approved them on 2026-12-23. Since 2026-12-26 the label for the gentler wordings of held readings is "Owner-approved,
not independently certified", status `OWNER_APPROVED_FINAL`: the owner's approval is final, NEXT-V142.)

**Cross-check.** `docs/validation/YOGAS-CROSSCHECK.md`: one synthetic chart per type against a published example (the
edition's vv. 27-28 for Raja; worked examples for Gajakesari, Hamsa and Neecha Bhanga; diagrams for Budhaditya and
Viparita; a rule statement for Dhana, no worked example found): 8 of 8.

## Combustion (NEXT-TRANSITS-01)

**Calculation only** (`astrology/combustion.py`, `combustion-v1`). A planet of the D1 is **combust** when its distance
from the Sun, measured in sidereal longitude the shorter way round (0 to 180 degrees), is **less than** its orb (a
distance equal to the orb is not combust). The orbs are the Surya Siddhanta's degrees of setting (Burgess's translation,
1860, on swaveda.com: 9.6 Jupiter 11, Saturn 15, Mars 17; 9.7 Venus 10, or 8 when it sets in the west and rises in the
east, as it does when retrograde, 9.2; 9.8 Mercury 14, or 12 when retrograding; 10.1 the Moon 12):

| Planet | Orb (degrees) | When retrograde |
| --- | --- | --- |
| Moon | 12 | — |
| Mars | 17 | 17 |
| Mercury | 14 | 12 |
| Jupiter | 11 | 11 |
| Venus | 10 | 8 |
| Saturn | 15 | 15 |

The text's degrees are degrees of time (kālāṃśa, 9.9; oblique ascension); JyotAI uses longitude, a simplification put
to Pandit Shastri (`docs/review/transit-review-pack.md`, 1.1). The Sun is never combust; Rahu and Ketu are points and
never combust. Shown as a calculated fact on the D1 planet cards and planet details ("Combust"; never on the D9 or D10);
used only where a cited condition names it: Gajakesari yoga's second clause. Never a verdict on the planet.

## Transits, gochara (NEXT-TRANSITS-01)

**Calculation only** (`astrology/gochara.py`, `gochara-v1`). For one instant (now, or 12:00 noon in the birthplace's
time zone on a chosen date, 1900 to 2100): the nine grahas' sidereal (Lahiri) positions from the Swiss Ephemeris, true
nodes, Ketu opposite Rahu; each planet's sign, degree, nakshatra and pada, and motion; the house that sign is counted
from the natal Lagna and from the natal Moon's sign (whole signs, the starting sign the 1st; Phaladeepika 26.1 counts
transits from the Moon); and the instants it entered that sign and leaves it. **Finding the sign changes:** steps short
enough that the planet cannot reach either edge of its sign (the distance to the nearer edge over the planet's greatest
speed, about 20% above the fastest found 1900-2100, never under an hour), then halving to the first whole UTC second in
the new sign; a retrograde planet can leave into the sign before, and the entry and exit name the sign on the other
side. The older `transit-v1` engine (Jupiter, Saturn and the nodes, hourly scans) still serves the context snapshot's
"As-of transits" and is unchanged.

**Where shown.** The chart page's "Transits now" (`POST /api/v1/transits`, stateless): Saturn and Jupiter first, each
with the plain fact of its passage from the Moon ("Saturn is moving through the 12th sign from your Moon, from <date> to
<date>."), then the other seven; dates in the birthplace's time zone; with "In plain words" on (or the preview token) a
walkthrough of how each transit house is counted (`transits-panel-v1`, one paragraph per occupied sign, each sentence
said once). In the consultation, a transit question gets one line of calculated fact at the consultation's date, routed
to General only (`questions/transit_scope.py`): "Am I in Sade Sati?" (and Dhaiya, साढ़े साती, panoti) gives Saturn's sign
from the Moon with one neutral sentence naming the signs tradition calls Sade Sati and Dhaiya; "Is Saturn bad for me?"
gives no verdict and the planet's transit; "Where is Jupiter now?" the transit. A question naming a Dasha, a natal
placement, a house or a domain is not a transit question unless it says "transit" or "gochar"; health, distress and the
children guards still win. **Never** "Sade Sati dosha", a warning, fear wording, a remedy or a verdict: every text passes
the transit guard (`composition/transit_guard.py`) and the evaluative, comparative-ranking, marriage and children guards.

**Readings, DRAFT.** Saturn's and Jupiter's transit through each sign from the Moon (24,
`jyotish.transit.interpretation@v1`), from Phaladeepika ch. 26 (slokas 18-20 and 22-23), written in the session; where
the verse's result is about illness, death or loss, the reading names its area only and the pack records what was left
out. Shown only once Pandit Shastri approves it (`docs/review/transit-review-pack.md`/`.pdf`). Vedha (26.5, 26.7) is not
checked.

**Cross-check.** `docs/validation/TRANSITS-CROSSCHECK.md`: Saturn's and Jupiter's 23 sign changes 2025-2030 against
Drik Panchang (sidereal, New Delhi): 23 of 23 on the same date; times differ by 12 to 111 minutes (direct crossings
earlier, retrograde later: a small constant difference in longitude).

## Divisional charts D2, D4, D7 and D24 (NEXT-VARGAS-01)

**Calculation only** (`astrology/vargas.py`, `vargas-v2`; the D1, D2, D9 and D10 are unchanged). Each divisional sign is
derived from the D1's sidereal (Lahiri) longitude by the method of the project's Hindi BPHS edition,
षोडशवर्गाध्यायः (read from the rendered page images on 2026-12-20; the chapter is cited by name: its colophon calls it
the fifth, and other editions number it differently):

| Chart | Parts of a sign | Which sign each part gives | Verse |
| --- | --- | --- | --- |
| D2 (Hora) | 2 × 15° | Odd sign: the Sun's hora, then the Moon's; even sign: the reverse. Drawn as Leo (the Sun's) and Cancer (the Moon's), a JyotAI-v1 drawing convention | vv. 4-5, PDF p. 45 (table p. 46) |
| D4 (Chaturthamsha) | 4 × 7°30′ | The sign itself, then the 4th, 7th and 10th signs from it | v.8, PDF pp. 46-47 (table p. 47) |
| D7 (Saptamsha) | 7 × 30°/7 | Counted from the sign itself in an odd sign, from the 7th sign from it in an even sign | v.9, PDF p. 47 (table p. 48) |
| D24 (Chaturvimshamsha, Siddhamsha) | 24 × 1°15′ | Counted forward from Leo in an odd sign, from Cancer in an even sign | vv. 21-22, PDF pp. 54-55 (table pp. 55-56) |

The part is found from the exact degree (no rounding); a boundary belongs to the next part. Houses of a divisional chart
are counted from its own Lagna, one whole sign per house. **Variants, put to Pandit Shastri**
(`docs/review/varga-review-pack.md`, Part 1): v.5's "परिवृत्तिद्वयं" read as a cyclical hora; v.22's "विलोमेन" read as
counting an even sign's D24 signs backwards (the edition's Hindi and table apply it to the deities only); whether
"vargottama" applies outside the D9. **The edition's own slips**, where JyotAI follows the verse: its printed Saptamsha
table gives Gemini for Scorpio's 4th part (the verse: Leo) and Libra for Pisces's 7th part (the verse: Pisces), and its
D7 worked example calls 15°22′37″ of Capricorn the 3rd part, which by the verse's division is the 4th.

**What the edition names each chart for** (षोडशवर्गविवेकाध्यायः vv. 1, 2, 5, PDF pp. 67-68): the Hora for wealth, the
Chaturthamsha for fortune (भाग्य, not property), the Saptamsha for children and grandchildren, the Chaturvimshamsha for
learning. These are the four readings, **DRAFT** (`knowledge/varga_interpretation.py`,
`jyotish.varga.interpretation@v1`), shown since 2026-12-23 on the owner's approval, Pandit Shastri's review pending. No reading of a planet's
placement in a divisional chart is drafted: no verse read gives one.

**Shown** (the owner's display choice, brief of 2026-12-20): a Wealth answer the D2, a Property answer the D4, a
Children answer the D7, an Education answer the D24, as the answer's section `varga_factors` after `chart_factors`
(outlook, timing and year answers; never an out-of-scope or one-line reply): the divisional Lagna; the divisional sign
of each lord and kāraka the area's D1 answer names (2nd and 11th lords and Jupiter; the 4th lord, Mars, Jupiter and
Venus; the 5th lord and Jupiter; the 5th lord and Mercury), the D2 naming the Sun's or the Moon's hora; "vargottama in
the Dn" only where the Lagna or such a planet is in the same sign in the D1 and the Dn; then a framing line (no reviewed
interpretation, no meaning read). With the "In plain words" switch (or the preview token) the answer carries the
walkthrough of how each of those signs is worked out (`vargas-panel-v1`: the method once, one paragraph per point with
its D1 degree, part and count, the pending note; each sentence said once; no AI). The panel's glossary step skips the
section (its "vargottama" entry defines the D9's). The chart page has tabs D2, D4, D7 and D24 (`POST /api/v1/vargas`,
stateless): each chart with its method and verse, the Lagna and the nine grahas with their D1 position, part, sign,
house and same-sign flag, the notes, and the walkthrough for every point.

**Guards.** Every text passes `composition/varga_guard.py` (no verdict, certainty, outcome, ranking or fear word, no word
naming a sex, no count of children) and the evaluative, ranking, marriage, children and Children-answer guards. **The
D7:** every children hard guard applies. The D7's result is never called odd or even (only the D1 sign is, to start the
count); a D7 or Saptamsha question about odd or even signs, a sex or a sex word is answered "JyotAI does not predict a
child's sex."; one about how many or whether the D7 shows, promises or denies children gets the whether-or-count line
(`questions/children_scope.py`); "What does my D7 say about children?" gets the Children answer with the D7 facts.
Router words: d2 and "hora chart" → Wealth, d4 and chaturthamsha → Property, d7 and saptamsha → Children, d24,
chaturvimshamsha and siddhamsha → Education.

**Cross-check** (`docs/validation/VARGAS-CROSSCHECK.md`, `python -m astrologer.validation.vargas_crosscheck`): three
synthetic charts against the edition's printed tables (120 of 120), an independent published D7 table (59 of 60, the
one difference the page's own misprinted breakpoint), an independent D24 rule and example, rule statements for the D2
and D4, and the edition's worked examples (4 of 5 agree; the D7 example is the edition's slip); the owner's AstroSage
printout (private): D2 and D4 10 of 10, D24 8 of 10 (Rahu and Ketu: mean nodes), D7 7 of 10 (nodes, and a Lagna the
printout appears to read with whole degrees).

## BPHS Dasha-phala v.89 candidate methodology

`bphs.timing.vimshottari.career.9th_lord.in_10.md.v1` is a separately governed,
non-production candidate. Its local selected-edition locator is printed p. 440 / PDF p. 438,
*अथ दशाफलाध्यायः / Dasha-phala* v.89:
`कर्मस्थानस्थ पञ्चमेशदशा सम्पत्करी भवेत् । दशमस्थ धर्मेशदशा राज्यप्रदायिनी ॥ ८९ ॥`.
The candidate admits only the second, grammatically independent clause: the Dasha of the D1
ninth-house lord when placed in the D1 tenth house is described as `rājya-pradāyinī`.

The predicate is `MD.lord == D1.house.9.lord AND D1.house_lord.9.placement_house == 10`.
It consumes existing deterministic D1 lord/placement facts and canonical Vimshottari MD intervals,
emits only `BROAD_PERIOD`, and preserves the complete MD as `source_interval` while clipping only
the requested-horizon `effective_window`. It remains outside the active v2 release, production API
selection, and Ask workflow.

The candidate does not admit v.89's separate fifth-lord prosperity clause, v.88's conjunction or
aspect extension, or vv.90–95's relative-house/adverse-condition clauses. Its bounded meaning is
status-related timing context only; it does not establish employment, promotion, a government
position, salary or wealth increase, authority acquisition, any exact event or date, or predictive
certainty.

## The methods as implemented, approved (NEXT-V130, 2026-12-25)

Pandit Shastri answered the open questions of method in the review packs, relayed by the owner: **approved as currently implemented**.
No calculation changed. It covers the koota tables and their variants, the conditions of the yogas, the combustion orbs and their
units, the counting and scope of transits, the two horas (the cyclical one is not used), the D4 beside a Property answer, the D7
against the edition's table slips, the direction of the D24, vargottama outside the D9, the smaller questions on P2-P5, and the area
tags and kārakas of the final review pack.

- **Record:** `knowledge/data/jyotish-method-answers.json`, 47 questions, each bound to the SHA-256 of its text as printed: a question
  that changes is open again. `knowledge/method_answers.py` reads it; `knowledge/review_status.py` words the evidence from it.
- **It is an approval of what JyotAI does.** It is not a page check of a source and names no verse, and no text says otherwise.
- **Not answered:** questions 3, 10 and 14 of the final review pack, which ask for the wording of held verses.
