"""Typed contracts for the narrow LLM composition boundary.

These models deliberately contain no chart, birth, ephemeris, fact values, or
source text.  A transport implementation receives only ``CompositionProviderRequest``.
"""

from datetime import date, datetime
from typing import Final, Literal, Protocol

from pydantic import BaseModel, ConfigDict, Field, model_validator

from astrologer.astrology.dasha_linkage import DashaPairLinkage
from astrologer.composition.career_claims import CareerClaimLedger
from astrologer.composition.texts_say_models import TextsSay
from astrologer.composition.varga_models import VargaInAnswer
from astrologer.composition.voice_models import Voice
from astrologer.composition.yoga_models import YogasResponse
from astrologer.questions.models import QuestionIntent, ResolvedTimeRange


class _FrozenModel(BaseModel):
    model_config = ConfigDict(frozen=True, extra="forbid")


class AnswerCompositionPolicy(_FrozenModel):
    """Versioned, non-overridable rules for composing governed evidence."""

    policy_id: Literal["governed-answer-composition"] = "governed-answer-composition"
    policy_version: Literal["v1"] = "v1"
    prompt_version: Literal["governed-answer-composition-prompt-v1"] = (
        "governed-answer-composition-prompt-v1"
    )
    require_evidence_references: Literal[True] = True
    prohibit_timing_without_answerability: Literal[True] = True

    def system_instructions(self, *, static_context_only: bool = False) -> str:
        """Return the complete fixed instruction set; callers cannot weaken it."""
        instructions: tuple[str, ...] = (
            "You are JyotAI's constrained language composer.",
            "Explain only the supplied governed evidence. Do not calculate astrology.",
            "Do not add or infer Jyotish doctrine, chart facts, houses, signs, aspects, ",
            "yogas, dashas, transits, strengths, dignities, outcomes, or timing.",
            "A TRUE item may be described only through its reviewed_statement and scope_notes.",
            "A FALSE item means that its governed rule did not match; it is not opposite evidence.",
            "An UNKNOWN item is unresolved; do not treat it as FALSE or repair it.",
            "Do not turn absent evidence into a negative astrological conclusion.",
            "Keep the supplied domain boundary. Do not mention excluded domains.",
            "timing_answerability_established is authoritative. When false, do not give a ",
            "date, period, forecast window, or answer to when; state that timing is "
            "not established.",
            "Do not present astrology as scientific certainty or guarantee health, legal, "
            "or financial outcomes.",
            "Return exactly one JSON object with only answer and timing_answered. Do not return "
            "evidence IDs, rule IDs, corpus_limitation, or any other control fields.",
            "The application, not you, attaches deterministic supporting evidence IDs and "
            "corpus limitation status.",
            "timing_answered must be false unless timing answerability is explicitly true.",
        )
        if static_context_only:
            instructions += (
                "This request is timing-unavailable. Explain static/contextual governed "
                "evidence only; do not attempt to answer the user's timing question.",
            )
        return "\n".join(instructions)


DEFAULT_COMPOSITION_POLICY = AnswerCompositionPolicy()


class CompositionProviderRequest(_FrozenModel):
    """The complete and only payload an LLM transport is allowed to receive."""

    system_instructions: str = Field(min_length=1)
    user_payload_json: str = Field(min_length=1)
    # NEXT-EXPLAIN-02: the JSON schema the output must follow, for providers that can enforce
    # one (structured outputs); a provider that cannot ignores it, and the caller validates.
    output_json_schema: dict[str, object] | None = None


class CompositionProviderResponse(_FrozenModel):
    """Raw structured text plus auditable provider/model identifiers."""

    output_json: str = Field(min_length=1)
    provider_id: str = Field(min_length=1, max_length=128)
    model_id: str = Field(min_length=1, max_length=256)
    # NEXT-EXPLAIN-01: token usage when the provider reports it (for cost accounting).
    input_tokens: int | None = Field(default=None, ge=0)
    output_tokens: int | None = Field(default=None, ge=0)
    # NEXT-ASTRO-VIEW-01: prompt-cache tokens (Anthropic reports them apart from input_tokens).
    cache_creation_input_tokens: int | None = Field(default=None, ge=0)
    cache_read_input_tokens: int | None = Field(default=None, ge=0)


class LanguageModelTransport(Protocol):
    """Provider adapter seam; implementations must not receive domain objects."""

    def complete(self, request: CompositionProviderRequest) -> CompositionProviderResponse:
        """Return one JSON-only model completion."""


class ComposedAnswer(_FrozenModel):
    """Validated language output tied to one immutable evidence contract and policy."""

    answer: str = Field(min_length=1, max_length=8000)
    referenced_evidence_item_ids: tuple[str, ...] = ()
    timing_answered: bool = False
    corpus_limitation: bool
    policy_id: str
    policy_version: str
    prompt_version: str
    interpretation_contract_sha256: str = Field(pattern=r"^[a-f0-9]{64}$")
    manifest_id: str
    manifest_version: str
    manifest_content_sha256: str = Field(pattern=r"^[a-f0-9]{64}$")
    provider_id: str
    model_id: str


class DetailedEvidence(_FrozenModel):
    """A renderer-safe, deterministic explanation of one selected rule."""

    placement_explanation: str
    reviewed_statement: str
    question_framing: str
    source_work: str
    source_section: str
    source_reference: str | None = None
    chart_scope: Literal["D1/Rashi"] = "D1/Rashi"
    posture: Literal["static/contextual"] = "static/contextual"
    domain: str
    # NEXT-ADMIT-02: reviewer weight (display order only, never a score) and the lord's sign
    # dignity as a calculated fact (a modifier only; it never changes the rule's result).
    weight: Literal["primary", "secondary"] = "primary"
    lord_dignity: str | None = None


class SeniorAstrologerNarrative(_FrozenModel):
    """Validated prose that augments, but never replaces, detailed evidence."""

    summary: str = Field(min_length=1, max_length=1600)
    explanation: str = Field(min_length=1, max_length=5000)
    question_relevance: str = Field(min_length=1, max_length=1600)
    follow_up: str | None = Field(default=None, max_length=600)


class CareerTimingWindowDisplay(_FrozenModel):
    """Application-owned governed timing window; never generated by the language model."""

    rule_id: str
    precision: Literal["BROAD_PERIOD", "SUB_PERIOD"]
    source_start: datetime
    source_end: datetime
    effective_start: datetime
    effective_end: datetime
    mahadasha_lord: str | None = None
    antardasha_lord: str | None = None
    why_this_period_applies: str
    reviewed_statement: str
    limitations: tuple[str, ...]
    source: "CareerTimingProvenance"


class CareerTimingProvenance(_FrozenModel):
    """User-safe source context for one governed timing window."""

    source_work: str
    section: str
    verse: str
    chart_scope: Literal["D1/Rashi"]
    dasha_scope: str
    precision: Literal["BROAD_PERIOD", "SUB_PERIOD"]


class CareerTimingContext(_FrozenModel):
    """Separate Ask display contract for the governed production Career timing release."""

    domain: Literal["career"] = "career"
    timing_answerability_established: bool
    status: Literal["MATCH", "NO_MATCH", "UNKNOWN", "UNSUPPORTED"]
    scope: Literal[
        "requested_range",
        "default_40_year_horizon",
        "historical_unbounded",
        "precision_unsupported",
    ] = "default_40_year_horizon"
    requested_start_date: date | None = None
    requested_end_date: date | None = None
    calendar_timezone_offset: str | None = None
    evaluated_start: datetime | None = None
    evaluated_end: datetime | None = None
    partially_supported: bool = False
    timing_release_id: str
    timing_release_version: str
    windows: tuple[CareerTimingWindowDisplay, ...] = ()
    message: str
    # Deprecated v1 fields retained only for one-rule responses so existing clients remain safe.
    # Mixed windows must use their mandatory per-window fields instead.
    precision: Literal["BROAD_PERIOD", "SUB_PERIOD"] | None = None
    reviewed_statement: str | None = None
    why_this_period_applies: str | None = None
    limitations: tuple[str, ...] = ()


class PlannedDashaSegment(_FrozenModel):
    """Calculated chronology intersecting the requested local calendar year."""

    segment_id: str
    mahadasha_lord: str
    antardasha_lord: str
    mahadasha_start: datetime
    mahadasha_end: datetime
    antardasha_start: datetime
    antardasha_end: datetime
    effective_start: datetime
    effective_end: datetime
    local_start: datetime
    local_end: datetime


class D1FactReference(_FrozenModel):
    """The value of one existing D1 derived fact, cited by its fact id (not a new fact)."""

    fact_id: str = Field(min_length=1)
    value: str = Field(min_length=1)


class DashaSegmentLinkage(_FrozenModel):
    """Deterministic chart-linkage facts for the lords of one planned Dasha segment."""

    segment_id: str
    linkage: DashaPairLinkage
    # The existing ``jyotish.d1.house.10.lord`` fact, so prose can name the 10th lord.
    tenth_lord: D1FactReference | None = None


class DashaInterpretationClaim(_FrozenModel):
    """One admitted Dasha interpretation rule that matched one planned segment."""

    rule_id: str
    rule_version: str
    source_locator: str = Field(min_length=1)
    permitted_wording: str = Field(min_length=1)
    segment_id: str
    mahadasha_lord: str
    antardasha_lord: str
    matched_fact_ids: tuple[str, ...]


class DashaInterpretationSlot(_FrozenModel):
    """Review-gated slot; only rules admitted to the Dasha corpus release can fill it."""

    corpus_manifest_id: str
    corpus_manifest_version: str
    claims: tuple[DashaInterpretationClaim, ...] = ()


class DashaContextSentence(_FrozenModel):
    """One rendered sentence and the linkage fact ids it was generated from."""

    text: str = Field(min_length=1)
    fact_ids: tuple[str, ...] = Field(min_length=1)


SynthesisLinkType = Literal["SAME_PLANET", "SAME_HOUSE", "SAME_PERIOD"]


class SynthesisLink(_FrozenModel):
    """One deterministic co-reference between a reviewed Career claim and a Dasha period.

    The link states only the shared reference (a planet, a house, or a time interval).  It
    carries no polarity, weight, or causal meaning.  ``dasha_rule_ids`` lists admitted Dasha
    interpretation rules for the period and is empty when none exist.  ``calc_method_ids``
    names the calculation methodology that produced the Dasha-side facts; a calculation
    method is provenance, never a rule, so it never appears in ``dasha_rule_ids``.

    ``claim_label`` and ``claim_subject`` are plain-language display labels (no ids);
    ``period_span`` is the period's local date span and ``period_covers_year`` records whether
    that period spans the whole asked year.
    """

    link_type: SynthesisLinkType
    claim_id: str = Field(min_length=1)
    claim_label: str = Field(min_length=1)
    claim_subject: str | None = None
    claim_fact_ids: tuple[str, ...] = Field(min_length=1)
    claim_rule_ids: tuple[str, ...] = Field(min_length=1)
    dasha_fact_ids: tuple[str, ...] = Field(min_length=1)
    dasha_rule_ids: tuple[str, ...] = ()
    calc_method_ids: tuple[str, ...] = Field(min_length=1)
    segment_ids: tuple[str, ...] = Field(min_length=1)
    period_role: Literal["Mahadasha", "Antardasha"] | None = None
    period_lord: str | None = None
    period_span: str | None = None
    period_covers_year: bool = False
    shared_reference: str = Field(min_length=1)
    text: str = Field(min_length=1)


class SynthesisSentence(_FrozenModel):
    """One rendered sentence and every id it was generated from (sentence-to-fact mapping)."""

    text: str = Field(min_length=1)
    claim_ids: tuple[str, ...] = ()
    fact_ids: tuple[str, ...] = ()
    rule_ids: tuple[str, ...] = ()
    calc_method_ids: tuple[str, ...] = ()


class CareerSynthesis(_FrozenModel):
    """Structural co-references between reviewed Career claims and the asked year's Dasha.

    ``year_spanning_claim_ids`` lists reviewed timing claims whose window covers every
    planned Dasha segment of the asked year.  ``withheld_claim_ids`` lists matched reviewed
    claims whose wording is paused or withheld (v.72 7th house, v.76): they are never linked.
    """

    synthesis_version: Literal["career-synthesis-v1"] = "career-synthesis-v1"
    year: int
    reviewed_claim_ids: tuple[str, ...] = ()
    withheld_claim_ids: tuple[str, ...] = ()
    # Why their wording is not shown, where it is not v.72's or v.76's source verification
    # (NEXT-V11-REVIEWED: a rule held by the owner's fear sweep).
    withheld_reason: str = Field(
        default="pending source verification",
        exclude_if=lambda value: value == "pending source verification",
    )
    links: tuple[SynthesisLink, ...] = ()
    year_spanning_claim_ids: tuple[str, ...] = ()
    out_of_scope: tuple[str, ...] = ()

    @property
    def co_referenced_claim_ids(self) -> tuple[str, ...]:
        return tuple(dict.fromkeys(link.claim_id for link in self.links))


class CareerAnswerPlan(_FrozenModel):
    """Application-selected evidence and limits, before any prose is composed."""

    plan_version: Literal["career-answer-plan-v1"] = "career-answer-plan-v1"
    question_intent: QuestionIntent
    requested_time_scope: ResolvedTimeRange | None = None
    calculated_fact_ids: tuple[str, ...] = ()
    matched_claim_ids: tuple[str, ...] = ()
    timing_evidence_ids: tuple[str, ...] = ()
    timing_references: tuple[str, ...] = ()
    dasha_segments: tuple[PlannedDashaSegment, ...] = ()
    approved_source_locators: tuple[str, ...] = ()
    limitation_ids: tuple[str, ...] = ()
    answerability: Literal[
        "REVIEWED_TIMING_CONTEXT", "NATAL_CONTEXT_ONLY", "FACTS_ONLY", "UNKNOWN", "UNSUPPORTED"
    ]
    dasha_linkages: tuple[DashaSegmentLinkage, ...] = ()
    dasha_interpretation: DashaInterpretationSlot | None = None
    synthesis: CareerSynthesis | None = None
    # Existing D1 facts naming the 10th lord and its placement house (no meaning attached).
    tenth_lord_facts: tuple[D1FactReference, ...] = ()
    # NEXT-ADMIT-02 (X2): the 10th lord's sign dignity as a calculated fact, shown next to the
    # natal rule as a modifier only; it never changes a rule's result.
    tenth_lord_dignity: str | None = None
    tenth_lord_dignity_fact_ids: tuple[str, ...] = ()
    # NEXT-SIG-01: the signification corpus consulted ("<manifest_id>@<version>") and the
    # "Period themes" sentences it produced; empty unless 0b entries AND X18 are admitted.
    signification_corpus_version: str | None = None
    period_themes: tuple[SynthesisSentence, ...] = ()
    # NEXT-ADMIT-01: the one glance bullet summarising the Period-themes terms (None if none).
    period_themes_glance: SynthesisSentence | None = None


class ConsultationSection(_FrozenModel):
    """Deterministic, renderer-ready prose composed from a validated answer plan.

    A ``dasha_context`` section also carries its sentence -> fact-id mapping, the fixed
    framing line, and the ids of any admitted interpretation rules it quotes.  A ``glance``
    section (year answers) carries one ``synthesis_sentences`` entry per bullet.
    """

    kind: Literal[
        "direct",
        "glance",
        "why",
        "period_themes",
        "natal",
        "dasha",
        "dasha_context",
        "timing",
        "limit",
        # NEXT-MARRIAGE-01 (marriage answers): calculated chart factors, calculated periods
        # of the 7th lord and Venus, and the timing status line.
        "chart_factors",
        "periods",
        "timing_status",
        # NEXT-MARRIAGE-02: calculated D9 (Navamsa) factors in marriage answers (facts only).
        "d9_factors",
        # NEXT-VARGAS-01: the area's divisional chart (Wealth D2, Property D4, Children D7,
        # Education D24) as calculated facts.
        "varga_factors",
    ]
    text: str = Field(min_length=1)
    fact_sentences: tuple[DashaContextSentence, ...] = ()
    framing: str | None = None
    interpretation_rule_ids: tuple[str, ...] = ()
    synthesis_links: tuple[SynthesisLink, ...] = ()
    synthesis_sentences: tuple[SynthesisSentence, ...] = ()


ComparisonSentenceBasis = Literal["fact", "rule", "fixed"]


class ComparisonSentence(_FrozenModel):
    """One rendered comparison sentence and what backs it.

    ``fact``: built only from calculated facts (``fact_ids`` non-empty).
    ``rule``: admitted rule text quoted verbatim, or a plain label of an admitted rule
    (``rule_ids`` non-empty).  ``fixed``: one of the fixed comparison-view texts.
    """

    text: str = Field(min_length=1)
    basis: ComparisonSentenceBasis
    claim_ids: tuple[str, ...] = ()
    fact_ids: tuple[str, ...] = ()
    rule_ids: tuple[str, ...] = ()
    calc_method_ids: tuple[str, ...] = ()


class ComparisonTimingIndication(_FrozenModel):
    """One reviewed timing indication that applies in a year, quoted verbatim."""

    claim_id: str
    rule_id: str
    label: str
    reviewed_statement: str
    source_reference: str
    precision: Literal["BROAD_PERIOD", "SUB_PERIOD"]
    local_span: str


class CareerYearColumn(_FrozenModel):
    """One independently evaluated calendar year; never combined with the other column."""

    year: int
    dasha_segments: tuple[PlannedDashaSegment, ...] = ()
    periods: tuple[ComparisonSentence, ...] = ()
    lord_facts: tuple[ComparisonSentence, ...] = ()
    timing_status: Literal["MATCH", "NO_MATCH", "UNKNOWN", "UNSUPPORTED", "NOT_EVALUATED"]
    timing_indications: tuple[ComparisonTimingIndication, ...] = ()
    timing: tuple[ComparisonSentence, ...] = ()
    co_references: tuple[ComparisonSentence, ...] = ()
    dasha_interpretation: ComparisonSentence
    # Per-column provenance, as for a single-year answer.
    manifest_id: str
    manifest_version: str
    methodology_version: str
    timing_release_id: str
    timing_release_version: str
    synthesis_version: str | None = None
    answer_plan_version: str | None = None


class CareerYearComparison(_FrozenModel):
    """A factual side-by-side of two calendar years (``comparison-view-v1``).

    It has no ranking, score, or verdict field by design.  ``ranking_status`` is always
    ``unsupported`` while no reviewed comparison method exists.
    """

    view_version: Literal["comparison-view-v1"] = "comparison-view-v1"
    comparison_mode: Literal["SIDE_BY_SIDE"] = "SIDE_BY_SIDE"
    ranking_status: Literal["unsupported"] = "unsupported"
    unit: Literal["calendar_year"] = "calendar_year"
    years: tuple[int, int]
    direct: tuple[ComparisonSentence, ...] = Field(min_length=1)
    differences: tuple[ComparisonSentence, ...] = Field(min_length=1)
    natal_shared: tuple[ComparisonSentence, ...] = Field(min_length=1)
    columns: tuple[CareerYearColumn, CareerYearColumn]
    why_no_ranking: tuple[ComparisonSentence, ...] = Field(min_length=1)
    limitations: tuple[ComparisonSentence, ...] = Field(min_length=1)

    def sentences(self) -> tuple[ComparisonSentence, ...]:
        """Every rendered sentence, in display order."""
        column_sentences = tuple(
            sentence
            for column in self.columns
            for sentence in (
                *column.periods,
                *column.lord_facts,
                *column.timing,
                *column.co_references,
                column.dasha_interpretation,
            )
        )
        return (
            *self.direct,
            *self.differences,
            *self.natal_shared,
            *column_sentences,
            *self.why_no_ranking,
            *self.limitations,
        )

    def text(self) -> str:
        """Plain text in display order: direct, differences, natal, columns, why, limits."""
        return " ".join(sentence.text for sentence in self.sentences())


ReviewTypeLabel = Literal[
    "Independent reviewer (Pandit Shastri, Acharya)",
    "Project-owner review (not independently certified)",
    "Project interpretive convention, reviewer-approved; no source verse identified",
    # NEXT-V170: a rule Pandit Shastri decided by name, shown with the date (``reviewed_on``).
    "Reviewed by Pandit Shastri",
]


class RuleReviewType(_FrozenModel):
    """The review type of one cited rule, from its existing record (evidence disclosure only)."""

    rule_id: str
    review_type: ReviewTypeLabel
    reviewed_on: str | None = Field(default=None, exclude_if=lambda value: value is None)


# NEXT-MARRIAGE-01: the badge names the author's own confidence in the reading.
# NEXT-GENERAL-APPROVAL: an item the reviewer's general approval covers carries the
# general-approval label instead (``GENERAL_APPROVAL_LABEL``); the confidence stays in its
# justification.
ProvisionalBadge = Literal[
    "Provisional · high confidence",
    "Provisional · medium confidence",
    "Provisional · low confidence",
    "Approved by Pandit Shastri (general approval); itemised review after launch",
    "Reviewed by Pandit Shastri",
    # NEXT-GENTLE-LIVE: a gentler wording the owner approved (``knowledge.gentle_wordings``).
    "Owner-approved; Pandit Shastri's review pending",
    # NEXT-V142: the owner's approval is final.
    "Owner-approved, not independently certified",
]
ItemApproval = Literal[
    "DRAFT",
    "REVIEWER_GENERAL_APPROVAL",
    "REVIEWER_APPROVED",
    "OWNER_APPROVED_REVIEW_PENDING",
    "OWNER_APPROVED_FINAL",
]
SHOWN_BY_DEFAULT: Final = frozenset(
    {
        "REVIEWER_GENERAL_APPROVAL",
        "REVIEWER_APPROVED",
        "OWNER_APPROVED_REVIEW_PENDING",
        "OWNER_APPROVED_FINAL",
    }
)
"""The approvals under which a provisional item is shown without the beta toggle."""


class ProvisionalJustificationView(_FrozenModel):
    """The full justification of a provisional rule, for its evidence disclosure."""

    source_work: str
    locator: str
    original_text: str
    # NEXT-CHILDREN-GUARD-01: True when ``original_text`` is the held notice in place of a
    # source verse with a child-sex or childlessness clause (the review pack keeps the verse).
    # NEXT-V122: or with a word of misfortune the owner's fear rule names.
    original_text_held: bool = False
    # None while the rule's wording is held (NEXT-MARRIAGE-01): the draft translation then
    # stays in the final review pack and is not sent to the app.
    draft_translation: str | None
    interpretive_reasoning: str
    conventions: tuple[str, ...]
    confidence: Literal["high", "medium", "low"]
    # NEXT-V126: the owner's adoption with its date, "(pending)" while he has not approved the item.
    author: str
    status: Literal["provisional"]
    transcription_notes: str | None = None
    held_reason: str | None = None


class ProvisionalInterpretation(_FrozenModel):
    """NEXT-PROVISIONAL-01: one matched provisional rule.

    NEXT-GENERAL-APPROVAL: shown by default when ``approval`` is REVIEWER_GENERAL_APPROVAL (the
    reviewer's general approval covers it; itemised review after launch), else (DRAFT) only on
    request (``include_provisional``).  Either way it is not REVIEWED: never part of the reviewed
    answer text, the claim ledger, the evidence package or ``rule_review_types``; always rendered
    with ``badge``.
    """

    rule_id: str
    rule_version: str
    tier: Literal["provisional"] = "provisional"
    badge: ProvisionalBadge
    domain: str
    placement_explanation: str
    statement: str
    fact_ids: tuple[str, ...]
    corpus_release: str
    justification: ProvisionalJustificationView
    # NEXT-MARRIAGE-01: True when ``statement`` is the held notice, not a reading of the verse.
    wording_held: bool = False
    # NEXT-MARRIAGE-02: "rule" (a matched provisional rule) or "signification" (a provisional
    # signification term of a graha or bhava, tagged for this domain).
    # NEXT-GENERAL-APPROVAL: "timing" (a Career timing reading, P1–P6; see ``periods``).
    kind: Literal["rule", "signification", "timing"] = "rule"
    # NEXT-V11-REVIEWED: REVIEWER_APPROVED once he approved the item (its badge "Reviewed by Pandit
    # Shastri", with the date in ``reviewed_on``); it stays apart from the reviewed answer text.
    approval: ItemApproval = "DRAFT"
    reviewed_on: str | None = Field(default=None, exclude_if=lambda value: value is None)
    # NEXT-V125: whether he approved it with the review packs, as a whole, or individually; and, for
    # one approved individually, what he was asked and decided.
    review_scope: Literal["whole", "individual"] | None = Field(
        default=None, exclude_if=lambda value: value is None
    )
    review_note: str | None = Field(default=None, exclude_if=lambda value: value is None)
    # A timing reading's calculated Dasha periods in the asked range, with their dates ("Saturn
    # Mahadasha (primary): 1 Jan 2030 to 1 Jan 2049."); serialized only when present.
    periods: tuple[str, ...] = Field(default=(), exclude_if=lambda value: not value)
    # NEXT-GENTLE-LIVE: the release of a gentler wording shown in place of a held one.
    wording_release: str | None = Field(default=None, exclude_if=lambda value: value is None)


# The labels a commentary carries wherever it is used (the web shows the one the API sends; a test
# keeps the web's copies equal).  "Reviewed by Pandit Shastri" ("Reviewed commentary" before
# NEXT-V11-REVIEWED): the reviewer approved it.
# NEXT-COMMENTARY-02: the general-approval label, for the reviewer's general approval of the whole
# set for launch with the itemised review after launch (owner's record, 2026-12-06).
REVIEWED_COMMENTARY_LABEL: Final = "Reviewed by Pandit Shastri"
GENERAL_APPROVAL_LABEL: Final = (
    "Approved by Pandit Shastri (general approval); itemised review after launch"
)
CommentaryLabel = Literal[
    "Reviewed by Pandit Shastri",
    "Approved by Pandit Shastri (general approval); itemised review after launch",
    "Owner-approved; Pandit Shastri's review pending",
    # NEXT-V142: the owner's approval is final.
    "Owner-approved, not independently certified",
]


class ShownCommentary(_FrozenModel):
    """NEXT-COMMENTARY-01: a commentary the Astrologer's view or, since NEXT-TIMING-FIX, the "In
    plain words" panel shows: its id and version, the reviewer who unlocked it and the sources it
    rests on.  ``label`` is what the web shows with it (NEXT-COMMENTARY-02: "Reviewed by
    Pandit Shastri" once he approved it, the general-approval label before it)."""

    commentary_id: str
    commentary_version: str
    label: CommentaryLabel
    reviewer: str
    sources: tuple[str, ...] = ()
    # NEXT-V11-REVIEWED: the date of the expert's review, shown with it ("23 Dec 2026").
    reviewed_on: str | None = Field(default=None, exclude_if=lambda value: value is None)
    # NEXT-GENTLE-LIVE: the release of a gentler wording shown in place of a held one.
    wording_release: str | None = Field(default=None, exclude_if=lambda value: value is None)


# NEXT-PLAINWORDS-01: "dasha" is the deterministic panel's Dasha walkthrough (the live model's
# output schema keeps the original five topics).  NEXT-TIMING-FIX: "commentary" is one of the
# astrologer's commentaries, shown verbatim with its label.
PlainWordsTopic = Literal[
    "derivation", "dasha", "commentary", "term", "rule", "no_date_or_ranking", "provisional"
]


# NEXT-EXPLAIN-PREVIEW: the longest rendered paragraph; the validator rejects a longer one
# (``too_long``) before an explanation is built.
PLAIN_WORDS_PARAGRAPH_MAX_CHARS: Final = 4000
# NEXT-PLAINWORDS-01: the deterministic panel may hold up to 12 paragraphs (walkthroughs,
# up to three terms, each rule with an approved paraphrase, the timing note); the live
# model's output is still limited to 8 by its own schema.  NEXT-TIMING-FIX: and up to two
# commentaries and the plain words of up to three timing readings (P2, P5a, P5b): 17.
PLAIN_WORDS_MAX_PARAGRAPHS: Final = 17
DETERMINISTIC_EXPLAINER_VERSION: Final = "plain-words-deterministic-v1"
# v2 (NEXT-ASTRO-VIEW-01, owner's Part C change, 2026-12-04): the paraphrase lines no longer
# quote the statement the answer shows just above.
# v3 (NEXT-GENERAL-APPROVAL): items under the reviewer's general approval are explained by default
# with their own lead and label, and the timing note names the timing readings the answer shows.
# v4 (NEXT-TIMING-FIX): up to two of the astrologer's commentaries after the walkthroughs, each
# with its label; a timing reading under general approval is explained once the owner approved its
# plain words.
# v5 (NEXT-PANEL-FIX-2, owner decision of 2026-12-12): when two or more paraphrases the panel shows
# end with the same closing sentence ("This is what the text says."), that sentence is rendered
# only after the last of them; the approved texts are unchanged.
# v6 (NEXT-MATCHING-01, owner decision of 2026-12-12): any other sentence the panel would say twice
# (the shared middle sentences of the P5a and P5b plain words) is shown the first time only.
DETERMINISTIC_TEMPLATE_VERSION: Final = "plain-words-template-v6"


class PlainWordsParagraph(_FrozenModel):
    """NEXT-EXPLAIN-01: one validated "In plain words" paragraph and what it explains.

    NEXT-EXPLAIN-02: ``text`` is the paragraph as rendered by the app: the model wrote only
    references and connecting words, and every fact in ``text`` was rendered from the answer.
    ``cites`` are the references the model wrote (packet ids such as ``fact:lord10``); the
    other fields resolve them to the answer's own evidence item ids, calculated fact ids,
    rule ids and glossary entry ids."""

    topic: PlainWordsTopic
    text: str = Field(min_length=1, max_length=PLAIN_WORDS_PARAGRAPH_MAX_CHARS)
    cites: tuple[str, ...] = Field(min_length=1)
    evidence_item_ids: tuple[str, ...] = ()
    fact_ids: tuple[str, ...] = ()
    rule_ids: tuple[str, ...] = ()
    glossary_ids: tuple[str, ...] = ()
    provisional: bool = False
    # NEXT-PLAINWORDS-01: a provisional paragraph of the deterministic panel carries its
    # item's own badge ("Provisional · medium confidence"); absent (not serialized) otherwise.
    badge: str | None = Field(default=None, exclude_if=lambda value: value is None)
    # NEXT-GENERAL-APPROVAL: a paragraph about an item the reviewer's general approval covers:
    # shown by default, with ``badge`` the general-approval label; serialized only when true.
    general_approval: bool = Field(default=False, exclude_if=lambda value: not value)
    # NEXT-V11-REVIEWED: the date of the expert's review, shown with the label ("23 Dec 2026").
    reviewed_on: str | None = Field(default=None, exclude_if=lambda value: value is None)
    # NEXT-TIMING-FIX: the commentary a "commentary" paragraph shows (its text verbatim), with the
    # label, the reviewer and the sources; ``badge`` repeats the label, so a web app older than
    # this field still shows it.  Serialized only on such a paragraph.
    commentary: ShownCommentary | None = Field(default=None, exclude_if=lambda value: value is None)

    @model_validator(mode="after")
    def _a_commentary_carries_its_label(self) -> "PlainWordsParagraph":
        if (self.topic == "commentary") != (self.commentary is not None):
            raise ValueError("a commentary paragraph (and only one) names its commentary")
        if self.commentary is not None and self.badge != self.commentary.label:
            raise ValueError("a commentary paragraph is badged with the commentary's label")
        return self


class PlainWordsExplanation(_FrozenModel):
    """NEXT-EXPLAIN-01: an AI explanation of a deterministic answer, accepted only when every
    paragraph passed the validator (otherwise the whole explanation is dropped).  It explains
    the answer; it is never part of it, and the evidence stays the source of truth."""

    # NEXT-EXPLAIN-02: v2 is "facts by reference" (the model writes references, the app
    # renders every fact from the answer).  NEXT-EXPLAIN-03: packet v3 sends the provider only
    # references with their type and role (no rendered text); prompt v3 follows from it, v4
    # after gate run 1; the validator is unchanged (v2).  NEXT-EXPLAIN-PREVIEW: prompt v5 (no
    # copyable example sentence, no counting words; gate run 3), v6 after it (the rule stands
    # alone, no "more" or announcing words) and validator v3 (a "rule" paragraph must cite a
    # reviewed rule).
    # NEXT-PLAINWORDS-01: the deterministic panel ("plain-words-deterministic-v1") fills the
    # same contract with no language model: prompt and validator "none", provider
    # "jyotai-deterministic", model "none", plus its template version and the paraphrase
    # corpus it read (both absent, not serialized, on a live-model explanation).
    explainer_version: Literal["plain-words-v2", "plain-words-deterministic-v1"] = "plain-words-v2"
    prompt_version: Literal["plain-words-prompt-v7", "none"] = "plain-words-prompt-v7"
    validator_version: Literal["plain-words-validator-v4", "none"] = "plain-words-validator-v4"
    packet_version: Literal["plain-words-packet-v3"] = "plain-words-packet-v3"
    template_version: (
        Literal[
            "plain-words-template-v1",
            "plain-words-template-v2",
            "plain-words-template-v3",
            "plain-words-template-v4",
            "plain-words-template-v5",
            "plain-words-template-v6",
        ]
        | None
    ) = Field(default=None, exclude_if=lambda value: value is None)
    paraphrase_corpus: str | None = Field(default=None, exclude_if=lambda value: value is None)
    # NEXT-TIMING-FIX: the release the panel's commentaries come from, when it shows any.
    commentary_release: str | None = Field(default=None, exclude_if=lambda value: value is None)
    # True once the project owner has approved the glossary (open item 29); the web then
    # labels term explanations "owner-approved, not independently certified".
    glossary_owner_approved: bool | None = Field(
        default=None, exclude_if=lambda value: value is None
    )
    glossary_id: str
    glossary_version: str
    glossary_status: Literal["PROVISIONAL", "APPROVED"]
    language: Literal["en"] = "en"
    provider_id: str
    model_id: str
    input_sha256: str = Field(pattern=r"^[0-9a-f]{64}$")
    # The provider call that produced it (a cached explanation keeps the original call's
    # latency and tokens and sets ``cached``).
    latency_ms: int = Field(ge=0)
    cached: bool = False
    input_tokens: int | None = Field(default=None, ge=0)
    output_tokens: int | None = Field(default=None, ge=0)
    paragraphs: tuple[PlainWordsParagraph, ...] = Field(
        min_length=1, max_length=PLAIN_WORDS_MAX_PARAGRAPHS
    )


# NEXT-ASTRO-VIEW-01: the "Astrologer's view".  A language model (the writer) explains the
# deterministic panel in a senior astrologer's voice; every planet, sign, house, date, period and
# number in it was rendered by the app from a reference; deterministic checks and a second model
# call (the judge) accepted every sentence.  Any failure drops the whole view.
ASTRO_VIEW_VERSION: Final = "astro-view-v1"
ASTRO_VIEW_PARAGRAPH_MAX_CHARS: Final = 1500
# NEXT-COMMENTARY-01 (checks v6): a paragraph may also hold a reviewed commentary (up to 900
# characters), so its limit is higher; the v5 checks keep 1500.
ASTRO_VIEW_V6_PARAGRAPH_MAX_CHARS: Final = 2400
ASTRO_VIEW_MIN_PARAGRAPHS: Final = 3
ASTRO_VIEW_MAX_PARAGRAPHS: Final = 6


class AstroViewSegment(_FrozenModel):
    """NEXT-COMMENTARY-01: a piece of a paragraph: the writer's text (``commentary`` None) or a
    commentary shown verbatim (``commentary`` its id), which the web marks with the label the
    view lists for it (``ShownCommentary.label``)."""

    text: str = Field(min_length=1, max_length=ASTRO_VIEW_V6_PARAGRAPH_MAX_CHARS)
    commentary: str | None = Field(default=None, exclude_if=lambda value: value is None)


class AstroViewParagraph(_FrozenModel):
    """One accepted paragraph, as the reader sees it: ``text`` is rendered by the app (every
    reference replaced by the answer's own text); ``cites`` are the references the writer used
    (``fact:lord10_in``, ``period:p2``, ``name:house10``, ``rule:r1``).  NEXT-COMMENTARY-01: a
    paragraph that holds a reviewed commentary also carries ``segments`` (the same text in pieces,
    each commentary apart); serialized only when present."""

    text: str = Field(min_length=1, max_length=ASTRO_VIEW_V6_PARAGRAPH_MAX_CHARS)
    cites: tuple[str, ...] = ()
    segments: tuple[AstroViewSegment, ...] = Field(default=(), exclude_if=lambda value: not value)


class AstrologersView(_FrozenModel):
    """NEXT-ASTRO-VIEW-01: an AI-written explanation of the deterministic panel, shown only
    when every deterministic check and the judge accepted it.  It explains; it is never part
    of the answer, and the evidence stays the source of truth."""

    view_version: Literal["astro-view-v1"] = ASTRO_VIEW_VERSION
    input_version: str
    writer_prompt_version: str
    judge_prompt_version: str
    checks_version: str
    provider_id: str
    writer_model: str
    judge_model: str
    input_sha256: str = Field(pattern=r"^[0-9a-f]{64}$")
    # True when the input held provisional items (the web shows the view only while the
    # provisional toggle is on).
    mentions_provisional: bool = False
    # The two calls that produced it (a cached view keeps them and sets ``cached``).
    writer_latency_ms: int = Field(ge=0)
    judge_latency_ms: int = Field(ge=0)
    cached: bool = False
    paragraphs: tuple[AstroViewParagraph, ...] = Field(
        min_length=ASTRO_VIEW_MIN_PARAGRAPHS, max_length=ASTRO_VIEW_MAX_PARAGRAPHS
    )
    # NEXT-COMMENTARY-01: the reviewed commentaries the view shows and the corpus release they
    # come from; serialized only when present (none until the reviewer approves one).
    commentaries: tuple[ShownCommentary, ...] = Field(
        default=(), exclude_if=lambda value: not value
    )
    commentary_release: str | None = Field(default=None, exclude_if=lambda value: value is None)


class DetailedComposedAnswer(ComposedAnswer):
    """Ask-only deterministic explanation; dashboard keeps ``ComposedAnswer`` concise."""

    why_it_applies: tuple[str, ...] = ()
    reviewed_interpretations: tuple[str, ...] = ()
    limitations: tuple[str, ...] = ()
    evidence: tuple[DetailedEvidence, ...] = ()
    narrative: SeniorAstrologerNarrative | None = None
    timing: CareerTimingContext | None = None
    claim_ledger: CareerClaimLedger | None = None
    career_answer_plan: CareerAnswerPlan | None = None
    consultation_sections: tuple[ConsultationSection, ...] = ()
    career_comparison: CareerYearComparison | None = None
    # NEXT-THEMES-01: review type per cited rule; shown only in the evidence disclosure.
    rule_review_types: tuple[RuleReviewType, ...] = ()
    # NEXT-PROVISIONAL-01 / NEXT-GENERAL-APPROVAL: the items the reviewer's general approval covers
    # (always), and the DRAFT ones only when the request sets ``include_provisional``.
    provisional_interpretations: tuple[ProvisionalInterpretation, ...] = ()
    # NEXT-EXPLAIN-01: present only when the explainer is enabled and its output validated;
    # serialized only when present, so every other response is unchanged.
    plain_words: PlainWordsExplanation | None = Field(
        default=None, exclude_if=lambda value: value is None
    )
    # NEXT-ASTRO-VIEW-01 (owner decision, 2026-12-05: the answer never waits for the view):
    # present only with the view on (ASTRO_VIEW_ENABLED or the preview token) when a view may
    # come; a single-use handle the web exchanges for the view at ``POST /api/v1/astro-view``
    # after the answer is shown.  Serialized only when present, so every other response is
    # unchanged.
    astro_view_ticket: str | None = Field(
        default=None, pattern=r"^[A-Za-z0-9_-]{32}$", exclude_if=lambda value: value is None
    )
    # NEXT-YOGAS-01: beside a Career answer the Raja yogas met in the D1 (Raja, Neecha Bhanga Raja,
    # Viparita Raja), beside a Wealth answer the Dhana yogas, as calculated facts; the walkthrough
    # only with the "In plain words" panel.  Never part of the answer's text; serialized only when
    # present, so every other response is unchanged.
    yogas: YogasResponse | None = Field(default=None, exclude_if=lambda value: value is None)
    # NEXT-VARGAS-01: beside a Wealth (D2), Property (D4), Children (D7) or Education (D24) answer
    # with a ``varga_factors`` section: the "In plain words" walkthrough of how each of its signs
    # is worked out (only with the panel) and its reading, with its label.
    # Serialized only when present, so every other response is unchanged.
    vargas: VargaInAnswer | None = Field(default=None, exclude_if=lambda value: value is None)
    # NEXT-V150: "What the texts say for your chart": every approved reading that applies, in plain
    # words with its label (only with the panel).  Serialized only when present, so every other
    # response is unchanged.
    # NEXT-V180: "In short", two to four plain sentences above a domain answer.
    in_short: tuple[str, ...] = Field(default=(), exclude_if=lambda value: not value)
    texts_say: TextsSay | None = Field(default=None, exclude_if=lambda value: value is None)
    # NEXT-VOICE: the answer as a calm senior astrologer would say it, put together from the facts
    # and approved readings above, with up to three questions to ask next (only with the panel's
    # switch).  Serialized only when present, so every other response is unchanged.
    voice: Voice | None = Field(default=None, exclude_if=lambda value: value is None)
