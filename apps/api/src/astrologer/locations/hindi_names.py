"""Hindi names of Indian cities, for the place search (NEXT-HINDI-PLACES).

The provider knows some Hindi names (मुंबई) and not others (दिल्ली).  A Hindi name listed in
``data/hindi-city-names.json`` is searched by its English name instead, so the place, its
coordinates and its time zone still come from the provider's own record.  The file says where each
name comes from.  Text without Devanagari letters never reaches this table.
"""

from __future__ import annotations

import json
import re
import unicodedata
from dataclasses import dataclass
from functools import lru_cache
from pathlib import Path
from typing import Any, Final

_FILE: Final = Path(__file__).parent / "data" / "hindi-city-names.json"
_COUNTRY: Final = ("भारत", "इंडिया", "हिंदुस्तान")

_DEVANAGARI = re.compile(r"[\u0900-\u097f]")
_NUKTA_AND_JOINERS = re.compile("[\u093c\u200c\u200d]")
# A nasal before a consonant is written in two ways: मुम्बई and मुंबई, चण्डीगढ़ and चंडीगढ़.
_NASAL = re.compile(r"[ङञणनम]\u094d(?=[क-घच-झट-ढत-धप-भ])")
_DOUBLED = re.compile(r"([क-ह])\u094d(?=\1)")
# A hard and a breathy consonant of one kind: च्छ, त्थ, ट्ठ.
_DOUBLED_BREATHY = re.compile(r"क\u094d(?=ख)|च\u094d(?=छ)|ट\u094d(?=ठ)|त\u094d(?=थ)|प\u094d(?=फ)")
# Short and long vowels, o and au, and the three letters for s: often written one for the other.
_ONE_SPELLING = str.maketrans("ईऊऐऔऑीूैौॉँशष", "इउएओओिुेोोंसस")


@dataclass(frozen=True)
class HindiCity:
    """The English name to search for, and the state that tells it from its namesakes."""

    name: str
    state: str
    hindi: tuple[str, ...]
    keys: tuple[str, ...]  # one for each Hindi name
    later_keys: tuple[str, ...]  # the same names from their second or a later word


@dataclass(frozen=True)
class HindiMatch:
    """What a Hindi query means: a city's full name, or the start of some names."""

    cities: tuple[HindiCity, ...]
    exact: bool
    english: str = ""  # for one city: its name, and the state or country typed after it


def match(query: str, limit: int) -> HindiMatch | None:
    """The listed cities a Hindi query names, or None when it is not Hindi or names none."""
    if not _DEVANAGARI.search(query):
        return None
    words = [word for word in re.split(r"[\s,\-–।]+", query) if word]
    # The longest city name first: "नई दिल्ली, भारत" is New Delhi in India.
    for size in range(len(words), 0, -1):
        found = tuple(city for city in _cities() if _key("".join(words[:size])) in city.keys)
        region = _region(" ".join(words[size:])) if found else None
        if region is not None:
            # Two cities are called अमरावती; the state decides, if it was typed.
            found = tuple(city for city in found if city.state == region) or found
            english = f"{found[0].name}, {region}" if region else found[0].name
            return HindiMatch(found, True, english if len(found) == 1 else "")
    typed = _starts("".join(words))
    if not typed:
        return None
    starts = [city for city in _cities() if any(key.startswith(typed) for key in city.keys)]
    # The spelling as typed before its variants: "जम्म" is Jammu before Jamshedpur.
    starts.sort(key=lambda city: not any(name.startswith(query.strip()) for name in city.hindi))
    later = [
        city
        for city in _cities()
        if city not in starts and any(key.startswith(typed) for key in city.later_keys)
    ]
    cities = tuple((starts + later)[:limit])
    return HindiMatch(cities, False) if cities else None


def _region(text: str) -> str | None:
    """The English name of the state or country typed after a city.

    Empty when nothing, or only the start of one, was typed; None when it is something else."""
    typed = _key(text)
    if not typed or not _DEVANAGARI.search(text):
        return text  # "दिल्ली, India"
    regions = _regions()
    if typed in regions:
        return regions[typed]
    return "" if any(key.startswith(typed) for key in regions) else None


def _starts(text: str) -> tuple[str, ...]:
    """The keys a name being typed may start with: "मुम्" can become मुम्बई, "जम्" जम्मू."""
    key = _key(text)
    if key and re.search("[ङञणनम]\u094d$", text):
        return (key, f"{key[:-1]}\u0902")
    return (key,) if key else ()


def _key(text: str) -> str:
    """One form for the common spellings of a name, without spaces."""
    plain = _NUKTA_AND_JOINERS.sub("", unicodedata.normalize("NFD", text))
    plain = _NASAL.sub("\u0902", plain).translate(_ONE_SPELLING)
    plain = _DOUBLED_BREATHY.sub("", _DOUBLED.sub("", plain))
    # A half-typed letter ("दिल्") and a silent end ("तिरुवनन्तपुरम्").
    plain = plain.removesuffix("\u094d")
    return "".join(char for char in plain if unicodedata.category(char)[0] in "LMN").casefold()


@lru_cache(maxsize=1)
def _cities() -> tuple[HindiCity, ...]:
    return tuple(
        HindiCity(
            name=entry["name"],
            state=entry["state"],
            hindi=tuple(names),
            keys=tuple(dict.fromkeys(_key(name) for name in names)),
            later_keys=tuple(
                dict.fromkeys(
                    _key("".join(words[start:]))
                    for words in (re.split(r"[\s\-]+", name) for name in names)
                    for start in range(1, len(words))
                )
            ),
        )
        for entry in _data()["cities"]
        for names in ([name for listed in entry["hindi"].values() for name in listed],)
    )


@lru_cache(maxsize=1)
def _regions() -> dict[str, str]:
    regions = {_key(name): "India" for name in _COUNTRY}
    for english, names in _data()["states"].items():
        regions.update({_key(name): english for name in names})
    return regions


@lru_cache(maxsize=1)
def _data() -> dict[str, Any]:
    data: dict[str, Any] = json.loads(_FILE.read_text("utf-8"))
    return data
