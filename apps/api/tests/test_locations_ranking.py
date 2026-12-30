"""NEXT-PLACES: well-known places first, India preferred, places abroad still found.

The provider responses are mocked: the general reply in the US-first order seen in production,
the India reply separately.  Importance values are illustrative."""

from __future__ import annotations

from unittest.mock import patch
from urllib.error import URLError
from urllib.parse import parse_qs, urlencode, urlsplit

import pytest

from astrologer.locations.models import LocationSuggestion
from astrologer.locations.service import GeoapifyLocationService, LocationLookupError

_ZONES = {
    "in": "Asia/Kolkata",
    "pk": "Asia/Karachi",
    "gb": "Europe/London",
    "us": "America/Chicago",
    "ca": "America/Toronto",
    "za": "Africa/Johannesburg",
    "cn": "Asia/Shanghai",
    "ml": "Africa/Bamako",
}
_COUNTRIES = {
    "in": "India",
    "pk": "Pakistan",
    "gb": "United Kingdom",
    "us": "United States of America",
    "ca": "Canada",
    "za": "South Africa",
    "cn": "China",
    "ml": "Mali",
}


def _place(
    name: str,
    state: str,
    code: str,
    importance: float | None,
    at: tuple[float, float],
    **extra: object,
) -> dict[str, object]:
    return {
        "name": name,
        "city": name,
        "state": state,
        "country": _COUNTRIES[code],
        "country_code": code,
        "formatted": f"{name}, {code}",
        "lat": at[0],
        "lon": at[1],
        "timezone": {"name": _ZONES[code]},
        "result_type": "city",
        "place_id": f"{name}-{state}-{code}",
        "rank": {"importance": importance},
        **extra,
    }


_DELHI_NY = _place("Delhi", "New York", "us", 0.42, (42.278, -74.916), state_code="NY")
_DELHI_US = [
    _DELHI_NY,
    _place("Delhi", "Minnesota", "us", 0.38, (44.6, -95.2)),
    _place("Delhi Charter Township", "Michigan", "us", 0.40, (42.6, -84.5)),
    _place("Delhi", "Louisiana", "us", 0.39, (32.5, -91.5)),
    _place("Delhi", "Iowa", "us", 0.36, (42.4, -91.3)),
    _place("Delhi", "California", "us", 0.39, (37.4, -120.8)),
]
# As in the real replies to "Delhi": a population and no importance.
_DELHI = _place("Delhi", "Delhi", "in", None, (28.666, 77.217), population=16787941)
_NEW_DELHI = _place("New Delhi", "Delhi", "in", None, (28.614, 77.209), population=249998)
_MUMBAI = _place(
    "Mumbai",
    "Maharashtra",
    "in",
    0.72,
    (19.055, 72.869),
    old_name="Bombay",
    other_names={"name:hi": "मुंबई", "old_name": "Bombay"},
)
_LONDON_COLONY = _place(
    "London Colony", "Tamil Nadu", "in", 0.1, (10.2, 79.0), result_type="street", city="Aranthangi"
)

# query -> (general reply, reply limited to India)
_REPLIES: dict[str, tuple[list[dict[str, object]], list[dict[str, object]]]] = {
    "Delhi": (_DELHI_US, [_NEW_DELHI, _DELHI]),
    "Delhi, New York": ([_DELHI_NY], [_NEW_DELHI]),
    "Delhi NY": ([_DELHI_NY], [_NEW_DELHI]),
    "New Delhi": (
        [_place("New Delhi", "Illinois", "us", 0.3, (39.0, -90.3)), _NEW_DELHI],
        [_NEW_DELHI],
    ),
    "Mumbai": (
        [
            _place("Mumbai Suburban District", "Maharashtra", "in", 0.5, (19.13, 72.89)),
            _MUMBAI,
        ],
        [_place("Navi Mumbai", "Maharashtra", "in", 0.6, (19.03, 73.02))],
    ),
    "Bombay": (
        [_place("Bombay", "New York", "us", 0.35, (44.9, -74.6))],
        [_MUMBAI],
    ),
    "Hyderabad": (
        [
            _place("Hyderabad", "Sindh", "pk", 0.62, (25.4, 68.4)),
            _place("Hyderabad", "Telangana", "in", 0.72, (17.361, 78.474)),
        ],
        [_place("Hyderabad", "Telangana", "in", 0.6, (17.389, 78.461), result_type="county")],
    ),
    "London": (
        [
            _place("London", "Ohio", "us", 0.45, (39.9, -83.4)),
            _place("London", "England", "gb", 0.9, (51.507, -0.128)),
        ],
        [_LONDON_COLONY, _place("London", "Bihar", "in", 0.2, (25.0, 85.0))],
    ),
    "London, India": ([], [_LONDON_COLONY]),
    "Springfield": (
        [
            _place("Springfield", "Oregon", "us", 0.5, (44.0, -123.0)),
            _place("Springfield", "Illinois", "us", 0.63, (39.8, -89.6)),
            _place("Springfield", "Missouri", "us", 0.6, (37.2, -93.3)),
        ],
        [],
    ),
    # As the provider answers Hindi: English fields, the Hindi name among the others.
    "मुंबई": ([], [_MUMBAI]),
    # A Hindi name that neither the provider nor our list knows: unrelated villages, as seen live.
    "अनजानपुर": ([_place("Dalaba", "Kita Region", "ml", 0.15, (13.87, -9.88))], []),
    "Salem": (
        [_place("Salem", "Tamil Nadu", "in", 0.51, (11.66, 78.16))],
        [_place("Salem", "Tamil Nadu", "in", 0.51, (11.66, 78.16))],
    ),
}


def _search(query: str, fail: str | None = None) -> list[LocationSuggestion]:
    def fetch(url: str) -> object:
        params = parse_qs(urlsplit(url).query)
        kind = "india" if params.get("filter") == ["countrycode:in"] else "general"
        if fail in {kind, "both"}:
            raise URLError("synthetic")
        general, india = _REPLIES[params["text"][0]]
        # Without this the provider prefers the server's country.
        assert "filter" in params or params["bias"] == ["countrycode:none"]
        return {"results": india if kind == "india" else general}

    with patch("astrologer.locations.service._fetch", side_effect=fetch):
        return GeoapifyLocationService("test-key").search(query)


@pytest.mark.parametrize(
    ("query", "first", "zone"),
    [
        ("Delhi", "Delhi, Delhi, India", "Asia/Kolkata"),
        ("New Delhi", "New Delhi, Delhi, India", "Asia/Kolkata"),
        ("Mumbai", "Mumbai, Maharashtra, India", "Asia/Kolkata"),
        ("Bombay", "Mumbai, Maharashtra, India", "Asia/Kolkata"),
        ("Hyderabad", "Hyderabad, Telangana, India", "Asia/Kolkata"),
        ("London", "London, England, United Kingdom", "Europe/London"),
        ("Springfield", "Springfield, Illinois, United States of America", "America/Chicago"),
        ("Delhi, New York", "Delhi, New York, United States of America", "America/Chicago"),
        ("Delhi NY", "Delhi, New York, United States of America", "America/Chicago"),
        ("मुंबई", "Mumbai, Maharashtra, India", "Asia/Kolkata"),
        ("Salem", "Salem, Tamil Nadu, India", "Asia/Kolkata"),
    ],
)
def test_the_expected_place_is_first(query: str, first: str, zone: str) -> None:
    result = _search(query)[0]
    assert (result.display_name, result.timezone) == (first, zone)


def test_places_abroad_stay_in_the_list() -> None:
    names = [place.display_name for place in _search("Delhi")]
    assert len(names) == 6
    assert "New Delhi, Delhi, India" in names
    assert "Delhi, New York, United States of America" in names
    assert [place.display_name for place in _search("Hyderabad")] == [
        "Hyderabad, Telangana, India",  # the city and its district, once
        "Hyderabad, Sindh, Pakistan",
    ]


def test_springfield_is_ordered_by_how_well_known_it_is() -> None:
    states = [place.display_name.split(", ")[1] for place in _search("Springfield")]
    assert states == ["Illinois", "Missouri", "Oregon"]


def test_population_decides_between_towns_of_one_name() -> None:
    towns = [
        _place("Springfield", "Ohio", "us", None, (39.9, -83.8), population=62844),
        _place("Springfield", "Missouri", "us", None, (37.2, -93.3), population=169176),
        _place("Springfield", "Kentucky", "us", None, (37.7, -85.2)),
    ]
    with patch.dict(_REPLIES, {"Springfield": (towns, [])}):
        states = [place.display_name.split(", ")[1] for place in _search("Springfield")]
    assert states == ["Missouri", "Ohio", "Kentucky"]


def test_a_weak_record_of_a_world_city_is_joined_with_its_strong_one() -> None:
    """Seen live: London's town record at 0.20 beside "Greater London" and a former East London."""
    county = _place(
        "Greater London",
        "England",
        "gb",
        0.68,
        (51.51, -0.13),
        result_type="county",
        city=None,
        formatted="London, ENG, United Kingdom",
    )
    replies = [
        _place("London", "England", "gb", 0.20, (51.49, -0.14)),
        _place("KuGompo City", "Eastern Cape", "za", 0.53, (-33.0, 27.9), old_name="East London"),
        _place("London", "Ontario", "ca", 0.61, (42.98, -81.25)),
        county,
    ]
    with patch.dict(_REPLIES, {"London": (replies, [])}):
        names = [place.display_name for place in _search("London")]
    assert names == [
        "London, England, United Kingdom",
        "London, Ontario, Canada",
        "KuGompo City, Eastern Cape, South Africa",
    ]


def test_a_name_in_local_script_joins_its_latin_record() -> None:
    urdu = _place(
        "حیدرآباد", "Sindh", "pk", 0.49, (25.41, 68.36), other_names={"name:de": "Hyderabad"}
    )
    latin = _place("Hyderabad", "Sindh", "pk", 0.19, (25.39, 68.37))
    for replies in ([urdu, latin], [urdu]):
        with patch.dict(_REPLIES, {"Hyderabad": (replies, [])}):
            names = [place.display_name for place in _search("Hyderabad")]
        assert names == ["Hyderabad, Sindh, Pakistan"]


def test_names_that_only_look_alike_are_left_out() -> None:
    look_alike = _place(
        "Delingha City", "Qinghai", "cn", 0.6, (37.4, 97.4), other_names={"name:de": "Delhi"}
    )
    with patch.dict(_REPLIES, {"Delhi": ([look_alike, _DELHI_NY], [_DELHI])}):
        names = [place.display_name for place in _search("Delhi")]
    assert names == ["Delhi, Delhi, India", "Delhi, New York, United States of America"]
    assert _search("अनजानपुर") == []
    # A misspelt name still gets the nearest ones.
    with patch.dict(_REPLIES, {"Dehli": ([], [_DELHI])}):
        assert _search("Dehli")[0].display_name == "Delhi, Delhi, India"


def test_everything_is_searched_only_when_towns_are_not_enough() -> None:
    def requests(query: str) -> int:
        with patch("astrologer.locations.service.urlencode", wraps=urlencode) as spy:
            _search(query)
        return spy.call_count

    assert requests("Delhi") == 2
    assert requests("Salem") == 3


def test_an_address_keeps_its_street_and_city() -> None:
    street = {**_LONDON_COLONY, "address_line1": "12 London Colony"}
    with patch.dict(_REPLIES, {"London, India": ([], [street])}):
        names = [place.display_name for place in _search("London, India")]
    assert names == ["12 London Colony, Aranthangi, Tamil Nadu, India"]


def test_two_places_with_one_label_are_told_apart_by_county() -> None:
    pair = [
        _place("Rampur", "Bihar", "in", 0.2, (25.0, 85.0), county="Gaya"),
        _place("Rampur", "Bihar", "in", 0.2, (26.5, 86.5), county="Saharsa"),
    ]
    with patch.dict(_REPLIES, {"Rampur": (pair, pair)}):
        names = [place.display_name for place in _search("Rampur")]
    assert names == ["Rampur, Gaya, Bihar, India", "Rampur, Saharsa, Bihar, India"]


def test_one_failed_request_does_not_lose_the_other(caplog: pytest.LogCaptureFixture) -> None:
    assert _search("Delhi", fail="general")[0].display_name == "Delhi, Delhi, India"
    assert _search("London", fail="india")[0].timezone == "Europe/London"
    assert "location_search_partial" in caplog.text
    assert "Delhi" not in caplog.text
    with pytest.raises(LocationLookupError):
        _search("Delhi", fail="both")
