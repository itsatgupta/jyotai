"""NEXT-V160: "Your house lords": the lord of each house, the house it is in, and its reading.

Every value is a calculated D1 fact (``jyotish.d1.house_lord.N.placement_house``); the readings are
the approved ones of ``knowledge.house_lords``: those the app already had, unchanged and with their
own label, and the new ones.  Nothing is chosen, ranked or predicted here, and no language model is
involved.  A placement with no reading (its verse is held, or the edition prints none) says only
that no reading is approved: why it is held is in the owner's sheet, never beside the placement.
"""

import logging
from collections.abc import Collection, Mapping
from typing import Final

from astrologer.application.in_short import house_lords_in_short
from astrologer.application.plain_words_panel import PlainWordsPanel
from astrologer.application.provisional import provisional_interpretations
from astrologer.application.review_types import rule_review_types
from astrologer.astrology.chart import Chart
from astrologer.astrology.derived_facts import DerivedFactsEngine
from astrologer.composition.children_guard import child_wording_violation
from astrologer.composition.fear_guard import fear_sweep_violation
from astrologer.composition.house_lord_models import HouseLordShown, HouseLordsResponse
from astrologer.composition.no_repeat import say_once
from astrologer.composition.texts_say_models import TextsSayItem
from astrologer.knowledge.general_approval import active_general_approvals
from astrologer.knowledge.house_lords import active_house_lords, new_readings
from astrologer.knowledge.owner_approval import reading_label
from astrologer.knowledge.plain_words_paraphrases import rule_catalogue, statement_sha256
from astrologer.knowledge.provisional_pack_v7 import ACTIVE_PROVISIONAL_CORPUS
from astrologer.knowledge.signification_admit02_v1 import ACTIVE_SIGNIFICATION_CORPUS

_LOGGER = logging.getLogger(__name__)

LEAD: Final = (
    "Each house of your birth chart has a lord: the planet that rules the sign in it. Here is the "
    "house each lord is in, and what the classical text describes for that placement."
)
NOTE: Final = (
    "The readings come from the chapter of the Brihat Parashara Hora Shastra on the results of the "
    "house lords. Each one gives part of its verse in plain words. The chapter adds that such "
    "results depend on how strong the planets are."
)
HEADING: Final = "Your {lord} lord, {planet}, is in the {house} house."
NO_READING: Final = "No approved reading"


def _ordinal(number: int) -> str:
    return f"{number}{ {1: 'st', 2: 'nd', 3: 'rd'}.get(number, 'th') }"


def d1_facts(chart: Chart) -> dict[str, object]:
    return {fact.fact_id: fact.value for fact in DerivedFactsEngine().calculate(chart).facts}


def placement(facts: Mapping[str, object], lord: int) -> tuple[str, int] | None:
    """The planet that rules the house and the house it is in, from the chart's own facts."""
    planet = facts.get(f"jyotish.d1.house.{lord}.lord")
    house = facts.get(f"jyotish.d1.house_lord.{lord}.placement_house")
    if not isinstance(planet, str) or not isinstance(house, int):
        return None
    return planet, house


def lord_heading(lord: int, planet: str, house: int) -> str:
    return HEADING.format(lord=_ordinal(lord), planet=planet.title(), house=_ordinal(house))


def _reused(
    rule_ids: Collection[str], facts: Mapping[str, object], panel: PlainWordsPanel
) -> list[TextsSayItem]:
    """The readings the app already has for the placement, in the words and with the label the
    answers show them with."""
    items: list[TextsSayItem] = []
    labels = {
        item.rule_id: item for item in rule_review_types(rule_ids, ACTIVE_SIGNIFICATION_CORPUS)
    }
    for rule in rule_catalogue():
        if rule.rule_id not in rule_ids or rule.rule_id not in labels:
            continue
        record = panel.approved.get(rule.statement_sha256)
        items.append(
            TextsSayItem(
                kind="rule",
                reading_id=rule.rule_id,
                text=rule.statement if record is None else record.text,
                label=labels[rule.rule_id].review_type,
                reviewed_on=labels[rule.rule_id].reviewed_on,
            )
        )
    domains = {
        rule.domain.value for rule in ACTIVE_PROVISIONAL_CORPUS.rules if rule.rule_id in rule_ids
    }
    for domain in sorted(domains):
        for item in provisional_interpretations(
            ACTIVE_PROVISIONAL_CORPUS, facts, domain, active_general_approvals(), False
        ):
            if item.rule_id not in rule_ids or item.wording_held:
                continue
            record = panel.approved.get(statement_sha256(item.statement))
            items.append(
                TextsSayItem(
                    kind="reading",
                    reading_id=item.rule_id,
                    text=item.statement if record is None else record.text,
                    label=item.badge,
                    reviewed_on=item.reviewed_on,
                )
            )
    return items


def lord_readings(
    facts: Mapping[str, object], lord: int, panel: PlainWordsPanel
) -> tuple[TextsSayItem, ...]:
    """Every approved reading of the lord's placement, each through the guards once more."""
    placed = placement(facts, lord)
    if placed is None:
        return ()
    house = placed[1]
    if (new := new_readings().get((lord, house))) is not None:
        items = [
            TextsSayItem(
                kind="house_lord",
                reading_id=new.reading_id,
                text=new.english or "",
                label=reading_label(new.status),
            )
        ]
    else:
        record = active_house_lords().at(lord, house)
        items = _reused(record.reuses, facts, panel) if record.reuses else []
    kept = []
    for item in items:
        problem = fear_sweep_violation(item.text) or child_wording_violation(item.text)
        if problem is not None:
            _LOGGER.error("house_lord_reading_dropped reading=%s", item.reading_id)
            continue
        kept.append(item)
    return tuple(kept)


def build_house_lords(chart: Chart, panel: PlainWordsPanel) -> HouseLordsResponse:
    """The twelve lords in house order; a sentence two readings share is said with the first."""
    facts = d1_facts(chart)
    found = []
    for lord in range(1, 13):
        placed = placement(facts, lord)
        if placed is None:
            raise ValueError(f"the chart has no lord for house {lord}")
        found.append((lord, *placed, lord_readings(facts, lord, panel)))
    texts = iter(say_once([item.text for *_, items in found for item in items]))
    lords = []
    for lord, planet, house, items in found:
        said = [item.model_copy(update={"text": text}) for item in items if (text := next(texts))]
        lords.append(
            HouseLordShown(
                house=lord,
                planet=planet,
                placement_house=house,
                heading=lord_heading(lord, planet, house),
                readings=tuple(said),
                note=None if said else NO_READING,
            )
        )
    return HouseLordsResponse(
        readings_release=active_house_lords().release_id,
        in_short=house_lords_in_short([lord.readings for lord in lords]),
        lead=LEAD,
        note=NOTE,
        lords=tuple(lords),
    )
