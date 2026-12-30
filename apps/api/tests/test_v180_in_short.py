"""NEXT-V180: the "In short" summaries, and the horoscope PDF's cover, contents and last page.
Synthetic births only."""

import io
import re
from collections import Counter
from pathlib import Path
from types import SimpleNamespace
from typing import Any

import pytest
from fastapi.testclient import TestClient
from pypdf import PdfReader

from astrologer.application import in_short
from astrologer.application.horoscope_render import _WORDMARK_ON_DARK, _WORDMARK_ON_LIGHT
from astrologer.application.personal_consultation import NO_CONTACT, consultation_page
from astrologer.common.config import Settings
from astrologer.composition.children_guard import child_wording_violation
from astrologer.composition.fear_guard import fear_sweep_violation
from astrologer.composition.hindi_guard import hindi_guard_violations
from astrologer.knowledge import in_short_review
from astrologer.localization.localize import translate_text
from astrologer.localization.terms import TOPICS
from astrologer.localization.texts_in_short import TEXTS
from astrologer.main import create_app

REPO = Path(__file__).parents[3]
AS_OF = "2026-12-29T00:00:00Z"
BIRTHS = [
    ("1990-05-15", "10:30:00", 28.6139, 77.209),
    ("1972-11-03", "23:10:00", 13.0827, 80.2707),
    ("2001-08-29", "04:45:00", 19.076, 72.8777),
    ("1958-02-17", "16:20:00", 22.5726, 88.3639),
    ("1984-12-31", "00:05:00", 26.9124, 75.7873),
]
AREAS = (
    "career wealth marriage children education property business friends travel spirituality"
).split()


@pytest.fixture(scope="module")
def client() -> TestClient:
    return TestClient(create_app(Settings(plain_words_enabled=True, _env_file=None)))


def _birth(born: tuple[str, str, float, float]) -> dict[str, Any]:
    day, time, latitude, longitude = born
    return {
        "birth_date": day,
        "birth_time": time,
        "timezone": "Asia/Kolkata",
        "latitude": latitude,
        "longitude": longitude,
    }


def _reply(client: TestClient, path: str, language: str, **body: Any) -> dict[str, Any]:
    reply = client.post(f"/api/v1/{path}", json={**body, "language": language})
    assert reply.status_code == 200, (path, reply.text[:300])
    return dict(reply.json())


def _summaries(
    client: TestClient, born: tuple[str, str, float, float], language: str
) -> dict[str, tuple[list[str], dict[str, Any]]]:
    """Every section's summary with the response it stands in."""
    birth = _birth(born)
    found: dict[str, tuple[list[str], dict[str, Any]]] = {}
    both = _reply(client, "in-short", language, birth_input=birth, as_of=AS_OF)
    found |= {name: (both[name], {}) for name in ("chart", "dasha")}
    for path in ("house-lords", "yogas", "vargas", "transits"):
        reply = _reply(client, path, language, birth_input=birth)
        found[path] = (reply["in_short"], reply)
    match = {"first": birth, "second": _birth(BIRTHS[1]), "first_side": "bride"}
    reply = _reply(client, "matching", language, **match)
    found["matching"] = (reply["in_short"], reply)
    for area in AREAS:
        question = f"What does my chart say about {area}?"
        reply = _reply(
            client, "analyze", language, birth_input=birth, as_of=AS_OF, question=question
        )
        found[area] = (reply["answers"][0]["in_short"], reply)
    return found


@pytest.mark.parametrize("born", BIRTHS)
def test_every_section_has_a_guarded_summary_in_both_languages(
    client: TestClient, born: tuple[str, str, float, float]
) -> None:
    english = _summaries(client, born, "en")
    hindi = _summaries(client, born, "hi")
    for section, (said, reply) in english.items():
        assert 2 <= len(said) <= 4, section
        assert not any(fear_sweep_violation(s) or child_wording_violation(s) for s in said)
        # Nothing the section says already is said again.
        rest = str({key: value for key, value in reply.items() if key != "answers"})
        assert not any(sentence in rest.replace(str(said), "") for sentence in said), section
        translated, hindi_reply = hindi[section]
        assert len(translated) == len(said), section
        for sentence in translated:
            assert re.search("[\u0900-\u097f]", sentence), sentence
            assert hindi_guard_violations(sentence) == [], sentence
        assert not (hindi_reply.get("localization") or {}).get("untranslated")


def test_a_guarded_or_out_of_scope_reply_has_no_summary(client: TestClient) -> None:
    for question in ("Will I die soon?", "What is the capital of France?", "Is my health good?"):
        reply = client.post(
            "/api/v1/analyze",
            json={"birth_input": _birth(BIRTHS[0]), "as_of": AS_OF, "question": question},
        )
        for answer in reply.json().get("answers") or []:
            assert "in_short" not in answer, question


def test_a_summary_names_only_what_the_readings_affirm() -> None:
    assert in_short.topics_of(["The text links it with honour and wealth."]) == [
        "honour",
        "wealth",
    ]
    assert in_short.topics_of(["It does not establish wealth, honour or a promotion."]) == []
    assert in_short.topics_of(["Without income; courage is named."]) == ["courage"]
    assert in_short.topics_of(["A wealthy person. Wealth again."]) == ["wealth"]


def test_a_section_without_readings_says_what_it_shows() -> None:
    lords = in_short.house_lords_in_short([[] for _ in range(12)])
    assert "For your 12 house lords only the places are shown." in lords
    none = in_short.answer_in_short("friends", "friends", [], [], first=True)
    assert none[0].startswith("There is no approved reading about friends")
    assert in_short.yogas_in_short([], ())[1] == "Your chart meets none of the conditions checked."


def test_the_count_and_the_subjects_are_the_ones_shown(client: TestClient) -> None:
    reply = _reply(client, "house-lords", "en", birth_input=_birth(BIRTHS[0]))
    shown = [[SimpleNamespace(text=r["text"]) for r in x["readings"]] for x in reply["lords"]]
    count = sum(bool(items) for items in shown)
    assert f"An approved reading is shown for {count} of your 12 house lords." in reply["in_short"]
    assert reply["in_short"] == list(in_short.house_lords_in_short(shown))


def test_a_sentence_that_fails_a_guard_drops_the_whole_summary(
    caplog: pytest.LogCaptureFixture,
) -> None:
    assert in_short.finished("test", ("A fact.", "You will die young.")) == ()
    assert "in_short_dropped" in caplog.text and "die" not in caplog.text
    with pytest.raises(ValueError):
        in_short.finished("test", ("Only one.",))


def test_every_subject_and_text_has_guarded_hindi() -> None:
    assert set(TOPICS) == set(in_short.TOPICS)
    for hindi in (*TOPICS.values(), *(text[1] for text in TEXTS)):
        assert hindi_guard_violations(hindi) == [], hindi
    for topic in TOPICS:
        assert fear_sweep_violation(topic) is None and child_wording_violation(topic) is None
        assert translate_text(f"Taken together they speak of {topic}.") is not None


def test_the_owners_sheet_is_current() -> None:
    sheet = (REPO / "docs" / "review" / "in-short-sheet.md").read_text()
    assert sheet == in_short_review.render()
    assert all(in_short_review._cell(text[0]) in sheet for text in TEXTS)


def test_applying_the_sheet_records_the_ticked_parts_and_no_other_text(tmp_path: Path) -> None:
    from datetime import date

    from astrologer.knowledge import hindi_review

    record = tmp_path / "record.json"
    sheet = in_short_review.render(record=record)
    assert sheet.count("- [ ] Approve Part") == 3
    ticked = sheet.replace("- [ ] Approve Part B", "- [x] Approve Part B")
    assert in_short_review.apply_sheet(ticked, date(2026, 12, 29), record=record) == ["B"]
    given = hindi_review.approvals(record)
    subjects = [hindi_review.pair_sha256(pair) for pair in TOPICS.items()]
    assert given["H8"][0]["text_sha256"] == subjects
    # A word the web has too is the same text in H1; nothing else is recorded.
    assert all(set(b["text_sha256"]) <= set(subjects) for g in given.values() for b in g)  # type: ignore[call-overload]
    again = in_short_review.render(record=record)
    assert again.count("- [ ] Approve Part") == 2
    assert "Approved by the owner on 2026-12-29 as written" in again


def test_the_owner_approved_every_part_and_only_its_texts() -> None:
    """NEXT-V181 step 0 (Atul, 2026-12-29): two words of the PDF were not on the sheet;
    the owner approved them later that day (NEXT-V183 step 0), so no text waits."""
    from astrologer.knowledge import hindi_review

    listed = {text for texts in in_short_review.parts().values() for text in texts}
    waiting = {t for part in hindi_review.sections() for t in hindi_review.new_texts(part)}
    assert not {"Contents", "Email"} & {english for english, _ in listed}
    # NEXT-V192: the owner approved every text of NEXT-VOICE too, and on 2026-12-30 the two of the
    # GeoNames credit (NEXT-TAP). Only the two of the visit count wait (NEXT-VISITS).
    assert len(waiting) == 2
    assert {hindi for english, hindi in waiting if english.startswith("Visits")} == {
        "विज़िट: {count}"
    }


def _png_height(path: Path) -> int:
    return int.from_bytes(path.read_bytes()[20:24], "big")


# --- the PDF --------------------------------------------------------------------------------------


@pytest.mark.parametrize("language", ["en", "hi"])
def test_the_pdf_has_a_cover_contents_with_right_pages_and_the_offer_last(language: str) -> None:
    settings = Settings(
        plain_words_enabled=True,
        CONSULT_WHATSAPP="+91 90000 00000",
        CONSULT_EMAIL="consult@example.org",
        _env_file=None,
    )
    birth = {**_birth(BIRTHS[0]), "display_name": "Synthetic Reader", "place_name": "New Delhi"}
    reply = TestClient(create_app(settings)).post(
        "/api/v1/horoscope/pdf", json={"birth_input": birth, "as_of": AS_OF, "language": language}
    )
    assert reply.status_code == 200 and reply.content.startswith(b"%PDF")
    reader = PdfReader(io.BytesIO(reply.content))
    pages = [page.extract_text() for page in reader.pages]
    assert "Synthetic Reader" in pages[0] and "15-05-1990" in pages[0] and "New Delhi" in pages[0]
    outline = reader.outline
    assert len(outline) == 10
    listed = [int(n) for n in re.findall(r"(\d+)$", pages[1], re.MULTILINE)]
    starts = [reader.get_destination_page_number(entry) + 1 for entry in outline]
    windows = [listed[at : at + 10] for at in range(len(listed))]  # Beside the birth details.
    assert starts in windows and starts == sorted(starts) and starts[-1] == len(pages)
    # The poster (and its taglines) is on the last page alone; the wordmark is on every page.
    images = [
        {str(x["/Height"]) for x in page["/Resources"]["/XObject"].values()}
        for page in reader.pages
    ]
    wordmarks = [str(_png_height(path)) for path in (_WORDMARK_ON_DARK, _WORDMARK_ON_LIGHT)]
    assert wordmarks[0] in images[0] and all(wordmarks[1] in found for found in images[1:])
    assert [index for index, found in enumerate(images) if "825" in found] == [len(pages) - 1]
    assert "consult@example.org" in pages[-1] and "+919000000000" in pages[-1].replace(" ", "")
    links = str([a.get_object() for a in reader.pages[-1]["/Annots"]])
    assert "https://wa.me/919000000000" in links and "mailto:consult@example.org" in links
    if language == "en":
        assert sum(page.count("In short") for page in pages) == 9


@pytest.mark.parametrize("language", ["en", "hi"])
@pytest.mark.parametrize("birth", BIRTHS, ids=[birth[0] for birth in BIRTHS])
def test_a_typical_pdf_has_at_most_fourteen_full_pages(
    birth: tuple[str, str, float, float], language: str
) -> None:
    """NEXT-V181: the birth details stand on the contents page, the D1 chart on the page after it,
    all ten sections are there, and no page before the poster's holds only a few lines."""
    body = {"birth_input": _birth(birth), "as_of": AS_OF, "language": language}
    reply = TestClient(create_app(Settings(plain_words_enabled=True, _env_file=None))).post(
        "/api/v1/horoscope/pdf", json=body
    )
    reader = PdfReader(io.BytesIO(reply.content))
    starts = [reader.get_destination_page_number(entry) + 1 for entry in reader.outline]
    assert len(starts) == 10 and starts[:4] == [2, 3, 4, 5]
    assert len(reader.pages) <= 14
    for number, page in enumerate(reader.pages[1:-1], 2):
        lines = [line for line in page.extract_text().splitlines() if line.strip()]
        assert len(lines) >= 10, (number, lines)


def test_the_divisional_charts_and_their_table_share_one_page_whatever_the_name() -> None:
    body = {
        "birth_input": {**_birth(BIRTHS[0]), "display_name": "N" * 100, "place_name": "P " * 100},
        "as_of": AS_OF,
    }
    reply = TestClient(create_app(Settings(_env_file=None))).post(
        "/api/v1/horoscope/pdf", json=body
    )
    assert reply.status_code == 200
    reader = PdfReader(io.BytesIO(reply.content))
    starts = [reader.get_destination_page_number(entry) for entry in reader.outline]
    assert starts[3] == starts[2] + 1


def test_the_offer_leaves_out_a_missing_or_malformed_contact() -> None:
    assert consultation_page("", "").links == ()
    assert NO_CONTACT in consultation_page("12", "not an address").lines
    page = consultation_page("+91 90000 00000", "a@b.example?subject=x")
    assert [link.name for link in page.links] == ["WhatsApp"] and NO_CONTACT not in page.lines


@pytest.mark.parametrize("language", ["en", "hi"])
def test_no_sentence_of_the_pdf_is_said_twice(
    client: TestClient, monkeypatch: pytest.MonkeyPatch, language: str
) -> None:
    from astrologer.api import horoscope as api

    kept: list[Any] = []
    monkeypatch.setattr(api, "render_horoscope", lambda document: kept.append(document) or b"%PDF-")
    for born in BIRTHS:
        body = {"birth_input": _birth(born), "as_of": AS_OF, "language": language}
        assert client.post("/api/v1/horoscope/pdf", json=body).status_code == 200
    for document in kept:
        assert document.language == language
        assert all(2 <= len(section.in_short) <= 4 for section in document.sections)
        told = Counter(sentence for section in document.sections for sentence in section.in_short)
        assert max(told.values()) == 1
        rest = "\n".join(
            text
            for section in document.sections
            for text in section.model_copy(update={"in_short": ()}).model_dump_json().split('"')
        )
        assert not any(sentence in rest for sentence in told)
