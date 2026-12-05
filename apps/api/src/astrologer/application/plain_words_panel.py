"""NEXT-PLAINWORDS-01: the deterministic "In plain words" panel (no language model at runtime).

Design: ``docs/review/pre-approved-plain-words.md``.  Under every domain answer the panel
explains, from code and fixed templates only, what the answer already contains:

1. **How the chart facts are worked out**: the Lagna, then for each house the answer is about
   its sign, the sign's ruler (the house lord) and where that lord is placed; then the
   domain's kārakas the answer names.  Each step is stated once: the Lagna is never restated
   as "your 1st house", a planet's placement is given once even when it rules two houses or is
   also a kāraka.
2. **The Dasha walkthrough**: the Moon's birth nakshatra and its lord, which Mahadasha the
   Vimshottari sequence began with, the fixed order, the Mahadasha and Antardasha running on
   the answer's date, and the other periods the answer names, each with its dates.
3. **Rules in plain words**: for each reviewed or timing rule the answer shows whose
   paraphrase the project owner approved, the admitted text verbatim, then the paraphrase
   with its label ("owner-approved, not independently certified").  A rule without an
   approved paraphrase gets nothing.
4. **Terms**: at most three glossary entries, the domain's own terms first (the house lord,
   the kāraka, the D9 for marriage), then the answer's Dasha and rule terms, then generic ones.
5. **A timing note** in plain words (never a status code such as "NO_MATCH").
6. **Provisional items** (only with the provisional toggle on): each provisional rule the
   answer shows with an approved paraphrase, with its own badge.

Every value (sign, planet, house, nakshatra, date) comes from the calculated chart, the Dasha
engine or the finished answer; nothing is interpreted.  The panel fills the same
``PlainWordsExplanation`` contract as the live explainer, with model "none".
"""

import hashlib
import re
from collections.abc import Mapping, Sequence
from datetime import datetime, timedelta
from typing import Final

from astrologer.application.domain_pipeline import DomainConfig
from astrologer.application.plain_words_input import build_plain_words_packet
from astrologer.astrology.chart import Chart
from astrologer.astrology.dasha import DashaChain, DashaLord, lord_for_nakshatra
from astrologer.composition.models import (
    DETERMINISTIC_EXPLAINER_VERSION,
    DETERMINISTIC_TEMPLATE_VERSION,
    DetailedComposedAnswer,
    PlainWordsExplanation,
    PlainWordsParagraph,
)
from astrologer.composition.plain_words import PlainWordsPacket, _alias_in, lord_houses
from astrologer.knowledge.glossary import Glossary, GlossaryEntry, active_glossary
from astrologer.knowledge.plain_words_paraphrases import (
    ParaphraseCorpus,
    ParaphraseRecord,
    active_paraphrase_corpus,
    approved_paraphrases,
    statement_sha256,
)

PANEL_PROVIDER_ID: Final = "jyotai-deterministic"
MAX_TERMS: Final = 3

# Glossary entries by relevance: the domain's own terms first, then the answer's Dasha and
# rule terms, then generic method terms.  An entry is chosen only when the answer or the
# panel's walkthrough uses its term.
_DOMAIN_TERMS: Final[Mapping[str, tuple[str, ...]]] = {
    "career": ("house_lord",),
    "marriage": ("house_lord", "karaka", "d9", "vargottama"),
    "wealth": ("house_lord", "karaka"),
    "property": ("house_lord", "karaka"),
    "children": ("house_lord", "karaka"),
    "education": ("house_lord", "karaka"),
}
_OTHER_DOMAIN_TERMS: Final = ("house_lord", "reviewed_rule")
_ANSWER_TERMS: Final = (
    "mahadasha",
    "antardasha",
    "reviewed_rule",
    "dignity",
    "period_themes",
    "primary_secondary",
    "calculated_link",
    "provisional",
    "d9",
    "vargottama",
    "aspect",
    "retrograde",
)
_GENERIC_TERMS: Final = (
    "lagna",
    "house",
    "placement",
    "nakshatra",
    "vimshottari",
    "d1",
    "sidereal_lahiri",
)
# Never chosen: "calculated_fact" (until glossary v2 it spoke of "the AI that writes this
# explanation"; reworded on the owner's instruction, NEXT-PLAINWORDS-02, and kept out of the
# panel until the owner approves the glossary and decides) and "no_date_or_ranking" (said by the
# timing note itself).
_NOT_IN_PANEL: Final = frozenset({"calculated_fact", "no_date_or_ranking"})

# How a domain is named in the timing note.
_DOMAIN_NAMES: Final[Mapping[str, str]] = {
    "general": "an overall reading",
    "travel": "residence away from the birthplace",
    "friends": "friendships",
}
_FIXED_ORDER: Final = ", ".join(lord.value.title() for lord in DashaLord)

# Fixed texts (owner sign-off: docs/review/plain-words-review.md, "Panel texts").
LAGNA_SENTENCE: Final = (
    "Your Lagna, the sign rising in the east at your birth, is {lagna}; your houses are "
    "counted from it, one whole sign per house."
)
DASHA_START_SENTENCE: Final = (
    "Your Dasha periods start from the Moon: at your birth it was in {nakshatra} nakshatra, "
    "whose lord is {lord}, so your Vimshottari sequence began with the {first} Mahadasha."
)
DASHA_ORDER_SENTENCE: Final = (
    f"The Mahadashas then follow a fixed order, {_FIXED_ORDER}, and the order repeats; "
    "inside each Mahadasha the Antardashas follow the same order, starting with the "
    "Mahadasha's own planet."
)
RUNNING_SENTENCE: Final = (
    "On {date}, the date of this answer, {mahadasha} is running, and inside it {antardasha}."
)
# Part C, C14-C16 (owner's change, 2026-12-04): the paraphrase line no longer quotes the
# statement, which the answer shows just above (template v2; v1 read 'The reviewed rule above
# reads: "{statement}" In plain words ({label}): {text}').
RULE_LEAD: Final = "In plain words, the reviewed rule above means ({label}): {text}"
TIMING_RULE_LEAD: Final = "In plain words, the reviewed timing rule above means ({label}): {text}"
PROVISIONAL_LEAD: Final = "In plain words, the provisional item above means ({label}): {text}"
TIMING_NOTES: Final[Mapping[str, str]] = {
    "comparison": (
        "JyotAI has no reviewed method for ranking periods, so the two years are set side by "
        "side and neither is put above the other. The Dasha dates shown are calculated "
        "periods, not dates of events."
    ),
    "MATCH": (
        "A reviewed timing rule matches your chart for the period shown above. Its dates are "
        "those of the calculated Dasha period the rule applies to, not the date of an event."
    ),
    "NO_MATCH": (
        "No reviewed timing rule matches your chart for this period, so the answer gives no "
        "date for an event. The Dasha dates shown are calculated periods, not dates of events."
    ),
    "UNKNOWN": (
        "The reviewed timing rules could not be checked from the chart facts available, so "
        "the answer gives no date for an event."
    ),
    "UNSUPPORTED": (
        "No reviewed method answers this kind of timing question, so the answer gives no date "
        "for an event."
    ),
    "natal": (
        "This answer reads your birth chart, not a period of time, so it gives no date. "
        "JyotAI gives a date only when a reviewed timing rule matches your chart."
    ),
    "domain_periods": (
        "No reviewed timing rule exists for {domain} yet, so the answer gives no date. The "
        "Dasha dates shown are calculated periods, not dates of events."
    ),
    "domain_natal": (
        "This answer reads your birth chart, not a period of time, so it gives no date. No "
        "reviewed timing rule exists for {domain} yet."
    ),
}


def _title(value: str) -> str:
    return value.replace("_", " ").title()


def _ordinal(number: int) -> str:
    suffix = (
        "th" if 10 <= number % 100 <= 20 else {1: "st", 2: "nd", 3: "rd"}.get(number % 10, "th")
    )
    return f"{number}{suffix}"


def _planet(name: str) -> str:
    """ "Jupiter"; "the Sun" and "the Moon" (a sentence start is capitalised by the caller)."""
    title = _title(name)
    return f"the {title}" if name in {"sun", "moon"} else title


def _capital(text: str) -> str:
    return text[:1].upper() + text[1:]


def _date(value: datetime) -> str:
    return f"{value.day} {value.strftime('%b %Y')}"


def _join(items: Sequence[str]) -> str:
    if len(items) <= 1:
        return "".join(items)
    return "; ".join(items[:-1]) + "; and " + items[-1]


class _Paragraph:
    """Sentences and their citations, collected while a paragraph is written."""

    def __init__(self) -> None:
        self.sentences: list[str] = []
        self.cites: list[str] = []
        self.fact_ids: list[str] = []

    def add(self, sentence: str, cites: Sequence[str] = (), fact_ids: Sequence[str] = ()) -> None:
        self.sentences.append(sentence)
        self.cites.extend(cites)
        self.fact_ids.extend(fact_ids)

    def build(self, topic: str) -> PlainWordsParagraph:
        return PlainWordsParagraph.model_validate(
            {
                "topic": topic,
                "text": " ".join(self.sentences),
                "cites": tuple(dict.fromkeys(self.cites)),
                "fact_ids": tuple(dict.fromkeys(self.fact_ids)),
            }
        )


class PlainWordsPanel:
    """Builds the deterministic panel; loads the glossary and the approved paraphrases once."""

    def __init__(
        self, glossary: Glossary | None = None, paraphrases: ParaphraseCorpus | None = None
    ) -> None:
        self._glossary = glossary or active_glossary()
        self._corpus = paraphrases or active_paraphrase_corpus()
        self._approved = approved_paraphrases(self._corpus)

    @property
    def glossary(self) -> Glossary:
        return self._glossary

    @property
    def corpus(self) -> ParaphraseCorpus:
        return self._corpus

    @property
    def approved_count(self) -> int:
        return len(self._approved)

    @property
    def approved(self) -> Mapping[str, ParaphraseRecord]:
        """The owner-approved paraphrases by statement SHA-256 (NEXT-ASTRO-VIEW-01: the
        Astrologer's view reads them too)."""
        return self._approved

    def build(
        self,
        answer: DetailedComposedAnswer,
        *,
        chart: Chart,
        facts: Mapping[str, object],
        domain: str,
        config: DomainConfig | None,
        include_provisional: bool,
        active_dasha: DashaChain | None,
        as_of: datetime,
    ) -> PlainWordsExplanation | None:
        """The panel for a finished domain answer, or None when the answer has nothing to
        explain (no sentence at all)."""
        packet = build_plain_words_packet(
            answer,
            chart=chart,
            facts=facts,
            domain=domain,
            config=config,
            include_provisional=include_provisional,
            glossary=self._glossary,
        )
        if packet is None:
            return None
        answer_text = " ".join(item.text for item in packet.items if item.kind != "gloss")
        derivation = _derivation(chart, facts, config, answer_text, domain)
        dasha = _dasha(chart, packet, active_dasha, as_of)
        paragraphs = [derivation, *([dasha] if dasha is not None else [])]
        paragraphs += self._rules(answer)
        shown_text = " ".join(
            (
                answer_text,
                *(
                    item.statement
                    for item in answer.provisional_interpretations
                    if include_provisional
                ),
            )
        )
        panel_text = " ".join(paragraph.text for paragraph in paragraphs)
        # "Reviewed rule" only when the answer shows one ("No reviewed interpretation is shown"
        # also says "reviewed"); "Provisional" only when a provisional item is shown.
        shows_rule = bool(answer.evidence) or (
            answer.timing is not None and answer.timing.status == "MATCH"
        )
        shows_provisional = include_provisional and bool(answer.provisional_interpretations)
        skip = {
            *(() if shows_rule else ("reviewed_rule",)),
            *(() if shows_provisional else ("provisional",)),
        }
        paragraphs += self._terms(domain, shown_text, panel_text, skip)
        paragraphs.append(_timing_note(answer, domain, packet))
        if include_provisional:
            paragraphs += self._provisional(answer)
        digest = hashlib.sha256(
            "|".join(
                (
                    packet.content_sha256(),
                    self._corpus.content_sha256(),
                    DETERMINISTIC_TEMPLATE_VERSION,
                )
            ).encode()
        ).hexdigest()
        return PlainWordsExplanation(
            explainer_version=DETERMINISTIC_EXPLAINER_VERSION,
            prompt_version="none",
            validator_version="none",
            packet_version=packet.packet_version,
            template_version=DETERMINISTIC_TEMPLATE_VERSION,
            paraphrase_corpus=self._corpus.release_id,
            glossary_id=self._glossary.glossary_id,
            glossary_version=self._glossary.version,
            glossary_status=self._glossary.status,
            glossary_owner_approved=self._glossary.approvals.project_owner == "approved",
            provider_id=PANEL_PROVIDER_ID,
            model_id="none",
            input_sha256=digest,
            latency_ms=0,
            paragraphs=tuple(paragraphs),
        )

    def _approved_for(self, statement: str) -> ParaphraseRecord | None:
        return self._approved.get(statement_sha256(statement))

    def _rules(self, answer: DetailedComposedAnswer) -> list[PlainWordsParagraph]:
        paragraphs: list[PlainWordsParagraph] = []
        seen: set[str] = set()
        shown: list[tuple[str, str]] = [
            (RULE_LEAD, item.reviewed_statement) for item in answer.evidence
        ]
        if answer.timing is not None and answer.timing.status == "MATCH":
            shown += [
                (TIMING_RULE_LEAD, window.reviewed_statement) for window in answer.timing.windows
            ]
        for lead, statement in shown:
            record = self._approved_for(statement)
            if record is None or record.rule_id in seen:
                continue
            seen.add(record.rule_id)
            paragraphs.append(_rule_paragraph("rule", lead, statement, record))
        return paragraphs

    def _provisional(self, answer: DetailedComposedAnswer) -> list[PlainWordsParagraph]:
        paragraphs: list[PlainWordsParagraph] = []
        for item in answer.provisional_interpretations:
            if item.kind != "rule" or item.wording_held:
                continue
            record = self._approved_for(item.statement)
            if record is None or record.kind != "provisional":
                continue
            paragraph = _rule_paragraph("provisional", PROVISIONAL_LEAD, item.statement, record)
            paragraphs.append(
                paragraph.model_copy(update={"provisional": True, "badge": item.badge})
            )
        return paragraphs

    def _terms(
        self, domain: str, shown: str, panel: str, skip: set[str]
    ) -> list[PlainWordsParagraph]:
        """At most three entries: the domain's own terms (used in the answer or the panel),
        then the other terms the answer itself uses, then those only the panel's walkthrough
        uses."""
        shown_lower, panel_lower = shown.lower(), panel.lower()
        either = f"{shown_lower} {panel_lower}"
        head = _DOMAIN_TERMS.get(domain, _OTHER_DOMAIN_TERMS)
        rest = (*_ANSWER_TERMS, *_GENERIC_TERMS)
        passes = ((head, either), (rest, shown_lower), (rest, panel_lower))
        chosen: dict[str, GlossaryEntry] = {}
        for entry_ids, text in passes:
            for entry_id in entry_ids:
                entry = self._glossary.entry(entry_id)
                if entry is None or entry_id in _NOT_IN_PANEL | skip or entry_id in chosen:
                    continue
                if any(_alias_in(alias.lower(), text) for alias in entry.aliases):
                    chosen[entry_id] = entry
        return [
            PlainWordsParagraph(
                topic="term",
                text=f"{entry.term}: {entry.text}",
                cites=(f"gloss:{entry.id}",),
                glossary_ids=(entry.id,),
            )
            for entry in list(chosen.values())[:MAX_TERMS]
        ]


def _rule_paragraph(
    topic: str, lead: str, statement: str, record: ParaphraseRecord
) -> PlainWordsParagraph:
    return PlainWordsParagraph.model_validate(
        {
            "topic": topic,
            "text": lead.format(statement=statement, label=record.label, text=record.text),
            "cites": (f"paraphrase:{record.rule_id}",),
            "rule_ids": (f"{record.rule_id}@{record.rule_version}",),
        }
    )


def _derivation(
    chart: Chart,
    facts: Mapping[str, object],
    config: DomainConfig | None,
    answer_text: str,
    domain: str,
) -> PlainWordsParagraph:
    """Lagna -> house -> sign -> lord -> placement, each step once: a house's sign is stated
    once (the Lagna is the 1st house's; a placement "in Leo, your 6th house" states the 6th
    house's sign too), a planet's placement once, and a planet that rules two of the houses,
    or is also the kāraka, is not placed again."""
    planets = {planet.body.value: planet for planet in chart.planets}
    paragraph = _Paragraph()
    lagna = _title(chart.ascendant.sign.value)
    paragraph.add(LAGNA_SENTENCE.format(lagna=lagna), ("fact:lagna",), ("jyotish.d1.house.1.sign",))
    known: dict[int, str] = {1: lagna}  # house -> its sign, once stated
    placed: set[str] = set()
    lords: set[str] = set()

    def placement(planet: str) -> str:
        where = planets[planet]
        house = where.house_number
        placed.add(planet)
        if house in known:
            return f"your {_ordinal(house)} house"
        known[house] = _title(where.sign.value)
        return f"{known[house]}, your {_ordinal(house)} house"

    houses = list(dict.fromkeys((*(config.houses if config else ()), *lord_houses(answer_text))))
    for number in houses:
        sign = facts.get(f"jyotish.d1.house.{number}.sign")
        lord = facts.get(f"jyotish.d1.house.{number}.lord")
        if not isinstance(sign, str) or not isinstance(lord, str) or lord not in planets:
            continue
        nth = _ordinal(number)
        if number not in known:
            known[number] = _title(sign)
            paragraph.add(
                f"Your {nth} house is {_title(sign)}.",
                (f"fact:house{number}",),
                (f"jyotish.d1.house.{number}.sign",),
            )
        also = " as well" if lord in lords else ""
        paragraph.add(
            f"{_title(sign)} is ruled by {_planet(lord)}, so {_planet(lord)} is your {nth} "
            f"lord{also}.",
            (f"fact:ruler{number}", f"fact:lord{number}"),
            (f"jyotish.d1.house.{number}.lord",),
        )
        lords.add(lord)
        if lord not in placed:
            paragraph.add(
                f"{_capital(_planet(lord))} is placed in {placement(lord)}.",
                (f"fact:lord{number}_in",),
                (f"jyotish.d1.planet.{lord}.placement_house",),
            )
    karakas = [
        karaka
        for karaka in (config.karakas if config else ())
        if karaka in planets and re.search(rf"\b{karaka}\b", answer_text, re.I)
    ]
    if len(karakas) == 1:
        (karaka,) = karakas
        name = _capital(_planet(karaka))
        sentence = (
            f"{name} is also the kāraka JyotAI shows for {domain}."
            if karaka in placed
            else f"{name}, the kāraka JyotAI shows for {domain}, is placed in {placement(karaka)}."
        )
        paragraph.add(
            sentence,
            (f"fact:planet_{karaka}",),
            (f"jyotish.d1.planet.{karaka}.placement_house",),
        )
    elif karakas:
        names = [_planet(karaka) for karaka in karakas]
        listed = ", ".join(names[:-1]) + " and " + names[-1]
        paragraph.add(f"The kārakas JyotAI shows for {domain} are {listed}.")
        for karaka in karakas:
            if karaka in placed:
                continue
            paragraph.add(
                f"{_capital(_planet(karaka))} is placed in {placement(karaka)}.",
                (f"fact:planet_{karaka}",),
                (f"jyotish.d1.planet.{karaka}.placement_house",),
            )
    return paragraph.build("derivation")


# "the Venus Antardasha in the Mercury Mahadasha (5 Sep 2027 to 6 Jul 2030)", "the Jupiter
# (your 7th lord) Antardasha ...", "the Mercury Mahadasha (11 Apr 2024 to 11 Apr 2041)".
_PERIOD_PHRASE: Final = re.compile(
    r"^the (?P<lord>[A-Z][a-z]+)(?: \([^)]*\))? (?P<kind>Mahadasha|Antardasha)\b.*?"
    r"\((?P<start>\d{1,2} [A-Z][a-z]{2} \d{4}) to "
)


def _period_key(phrase: str) -> tuple[str, str, str] | None:
    match = _PERIOD_PHRASE.match(phrase)
    if match is None:
        return None
    return match.group("lord").lower(), match.group("kind"), match.group("start")


def _dasha(
    chart: Chart, packet: PlainWordsPacket, active_dasha: DashaChain | None, as_of: datetime
) -> PlainWordsParagraph | None:
    """The birth nakshatra and its lord, the first Mahadasha, the fixed order, the periods
    running on the answer's date and the other periods the answer names, with dates."""
    moon = next((planet for planet in chart.planets if planet.body.value == "moon"), None)
    if moon is None:
        return None
    nakshatra = moon.nakshatra.nakshatra
    first = lord_for_nakshatra(nakshatra).value
    paragraph = _Paragraph()
    paragraph.add(
        DASHA_START_SENTENCE.format(
            nakshatra=_title(nakshatra.value), lord=_planet(first), first=_title(first)
        ),
        ("fact:moon_nakshatra", "fact:nakshatra_lord", "fact:first_mahadasha"),
    )
    paragraph.add(DASHA_ORDER_SENTENCE, ("fact:mahadasha_order",))
    running: set[tuple[str, str, str]] = set()
    if active_dasha is not None:
        zone = as_of.tzinfo
        mahadasha, antardasha = active_dasha.mahadasha, active_dasha.antardasha

        def phrase(lord: DashaLord, kind: str, start: datetime, end: datetime) -> str:
            local_start = start.astimezone(zone)
            local_end = (end - timedelta(microseconds=1)).astimezone(zone)
            running.add((lord.value, kind, _date(local_start)))
            return f"the {_title(lord.value)} {kind} ({_date(local_start)} to {_date(local_end)})"

        paragraph.add(
            RUNNING_SENTENCE.format(
                date=_date(as_of),
                mahadasha=phrase(mahadasha.lord, "Mahadasha", mahadasha.start, mahadasha.end),
                antardasha=phrase(antardasha.lord, "Antardasha", antardasha.start, antardasha.end),
            ),
            ("fact:running_mahadasha", "fact:running_antardasha"),
        )
    named = [item for item in packet.items if item.kind == "period"]
    others = [item for item in named if _period_key(item.text) not in running]
    if others:
        lead = (
            "Other periods the answer names"
            if len(others) < len(named)
            else ("Periods the answer names")
        )
        paragraph.add(
            f"{lead}: {_join([item.text for item in others])}.",
            tuple(item.id for item in others),
        )
    return paragraph.build("dasha")


def _timing_note(
    answer: DetailedComposedAnswer, domain: str, packet: PlainWordsPacket
) -> PlainWordsParagraph:
    """The answer's timing position in plain words; never a status code."""
    has_periods = any(item.kind == "period" for item in packet.items)
    name = _DOMAIN_NAMES.get(domain, domain)
    if answer.career_comparison is not None:
        text = TIMING_NOTES["comparison"]
    elif answer.timing is not None:
        text = TIMING_NOTES[answer.timing.status]
    elif domain == "career":
        text = TIMING_NOTES["natal"]
    elif has_periods:
        text = TIMING_NOTES["domain_periods"].format(domain=name)
    else:
        text = TIMING_NOTES["domain_natal"].format(domain=name)
    cites = [item.id for item in packet.items if item.label == "timing status"]
    return PlainWordsParagraph(
        topic="no_date_or_ranking",
        text=text,
        cites=(*cites, "template:timing_note"),
    )
