"""NEXT-V130: Pandit Shastri's answers to the method questions of the review packs.

The owner relayed his go-ahead on 2026-12-25 (by WhatsApp; the owner keeps the written
confirmation): every open method question in the packs is answered "approved as currently
implemented".  ``data/jyotish-method-answers.json`` lists each question it answers, bound to the
SHA-256 of the question as the pack prints it: a question that changes is open again.

What it does not answer (:data:`NOT_ANSWERED`): the questions that ask him for the wording of a held
verse.  "As currently implemented" supplies no wording, so those stay open and their items held.
It is an approval of what JyotAI does, not a page check of a source and not a citation: where no
verse was found, none is now.

``python -m astrologer.knowledge.method_answers --record --answered-on YYYY-MM-DD --channel TEXT``
"""

import argparse
import hashlib
import json
import sys
from collections.abc import Sequence
from datetime import date
from functools import cache
from pathlib import Path
from typing import Final, Literal, NamedTuple

from pydantic import BaseModel, ConfigDict

from astrologer.knowledge.owner_approval import display_date
from astrologer.knowledge.reviewer_identity import REVIEWER_NAME

RECORD: Final = Path(__file__).parent / "data" / "jyotish-method-answers.json"
ANSWER: Final = "approved as currently implemented"
Pack = Literal["matching", "yoga", "transit", "varga", "sitting-2", "final-review"]

NOT_ANSWERED: Final[dict[str, str]] = {
    "final-review.q3": "asks for the wording of two held Wealth verses",
    "final-review.q10": "asks for the wording of the held Children verses",
    "final-review.q14": "asks for the wording of the held Education verses",
}
"""The questions the go-ahead does not answer: each asks for new wording of a held item."""


class MethodQuestion(NamedTuple):
    question_id: str
    pack: Pack
    title: str
    text: str

    @property
    def sha256(self) -> str:
        return hashlib.sha256(self.text.encode()).hexdigest()


class _Frozen(BaseModel):
    model_config = ConfigDict(frozen=True, extra="forbid")


class AnsweredQuestion(_Frozen):
    question_id: str
    pack: Pack
    title: str
    question_sha256: str


class MethodAnswers(_Frozen):
    corpus_id: Literal["jyotish.method-answers"] = "jyotish.method-answers"
    version: str
    reviewer: str = REVIEWER_NAME
    answered_on: date
    channel: str
    answer: Literal["approved as currently implemented"] = ANSWER
    questions: tuple[AnsweredQuestion, ...]


def method_questions() -> tuple[MethodQuestion, ...]:
    """Every method question the packs print, from the packs' own code."""
    from astrologer.knowledge import (
        matching_review_pack,
        sitting2_pack,
        transit_review_pack,
        varga_review_pack,
        yoga_review_pack,
    )
    from astrologer.knowledge.provisional_pack_v7 import REVIEWER_QUESTIONS

    found = [
        MethodQuestion(f"matching.{koota.value}", "matching", koota.value, question)
        for koota, (_, question) in matching_review_pack.VARIANTS.items()
    ]
    found.append(
        MethodQuestion(
            "matching.mars", "matching", "Mars placement", matching_review_pack.MARS_QUESTION
        )
    )
    found += [
        MethodQuestion(f"yoga.{family}", "yoga", yoga_review_pack.FAMILY_TITLES[family], question)
        for family, question in yoga_review_pack.QUESTIONS.items()
    ]
    found += [
        MethodQuestion(f"transit.{index}", "transit", title, question)
        for index, (title, _, question) in enumerate(transit_review_pack.QUESTIONS, 1)
    ]
    found += [
        MethodQuestion(f"varga.{index}", "varga", title, question)
        for index, (title, _, _, question) in enumerate(varga_review_pack.QUESTIONS, 1)
    ]
    # P1 and P6 have an answer of their own (2026-12-24, ``knowledge.whole_approval``).
    first = [
        MethodQuestion(
            f"sitting-2.{q.code}", "sitting-2", q.title, " ".join((q.question, q.context)).strip()
        )
        for q in sitting2_pack.FIRST_TIMING_QUESTIONS
        if q.code in {"P3", "P4"}
    ]
    asked = [
        MethodQuestion(f"sitting-2.{q.code}", "sitting-2", q.title, q.asked)
        for q in sitting2_pack.TIMING_QUESTIONS
    ]
    found += sorted((*first, *asked), key=lambda question: question.question_id)
    found += [
        MethodQuestion(f"final-review.q{index}", "final-review", title, f"{title}\n{text}")
        for index, (title, text) in enumerate(REVIEWER_QUESTIONS, 1)
    ]
    return tuple(found)


def build_answers(*, answered_on: date, channel: str) -> MethodAnswers:
    """The record of the go-ahead: every question but the ones that ask for held wording."""
    return MethodAnswers(
        version="v1",
        answered_on=answered_on,
        channel=channel,
        questions=tuple(
            AnsweredQuestion(
                question_id=question.question_id,
                pack=question.pack,
                title=question.title,
                question_sha256=question.sha256,
            )
            for question in method_questions()
            if question.question_id not in NOT_ANSWERED
        ),
    )


@cache
def active_method_answers() -> MethodAnswers | None:
    """The packaged record; None before it is recorded."""
    if not RECORD.exists():
        return None
    return MethodAnswers.model_validate_json(RECORD.read_text("utf-8"))


def methods_approved_on() -> str | None:
    """The date shown with the approval of the methods ("25 Dec 2026"), else None."""
    answers = active_method_answers()
    return None if answers is None else display_date(answers.answered_on)


def answer_line(question_id: str, text: str) -> str | None:
    """His answer to a pack's question as printed (``text``), or None while it is open."""
    answers = active_method_answers()
    if answers is None:
        return None
    sha = hashlib.sha256(text.encode()).hexdigest()
    if not any(
        q.question_id == question_id and q.question_sha256 == sha for q in answers.questions
    ):
        return None
    return f"{answers.answer}, {answers.answered_on.isoformat()} ({answers.channel})."


def pack_answer(question_id: str, text: str) -> str:
    """A pack's answer line: his answer, or the space for one."""
    answer = answer_line(question_id, text)
    return "Your answer:" if answer is None else f"Your answer: **{answer}**"


def main(argv: Sequence[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description="Record the answers to the method questions.")
    parser.add_argument("--record", action="store_true", required=True)
    parser.add_argument("--answered-on", type=date.fromisoformat, required=True)
    parser.add_argument("--channel", required=True, help="how the decision reached engineering")
    args = parser.parse_args(argv)
    if active_method_answers() is not None:
        parser.error("the answers are already recorded")
    answers = build_answers(answered_on=args.answered_on, channel=args.channel)
    text = json.dumps(answers.model_dump(mode="json"), ensure_ascii=False, indent=2)
    RECORD.write_text(text + "\n", encoding="utf-8")
    active_method_answers.cache_clear()
    print(json.dumps({"answered": len(answers.questions), "open": NOT_ANSWERED}, indent=2))
    return 0


if __name__ == "__main__":
    sys.exit(main())
