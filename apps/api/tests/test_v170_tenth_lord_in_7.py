"""NEXT-V170: the 10th lord in the 7th house shows Pandit Shastri's own reading, reviewed and dated,
wherever readings of the 10th lord appear; the 10th lord in the 8th stays held."""

from collections.abc import Iterator
from pathlib import Path
from typing import Any

import pytest
from fastapi.testclient import TestClient
from test_career_answer_wording import _birth

from astrologer.api import horoscope
from astrologer.application.horoscope import english_violation, hindi_violations
from astrologer.common.config import Settings
from astrologer.composition.horoscope_models import HoroscopeDocument, ReadingBlock
from astrologer.knowledge import ACTIVE_PRODUCTION_RELEASE
from astrologer.knowledge.admit02_pack_v1 import ACTIVE_PRODUCTION_RELEASE as RELEASE_V12
from astrologer.knowledge.admit02_pack_v1 import RULE_IN_7, STATEMENT_IN_7_PAUSED
from astrologer.knowledge.career_part0_pack_v1 import RULE_IN_8
from astrologer.knowledge.corpus import ProductionCorpusLoader
from astrologer.knowledge.gentle_wordings import hindi_violation
from astrologer.knowledge.hindi_expert_texts import approved_hindi
from astrologer.knowledge.reviewer_guard import ai_review_violation
from astrologer.knowledge.tenth_lord_in_7_pack_v1 import (
    INTERPRETATION_IN_7,
    PASSAGE_IN_7,
    RECORD,
    STATEMENT_IN_7,
    WITHHELD_WORDING_RULE_IDS,
)
from astrologer.main import create_app

REPO = Path(__file__).resolve().parents[3]
# Synthetic births, 0°N 0°E.
IN_7 = _birth("1986-02-12", "12:00:00").model_dump(mode="json")
IN_8 = _birth("1986-01-13", "12:00:00").model_dump(mode="json")
QUESTION = "What does my chart say about my career?"
HINDI = approved_hindi()[STATEMENT_IN_7].hindi


@pytest.fixture(scope="module")
def client() -> Iterator[TestClient]:
    with TestClient(create_app(Settings(llm_enabled=False, plain_words_enabled=True))) as found:
        yield found


def _answer(client: TestClient, birth: dict[str, Any], language: str = "en") -> dict[str, Any]:
    response = client.post(
        "/api/v1/analyze",
        json={
            "birth_input": birth,
            "question": QUESTION,
            "as_of": "2026-12-28T00:00:00Z",
            "language": language,
        },
    )
    assert response.status_code == 200
    (answer,) = response.json()["answers"]
    return answer


def _tenth(client: TestClient, birth: dict[str, Any], language: str = "en") -> dict[str, Any]:
    page = client.post(
        "/api/v1/house-lords", json={"birth_input": birth, "language": language}
    ).json()
    return page["lords"][9]


def test_v13_changes_v12_only_by_this_reading() -> None:
    assert (RELEASE_V12.release_version, ACTIVE_PRODUCTION_RELEASE.release_version) == (
        "v12",
        "v13",
    )
    rules = ProductionCorpusLoader().load(
        ACTIVE_PRODUCTION_RELEASE.manifest,
        ACTIVE_PRODUCTION_RELEASE.envelopes,
        ACTIVE_PRODUCTION_RELEASE.registry,
        ACTIVE_PRODUCTION_RELEASE.fact_contract,
    )
    assert len(rules) == 26
    pairs = zip(RELEASE_V12.envelopes, ACTIVE_PRODUCTION_RELEASE.envelopes, strict=True)
    changed = [(old, new) for old, new in pairs if old != new]
    ((old, new),) = changed
    assert old.rule == new.rule and new.rule.rule_id == RULE_IN_7
    assert ACTIVE_PRODUCTION_RELEASE.fact_contract == RELEASE_V12.fact_contract
    before, after = RELEASE_V12.registry, ACTIVE_PRODUCTION_RELEASE.registry
    assert set(after.interpretations) - set(before.interpretations) == {INTERPRETATION_IN_7}
    assert set(before.interpretations) < set(after.interpretations)
    assert set(before.passages) < set(after.passages) and set(before.sources) < set(after.sources)


def test_it_is_his_reading_and_never_the_verses() -> None:
    review = INTERPRETATION_IN_7.review
    assert review is not None and review.notes is not None
    assert review.reviewer == "Pandit Shastri" and review.reviewed_at.date().isoformat() == (
        "2026-12-28"
    )
    assert "gives a profession related to business" in review.notes
    assert "has not confirmed it word for word" in review.notes
    assert ai_review_violation(review) is None
    passage = next(
        p for p in ACTIVE_PRODUCTION_RELEASE.registry.passages if p.passage_id == PASSAGE_IN_7
    )
    assert passage.excerpt is None and "not a quotation" in (passage.passage_reference or "")
    record = (REPO / RECORD).read_text("utf-8")
    assert " ".join(STATEMENT_IN_7.split()) in " ".join(record.split())
    assert " ".join(HINDI.split()) in " ".join(record.split())


def test_the_reading_passes_every_guard_in_both_languages() -> None:
    assert english_violation(STATEMENT_IN_7) is None
    assert hindi_violations(HINDI) == []
    assert hindi_violation(HINDI, STATEMENT_IN_7) is None


@pytest.mark.parametrize(
    ("language", "text", "label", "day"),
    [
        ("en", STATEMENT_IN_7, "Reviewed by Pandit Shastri", "28 Dec 2026"),
        ("hi", HINDI, "पंडित शास्त्री द्वारा समीक्षित", "28 दिसंबर 2026"),
    ],
)
def test_it_shows_everywhere_with_the_label_and_the_date(
    client: TestClient, language: str, text: str, label: str, day: str
) -> None:
    answer = _answer(client, IN_7, language)
    assert text in answer["answer"]
    (review,) = [r for r in answer["rule_review_types"] if r["rule_id"] == RULE_IN_7]
    # The answer's own label field is a fixed English literal; the web shows its Hindi.
    assert review["review_type"] == "Reviewed by Pandit Shastri" and review["reviewed_on"] == day
    items = [i for group in answer["texts_say"]["groups"] for i in group["items"]]
    (item,) = [i for i in items if i["reading_id"] == RULE_IN_7]
    assert (item["text"], item["label"], item["reviewed_on"]) == (text, label, day)
    lord = _tenth(client, IN_7, language)
    (reading,) = lord["readings"]
    assert (reading["text"], reading["label"], reading["reviewed_on"]) == (text, label, day)
    # Said once in the answer's own text, and the paused wording nowhere.
    assert answer["answer"].count(text) == 1
    assert STATEMENT_IN_7_PAUSED not in str(answer)
    assert "high-minded" not in str(answer)


@pytest.mark.parametrize("language", ["en", "hi"])
def test_the_horoscope_pdf_has_it_once_with_the_label_and_the_date(
    client: TestClient, monkeypatch: pytest.MonkeyPatch, language: str
) -> None:
    kept: list[HoroscopeDocument] = []

    def keep(document: HoroscopeDocument) -> bytes:
        kept.append(document)
        return b"%PDF-"

    monkeypatch.setattr(horoscope, "render_horoscope", keep)
    for birth in (IN_7, IN_8):
        reply = client.post(
            "/api/v1/horoscope/pdf",
            json={"birth_input": birth, "as_of": "2026-12-28T00:00:00Z", "language": language},
        )
        assert reply.status_code == 200
    with_7, with_8 = (
        [
            block
            for section in document.sections
            for block in section.blocks
            if isinstance(block, ReadingBlock)
        ]
        for document in kept
    )
    (reading,) = [block for block in with_7 if block.reading_id == RULE_IN_7]
    shown = (reading.text, reading.label, reading.reviewed_on)
    assert shown == (
        (STATEMENT_IN_7, "Reviewed by Pandit Shastri", "28 Dec 2026")
        if language == "en"
        else (HINDI, "पंडित शास्त्री द्वारा समीक्षित", "28 दिसंबर 2026")
    )
    assert not {RULE_IN_7, RULE_IN_8} & {block.reading_id for block in with_8}


def test_the_tenth_lord_in_the_eighth_stays_held(client: TestClient) -> None:
    assert frozenset({RULE_IN_8}) == WITHHELD_WORDING_RULE_IDS
    lord = _tenth(client, IN_8)
    assert lord["placement_house"] == 8 and lord["readings"] == []
    answer = _answer(client, IN_8)
    items = [i for group in answer["texts_say"]["groups"] for i in group["items"]]
    assert RULE_IN_8 not in {i["reading_id"] for i in items}
    assert "withheld pending further review" in answer["answer"]
