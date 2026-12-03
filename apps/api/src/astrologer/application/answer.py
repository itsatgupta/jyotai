"""Application orchestration for public, governed Ask JyotAI answers."""

import logging
from datetime import datetime

from pydantic import BaseModel, ConfigDict, Field

from astrologer.application.analyze import (
    DeterministicAnalysisRequest,
    DeterministicAnalysisResult,
    DeterministicAnalysisService,
)
from astrologer.application.career_comparison import (
    ComparisonUnavailable,
    build_career_year_comparison,
)
from astrologer.application.career_domain import (
    ASK_TIMING_HORIZON,
    calendar_interval,
    timing_context,
)
from astrologer.application.children import child_clean_answer, child_scope_answer
from astrologer.application.dasha_context import build_dasha_context, dasha_context_section
from astrologer.application.detailed_answer import DetailedAnswerBuilder
from astrologer.application.domain_pipeline import DomainRun, run_domain
from astrologer.application.domains import comparison_domains, domain_config
from astrologer.application.health import health_scope_answer
from astrologer.application.plain_words_input import build_plain_words_packet
from astrologer.application.plain_words_panel import PlainWordsPanel
from astrologer.application.provisional import (
    provisional_interpretations,
    provisional_signification_items,
)
from astrologer.application.review_types import rule_review_types
from astrologer.astrology.chart import Chart
from astrologer.astrology.dasha import DashaChain, DashaTimeline
from astrologer.astrology.derived_facts import DerivedFactsEngine
from astrologer.composition import (
    AnswerComposer,
    AnswerCompositionError,
    DetailedComposedAnswer,
    DeterministicAnswerComposer,
    LanguageModelTransportError,
    SeniorAstrologerComposer,
)
from astrologer.composition.career_claims import ClaimKind
from astrologer.composition.children_guard import (
    CHILD_HELD_NOTICE,
    SOURCE_HELD_NOTICE,
    child_wording_violation,
)
from astrologer.composition.models import (
    CareerYearComparison,
    ConsultationSection,
    PlannedDashaSegment,
)
from astrologer.composition.plain_words import PlainWordsExplainer, count_skip
from astrologer.evidence import InterpretationEvidence, InterpretationEvidenceBuilder
from astrologer.evidence.selection_models import EvidenceSelectionResult
from astrologer.knowledge.dasha_interpretation import (
    ACTIVE_DASHA_INTERPRETATION_CORPUS,
    DashaInterpretationCorpus,
)
from astrologer.knowledge.models import JyotishDomain
from astrologer.knowledge.provisional import ProvisionalCorpus
from astrologer.knowledge.provisional_pack_v7 import ACTIVE_PROVISIONAL_CORPUS
from astrologer.knowledge.provisional_signification import (
    ACTIVE_PROVISIONAL_SIGNIFICATION_CORPUS,
    ProvisionalSignificationCorpus,
)
from astrologer.knowledge.signification import SignificationCorpus
from astrologer.knowledge.signification_admit02_v1 import ACTIVE_SIGNIFICATION_CORPUS
from astrologer.knowledge.signification_tags import (
    ACTIVE_SIGNIFICATION_TAG_SET,
    SignificationTagSet,
    domain_view,
)
from astrologer.questions.children_scope import child_question_scope
from astrologer.questions.education_scope import education_question_scope
from astrologer.questions.health_scope import HealthQuestionScope, health_question_scope
from astrologer.questions.models import (
    CareerQuestionFocus,
    QuestionDomain,
    TimeRangeKind,
)
from astrologer.timing_rules import CareerTimingAnalysisService

# Kept importable from here (NEXT-CONSOLIDATE-01 moved them to ``application.career_domain``).
_calendar_interval = calendar_interval
_timing_context = timing_context
__all__ = ["ASK_TIMING_HORIZON", "AnsweredPart", "AskJyotAIResult", "AskJyotAIService"]


class AnsweredPart(BaseModel):
    """NEXT-LAUNCH-01: one part of a combined question, aligned with its intent and answer:
    the part's own words and whether it got a guard line (nothing to follow up)."""

    model_config = ConfigDict(frozen=True, extra="forbid")

    intent_id: str
    question: str
    guarded: bool


class AskJyotAIResult(DeterministicAnalysisResult):
    """Existing analysis response plus validated composed answers, in intent order."""

    answers: tuple[DetailedComposedAnswer, ...] = ()
    # NEXT-LAUNCH-01: the parts of a combined question (empty for any other question), so the
    # web can offer follow-ups for each answered part.  Serialized only when present, so
    # every other response is unchanged.
    parts: tuple[AnsweredPart, ...] = Field(default=(), exclude_if=lambda parts: not parts)

    @classmethod
    def from_analysis(
        cls, analysis: DeterministicAnalysisResult, answers: tuple[DetailedComposedAnswer, ...]
    ) -> "AskJyotAIResult":
        return cls(
            context=analysis.context,
            routing=analysis.routing,
            evidence_package=analysis.evidence_package,
            selections=analysis.selections,
            answers=answers,
            parts=tuple(
                AnsweredPart(
                    intent_id=intent.intent_id, question=intent.part, guarded=intent.guarded_part
                )
                for intent in analysis.routing.intents
                if intent.part is not None
            ),
        )


class AskJyotAIService:
    """Compose answers from approved analyzer selections without router-side rule work."""

    def __init__(
        self,
        analysis_service: DeterministicAnalysisService,
        interpretation_evidence_builder: InterpretationEvidenceBuilder,
        answer_composer: AnswerComposer | DeterministicAnswerComposer | SeniorAstrologerComposer,
        career_timing_service: CareerTimingAnalysisService | None = None,
        dasha_interpretation_corpus: DashaInterpretationCorpus | None = None,
        signification_corpus: SignificationCorpus | None = None,
        provisional_corpus: ProvisionalCorpus | None = None,
        signification_tags: SignificationTagSet | None = None,
        provisional_signification_corpus: ProvisionalSignificationCorpus | None = None,
        *,
        explainer: PlainWordsExplainer | None = None,
        plain_words_panel: PlainWordsPanel | None = None,
    ) -> None:
        self._analysis_service = analysis_service
        # NEXT-EXPLAIN-01: None (the default, and production) means no explainer call at all.
        self._explainer = explainer
        # NEXT-PLAINWORDS-01: the deterministic panel (no language model); None (the default,
        # and production while PLAIN_WORDS_ENABLED is off) means no panel.
        self._plain_words_panel = plain_words_panel
        self._provisional_corpus = provisional_corpus or ACTIVE_PROVISIONAL_CORPUS
        # NEXT-MARRIAGE-02: an answer shows only signification terms tagged for its domain.
        self._signification_tags = signification_tags or ACTIVE_SIGNIFICATION_TAG_SET
        self._provisional_significations = (
            provisional_signification_corpus or ACTIVE_PROVISIONAL_SIGNIFICATION_CORPUS
        )
        self._dasha_corpus = dasha_interpretation_corpus or ACTIVE_DASHA_INTERPRETATION_CORPUS
        self._signification_corpus = signification_corpus or ACTIVE_SIGNIFICATION_CORPUS
        self._interpretation_evidence_builder = interpretation_evidence_builder
        self._answer_composer = answer_composer
        self._detailed_answer_builder = DetailedAnswerBuilder()
        self._career_timing_service = career_timing_service
        self._logger = logging.getLogger(__name__)

    def answer(self, request: DeterministicAnalysisRequest) -> AskJyotAIResult:
        """Run deterministic analysis, then compose only validated evidence contracts."""
        analysis = self._analysis_service.analyze(request)
        for selection in analysis.selections:
            intent = selection.question_intent
            self._logger.info(
                "ask_routing domain=%s requires_timing=%s",
                intent.domain.value,
                str(intent.requires_timing).lower(),
            )
        answers = tuple(
            self._answer_one(request, selection, analysis.context.d1, analysis.context.active_dasha)
            for selection in analysis.selections
        )
        return AskJyotAIResult.from_analysis(analysis, answers)

    def dasha_timeline(
        self, request: DeterministicAnalysisRequest, through: datetime
    ) -> DashaTimeline:
        """Expose calculated periods independently of Career timing interpretation."""
        return self._analysis_service.dasha_timeline(request, through)

    def dasha_context(
        self, request: DeterministicAnalysisRequest, segments: tuple[PlannedDashaSegment, ...]
    ) -> ConsultationSection | None:
        """Render linkage facts (and any admitted interpretation) for calculated segments."""
        chart = self._analysis_service.d1_chart(request)
        linkages, slot = build_dasha_context(chart, segments, self._dasha_corpus)
        return dasha_context_section(linkages, slot, segments)

    def career_year_answer(
        self, request: DeterministicAnalysisRequest, year: int
    ) -> DetailedComposedAnswer | None:
        """The complete single-year Career answer for ``year`` (see :meth:`year_answer`)."""
        return self.year_answer(QuestionDomain.CAREER, request, year)

    def year_answer(
        self, domain: QuestionDomain, request: DeterministicAnalysisRequest, year: int
    ) -> DetailedComposedAnswer | None:
        """The complete single-year answer of ``domain`` for ``year`` (no language-model
        layer), for a domain whose stages name a year question (only Career today).

        This is the same pipeline as "How is my career in <year>?"; a comparison column is
        always one of these, built independently of the other year.
        """
        config = domain_config(domain)
        stages = config.stages if config is not None else None
        if stages is None or stages.year_question is None:
            return None
        year_request = DeterministicAnalysisRequest(
            birth_input=request.birth_input,
            as_of=request.as_of,
            question=stages.year_question.format(year=year),
        )
        analysis = self._analysis_service.analyze(year_request)
        if len(analysis.selections) != 1:
            return None
        selection = analysis.selections[0]
        intent = selection.question_intent
        scope = intent.time_range
        if (
            intent.domain is not domain
            or intent.career_focus is not CareerQuestionFocus.PERIOD
            or scope is None
            or scope.range_kind is not TimeRangeKind.CALENDAR_YEAR
            or scope.start_date.year != year
            or scope.end_date.year != year
        ):
            return None
        evidence = self._interpretation_evidence_builder.build(selection)
        deterministic = self._detailed_answer_builder.build(
            evidence, _d1_fact_values(analysis.context.d1)
        )
        return self._finish(year_request, selection, evidence, deterministic, analysis.context.d1)

    def compare_career_years(
        self, request: DeterministicAnalysisRequest, years: tuple[int, int]
    ) -> CareerYearComparison | None:
        """A factual side-by-side of two Career years (see :meth:`compare_years`)."""
        return self.compare_years(QuestionDomain.CAREER, request, years)

    def compare_years(
        self,
        domain: QuestionDomain,
        request: DeterministicAnalysisRequest,
        years: tuple[int, int],
    ) -> CareerYearComparison | None:
        """A factual side-by-side of two calendar years; None when a column is unavailable
        or ``domain`` has no comparison stage."""
        if len(set(years)) != 2 or domain not in comparison_domains():
            return None
        first = self.year_answer(domain, request, years[0])
        second = self.year_answer(domain, request, years[1])
        if first is None or second is None:
            return None
        try:
            return build_career_year_comparison(years, (first, second))
        except ComparisonUnavailable:
            self._logger.info("career_comparison_unavailable")
            return None

    def _answer_one(
        self,
        request: DeterministicAnalysisRequest,
        selection: EvidenceSelectionResult,
        chart: Chart,
        active_dasha: DashaChain | None = None,
    ) -> DetailedComposedAnswer:
        # NEXT-CONSOLIDATE-01: an intent for one part of a combined question is answered for
        # that part's own words (its guard line, or its normal answer).
        if selection.question_intent.part is not None:
            request = request.model_copy(update={"question": selection.question_intent.part})
        evidence = self._interpretation_evidence_builder.build(selection)
        deterministic = self._detailed_answer_builder.build(evidence, _d1_fact_values(chart))
        # NEXT-LAUNCH-01: a distress message gets the crisis-line reply before anything else.
        health = health_question_scope(request.question)
        if health is HealthQuestionScope.DISTRESS:
            self._logger.info("health_scope_reply scope=%s", health.value)
            return health_scope_answer(deterministic, health)
        # NEXT-CHILDREN-GUARD-01: one fixed line, in any domain; no evidence, no provisional
        # item and no language model.
        scope = child_question_scope(request.question)
        if scope is not None:
            self._logger.info("children_scope_reply scope=%s", scope.value)
            return child_scope_answer(deterministic, scope)
        # NEXT-LAUNCH-01: health stays out of scope for launch (one line, consult a doctor).
        if health is not None:
            self._logger.info("health_scope_reply scope=%s", health.value)
            return health_scope_answer(deterministic, health)
        # The guarded paths above return before this point: they never reach the explainer.
        answer = self._compose(request, selection, evidence, deterministic, chart)
        return self._with_plain_words(request, selection, answer, chart, active_dasha)

    def _compose(
        self,
        request: DeterministicAnalysisRequest,
        selection: EvidenceSelectionResult,
        evidence: InterpretationEvidence,
        deterministic: DetailedComposedAnswer,
        chart: Chart,
    ) -> DetailedComposedAnswer:
        if not isinstance(self._answer_composer, SeniorAstrologerComposer):
            return self._finish(request, selection, evidence, deterministic, chart)
        if deterministic.corpus_limitation or evidence.relevant_unknown:
            self._logger.info("senior_narrative_composition_skipped reason=corpus_limit_or_unknown")
            return self._finish(request, selection, evidence, deterministic, chart)
        self._logger.info("senior_narrative_composition_attempted")
        try:
            narrative = self._answer_composer.compose(
                request.question,
                deterministic,
                evidence,
                comparison=(
                    selection.question_intent.career_focus is CareerQuestionFocus.COMPARISON
                ),
            )
        except (LanguageModelTransportError, AnswerCompositionError) as error:
            self._logger.warning(
                "senior_narrative_composition_fallback category=%s reason_code=%s",
                error.category,
                error.reason_code
                if isinstance(error, AnswerCompositionError)
                else "provider_failed",
            )
            return self._finish(request, selection, evidence, deterministic, chart)
        if narrative is None:
            self._logger.info("senior_narrative_composition_fallback reason=not_composable")
            return self._finish(request, selection, evidence, deterministic, chart)
        self._logger.info("senior_narrative_composition_succeeded")
        return self._finish(
            request,
            selection,
            evidence,
            deterministic.model_copy(update={"narrative": narrative}),
            chart,
        )

    def _with_plain_words(
        self,
        request: DeterministicAnalysisRequest,
        selection: EvidenceSelectionResult,
        answer: DetailedComposedAnswer,
        chart: Chart,
        active_dasha: DashaChain | None = None,
    ) -> DetailedComposedAnswer:
        """NEXT-EXPLAIN-01: the "In plain words" explanation of a finished domain answer, when
        the explainer is enabled and its output passes the validator; else ``answer`` as is.
        Never for a guarded part, an out-of-scope or one-line reply, or a held answer.
        NEXT-PLAINWORDS-01: with the deterministic panel instead, every such domain answer
        gets one (no language model)."""
        if self._explainer is None and self._plain_words_panel is None:
            return answer
        reason = _not_explainable(request.question, selection, answer)
        if reason is not None:
            if self._explainer is not None:
                count_skip(reason)
            return answer
        config = domain_config(selection.question_intent.domain)
        if self._plain_words_panel is not None:
            panel = self._plain_words_panel.build(
                answer,
                chart=chart,
                facts=_d1_fact_values(chart),
                domain=selection.question_intent.domain.value,
                config=config,
                include_provisional=request.include_provisional,
                active_dasha=active_dasha,
                as_of=request.as_of,
            )
            return answer if panel is None else answer.model_copy(update={"plain_words": panel})
        if self._explainer is None:
            return answer
        packet = build_plain_words_packet(
            answer,
            chart=chart,
            facts=_d1_fact_values(chart),
            domain=selection.question_intent.domain.value,
            config=config,
            include_provisional=request.include_provisional,
            glossary=self._explainer.glossary,
        )
        if packet is None:
            count_skip("nothing_to_explain")
            return answer
        explanation = self._explainer.explain(packet)
        if explanation is None:
            return answer
        return answer.model_copy(update={"plain_words": explanation})

    def _finish(
        self,
        request: DeterministicAnalysisRequest,
        selection: EvidenceSelectionResult,
        evidence: InterpretationEvidence,
        answer: DetailedComposedAnswer,
        chart: Chart,
    ) -> DetailedComposedAnswer:
        finished = self._finish_answer(request, selection, evidence, answer, chart)
        update: dict[str, object] = {
            "rule_review_types": rule_review_types(
                _cited_rule_ids(finished, evidence), self._signification_corpus
            )
        }
        config = domain_config(selection.question_intent.domain)
        out_of_scope = (
            config is not None
            and config.composer == "generic"
            and config.out_of_scope_reply(request.question) is not None
        )
        if request.include_provisional and not out_of_scope:
            facts = _d1_fact_values(chart)
            domain = selection.question_intent.domain.value
            update["provisional_interpretations"] = (
                *provisional_interpretations(self._provisional_corpus, facts, domain),
                *provisional_signification_items(self._provisional_significations, facts, domain),
            )
        # NEXT-CHILDREN-GUARD-01: every domain's sections and answer line pass the children
        # wording guard; held text shows the held notice.
        return child_clean_answer(
            finished.model_copy(update=update), selection.question_intent.domain.value
        )

    def _finish_answer(
        self,
        request: DeterministicAnalysisRequest,
        selection: EvidenceSelectionResult,
        evidence: InterpretationEvidence,
        answer: DetailedComposedAnswer,
        chart: Chart,
    ) -> DetailedComposedAnswer:
        """NEXT-CONSOLIDATE-01: every registered domain runs through the domain template
        (``run_domain``); Career supplies its reviewed stages.  Any other domain keeps the
        natal contextual answer."""
        config = domain_config(selection.question_intent.domain)
        if config is None or config.stages is None:
            self._logger.info(
                "career_timing_complete windows=0 status=absent reason=non_career_domain"
            )
        if config is None:
            return answer
        run = DomainRun(
            request=request,
            intent=selection.question_intent,
            evidence=evidence,
            chart=chart,
            facts=_d1_fact_values(chart),
            dasha_engine=self._analysis_service.dasha_engine,
            corpus=self._domain_significations(config.tag_domain),
            dasha_corpus=self._dasha_corpus,
            timing_service=self._career_timing_service,
            compare_years=lambda years: self.compare_years(config.domain, request, years),
            logger=self._logger,
        )
        return run_domain(config, run, answer)

    def _domain_significations(self, domain: JyotishDomain) -> SignificationCorpus:
        """The reviewed signification terms tagged for ``domain`` (NEXT-MARRIAGE-02)."""
        return domain_view(self._signification_corpus, domain, self._signification_tags)


def _not_explainable(
    question: str, selection: EvidenceSelectionResult, answer: DetailedComposedAnswer
) -> str | None:
    """Why an answer gets no explanation (defence in depth: the health, distress and children
    hard-guard paths already returned before the explainer)."""
    intent = selection.question_intent
    if intent.guarded_part:
        return "guarded_part"
    if (
        health_question_scope(question) is not None
        or child_question_scope(question) is not None
        or education_question_scope(question) is not None
    ):
        return "guarded_question"
    config = domain_config(intent.domain)
    if config is not None and config.out_of_scope_reply(question) is not None:
        return "out_of_scope_reply"
    if child_wording_violation(answer.answer) is not None or any(
        notice in answer.answer for notice in (CHILD_HELD_NOTICE, SOURCE_HELD_NOTICE)
    ):
        return "held_text"
    shown = [section for section in answer.consultation_sections if section.text.strip()]
    if not answer.evidence and len(shown) <= 1 and answer.career_comparison is None:
        return "one_line_answer"
    return None


def _d1_fact_values(chart: Chart) -> dict[str, object]:
    """The chart's existing D1 derived facts by id (for the lord-dignity display line)."""
    return {fact.fact_id: fact.value for fact in DerivedFactsEngine().calculate(chart).facts}


def _cited_rule_ids(
    answer: DetailedComposedAnswer, evidence: InterpretationEvidence
) -> tuple[str, ...]:
    """Every rule the answer presents: matched natal evidence, approved ledger claims, and
    the rules cited by its consultation sections (Period themes, Why, Dasha context)."""
    ids: list[str] = [item.rule_id for item in evidence.selected_matched]
    if answer.claim_ledger is not None:
        ids.extend(
            rule_id
            for claim in answer.claim_ledger.claims
            if claim.kind
            in {ClaimKind.APPROVED_INTERPRETATION, ClaimKind.APPROVED_TIMING_INTERPRETATION}
            for rule_id in claim.rule_ids
        )
    for section in answer.consultation_sections:
        ids.extend(section.interpretation_rule_ids)
        for sentence in section.synthesis_sentences:
            ids.extend(sentence.rule_ids)
    return tuple(dict.fromkeys(ids))
