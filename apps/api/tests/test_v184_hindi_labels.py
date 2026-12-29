"""NEXT-V184: no English line is left in a Hindi match, yogas or transits reply.

Kept as they are: names (OnlineJyotish, Maitreya's own spelling in Hindi, BPHS), ids, web
addresses, the time zone's name and quoted verses."""

import json
import re
from typing import Any

import pytest
from fastapi.testclient import TestClient

from astrologer.astrology.ashtakoot import TABLE_SOURCES
from astrologer.common.config import Settings
from astrologer.composition.hindi_guard import hindi_guard_violations
from astrologer.localization import localize as L
from astrologer.localization.terms import KOOTA_GROUPS, KOOTAS
from astrologer.main import create_app

PLACE = {"timezone": "Asia/Kolkata", "location_name": "Test Location"}


def _birth(date: str, time: str, latitude: float, longitude: float) -> dict[str, Any]:
    return {
        **PLACE,
        "birth_date": date,
        "birth_time": time,
        "latitude": latitude,
        "longitude": longitude,
    }


BIRTHS = [
    _birth("1960-04-01", "12:00:00", 25.0, 80.0),
    _birth("1970-03-24", "10:00:00", 19.0, 73.0),
    _birth("1984-11-09", "03:20:00", 13.0, 80.3),
    _birth("1991-07-15", "22:45:00", 28.6, 77.2),
]


@pytest.fixture(scope="module")
def client() -> TestClient:
    return TestClient(create_app(Settings(llm_enabled=False, plain_words_enabled=True)))


def _match(client: TestClient, first: int, second: int, language: str = "hi") -> dict[str, Any]:
    reply = client.post(
        "/api/v1/matching",
        json={
            "first": BIRTHS[first],
            "second": BIRTHS[second],
            "first_side": "bride",
            "language": language,
        },
    )
    assert reply.status_code == 200, reply.text[:200]
    body: dict[str, Any] = reply.json()
    return body


def _lines(value: Any, key: str = "") -> list[tuple[str, str]]:
    if isinstance(value, dict):
        return [line for name, item in value.items() for line in _lines(item, name)]
    if isinstance(value, list):
        return [line for item in value for line in _lines(item, key)]
    return [(key, value)] if isinstance(value, str) else []


@pytest.mark.parametrize(("first", "second"), [(0, 1), (2, 3), (1, 2)])
def test_a_hindi_match_names_groups_and_totals_in_hindi(
    client: TestClient, first: int, second: int
) -> None:
    lines = _lines(_match(client, first, second))
    total = next(text for key, text in lines if key == "total_line")
    assert re.fullmatch(r"कुल: 36 में से [\d.]+ अंक।", total), total
    words = re.compile(rf"\b(?:{'|'.join((*KOOTA_GROUPS, *KOOTAS))})\b")
    for key, text in lines:
        if key == "cites":
            assert not re.search(r"[A-Za-z]{2}", text), text
            assert hindi_guard_violations(text) == []
        if re.search(r"[ऀ-ॿ]", text) and key not in {"quote", "url"}:
            assert not words.search(text), (key, text)


def test_every_citation_of_a_match_table_has_hindi() -> None:
    cited = [
        source.cites for source in TABLE_SOURCES.values() if re.search("[A-Za-z]", source.cites)
    ]
    assert len(cited) > 10
    for line in cited:
        assert L.translate_text(line) is not None, line


def test_the_yogas_name_their_verses_and_conditions_in_hindi(client: TestClient) -> None:
    for birth in BIRTHS:
        reply = client.post("/api/v1/yogas", json={"birth_input": birth, "language": "hi"})
        assert reply.status_code == 200
        body = reply.json()
        for source in body["sources"]:
            assert not re.search(r"\b(?:verses?|slokas?|printed|Ch\.|Chapter)", source["locator"])
        assert not re.search(
            r"\b(?:Hamsa|Malavya|Ruchaka|Bhadra|Sasa) योग", json.dumps(body, ensure_ascii=False)
        )


def test_every_yoga_verse_place_has_hindi() -> None:
    from astrologer.knowledge import yoga_interpretation

    source = open(yoga_interpretation.__file__).read()
    assert source.count("locator=") > 10
    for text in (
        "Ch. 75, verses 3-7 (Ruchaka), 8-12 (Bhadra), 13-16 (Hamsa), 17-19 (Malavya), 20-22 (Sasa)",
        "Chapter 7 (Maharajayogas), sloka 26 (nicabhangarajayogah)",
        "धनयोगाध्यायः, verses 1-12; PDF pp. 226-227 (printed pp. 228-229)",
    ):
        assert text.split(" (Malavya)")[0] in source.replace('"\n            "', "")
        found = L.translate_text(text)
        assert found is not None and "verse" not in found[0] and "sloka" not in found[0]


def test_the_condition_of_a_mahapurusha_yoga_is_named_in_hindi() -> None:
    found = L.translate_text(
        "Its own or exaltation sign in a kendra is the condition of Hamsa yoga."
    )
    assert found is not None and not re.search("[A-Za-z]", found[0])


def test_the_transit_note_keeps_the_zone_and_no_other_english(client: TestClient) -> None:
    reply = client.post("/api/v1/transits", json={"birth_input": BIRTHS[0], "language": "hi"})
    assert reply.status_code == 200
    texts = [text for _, text in _lines(reply.json()) if "Asia/Kolkata" in text and "है" in text]
    assert texts
    for text in texts:
        left = re.sub(r"Asia/Kolkata|JyotAI|AstroAtul", "", text)
        assert not re.search(r"[A-Za-z]{2,}\s+[A-Za-z]{2,}", left), text


def test_the_english_replies_are_untouched(client: TestClient) -> None:
    body = _match(client, 0, 1, "en")
    assert re.fullmatch(r"Total: [\d.]+ of 36 points\.", body["total_line"])
