"""NEXT-V123: भी ("also") trips no guard, and the evidence notices are in Hindi (2026-12-24)."""

import importlib
import pkgutil
import re
from collections.abc import Iterator
from typing import Any

import pytest
from fastapi.testclient import TestClient

import astrologer.composition as composition
from astrologer.common.config import Settings
from astrologer.composition.children_guard import (
    CHILD_HELD_NOTICE,
    SOURCE_HELD_NOTICE,
    child_wording_violation,
    source_child_clause,
)
from astrologer.composition.fear_guard import (
    NOTE_HELD_BY_GUARD,
    TRANSLATION_HELD_BY_GUARD,
    evidence_note_violation,
    source_fear_clause,
)
from astrologer.composition.hindi_guard import hindi_guard_violations
from astrologer.knowledge.general_approval import (
    ACTIVE_PROVISIONAL_CORPUS,
    ACTIVE_PROVISIONAL_SIGNIFICATION_CORPUS,
    active_general_approvals,
)
from astrologer.knowledge.gentle_wordings import RULE_NOTES
from astrologer.knowledge.hindi_expert_texts import approved_hindi
from astrologer.knowledge.hindi_review import sections
from astrologer.localization.localize import localize_payload
from astrologer.localization.texts_evidence import EVIDENCE_TEXTS
from astrologer.localization.texts_notices import EVIDENCE_NOTICES
from astrologer.main import create_app

# --- भी ("also") ---------------------------------------------------------------------------------

WITH_BHI = (
    "यह भी",
    "आप भी",
    "भी",
    "यह भी एक गणना से प्राप्त तथ्य है।",
    "आप भी यही प्रश्न पूछ सकते हैं।",
    "शनि आपके 10वें भाव में है, और बुध भी।",
    "फिर भी यह अपने-आप में कोई समय स्थापित नहीं करता।",
    "किसी भी वर्ष का उत्तर देखें।",
    "इसमें कुछ भी नहीं बदला।",
    "यह सभी भावों पर लागू है, अभी भी और कभी भी।",
)
_BHI = re.compile("(?<![\u0900-\u0963\u0971-\u097f])भी(?![\u0900-\u0963\u0971-\u097f])")


@pytest.mark.parametrize("sentence", WITH_BHI)
def test_a_common_sentence_with_bhi_passes_every_guard(sentence: str) -> None:
    assert hindi_guard_violations(sentence) == []
    assert source_fear_clause(sentence) is None
    assert evidence_note_violation(sentence) is None
    assert source_child_clause(sentence) is None
    assert child_wording_violation(sentence) is None


def _patterns(value: Any, path: str) -> Iterator[tuple[str, re.Pattern[str]]]:
    if isinstance(value, re.Pattern) and isinstance(value.pattern, str):
        yield path, value
    elif isinstance(value, dict):
        for key, item in value.items():
            yield from _patterns(item, f"{path}[{key}]")
    elif isinstance(value, list | tuple):
        for number, item in enumerate(value):
            yield from _patterns(item, f"{path}[{number}]")


def test_no_guard_pattern_of_the_app_matches_bhi() -> None:
    checked = 0
    for module in pkgutil.iter_modules(composition.__path__, "astrologer.composition."):
        if not module.name.endswith("_guard"):
            continue
        for name, value in vars(importlib.import_module(module.name)).items():
            for path, pattern in _patterns(value, f"{module.name}.{name}"):
                checked += 1
                for sentence in WITH_BHI:
                    found = pattern.search(sentence)
                    # The sentence splitter matches a space.
                    assert found is None or not found.group().strip(), (path, sentence)
    assert checked > 60


def test_bhi_as_fear_is_held_only_in_the_quoted_compound_of_the_verse() -> None:
    assert source_fear_clause("वैद्यहास्यभीश्रीशिल्पविद्यादिकारको बुधः") == "source_fear_danger:हास्यभी"
    # The edition's Hindi of a verse may say "also".
    assert source_fear_clause("वह धनी भी होता है और विद्वान भी") is None


def test_bhi_changes_the_guard_result_of_no_hindi_text_of_the_app() -> None:
    texts = [hindi for section in sections() for _, hindi in section.texts]
    texts += [item.hindi for item in approved_hindi().values()]
    said = [text for text in texts if _BHI.search(text)]
    assert len(said) > 70
    for text in said:
        without = _BHI.sub(" ", text)
        assert hindi_guard_violations(text) == hindi_guard_violations(without), text
        assert source_fear_clause(text) == source_fear_clause(without), text


def test_a_hindi_answer_with_bhi_is_not_replaced_by_english() -> None:
    lines = ["Yes, and Mercury too."]
    data, block = localize_payload({"answer": lines[0]})
    assert block.untranslated == tuple(lines) and data["answer"] == lines[0]  # not a guard hold
    client = TestClient(create_app(Settings(llm_enabled=False, plain_words_enabled=True)))
    data = client.post("/api/v1/analyze", json={**BODY, "language": "hi"}).json()
    assert data["localization"]["fallback"] is None
    assert any(_BHI.search(text) for text in _strings(data))


# --- the notices ---------------------------------------------------------------------------------

BODY = {
    "birth_input": {
        "birth_date": "1990-03-10",
        "birth_time": "18:00:00",
        "timezone": "Asia/Kolkata",
        "latitude": 28.6139,
        "longitude": 77.209,
    },
    "as_of": "2026-12-20T00:00:00Z",
    "question": "What does my chart say about my education?",
}
NOTICE_FIELDS = ("original_text", "held_reason", "interpretive_reasoning", "transcription_notes")


def _strings(value: Any) -> Iterator[str]:
    if isinstance(value, str):
        yield value
    elif isinstance(value, dict):
        for item in value.values():
            yield from _strings(item)
    elif isinstance(value, list):
        for item in value:
            yield from _strings(item)


def _displayed_reasons() -> set[str]:
    """Every reason a translation is not shown that the evidence can show as written."""
    register = active_general_approvals()
    items = (*ACTIVE_PROVISIONAL_CORPUS.rules, *ACTIVE_PROVISIONAL_SIGNIFICATION_CORPUS.terms)
    return {
        item.translation_held_reason
        for item in items
        if item.translation_held_reason is not None
        and register.status(item) != "HELD"
        and evidence_note_violation(item.translation_held_reason) is None
    }


def test_every_evidence_notice_has_hindi_and_no_entry_is_unused() -> None:
    fixed = {
        SOURCE_HELD_NOTICE,
        CHILD_HELD_NOTICE,
        NOTE_HELD_BY_GUARD,
        TRANSLATION_HELD_BY_GUARD,
    }
    # NEXT-GENTLE-LIVE: and the note beside a gentler wording.
    assert set(EVIDENCE_NOTICES) == fixed | _displayed_reasons() | set(RULE_NOTES.values())


@pytest.mark.parametrize("english", EVIDENCE_NOTICES)
def test_a_notice_passes_every_guard_in_hindi(english: str) -> None:
    hindi = EVIDENCE_NOTICES[english]
    assert hindi_guard_violations(hindi) == []
    assert source_fear_clause(hindi) is None and source_child_clause(hindi) is None
    assert child_wording_violation(hindi) is None
    assert not re.search("[०-९]", hindi)


@pytest.mark.parametrize(
    "area", ["career", "marriage", "wealth", "property", "children", "education"]
)
@pytest.mark.parametrize("birth", [("1990-03-10", "18:00:00"), ("1981-05-26", "12:00:00")])
def test_the_evidence_of_a_hindi_answer_has_its_notices_in_hindi(
    area: str, birth: tuple[str, str]
) -> None:
    client = TestClient(create_app(Settings(llm_enabled=False, plain_words_enabled=True)))
    person = {**BODY["birth_input"], "birth_date": birth[0], "birth_time": birth[1]}  # type: ignore[dict-item]
    body = {
        **BODY,
        "birth_input": person,
        "question": f"What does my chart say about my {area}?",
        "include_provisional": True,
    }
    english = client.post("/api/v1/analyze", json=body).json()
    hindi = client.post("/api/v1/analyze", json={**body, "language": "hi"}).json()
    block = hindi["localization"]
    assert block["fallback"] is None and block["untranslated"] == []
    assert not set(EVIDENCE_NOTICES) & set(_strings(hindi))
    assert not set(EVIDENCE_NOTICES.values()) & set(_strings(english))
    pairs = zip(
        english["answers"][0]["provisional_interpretations"],
        hindi["answers"][0]["provisional_interpretations"],
        strict=True,
    )
    notices = 0
    for before, after in pairs:
        for name in NOTICE_FIELDS:
            text = before["justification"][name]
            # NEXT-V192: a notice, a note and the reasoning in Hindi; a source verse as printed.
            said = EVIDENCE_NOTICES.get(text) or EVIDENCE_TEXTS.get(text)
            if said is not None:
                assert after["justification"][name] == said
            elif name == "original_text":
                assert after["justification"][name] == text
            notices += text in EVIDENCE_NOTICES
        assert after["justification"]["conventions"] == [
            EVIDENCE_TEXTS[text] for text in before["justification"]["conventions"]
        ]
    assert block["english_pending_review"] == [] and block["pending_note"] is None
    assert notices or area == "career"
