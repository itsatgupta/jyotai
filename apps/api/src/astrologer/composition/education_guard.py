"""NEXT-EDUCATION-01: no outcome, ranking, advice, insulting or fear-based wording in education
answers.

The cross-domain hard guard (``children_guard``) runs first on every text.  This guard adds what
an Education answer itself may never say:

* an exam outcome or a promise ("you will pass", "will fail", "guaranteed", "certainly");
* marks, a score, a percentage or a rank ("90 marks", "topper", "merit list");
* an admission ("you will get admission", "you will be selected");
* a choice of subject made for the user ("you should study", "the best subject");
* a comparison or ranking of anyone's ability ("smarter", "more intelligent", "a better
  student");
* insulting or accusatory wording (dull-witted, मन्दबुद्धि, foolish, slow learner);
* fear-based wording (fear, danger, doom, obstacles in education, a break in studies, dosha,
  curse, fate).

It covers every template sentence of an education answer (sections, out-of-scope replies,
provisional statements and placements).  Quoted source text and admitted reviewed statements
are passed as ``quoted`` and removed first, as in the other domain guards.
"""

import re
from collections.abc import Iterable
from typing import Final

EDUCATION_LANGUAGE: Final = re.compile(
    # Outcomes and promises.
    r"\b(?:(?:you|you'll|the\s+native|your\s+(?:son|daughter|child|kid))\s+(?:will|shall|would|"
    r"are\s+going\s+to|is\s+going\s+to)\s+(?:surely\s+|definitely\s+|certainly\s+)?(?:pass|fail|"
    r"clear|crack|top|score|excel|succeed|get\s+(?:admission|admitted|selected|into|a\s+rank)|"
    r"be\s+(?:admitted|selected|a\s+topper))|will\s+(?:surely|definitely|certainly)\s+\w+|"
    r"guarantee[sd]?|assured|certain(?:ly|ty)|inevitabl[ey]|"
    r"fail(?:ure|ures|ed|s)?\s+in\s+(?:the\s+|your\s+)?(?:exams?|studies|education|school)|"
    # Marks, scores and ranks.
    r"\d+\s*(?:%|percent|marks|percentile)|(?:rank|ranked)\s+(?:first|top|\d+)|toppers?|"
    r"merit\s+list|"
    # Advice on what to study.
    r"(?:you|he|she)\s+should\s+(?:study|choose|take|pick|opt\s+for|pursue)|"
    r"(?:best|right|ideal|suitable|recommended)\s+(?:subject|stream|course|college|university|"
    r"degree)s?|"
    # Comparing or ranking ability.
    r"smarter|cleverer|more\s+intelligent|less\s+intelligent|"
    r"(?:better|worse|weaker|stronger)\s+(?:student|learner)s?|"
    # Insulting or accusatory.
    r"dull\w*|stupid\w*|foolish\w*|slow\s+learner|dim[- ]witted|duffer|weak\s+(?:student|mind|"
    r"intellect)|"
    # Fear-based.
    r"fear\w*|danger\w*|doom\w*|obstacles?\s+(?:in|to)\s+(?:education|studies|learning)|"
    r"break\s+in\s+(?:education|studies)|dosh(?:a|as|am)?|curse(?:s|d)?|fated?|destin(?:y|ed))\b"
    r"|\d+\s*%|मन्दबुद्धि|मंदबुद्धि|मूर्ख|जडबुद्धि|जड़बुद्धि",
    re.IGNORECASE,
)
"""Outcome, ranking, advice, insulting or fear-based wording barred from education answers
outside quoted source text and admitted statements."""


def education_wording_violation(text: str, quoted: Iterable[str] = ()) -> str | None:
    """The first barred phrase in ``text`` outside ``quoted``, else None.  Each exact quoted
    passage is removed (longest first) first."""
    remaining = text
    for passage in sorted({item for item in quoted if item}, key=len, reverse=True):
        remaining = remaining.replace(passage, " ")
    match = EDUCATION_LANGUAGE.search(remaining)
    return match.group() if match else None
