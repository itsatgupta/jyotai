"""Geoapify adapter that exposes only location facts required for birth input."""

from __future__ import annotations

import json
import logging
import time
from concurrent.futures import Future, ThreadPoolExecutor
from concurrent.futures import TimeoutError as FutureTimeout
from urllib.error import HTTPError, URLError
from urllib.parse import urlencode
from urllib.request import urlopen
from zoneinfo import ZoneInfo, ZoneInfoNotFoundError

from astrologer.locations import hindi_names
from astrologer.locations.models import LocationSuggestion
from astrologer.locations.ranking import (
    HOME_COUNTRY,
    PlaceCandidate,
    has_exact_name,
    is_latin,
    rank,
)

_LOGGER = logging.getLogger(__name__)
_ENDPOINT = "https://api.geoapify.com/v1/geocode/autocomplete"
_MAX_RESULTS = 6
# NEXT-PLACES: with no bias the provider prefers the country of the caller's address, which is the
# API server (US), and six results left no room for India.  Towns are asked for worldwide with that
# preference off, and in India; ``ranking`` decides the order.  Everything is searched too when no
# town has the typed name (a street, a hospital) or few were found: the provider's replies vary from
# call to call ("Salem" gave 20 towns or 1).  A search costs two or three requests of the free plan.
_CANDIDATES = 20
_TOWN_SEARCHES: tuple[dict[str, str], ...] = (
    {"bias": "countrycode:none", "type": "city"},
    {"filter": f"countrycode:{HOME_COUNTRY}"},
)
_ANY_SEARCHES: tuple[dict[str, str], ...] = ({"bias": "countrycode:none"},)
# NEXT-HINDI-PLACES: while a listed Hindi name is being typed, one request for each of the first
# cities it can be, and one for the Hindi text itself: at most four.
_HINDI_CITIES = 3
_HOME_SEARCH = {"filter": f"countrycode:{HOME_COUNTRY}"}
# With no "name:en", these languages usually keep the English spelling.
_ENGLISH_NAME_KEYS = ("name:en", "int_name", "name:de", "name:fr", "name:es")
_NAME_KEYS = frozenset({"name", "old_name", "alt_name", "short_name", "int_name", "official_name"})
# NEXT-LAUNCH-02: ``urlopen``'s timeout applies to each socket operation, so a stalled or
# trickling provider response was never cut off (one production call hung for 910 s).  The
# call now runs on a small pool with an overall deadline.
SEARCH_DEADLINE_SECONDS = 8.0
_POOL = ThreadPoolExecutor(max_workers=8, thread_name_prefix="geoapify")


class LocationLookupError(RuntimeError):
    """Safe error raised when location search cannot be completed."""


class GeoapifyLocationService:
    """Normalize Geoapify autocomplete data without returning provider payloads."""

    def __init__(
        self, api_key: str | None, deadline_seconds: float = SEARCH_DEADLINE_SECONDS
    ) -> None:
        self._api_key = api_key
        self._deadline_seconds = deadline_seconds

    def search(self, query: str) -> list[LocationSuggestion]:
        """Find worldwide locality/address suggestions for a human-entered query."""
        if not self._api_key:
            raise LocationLookupError("Location search is not configured.")
        deadline = time.monotonic() + self._deadline_seconds
        hindi = hindi_names.match(query, _HINDI_CITIES)
        places: list[PlaceCandidate] = []
        if hindi and hindi.english:
            places = self._places(hindi.english, deadline)
        elif hindi:
            places = self._listed_places(query, hindi.cities, deadline)
        return [
            LocationSuggestion(
                display_name=place.formatted,
                latitude=place.latitude,
                longitude=place.longitude,
                timezone=place.timezone,
                provider_id=place.provider_id,
            )
            for place in places or self._places(query, deadline)
        ]

    def _places(self, query: str, deadline: float) -> list[PlaceCandidate]:
        """The places for a query in the words the provider is asked with."""
        found = self._run(query, _TOWN_SEARCHES, deadline)
        worldwide = found[0] or []
        places = [place for candidates in found for place in candidates or ()]
        if len(worldwide) < _MAX_RESULTS or not has_exact_name(query, places):
            found += self._run(query, _ANY_SEARCHES, deadline)
            places += found[-1] or []
        _check(found)
        return rank(query, places, _MAX_RESULTS)

    def _listed_places(
        self, query: str, cities: tuple[hindi_names.HindiCity, ...], deadline: float
    ) -> list[PlaceCandidate]:
        """Each listed city's own record, then what the provider finds for the Hindi text."""
        futures = [
            self._submit(text, _HOME_SEARCH) for text in (*(city.name for city in cities), query)
        ]
        found = [_candidates_before(deadline, future) for future in futures]
        _check(found)
        places: list[PlaceCandidate] = []
        for city, candidates in zip(cities, found, strict=False):
            ranked = rank(city.name, candidates or [], _MAX_RESULTS)
            in_state = [place for place in ranked if place.state == city.state]
            places += (in_state or ranked)[:1]
        places += rank(query, found[-1] or [], _MAX_RESULTS)
        once: dict[str, PlaceCandidate] = {}
        for place in places:
            once.setdefault(place.formatted, place)
        return list(once.values())[:_MAX_RESULTS]

    def _submit(self, query: str, extra: dict[str, str]) -> Future[object]:
        return _POOL.submit(_fetch, f"{_ENDPOINT}?{urlencode(self._params(query, extra))}")

    def _run(
        self, query: str, searches: tuple[dict[str, str], ...], deadline: float
    ) -> list[list[PlaceCandidate] | None]:
        futures = [self._submit(query, extra) for extra in searches]
        return [_candidates_before(deadline, future) for future in futures]

    def _params(self, query: str, extra: dict[str, str]) -> dict[str, str]:
        return {
            "text": query,
            "limit": str(_CANDIDATES),
            "format": "json",
            "apiKey": self._api_key or "",
            **extra,
        }


def _check(found: list[list[PlaceCandidate] | None]) -> None:
    """An error when every request failed, a log line when some did."""
    if all(candidates is None for candidates in found):
        raise LocationLookupError("Location search is temporarily unavailable.")
    if any(candidates is None for candidates in found):
        # Never the query: it is a birthplace.
        _LOGGER.warning("location_search_partial")


def _candidates_before(deadline: float, future: Future[object]) -> list[PlaceCandidate] | None:
    """One request's candidates, or None when it failed or ran past the deadline."""
    try:
        payload = future.result(timeout=max(0.0, deadline - time.monotonic()))
    except FutureTimeout:
        future.cancel()
        return None
    except (HTTPError, URLError, TimeoutError, json.JSONDecodeError):
        return None
    if not isinstance(payload, dict) or not isinstance(payload.get("results"), list):
        return None
    candidates = (_candidate(item) for item in payload["results"])
    return [place for place in candidates if place is not None]


def _fetch(url: str) -> object:
    with urlopen(url, timeout=5) as response:  # noqa: S310
        payload: object = json.load(response)
    return payload


def _candidate(item: object) -> PlaceCandidate | None:
    """Valid coordinates, an IANA zone and a label, or nothing."""
    if not isinstance(item, dict):
        return None
    if item.get("result_type") == "amenity":
        return None
    timezone = item.get("timezone")
    timezone_name = timezone.get("name") if isinstance(timezone, dict) else None
    formatted = item.get("formatted")
    latitude = item.get("lat")
    longitude = item.get("lon")
    if not (
        isinstance(formatted, str)
        and formatted
        and isinstance(timezone_name, str)
        and isinstance(latitude, (int, float))
        and isinstance(longitude, (int, float))
    ):
        return None
    try:
        canonical_timezone = ZoneInfo(timezone_name).key
    except ZoneInfoNotFoundError:
        return None
    provider_id = item.get("place_id")
    rank_fields = item.get("rank")
    importance = rank_fields.get("importance") if isinstance(rank_fields, dict) else None
    population = item.get("population")

    def text(key: str) -> str:
        value = item.get(key)
        return value.strip() if isinstance(value, str) else ""

    return PlaceCandidate(
        formatted=formatted,
        latitude=latitude,
        longitude=longitude,
        timezone=canonical_timezone,
        provider_id=str(provider_id) if provider_id is not None else None,
        name=text("name"),
        address_line=text("address_line1"),
        city=text("city"),
        county=text("county"),
        state=text("state"),
        state_code=text("state_code"),
        country=text("country"),
        country_code=text("country_code").lower(),
        result_type=text("result_type"),
        population=float(population) if isinstance(population, (int, float)) else 0.0,
        importance=float(importance) if isinstance(importance, (int, float)) else 0.0,
        english_name=_english_name(item),
        other_names=_other_names(item),
    )


def _english_name(item: dict[str, object]) -> str:
    listed = item.get("other_names")
    if not isinstance(listed, dict):
        return ""
    names = (listed.get(key) for key in _ENGLISH_NAME_KEYS)
    return next((name for name in names if isinstance(name, str) and name), "")


def _other_names(item: dict[str, object]) -> tuple[str, ...]:
    """Former, alternative and translated names; one value may hold several, split by ";".

    Names in other European languages are left out: Delingha in China is "Delhi" in one."""
    listed = item.get("other_names")
    values: list[object] = [item.get("old_name")]
    if isinstance(listed, dict):
        for key, value in listed.items():
            kind, _, language = key.partition(":")
            if kind not in _NAME_KEYS or not isinstance(value, str):
                continue
            if language in {"", "en"} or not is_latin(value):
                values.append(value)
    names = (
        name.strip() for value in values if isinstance(value, str) for name in value.split(";")
    )
    return tuple(dict.fromkeys(name for name in names if name))
