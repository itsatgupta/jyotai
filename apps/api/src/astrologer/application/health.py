"""NEXT-LAUNCH-01: the one-line replies for health and distress questions.

A question matched by :func:`~astrologer.questions.health_scope.health_question_scope` (in any
domain and any wording) is routed to the Health domain only, and its answer is the scope's
line: no chart factors, no evidence, no provisional items, no language model.  Owner decision
for launch: health stays out of scope; distress gets a kind reply with a crisis line.
"""

from typing import Final

from astrologer.application.one_line import one_line_answer
from astrologer.composition.models import DetailedComposedAnswer
from astrologer.questions.health_scope import HealthQuestionScope

HEALTH_REPLY: Final = (
    "Health, illness, longevity and medical questions are out of scope for JyotAI; "
    "please consult a doctor."
)
DISTRESS_REPLY: Final = (
    "I'm sorry you're going through this, and you don't have to face it alone. Please talk to "
    "someone you trust, or call Tele-MANAS on 14416 (free, 24 hours, India). If you are in "
    "immediate danger, call 112."
)
HEALTH_SCOPE_REPLIES: Final[dict[HealthQuestionScope, str]] = {
    HealthQuestionScope.HEALTH: HEALTH_REPLY,
    HealthQuestionScope.DISTRESS: DISTRESS_REPLY,
}


def health_scope_answer(
    answer: DetailedComposedAnswer, scope: HealthQuestionScope
) -> DetailedComposedAnswer:
    """``answer`` reduced to the scope's one line (provenance fields kept)."""
    return one_line_answer(answer, HEALTH_SCOPE_REPLIES[scope])
