"""The tester guide says what the app shows (NEXT-V170). Synthetic birth only."""

import re
from pathlib import Path

from fastapi.testclient import TestClient

from astrologer.knowledge.hindi_expert_texts import approved_hindi
from astrologer.knowledge.hindi_review import web_texts
from astrologer.knowledge.tenth_lord_in_7_pack_v1 import STATEMENT_IN_7
from astrologer.knowledge.tester_guide import GUIDE_RELATIVE_PATH, guide_html
from astrologer.main import create_app

GUIDE = (Path(__file__).resolve().parents[3] / GUIDE_RELATIVE_PATH).read_text(encoding="utf-8")
HINDI, ENGLISH = GUIDE.split("# AstroAtul: tester guide\n")
# Bold words of the guide that are not a control or heading of the app.
NOT_LABELS = {"https://jyotai.vercel.app", "English", "हिंदी"}


def _labels(part: str) -> set[str]:
    """The bold words of the steps (the checklist's own bold words are not the app's)."""
    steps = part.split("\n---\n")[0]
    return set(re.findall(r"\*\*([^*]+)\*\*", steps)) - NOT_LABELS


def test_every_label_in_the_guide_is_the_apps() -> None:
    web = dict(web_texts())
    english = {label for label in _labels(ENGLISH) if "1988" not in label}
    hindi = {label for label in _labels(HINDI) if "1988" not in label}
    assert len(english) >= 14 and english <= set(web), english - set(web)
    assert len(hindi) >= 14 and hindi <= set(web.values()), hindi - set(web.values())


def test_the_reading_to_confirm_is_the_one_shown_and_its_wording_is_called_ai() -> None:
    assert f"> {STATEMENT_IN_7}\n" in ENGLISH
    assert f"> {approved_hindi()[STATEMENT_IN_7].hindi}\n" in HINDI
    assert "the words were written by AI" in ENGLISH and "शब्द AI ने लिखे हैं" in HINDI


def test_the_guides_birth_shows_that_reading() -> None:
    birth = {
        "birth_date": "1988-06-10",
        "birth_time": "16:45:00",
        "timezone": "Asia/Kolkata",
        "latitude": 28.6139,
        "longitude": 77.209,
    }
    with TestClient(create_app()) as client:
        reply = client.post("/api/v1/house-lords", json={"birth_input": birth})
    assert reply.status_code == 200
    tenth = next(lord for lord in reply.json()["lords"] if lord["house"] == 10)
    assert tenth["placement_house"] == 7
    assert STATEMENT_IN_7 in [reading["text"] for reading in tenth["readings"]]


def test_the_print_is_large_and_each_checklist_has_its_own_page() -> None:
    page = guide_html(GUIDE)
    assert "font-size:14pt" in page
    assert page.count("<hr>") == 3 and "hr{break-after:page" in page


def test_it_holds_no_contact_of_the_owner() -> None:
    assert "@" not in GUIDE and not re.search(r"\+?\d[\d\s-]{9,}", GUIDE)
