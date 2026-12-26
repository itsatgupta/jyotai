"""NEXT-MATCHING-01, step 0 (owner sign-off, 2026-12-12): any sentence that would appear twice in
one panel, or in one Astrologer's view, is shown only the first time; no approved text changes; a
commentary is never shortened.  Synthetic births only."""

import hashlib
import json
import sys
from collections import Counter
from pathlib import Path
from typing import Any

import pytest

from astrologer.application import plain_words_panel
from astrologer.application.plain_words_panel import said_once
from astrologer.composition import astro_view
from astrologer.composition.astro_view import said_once_in_view
from astrologer.composition.models import PlainWordsParagraph
from astrologer.composition.no_repeat import say_once, sentences
from astrologer.knowledge.commentary import CommentaryLibrary
from astrologer.knowledge.gentle_wordings import shown_wording
from astrologer.knowledge.review_status import commentary_as_now

sys.path.insert(0, str(Path(__file__).parent))
from test_astro_view_01 import QUESTIONS, answers  # noqa: E402
from test_commentary_01 import (  # noqa: E402
    BASELINE,
    BASELINE_BIRTHS,
    FakeJudge,
    FakeWriter,
    fetch,
    view_client,
)
from test_panel_fix import BIRTHS, NEW_BIRTHS, SHARED_CLOSING_BIRTHS  # noqa: E402
from test_timing_fix import _public  # noqa: E402


def test_say_once_keeps_the_first_and_drops_every_later_repeat() -> None:
    texts = ["A one. B two.", "B two. C three.", "C three.", "D four. A one."]
    assert say_once(texts) == ["A one. B two.", "C three.", "", "D four."]
    # A text with nothing removed keeps its spacing; a repeat inside one text goes too.
    assert say_once(["Same  spacing.  Kept."]) == ["Same  spacing.  Kept."]
    assert say_once(["X one. X one."]) == ["X one."]


def test_a_protected_text_is_never_shortened_and_counts_as_said() -> None:
    texts = ["A one.", "A one. B two.", "B two. C three."]
    assert say_once(texts, protected={1}) == ["A one.", "A one. B two.", "C three."]


def test_the_panel_drops_a_paragraph_with_nothing_left_and_never_touches_a_commentary() -> None:
    def para(topic: str, text: str) -> PlainWordsParagraph:
        # Built without validation: only topic and text matter to the rule.
        return PlainWordsParagraph.model_construct(topic=topic, text=text, cites=("x",))

    paragraphs = [
        para("derivation", "Your Lagna is Leo. It is ruled by the Sun."),
        para("commentary", "It is ruled by the Sun. A commentary sentence."),
        para("provisional", "A commentary sentence. Its own sentence."),
        para("term", "Your Lagna is Leo."),
    ]
    result = said_once(paragraphs)
    assert [p.text for p in result] == [
        "Your Lagna is Leo. It is ruled by the Sun.",
        "It is ruled by the Sun. A commentary sentence.",
        "Its own sentence.",
    ]


def test_the_view_says_a_sentence_once_and_keeps_each_commentary_whole() -> None:
    commentary = "The astrologer's note. It is ruled by the Sun."
    paragraphs = [
        "It is ruled by the Sun. In plain words, this is so.",
        f"Before it. {commentary} After it.",
        "In plain words, this is so. A last sentence.",
    ]
    result, segments = said_once_in_view(paragraphs, {"c1": commentary}, with_segments=True)
    assert result == [
        "It is ruled by the Sun. In plain words, this is so.",
        f"Before it. {commentary} After it.",
        "A last sentence.",
    ]
    assert segments[1] == (("Before it.", None), (commentary, "c1"), ("After it.", None))
    assert segments[0] == segments[2] == ()


def test_no_commentary_is_shortened_and_no_panel_repeats_a_sentence() -> None:
    """Every panel of the panel-fix charts (synthetic), every area, toggle off and on: each
    commentary is its record's text word for word (NEXT-V126: with what it says of the app as it is
    now), and no sentence is said twice."""
    library = CommentaryLibrary()
    records = {record.commentary_id: record for record in library.corpus.records}
    client = _public()
    panels = commentaries = 0
    for birth in (*BIRTHS, *NEW_BIRTHS, *SHARED_CLOSING_BIRTHS):
        for question in QUESTIONS.values():
            for provisional in (False, True):
                for answer in answers(
                    client, question, birth=birth, provisional=provisional, token=False
                ):
                    panel = answer.get("plain_words")
                    if panel is None:
                        continue
                    panels += 1
                    said = Counter(s for p in panel["paragraphs"] for s in sentences(p["text"]))
                    assert max(said.values()) == 1, (birth, question)
                    for paragraph in panel["paragraphs"]:
                        if paragraph["topic"] == "commentary":
                            commentaries += 1
                            record = records[paragraph["commentary"]["commentary_id"]]
                            gentle = shown_wording(record.commentary_id)
                            text = record.text if gentle is None else gentle.english
                            assert paragraph["text"] == commentary_as_now(text)
    assert panels > 100 and commentaries > 0


# --- the preview's frozen view baseline (NEXT-COMMENTARY-01) -----------------------------------


def _baseline_run() -> dict[str, list[object]]:
    seen: dict[str, list[object]] = {}
    for index, birth in enumerate(BASELINE_BIRTHS):
        for domain, question in QUESTIONS.items():
            for provisional in (False, True):
                writer, judge = FakeWriter(), FakeJudge()
                test_client = view_client(writer, judge)
                (answer,) = answers(test_client, question, birth=birth, provisional=provisional)
                view = fetch(test_client, answer)
                digest = hashlib.sha256()
                for request in (*writer.requests, *judge.requests):
                    digest.update(request.system_instructions.encode())
                    digest.update(b"\0")
                    digest.update(request.user_payload_json.encode())
                    digest.update(b"\1")
                kept = (
                    "paragraphs",
                    "input_version",
                    "writer_prompt_version",
                    "judge_prompt_version",
                    "checks_version",
                    "input_sha256",
                )
                text = json.dumps({k: view[k] for k in kept}, sort_keys=True) if view else ""
                seen[f"{index}:{domain}:{int(provisional)}"] = [
                    digest.hexdigest(),
                    hashlib.sha256(text.encode()).hexdigest(),
                    len(writer.requests) + len(judge.requests),
                    view["paragraphs"] if view else None,
                ]
    return seen


def test_step_0_changes_two_preview_views_of_the_frozen_baseline_and_only_as_decided(
    no_general_approval: None, monkeypatch: pytest.MonkeyPatch
) -> None:
    """With no approval of the review packs (the baseline's own setting), the step-0 changes move
    exactly two of its 36 entries: ``2:career:1`` (toggle on: the panel now explains a timing
    reading whose plain words the owner approved, so the view's requests carry them) and
    ``1:wealth:1`` (the same requests; the view says once a sentence it said twice).  Every other
    entry, and with both changes undone every entry, is the baseline's (``test_commentary_01``)."""
    baseline = json.loads(BASELINE.read_text())
    now = _baseline_run()
    changed = {key for key, value in now.items() if value[:3] != baseline[key]}
    assert changed == {"2:career:1", "1:wealth:1"}
    # 2:career:1: only the paraphrases changed (as before NEXT-MATCHING-01 with the drafts).
    corpus = plain_words_panel.active_paraphrase_corpus()
    drafts = corpus.model_copy(
        update={
            "records": tuple(
                record.model_copy(update={"status": "DRAFT", "owner_approval": None})
                if record.kind == "timing_reading"
                else record
                for record in corpus.records
            ),
            "version": "v5",
        }
    )
    monkeypatch.setattr(plain_words_panel, "active_paraphrase_corpus", lambda: drafts)
    with_drafts = _baseline_run()
    assert {key for key, value in with_drafts.items() if value[:3] != baseline[key]} == {
        "1:wealth:1"
    }
    # 1:wealth:1: the requests are the baseline's; rendered with every sentence, the view is the
    # baseline's; said once, one repeated sentence goes.
    assert now["1:wealth:1"][0] == baseline["1:wealth:1"][0]

    def every_sentence(
        paragraphs: list[str], texts: dict[str, str], *, with_segments: bool
    ) -> tuple[list[str], list[Any]]:
        return list(paragraphs), [
            astro_view._segments(p, texts) if with_segments else () for p in paragraphs
        ]

    monkeypatch.setattr(astro_view, "said_once_in_view", every_sentence)
    whole = _baseline_run()
    assert {key: value[:3] for key, value in whole.items()} == baseline
    before = [p["text"] for p in whole["1:wealth:1"][3]]
    after = [p["text"] for p in now["1:wealth:1"][3]]
    said_before = Counter(s for text in before for s in sentences(text))
    assert [s for s, n in said_before.items() if n > 1] == ["This is what the text says."]
    said_after = Counter(s for text in after for s in sentences(text))
    assert max(said_after.values()) == 1
    assert sum(said_before.values()) - sum(said_after.values()) == 1
