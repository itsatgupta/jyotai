"""NEXT-V122: the owner's fear rule applied to the quoted source verses (2026-12-24)."""

import json
from typing import Any

import pytest
from fastapi.testclient import TestClient

from astrologer.application.provisional import (
    NOTE_HELD_BY_GUARD,
    _children_guarded,
    _passes_guards,
)
from astrologer.common.config import Settings
from astrologer.composition.children_guard import SOURCE_HELD_NOTICE, source_child_clause
from astrologer.composition.fear_guard import (
    FEAR_SWEEP,
    SOURCE_FEAR,
    evidence_note_violation,
    fear_sweep_violation,
    source_fear_clause,
)
from astrologer.knowledge.career_timing_readings import ACTIVE_CAREER_TIMING_READINGS
from astrologer.knowledge.general_approval import (
    ACTIVE_PROVISIONAL_CORPUS,
    ACTIVE_PROVISIONAL_SIGNIFICATION_CORPUS,
    active_general_approvals,
)
from astrologer.knowledge.review_pack import build_markdown, latest_record_date
from astrologer.knowledge.varga_interpretation import VARGA_SOURCES
from astrologer.knowledge.yoga_interpretation import YOGA_SOURCES, shown_source
from astrologer.localization.texts_notices import EVIDENCE_NOTICES
from astrologer.main import create_app

# --- the words -----------------------------------------------------------------------------------


@pytest.mark.parametrize(
    ("verse", "kind"),
    [
        ("मन्दादष्टमतो मृत्युस्तातादीनां विचिन्तयेत्", "death"),
        ("धनेशे मृत्युगेहस्थे", "death"),
        ("धनं धान्यं कुटुम्बं च मृत्युजालममित्रकम्", "death"),
        ("मरणं च स्वदेहस्य", "death"),
        ("उसका निधन होता है", "death"),
        ("पुत्रराज्यापभ्रंशादि पश्येत्", "royal_fall"),
        ("वह पदच्युत होता है", "royal_fall"),
        ("राजपद से पतन", "royal_fall"),
        ("शत्रुतो वित्तनाशः स्यात्", "loss"),
        ("धन की हानि", "loss"),
        ("सत्त्वसद्मभूमिपुत्रशीलचौर्यरोगब्रह्मभ्रातृ", "loss"),
        ("दरिद्रः कृपणो महान्", "loss"),
        ("वस्त्राज्जीवी च निर्धनी", "loss"),
        ("साहसी धनवर्जितः", "loss"),
        ("धन का व्यय", "expense"),
        ("बाल्ये रोगी सुखी पश्चात्", "health"),
        ("केवलं दन्तरोगवान्", "health"),
        ("वातरुक् स्थीयते हृदि", "health"),
        ("कृपणो दुःखभाग्जातः", "danger"),
        ("यात्रा में भय", "danger"),
        ("वैद्यहास्यभीश्रीशिल्पविद्यादिकारको बुधः", "danger"),
        ("स्वकुटुम्बस्य कण्टकः", "danger"),
        ("पुत्रः शत्रुत्वमाप्नुयात्", "enemies"),
        ("घर में कलह", "conflict"),
        ("पत्नी से वियोग", "separation"),
        ("देश से निर्वासन", "leaving_home"),
        ("ज्येष्ठभ्रातृसुखं न हि", "no_happiness"),
        ("न सुखं लभते क्वचित्", "no_happiness"),
    ],
)
def test_a_verse_with_a_word_of_misfortune_is_found(verse: str, kind: str) -> None:
    found = source_fear_clause(verse)
    assert found is not None and found.startswith(f"source_fear_{kind}:"), found
    assert evidence_note_violation(verse) is not None


@pytest.mark.parametrize(
    "verse",
    [
        # Words that only contain the letters of one.
        *("निरीक्षयेत्", "परीक्षयेत्", "अक्षय", "अमृत", "स्मृताः", "स्मरण", "अवधि", "उभय", "चोभय"),
        *("शुभयोग", "लाभयुक्त", "निर्भय", "अभय", "आरोग्य", "नीरोग", "रुक्म", "अच्युत", "अव्यय"),
        *("सम्बन्धन", "अशोक", "श्लोक", "भीमः", "यह भी है", "राजयोग"),
        # Verses that stay.
        "सुतेशे मातृभवने चिरं मातृसुखं भवेत्",
        "सदैव हर्षसंयुक्तः सप्तमेशे सुते स्थिते",
        "निधिक्षेत्रं गृहं चापि पातालाच्च निरीक्षयेत्",
        "मानस्ति तपोधीश दशा राज्यप्रदायिनी",
    ],
)
def test_a_verse_without_one_is_not(verse: str) -> None:
    assert source_fear_clause(verse) is None


def test_every_kind_of_the_fear_rule_has_its_words() -> None:
    # Children: ``children_guard.source_child_clause``; "undisclosed" is about JyotAI's own words.
    assert set(FEAR_SWEEP) - {"children", "undisclosed"} <= set(SOURCE_FEAR)


# --- every record --------------------------------------------------------------------------------

HELD_FOR_FEAR = {
    "provisional.bphs.d1.house_lord.2.equals_8.wealth.v1": "death",
    "provisional.bphs.d1.house_lord.2.equals_9.wealth.v1": "health",
    "provisional.bphs.d1.house_lord.2.equals_11.wealth.v1": "health",
    "provisional.bphs.d1.house_lord.7.equals_12.marriage.v1": "loss",
    "provisional.signification.bhava.2.dhana": "death",
    "provisional.signification.bhava.2.kutumba": "death",
    "provisional.signification.bhava.5.buddhi": "royal_fall",
    "provisional.signification.bhava.5.progeny": "royal_fall",
    "provisional.signification.bhava.5.vidya": "royal_fall",
    "provisional.signification.bhava.7.jaya": "death",
    "provisional.signification.graha.jupiter.progeny": "death",
    "provisional.signification.graha.mars.bhumi": "loss",
    "provisional.signification.graha.mars.sadma": "loss",
    "provisional.signification.graha.mercury.vidya": "danger",
    "provisional.signification.graha.venus.kalatra": "death",
}
"""The verses held since NEXT-V122 whose reading is shown, and the first kind each names."""

HELD_FOR_CHILDREN = {
    "provisional.bphs.d1.house_lord.2.equals_1.wealth.v1",
    "provisional.bphs.d1.house_lord.2.equals_2.wealth.v1",
    "provisional.bphs.d1.house_lord.2.equals_10.wealth.v1",
    "provisional.bphs.d1.house_lord.5.equals_9.children.v1",
    "provisional.bphs.d1.house_lord.5.equals_10.children.v1",
}
"""Held before it, for a child's sex or childlessness."""


def _shown_records() -> list[tuple[str, Any]]:
    """Every provisional rule, signification and timing reading an answer can show."""
    approvals = active_general_approvals()
    records = [
        *((r.rule_id, r) for r in ACTIVE_PROVISIONAL_CORPUS.rules if r.wording != "held"),
        *((t.term_id, t) for t in ACTIVE_PROVISIONAL_SIGNIFICATION_CORPUS.terms),
        *((r.reading_id, r) for r in ACTIVE_CAREER_TIMING_READINGS.readings),
    ]
    return [(item_id, r) for item_id, r in records if approvals.status(r) != "HELD"]


def test_every_verse_with_such_a_word_is_held_and_its_reading_stays() -> None:
    held: dict[str, str] = {}
    children = set()
    for item_id, record in _shown_records():
        reason = getattr(record, "held_reason", None) or getattr(
            record, "translation_held_reason", None
        )
        shown = _children_guarded(
            item_id,
            record.justification,
            statement=record.statement,
            placement="Your D1 second-house lord is placed in the eighth house.",
            wording_held=False,
            translation_held=reason is not None,
            held_reason=reason,
        )
        verse = record.justification.original_text
        view = shown.justification
        # The reading itself: shown, unchanged, and past the guards.
        assert shown.statement == record.statement and not shown.wording_held
        assert _passes_guards(shown.statement) and fear_sweep_violation(shown.statement) is None
        assert source_fear_clause(shown.statement) is None
        if view.original_text_held:
            assert view.original_text == SOURCE_HELD_NOTICE
            if source_child_clause(verse) is not None:
                children.add(item_id)
            else:
                found = source_fear_clause(verse)
                assert found is not None
                held[item_id] = found.split(":")[0].removeprefix("source_fear_")
        else:
            assert view.original_text == verse and source_fear_clause(verse) is None
        # Nothing else in the evidence quotes such a word.
        for text in (
            view.draft_translation,
            view.interpretive_reasoning,
            view.transcription_notes,
            view.held_reason,
            *view.conventions,
        ):
            assert text is None or source_fear_clause(text) is None, item_id
    assert held == HELD_FOR_FEAR
    assert children == HELD_FOR_CHILDREN


def test_the_notes_that_quote_such_a_word_are_held_too() -> None:
    terms = {t.term_id: t for t in ACTIVE_PROVISIONAL_SIGNIFICATION_CORPUS.terms}
    for item_id in ("graha.mars.bhumi", "graha.mars.sadma"):
        record = terms[f"provisional.signification.{item_id}"]
        view = _children_guarded(
            record.term_id,
            record.justification,
            statement=record.statement,
            placement="",
            wording_held=False,
            translation_held=True,
            held_reason=None,
        ).justification
        assert "चौर्यरोग" in (record.justification.transcription_notes or "")
        assert view.transcription_notes == NOTE_HELD_BY_GUARD


def test_the_verses_of_the_yogas_and_divisional_charts_name_none() -> None:
    quotes = [shown_source(source_id).quote for source_id in YOGA_SOURCES]
    quotes += [source.quote for source in VARGA_SOURCES.values()]
    assert len(quotes) == 18
    for quote in quotes:
        assert source_fear_clause(quote) is None and fear_sweep_violation(quote) is None, quote


def test_the_review_pack_keeps_every_held_verse_in_full_and_says_why() -> None:
    pack = build_markdown(
        ACTIVE_PROVISIONAL_CORPUS,
        latest_record_date(ACTIVE_PROVISIONAL_CORPUS, ACTIVE_PROVISIONAL_SIGNIFICATION_CORPUS),
        significations=ACTIVE_PROVISIONAL_SIGNIFICATION_CORPUS,
    )
    sections = pack.split("\n### ")
    records = dict(_shown_records())
    for item_id in HELD_FOR_FEAR:
        section = next(part for part in sections if f"`{item_id}`" in part)
        assert "**Source verse:** held in the app — it contains " in section, item_id
        assert records[item_id].justification.original_text in section, item_id


# --- in the answers ------------------------------------------------------------------------------


@pytest.mark.parametrize(
    ("question", "held", "kept"),
    [
        ("What does my chart say about my education?", "bhava.5.vidya", "यन्त्रमन्त्रौ"),
        ("What does my chart say about property?", "graha.mars.bhumi", "चौर्यरोग"),
        ("What does my chart say about my marriage?", "graha.venus.kalatra", "मृत्यु"),
        ("What does my chart say about my wealth?", "bhava.2.dhana", "मृत्युजाल"),
    ],
)
def test_an_answer_shows_the_reading_with_the_notice_in_both_languages(
    question: str, held: str, kept: str
) -> None:
    client = TestClient(create_app(Settings(llm_enabled=False, plain_words_enabled=True)))
    body = {
        "birth_input": {
            "birth_date": "1990-03-10",
            "birth_time": "18:00:00",
            "timezone": "Asia/Kolkata",
            "latitude": 28.6139,
            "longitude": 77.209,
        },
        "as_of": "2026-12-20T00:00:00Z",
        "question": question,
    }
    for language in ("en", "hi"):
        response = client.post("/api/v1/analyze", json={**body, "language": language})
        assert response.status_code == 200
        data = response.json()
        items = data["answers"][0]["provisional_interpretations"]
        item = next(i for i in items if i["rule_id"] == f"provisional.signification.{held}")
        assert item["statement"] and not item["wording_held"]
        # NEXT-V123: in Hindi on a Hindi page.
        assert item["justification"]["original_text"] == (
            EVIDENCE_NOTICES[SOURCE_HELD_NOTICE] if language == "hi" else SOURCE_HELD_NOTICE
        )
        assert item["justification"]["original_text_held"] is True
        assert kept not in json.dumps(data, ensure_ascii=False)
        # A verse without such a word is still quoted.
        assert language != "en" or all(
            i["justification"]["original_text_held"]
            or source_fear_clause(i["justification"]["original_text"]) is None
            for i in items
        )
