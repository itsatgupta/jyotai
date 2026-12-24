"""NEXT-EXPLAIN-01/02: the closed input of the "In plain words" explainer.

Built only from the finished deterministic answer and the calculated D1 chart.  Every item
has a reference id (NEXT-EXPLAIN-02 "facts by reference"); the model writes ``{kind:id}`` and
the app renders the item's text, so each item's text is exactly what the reader will see:

* ``answer:aN``: the answer's sentences (consultation sections, or the natal answer's
  lines), with the fact and rule ids they already carry; ``answer:tN`` the timing status,
  ``answer:lN`` the limits;
* ``period:pN``: each Dasha period an answer sentence states with its dates, rendered as a
  noun phrase with those same dates ("the Jupiter Mahadasha (18 Mar 2015 to 18 Mar 2031)");
* ``rule:rN``: its evidence items (placement, reviewed statement, dignity line, source);
* ``fact:<name>``: calculated derivation steps (Lagna, house sign, its lord, the lord's
  placement; the start and order of the Vimshottari Dashas named in the answer), computed
  here by code from the chart's derived facts, never by a language model, each one clause;
* ``prov:vN``: provisional items, only when the request asked for them, without their
  justification (the review-pack material stays out);
* ``gloss:<entry>``: the fixed glossary.

NEXT-EXPLAIN-03 (``plain-words-packet-v3``, data minimisation): every item also carries a
fixed ``role`` ("the sign of your tenth house", "an Antardasha the answer names, with its
dates"), and the provider receives the references with their type and role, never the text
they render.  Exceptions (owner decision, 2026-12-02), as ``provider_text``: a reviewed or
provisional rule's statement exactly as admitted (its placement sentence, which states the
chart's house or sign, stays in the app) and the text of each glossary entry the answer uses.
Roles and reference ids hold no birth-derived value: no date, degree, sign, nakshatra, planet
placement or house position.  So a planet never appears in a fact id for being a house
lord (a lord's placement is ``lord<N>_in``; ``planet_<name>`` is kept only for the domain's
fixed kārakas) and the Antardasha order facts are numbered (``antardashas_m1``), not named
after the running Mahadasha's lord.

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
from astrologer.composition.models import (
    SHOWN_BY_DEFAULT,
    DetailedComposedAnswer,
    ProvisionalInterpretation,
)
from astrologer.composition.plain_words import (
    NEGATED,
    PLANETS,
    PacketItem,
    PacketKind,
    PlainWordsPacket,
    lord_houses,
    terms_used,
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


_NTH_WORDS: Final = (
    "first",
    "second",
    "third",
    "fourth",
    "fifth",
    "sixth",
    "seventh",
    "eighth",
    "ninth",
    "tenth",
    "eleventh",
    "twelfth",
)


def _nth_word(number: int) -> str:
    """A house ordinal in words, for roles (a role holds no digit)."""
    return _NTH_WORDS[number - 1]


# What the model is told an answer sentence is: its section, never its content.
_ANSWER_ROLES: Final[Mapping[str, str]] = {
    "direct": "a sentence of the answer's direct reply",
    "glance": "a line of the answer's at-a-glance summary",
    "why": "a sentence of the answer's 'why' section",
    "period_themes": "a line of the answer's period themes",
    "natal": "a sentence of the answer's natal context",
    "dasha": "the answer's line of calculated Dasha periods",
    "dasha_context": "a sentence on a Dasha lord's calculated relationships",
    "timing": "a sentence of the answer's reviewed timing section",
    "limit": "a limit line: what the answer does not establish",
    "chart_factors": "a sentence on the calculated chart factors",
    "periods": "a line of the answer's calculated periods",
    "timing_status": "the answer's timing line",
    "timing status": "the timing status line",
    "d9_factors": "a sentence on the calculated Navamsa factors",
    "varga_factors": "a sentence on the calculated divisional-chart factors",
    "comparison": "a sentence of the side-by-side comparison",
}
_ANSWER_ROLE: Final = "a sentence of the answer"
_RULE_ROLES: Final[Mapping[str, str]] = {
    "Supporting": (
        "a reviewed rule the answer quotes (supporting): the app shows the reader's placement, "
        "then this admitted text"
    ),
    "Reviewed rule": (
        "a reviewed rule the answer quotes: the app shows the reader's placement, then this "
        "admitted text"
    ),
}
_PROVISIONAL_ROLE: Final = (
    "a provisional item, not yet checked by the expert reviewer: the app shows the reader's "
    "placement, then this text"
)


def _period_role(phrase: str) -> str:
    """The period's type only (no lord, no date)."""
    if "Mahadasha and Antardasha" in phrase:
        return (
            "a noun phrase: a Mahadasha and its own Antardasha the answer names, with their dates"
        )
    if "Antardasha" in phrase and "Mahadasha" in phrase:
        return (
            "a noun phrase: an Antardasha the answer names and the Mahadasha it falls in, with "
            "its dates"
        )
    if "Antardasha" in phrase:
        return "a noun phrase: an Antardasha the answer names, with its dates"
    return "a noun phrase: a Mahadasha the answer names, with its dates"


_PREFIX: Final[Mapping[str, str]] = {"answer": "a", "period": "p", "rule": "r", "prov": "v"}


class _Items:
    def __init__(self) -> None:
        self.items: list[PacketItem] = []
        self._counts: dict[str, int] = {}
        self._texts: set[tuple[PacketKind, str]] = set()
        self._ids: set[str] = set()

    def add(
        self,
        kind: PacketKind,
        text: str,
        *,
        name: str | None = None,
        prefix: str | None = None,
        label: str | None = None,
        role: str = "",
        provider_text: str | None = None,
        evidence_item_ids: Sequence[str] = (),
        fact_ids: Sequence[str] = (),
        rule_ids: Sequence[str] = (),
    ) -> None:
        """Add one item; ``name`` is a fixed reference name (facts), else ``prefix`` + count.
        ``role`` is what the model is told the item is (no birth-derived value)."""
        text = " ".join(text.split())
        if not text or _held(text) or (kind, text) in self._texts:
            return
        if name is None:
            prefix = prefix or _PREFIX[kind]
            self._counts[prefix] = self._counts.get(prefix, 0) + 1
            name = f"{prefix}{self._counts[prefix]}"
        item_id = f"{kind}:{name}"
        if item_id in self._ids:
            return
        self._texts.add((kind, text))
        self._ids.add(item_id)
        self.items.append(
            PacketItem(
                id=item_id,
                kind=kind,
                label=label,
                text=text,
                role=role,
                provider_text=provider_text,
                evidence_item_ids=tuple(evidence_item_ids),
                fact_ids=tuple(fact_ids),
                rule_ids=tuple(rule_ids),
            )
        )


def shown_provisional_items(
    answer: DetailedComposedAnswer, include_provisional: bool
) -> tuple[ProvisionalInterpretation, ...]:
    """NEXT-GENERAL-APPROVAL: the provisional items the reader sees under ``answer``: those the
    reviewer's general approval covers, and the DRAFT ones only with the beta toggle."""
    return tuple(
        item
        for item in answer.provisional_interpretations
        if include_provisional or item.approval in SHOWN_BY_DEFAULT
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
        # A rule reference renders the placement and the reviewed statement, verbatim (the
        # dignity line is an answer sentence of its own; the source stays in the evidence).
        label = "Supporting" if item.weight == "secondary" else "Reviewed rule"
        items.add(
            "rule",
            f"{item.placement_explanation} {item.reviewed_statement}",
            label=label,
            role=_RULE_ROLES[label],
            provider_text=item.reviewed_statement,
            evidence_item_ids=(evidence_id,),
        )
    if not items.items:
        return None
    answer_text = " ".join(item.text for item in items.items)
    _derivation(items, chart, facts, config, answer_text)
    timing_status = None
    if answer.timing is not None:
        timing_status = answer.timing.status
        items.add(
            "answer",
            f"Timing status: {answer.timing.status}. {answer.timing.message}",
            prefix="t",
            label="timing status",
            role=_ANSWER_ROLES["timing status"],
        )
    for limitation in answer.limitations:
        items.add("answer", limitation, prefix="l", label="limit", role=_ANSWER_ROLES["limit"])
    for provisional in shown_provisional_items(answer, include_provisional):
        if provisional.wording_held or _held(provisional.statement):
            continue
        items.add(
            "prov",
            f"{provisional.placement_explanation} {provisional.statement}",
            label=provisional.badge,
            role=_PROVISIONAL_ROLE,
            provider_text=provisional.statement,
            fact_ids=provisional.fact_ids,
            rule_ids=(f"{provisional.rule_id}@{provisional.rule_version}",),
        )
    terms = terms_used(items.items, glossary)
    for entry in glossary.entries:
        items.items.append(
            PacketItem(
                id=f"gloss:{entry.id}",
                kind="gloss",
                label=entry.term,
                text=entry.text,
                role="glossary entry",
                provider_text=entry.text if entry.id in terms else None,
            )
        )
    return PlainWordsPacket(
        domain=domain,
        timing_status=timing_status,
        include_provisional=include_provisional,
        items=tuple(items.items),
        timing_match_ids=_timing_match_ids(items.items),
        terms_in_answer=terms,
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
        if item.kind != "answer":
            continue
        if item.label == "timing status":
            if item.text.startswith("Timing status: MATCH"):
                ids.append(item.id)
        elif _TIMING_APPLIES.search(item.text) and not NEGATED.search(item.text):
            ids.append(item.id)
    return tuple(ids)


_DATE: Final = r"\d{1,2} [A-Z][a-z]{2} \d{4}"
_CONTINUES: Final = " (continues past the window)"
# "Venus Antardasha in the Saturn Mahadasha: 6 Jan 2038 to 8 Mar 2041 (continues past the
# window)." / "Running: Jupiter Mahadasha / Moon Antardasha: 17 Jul 2026 to 16 Nov 2027."
_PERIOD_LINE: Final = re.compile(
    rf"^(?:Running:\s+)?(?P<name>[^:]*?\b(?:Mahadasha|Antardasha)\b[^:]*?):\s+"
    rf"(?P<start>{_DATE}) to (?P<end>{_DATE})(?P<cont>{re.escape(_CONTINUES)})?\.?$"
)
# "Mercury Mahadasha (11 Apr 2024 to 11 Apr 2041): Mercury rules your 1st and 10th houses."
_PERIOD_LEAD: Final = re.compile(
    rf"^(?P<name>(?:{'|'.join(name.title() for name in PLANETS)}) (?:Mahadasha|Antardasha)) "
    rf"\((?P<start>{_DATE}) to (?P<end>{_DATE})\):"
)


def _period(sentence: str) -> str | None:
    """The period ``sentence`` states with its dates, as a noun phrase with those same dates,
    or None when it states none.  Only the sentence's own words are used."""
    match = _PERIOD_LINE.match(sentence) or _PERIOD_LEAD.match(sentence)
    if match is None or "(" in match.group("name").replace("(your", ""):
        return None
    continues = ", continuing past the window" if match.groupdict().get("cont") else ""
    return f"the {match.group('name')} ({match.group('start')} to {match.group('end')}{continues})"


def _add_sentence(
    items: _Items,
    text: str,
    *,
    label: str,
    fact_ids: Sequence[str] = (),
    rule_ids: Sequence[str] = (),
) -> None:
    role = _ANSWER_ROLES.get(label, _ANSWER_ROLE)
    items.add("answer", text, label=label, role=role, fact_ids=fact_ids, rule_ids=rule_ids)
    period = _period(" ".join(text.split()))
    if period is not None:
        items.add("period", period, label=label, role=_period_role(period), fact_ids=fact_ids)


def _answer_sentences(items: _Items, answer: DetailedComposedAnswer) -> None:
    for section in answer.consultation_sections:
        if _held(section.text):
            continue
        if section.synthesis_sentences:
            for sentence in section.synthesis_sentences:
                _add_sentence(
                    items,
                    sentence.text,
                    label=section.kind,
                    fact_ids=sentence.fact_ids,
                    rule_ids=sentence.rule_ids,
                )
        elif section.fact_sentences:
            for fact_sentence in section.fact_sentences:
                _add_sentence(
                    items,
                    fact_sentence.text,
                    label=section.kind,
                    fact_ids=fact_sentence.fact_ids,
                    rule_ids=section.interpretation_rule_ids,
                )
            if section.framing:
                _add_sentence(items, section.framing, label=section.kind)
        else:
            for line in _SENTENCE.split(section.text):
                _add_sentence(
                    items, line, label=section.kind, rule_ids=section.interpretation_rule_ids
                )
    if answer.career_comparison is not None:
        for comparison in answer.career_comparison.sentences():
            _add_sentence(
                items,
                comparison.text,
                label="comparison",
                fact_ids=comparison.fact_ids,
                rule_ids=comparison.rule_ids,
            )
    if not answer.consultation_sections and answer.career_comparison is None:
        for line in _SENTENCE.split(answer.answer):
            _add_sentence(items, line, label="direct")
        for line in answer.why_it_applies:
            _add_sentence(items, line, label="why")
        for line in answer.reviewed_interpretations:
            _add_sentence(items, line, label="natal")


def _derivation(
    items: _Items,
    chart: Chart,
    facts: Mapping[str, object],
    config: DomainConfig | None,
    answer_text: str,
) -> None:
    """Calculated steps behind the answer's facts, one clause per item (code, not LLM)."""
    planets = {planet.body.value: planet for planet in chart.planets}
    lagna = _title(chart.ascendant.sign.value)
    lagna_ids = ("jyotish.d1.house.1.sign",)
    items.add(
        "fact",
        f"your Lagna is {lagna}",
        name="lagna",
        role="a whole clause stating your Lagna's sign",
        fact_ids=lagna_ids,
    )
    items.add(
        "fact",
        f"your 1st house is {lagna}",
        name="house1",
        role="a whole clause stating the sign of your first house",
        fact_ids=lagna_ids,
    )
    houses = list(dict.fromkeys((*(config.houses if config else ()), *lord_houses(answer_text))))
    for number in houses:
        sign = facts.get(f"jyotish.d1.house.{number}.sign")
        lord = facts.get(f"jyotish.d1.house.{number}.lord")
        if not isinstance(sign, str) or not isinstance(lord, str) or lord not in planets:
            continue
        nth = _ordinal(number)
        word = _nth_word(number)
        sign_ids = (f"jyotish.d1.house.{number}.sign",)
        lord_ids = (f"jyotish.d1.house.{number}.lord",)
        placed = planets[lord]
        place_ids = (f"jyotish.d1.planet.{lord}.placement_house",)
        where = f"{_title(placed.sign.value)}, your {_ordinal(placed.house_number)} house"
        if number != 1:
            items.add(
                "fact",
                f"your {nth} house is {_title(sign)}",
                name=f"house{number}",
                role=f"a whole clause stating the sign of your {word} house",
                fact_ids=sign_ids,
            )
        items.add(
            "fact",
            f"{_title(sign)} is ruled by {_title(lord)}",
            name=f"ruler{number}",
            role=f"a whole clause stating which planet rules the sign of your {word} house",
            fact_ids=lord_ids,
        )
        items.add(
            "fact",
            f"{_title(lord)} is your {nth} lord",
            name=f"lord{number}",
            role=f"a whole clause stating that this planet is your {word} lord",
            fact_ids=lord_ids,
        )
        # The lord's placement once, as the lord's (NEXT-EXPLAIN-03: no "planet_<lord>"
        # duplicate, whose id would name the planet that rules this house).
        items.add(
            "fact",
            f"your {nth} lord is in {where}",
            name=f"lord{number}_in",
            role=f"a whole clause stating where your {word} lord is placed (sign and house)",
            fact_ids=place_ids,
        )
    for karaka in config.karakas if config else ():
        planet = planets.get(karaka)
        if planet is None or not re.search(rf"\b{karaka}\b", answer_text, re.I):
            continue
        where = f"{_title(planet.sign.value)}, your {_ordinal(planet.house_number)} house"
        items.add(
            "fact",
            f"{_title(karaka)} is in {where}",
            name=f"planet_{karaka}",  # a kāraka is fixed per domain, not chart-derived
            role=(
                "a whole clause stating where a kāraka the answer names is placed (sign and house)"
            ),
            fact_ids=(f"jyotish.d1.planet.{karaka}.placement_house",),
        )
    mahadashas = list(dict.fromkeys(match.lower() for match in _MAHADASHA.findall(answer_text)))
    moon = planets.get("moon")
    if not mahadashas or moon is None:
        return
    nakshatra: Nakshatra = moon.nakshatra.nakshatra
    first = lord_for_nakshatra(nakshatra).value
    star = _title(nakshatra.value)
    items.add(
        "fact",
        f"at birth the Moon was in {star} nakshatra",
        name="moon_nakshatra",
        role="a whole clause stating your birth nakshatra",
    )
    article = "the " if first in {"sun", "moon"} else ""
    items.add(
        "fact",
        f"the lord of {star} is {article}{_title(first)}",
        name="nakshatra_lord",
        role="a whole clause stating the lord of your birth nakshatra",
    )
    items.add(
        "fact",
        f"your Vimshottari sequence began with the {_title(first)} Mahadasha",
        name="first_mahadasha",
        role="a whole clause stating which Mahadasha your Vimshottari sequence began with",
    )
    order = [lord.value for lord in DashaLord]
    items.add(
        "fact",
        "the Mahadashas follow the fixed order "
        + ", ".join(_title(lord) for lord in order)
        + ", and repeat",
        name="mahadasha_order",
        role="a whole clause stating the fixed order of the Mahadashas",
    )
    named = [lord for lord in mahadashas if lord in order]
    for index, lord in enumerate(named, 1):
        start = order.index(lord)
        cycle = order[start:] + order[:start]
        # Numbered, not named after the lord: the running Mahadasha is chart-derived.
        items.add(
            "fact",
            f"inside the {_title(lord)} Mahadasha the Antardashas run in the same order, starting "
            f"with {_title(lord)}: " + ", ".join(_title(name) for name in cycle),
            name=f"antardashas_m{index}",
            role=(
                "a whole clause stating the order of the Antardashas inside a Mahadasha the "
                "answer names"
            ),
        )
