"""NEXT-V180 (owner decision, 2026-12-29): the app is AstroAtul; only the name changes in a text."""

import copy
import json
import re
from collections.abc import Iterator
from pathlib import Path
from typing import Any

import pytest
from fastapi.testclient import TestClient

from astrologer.common import brand
from astrologer.common.brand import (
    APP_NAME,
    APP_NAME_HINDI,
    FORMER_NAME,
    READERS_WORDS,
    as_approved,
    shown,
    shown_response,
)
from astrologer.common.config import Settings
from astrologer.composition.children_guard import child_wording_violation
from astrologer.composition.fear_guard import fear_sweep_violation
from astrologer.composition.hindi_guard import hindi_guard_violations
from astrologer.knowledge import brand_record
from astrologer.main import create_app

REPO = Path(__file__).resolve().parents[3]
BIRTH = {
    "birth_date": "1990-05-15",
    "birth_time": "10:30:00",
    "timezone": "Asia/Kolkata",
    "latitude": 28.6139,
    "longitude": 77.209,
}
PARTNER = {**BIRTH, "birth_date": "1992-08-21"}
AS_OF = "2026-12-29T00:00:00Z"
ASKED = {"birth_input": BIRTH, "as_of": AS_OF}
CALLS: tuple[tuple[str, dict[str, Any]], ...] = (
    *(
        ("analyze", {**ASKED, "question": question})
        for question in (
            "What does my chart say about marriage?",
            "What does my chart say about wealth?",
            "What does my chart say about education?",
            "Will I have a son?",
            "Will I get cancer?",
            "Am I Manglik?",
            "How much money will I earn?",
        )
    ),
    ("house-lords", {"birth_input": BIRTH}),
    ("yogas", {"birth_input": BIRTH}),
    ("transits", {"birth_input": BIRTH, "date": "2026-12-29"}),
    ("vargas", {"birth_input": BIRTH}),
    ("matching", {"first": BIRTH, "second": PARTNER, "first_side": "bride"}),
)


@pytest.fixture(scope="module")
def client() -> TestClient:
    return TestClient(create_app(Settings(llm_enabled=False, plain_words_enabled=True)))


def _strings(value: Any, key: str = "") -> Iterator[tuple[str, str]]:
    if isinstance(value, str):
        yield key, value
    elif isinstance(value, dict):
        for name, item in value.items():
            yield from _strings(item, name)
    elif isinstance(value, list):
        for item in value:
            yield from _strings(item, key)


@pytest.mark.parametrize("language", ["en", "hi"])
@pytest.mark.parametrize(
    ("path", "body"), CALLS, ids=[f"{p}-{i}" for i, (p, _) in enumerate(CALLS)]
)
def test_a_reply_differs_from_the_recorded_one_by_the_name_only(
    client: TestClient,
    monkeypatch: pytest.MonkeyPatch,
    path: str,
    body: dict[str, Any],
    language: str,
) -> None:
    body = {**body, "language": language}
    now = client.post(f"/api/v1/{path}", json=body)
    assert now.status_code == 200, now.text[:300]
    monkeypatch.setattr(brand, "shown", lambda text, *, hindi=None: text)
    then = client.post(f"/api/v1/{path}", json=body)
    assert FORMER_NAME not in now.text
    assert int(now.headers["content-length"]) == len(now.content)
    renamed = [
        (new, old)
        for (_, new), (_, old) in zip(_strings(now.json()), _strings(then.json()), strict=True)
        if new != old
    ]
    for new, old in renamed:
        assert as_approved(new) == old
        # A Hindi sentence has the Hindi name, an English one the Latin.
        assert (APP_NAME_HINDI in new) == (language == "hi" and brand.is_hindi(old))
    if FORMER_NAME in then.text:
        assert renamed


def test_the_replies_checked_do_hold_the_name(client: TestClient) -> None:
    for language, name in (("en", APP_NAME), ("hi", APP_NAME_HINDI)):
        named = [
            path
            for path, body in CALLS
            if name in client.post(f"/api/v1/{path}", json={**body, "language": language}).text
        ]
        assert {"analyze", "matching", "vargas"} <= set(named), language


def test_an_error_has_the_new_name_too() -> None:
    from fastapi import HTTPException

    app = create_app(Settings(llm_enabled=False))

    @app.get("/named")
    def named() -> None:
        raise HTTPException(status_code=503, detail="JyotAI is resting.")

    reply = TestClient(app).get("/named")
    assert (reply.status_code, reply.json()) == (503, {"detail": "AstroAtul is resting."})


def test_the_readers_own_words_are_never_changed() -> None:
    payload = {name: "What does JyotAI say?" for name in READERS_WORDS}
    payload["answer"] = "JyotAI says this."
    before = copy.deepcopy(payload)
    after = shown_response(payload)
    assert after.pop("answer") == "AstroAtul says this."
    before.pop("answer")
    assert after == before


def test_an_english_sentence_that_quotes_devanagari_keeps_the_latin_name() -> None:
    text = "JyotAI shows children (पुत्र)."
    assert shown(text, hindi=False) == "AstroAtul shows children (पुत्र)."
    assert shown("JyotAI कोई सलाह नहीं देता।", hindi=True) == "एस्ट्रोअतुल कोई सलाह नहीं देता।"


def test_the_names_trip_no_guard() -> None:
    for name in (APP_NAME, "astroatul.com"):
        assert fear_sweep_violation(name) is None and child_wording_violation(name) is None
    assert hindi_guard_violations(APP_NAME_HINDI) == []


def test_every_approved_text_changes_by_the_name_only_and_the_record_lists_it() -> None:
    texts = brand_record.renamed_texts()
    assert len(texts) > 100
    for item in texts:
        assert as_approved(item.shown) == item.approved
        assert item.approved != item.shown and FORMER_NAME not in item.shown
        words = re.split(r"\bJyotAI\b", item.approved)
        assert all(part in item.shown for part in words)
    sheet = (REPO / "docs/review/brand-rename.md").read_text()
    assert sheet == brand_record.render()


def test_the_web_names_the_app_by_its_new_name_only() -> None:
    web = REPO / "apps/web"
    files = [web / "index.html", web / "preview.html", *(web / "src").rglob("*.ts*")]
    for path in files:
        text = path.read_text().replace("X-JyotAI-Preview", "")
        assert not re.search("Jyot(ish)?AI", text), path
    assert json.loads((web / "package.json").read_text())["name"] == "jyotai-web"
