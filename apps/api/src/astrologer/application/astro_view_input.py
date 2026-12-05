"""NEXT-ASTRO-VIEW-01: the input of the Astrologer's view, built by code from the finished answer.

What the writer and the judge read (``composition.astro_view.AstroViewInput``):

* the deterministic panel the reader sees above the view (its paragraphs, provisional ones only
  with the toggle on), and its timing note;
* the rules the answer shows: each reviewed rule's admitted statement, each matched timing
  rule's, and (toggle on) each provisional rule's, with the owner-approved plain words where the
  owner approved them;
* references the writer cites instead of writing a value: the panel packet's calculated facts
  (``fact:lord10_in`` ...) and periods (``period:p1``), the Mahadasha and Antardasha running on
  the answer's date (``period:running_md``, ``period:running_ad``) and the date itself
  (``name:answer_date``), each period lord's houses and placement (``fact:rules_jupiter``,
  ``fact:jupiter_in``), and the names of the houses, lords and planets the input mentions
  (``name:house10`` "the 10th house", ``name:lord10`` "the 10th lord", ``name:jupiter``).

Every value comes from the calculated chart, the Dasha engine or the answer; nothing is
interpreted.  Never included: the question text, birth details, held text (every held notice and
held item) or review-pack content.  The glossary goes in the models' fixed instructions.
"""

import re
from collections.abc import Mapping, Sequence
from datetime import datetime, timedelta
from typing import Final

from astrologer.application.domain_pipeline import DomainConfig
from astrologer.application.plain_words_input import build_plain_words_packet
from astrologer.astrology.chart import Chart
from astrologer.astrology.dasha import DashaChain
from astrologer.composition.astro_view import (
    AstroViewInput,
    ViewPanelParagraph,
    ViewReference,
    ViewRule,
)
from astrologer.composition.children_guard import CHILD_HELD_NOTICE, SOURCE_HELD_NOTICE
from astrologer.composition.models import DetailedComposedAnswer, PlainWordsExplanation
from astrologer.composition.plain_words import PLANETS, _entities
from astrologer.knowledge.glossary import Glossary
from astrologer.knowledge.plain_words_paraphrases import ParaphraseRecord, statement_sha256
from astrologer.knowledge.provisional import HELD_STATEMENT

_HELD: Final = (CHILD_HELD_NOTICE, SOURCE_HELD_NOTICE, HELD_STATEMENT)
# How an area is named to the writer (as in the panel's timing note).
_AREAS: Final[Mapping[str, str]] = {
    "general": "an overall reading",
    "travel": "residence away from the birthplace",
    "friends": "friendships",
}
_PERIOD_LORDS: Final = re.compile(
    rf"\b({'|'.join(name.title() for name in PLANETS)})(?: \([^)]*\))? (?:Mahadasha|Antardasha)\b"
)


def _held(text: str) -> bool:
    return any(notice in text for notice in _HELD)


def _ordinal(number: int) -> str:
    suffix = (
        "th" if 10 <= number % 100 <= 20 else {1: "st", 2: "nd", 3: "rd"}.get(number % 10, "th")
    )
    return f"{number}{suffix}"


def _planet(name: str) -> str:
    title = name.replace("_", " ").title()
    return f"the {title}" if name in {"sun", "moon"} else title


def _date(value: datetime) -> str:
    return f"{value.day} {value.strftime('%b %Y')}"


def _join(items: Sequence[str]) -> str:
    return items[0] if len(items) == 1 else ", ".join(items[:-1]) + " and " + items[-1]


class _References:
    def __init__(self) -> None:
        self.items: dict[str, ViewReference] = {}

    def add(self, ref_id: str, kind: str, form: str, text: str) -> None:
        text = " ".join(text.split())
        if text and not _held(text) and ref_id not in self.items:
            self.items[ref_id] = ViewReference.model_validate(
                {"id": ref_id, "kind": kind, "form": form, "text": text}
            )


def build_astro_view_input(
    answer: DetailedComposedAnswer,
    panel: PlainWordsExplanation,
    *,
    chart: Chart,
    facts: Mapping[str, object],
    domain: str,
    config: DomainConfig | None,
    include_provisional: bool,
    active_dasha: DashaChain | None,
    as_of: datetime,
    glossary: Glossary,
    approved: Mapping[str, ParaphraseRecord],
) -> AstroViewInput | None:
    """The view's input for ``answer`` under ``panel``, or None when there is nothing to
    explain.  ``approved`` maps a statement's SHA-256 to its owner-approved paraphrase."""
    packet = build_plain_words_packet(
        answer,
        chart=chart,
        facts=facts,
        domain=domain,
        config=config,
        include_provisional=include_provisional,
        glossary=glossary,
    )
    if packet is None:
        return None
    refs = _References()
    rules: list[ViewRule] = []

    def rule(ref: str, kind: str, statement: str) -> None:
        if _held(statement):
            return
        record = approved.get(statement_sha256(statement))
        rules.append(
            ViewRule.model_validate(
                {
                    "ref": ref,
                    "kind": kind,
                    "statement": statement,
                    "plain_words": record.text if record is not None else None,
                }
            )
        )
        refs.add(ref, ref.split(":", 1)[0], "sentence", statement)

    for index, evidence in enumerate(answer.evidence, 1):
        rule(f"rule:r{index}", "reviewed rule", evidence.reviewed_statement)
    if answer.timing is not None and answer.timing.status == "MATCH":
        for index, window in enumerate(answer.timing.windows, 1):
            rule(f"rule:t{index}", "reviewed timing rule", window.reviewed_statement)
    if include_provisional:
        for index, provisional in enumerate(answer.provisional_interpretations, 1):
            if provisional.kind == "rule" and not provisional.wording_held:
                rule(f"prov:v{index}", "provisional item", provisional.statement)
    # The panel's calculated facts (clauses) and the periods the answer names (noun phrases).
    for item in packet.items:
        if item.kind == "fact":
            refs.add(item.id, "fact", "clause", item.text)
        elif item.kind == "period":
            refs.add(item.id, "period", "noun phrase", item.text)
    # The app's own method for the area: the houses it reads (from the domain configuration).
    if config is not None and config.houses:
        read = [_ordinal(number) for number in config.houses]
        refs.add(
            "fact:area_houses",
            "fact",
            "clause",
            f"JyotAI reads {_AREAS.get(domain, domain)} from your {_join(read)} "
            + ("house and its lord" if len(read) == 1 else "houses and their lords"),
        )
    zone = as_of.tzinfo
    refs.add("name:answer_date", "name", "noun phrase", _date(as_of))
    if active_dasha is not None:
        for ref_id, period, kind in (
            ("period:running_md", active_dasha.mahadasha, "Mahadasha"),
            ("period:running_ad", active_dasha.antardasha, "Antardasha"),
        ):
            start = period.start.astimezone(zone)
            end = (period.end - timedelta(microseconds=1)).astimezone(zone)
            refs.add(
                ref_id,
                "period",
                "noun phrase",
                f"the {period.lord.value.title()} {kind} ({_date(start)} to {_date(end)})",
            )
    # Each period lord's houses and placement, from the chart (code, not a model).
    planets = {planet.body.value: planet for planet in chart.planets}
    period_text = " ".join(
        reference.text for reference in refs.items.values() if reference.kind == "period"
    )
    for lord in dict.fromkeys(match.lower() for match in _PERIOD_LORDS.findall(period_text)):
        ruled = [
            number
            for number in range(1, 13)
            if facts.get(f"jyotish.d1.house.{number}.lord") == lord
        ]
        name = _planet(lord)
        if ruled:
            listed = _join([_ordinal(number) for number in ruled])
            noun = "house" if len(ruled) == 1 else "houses"
            refs.add(f"fact:rules_{lord}", "fact", "clause", f"{name} rules your {listed} {noun}")
        placed = planets.get(lord)
        if placed is not None:
            where = f"{placed.sign.value.title()}, your {_ordinal(placed.house_number)} house"
            refs.add(f"fact:{lord}_in", "fact", "clause", f"{name} is placed in {where}")
    # The panel the reader sees above the view.
    shown = [
        paragraph
        for paragraph in panel.paragraphs
        if include_provisional or not paragraph.provisional
    ]
    panel_paragraphs = [
        ViewPanelParagraph(
            topic=paragraph.topic, text=paragraph.text, provisional=paragraph.provisional
        )
        for paragraph in shown
        if not _held(paragraph.text)
    ]
    timing_note = next(
        (paragraph.text for paragraph in shown if paragraph.topic == "no_date_or_ranking"), ""
    )
    # Names of the houses, lords and planets the input mentions.
    texts = [paragraph.text for paragraph in panel_paragraphs]
    texts += [rule_.statement for rule_ in rules] + [r.plain_words or "" for r in rules]
    texts += [reference.text for reference in refs.items.values()]
    entities = {entity for text in texts for entity in _entities(text)}
    houses = sorted(
        {int(value) for kind, value in entities if kind in {"H", "L"}}
        | set(config.houses if config else ())
    )
    for number in houses:
        refs.add(f"name:house{number}", "name", "noun phrase", f"the {_ordinal(number)} house")
        refs.add(f"name:lord{number}", "name", "noun phrase", f"the {_ordinal(number)} lord")
    for planet in PLANETS:
        if any(value == planet for kind, value in entities if kind == "P"):
            refs.add(f"name:{planet}", "name", "noun phrase", _planet(planet))
    if not panel_paragraphs:
        return None
    return AstroViewInput(
        domain=domain,
        area=_AREAS.get(domain, domain),
        include_provisional=include_provisional,
        panel=tuple(panel_paragraphs),
        rules=tuple(rules),
        references=tuple(refs.items.values()),
        timing_note=timing_note,
    )
