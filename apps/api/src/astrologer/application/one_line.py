"""An answer reduced to one fixed line: no chart factors, no evidence, no language model.

Shared by the children hard guards (NEXT-CHILDREN-GUARD-01), the health and distress replies
and the empty-answer fallback (NEXT-LAUNCH-01).
"""

from astrologer.composition.models import ConsultationSection, DetailedComposedAnswer


def one_line_answer(answer: DetailedComposedAnswer, reply: str) -> DetailedComposedAnswer:
    """``answer`` reduced to ``reply`` (provenance fields kept)."""
    return answer.model_copy(
        update={
            "answer": reply,
            "consultation_sections": (ConsultationSection(kind="direct", text=reply),),
            "referenced_evidence_item_ids": (),
            "why_it_applies": (),
            "reviewed_interpretations": (),
            "limitations": (),
            "evidence": (),
            "narrative": None,
            "plain_words": None,
            "timing": None,
            "claim_ledger": None,
            "career_answer_plan": None,
            "career_comparison": None,
            "rule_review_types": (),
            "provisional_interpretations": (),
            # A policy line, not a corpus limit: nothing reviewed would change it.
            "corpus_limitation": False,
            "timing_answered": False,
        }
    )
