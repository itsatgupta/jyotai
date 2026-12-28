"""NEXT-ASTRO-VIEW-01, Part A: the owner's sign-off of 2026-12-04 (Parts B and C).

Atul, 2026-12-04, "owner-approved, not independently certified": every glossary entry approved
(B1 in its v2 wording; open item 29 closed); the panel texts C1-C13 and C17-C24 approved as
written, C14-C16 changed so the paraphrase line no longer quotes the statement the answer shows
just above.  The handed-back sheet is ``docs/review/plain-words-review.owner-2026-12-04.md``.
"""

import re
from datetime import date
from pathlib import Path
from typing import Any

from fastapi.testclient import TestClient

import astrologer.api.analyze as analyze_api
from astrologer.application.consultation import ConsultationStore
from astrologer.application.plain_words_panel import (
    PROVISIONAL_LEAD,
    RULE_LEAD,
    TIMING_RULE_LEAD,
)
from astrologer.common.config import Settings
from astrologer.knowledge.glossary import Glossary, active_glossary
from astrologer.knowledge.plain_words_paraphrases import (
    OWNER_APPROVED_LABEL,
    active_paraphrase_corpus,
)
from astrologer.knowledge.plain_words_review import (
    PANEL_TEXTS_APPROVED_ON,
    apply_review,
    panel_texts,
    render,
)
from astrologer.main import create_app

REPO = Path(__file__).resolve().parents[3]
OWNER_SHEET = REPO / "docs/review/plain-words-review.owner-2026-12-04.md"
SHEET = REPO / "docs/review/plain-words-review.md"
APPROVED_ON = date(2026, 12, 4)
CHANGED = {
    14: "In plain words, the reviewed rule above means ({label}): {text}",
    15: "In plain words, the reviewed timing rule above means ({label}): {text}",
    16: "In plain words, the provisional item above means ({label}): {text}",
}


def _pending() -> Glossary:
    data = active_glossary().model_dump()
    approvals = {**data["approvals"], "project_owner": "pending", "project_owner_on": None}
    return Glossary.model_validate({**data, "approvals": approvals})


def _part(sheet: str, letter: str) -> dict[int, str]:
    """Each block of Part ``letter`` by its number."""
    blocks = re.split(rf"^### {letter}(\d+)\. ", sheet, flags=re.M)
    return {int(blocks[i]): blocks[i + 1].split("\n## ", 1)[0] for i in range(1, len(blocks), 2)}


def test_the_owner_sheet_approves_every_glossary_entry_and_the_panel_texts() -> None:
    sheet = OWNER_SHEET.read_text()
    assert "Handed back by the owner (Atul), 2026-12-04" in sheet
    entries = _part(sheet.split("## Part B.", 1)[1].split("## Part C.", 1)[0], "B")
    assert len(entries) == 23
    for number, block in entries.items():
        assert "- [x] Approve\n- [ ] Change requested" in block, number
    texts = _part(sheet.split("## Part C.", 1)[1], "C")
    assert len(texts) == 24
    for number, block in texts.items():
        if number in CHANGED:
            assert "- [ ] Approve\n- [x] Change requested" in block, number
            wanted = CHANGED[number].replace("{label}", OWNER_APPROVED_LABEL)
            assert f"Change: {wanted} (do not quote the statement" in block, number
        else:
            assert "- [x] Approve\n- [ ] Change requested" in block, number


def test_apply_records_the_glossary_owner_approval_and_changes_no_paraphrase() -> None:
    corpus = active_paraphrase_corpus()
    updated, glossary, outcome = apply_review(
        OWNER_SHEET.read_text(), corpus, _pending(), APPROVED_ON
    )
    assert outcome.glossary_approved and outcome.glossary_open == ()
    assert outcome.approved == outcome.edited == outcome.rejected == outcome.refused == ()
    assert updated == corpus  # Part A was already complete (corpus v3)
    assert glossary == active_glossary()
    assert glossary.approvals.project_owner == "approved"
    assert glossary.approvals.project_owner_on == APPROVED_ON
    assert (glossary.status, glossary.approvals.reviewer) == ("PROVISIONAL", "pending")
    # Both copies of the glossary are identical.
    docs = (REPO / "docs/glossary/jyotish-glossary.v2.json").read_bytes()
    packaged = (
        REPO / "apps/api/src/astrologer/knowledge/data/jyotish-glossary.v2.json"
    ).read_bytes()
    assert docs == packaged


def test_the_panel_lines_are_the_owners_changed_wording() -> None:
    assert RULE_LEAD == CHANGED[14]
    assert TIMING_RULE_LEAD == CHANGED[15]
    assert PROVISIONAL_LEAD == CHANGED[16]
    texts = panel_texts()
    for number, lead in CHANGED.items():
        assert texts[number - 1][1] == lead.replace("{label}", OWNER_APPROVED_LABEL)
    for _title, text in texts:
        assert "{statement}" not in text
    assert PANEL_TEXTS_APPROVED_ON == APPROVED_ON


def test_the_rendered_sheet_is_current_and_records_parts_b_and_c() -> None:
    sheet = SHEET.read_text()
    assert sheet == render(active_paraphrase_corpus(), active_glossary())
    # NEXT-MATCHING-01 (owner sign-off, 2026-12-12): C25 and C26 and the seven timing readings'
    # plain words (A41-A47) approved as written, so nothing is left to tick.
    part_c = sheet[sheet.index("## Part C.") : sheet.index("## Part D.")]
    assert part_c.count("- [ ]") == 0
    # Part D (NEXT-MATCHING-01): the texts of "Match two charts". NEXT-YOGAS-01 (owner sign-off,
    # 2026-12-14): D1-D31 approved as written.  NEXT-TRANSITS-01 (owner sign-off, 2026-12-20):
    # D32-D34 and E1-E57 approved.  NEXT-VARGAS-01 (owner sign-off, 2026-12-20): E58-E60
    # (Gajakesari's second condition) and the 40 Part F texts approved.  NEXT-V126 (2026-12-25): the
    # seven lines NEXT-V125 worded anew.
    part_d = sheet[sheet.index("## Part D.") : sheet.index("## Part E.")]
    part_e = sheet[sheet.index("## Part E.") : sheet.index("## Part F.")]
    part_f = sheet[sheet.index("## Part F.") : sheet.index("## Part G.")]
    part_g = sheet[sheet.index("## Part G.") :]
    assert sheet[: sheet.index("## Part D.")].count("- [ ]") == 0
    assert part_d.count("### D") == 34
    assert part_d.count("Owner-approved (2026-12-14).") == 30
    assert part_d.count("Owner-approved (2026-12-20).") == 3
    assert part_d.count("Owner-approved (2026-12-25).") == 1  # what a koota means
    assert part_d.index("### D32.") > part_d.rindex("Owner-approved (2026-12-14).")
    assert part_e.count("### E") == 60
    assert part_e.count("Owner-approved (2026-12-20).") == 59
    assert part_e.count("Owner-approved (2026-12-25).") == 1  # NEXT-V130: no verse located
    assert part_e.count("- [ ] Approve\n") == 0
    assert part_f.count("### F") == part_f.count("Owner-approved (2026-12-20).") + 1 == 40
    assert part_f.count("Owner-approved (2026-12-25).") == 1  # where a planet is
    # NEXT-HINDI-01 step 0 (owner sign-off, 2026-12-20): all 42 Part G texts approved as written.
    assert part_g.count("### G") == part_g.count("Owner-approved (2026-12-20).") + 5 == 42
    assert part_g.count("Owner-approved (2026-12-25).") == 5  # the framing, in four examples too
    # NEXT-V160 step 0 (owner sign-off, 2026-12-28): the 58 texts of Part I as written.
    part_i = sheet[sheet.index("## Part I. ") :]
    assert part_i.count("### I") == part_i.count("Owner-approved (2026-12-28).") == 58
    assert "- [ ]" not in sheet
    assert "project owner approved (2026-12-04)" in sheet
    assert "**Part B** is complete" in sheet and "**Part C** is complete" in sheet
    assert sheet.count("Owner-approved (2026-12-04).") == 24
    assert part_c.count("Owner-approved (2026-12-12).") == 2
    assert part_c.index("Owner-approved (2026-12-12).") > part_c.index("### C25.")


def _consultation(question: str, provisional: bool = False) -> dict[str, Any]:
    analyze_api.consultation_store = ConsultationStore()
    client = TestClient(
        create_app(Settings(_env_file=None, llm_enabled=False, plain_words_enabled=True))  # type: ignore[call-arg]
    )
    body = {
        "birth_input": {
            "birth_date": "1960-04-01",
            "birth_time": "12:00:00",
            "timezone": "UTC",
            "latitude": 0,
            "longitude": 0,
        },
        "question": question,
        "as_of": "2026-12-04T00:00:00+00:00",
        "include_provisional": provisional,
    }
    response = client.post("/api/v1/consultation", json=body)
    assert response.status_code == 200
    (answer,) = response.json()["analysis"]["answers"]
    assert isinstance(answer, dict)
    return answer


def test_the_panel_no_longer_quotes_the_statement_and_marks_the_glossary_approved() -> None:
    answer = _consultation("What does my chart say about wealth?")
    panel = answer["plain_words"]
    assert panel["template_version"] == "plain-words-template-v6"
    assert panel["glossary_owner_approved"] is True
    (rule,) = [p for p in panel["paragraphs"] if p["topic"] == "rule"]
    statement = answer["evidence"][0]["reviewed_statement"]
    assert rule["text"].startswith(
        f"In plain words, the reviewed rule above means ({OWNER_APPROVED_LABEL}): "
    )
    assert statement not in rule["text"] and '"' not in rule["text"]
