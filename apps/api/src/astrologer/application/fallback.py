"""NEXT-LAUNCH-01: the production empty-answer fallback.

The wording guards fail closed: a section they reject is dropped.  If the guards leave an
answer or a reply with nothing to show, the API returns one fixed line instead of an empty
card, and counts it.  "Empty" is the benchmark answer gate's definition (v30):

* an answer whose text is blank;
* a domain-template answer (every registered domain but Career) with no section left, or
  without its direct line;
* a consultation reply with no analysis, no comparison and blank reply text.

The fallback line carries no chart factor and no evidence.  Each use is logged as
``empty_answer_fallback`` with the running process-local total, so a guard that empties
answers in production shows up in the logs instead of as a blank screen.
"""

import logging
from threading import Lock
from typing import Final, Literal

from astrologer.application.answer import AskJyotAIResult
from astrologer.application.consultation import ConsultationResponse
from astrologer.application.domains import DOMAIN_CONFIGS
from astrologer.application.one_line import one_line_answer
from astrologer.composition.models import DetailedComposedAnswer
from astrologer.questions.models import QuestionDomain

EMPTY_ANSWER_FALLBACK: Final = (
    "JyotAI can't answer this safely; try rephrasing or ask about a specific area of your chart."
)
_LOGGER = logging.getLogger(__name__)
Surface = Literal["analyze", "consultation"]


class EmptyAnswerCounter:
    """A process-local, thread-safe count of fallback uses (by surface and kind)."""

    def __init__(self) -> None:
        self._lock = Lock()
        self._counts: dict[str, int] = {}

    def increment(self, key: str) -> int:
        with self._lock:
            self._counts[key] = self._counts.get(key, 0) + 1
            return sum(self._counts.values())

    def snapshot(self) -> dict[str, int]:
        with self._lock:
            return dict(self._counts)

    def reset(self) -> None:
        with self._lock:
            self._counts.clear()


EMPTY_ANSWER_COUNTER: Final = EmptyAnswerCounter()


def _template_domains() -> frozenset[QuestionDomain]:
    return frozenset(domain for domain in DOMAIN_CONFIGS if domain is not QuestionDomain.CAREER)


def is_empty_answer(answer: DetailedComposedAnswer, domain: QuestionDomain | None) -> bool:
    """True when the guards left nothing to show (module docstring)."""
    if not answer.answer.strip():
        return True
    if domain in _template_domains():
        kinds = [section.kind for section in answer.consultation_sections if section.text.strip()]
        return not kinds or "direct" not in kinds
    return False


def _count(surface: Surface, kind: str, domain: str) -> None:
    total = EMPTY_ANSWER_COUNTER.increment(f"{surface}:{kind}")
    _LOGGER.warning(
        "empty_answer_fallback surface=%s kind=%s domain=%s total=%d", surface, kind, domain, total
    )


def with_answer_fallback(result: AskJyotAIResult, surface: Surface) -> AskJyotAIResult:
    """``result`` with every empty answer replaced by the fallback line."""
    intents = result.routing.intents
    answers: list[DetailedComposedAnswer] = []
    changed = False
    for index, answer in enumerate(result.answers):
        domain = intents[index].domain if index < len(intents) else None
        if is_empty_answer(answer, domain):
            _count(surface, "answer", domain.value if domain else "unknown")
            answers.append(one_line_answer(answer, EMPTY_ANSWER_FALLBACK))
            changed = True
        else:
            answers.append(answer)
    return result.model_copy(update={"answers": tuple(answers)}) if changed else result


def with_consultation_fallback(response: ConsultationResponse) -> ConsultationResponse:
    """``response`` with an empty answer or an empty reply replaced by the fallback line."""
    if response.analysis is not None:
        analysis = with_answer_fallback(response.analysis, "consultation")
        if analysis is response.analysis:
            return response
        return response.model_copy(update={"analysis": analysis})
    if response.career_comparison is not None or (response.reply or "").strip():
        return response
    _count(
        "consultation", "reply", response.state.domain.value if response.state.domain else "none"
    )
    return response.model_copy(update={"reply": EMPTY_ANSWER_FALLBACK, "consultation_sections": ()})
