"""NEXT-V184: the Hindi replies of release 1.8.3, for the replays of the v62 and earlier baselines:
the names in the match tables, the yogas' names in two lines and the place's time zone as
quotations, and the totals, the tables' citations and the verses' places in English."""

import re
from typing import Final

import pytest

# The Hindi lines NEXT-V184 added, by the start of their English.
ADDED: Final = (
    "Total: {NUM} of {NUM} points.",
    "No classical text named.",
    "The Maitreya software's implementation; no classical",
    "A Sanskrit verse numbered {NUM}",
    "Sanskrit verses numbered {NUM} and {NUM}",
    "Verses numbered {NUM} and {NUM}; the page",
    "{Q}, verse {NUM}; PDF p. {NUM} (printed p. {NUM})",
    "{Q}, verses {NUM}-{NUM}; PDF p. {NUM} (printed p. {NUM})",
    "{Q}, verses {NUM}-{NUM}; PDF pp. {NUM}-{NUM} (printed pp. {NUM}-{NUM})",
    "Ch. {NUM}, verses {NUM}-{NUM} (Ruchaka)",
    "Chapter {NUM} (Maharajayogas)",
)


def added() -> list[str]:
    from astrologer.localization import texts_charts

    return [
        item[0]
        for item in texts_charts.TEXTS
        if item[0].startswith(ADDED) and "the table on" not in item[0]
    ]


def _as_quotations(text: str) -> str:
    """``{G}``, ``{K}``, ``{TZ}`` and the yogas' names as the ``{Q}`` they were."""
    text = text.replace("condition of {YL}.", "condition of {Q} yoga.")
    text = text.replace("{YL1} की शर्त", "{Q1} योग की शर्त")
    return re.sub(r"\{(?:G|K|TZ|YL)(\d*)\}", r"{Q\1}", text)


def restore(monkeypatch: pytest.MonkeyPatch) -> None:
    from astrologer.localization import catalogue, localize, texts_charts
    from astrologer.localization.patterns import compile_entry

    new = set(added())
    yogas = ("Its own or exaltation sign in a kendra", "Every step this condition needs")
    old = [
        compile_entry("charts", _as_quotations(item[0]), _as_quotations(item[1]))
        for item in texts_charts.TEXTS
        if item[0] not in new
        and (re.search(r"\{(?:G|K|TZ)\}", item[0]) or item[0].startswith(yogas))
    ]
    by_position = iter(old)
    entries = []
    for area, texts in catalogue.AREAS:
        compiled = [e for e in catalogue.CATALOGUE if e.area == area]
        assert len(compiled) == len(texts)
        for item, entry in zip(texts, compiled, strict=True):
            if area == "charts" and item[0] in new:
                continue
            moved = area == "charts" and (
                re.search(r"\{(?:G|K|TZ)\}", item[0]) or item[0].startswith(yogas)
            )
            entries.append(next(by_position) if moved else entry)
    monkeypatch.setattr(catalogue, "CATALOGUE", tuple(entries))
    monkeypatch.setattr(localize, "_INDEX", localize._Index(tuple(entries)))
    monkeypatch.setattr(localize, "_TERSE_KEYS", frozenset())
    monkeypatch.setattr(localize, "_LINE_OR_IDS", frozenset())
