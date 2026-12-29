"""NEXT-V150: "Download my horoscope (PDF)": its content in both languages, the guards on every
string, no held or DRAFT reading, and no birth detail in any log.  Synthetic births only."""

import io
import logging
import re
from collections import Counter
from typing import Any

import pytest
from fastapi.testclient import TestClient
from pypdf import PdfReader

from astrologer.api import horoscope as api
from astrologer.application import horoscope as content
from astrologer.application.horoscope import english_violation, hindi_violations
from astrologer.application.horoscope_render import can_show, render_horoscope
from astrologer.common.brand import as_approved
from astrologer.common.config import Settings
from astrologer.composition.horoscope_models import (
    ChartsBlock,
    DashaBlock,
    HoroscopeDocument,
    TableBlock,
    YogaBlock,
)
from astrologer.knowledge.fear_sweep import HOLDS
from astrologer.knowledge.gentle_wordings import shown_wordings
from astrologer.localization.texts_pdf import DISCLAIMER_LINES
from astrologer.main import create_app

AS_OF = "2026-12-28T06:00:00Z"
BIRTHS = (
    ("1990-05-15", "10:30:00"),
    ("1970-03-24", "10:00:00"),
    ("1985-11-02", "03:20:00"),
    ("2001-07-09", "18:45:00"),
)
_BREAK = re.compile(r"(?<=[.!?।])\s+(?=[A-Z\"'(\u0900-\u097f])")


@pytest.fixture(scope="module")
def client() -> TestClient:
    return TestClient(create_app(Settings(plain_words_enabled=True, _env_file=None)))


def _body(birth: tuple[str, str] = BIRTHS[0], language: str = "en", **more: Any) -> dict[str, Any]:
    return {
        "birth_input": {
            "birth_date": birth[0],
            "birth_time": birth[1],
            "timezone": "Asia/Kolkata",
            "latitude": 28.6139,
            "longitude": 77.209,
            "place_name": "New Delhi",
            **more,
        },
        "as_of": AS_OF,
        "language": language,
    }


@pytest.fixture(scope="module")
def documents(client: TestClient) -> dict[tuple[str, str], HoroscopeDocument]:
    """Each birth's document in each language, as the endpoint builds it."""
    found: dict[tuple[str, str], HoroscopeDocument] = {}
    original = api.render_horoscope
    kept: list[HoroscopeDocument] = []

    def keep(document: HoroscopeDocument) -> bytes:
        kept.append(document)
        return b"%PDF-"

    api.render_horoscope = keep  # type: ignore[assignment]
    try:
        for birth in BIRTHS:
            for language in ("en", "hi"):
                reply = client.post("/api/v1/horoscope/pdf", json=_body(birth, language))
                assert reply.status_code == 200
                found[birth[0], language] = kept[-1]
    finally:
        api.render_horoscope = original
    return found


def _blocks(document: HoroscopeDocument, kind: type) -> list[Any]:
    return [b for section in document.sections for b in section.blocks if isinstance(b, kind)]


@pytest.mark.parametrize("language", ["en", "hi"])
def test_the_pdf_is_sent_to_the_browser_and_kept_nowhere(client: TestClient, language: str) -> None:
    reply = client.post("/api/v1/horoscope/pdf", json=_body(language=language))
    assert reply.status_code == 200
    assert reply.headers["content-type"] == "application/pdf"
    assert reply.headers["cache-control"] == "no-store"
    name = "astroatul-horoscope-hindi.pdf" if language == "hi" else "astroatul-horoscope.pdf"
    assert reply.headers["content-disposition"] == f'attachment; filename="{name}"'
    reader = PdfReader(io.BytesIO(reply.content))
    text = "\n".join(page.extract_text() for page in reader.pages)
    assert "New Delhi" in text and "15-05-1990" in text and "D24" in text
    if language == "en":
        for heading in (
            "Birth details",
            "Your birth chart (D1)",
            "Divisional charts",
            "Your full Dasha timeline",
            "Yogas in your chart",
            "Current transits",
            "Your house lords",
            "What the texts say for your chart",
            "Please note",
        ):
            assert heading in text, heading
        assert text.count("Calculated by AstroAtul; no AI is used") == len(reader.pages) + 1
    else:
        assert re.search("[\u0900-\u097f]", text)
    assert "New Delhi" not in str(reader.metadata) and "1990" not in str(reader.metadata.title)
    fonts = str([page["/Resources"]["/Font"] for page in reader.pages])
    assert "NotoSansDevanagari" in fonts or b"NotoSansDevanagari" in reply.content


def test_everything_the_brief_names_is_in_it(
    documents: dict[tuple[str, str], HoroscopeDocument],
) -> None:
    for (_, _language), document in documents.items():
        drawings = [chart for block in _blocks(document, ChartsBlock) for chart in block.charts]
        titles = " ".join(chart.title for chart in drawings)
        assert len(drawings) == 7
        assert all(name in titles for name in ("D9", "D10", "D2 ", "D4", "D7", "D24"))
        for chart in drawings:
            assert [house.number for house in chart.houses] == list(range(1, 13))
            assert sum(len(house.planets) for house in chart.houses) == 9
        planets, signs, transits, lords = _blocks(document, TableBlock)
        assert len(planets.rows) == len(signs.rows) == 10 and len(transits.rows) == 9
        assert len(lords.rows) == 12  # NEXT-V160: "Your house lords"
        [dasha] = _blocks(document, DashaBlock)
        assert len(dasha.cards) == 9 and all(len(card.rows) == 9 for card in dasha.cards)
        assert sum(card.current for card in dasha.cards) == 1
        assert sum(row.current for card in dasha.cards for row in card.rows) == 1
        assert document.readings() and all(reading.label for reading in document.readings())


def test_the_facts_are_the_ones_the_app_shows(
    client: TestClient, documents: dict[tuple[str, str], HoroscopeDocument]
) -> None:
    for birth in BIRTHS:
        document = documents[birth[0], "en"]
        body = _body(birth)
        context = client.post(
            "/api/v1/context/snapshot", json={"birth_input": body["birth_input"], "as_of": AS_OF}
        ).json()
        table = {row[0]: row for row in _blocks(document, TableBlock)[0].rows}
        combust = {f["body"]: f["combust"] for f in context["d1_combustion"]["facts"]}
        for planet in context["d1"]["planets"]:
            row = table[planet["body"].title()]
            assert row[1] == planet["sign"].title() and row[3] == str(planet["house_number"])
            assert ("Combust" in row[5]) is combust.get(planet["body"], False)
            assert ("Retrograde" in row[5]) is bool(planet["retrograde_input"])
        yogas = client.post("/api/v1/yogas", json={"birth_input": body["birth_input"]}).json()
        assert [y.met for y in _blocks(document, YogaBlock)] == [y["met"] for y in yogas["yogas"]]


def test_the_readings_are_those_the_answers_list(
    client: TestClient, documents: dict[tuple[str, str], HoroscopeDocument]
) -> None:
    for birth in BIRTHS[:2]:
        shown = {reading.reading_id for reading in documents[birth[0], "en"].readings()}
        listed = set()
        for _, question in content.QUESTIONS:
            data = client.post(
                "/api/v1/analyze", json={**_body(birth), "question": question}
            ).json()
            for answer in data["answers"]:
                for group in answer["texts_say"]["groups"]:
                    listed |= {item["reading_id"] for item in group["items"]}
        # NEXT-V160: and those of the twelve house lords, whichever area they belong to.
        lords = client.post(
            "/api/v1/house-lords", json={"birth_input": _body(birth)["birth_input"]}
        ).json()["lords"]
        listed |= {reading["reading_id"] for lord in lords for reading in lord["readings"]}
        assert shown == listed


def test_guards_run_on_every_string_and_nothing_held_is_in_it(
    documents: dict[tuple[str, str], HoroscopeDocument],
) -> None:
    held = {reading_id for reading_id in HOLDS if reading_id not in shown_wordings()}
    for (_, language), document in documents.items():
        assert document.language == language
        assert not held & {reading.reading_id for reading in document.readings()}
        for text in document.strings():
            assert can_show(text), text
            if language == "en":
                assert english_violation(text) is None, text
            else:
                assert not hindi_violations(text), text


def test_each_reading_and_each_sentence_of_the_readings_once(
    documents: dict[tuple[str, str], HoroscopeDocument],
) -> None:
    for document in documents.values():
        ids = [reading.reading_id for reading in document.readings()]
        assert len(ids) == len(set(ids))
        said = Counter(s for r in document.readings() for s in _BREAK.split(r.text))
        assert max(said.values()) == 1, said.most_common(1)


def test_the_hindi_pdf_is_all_hindi(
    documents: dict[tuple[str, str], HoroscopeDocument],
) -> None:
    allowed = re.compile(r"D\d+|[\d\s°′–().,:-]*")
    for (_, language), document in documents.items():
        if language != "hi":
            continue
        for text in document.strings():
            assert re.search("[\u0900-\u097f]", text) or allowed.fullmatch(text), text


def test_the_disclaimer_is_in_it(documents: dict[tuple[str, str], HoroscopeDocument]) -> None:
    for (_, language), document in documents.items():
        texts = set(document.strings())
        assert set(DISCLAIMER_LINES if language == "en" else DISCLAIMER_LINES.values()) <= {
            as_approved(text) for text in texts
        }


def test_a_reading_that_fails_a_guard_is_left_out(
    client: TestClient, monkeypatch: pytest.MonkeyPatch, caplog: pytest.LogCaptureFixture
) -> None:
    kept: list[HoroscopeDocument] = []
    monkeypatch.setattr(api, "render_horoscope", lambda d: kept.append(d) or b"%PDF-")
    client.post("/api/v1/horoscope/pdf", json=_body())
    target = kept[0].readings()[0]
    real = content.english_violation
    monkeypatch.setattr(
        content, "english_violation", lambda t: "synthetic:x" if t == target.text else real(t)
    )
    with caplog.at_level(logging.ERROR):
        client.post("/api/v1/horoscope/pdf", json=_body())
    assert target.reading_id not in {r.reading_id for r in kept[1].readings()}
    assert "horoscope_reading_dropped" in caplog.text and target.text not in caplog.text


def test_a_fixed_text_that_fails_a_guard_stops_the_pdf(
    client: TestClient, monkeypatch: pytest.MonkeyPatch
) -> None:
    monkeypatch.setattr(content, "TITLE", "You will die soon.")
    monkeypatch.setattr(
        content, "english_violation", lambda t: "synthetic:x" if t == content.TITLE else None
    )
    reply = client.post("/api/v1/horoscope/pdf", json=_body())
    assert reply.status_code == 503 and "die" not in reply.text


def test_a_hindi_text_that_fails_its_guard_gives_the_english_pdf(
    client: TestClient, monkeypatch: pytest.MonkeyPatch
) -> None:
    monkeypatch.setattr(content, "hindi_violations", lambda text: ["hindi_fear:x"])
    reply = client.post("/api/v1/horoscope/pdf", json=_body(language="hi"))
    assert reply.status_code == 200
    assert 'filename="astroatul-horoscope.pdf"' in reply.headers["content-disposition"]


@pytest.mark.parametrize("name", ["Zyxwv Synthetic", "कल्पित नाम", "தமிழ் பெயர்", "Emoji 🪐"])
def test_no_birth_detail_reaches_a_log(
    client: TestClient, caplog: pytest.LogCaptureFixture, name: str
) -> None:
    with caplog.at_level(logging.DEBUG):
        reply = client.post(
            "/api/v1/horoscope/pdf",
            json=_body(display_name=name, place_name="Synthetic-Place-Q"),
        )
    assert reply.status_code == 200
    logged = caplog.text + " ".join(str(record.args) for record in caplog.records)
    for private in ("1990", "10:30", "28.6139", "77.209", "Synthetic-Place-Q", "Kolkata", name):
        assert private not in logged, private
    text = PdfReader(io.BytesIO(reply.content)).pages[0].extract_text()
    assert ("letters this PDF cannot show" in text) is (not can_show(name))


def test_bad_requests_are_refused(client: TestClient) -> None:
    before = {**_body(), "as_of": "1980-01-01T00:00:00Z"}
    assert client.post("/api/v1/horoscope/pdf", json=before).status_code == 422
    assert client.post("/api/v1/horoscope/pdf", json={"as_of": AS_OF}).status_code == 422
    french = {**_body(), "language": "fr"}
    assert client.post("/api/v1/horoscope/pdf", json=french).status_code == 422


def test_no_language_model_is_used_even_when_the_app_has_one(
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    settings = Settings(llm_enabled=True, astro_view_enabled=False, _env_file=None)
    client = TestClient(create_app(settings))

    def refuse(*_: Any, **__: Any) -> None:
        raise AssertionError("a provider was called")

    monkeypatch.setattr("urllib.request.urlopen", refuse)
    monkeypatch.setattr("astrologer.api.analyze._transport", refuse)
    assert client.post("/api/v1/horoscope/pdf", json=_body()).status_code == 200


def test_crowded_houses_stay_inside_their_shape(
    documents: dict[tuple[str, str], HoroscopeDocument],
) -> None:
    from astrologer.application.horoscope_render import _places

    for house in range(1, 13):
        for count in range(10):
            places = _places(house, count)
            assert len(places) == count == len(set(places))
            assert all(0 < x < 400 and 0 < y < 400 for x, y in places)
    assert render_horoscope(documents[BIRTHS[0][0], "hi"]).startswith(b"%PDF-")


def test_lines_break_at_spaces_keep_every_word_and_fit_the_width() -> None:
    from astrologer.application import horoscope_render as render
    from astrologer.composition.horoscope_models import HoroscopeDocument

    text = "The text links धन with the 2nd house, and says so in one long sentence. " * 6
    for language in ("en", "hi"):
        document = HoroscopeDocument(language=language, title="T", made_by="M", sections=())  # type: ignore[arg-type]
        pdf = render._Pdf(document)
        pdf.add_page()
        pdf.ink(10)
        for width in (60.0, 182.0):
            lines = pdf.lines(text, width)
            assert " ".join(lines) == " ".join(text.split())
            assert all(pdf.get_string_width(line) <= width for line in lines)
        # A word longer than a line (a place name, say) is broken, none of it lost.
        long = "Llanfair" * 30
        pieces = pdf.lines(long, 60.0)
        assert "".join(pieces) == long and len(pieces) > 1
        assert all(pdf.get_string_width(piece) <= 60.0 for piece in pieces)
