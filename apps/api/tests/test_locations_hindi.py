"""NEXT-HINDI-PLACES: Hindi city names find the provider's own record of the city.

The provider is a stand-in that knows English names only, as the real one did for दिल्ली."""

from __future__ import annotations

import json
import re
from collections import defaultdict
from pathlib import Path
from unittest.mock import patch
from urllib.error import URLError
from urllib.parse import parse_qs, urlsplit

import pytest

from astrologer.locations import hindi_names
from astrologer.locations.models import LocationSuggestion
from astrologer.locations.service import GeoapifyLocationService, LocationLookupError

_DATA = json.loads(
    (Path(hindi_names.__file__).parent / "data" / "hindi-city-names.json").read_text("utf-8")
)
_CAPITALS = """Port Blair|Amaravati|Itanagar|Dispur|Patna|Chandigarh|Raipur|Daman|New Delhi|Delhi
Panaji|Gandhinagar|Shimla|Srinagar|Jammu|Ranchi|Bengaluru|Thiruvananthapuram|Leh|Kargil|Kavaratti
Bhopal|Mumbai|Imphal|Shillong|Aizawl|Kohima|Bhubaneswar|Puducherry|Jaipur|Gangtok|Chennai|Hyderabad
Agartala|Lucknow|Dehradun|Kolkata"""


def _record(name: str, state: str, code: str = "in", number: int = 0) -> dict[str, object]:
    country, zone = {"in": ("India", "Asia/Kolkata"), "us": ("USA", "America/Chicago")}[code]
    return {
        "name": name,
        "city": name,
        "state": state,
        "country": country,
        "country_code": code,
        "formatted": f"{name}, {code}",
        "lat": 10.0 + number / 100,
        "lon": 75.0 + number / 100,
        "timezone": {"name": zone},
        "result_type": "city",
        "place_id": f"{name}-{state}-{code}",
        "rank": {"importance": 0.6 - number / 1000},
    }


_RECORDS = [
    _record("Delhi", "New York", "us", 1),
    _record("Aurangabad", "Bihar", number=2),
    *(_record(city["name"], city["state"], number=i) for i, city in enumerate(_DATA["cities"], 3)),
]


def _fetch(asked: list[str], fail: str = "") -> object:
    def reply(url: str) -> object:
        params = parse_qs(urlsplit(url).query)
        text = params["text"][0]
        asked.append(text)
        if fail and fail in text:
            raise URLError("synthetic")
        name, _, region = text.partition(", ")
        india = params.get("filter") == ["countrycode:in"]
        return {
            "results": [
                record
                for record in _RECORDS
                if name in str(record["name"])
                and region in f"{record['state']} {record['country']}"
                and (record["country_code"] == "in" or not india)
            ]
        }

    return reply


def _search(query: str, asked: list[str] | None = None) -> list[LocationSuggestion]:
    calls: list[str] = [] if asked is None else asked
    with patch("astrologer.locations.service._fetch", side_effect=_fetch(calls)):
        return GeoapifyLocationService("test-key").search(query)


@pytest.mark.parametrize("city", _DATA["cities"], ids=lambda city: city["name"])
def test_every_listed_name_finds_the_city(city: dict[str, dict[str, list[str]]]) -> None:
    for name in (name for names in city["hindi"].values() for name in names):
        labels = [place.display_name for place in _search(name)]
        assert f"{city['name']}, {city['state']}, India" in labels[:2], name


def test_a_full_name_gives_exactly_the_english_results() -> None:
    for hindi, english in (
        ("दिल्ली", "Delhi"),
        ("नई दिल्ली", "New Delhi"),
        ("मुंबई", "Mumbai"),
        ("दिल्ली, भारत", "Delhi, India"),
        ("औरंगाबाद, बिहार", "Aurangabad, Bihar"),
        ("औरंगाबाद बिहार", "Aurangabad, Bihar"),
        ("अमरावती, आंध्र प्रदेश", "Amaravati, Andhra Pradesh"),
    ):
        found = _search(hindi)
        assert found and found == _search(english), hindi
    first = _search("दिल्ली")[0]
    assert (first.display_name, first.timezone) == ("Delhi, Delhi, India", "Asia/Kolkata")
    assert first.provider_id == "Delhi-Delhi-in"


@pytest.mark.parametrize(
    ("typed", "expected"),
    [
        ("दिल", "Delhi"),
        ("दिल्", "Delhi"),
        ("दिल्ल", "Delhi"),
        ("नई दि", "New Delhi"),
        ("मुम्", "Mumbai"),
        ("मुंब", "Mumbai"),
        ("कोलक", "Kolkata"),
        ("लखन", "Lucknow"),
        ("जम्म", "Jammu"),
        ("चंडी", "Chandigarh"),
        ("ब्लेय", "Port Blair"),  # from the second word
    ],
)
def test_part_of_a_name_finds_the_city_first(typed: str, expected: str) -> None:
    asked: list[str] = []
    names = [place.display_name.split(",")[0] for place in _search(typed, asked)]
    assert names[0] == expected
    assert len(asked) <= 4


@pytest.mark.parametrize(
    ("spelling", "expected"),
    [
        ("देहली", "Delhi"),
        ("नयी दिल्ली", "New Delhi"),
        ("नईदिल्ली", "New Delhi"),
        ("मुम्बई", "Mumbai"),
        ("बम्बई", "Mumbai"),
        ("बंबई", "Mumbai"),
        ("कलकत्ता", "Kolkata"),
        ("मद्रास", "Chennai"),
        ("बैंगलोर", "Bengaluru"),
        ("बंगलौर", "Bengaluru"),
        ("बनारस", "Varanasi"),
        ("इलाहाबाद", "Prayagraj"),
        ("चण्डीगढ़", "Chandigarh"),
        ("चंडीगढ", "Chandigarh"),
        ("राँची", "Ranchi"),
        ("रांची", "Ranchi"),
        ("इन्दौर", "Indore"),
        ("गुड़गाँव", "Gurgaon"),
        ("गुडगांव", "Gurgaon"),
        ("ग़ाज़ियाबाद", "Ghaziabad"),
        ("गाजियाबाद", "Ghaziabad"),
        ("सिमला", "Shimla"),
        ("पूरी", "Puri"),
        ("पांडिचेरी", "Puducherry"),
        ("दिल्\u200dली", "Delhi"),  # a joiner left by a keyboard
    ],
)
def test_common_spellings_find_the_city(spelling: str, expected: str) -> None:
    assert _search(spelling)[0].display_name.split(",")[0] == expected


def test_two_cities_of_one_hindi_name_are_both_offered() -> None:
    assert [place.display_name for place in _search("अमरावती")][:2] == [
        "Amravati, Maharashtra, India",
        "Amaravati, Andhra Pradesh, India",
    ]


@pytest.mark.parametrize("query", ["Delhi", "New Delhi", "Aurangabad, Bihar", "Bombay", "Zürich"])
def test_an_english_search_never_uses_the_hindi_list(query: str) -> None:
    """Same requests and same order as with no list at all."""
    asked: list[str] = []
    with patch.object(hindi_names, "_cities", side_effect=AssertionError("list used")):
        found = _search(query, asked)
    assert set(asked) == {query}
    assert found == _search(query)


def test_an_unlisted_hindi_place_is_asked_for_as_typed() -> None:
    for query in ("लंदन", "रामपुर", "दिल्ली कैंट"):
        asked: list[str] = []
        assert _search(query, asked) == []
        assert set(asked) == {query}


def test_a_failed_request_does_not_lose_the_others(caplog: pytest.LogCaptureFixture) -> None:
    service = GeoapifyLocationService("test-key")
    with patch("astrologer.locations.service._fetch", side_effect=_fetch([], fail="New Delhi")):
        assert service.search("दिल")[0].display_name == "Delhi, Delhi, India"
    assert "location_search_partial" in caplog.text
    assert "दिल" not in caplog.text and "Delhi" not in caplog.text
    with (
        patch("astrologer.locations.service._fetch", side_effect=URLError("synthetic")),
        pytest.raises(LocationLookupError),
    ):
        service.search("दिल")


def test_the_list_has_every_capital_and_no_coordinates() -> None:
    names = {city["name"] for city in _DATA["cities"]}
    assert set(re.split(r"[|\n]", _CAPITALS)) <= names
    assert all(set(city) == {"name", "state", "wikidata", "hindi"} for city in _DATA["cities"])
    assert {source for city in _DATA["cities"] for source in city["hindi"]} <= set(_DATA["sources"])


def test_no_spelling_means_two_cities_except_amravati() -> None:
    cities = defaultdict(set)
    for city in hindi_names._cities():
        assert city.keys and all(city.keys)
        for key in city.keys:
            cities[key].add(city.name)
    shared = [names for names in cities.values() if len(names) > 1]
    assert shared == [{"Amravati", "Amaravati"}]
