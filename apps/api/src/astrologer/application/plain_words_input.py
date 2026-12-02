"""NEXT-EXPLAIN-01: the closed input of the "In plain words" explainer.

Built only from the finished deterministic answer and the calculated D1 chart:

* the answer's sentences (consultation sections, or the natal answer's lines), with the fact
  and rule ids they already carry;
* its evidence items (placement, reviewed statement, dignity line, source locator);
* calculated derivation steps (Lagna, house sign, its lord, the lord's placement; the start
  and order of the Vimshottari Dashas named in the answer), computed here by code from the
  chart's derived facts, never by a language model;
* the timing status and the limits;
* provisional items, only when the request asked for them, without their justification
  (the review-pack material stays out);
* the fixed glossary.

Never included: the question text, birth details, held text (the held notices and every item
whose wording is held), source verses, draft translations or any other review-pack content.
"""

import re
from collections.abc import Mapping, Sequence
from typing import Final

from astrologer.application.domain_pipeline import DomainConfig
from astrologer.astrology.chart import Chart, Nakshatra
from astrologer.astrology.dasha import DashaLord, lord_for_nakshatra
from astrologer.composition.children_guard import CHILD_HELD_NOTICE, SOURCE_HELD_NOTICE
from astrologer.composition.models import DetailedComposedAnswer
from astrologer.composition.plain_words import (
    NEGATED,
    PLANETS,
    PacketItem,
    PacketKind,
    PlainWordsPacket,
    lord_houses,
)
from astrologer.knowledge.glossary import Glossary
from astrologer.knowledge.provisional import HELD_STATEMENT

_HELD: Final = (CHILD_HELD_NOTICE, SOURCE_HELD_NOTICE, HELD_STATEMENT)
_SENTENCE: Final = re.compile(r"(?<=[.!?])\s+")
_MAHADASHA: Final = re.compile(rf"\b({'|'.join(PLANETS)})\s+Mahadasha\b", re.I)


def _held(text: str) -> bool:
    return any(notice in text for notice in _HELD)


def _ordinal(number: int) -> str:
    suffix = (
        "th" if 10 <= number % 100 <= 20 else {1: "st", 2: "nd", 3: "rd"}.get(number % 10, "th")
    )
    return f"{number}{suffix}"


def _title(value: str) -> str:
    return value.replace("_", " ").title()


class _Items:
    def __init__(self) -> None:
        self.items: list[PacketItem] = []
        self._counts: dict[str, int] = {}
        self._texts: set[tuple[PacketKind, str]] = set()

    def add(
        self,
        prefix: str,
        kind: PacketKind,
        text: str,
        *,
        label: str | None = None,
        evidence_item_ids: Sequence[str] = (),
        fact_ids: Sequence[str] = (),
        rule_ids: Sequence[str] = (),
    ) -> None:
        text = " ".join(text.split())
        if not text or _held(text) or (kind, text) in self._texts:
            return
        self._texts.add((kind, text))
        self._counts[prefix] = self._counts.get(prefix, 0) + 1
        self.items.append(
            PacketItem(
                id=f"{prefix}{self._counts[prefix]}",
                kind=kind,
                label=label,
                text=text,
                evidence_item_ids=tuple(evidence_item_ids),
                fact_ids=tuple(fact_ids),
                rule_ids=tuple(rule_ids),
            )
        )


def build_plain_words_packet(
    answer: DetailedComposedAnswer,
    *,
    chart: Chart,
    facts: Mapping[str, object],
    domain: str,
    config: DomainConfig | None,
    include_provisional: bool,
    glossary: Glossary,
) -> PlainWordsPacket | None:
    """The explainer's packet for ``answer``, or None when nothing is left to explain."""
    items = _Items()
    _answer_sentences(items, answer)
    for evidence_id, item in zip(
        answer.referenced_evidence_item_ids, answer.evidence, strict=False
    ):
        if _held(item.reviewed_statement):
            continue
        parts = [item.placement_explanation, item.reviewed_statement]
        if item.lord_dignity:
            parts.append(item.lord_dignity)
        parts.append(f"Source: {item.source_work}, {item.source_section}")
        items.add(
            "E",
            "evidence",
            " ".join(parts),
            label="Supporting" if item.weight == "secondary" else "Reviewed rule",
            evidence_item_ids=(evidence_id,),
        )
    if not items.items:
        return None
    answer_text = " ".join(item.text for item in items.items)
    _derivation(items, chart, facts, config, answer_text)
    timing_status = None
    if answer.timing is not None:
        timing_status = answer.timing.status
        items.add("T", "timing", f"Timing status: {answer.timing.status}. {answer.timing.message}")
    for limitation in answer.limitations:
        items.add("L", "limit", limitation)
    if include_provisional:
        for provisional in answer.provisional_interpretations:
            if provisional.wording_held or _held(provisional.statement):
                continue
            items.add(
                "V",
                "provisional",
                f"{provisional.placement_explanation} {provisional.statement}",
                label=provisional.badge,
                fact_ids=provisional.fact_ids,
                rule_ids=(f"{provisional.rule_id}@{provisional.rule_version}",),
            )
    for entry in glossary.entries:
        items.items.append(
            PacketItem(id=entry.cite_id, kind="glossary", label=entry.term, text=entry.text)
        )
    return PlainWordsPacket(
        domain=domain,
        timing_status=timing_status,
        include_provisional=include_provisional,
        items=tuple(items.items),
        timing_match_ids=_timing_match_ids(items.items),
    )


_TIMING_APPLIES: Final = re.compile(
    r"\breviewed (?:\w+ )?timing (?:indication|rule|window)s?\b.*"
    r"\b(?:appl(?:y|ies)|match(?:es|ed)?)\b",
    re.I,
)


def _timing_match_ids(items: Sequence[PacketItem]) -> tuple[str, ...]:
    """The items that say a reviewed timing indication applies: the timing status when it is
    MATCH, and answer sentences saying so (a negated sentence never counts)."""
    ids = []
    for item in items:
        if item.kind == "timing" and item.text.startswith("Timing status: MATCH"):
            ids.append(item.id)
        elif (
            item.kind == "section"
            and _TIMING_APPLIES.search(item.text)
            and not NEGATED.search(item.text)
        ):
            ids.append(item.id)
    return tuple(ids)


def _answer_sentences(items: _Items, answer: DetailedComposedAnswer) -> None:
    for section in answer.consultation_sections:
        if _held(section.text):
            continue
        if section.synthesis_sentences:
            for sentence in section.synthesis_sentences:
                items.add(
                    "S",
                    "section",
                    sentence.text,
                    label=section.kind,
                    fact_ids=sentence.fact_ids,
                    rule_ids=sentence.rule_ids,
                )
        elif section.fact_sentences:
            for fact_sentence in section.fact_sentences:
                items.add(
                    "S",
                    "section",
                    fact_sentence.text,
                    label=section.kind,
                    fact_ids=fact_sentence.fact_ids,
                    rule_ids=section.interpretation_rule_ids,
                )
            if section.framing:
                items.add("S", "section", section.framing, label=section.kind)
        else:
            for line in _SENTENCE.split(section.text):
                items.add(
                    "S",
                    "section",
                    line,
                    label=section.kind,
                    rule_ids=section.interpretation_rule_ids,
                )
    if answer.career_comparison is not None:
        for comparison in answer.career_comparison.sentences():
            items.add(
                "S",
                "section",
                comparison.text,
                label="comparison",
                fact_ids=comparison.fact_ids,
                rule_ids=comparison.rule_ids,
            )
    if not answer.consultation_sections and answer.career_comparison is None:
        for line in _SENTENCE.split(answer.answer):
            items.add("S", "section", line, label="direct")
        for line in answer.why_it_applies:
            items.add("S", "section", line, label="why")
        for line in answer.reviewed_interpretations:
            items.add("S", "section", line, label="natal")


def _derivation(
    items: _Items,
    chart: Chart,
    facts: Mapping[str, object],
    config: DomainConfig | None,
    answer_text: str,
) -> None:
    """Calculated steps behind the answer's facts, one statement per item (code, not LLM)."""
    planets = {planet.body.value: planet for planet in chart.planets}
    lagna = _title(chart.ascendant.sign.value)
    items.add("D", "derivation", f"Your Lagna is {lagna}.", fact_ids=("jyotish.d1.house.1.sign",))
    items.add(
        "D", "derivation", f"Your 1st house is {lagna}.", fact_ids=("jyotish.d1.house.1.sign",)
    )
    houses = list(dict.fromkeys((*(config.houses if config else ()), *lord_houses(answer_text))))
    for number in houses:
        sign = facts.get(f"jyotish.d1.house.{number}.sign")
        lord = facts.get(f"jyotish.d1.house.{number}.lord")
        if not isinstance(sign, str) or not isinstance(lord, str) or lord not in planets:
            continue
        nth = _ordinal(number)
        sign_ids = (f"jyotish.d1.house.{number}.sign",)
        lord_ids = (f"jyotish.d1.house.{number}.lord",)
        placed = planets[lord]
        place_ids = (f"jyotish.d1.planet.{lord}.placement_house",)
        if number != 1:
            items.add("D", "derivation", f"Your {nth} house is {_title(sign)}.", fact_ids=sign_ids)
        items.add(
            "D", "derivation", f"{_title(sign)} is ruled by {_title(lord)}.", fact_ids=lord_ids
        )
        items.add("D", "derivation", f"{_title(lord)} is your {nth} lord.", fact_ids=lord_ids)
        where = f"{_title(placed.sign.value)}, your {_ordinal(placed.house_number)} house"
        house = f"your {_ordinal(placed.house_number)} house"
        items.add("D", "derivation", f"Your {nth} lord is in {where}.", fact_ids=place_ids)
        items.add("D", "derivation", f"Your {nth} lord is in {house}.", fact_ids=place_ids)
        items.add("D", "derivation", f"{_title(lord)} is in {where}.", fact_ids=place_ids)
    for karaka in config.karakas if config else ():
        planet = planets.get(karaka)
        if planet is None or not re.search(rf"\b{karaka}\b", answer_text, re.I):
            continue
        where = f"{_title(planet.sign.value)}, your {_ordinal(planet.house_number)} house"
        items.add(
            "D",
            "derivation",
            f"{_title(karaka)} is in {where}.",
            fact_ids=(f"jyotish.d1.planet.{karaka}.placement_house",),
        )
    mahadashas = list(dict.fromkeys(match.lower() for match in _MAHADASHA.findall(answer_text)))
    moon = planets.get("moon")
    if not mahadashas or moon is None:
        return
    nakshatra: Nakshatra = moon.nakshatra.nakshatra
    first = lord_for_nakshatra(nakshatra).value
    items.add("D", "derivation", f"At birth the Moon was in {_title(nakshatra.value)} nakshatra.")
    items.add("D", "derivation", f"The lord of {_title(nakshatra.value)} is {_title(first)}.")
    items.add(
        "D", "derivation", f"So your Vimshottari sequence began with the {_title(first)} Mahadasha."
    )
    order = [lord.value for lord in DashaLord]
    items.add(
        "D",
        "derivation",
        "The Mahadashas then follow the fixed order "
        + ", ".join(_title(lord) for lord in order)
        + ", and repeat.",
    )
    for lord in mahadashas:
        if lord not in order:
            continue
        start = order.index(lord)
        cycle = order[start:] + order[:start]
        items.add(
            "D",
            "derivation",
            f"Inside the {_title(lord)} Mahadasha the Antardashas run in the same order, starting "
            f"with {_title(lord)}: " + ", ".join(_title(name) for name in cycle) + ".",
        )
