export type BirthInput = {
  display_name?: string | null;
  place_name?: string | null;
  birth_date: string;
  birth_time: string;
  timezone: string;
  latitude: number;
  longitude: number;
};

export type Planet = {
  body: string;
  sign: string;
  degree_in_sign: string | number;
  /** D1 only: degree within the sign as DD°MM′ (server-formatted, minutes truncated). */
  degree_in_sign_dms?: string | null;
  house_number: number;
  retrograde?: boolean | null;
  motion_speed?: string | number | null;
  nakshatra?: { nakshatra: string; pada: number };
};

export type TransitPlanet = Omit<Planet, "nakshatra" | "house_number"> & {
  nakshatra: string;
  pada: number;
};

export type House = { number: number; sign: string };

export type Chart = {
  methodology: { chart_type: string };
  ascendant?: { sign: string; degree_in_sign: string | number; degree_in_sign_dms?: string | null; nakshatra: { nakshatra: string; pada: number } };
  houses: House[];
  planets: Planet[];
};

export type Context = {
  birth_input: BirthInput;
  requested_as_of: string;
  normalized_as_of_utc: string;
  d1: Chart;
  d9: Chart;
  d10: Chart;
  active_dasha: {
    instant: string;
    mahadasha: { lord: string; start: string; end: string };
    antardasha: { lord: string; start: string; end: string };
  };
  transit_snapshot: { normalized_utc_instant: string; positions: TransitPlanet[] };
  /** NEXT-TRANSITS-01: combustion of the D1's planets (absent from an older API). */
  d1_combustion?: { facts: CombustionFact[] } | null;
};

/** NEXT-TRANSITS-01: whether a planet is closer to the Sun than its orb (a calculated fact). */
export type CombustionFact = { body: string; separation: string | number; orb: string | number; retrograde_orb: boolean; combust: boolean };

export type Intent = {
  intent_id: string;
  domain: string;
  shape: string;
  temporal_intent: string;
  requires_timing: boolean;
  time_range?: { start_date: string; end_date: string } | null;
  unresolved_relative_time?: string | null;
};

export type Routing = {
  status: "routable" | "needs_clarification" | "unsupported";
  intents: Intent[];
  issues: string[];
};

export type Evidence = {
  rule_id: string;
  rule_version: string;
  domain: string;
  evaluation_status: string;
  evidence_direction: string;
  posture: string;
  resolved_facts: { fact_id: string; value: unknown }[];
  condition_trace: unknown;
  governance_provenance: Record<string, unknown>;
  fact_provenance: Record<string, unknown>;
};

export type Selection = {
  question_intent: Intent;
  selected_matched: Evidence[];
  relevant_unmatched: Evidence[];
  relevant_unknown: Evidence[];
  excluded: { rule_id: string; rule_version: string; domain: string; exclusion_reason: string }[];
  capability_summary: {
    timing_requested: boolean;
    timing_answerability_established: boolean;
    has_matched_evidence: boolean;
  };
};

// NEXT-LAUNCH-01: one part of a combined question, aligned with its intent and answer;
// present only for a combined question.
export type AnsweredPart = {
  intent_id: string;
  question: string;
  guarded: boolean;
};

// NEXT-HINDI-01: present only on a Hindi response (a request with language "hi"): the English
// texts kept for expert review (admitted rules, paraphrases, commentaries), one note about them,
// any sentence without Hindi, and an English fallback when a Hindi text failed its guard.
export type Localization = {
  language: "hi";
  texts_version: string;
  english_pending_review: string[];
  pending_note?: string | null;
  // NEXT-V1-ENABLE-ALL: the Hindi of the rule texts is owner-approved, the expert's review pending.
  owner_approved_note?: string | null;
  // NEXT-V130: a reading's Hindi is shown, which Pandit Shastri reviewed; with the date.
  hindi_reviewed_note?: string | null;
  untranslated: string[];
  fallback?: "english" | null;
};

export type AnalysisResult = {
  context: Context;
  routing: Routing;
  selections: Selection[];
  answers: DetailedComposedAnswer[];
  parts?: AnsweredPart[];
  localization?: Localization;
};

export type ComposedAnswer = {
  answer: string;
  referenced_evidence_item_ids: string[];
  timing_answered: boolean;
  corpus_limitation: boolean;
  interpretation_contract_sha256: string;
  manifest_id: string;
  manifest_version: string;
};

export type DetailedEvidence = {
  placement_explanation: string;
  reviewed_statement: string;
  question_framing: string;
  source_work: string;
  source_section: string;
  source_reference?: string | null;
  chart_scope: "D1/Rashi";
  posture: "static/contextual";
  domain: string;
  /** NEXT-ADMIT-02: reviewer weight, display order only (secondary is shown as "Supporting"). */
  weight?: "primary" | "secondary";
  /** NEXT-ADMIT-02 (X2): the rule lord's sign dignity, a calculated modifier only. */
  lord_dignity?: string | null;
};

export type ReviewTypeLabel =
  | "Independent reviewer (Pandit Shastri, Acharya)"
  | "Project-owner review (not independently certified)"
  | "Project interpretive convention, reviewer-approved; no source verse identified"
  | ReviewedLabel;

/** NEXT-THEMES-01: one cited rule's review type, from its existing record. Disclosure only. */
export type RuleReviewType = {
  rule_id: string;
  review_type: ReviewTypeLabel;
  /** NEXT-V170: when Pandit Shastri decided a rule by name ("28 Dec 2026"). */
  reviewed_on?: string;
};

/** NEXT-PROVISIONAL-01: the full justification of a provisional rule (evidence disclosure). */
export type ProvisionalJustification = {
  source_work: string;
  locator: string;
  original_text: string;
  /** NEXT-CHILDREN-GUARD-01: original_text is the server's held notice in place of a source verse with a child-sex or childlessness clause, or (NEXT-V122) a word of misfortune (the verse stays in the review pack). */
  original_text_held?: boolean;
  /** null while the rule's wording is held (NEXT-MARRIAGE-01); the translation stays in the review pack. */
  draft_translation: string | null;
  interpretive_reasoning: string;
  conventions: string[];
  confidence: "high" | "medium" | "low";
  /** NEXT-V126: names the owner's adoption with its date; "(pending)" until the owner approves. */
  author: string;
  status: "provisional";
  transcription_notes?: string | null;
  held_reason?: string | null;
};

/** NEXT-PROVISIONAL-01: a matched provisional item. NEXT-GENERAL-APPROVAL: returned by default when
 * the reviewer's general approval covers it, else (DRAFT) only with include_provisional. Never a
 * reviewed rule either way. */
export type ProvisionalInterpretation = {
  rule_id: string;
  rule_version: string;
  tier: "provisional";
  badge: "Provisional · high confidence" | "Provisional · medium confidence" | "Provisional · low confidence" | GeneralApprovalLabel | ReviewedLabel | OwnerApprovedLabel;
  /** NEXT-V11-REVIEWED: the date of the expert's review ("23 Dec 2026"), with the reviewed label. */
  reviewed_on?: string;
  /** NEXT-V125: approved with the review packs, as a whole, or individually (with what was asked
   * and decided in `review_note`). */
  review_scope?: "whole" | "individual";
  review_note?: string;
  /** NEXT-GENERAL-APPROVAL: absent from an API older than this field (read as DRAFT). */
  approval?: "DRAFT" | "REVIEWER_GENERAL_APPROVAL" | "REVIEWER_APPROVED" | "OWNER_APPROVED_REVIEW_PENDING" | "OWNER_APPROVED_FINAL";
  /** NEXT-GENTLE-LIVE: the release of a gentler wording shown in place of a held one. */
  wording_release?: string;
  domain: string;
  placement_explanation: string;
  statement: string;
  fact_ids: string[];
  corpus_release: string;
  justification: ProvisionalJustification;
  /** NEXT-MARRIAGE-01: the statement is the held notice, not a reading of the verse. */
  wording_held?: boolean;
  /** NEXT-MARRIAGE-02: a matched provisional rule, or a provisional signification term. */
  /** NEXT-GENERAL-APPROVAL: "timing" is a Career timing reading, with its calculated periods. */
  kind?: "rule" | "signification" | "timing";
  periods?: string[];
};

/** NEXT-EXPLAIN-01: one validated "In plain words" paragraph and the ids it explains. */
export type PlainWordsParagraph = {
  /** NEXT-PLAINWORDS-01: "dasha" is the deterministic panel's Dasha walkthrough.
   * NEXT-TIMING-FIX: "commentary" is one of the astrologer's commentaries, shown word for word. */
  topic: "derivation" | "dasha" | "commentary" | "term" | "rule" | "no_date_or_ranking" | "provisional";
  text: string;
  cites: string[];
  evidence_item_ids: string[];
  fact_ids: string[];
  rule_ids: string[];
  glossary_ids: string[];
  provisional: boolean;
  /** NEXT-PLAINWORDS-01: a provisional paragraph's own badge ("Provisional · medium confidence"). */
  badge?: string;
  /** NEXT-GENERAL-APPROVAL: the paragraph explains an item under general approval (shown by default). */
  general_approval?: boolean;
  /** NEXT-V11-REVIEWED: the date of the expert's review, on a paragraph with the reviewed label. */
  reviewed_on?: string;
  /** NEXT-TIMING-FIX: on a "commentary" paragraph, the commentary with its label, reviewer and sources
   * (`badge` repeats the label). */
  commentary?: ShownCommentary;
};

/** NEXT-EXPLAIN-01: an AI explanation of the deterministic answer (present only when the
 * server's explainer flag is on and every paragraph passed the validator). NEXT-EXPLAIN-02
 * ("facts by reference"): every fact in a paragraph's text was rendered by the server from the
 * answer; `cites` are the references the model wrote (e.g. "fact:lord10"). */
export type PlainWordsExplanation = {
  /** NEXT-PLAINWORDS-01: "plain-words-deterministic-v1" is the panel written from fixed texts and
   * owner-approved paraphrases, with no language model (model_id "none"). */
  explainer_version: "plain-words-v2" | "plain-words-deterministic-v1";
  template_version?: string;
  paraphrase_corpus?: string;
  /** NEXT-TIMING-FIX: the release the panel's commentaries come from, when it shows any. */
  commentary_release?: string;
  glossary_owner_approved?: boolean;
  prompt_version: string;
  validator_version: string;
  packet_version: string;
  glossary_id: string;
  glossary_version: string;
  glossary_status: "PROVISIONAL" | "APPROVED";
  language: "en";
  provider_id: string;
  model_id: string;
  input_sha256: string;
  paragraphs: PlainWordsParagraph[];
};

/** NEXT-ASTRO-VIEW-01: one paragraph of the Astrologer's view, rendered by the server (every
 * planet, sign, house, date and number came from a reference); `cites` are the references used. */
/** NEXT-COMMENTARY-01: a piece of a paragraph; `commentary` (an id) marks a reviewed commentary
 * shown verbatim. */
export type AstroViewSegment = { text: string; commentary?: string };
export type AstroViewParagraph = { text: string; cites: string[]; segments?: AstroViewSegment[] };
/** NEXT-COMMENTARY-01: a commentary the view shows, unlocked by the expert reviewer.
 * NEXT-COMMENTARY-02: `label` is what the reader sees with it: "Reviewed by Pandit Shastri" once
 * he approved it, or the general-approval label before it (owner's record, 2026-12-06). */
export type GeneralApprovalLabel = "Approved by Pandit Shastri (general approval); itemised review after launch";
export type ReviewedLabel = "Reviewed by Pandit Shastri";
/** NEXT-GENTLE-LIVE: a gentler wording of a held reading. */
export type OwnerApprovedLabel = "Owner-approved, not independently certified";
export type CommentaryLabel = ReviewedLabel | GeneralApprovalLabel | OwnerApprovedLabel;
export type ShownCommentary = {
  commentary_id: string;
  commentary_version: string;
  label: CommentaryLabel;
  reviewer: string;
  sources: string[];
  reviewed_on?: string;
};

/** NEXT-ASTRO-VIEW-01: the AI-written explanation under the panel, fetched after the answer is
 * shown (POST /api/v1/astro-view with the answer's ticket) and sent only when every check and the
 * judge accepted it. The writer and the judge never saw a chart value: the server put each value
 * in place of its reference. */
export type AstrologersView = {
  view_version: "astro-view-v1";
  input_version: string;
  writer_prompt_version: string;
  judge_prompt_version: string;
  checks_version: string;
  provider_id: string;
  writer_model: string;
  judge_model: string;
  input_sha256: string;
  mentions_provisional: boolean;
  writer_latency_ms: number;
  judge_latency_ms: number;
  cached: boolean;
  paragraphs: AstroViewParagraph[];
  /** NEXT-COMMENTARY-01: present only when the view shows a reviewed commentary. */
  commentaries?: ShownCommentary[];
  commentary_release?: string;
};

/** NEXT-ASTRO-VIEW-01: the view for a ticket, or "unavailable" (rejected, failed, timed out,
 * used or unknown; no reason is given). */
export type AstroViewResponse = { status: "ready"; view: AstrologersView } | { status: "unavailable" };

export type DetailedComposedAnswer = ComposedAnswer & {
  /** NEXT-YOGAS-01: beside a Career answer the Raja yogas met in the D1, beside a Wealth answer the
   * Dhana yogas, as calculated facts; present only when one is met. Never part of the answer. */
  yogas?: YogasResponse;
  /** NEXT-VARGAS-01: beside a Wealth (D2), Property (D4), Children (D7) or Education (D24) answer,
   * the walkthrough of its divisional facts (the answer's ``varga_factors`` section); present only
   * with the "In plain words" switch or an approved reading. */
  vargas?: VargaInAnswer;
  rule_review_types?: RuleReviewType[];
  /** NEXT-V150: absent from an older API and from a guard or one-line reply. */
  texts_say?: TextsSay | null;
  in_short?: string[];
  /** NEXT-VOICE: the answer in the astrologer's voice; absent from an older API. */
  voice?: Voice | null;
  plain_words?: PlainWordsExplanation;
  /** NEXT-ASTRO-VIEW-01: present only with the view on (ASTRO_VIEW_ENABLED or the preview token)
   * when a view may come; single-use, exchanged for the view after the answer is shown. */
  astro_view_ticket?: string;
  provisional_interpretations?: ProvisionalInterpretation[];
  claim_ledger?: CareerClaimLedger | null;
  career_answer_plan?: CareerAnswerPlan | null;
  consultation_sections?: ConsultationSection[];
  why_it_applies?: string[];
  reviewed_interpretations?: string[];
  limitations?: string[];
  evidence?: DetailedEvidence[];
  narrative?: {
    summary: string;
    explanation: string;
    question_relevance: string;
    follow_up?: string | null;
  } | null;
  timing?: CareerTimingContext | null;
  /** NEXT-COMPARE-02: a factual side-by-side of two calendar years; never a ranking. */
  career_comparison?: CareerYearComparison | null;
};

export type ComparisonSentence = {
  text: string;
  basis: "fact" | "rule" | "fixed";
  claim_ids: string[];
  fact_ids: string[];
  rule_ids: string[];
  calc_method_ids: string[];
};

export type ComparisonTimingIndication = {
  claim_id: string;
  rule_id: string;
  label: string;
  reviewed_statement: string;
  source_reference: string;
  precision: "BROAD_PERIOD" | "SUB_PERIOD";
  local_span: string;
};

export type CareerYearColumn = {
  year: number;
  dasha_segments: PlannedDashaSegment[];
  periods: ComparisonSentence[];
  lord_facts: ComparisonSentence[];
  timing_status: "MATCH" | "NO_MATCH" | "UNKNOWN" | "UNSUPPORTED" | "NOT_EVALUATED";
  timing_indications: ComparisonTimingIndication[];
  timing: ComparisonSentence[];
  co_references: ComparisonSentence[];
  dasha_interpretation: ComparisonSentence;
  manifest_id: string;
  manifest_version: string;
  methodology_version: string;
  timing_release_id: string;
  timing_release_version: string;
  synthesis_version?: string | null;
  answer_plan_version?: string | null;
};

export type CareerYearComparison = {
  view_version: "comparison-view-v1";
  comparison_mode: "SIDE_BY_SIDE";
  ranking_status: "unsupported";
  unit: "calendar_year";
  years: [number, number];
  direct: ComparisonSentence[];
  differences: ComparisonSentence[];
  natal_shared: ComparisonSentence[];
  columns: [CareerYearColumn, CareerYearColumn];
  why_no_ranking: ComparisonSentence[];
  limitations: ComparisonSentence[];
};

export type DashaContextSentence = { text: string; fact_ids: string[] };

export type SynthesisLink = {
  link_type: "SAME_PLANET" | "SAME_HOUSE" | "SAME_PERIOD";
  claim_id: string;
  claim_label: string;
  claim_subject?: string | null;
  claim_fact_ids: string[];
  claim_rule_ids: string[];
  dasha_fact_ids: string[];
  /** Admitted Dasha interpretation rules only; empty when none are admitted. */
  dasha_rule_ids: string[];
  /** Calculation methodology provenance; never a rule. */
  calc_method_ids: string[];
  segment_ids: string[];
  period_role?: "Mahadasha" | "Antardasha" | null;
  period_lord?: string | null;
  period_span?: string | null;
  period_covers_year?: boolean;
  shared_reference: string;
  text: string;
};

/** One rendered sentence and the ids it was generated from (sentence-to-fact mapping). */
export type SynthesisSentence = {
  text: string;
  claim_ids: string[];
  fact_ids: string[];
  rule_ids: string[];
  calc_method_ids: string[];
};

export type CareerSynthesis = {
  synthesis_version: string;
  year: number;
  reviewed_claim_ids: string[];
  links: SynthesisLink[];
  year_spanning_claim_ids?: string[];
  out_of_scope: string[];
};

export type ConsultationSection = {
  kind: "direct" | "glance" | "why" | "period_themes" | "natal" | "dasha" | "dasha_context" | "timing" | "limit" | "chart_factors" | "periods" | "timing_status" | "d9_factors" | "varga_factors";
  text: string;
  fact_sentences?: DashaContextSentence[];
  framing?: string | null;
  interpretation_rule_ids?: string[];
  synthesis_links?: SynthesisLink[];
  synthesis_sentences?: SynthesisSentence[];
};

export type LinkageFact = {
  fact_id: string;
  name: string;
  status: "KNOWN" | "UNKNOWN" | "NOT_APPLICABLE";
  value: boolean | number | string | number[] | null;
  source_fact_ids: string[];
  note: string | null;
};

export type DashaLordLinkage = { lord: string; facts: LinkageFact[] };

export type DashaPairLinkage = {
  methodology: { methodology_id: string; reference_point: "d1_lagna"; house_system: "whole_sign"; rahu_ketu_aspects: "unmodeled" };
  mahadasha: DashaLordLinkage;
  antardasha: DashaLordLinkage;
  ad_house_from_md: LinkageFact;
};

export type DashaInterpretationClaim = {
  rule_id: string;
  rule_version: string;
  source_locator: string;
  permitted_wording: string;
  segment_id: string;
  mahadasha_lord: string;
  antardasha_lord: string;
  matched_fact_ids: string[];
};

export type DashaInterpretationSlot = {
  corpus_manifest_id: string;
  corpus_manifest_version: string;
  claims: DashaInterpretationClaim[];
};

export type CareerAnswerPlan = {
  plan_version: string;
  question_intent: Intent;
  requested_time_scope?: { start_date: string; end_date: string } | null;
  signification_corpus_version?: string | null;
  period_themes?: SynthesisSentence[];
  calculated_fact_ids: string[];
  matched_claim_ids: string[];
  timing_evidence_ids: string[];
  timing_references: string[];
  dasha_segments: PlannedDashaSegment[];
  approved_source_locators: string[];
  limitation_ids: string[];
  answerability: "REVIEWED_TIMING_CONTEXT" | "NATAL_CONTEXT_ONLY" | "FACTS_ONLY" | "UNKNOWN" | "UNSUPPORTED";
  dasha_linkages?: { segment_id: string; linkage: DashaPairLinkage; tenth_lord?: { fact_id: string; value: string } | null }[];
  dasha_interpretation?: DashaInterpretationSlot | null;
  synthesis?: CareerSynthesis | null;
  tenth_lord_facts?: { fact_id: string; value: string }[];
  tenth_lord_dignity?: string | null;
  tenth_lord_dignity_fact_ids?: string[];
};

export type PlannedDashaSegment = {
  segment_id: string;
  mahadasha_lord: string;
  antardasha_lord: string;
  mahadasha_start: string;
  mahadasha_end: string;
  antardasha_start: string;
  antardasha_end: string;
  effective_start: string;
  effective_end: string;
  local_start: string;
  local_end: string;
};

export type CareerClaimLedger = {
  ledger_version: string;
  domain: "career";
  question_shape: string;
  requested_question_shape: string;
  claims: {
    claim_id: string;
    kind: "CALCULATED_FACT" | "APPROVED_INTERPRETATION" | "APPROVED_TIMING_INTERPRETATION" | "INSUFFICIENT_EVIDENCE" | "UNSUPPORTED_REQUEST";
    evaluation_status: "MATCH" | "NO_MATCH" | "UNKNOWN" | "NOT_EVALUATED" | "UNSUPPORTED";
    fact_ids: string[];
    rule_ids: string[];
    evidence_item_ids: string[];
    calculation_version: string;
    methodology_version: string;
    source_reference: string;
    permitted_wording: string;
    timing_reference?: string | null;
    authorized_precision?: string | null;
    missing_evidence: string[];
    period_lords?: string[];
  }[];
};

export type CareerTimingContext = {
  domain: "career";
  timing_answerability_established: boolean;
  status: "MATCH" | "NO_MATCH" | "UNKNOWN" | "UNSUPPORTED";
  scope?: "requested_range" | "default_40_year_horizon" | "historical_unbounded" | "precision_unsupported";
  requested_start_date?: string | null;
  requested_end_date?: string | null;
  calendar_timezone_offset?: string | null;
  evaluated_start?: string | null;
  evaluated_end?: string | null;
  partially_supported?: boolean;
  timing_release_id: string;
  timing_release_version: string;
  windows: {
    rule_id: string;
    precision: "BROAD_PERIOD" | "SUB_PERIOD";
    source_start: string;
    source_end: string;
    effective_start: string;
    effective_end: string;
    mahadasha_lord?: string | null;
    antardasha_lord?: string | null;
    why_this_period_applies: string;
    reviewed_statement: string;
    limitations: string[];
    source: {
      source_work: string;
      section: string;
      verse: string;
      chart_scope: "D1/Rashi";
      dasha_scope: string;
      precision: "BROAD_PERIOD" | "SUB_PERIOD";
    };
  }[];
  message: string;
  /** Deprecated one-rule v1 compatibility fields. Use per-window metadata. */
  precision?: "BROAD_PERIOD" | "SUB_PERIOD" | null;
  reviewed_statement?: string | null;
  why_this_period_applies?: string | null;
  limitations?: string[];
};

export type AnalyzeRequest = { birth_input: BirthInput; as_of: string; question: string; include_provisional?: boolean };

export type ConsultationState = {
  consultation_id: string;
  turn_id: string;
  domain: string | null;
  intent: Intent | null;
  claim_ids: string[];
  evidence_item_ids: string[];
  timing_references: string[];
  manifest_id: string;
  manifest_version: string;
  methodology_version: string;
  timing_release_id: string;
  timing_release_version: string;
  limitation: boolean;
};

export type ConsultationResponse = {
  state: ConsultationState;
  analysis: AnalysisResult | null;
  reply: string | null;
  status: "answered" | "clarification" | "unsupported";
  source_references: string[];
  resolved_claim_ids: string[];
  resolved_evidence_item_ids: string[];
  resolved_timing_references: string[];
  consultation_sections?: ConsultationSection[];
  /** Plain-language follow-up options; ids travel only in claim_ids. */
  choices?: ConsultationChoice[];
  career_comparison?: CareerYearComparison | null;
  localization?: Localization;
};

export type ConsultationChoice = { label: string; question: string; claim_ids: string[] };

export type ConsultationMessage = { question: string; response: ConsultationResponse };

export type DashboardDomain = "career" | "wealth" | "education" | "business" | "children" | "spirituality" | "travel" | "friends";

export type DashboardInsight = {
  domain: DashboardDomain;
  answers: DetailedComposedAnswer[];
  has_matched_evidence: boolean;
  matched_count: number;
  unmatched_count: number;
  unknown_count: number;
  /** Without a matched rule: the area's other approved readings, as the consultation lists them,
   * or the line that none applies. Absent from an older API. */
  readings?: TextsSayGroup;
};

export type DashboardInsightsResult = { insights: DashboardInsight[]; localization?: Localization };

export type LocationSuggestion = {
  display_name: string;
  latitude: number;
  longitude: number;
  timezone: string;
  provider_id: string | null;
};

// NEXT-MATCHING-01: "Match two charts" (Ashtakoot Guna Milan), POST /api/v1/matching.
export type MatchSide = "bride" | "groom";
export type KootaId = "varna" | "vashya" | "tara" | "yoni" | "graha_maitri" | "gana" | "bhakoot" | "nadi";
export type MatchingRequest = { first: BirthInput; second: BirthInput; first_side: MatchSide; question?: string };
export type KootaResult = { koota: KootaId; name: string; max_points: number; points: number; compares: string; bride_value: string; groom_value: string; counts?: [number, number]; remainders?: [number, number]; source_ids: string[] };
export type MarsPlacement = { mars_sign: string; from_lagna: number; from_moon: number; from_venus: number };
export type MatchPerson = { chart: "first" | "second"; side: MatchSide; display_name?: string | null; moon: { sign: string; degree_in_sign: string; nakshatra: string; pada: number }; moon_degree_dms: string; lagna_sign: string; mars: MarsPlacement; mars_line: string };
export type TableSource = { source_id: string; title: string; url: string; accessed_on: string; cites: string; note: string };
export type MatchingParagraph = { topic: string; text: string; label?: string | null; reviewed_on?: string; koota?: KootaId | null };
export type MatchingPanel = { template_version: string; label: string; model_id: "none"; paragraphs: MatchingParagraph[] };
export type MatchingReply = { kind: "child" | "health" | "advice" | "mars" | "ranking" | "meaning" | "other"; text: string };
export type ShownReading = { reading_id: string; koota?: KootaId | null; text: string; label: string; reviewed_on?: string; sources: string[] };
export type MatchingResponse = {
  localization?: Localization;
  in_short?: string[];
  response_version: string;
  calculation_version: string;
  methodology: Record<string, string>;
  people: [MatchPerson, MatchPerson];
  kootas: KootaResult[];
  total: number;
  max_total: number;
  total_line: string;
  // NEXT-YOGAS-01: shown under the total (the published tables differ slightly).
  total_note?: string;
  notes: string[];
  exceptions_applied: false;
  sources: TableSource[];
  plain_words?: MatchingPanel;
  reply?: MatchingReply;
  interpretation_release: string;
  readings: ShownReading[];
};

// NEXT-YOGAS-01: "Yogas in your chart", POST /api/v1/yogas and beside Career and Wealth answers.
export type YogaShown = {
  yoga_id: string;
  kind: string;
  family: string;
  name: string;
  family_name: string;
  condition: string;
  met: string;
  planets: string[];
  houses: number[];
  source_ids: string[];
  source_note?: string;
};

export type YogaParagraph = { topic: "lagna" | "aspects" | "yoga" | "reading" | "pending"; text: string; label?: string | null; reviewed_on?: string; yoga_id?: string | null; heading?: string | null };

export type YogasPanel = { template_version: string; label: string; model_id: "none"; paragraphs: YogaParagraph[] };

export type ShownYogaReading = { reading_id: string; kind: string; text: string; label: string; reviewed_on?: string; source_ids: string[] };

export type YogaSource = { source_id: string; work: string; locator: string; quote: string; url?: string | null; cite: string; note?: string };

export type YogasResponse = {
  localization?: Localization;
  in_short?: string[];
  response_version: string;
  calculation_version: string;
  domain?: "career" | "wealth" | null;
  lead: string;
  yogas: YogaShown[];
  notes: string[];
  sources: YogaSource[];
  plain_words?: YogasPanel | null;
  interpretation_release: string;
  readings: ShownYogaReading[];
};

// NEXT-VARGAS-01: the D2, D4, D7 and D24 (POST /api/v1/vargas and beside four areas' answers).
export type VargaKey = "d2" | "d4" | "d7" | "d24";

export type VargaPoint = {
  body: string;
  d1_sign: string;
  d1_degree: string;
  parts: number;
  part_number: number;
  sign: string;
  house_number: number;
  hora?: "sun" | "moon" | null;
  same_sign: boolean;
};

export type VargaParagraph = { topic: "method" | "point" | "reading" | "pending"; text: string; label?: string | null; reviewed_on?: string; body?: string | null };

export type VargaPanel = { template_version: string; label: string; model_id: "none"; chart_type: VargaKey; paragraphs: VargaParagraph[] };

export type ShownVargaReading = { reading_id: string; chart_type: VargaKey; text: string; label: string; reviewed_on?: string; source_ids: string[] };

export type VargaSource = { source_id: string; work: string; locator: string; quote: string; url?: string | null; cite: string; note?: string };

export type VargaChartShown = {
  chart_type: VargaKey;
  name: string;
  method: string;
  source_ids: string[];
  lagna: VargaPoint;
  planets: VargaPoint[];
  houses: { number: number; sign: string }[];
  plain_words?: VargaPanel | null;
  readings: ShownVargaReading[];
};

export type VargasResponse = {
  localization?: Localization;
  in_short?: string[];
  response_version: string;
  calculation_version: string;
  lead: string;
  charts: VargaChartShown[];
  notes: string[];
  sources: VargaSource[];
  interpretation_release: string;
};

export type VargaInAnswer = {
  response_version: string;
  calculation_version: string;
  domain: "wealth" | "property" | "children" | "education";
  chart_type: VargaKey;
  name: string;
  plain_words?: VargaPanel | null;
  readings: ShownVargaReading[];
  interpretation_release: string;
};

// NEXT-TRANSITS-01: "Transits now" (POST /api/v1/transits). Calculated facts; fixed texts.
export type TransitShown = {
  body: string;
  name: string;
  sign: string;
  degree_in_sign_dms: string;
  nakshatra: string;
  pada: number;
  retrograde: boolean;
  house_from_lagna: number;
  house_from_moon: number;
  entered_on: string;
  entered_from: string;
  entered_at_utc: string;
  leaves_on: string;
  leaves_for: string;
  leaves_at_utc: string;
  line: string;
  moon_line?: string | null;
};

export type TransitParagraph = { topic: "basis" | "sign" | "reading" | "dates" | "nodes" | "pending"; text: string; label?: string | null; reviewed_on?: string; heading?: string | null };

export type TransitsPanel = { template_version: string; label: string; model_id: "none"; paragraphs: TransitParagraph[] };

export type ShownTransitReading = { reading_id: string; body: string; house_from_moon: number; text: string; label: string; reviewed_on?: string; source_ids: string[] };

export type TransitsResponse = {
  localization?: Localization;
  in_short?: string[];
  response_version: string;
  calculation_version: string;
  instant_utc: string;
  date_label: string;
  requested_date?: string | null;
  timezone: string;
  natal_lagna_sign: string;
  natal_moon_sign: string;
  lead: string;
  highlighted: TransitShown[];
  planets: TransitShown[];
  notes: string[];
  plain_words?: TransitsPanel | null;
  interpretation_release: string;
  readings: ShownTransitReading[];
};

// NEXT-V150: the full Dasha timeline (POST /api/v1/dasha/timeline): periods only, no prose.
export type TimelinePeriod = { lord: string; start: string; end: string; status: "completed" | "current" | "upcoming"; running_at_birth: boolean };
export type TimelineAntardasha = TimelinePeriod & { before_birth: boolean };
export type TimelineMahadasha = TimelinePeriod & { antardashas: TimelineAntardasha[]; before_birth?: undefined };
export type DashaTimelineResponse = {
  response_version: string;
  calculation_version: string;
  birth_instant: string;
  as_of: string;
  timezone: string;
  as_of_in_cycle: boolean;
  mahadashas: TimelineMahadasha[];
};

// NEXT-V150: "What the texts say for your chart", at the top of a domain answer.
export type TextsSayItem = { kind: string; reading_id: string; heading?: string | null; text: string; label: string; reviewed_on?: string; periods?: string[] };
/** NEXT-V160: "Your house lords", POST /api/v1/house-lords. */
export type HouseLordShown = { house: number; planet: string; placement_house: number; heading: string; readings: TextsSayItem[]; note?: string | null };
export type HouseLordsResponse = { in_short?: string[]; response_version: string; readings_release: string; lead: string; note: string; lords: HouseLordShown[]; localization?: Localization };
/** NEXT-VOICE: "reply" is a guarded or fixed reply; the others follow the approved shape. */
export type VoiceParagraph = { kind: "direct" | "chart" | "day" | "timing" | "step" | "offer" | "reply"; text: string };
export type Voice = { response_version: string; paragraphs: VoiceParagraph[]; note?: string | null; reading_ids: string[]; follow_ups: { question: string }[] };
export type TextsSayGroup = { scope: "area" | "chart"; title: string; note?: string | null; items: TextsSayItem[] };
export type TextsSay = { response_version: string; lead?: string | null; groups: TextsSayGroup[] };
// NEXT-V180: "In short" for the birth chart and the Dasha timeline.
export type InShortResponse = { chart: string[]; dasha: string[]; localization?: Localization };
