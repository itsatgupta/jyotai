"""NEXT-V124: Pandit Shastri approved P1 and P6 as written (relayed by the owner, 2026-12-24)."""

import re
from datetime import date
from pathlib import Path
from typing import Any

import pytest
from before_v11 import general_approvals_v4, hindi_v5, hindi_v6
from fastapi.testclient import TestClient
from test_general_approval import AS_OF, BIRTHS, READINGS, YEAR

from astrologer.common.config import Settings
from astrologer.composition.models import GENERAL_APPROVAL_LABEL, REVIEWED_COMMENTARY_LABEL
from astrologer.knowledge import whole_approval
from astrologer.knowledge.career_timing_readings import CAREER_TIMING_READINGS_V1
from astrologer.knowledge.general_approval import (
    ApprovedItem,
    active_general_approvals,
    content_sha256,
)
from astrologer.knowledge.sitting2_pack import build_sections, to_html, to_markdown
from astrologer.main import create_app

ON = date(2026, 12, 24)
CODES = ("P1", "P6")
REPO = Path(__file__).resolve().parents[3]


def _reply(code: str, language: str) -> dict[str, Any]:
    birth_date, birth_time = BIRTHS[code]
    client = TestClient(create_app(Settings(llm_enabled=False, plain_words_enabled=True)))
    response = client.post(
        "/api/v1/consultation",
        json={
            "birth_input": {
                "birth_date": birth_date,
                "birth_time": birth_time,
                "timezone": "UTC",
                "latitude": 0,
                "longitude": 0,
            },
            "as_of": AS_OF,
            "question": YEAR,
            "language": language,
        },
    )
    assert response.status_code == 200, response.text
    reply: dict[str, Any] = response.json()["analysis"]
    return reply


def _changes(before: Any, after: Any, path: str = "") -> list[tuple[str, Any, Any]]:
    if isinstance(before, dict) and isinstance(after, dict):
        keys = sorted(set(before) | set(after))
        return [c for k in keys for c in _changes(before.get(k), after.get(k), f"{path}.{k}")]
    if isinstance(before, list) and isinstance(after, list) and len(before) == len(after):
        pairs = zip(before, after, strict=True)
        return [c for old, new in pairs for c in _changes(old, new, f"{path}[]")]
    return [] if before == after else [(path, before, after)]


# --- the records ---------------------------------------------------------------------------------


def test_p1_and_p6_are_reviewed_with_their_own_date_and_unchanged_wording() -> None:
    register = active_general_approvals()
    assert {item.status for item in register.items} == {"REVIEWER_APPROVED"}
    own = {item.item_id: item for item in register.items if item.review is not None}
    assert set(own) == {READINGS[code].reading_id for code in CODES}
    before = {item.item_id: item for item in general_approvals_v4().items}
    first = {reading.code: reading for reading in CAREER_TIMING_READINGS_V1.readings}
    for code in CODES:
        reading = READINGS[code]
        item = own[reading.reading_id]
        assert item.review is not None and item.review.approved_on == ON
        assert "approved as written" in item.review.channel
        assert register.reviewed_on(reading) == "24 Dec 2026"
        # Approved as written: P1 with the tenth lord, P6 with its word split.
        assert reading == first[code]
        assert item.content_sha256 == content_sha256(reading)
        assert item.content_sha256 == before[item.item_id].content_sha256
    assert (READINGS["P1"].house, READINGS["P6"].joined_with) == (10, 10)
    # The others keep the date of the approval as a whole.
    assert register.reviewed_on(READINGS["P2"]) == "23 Dec 2026"


def test_the_hindi_of_their_plain_words_is_reviewed_as_drafted() -> None:
    before = {record.item_id: record for record in hindi_v5().records}
    changed = [r for r in hindi_v6().records if r != before[r.item_id]]
    assert [record.item_id for record in changed] == ["2.44", "2.47"]
    for record in changed:
        assert record.status == "REVIEWER_APPROVED" and record.approval is not None
        assert record.approval.approved_on == ON and not record.approval.edited
        assert record.hindi == record.draft == before[record.item_id].hindi


def test_only_a_reviewed_item_carries_a_review() -> None:
    item = next(item for item in active_general_approvals().items if item.review is not None)
    with pytest.raises(ValueError, match="only a reviewed item"):
        ApprovedItem.model_validate({**item.model_dump(), "status": "REVIEWER_GENERAL_APPROVAL"})


def test_the_answer_is_recorded_once_and_only_there(capsys: pytest.CaptureFixture[str]) -> None:
    channel = next(i.review.channel for i in active_general_approvals().items if i.review)
    settled = whole_approval.settle_register(
        general_approvals_v4(), approved_on=ON, channel=channel
    )
    assert settled == active_general_approvals()
    hindi = whole_approval.settle_hindi(hindi_v5(), approved_on=ON, channel=channel)
    assert hindi.records == hindi_v6().records  # NEXT-V130 confirmed the readings' Hindi since
    with pytest.raises(SystemExit):
        whole_approval.main(["--settle", "--approved-on", "2026-12-24", "--channel", "again"])
    assert "already recorded" in capsys.readouterr().err


# --- the replies ---------------------------------------------------------------------------------


@pytest.mark.parametrize("code", CODES)
@pytest.mark.parametrize("language", ["en", "hi"])
def test_a_reply_changes_only_in_the_label(
    code: str, language: str, request: pytest.FixtureRequest
) -> None:
    # The wording of release 1.2.4 on both sides (NEXT-V125 changed the evidence's status notes).
    request.getfixturevalue("before_v125")
    after = _reply(code, language)
    request.getfixturevalue("before_v124")
    before = _reply(code, language)
    changes = _changes(before, after)
    paths = {path.rsplit(".", 1)[1] for path, _, _ in changes}
    assert paths == {
        *("badge", "approval", "reviewed_on", "general_approval", "provisional"),
        *("input_sha256", "text"),
    }
    for path, old, new in changes:
        if path.endswith(".badge"):
            assert (old, new) == (GENERAL_APPROVAL_LABEL, REVIEWED_COMMENTARY_LABEL)
        if path.endswith(".reviewed_on"):
            assert (old, new) == (None, "24 Dec 2026" if language == "en" else "24 दिसंबर 2026")
    # The panel's two sentences that name the label; the plain words themselves stay.
    texts = [(old, new) for path, old, new in changes if path.endswith(".text")]
    assert len(texts) == 2
    note, words = sorted(texts, key=lambda pair: "): " in pair[0])
    assert words[0].split("): ", 1)[1] == words[1].split("): ", 1)[1]
    general = "under general approval" if language == "en" else "सामान्य स्वीकृति"
    assert all(general in old and general not in new for old, new in (note, words))
    assert re.search("reviewed by Pandit Shastri|पंडित शास्त्री द्वारा समीक्षित", words[1])


# --- the pack ------------------------------------------------------------------------------------


def test_the_pack_marks_both_questions_answered() -> None:
    sections = build_sections()
    items = {item.heading.split(".", 1)[0]: item for item in sections[0].items}
    for code, item in items.items():
        # NEXT-V130 answered the other five.
        assert item.answered and not item.choices and not item.write_lines
        assert ("approved as written" in item.answered) == (code in CODES)
    assert to_markdown(sections).count("**Answered:** approved as written, 2026-12-24") == 2
    assert to_html(sections).count("<b>Answered:</b> approved as written, 2026-12-24") == 2
    pack = (REPO / "docs/review/sitting-2-pack.md").read_text()
    assert "You answered both on 2026-12-24: approved as written" in pack
