"""NEXT-CONSOLIDATE-01 (open item 15): Career on the domain template.

Career is the one domain with reviewed timing rules, so its :class:`DomainConfig` carries
:class:`DomainStages` instead of the generic sections; :func:`run_domain` runs them in order:

1. **timing**: the reviewed Career timing rules over the asked range (or the 40-year forward
   horizon), or an UNSUPPORTED status for a comparison, a month/date precision request or a
   range outside the horizon (moved unchanged from ``application.answer``);
2. **compose**: the Career claim ledger, the answer plan (year glance, Period themes, Why,
   Dasha context) and the reviewed Career answer text (``application.career_claims``);
3. **comparison**: a two-year question becomes the factual side-by-side
   (``application.career_comparison``; never a ranking).

The year question ("How is my career in <year>?", one comparison column each) and the "Which
Dasha applies?" texts for a year answer are part of the stages, so the consultation reads them
from the registry instead of naming Career.  Every text and every code path is the v29 one:
Career answers are byte-identical (benchmark v30 replays them).
"""

import logging
from collections import defaultdict
from datetime import UTC, date, datetime, timedelta
from typing import Final, Literal

from astrologer.application.answer_plan import build_career_answer_plan
from astrologer.application.career_claims import answer_career, build_career_ledger
from astrologer.application.domain_pipeline import (
    DomainConfig,
    DomainRun,
    DomainStages,
    YearDashaTexts,
)
from astrologer.astrology.intervals import TimeInterval
from astrologer.composition.models import (
    CareerTimingContext,
    CareerTimingProvenance,
    CareerTimingWindowDisplay,
    DetailedComposedAnswer,
)
from astrologer.knowledge.models import JyotishDomain
from astrologer.questions.models import (
    CareerQuestionFocus,
    QuestionDomain,
    RequestedTimingPrecision,
    ResolvedTimeRange,
    TemporalIntent,
)
from astrologer.timing_rules import CareerTimingRequest
from astrologer.timing_rules.models import (
    CareerTimingEvidence,
    CareerTimingResponse,
    MoonVenusCareerTimingEvidence,
    NinthLordInTenthCareerTimingEvidence,
    TimingRuleStatus,
)
from astrologer.timing_rules.registry import get_active_timing_release

ASK_TIMING_HORIZON: Final = timedelta(days=365.25 * 40)
CAREER_YEAR_QUESTION: Final = "How is my career in {year}?"
_NO_MATCH_MESSAGE: Final = (
    "No reviewed Career timing window is currently established from the active governed "
    "timing corpus."
)
_UNKNOWN_MESSAGE: Final = (
    "Available chart facts were not sufficient to evaluate the reviewed Career timing rule."
)
CAREER_YEAR_DASHA_TEXTS: Final = YearDashaTexts(
    not_evaluated="Career timing was not evaluated for the earlier answer.",
    match_prefix="Approved Career timing interpretation: ",
    no_match="No reviewed Career timing rule matched {year}.",
    unknown="Career timing could not be evaluated from the available rule facts.",
    closing=(
        " These calculated periods alone do not establish a promotion, salary change, "
        "job change, other event, or exact date."
    ),
)


def career_timing(run: DomainRun, answer: DetailedComposedAnswer) -> DetailedComposedAnswer:
    """Stage 1: the reviewed Career timing context of the asked range (see module docstring)."""
    intent = run.intent
    request = run.request
    logger = run.logger
    if intent.domain is not QuestionDomain.CAREER:
        logger.info("career_timing_complete windows=0 status=absent reason=non_career_domain")
        return answer
    if not intent.requires_timing:
        logger.info("career_timing_complete windows=0 status=absent reason=requires_timing_false")
        return answer
    if intent.career_focus is CareerQuestionFocus.COMPARISON:
        release = get_active_timing_release()
        return answer.model_copy(
            update={
                "timing": CareerTimingContext(
                    timing_answerability_established=False,
                    status="UNSUPPORTED",
                    scope="requested_range",
                    requested_start_date=intent.time_range.start_date
                    if intent.time_range
                    else None,
                    requested_end_date=intent.time_range.end_date if intent.time_range else None,
                    timing_release_id=release.release_id,
                    timing_release_version=release.release_version,
                    message=(
                        "No reviewed method ranks two periods; each year's timing is "
                        "evaluated separately in the side-by-side comparison."
                    ),
                )
            }
        )
    if intent.requested_timing_precision in {
        RequestedTimingPrecision.MONTH,
        RequestedTimingPrecision.EXACT_MONTH,
        RequestedTimingPrecision.EXACT_DATE,
    }:
        release = get_active_timing_release()
        return answer.model_copy(
            update={
                "timing": CareerTimingContext(
                    timing_answerability_established=False,
                    status="UNSUPPORTED",
                    scope="precision_unsupported",
                    requested_start_date=intent.time_range.start_date
                    if intent.time_range
                    else None,
                    requested_end_date=intent.time_range.end_date if intent.time_range else None,
                    timing_release_id=release.release_id,
                    timing_release_version=release.release_version,
                    message=(
                        "The requested month or date precision is not supported by active "
                        "Career timing rules; timing was not evaluated."
                    ),
                )
            }
        )
    if run.timing_service is None:
        logger.info(
            "career_timing_complete windows=0 status=absent reason=timing_service_unavailable"
        )
        return answer
    as_of = request.as_of.astimezone(UTC)
    supported = TimeInterval(start=as_of, end=as_of + ASK_TIMING_HORIZON)
    requested_range = intent.time_range
    if requested_range is not None:
        requested = calendar_interval(requested_range, request.as_of)
        evaluated = requested.intersection(supported)
    elif intent.temporal_intent is TemporalIntent.HISTORICAL:
        evaluated = None
    else:
        evaluated = supported
    if evaluated is None:
        release = get_active_timing_release()
        return answer.model_copy(
            update={
                "timing": CareerTimingContext(
                    timing_answerability_established=False,
                    status="UNSUPPORTED",
                    scope="requested_range" if requested_range else "historical_unbounded",
                    requested_start_date=requested_range.start_date if requested_range else None,
                    requested_end_date=requested_range.end_date if requested_range else None,
                    calendar_timezone_offset=request.as_of.strftime("%z")
                    if requested_range
                    else None,
                    timing_release_id=release.release_id,
                    timing_release_version=release.release_version,
                    message=(
                        "The requested period is outside the supported forward Career timing "
                        "horizon; no timing rule was evaluated for it."
                    ),
                )
            }
        )
    logger.info("career_timing_service_invoked")
    try:
        result = run.timing_service.analyze(
            CareerTimingRequest(
                birth_input=request.birth_input,
                domain="career",
                as_of=evaluated.start,
                horizon_end=evaluated.end,
            ),
            dasha_engine=run.dasha_engine,
        )
    except (RuntimeError, ValueError):
        logger.info(
            "career_timing_complete windows=0 status=absent reason=timing_service_unavailable"
        )
        raise
    _log_timing_rule_summaries(logger, result)
    for window in result.windows:
        logger.info("career_timing_window precision=%s", window.precision.value)
    if result.windows:
        logger.info("career_timing_complete windows=%s status=attached", len(result.windows))
    else:
        reason = (
            "unknown_timing"
            if any(item.status is TimingRuleStatus.UNKNOWN for item in result.evidence)
            else "no_matching_timing"
        )
        logger.info("career_timing_complete windows=0 status=absent reason=%s", reason)
    return answer.model_copy(
        update={
            "timing": timing_context(result).model_copy(
                update={
                    "scope": "requested_range" if requested_range else "default_40_year_horizon",
                    "requested_start_date": requested_range.start_date if requested_range else None,
                    "requested_end_date": requested_range.end_date if requested_range else None,
                    "calendar_timezone_offset": request.as_of.strftime("%z")
                    if requested_range
                    else None,
                    "evaluated_start": evaluated.start,
                    "evaluated_end": evaluated.end,
                    "partially_supported": requested_range is not None and requested != evaluated,
                }
            )
        }
    )


def career_compose(run: DomainRun, timed: DetailedComposedAnswer) -> DetailedComposedAnswer:
    """Stage 2: claim ledger, answer plan (year glance, Period themes, Why, Dasha context)
    and the reviewed Career answer."""
    ledger = build_career_ledger(run.evidence, run.intent, timed.timing)
    plan = build_career_answer_plan(
        run.intent,
        ledger,
        timed.timing,
        run.chart,
        run.request.as_of,
        run.dasha_engine,
        run.dasha_corpus,
        run.corpus,
    )
    return answer_career(timed, ledger, run.intent, plan, run.request.as_of)


def career_comparison(run: DomainRun, answered: DetailedComposedAnswer) -> DetailedComposedAnswer:
    """Stage 3: a two-year question becomes the factual side-by-side (never a ranking)."""
    intent = run.intent
    if intent.career_focus is not CareerQuestionFocus.COMPARISON or (
        len(intent.comparison_years) != 2
    ):
        return answered
    comparison = run.compare_years((intent.comparison_years[0], intent.comparison_years[1]))
    if comparison is None:
        return answered
    return answered.model_copy(
        update={"answer": comparison.text(), "career_comparison": comparison}
    )


CAREER_STAGES: Final = DomainStages(
    timing=career_timing,
    compose=career_compose,
    comparison=career_comparison,
    year_question=CAREER_YEAR_QUESTION,
    year_dasha=CAREER_YEAR_DASHA_TEXTS,
)

CAREER_DOMAIN: Final = DomainConfig(
    domain=QuestionDomain.CAREER,
    tag_domain=JyotishDomain.CAREER,
    answer_version="career-answer-v1",
    houses=(10,),
    karakas=(),
    composer="career",
    stages=CAREER_STAGES,
)


def calendar_interval(time_range: ResolvedTimeRange, reference: datetime) -> TimeInterval:
    """Turn inclusive local calendar dates into a UTC half-open interval."""
    zone = reference.tzinfo
    assert zone is not None  # validated by DeterministicAnalysisRequest
    start = datetime.combine(time_range.start_date, datetime.min.time(), tzinfo=zone)
    if time_range.end_date == date.max:
        # The representable upper bound is far beyond the supported 40-year horizon.
        end_utc = datetime.max.replace(tzinfo=UTC)
    else:
        end = datetime.combine(
            time_range.end_date + timedelta(days=1), datetime.min.time(), tzinfo=zone
        )
        end_utc = end.astimezone(UTC)
    return TimeInterval(start=start.astimezone(UTC), end=end_utc)


def _log_timing_rule_summaries(logger: logging.Logger, result: CareerTimingResponse) -> None:
    """Emit one privacy-safe INFO diagnostic per rule, not per evaluated interval.

    A diagnostic summary is MATCH if any interval matches, otherwise UNKNOWN if any interval is
    unknown, and FALSE otherwise. This is logging-only aggregation; response evidence remains
    interval-level and unchanged.
    """
    grouped: dict[
        str,
        list[
            CareerTimingEvidence
            | MoonVenusCareerTimingEvidence
            | NinthLordInTenthCareerTimingEvidence
        ],
    ] = defaultdict(list)
    for item in result.evidence:
        grouped[item.rule_id].append(item)
    windows_by_rule: dict[str, int] = defaultdict(int)
    for window in result.windows:
        windows_by_rule[window.rule_id] += 1

    for rule_id, evaluations in grouped.items():
        statuses = [item.status for item in evaluations]
        if TimingRuleStatus.MATCH in statuses:
            status = TimingRuleStatus.MATCH
        elif TimingRuleStatus.UNKNOWN in statuses:
            status = TimingRuleStatus.UNKNOWN
        else:
            status = TimingRuleStatus.FALSE
        logger.info(
            "career_timing_rule rule_id=%s status=%s precision=%s evaluations=%s matches=%s "
            "unknown=%s windows=%s",
            rule_id,
            status.value,
            evaluations[0].precision.value,
            len(evaluations),
            statuses.count(TimingRuleStatus.MATCH),
            statuses.count(TimingRuleStatus.UNKNOWN),
            windows_by_rule[rule_id],
        )


def timing_context(result: CareerTimingResponse) -> CareerTimingContext:
    status: Literal["MATCH", "NO_MATCH", "UNKNOWN"]
    windows = tuple(
        CareerTimingWindowDisplay(
            rule_id=window.rule_id,
            precision=window.precision.value,
            source_start=window.source_interval.start,
            source_end=window.source_interval.end,
            effective_start=window.effective_window.start,
            effective_end=window.effective_window.end,
            mahadasha_lord=window.mahadasha_lord.value if window.mahadasha_lord else None,
            antardasha_lord=window.antardasha_lord.value if window.antardasha_lord else None,
            why_this_period_applies=window.why_this_period_applies,
            reviewed_statement=window.reviewed_statement,
            limitations=window.limitations,
            source=CareerTimingProvenance(
                source_work=window.source.source_work,
                section=window.source.section,
                verse=window.source.verse,
                chart_scope=window.chart_scope,
                dasha_scope=window.dasha_scope,
                precision=window.precision.value,
            ),
        )
        for window in sorted(
            result.windows,
            key=lambda window: (
                window.effective_window.start,
                window.effective_window.end,
                window.precision.value,
                window.rule_id,
            ),
        )
    )
    if result.timing_answerability_established:
        status = "MATCH"
        message = "Reviewed Career timing context is available for this chart."
    elif any(item.status is TimingRuleStatus.UNKNOWN for item in result.evidence):
        status = "UNKNOWN"
        message = _UNKNOWN_MESSAGE
    else:
        status = "NO_MATCH"
        message = _NO_MATCH_MESSAGE
    legacy_window = (
        windows[0] if len({window.rule_id for window in windows}) == 1 and windows else None
    )
    return CareerTimingContext(
        timing_answerability_established=result.timing_answerability_established,
        status=status,
        timing_release_id=result.timing_release_id,
        timing_release_version=result.timing_release_version,
        windows=windows,
        message=message,
        precision=legacy_window.precision if legacy_window is not None else None,
        reviewed_statement=legacy_window.reviewed_statement if legacy_window is not None else None,
        why_this_period_applies=(
            legacy_window.why_this_period_applies if legacy_window is not None else None
        ),
        limitations=legacy_window.limitations if legacy_window is not None else (),
    )
