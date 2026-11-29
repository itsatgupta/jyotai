"""NEXT-EXPLAIN-01: the "In plain words" explainer and its fail-closed validator.

Under a domain answer, a language model explains, in the patient voice of a senior astrologer
teaching a newcomer, what the deterministic answer already contains: how each calculated fact
was derived, the terms it uses (only from the fixed glossary), the reviewed rule in plain
language, why there is no date or ranking, and provisional items (only when the toggle is on).

The model reads a closed packet (:class:`PlainWordsPacket`) built from the structured answer
only: sections, evidence items, calculated derivation steps, timing status, limits,
provisional items when requested, and the glossary.  It never sees the question text, birth
details, held text or review-pack content.  It returns JSON paragraphs, each citing packet ids.

:func:`validate_plain_words` rejects a paragraph with an uncited claim, a number, date or month
not in its cited material, a planet/house/sign pairing not in the packet, new interpretive or
outcome wording, ranking or certainty wording, or a wording-guard violation (every existing
guard is reused).  One rejected paragraph drops the whole explanation: the page then shows only
the deterministic answer, and the rejection is counted and logged (reason code only, no text).
"""

import hashlib
import json
import logging
import re
from collections.abc import Callable, Iterable, Mapping, Sequence
from dataclasses import dataclass
from functools import cache
from threading import Lock
from typing import Final, Literal

from pydantic import BaseModel, ConfigDict, Field, ValidationError

from astrologer.composition.children_domain_guard import children_domain_violation
from astrologer.composition.children_guard import (
    CHILD_HELD_NOTICE,
    SOURCE_HELD_NOTICE,
    child_wording_violation,
)
from astrologer.composition.comparison_guard import ranking_violation
from astrologer.composition.education_guard import education_wording_violation
from astrologer.composition.evaluative_guard import evaluative_violation
from astrologer.composition.marriage_guard import marriage_wording_violation
from astrologer.composition.models import (
    CompositionProviderRequest,
    LanguageModelTransport,
    PlainWordsExplanation,
    PlainWordsParagraph,
    PlainWordsTopic,
)
from astrologer.composition.openai_compatible import LanguageModelTransportError
from astrologer.composition.property_guard import property_wording_violation
from astrologer.composition.wealth_guard import wealth_wording_violation
from astrologer.knowledge.glossary import GLOSSARY_CITE_PREFIX, Glossary, active_glossary

_LOGGER = logging.getLogger(__name__)

PACKET_VERSION: Final = "plain-words-packet-v1"
MAX_PARAGRAPHS: Final = 8

PacketKind = Literal[
    "section", "evidence", "derivation", "timing", "limit", "provisional", "glossary"
]


class _Frozen(BaseModel):
    model_config = ConfigDict(frozen=True, extra="forbid")


class PacketItem(_Frozen):
    """One citable piece of the deterministic answer (or one glossary entry)."""

    id: str = Field(min_length=1, max_length=48)
    kind: PacketKind
    label: str | None = None
    text: str = Field(min_length=1)
    evidence_item_ids: tuple[str, ...] = ()
    fact_ids: tuple[str, ...] = ()
    rule_ids: tuple[str, ...] = ()


class PlainWordsPacket(_Frozen):
    """The closed input of the explainer: the structured answer, nothing else."""

    packet_version: Literal["plain-words-packet-v1"] = PACKET_VERSION
    domain: str
    timing_status: str | None = None
    include_provisional: bool = False
    items: tuple[PacketItem, ...] = Field(min_length=1)

    def by_id(self) -> dict[str, PacketItem]:
        return {item.id: item for item in self.items}

    def model_payload(self) -> dict[str, object]:
        """What the model reads: grouped ids, labels and text (no internal fact ids)."""
        groups: dict[str, list[dict[str, str]]] = {}
        names = {
            "section": "answer_sentences",
            "evidence": "evidence_items",
            "derivation": "calculated_derivation",
            "timing": "timing_status",
            "limit": "limits",
            "provisional": "provisional_items",
            "glossary": "glossary",
        }
        for item in self.items:
            entry = {"id": item.id, "text": item.text}
            if item.label:
                entry["label"] = item.label
            groups.setdefault(names[item.kind], []).append(entry)
        return {
            "domain": self.domain,
            "timing_status": self.timing_status,
            "provisional_items_allowed": self.include_provisional,
            **groups,
        }

    def content_sha256(self) -> str:
        payload = json.dumps(self.model_dump(mode="json"), sort_keys=True, ensure_ascii=False)
        return hashlib.sha256(payload.encode()).hexdigest()


# --- the model's output ---------------------------------------------------------------------


class _ParagraphOutput(BaseModel):
    model_config = ConfigDict(frozen=True, extra="forbid", strict=True)

    topic: PlainWordsTopic
    text: str = Field(min_length=1, max_length=900)
    cites: list[str] = Field(min_length=1, max_length=12)


class _Output(BaseModel):
    model_config = ConfigDict(frozen=True, extra="forbid", strict=True)

    paragraphs: list[_ParagraphOutput] = Field(min_length=1, max_length=MAX_PARAGRAPHS)


# --- counters -------------------------------------------------------------------------------


class PlainWordsCounter:
    """Process-local, thread-safe counts: attempted, accepted, rejected:<reason>,
    provider_failed, skipped:<reason>."""

    def __init__(self) -> None:
        self._lock = Lock()
        self._counts: dict[str, int] = {}

    def increment(self, key: str) -> int:
        with self._lock:
            self._counts[key] = self._counts.get(key, 0) + 1
            return self._counts[key]

    def snapshot(self) -> dict[str, int]:
        with self._lock:
            return dict(self._counts)

    def reset(self) -> None:
        with self._lock:
            self._counts.clear()


PLAIN_WORDS_COUNTER: Final = PlainWordsCounter()


def count_skip(reason: str) -> None:
    PLAIN_WORDS_COUNTER.increment(f"skipped:{reason}")
    _LOGGER.info("plain_words_skipped reason=%s", reason)


# --- vocabulary -----------------------------------------------------------------------------

PLANETS: Final = ("sun", "moon", "mars", "mercury", "jupiter", "venus", "saturn", "rahu", "ketu")
SIGNS: Final = (
    "aries",
    "taurus",
    "gemini",
    "cancer",
    "leo",
    "virgo",
    "libra",
    "scorpio",
    "sagittarius",
    "capricorn",
    "aquarius",
    "pisces",
)
_ORDINAL_WORDS: Final = {
    "first": 1,
    "second": 2,
    "third": 3,
    "fourth": 4,
    "fifth": 5,
    "sixth": 6,
    "seventh": 7,
    "eighth": 8,
    "ninth": 9,
    "tenth": 10,
    "eleventh": 11,
    "twelfth": 12,
}
_CARDINAL_WORDS: Final = {
    "zero": 0,
    "two": 2,
    "three": 3,
    "four": 4,
    "five": 5,
    "six": 6,
    "seven": 7,
    "eight": 8,
    "nine": 9,
    "ten": 10,
    "eleven": 11,
    "twelve": 12,
    "thirteen": 13,
    "fourteen": 14,
    "fifteen": 15,
    "sixteen": 16,
    "seventeen": 17,
    "eighteen": 18,
    "nineteen": 19,
    "twenty": 20,
    "thirty": 30,
    "forty": 40,
    "fifty": 50,
    "hundred": 100,
    "thousand": 1000,
    "dozen": 12,
    "twice": 2,
    "thrice": 3,
}
_MONTHS: Final = {
    "january": 1,
    "jan": 1,
    "february": 2,
    "feb": 2,
    "march": 3,
    "mar": 3,
    "april": 4,
    "apr": 4,
    "june": 6,
    "jun": 6,
    "july": 7,
    "jul": 7,
    "august": 8,
    "aug": 8,
    "september": 9,
    "sept": 9,
    "sep": 9,
    "october": 10,
    "oct": 10,
    "november": 11,
    "nov": 11,
    "december": 12,
    "dec": 12,
}
_PLANET_RE: Final = re.compile(rf"\b({'|'.join(PLANETS)})\b", re.I)
_SIGN_RE: Final = re.compile(rf"\b({'|'.join(SIGNS)})\b", re.I)
_ORD: Final = rf"(?:(?:1[0-2]|[1-9])(?:st|nd|rd|th)|{'|'.join(_ORDINAL_WORDS)})"
_ORD_RE: Final = re.compile(
    rf"\b(?:(?P<digit>1[0-2]|[1-9])(?:st|nd|rd|th)|(?P<word>{'|'.join(_ORDINAL_WORDS)}))\b", re.I
)
_ORD_TAIL: Final = re.compile(
    rf"(?:\s*(?:,|and|or|&)\s*{_ORD})*(?:-|\s+)(?P<noun>house-lord|house\s+lord|houses?|lords?|"
    r"bhavas?|signs?)\b",
    re.I,
)
_LORD_OF_BEFORE: Final = re.compile(r"lord\s+of\s+(?:the\s+|your\s+|its\s+)?$", re.I)
_LORD_NAME: Final = re.compile(
    rf"\b{_ORD}(?:-house|\s+house)?\s+lords?(?:'s)?\b|\blords?\s+of\s+(?:the\s+|your\s+|its\s+)?"
    rf"{_ORD}(?:\s+house)?\b|\b(?:mahadasha|antardasha|dasha|period|rule)\s+lords?(?:'s)?\b",
    re.I,
)
_DIGITS_RE: Final = re.compile(r"\d+")
_ORDINAL_DIGITS: Final = re.compile(r"\b(?:1[0-2]|[1-9])(?:st|nd|rd|th)\b", re.I)
_MONTH_RE: Final = re.compile(rf"\b({'|'.join(sorted(_MONTHS, key=len, reverse=True))})\b\.?", re.I)
_MAY_RE: Final = re.compile(r"\b\d{1,2}\s+May\b|\bMay\s+\d{1,4}\b")
_CARDINAL_RE: Final = re.compile(rf"\b({'|'.join(_CARDINAL_WORDS)})\b", re.I)
_RULES_RE: Final = re.compile(
    r"\b(?:rul(?:e|es|ed|er|ers|ing)|lords?|lordship|govern(?:s|ed)?|owns?)\b", re.I
)
_IN_RE: Final = re.compile(
    r"\b(?:in|occup(?:y|ies|ied|ying)|placed|placement|sits?|sitting|located|falls?|"
    r"posited|resides?)\b",
    re.I,
)
# Clause boundaries for the output's pairings (commas are not boundaries: "Your 10th lord,
# Mercury, is in Aquarius" must stay one clause).
_CLAUSE_SPLIT: Final = re.compile(
    r"[.!?;:·()\[\]—–]|\s-\s|\b(?:whose|which|where|while|whereas|but|so|then|and\s+its|"
    r"and\s+that)\b",
    re.I,
)
_SENTENCE_SPLIT: Final = re.compile(r"(?<=[.!?;·])\s+|\s·\s")
_WORD_RE: Final = re.compile(r"[a-zāīūṛṝḷṅñṭḍṇśṣṁḥ]+(?:'[a-z]+)?", re.I)

# Technical terms a paragraph may use only when its cited material uses them.
_TECH_ENTRY_IDS: Final = (
    "lagna",
    "sidereal_lahiri",
    "d1",
    "nakshatra",
    "vimshottari",
    "mahadasha",
    "antardasha",
    "karaka",
    "dignity",
    "d9",
    "vargottama",
    "retrograde",
    "aspect",
)
# Interpretive, outcome and life-area words: allowed only when the cited material has them.
_CONTROLLED_WORDS: Final = frozenset(
    {
        "will",
        "indicate",
        "indicates",
        "indicated",
        "indication",
        "indications",
        "suggest",
        "suggests",
        "signify",
        "signifies",
        "signification",
        "significations",
        "predict",
        "predicts",
        "prediction",
        "predictions",
        "forecast",
        "forecasts",
        "promise",
        "promises",
        "expect",
        "expected",
        "expectation",
        "likely",
        "unlikely",
        "probably",
        "probable",
        "possibility",
        "chance",
        "chances",
        "bring",
        "brings",
        "grant",
        "grants",
        "bestow",
        "bestows",
        "denote",
        "denotes",
        "foretell",
        "foretells",
        "outcome",
        "outcomes",
        "result",
        "results",
        "event",
        "events",
        "success",
        "successful",
        "succeed",
        "fortune",
        "luck",
        "fame",
        "gain",
        "gains",
        "growth",
        "prosperity",
        "career",
        "job",
        "jobs",
        "profession",
        "professional",
        "promotion",
        "income",
        "salary",
        "money",
        "wealth",
        "wealthy",
        "rich",
        "finance",
        "financial",
        "business",
        "trade",
        "marriage",
        "married",
        "marry",
        "spouse",
        "partner",
        "wife",
        "husband",
        "relationship",
        "love",
        "children",
        "child",
        "kids",
        "education",
        "study",
        "studies",
        "exam",
        "exams",
        "learning",
        "property",
        "land",
        "vehicle",
        "vehicles",
        "home",
        "travel",
        "foreign",
        "abroad",
        "friends",
        "friendship",
        "spiritual",
        "spirituality",
        "family",
        "status",
        "authority",
        "office",
        "honour",
        "honor",
        "speech",
        "knowledge",
        "conduct",
        "service",
        "employment",
        "competition",
        "opposition",
        "adversaries",
        "enemies",
        "dharma",
        "fortunes",
        "residence",
    }
)
# Generic words that also occur in signification glosses but carry no meaning of their own.
_GENERIC_WORDS: Final = frozenset(
    {
        "with",
        "from",
        "that",
        "this",
        "your",
        "their",
        "other",
        "role",
        "matters",
        "house",
        "houses",
        "lord",
        "lords",
        "planet",
        "period",
        "periods",
        "sign",
        "signs",
        "place",
        "places",
        "person",
        "persons",
        "people",
        "things",
        "area",
        "areas",
        "also",
        "kind",
        "related",
        "general",
        "senior",
        "deputy",
        "head",
        "self",
        "text",
        "says",
    }
)
_CERTAINTY_RE: Final = re.compile(
    r"\b(?:certain(?:ly|ty)?|definite(?:ly)?|sure(?:ly)?|guarantee[sd]?|assured(?:ly)?|"
    r"inevitabl[ey]|undoubtedly|without\s+(?:a\s+)?doubt|bound\s+to|destined|fated|"
    r"for\s+sure|100\s*%)\b",
    re.I,
)
_LIMITATION_POSTURE: Final = re.compile(
    r"\b(?:not|no|never|cannot|can't|doesn't|don't|isn't|without|nor)\b", re.I
)
_STRICT_BANNED: Final = re.compile(
    r"\b(?:remed(?:y|ies)|gemstones?|gems?|mantras?|rituals?|pujas?|poojas?|yantras?|"
    r"yogas?|dosh(?:a|as|am)|sade\s?sati|manglik|kaal\s?sarp\w*|diagnos\w*|prognos\w*|"
    r"treatments?|diseases?|illness(?:es)?|surgery|medicines?|medical|life\s+expectancy|"
    r"longevity|death|die|dies|dying|suicide|held\s+for\s+(?:the\s+)?expert\s+review|"
    r"review\s+pack)\b|https?://|www\.",
    re.I,
)
_MUST_BE_CITED: Final = re.compile(
    r"\b(?:bphs|brihat|parashara|according\s+to|shastra|scriptures?|classical\s+text|verses?|"
    r"soon|shortly|imminent\w*|upcoming|in\s+the\s+coming|next\s+(?:week|month|year|few)|"
    r"this\s+year|later\s+this|by\s+the\s+end\s+of|near\s+future|in\s+future|"
    r"reviewer|acharya|pandit|shastri)\b",
    re.I,
)
_HELD_TEXTS: Final = (CHILD_HELD_NOTICE, SOURCE_HELD_NOTICE)

_DOMAIN_GUARDS: Final[Mapping[str, Callable[[str, Iterable[str]], str | None]]] = {
    "marriage": marriage_wording_violation,
    "wealth": wealth_wording_violation,
    "property": property_wording_violation,
    "education": education_wording_violation,
    "children": children_domain_violation,
}


@cache
def _meaning_vocabulary() -> frozenset[str]:
    """Controlled words plus every content word of every reviewed or provisional
    signification gloss: a paragraph may use one only where its cited material does."""
    from astrologer.knowledge.provisional_signification import (
        ACTIVE_PROVISIONAL_SIGNIFICATION_CORPUS,
    )
    from astrologer.knowledge.signification_admit02_v1 import ACTIVE_SIGNIFICATION_CORPUS

    displays = [
        term.display for entry in ACTIVE_SIGNIFICATION_CORPUS.entries for term in entry.terms
    ]
    displays += [term.display for term in ACTIVE_PROVISIONAL_SIGNIFICATION_CORPUS.terms]
    words = {
        word.lower()
        for display in displays
        for word in _WORD_RE.findall(display)
        if len(word) >= 4 and word.lower() not in _GENERIC_WORDS
    }
    return frozenset(words | _CONTROLLED_WORDS)


# --- entity extraction ----------------------------------------------------------------------

Entity = tuple[str, str]  # ("P", "saturn") | ("S", "leo") | ("H", "6") | ("L", "10")
_RELATION_SENSITIVE: Final = frozenset({("P", "S"), ("P", "H"), ("L", "S"), ("L", "H")})


def _entities(text: str) -> set[Entity]:
    found: set[Entity] = {("P", match.lower()) for match in _PLANET_RE.findall(text)}
    found |= {("S", match.lower()) for match in _SIGN_RE.findall(text)}
    for match in _ORD_RE.finditer(text):
        number = (
            int(match.group("digit"))
            if match.group("digit")
            else _ORDINAL_WORDS[match.group("word").lower()]
        )
        tail = _ORD_TAIL.match(text, match.end())
        noun = tail.group("noun").lower() if tail else ""
        if noun.startswith("sign"):
            continue
        if "lord" in noun or _LORD_OF_BEFORE.search(text[: match.start()]):
            found.add(("L", str(number)))
        elif noun or match.group("digit"):
            found.add(("H", str(number)))
    return found


def lord_houses(text: str) -> tuple[int, ...]:
    """The houses whose lord ``text`` names ("10th lord", "lord of the 7th", ...)."""
    return tuple(sorted({int(value) for kind, value in _entities(text) if kind == "L"}))


def _relations(text: str) -> frozenset[str]:
    """ "rules" and/or "in" named in ``text``; a lord *name* ("10th lord", "lord of the 10th",
    "Mahadasha lord") is masked first, so it never makes a placement read as rulership."""
    text = _LORD_NAME.sub(" ", text)
    relations = set()
    if _RULES_RE.search(text):
        relations.add("rules")
    if _IN_RE.search(text):
        relations.add("in")
    return frozenset(relations)


def _pair_key(a: Entity, b: Entity) -> tuple[Entity, Entity]:
    return (a, b) if a <= b else (b, a)


def _pairs(entities: set[Entity]) -> set[tuple[Entity, Entity]]:
    """Every pair of entities of different kinds (planet, sign, house, lord)."""
    listed = sorted(entities)
    return {
        _pair_key(first, second)
        for index, first in enumerate(listed)
        for second in listed[index + 1 :]
        if first[0] != second[0]
    }


def _sensitive(pair: tuple[Entity, Entity]) -> bool:
    """Pairs whose relation matters: a planet that *rules* a sign or house is not one that is
    *in* it (house-sign and planet-lord pairs read the same either way)."""
    first, second = pair[0][0], pair[1][0]
    return (first, second) in _RELATION_SENSITIVE or (second, first) in _RELATION_SENSITIVE


_NEGATED: Final = re.compile(r"\b(?:not|no|none|neither|nor|unknown|whether)\b|n't\b", re.I)
# A clause that frames a pairing as a rule's condition, not as a fact about this chart.
_CONDITION_FRAME: Final = re.compile(
    r"\b(?:rules?|if|when|condition|concerns?|about|looks?\s+at|or|any)\b", re.I
)


@dataclass(frozen=True)
class _Pairings:
    """The pairings the packet states: as facts about this chart (``facts``) and as the
    condition of a reviewed or provisional rule (``conditions``), each with the relations
    named in its sentence ("rules", "in"; "any" for every pairing)."""

    facts: Mapping[tuple[Entity, Entity], set[str]]
    conditions: Mapping[tuple[Entity, Entity], set[str]]


def _collect(texts: Iterable[str]) -> dict[tuple[Entity, Entity], set[str]]:
    collected: dict[tuple[Entity, Entity], set[str]] = {}
    for text in texts:
        for sentence in _SENTENCE_SPLIT.split(text):
            # A negated sentence ("Mercury does not occupy your 10th house") states nothing.
            if _NEGATED.search(sentence):
                continue
            relations = _relations(sentence)
            for pair in _pairs(_entities(sentence)):
                collected.setdefault(pair, set()).update({"any", *relations})
    return collected


def _allowed_pairings(items: Iterable[PacketItem]) -> _Pairings:
    facts: list[str] = []
    conditions: list[str] = []
    for item in items:
        if item.kind == "glossary":
            continue
        is_rule_text = item.kind in {"evidence", "provisional"} or item.label == "natal"
        (conditions if is_rule_text else facts).append(item.text)
    return _Pairings(_collect(facts), _collect(conditions))


def _pairing_stated(
    pair: tuple[Entity, Entity], relations: frozenset[str], clause: str, pairings: _Pairings
) -> bool:
    for stated, framed in ((pairings.facts.get(pair), True), (pairings.conditions.get(pair), None)):
        if stated is None:
            continue
        if framed is None and not _CONDITION_FRAME.search(clause):
            continue
        if not _sensitive(pair) or relations & stated:
            return True
    return False


def _words(text: str) -> set[str]:
    return {word.lower().removesuffix("'s") for word in _WORD_RE.findall(text)}


def _word_present(word: str, words: set[str]) -> bool:
    candidates = {word, word + "s", word + "es", word.removesuffix("s"), word.removesuffix("es")}
    return bool(candidates & words)


def _number_values(text: str) -> set[float]:
    """Digits and spelled-out cardinals (ordinal words are house references, checked as
    entities; "first" as a sequence word is not a number)."""
    values: set[float] = {float(match) for match in _DIGITS_RE.findall(text)}
    values |= {float(_CARDINAL_WORDS[word.lower()]) for word in _CARDINAL_RE.findall(text)}
    return values


def _months(text: str) -> set[int]:
    months = {_MONTHS[match.lower().rstrip(".")] for match in _MONTH_RE.findall(text)}
    if _MAY_RE.search(text):
        months.add(5)
    return months


def _strip_passages(text: str, passages: Iterable[str]) -> str:
    remaining = text
    for passage in sorted({item for item in passages if item}, key=len, reverse=True):
        remaining = remaining.replace(passage, " ")
    return remaining


def _sentences(texts: Iterable[str]) -> list[str]:
    return [
        sentence.strip()
        for text in texts
        for sentence in re.split(r"(?<=[.!?])\s+", text)
        if sentence.strip()
    ]


# --- the validator --------------------------------------------------------------------------


@dataclass(frozen=True)
class Rejection:
    reason: str
    paragraph: int


def validate_plain_words(
    paragraphs: Sequence[_ParagraphOutput],
    packet: PlainWordsPacket,
    glossary: Glossary,
) -> Rejection | None:
    """The first rejected paragraph and why, or None when every paragraph passes."""
    items = packet.by_id()
    allowed_pairs = _allowed_pairings(packet.items)
    tech_aliases = {
        entry_id: tuple(alias.lower() for alias in entry.aliases)
        for entry_id in _TECH_ENTRY_IDS
        if (entry := glossary.entry(entry_id)) is not None
    }
    vocabulary = _meaning_vocabulary()
    own_guard = _DOMAIN_GUARDS.get(packet.domain)
    for index, paragraph in enumerate(paragraphs):
        reason = _paragraph_rejection(
            paragraph,
            packet,
            items,
            allowed_pairs,
            tech_aliases,
            vocabulary,
            own_guard,
        )
        if reason is not None:
            return Rejection(reason, index)
    return None


def _paragraph_rejection(
    paragraph: _ParagraphOutput,
    packet: PlainWordsPacket,
    items: Mapping[str, PacketItem],
    allowed_pairs: _Pairings,
    tech_aliases: Mapping[str, tuple[str, ...]],
    vocabulary: frozenset[str],
    own_guard: Callable[[str, Iterable[str]], str | None] | None,
) -> str | None:
    text = paragraph.text
    lowered = text.lower()
    # Citations: every id exists; provisional items only in a labelled provisional paragraph.
    if len(set(paragraph.cites)) != len(paragraph.cites):
        return "duplicate_citation"
    if any(cite not in items for cite in paragraph.cites):
        return "unknown_citation"
    cited = [items[cite] for cite in paragraph.cites]
    cites_provisional = any(item.kind == "provisional" for item in cited)
    if paragraph.topic == "provisional":
        if not packet.include_provisional or not cites_provisional:
            return "provisional_without_provisional_item"
        if "provisional" not in lowered:
            return "provisional_not_labelled"
    elif cites_provisional:
        return "provisional_item_outside_provisional_paragraph"
    if paragraph.topic == "term" and not any(item.kind == "glossary" for item in cited):
        return "term_without_glossary_entry"
    cited_texts = [item.text for item in cited]
    cited_text = " ".join(cited_texts)
    cited_lower = cited_text.lower()
    cited_sentences = _sentences(cited_texts)
    # Held text, review-pack content, remedies, health, doctrine the answer lacks.
    if any(held.lower() in lowered for held in _HELD_TEXTS) or _STRICT_BANNED.search(text):
        return "banned_term"
    # Uncited claim: every planet, sign, house and technical term must be in the cited items.
    entities = _entities(text)
    cited_entities = _entities(cited_text)
    if not {_supported(entity) for entity in entities} <= {
        _supported(entity) for entity in cited_entities
    }:
        return "uncited_chart_entity"
    for aliases in tech_aliases.values():
        if any(_alias_in(alias, lowered) for alias in aliases) and not any(
            _alias_in(alias, cited_lower) for alias in aliases
        ):
            return "uncited_term"
    # Numbers, dates and months only from the cited material.
    # House ordinals ("12th") are checked as chart entities above, so the cited text may name
    # the house in words ("twelfth").
    if not _number_values(_ORDINAL_DIGITS.sub(" ", text)) <= _number_values(cited_text):
        return "number_not_in_input"
    if not _months(text) <= _months(cited_text):
        return "date_not_in_input"
    # Pairings: each clause's planet/house/sign pairs must be stated in the packet.
    for clause in _CLAUSE_SPLIT.split(text):
        relations = _relations(clause) or frozenset({"any"})
        for pair in _pairs(_entities(clause)):
            if not _pairing_stated(pair, relations, clause, allowed_pairs):
                return "pairing_not_in_input"
    # New interpretation: meaning, outcome and life-area words only where the cited text has
    # them; source and timing claims likewise.
    cited_words = _words(cited_text)
    for word in _words(text):
        if word in vocabulary and not _word_present(word, cited_words):
            return "new_interpretation"
    for match in _MUST_BE_CITED.finditer(text):
        if match.group().lower() not in cited_lower:
            return "uncited_source_or_timing_claim"
    # Wording guards, reused as in the deterministic pipeline: verbatim cited sentences are
    # admitted text and excluded where the pipeline excludes admitted text.
    remaining = _strip_passages(text, cited_sentences)
    if child_wording_violation(text) is not None:
        return "children_wording"
    if ranking_violation(remaining) is not None:
        return "ranking_wording"
    if evaluative_violation(text, cited_sentences) is not None:
        return "evaluative_wording"
    for sentence in _sentences([remaining]):
        if _CERTAINTY_RE.search(sentence) and not _LIMITATION_POSTURE.search(sentence):
            return "certainty_wording"
    if own_guard is not None and own_guard(text, cited_sentences) is not None:
        return "domain_wording"
    for domain, guard in _DOMAIN_GUARDS.items():
        if domain == packet.domain:
            continue
        bad = guard(text, cited_sentences)
        if bad is not None and bad.lower() not in cited_lower:
            return "domain_wording"
    return None


def _supported(entity: Entity) -> Entity:
    """A house number is supported by the cited text naming that house or its lord."""
    kind, value = entity
    return ("N", value) if kind in {"H", "L"} else entity


def _alias_in(alias: str, text: str) -> bool:
    return re.search(rf"(?<![\w]){re.escape(alias)}(?![\w])", text) is not None


# --- the explainer --------------------------------------------------------------------------

PROMPT_VERSION: Final = "plain-words-prompt-v1"
_INSTRUCTIONS: Final = "\n".join(
    (
        "You are a patient, warm senior Vedic astrologer teaching a newcomer how to read the "
        "answer they were just given. You explain; you never add to the answer.",
        "You are not an astrology calculator. Every fact you mention is already in the packet; "
        "never calculate, never infer a position, house, lord, sign, period or date.",
        "Write in English, second person, short sentences, one step per sentence.",
        'Return exactly one JSON object: {"paragraphs": [{"topic": ..., "text": ..., '
        '"cites": [...]}]} with 1 to 8 paragraphs. topic is one of derivation, term, rule, '
        "no_date_or_ranking, provisional.",
        "cites lists the packet ids the paragraph explains (answer sentence, evidence, "
        "derivation, timing, limit, provisional or glossary ids such as G:mahadasha). Every "
        "planet, sign, house, number, month and technical term in a paragraph must appear in "
        "an item it cites.",
        "derivation: walk through calculated_derivation in order (Lagna, then the house sign, "
        "then its lord, then where that lord sits; then how the Dasha sequence starts and "
        "runs). Name at most one planet, one sign and one house per sentence.",
        "term: explain a term only with the glossary entry you cite; add nothing to it.",
        "rule: restate the reviewed rule in plain language using its own words; add no "
        "meaning, no example and no consequence it does not state.",
        "no_date_or_ranking: explain why the answer gives no event date or ranking, using the "
        "timing status, the limits and G:no_date_or_ranking.",
        "provisional: only if provisional_items are present; say plainly that the item is "
        "provisional and not yet checked by the expert reviewer.",
        "Never predict, promise or reassure; never say will, likely, expect, good, bad, "
        "strong, weak, better, more, less, higher or lower; never compare or rank periods; "
        "never mention remedies, health, death, a child's sex, sources or reviewers the packet "
        "does not cite; never claim certainty.",
    )
)


class PlainWordsExplainer:
    """Calls the model once per answer and returns a validated explanation, or None."""

    def __init__(self, transport: LanguageModelTransport, glossary: Glossary | None = None):
        self._transport = transport
        self._glossary = glossary or active_glossary()

    @property
    def glossary(self) -> Glossary:
        return self._glossary

    def explain(self, packet: PlainWordsPacket) -> PlainWordsExplanation | None:
        PLAIN_WORDS_COUNTER.increment("attempted")
        request = CompositionProviderRequest(
            system_instructions=_INSTRUCTIONS,
            user_payload_json=json.dumps(packet.model_payload(), ensure_ascii=False),
        )
        try:
            response = self._transport.complete(request)
        except LanguageModelTransportError:
            total = PLAIN_WORDS_COUNTER.increment("provider_failed")
            _LOGGER.warning("plain_words_provider_failed total=%d", total)
            return None
        try:
            output = _Output.model_validate_json(response.output_json)
        except ValidationError:
            return self._reject("invalid_schema", -1)
        rejection = validate_plain_words(output.paragraphs, packet, self._glossary)
        if rejection is not None:
            return self._reject(rejection.reason, rejection.paragraph)
        PLAIN_WORDS_COUNTER.increment("accepted")
        _LOGGER.info("plain_words_accepted paragraphs=%d", len(output.paragraphs))
        items = packet.by_id()
        return PlainWordsExplanation(
            glossary_id=self._glossary.glossary_id,
            glossary_version=self._glossary.version,
            glossary_status=self._glossary.status,
            provider_id=response.provider_id,
            model_id=response.model_id,
            input_sha256=packet.content_sha256(),
            paragraphs=tuple(_resolved(paragraph, items) for paragraph in output.paragraphs),
        )

    @staticmethod
    def _reject(reason: str, paragraph: int) -> None:
        total = PLAIN_WORDS_COUNTER.increment(f"rejected:{reason}")
        _LOGGER.warning(
            "plain_words_rejected reason=%s paragraph=%d total=%d", reason, paragraph, total
        )
        return None


def _resolved(paragraph: _ParagraphOutput, items: Mapping[str, PacketItem]) -> PlainWordsParagraph:
    cited = [items[cite] for cite in paragraph.cites]
    return PlainWordsParagraph(
        topic=paragraph.topic,
        text=paragraph.text,
        cites=tuple(paragraph.cites),
        evidence_item_ids=tuple(
            dict.fromkeys(value for item in cited for value in item.evidence_item_ids)
        ),
        fact_ids=tuple(dict.fromkeys(value for item in cited for value in item.fact_ids)),
        rule_ids=tuple(dict.fromkeys(value for item in cited for value in item.rule_ids)),
        glossary_ids=tuple(
            item.id.removeprefix(GLOSSARY_CITE_PREFIX) for item in cited if item.kind == "glossary"
        ),
        provisional=paragraph.topic == "provisional",
    )
