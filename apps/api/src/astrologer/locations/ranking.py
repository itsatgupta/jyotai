"""Order, label and de-duplicate place candidates (NEXT-PLACES).

The provider's own order follows the country of the caller's address, which is the API server
(in the US), not the person: "Delhi" gave six US places.  The order here depends only on the query
and on the candidates.  No place is named in this file.

How well known a place is: the provider sends ``population`` in some replies and
``rank.importance`` (0 to 1) in others, so both are put on one scale (``prominence``).
"""

from __future__ import annotations

import math
import re
import unicodedata
from dataclasses import dataclass, replace

HOME_COUNTRY = "in"

# Added to the prominence.  An exact name outweighs a somewhat better known place with another name;
# the home preference decides between places of similar standing, and is too small to lift a village
# over a world city of the same name.
_EXACT_NAME = 0.45
_FORMER_NAME = 0.30  # "Bombay" for Mumbai
_PART_OF_NAME = 0.15  # "Delhi" for New Delhi, "Mumb" for Mumbai
_HOME = 0.15
_CITY = 0.05
_UNKNOWN_PROMINENCE = 0.13

_AREA_TYPES = frozenset({"city", "county", "state", "district", "suburb", "postcode", "country"})
_SAME_TOWN_KM = 20.0
_SAME_DISTRICT_KM = 75.0  # a district or state named after its town, by its own centre
_SAME_ADDRESS_KM = 1.0
# Everyday short names the provider's two-letter codes do not cover.
_COUNTRY_SHORT_NAMES = {"gb": ("uk",), "us": ("usa",), "ae": ("uae",)}


@dataclass(frozen=True)
class PlaceCandidate:
    """The provider fields the order and the label need."""

    formatted: str  # the provider's label; after ``rank``, ours
    latitude: float
    longitude: float
    timezone: str
    provider_id: str | None = None
    name: str = ""
    address_line: str = ""
    city: str = ""
    county: str = ""
    state: str = ""
    state_code: str = ""
    country: str = ""
    country_code: str = ""
    result_type: str = ""
    population: float = 0.0
    importance: float = 0.0
    english_name: str = ""
    # Former, short and translated names ("Bombay", "मुंबई"), as the provider lists them.
    other_names: tuple[str, ...] = ()

    @property
    def is_area(self) -> bool:
        return self.result_type in _AREA_TYPES

    @property
    def prominence(self) -> float:
        """0 to 1.  17 million people give 0.72, 170,000 give 0.52, 2,000 give 0.33, close to the
        importance the provider gives places of those sizes; with neither, a hamlet's value."""
        if self.importance > 0:
            return self.importance
        if self.population > 1:
            return math.log10(self.population) / 10
        return _UNKNOWN_PROMINENCE

    def is_area_named(self, text: str) -> bool:
        """Whether ``text`` only repeats the name of this town ("Town of Delhi")."""
        own, other = set(_words(self.head)), set(_words(text))
        return own == other or (self.is_area and (own <= other or text == self.name))

    @property
    def names(self) -> tuple[str, ...]:
        return (self.head, self.name, *self.other_names) if self.is_area else (self.head,)

    @property
    def head(self) -> str:
        """The place's own name: a town's name, or the street line of an address."""
        if not self.is_area:
            return self.address_line or self.name or self.city
        # The provider's label says "London" where the name is "Greater London", but shortens
        # a state ("MP"), so states keep their name.
        shown = self.name if self.result_type in {"state", "country"} else ""
        shown = shown or self.formatted.split(",")[0].strip() or self.name
        return shown if is_latin(shown) or not self.english_name else self.english_name


def label(place: PlaceCandidate, *, with_county: bool = False) -> str:
    """Name, city, state and country in full, for example "Mumbai, Maharashtra, India"."""
    if not (place.head and place.country):
        return place.formatted[:256]
    parts = [place.head]
    if place.city and not place.is_area_named(place.city):
        parts.append(place.city)
    if place.county and (with_county or not place.state) and not place.is_area_named(place.county):
        parts.append(place.county)
    if place.state and place.result_type != "state":
        parts.append(place.state)
    if place.result_type != "country":
        parts.append(place.country)
    return ", ".join(parts)[:256]


def rank(query: str, candidates: list[PlaceCandidate], limit: int) -> list[PlaceCandidate]:
    """The best candidates first, each once, with ``formatted`` set to its label.

    When some candidates have every typed word, those without are left out: the provider pads its
    list with names that only look alike ("Delingha" for "Delhi")."""
    counted = [(_missing_words(query, place), place) for place in _merged(candidates)]
    if any(missing == 0 for missing, _ in counted):
        counted = [(missing, place) for missing, place in counted if missing == 0]
    elif not is_latin(query):
        # For a Hindi name it does not know, the provider sends unrelated villages; a misspelt
        # English one still gets its nearest names.
        typed = len(_words(query))
        counted = [(missing, place) for missing, place in counted if missing < typed]
    # Python's sort is stable: candidates of equal score keep the provider's order.
    counted.sort(key=lambda entry: (entry[0], -_score(query, entry[1])))
    kept = [place for _, place in counted[:limit]]
    labels = [label(place) for place in kept]
    return [
        replace(place, formatted=label(place, with_county=labels.count(text) > 1))
        for place, text in zip(kept, labels, strict=True)
    ]


def has_exact_name(query: str, candidates: list[PlaceCandidate]) -> bool:
    """Whether some town or area is called what was typed (its state or country may follow)."""
    return any(_is_exact(_words(query), place, place.names) for place in candidates)


def _score(query: str, place: PlaceCandidate) -> float:
    score = place.prominence
    if place.country_code == HOME_COUNTRY:
        score += _HOME
    words = _words(query)
    if _is_exact(words, place, (place.head, place.name)):
        score += _EXACT_NAME
    elif _is_exact(words, place, place.other_names):
        score += _FORMER_NAME
    elif place.is_area and _is_part(query.partition(",")[0], place):
        score += _PART_OF_NAME
    if place.result_type == "city":
        score += _CITY
    return score


def _missing_words(query: str, place: PlaceCandidate) -> int:
    """How many typed words the place has nowhere; the last may be half typed."""
    known = _context(place) | {word for name in place.names for word in _words(name)}
    *whole, last = _words(query) or ("",)
    count = sum(word not in known for word in whole)
    return count + (not any(word.startswith(last) for word in known))


def _is_exact(words: tuple[str, ...], place: PlaceCandidate, names: tuple[str, ...]) -> bool:
    if not place.is_area:
        return False
    context = _context(place)
    return any(
        bool(name) and words[: len(name)] == name and set(words[len(name) :]) <= context
        for name in map(_words, names)
    )


def _is_part(typed: str, place: PlaceCandidate) -> bool:
    """Whether one of the names has the typed text, from the start of a word."""
    start = " ".join(_words(typed))
    return bool(start) and any(f" {start}" in f" {' '.join(_words(n))}" for n in place.names)


def _context(place: PlaceCandidate) -> set[str]:
    parts = (
        place.city,
        place.county,
        place.state,
        place.state_code,
        place.country,
        place.country_code,
        *_COUNTRY_SHORT_NAMES.get(place.country_code, ()),
    )
    return {word for part in parts for word in _words(part)}


def _words(text: str) -> tuple[str, ...]:
    """Lower-case words without Latin accents; Devanagari vowel signs are part of a word."""
    plain = "".join(
        char
        for char in unicodedata.normalize("NFKD", text.casefold())
        if not "\u0300" <= char <= "\u036f"
    )
    kept = "".join(char if unicodedata.category(char)[0] in "LMN" else " " for char in plain)
    return tuple(re.split(r"\s+", kept.strip())) if kept.strip() else ()


def _merged(candidates: list[PlaceCandidate]) -> list[PlaceCandidate]:
    """One entry for each place.  The provider lists a town, its centre and its district
    separately under one name, and may give the town itself a low importance."""
    merged: list[PlaceCandidate] = []
    for place in candidates:
        for index, other in enumerate(merged):
            if _same_place(place, other):
                merged[index] = _combined(other, place)
                break
        else:
            merged.append(place)
    return merged


def _combined(one: PlaceCandidate, two: PlaceCandidate) -> PlaceCandidate:
    """The town rather than its district, then the Latin name, then the better known record."""
    best = max(
        (one, two),
        key=lambda place: (place.result_type == "city", is_latin(place.name), place.prominence),
    )
    return replace(
        best,
        importance=max(one.prominence, two.prominence),
        other_names=tuple(dict.fromkeys(one.other_names + two.other_names)),
    )


def _same_place(place: PlaceCandidate, other: PlaceCandidate) -> bool:
    if place.is_area != other.is_area or place.country_code != other.country_code:
        return False
    if _words(place.state) != _words(other.state) or _words(place.head) != _words(other.head):
        return False
    if not place.is_area:
        limit = _SAME_ADDRESS_KM if _words(place.city) == _words(other.city) else 0.0
    elif place.result_type == other.result_type == "city":
        limit = _SAME_TOWN_KM
    else:
        limit = _SAME_DISTRICT_KM
    return _distance_km(place, other) <= limit


def is_latin(text: str) -> bool:
    """Whether the text has a Latin letter."""
    return any(unicodedata.name(char, "").startswith("LATIN") for char in text)


def _distance_km(one: PlaceCandidate, two: PlaceCandidate) -> float:
    lat1, lat2 = math.radians(one.latitude), math.radians(two.latitude)
    half_lat = (lat2 - lat1) / 2
    half_lon = math.radians(two.longitude - one.longitude) / 2
    chord = math.sin(half_lat) ** 2 + math.cos(lat1) * math.cos(lat2) * math.sin(half_lon) ** 2
    return 2 * 6371.0 * math.asin(math.sqrt(min(1.0, chord)))
