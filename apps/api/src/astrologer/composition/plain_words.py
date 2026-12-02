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
import time
from collections import OrderedDict
from collections.abc import Callable, Iterable, Mapping, Sequence
from concurrent.futures import ThreadPoolExecutor
from concurrent.futures import TimeoutError as FutureTimeout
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
    # Items that state a reviewed timing indication applies (a "no date" paragraph must cite one).
    timing_match_ids: tuple[str, ...] = ()

    def by_id(self) -> dict[str, PacketItem]:
        return {item.id: item for item in self.items}

    def model_payload(self) -> dict[str, object]:
        """What the model reads: grouped ids, labels and text (no internal fact ids)."""
        groups: dict[str, list[dict[str, str]]] = {}
        names = {
            "section": "answer_sentences",
            "evidence": "evidence_items",
            "derivation": "calculated_derivation",
            "timing": "timing_items",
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
            "reviewed_timing_applies_in": list(self.timing_match_ids),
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
    cites: list[str] = Field(min_length=1, max_length=20)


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
# The relation a sentence states between two entities, read from the words between them.
_OWNER_RE: Final = re.compile(
    r"\b(?:rul(?:e|es|ed|er|ers|ing|ership)|lords?|lordship|govern(?:s|ed)?|owns?|owned)\b",
    re.I,
)
_PLACEMENT_RE: Final = re.compile(
    r"\b(?:in|into|occup(?:y|ies|ied|ying)|placed|placement|sits?|sitting|located|falls?|"
    r"posited|resides?|stays?)\b",
    re.I,
)
_ASPECT_RE: Final = re.compile(
    r"\b(?:aspect(?:s|ed|ing)?|drishti|glances?|looks?\s+at|casts?)\b", re.I
)
_RELATION_RES: Final = (("owner", _OWNER_RE), ("placement", _PLACEMENT_RE), ("aspect", _ASPECT_RE))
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


Span = tuple[Entity, int, int]


def _entity_spans(text: str) -> list[Span]:
    """Every planet, sign, house and lord mention with its position.  A lord's span covers the
    whole lord name ("10th lord", "lord of the 10th house", "tenth-house lord")."""
    spans: list[Span] = [
        (("P", match.group().lower()), match.start(), match.end())
        for match in _PLANET_RE.finditer(text)
    ]
    spans += [
        (("S", match.group().lower()), match.start(), match.end())
        for match in _SIGN_RE.finditer(text)
    ]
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
        lord_of = _LORD_OF_BEFORE.search(text[: match.start()])
        if "lord" in noun or lord_of:
            first = lord_of.start() if lord_of else match.start()
            last = tail.end() if tail is not None and "lord" in noun else match.end()
            spans.append((("L", str(number)), first, last))
        elif noun or match.group("digit"):
            spans.append((("H", str(number)), match.start(), match.end()))
    return sorted(spans, key=lambda span: span[1])


def _entities(text: str) -> set[Entity]:
    return {entity for entity, _start, _end in _entity_spans(text)}


def lord_houses(text: str) -> tuple[int, ...]:
    """The houses whose lord ``text`` names ("10th lord", "lord of the 7th", ...)."""
    return tuple(sorted({int(value) for kind, value in _entities(text) if kind == "L"}))


def _last_relation(text: str) -> str | None:
    """The relation named last in ``text`` (owner, placement or aspect), lord names masked."""
    text = _LORD_NAME.sub(" ", text)
    found = [
        (match.start(), name) for name, pattern in _RELATION_RES for match in pattern.finditer(text)
    ]
    return max(found)[1] if found else None


def _pair_key(a: Entity, b: Entity) -> tuple[Entity, Entity]:
    return (a, b) if a <= b else (b, a)


def _sensitive(pair: tuple[Entity, Entity]) -> bool:
    """Pairs whose relation matters: a planet that *rules* a sign or house is not one that is
    *in* it or *aspects* it (house-sign and planet-lord pairs read the same either way)."""
    first, second = pair[0][0], pair[1][0]
    return (first, second) in _RELATION_SENSITIVE or (second, first) in _RELATION_SENSITIVE


def _related_pairs(text: str, *, implied: str) -> list[tuple[tuple[Entity, Entity], str]]:
    """Each pair of entities of different kinds in ``text`` with no entity of a third kind
    between them, with the relation stated between them: the relation word nearest the second
    entity, else the last one before the first, else ``implied`` ("placement" for the model's
    output, "unspecified" for the packet)."""
    spans = _entity_spans(text)
    pairs: list[tuple[tuple[Entity, Entity], str]] = []
    for index, (first, _first_start, first_end) in enumerate(spans):
        for offset, (second, second_start, _second_end) in enumerate(spans[index + 1 :]):
            if first[0] == second[0]:
                continue
            # A chain is read link by link: in "your 10th house, Mercury, sits in Aquarius"
            # Aquarius belongs to Mercury, not to the 10th house.
            between = spans[index + 1 : index + 1 + offset]
            if any(entity[0] not in {first[0], second[0]} for entity, _s, _e in between):
                continue
            relation = (
                _last_relation(text[first_end:second_start])
                or _last_relation(text[: spans[index][1]])
                or implied
            )
            pairs.append((_pair_key(first, second), relation))
    return pairs


NEGATED: Final = re.compile(r"\b(?:not|no|none|neither|nor|unknown|whether)\b|n't\b", re.I)
_NEGATED: Final = NEGATED
# A clause that frames a pairing as a rule's condition, not as a fact about this chart.
_CONDITION_FRAME: Final = re.compile(
    r"\b(?:rules?|if|when|condition|concerns?|about|looks?\s+at|or|any)\b", re.I
)


@dataclass(frozen=True)
class _Pairings:
    """The pairings the packet states, with the relations stated for each (owner, placement,
    aspect, or "unspecified" when no relation word links them): as facts about this chart
    (``facts``) and as the condition of a reviewed or provisional rule (``conditions``)."""

    facts: Mapping[tuple[Entity, Entity], set[str]]
    conditions: Mapping[tuple[Entity, Entity], set[str]]


def _collect(texts: Iterable[str]) -> dict[tuple[Entity, Entity], set[str]]:
    collected: dict[tuple[Entity, Entity], set[str]] = {}
    for text in texts:
        for sentence in _SENTENCE_SPLIT.split(text):
            # A negated sentence ("Mercury does not occupy your 10th house") states nothing.
            if _NEGATED.search(sentence):
                continue
            for pair, relation in _related_pairs(sentence, implied="unspecified"):
                collected.setdefault(pair, set()).add(relation)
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
    pair: tuple[Entity, Entity], relation: str, clause: str, pairings: _Pairings
) -> bool:
    """A sensitive pair must be stated with exactly this relation (an owner is not a
    placement, a placement not an aspect); other pairs need only be stated.  A rule's
    condition counts only in a clause framed as the condition."""
    for stated, is_condition in (
        (pairings.facts.get(pair), False),
        (pairings.conditions.get(pair), True),
    ):
        if stated is None:
            continue
        if is_condition and not _CONDITION_FRAME.search(clause):
            continue
        if not _sensitive(pair) or relation in stated:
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


# --- Dasha periods and their dates ----------------------------------------------------------

_MONTH_NAMES: Final = "|".join(sorted([*_MONTHS, "may"], key=len, reverse=True))
_ROLE_WORD: Final = re.compile(r"\b(mahadasha|antardasha)s?\b", re.I)
_FULL_DATES: Final = (
    # 6 Jan 2038, 6 January, 2038
    (
        re.compile(rf"\b(\d{{1,2}})(?:st|nd|rd|th)?\s+({_MONTH_NAMES})\.?,?\s+(\d{{4}})\b", re.I),
        "dmy",
    ),
    # January 6, 2038
    (
        re.compile(rf"\b({_MONTH_NAMES})\.?\s+(\d{{1,2}})(?:st|nd|rd|th)?,?\s+(\d{{4}})\b", re.I),
        "mdy",
    ),
    # 2038-01-06
    (re.compile(r"\b(\d{4})-(\d{2})-(\d{2})\b"), "iso"),
)
_PARTIAL_DATES: Final = (
    (re.compile(rf"\b(\d{{1,2}})(?:st|nd|rd|th)?\s+({_MONTH_NAMES})\b\.?", re.I), "dm"),
    (re.compile(rf"\b({_MONTH_NAMES})\.?\s+(\d{{1,2}})(?:st|nd|rd|th)?\b", re.I), "md"),
)
_YEAR: Final = re.compile(r"\b(?:19|20)\d{2}\b")
# Words that may stand between a planet and the role word naming its period ("Mercury is the
# Mahadasha lord", "Jupiter (your 7th lord) Antardasha"), never a connector to another period.
_ROLE_AFTER: Final = re.compile(
    r"^(?:\s*\([^)]*\))?(?:\s+(?!(?:and|or|with|then|but|while|in|within|of|during|from|to|"
    r"inside)\b)[A-Za-z']+){0,3}?\s+(mahadasha|antardasha)s?\b",
    re.I,
)
# "Mahadasha is Jupiter", "the Antardashas mentioned are Jupiter", "the Antardasha of Venus".
_ROLE_BEFORE: Final = re.compile(
    r"^\s*(?:(?:[A-Za-z']+\s+){0,3}?(?:is|are|was|were)|of|:)\s*(?:the\s+)?$", re.I
)
# An Antardasha named with its Mahadasha ("Venus Antardasha in the Mercury Mahadasha",
# "the Mercury Mahadasha with the Ketu Antardasha", "Mercury Mahadasha, Ketu Antardasha").
_SEGMENT_JOIN: Final = re.compile(
    r"^\s*(?:,|in|within|inside|of|with|and|during)?\s*(?:the\s+)?$", re.I
)

PeriodBinding = tuple[str, str | None, int, int, int | None]  # planet, MD/AD, day, month, year


def _month_number(name: str) -> int:
    lowered = name.lower().rstrip(".")
    return 5 if lowered == "may" else _MONTHS[lowered]


def _dates(text: str) -> list[tuple[int, int, int, int | None]]:
    """(position, day, month, year or None) of every date in ``text``."""
    found: list[tuple[int, int, int, int | None]] = []
    taken: list[tuple[int, int]] = []
    for pattern, kind in _FULL_DATES:
        for match in pattern.finditer(text):
            if kind == "dmy":
                day, month, year = int(match[1]), _month_number(match[2]), int(match[3])
            elif kind == "mdy":
                day, month, year = int(match[2]), _month_number(match[1]), int(match[3])
            else:
                day, month, year = int(match[3]), int(match[2]), int(match[1])
            found.append((match.start(), day, month, year))
            taken.append(match.span())
    for pattern, kind in _PARTIAL_DATES:
        for match in pattern.finditer(text):
            if any(start <= match.start() < end for start, end in taken):
                continue
            day = int(match[1]) if kind == "dm" else int(match[2])
            month = _month_number(match[2] if kind == "dm" else match[1])
            if 1 <= day <= 31:
                found.append((match.start(), day, month, None))
                taken.append(match.span())
    return sorted(found)


def _period_mentions(text: str) -> list[tuple[str, str | None, int, int]]:
    """(planet, "MD"/"AD"/None, start, end) for every planet in ``text``."""
    planets = [(m.start(), m.end(), m.group().lower()) for m in _PLANET_RE.finditer(text)]
    mentions: list[tuple[str, str | None, int, int]] = []
    for index, (start, end, planet) in enumerate(planets):
        following = planets[index + 1][0] if index + 1 < len(planets) else len(text)
        previous = planets[index - 1][1] if index else 0
        role: str | None = None
        last = end
        after = _ROLE_AFTER.match(text[end:following])
        if after:
            role = "MD" if after.group(1).lower() == "mahadasha" else "AD"
            last = end + after.end()
        else:
            words = list(_ROLE_WORD.finditer(text, previous, start))
            if words and _ROLE_BEFORE.match(text[words[-1].end() : start]):
                role = "MD" if words[-1].group(1).lower() == "mahadasha" else "AD"
        mentions.append((planet, role, start, last))
    return mentions


def _period_bindings(text: str) -> list[PeriodBinding]:
    """Each date in ``text`` bound to the Dasha period it is stated for: the nearest period
    mention before it (else the first after it); an Antardasha named with its Mahadasha is one
    unit whose dates are the Antardasha's."""
    mentions = _period_mentions(text)
    if not mentions:
        return []
    units: list[tuple[int, int, str, str | None]] = []  # start, end, planet, role
    index = 0
    while index < len(mentions):
        planet, role, start, end = mentions[index]
        if index + 1 < len(mentions):
            other, other_role, other_start, other_end = mentions[index + 1]
            if (
                role is not None
                and other_role is not None
                and role != other_role
                and _SEGMENT_JOIN.match(text[end:other_start])
            ):
                target = (planet, role) if role == "AD" else (other, other_role)
                units.append((start, other_end, *target))
                index += 2
                continue
        units.append((start, end, planet, role))
        index += 1
    bindings: list[PeriodBinding] = []
    for position, day, month, year in _dates(text):
        before = [unit for unit in units if unit[0] < position]
        unit = before[-1] if before else units[0]
        bindings.append((unit[2], unit[3], day, month, year))
    return bindings


PeriodTable = Mapping[tuple[str, int, int], list[tuple[str | None, int | None, frozenset[int]]]]


def _period_table(items: Iterable[PacketItem]) -> PeriodTable:
    """Every (planet, day, month) the packet states for a period, with its role, year and the
    years named in the same sentence (for a date written without its year)."""
    table: dict[tuple[str, int, int], list[tuple[str | None, int | None, frozenset[int]]]] = {}
    for item in items:
        if item.kind == "glossary":
            continue
        for sentence in _SENTENCE_SPLIT.split(item.text):
            years = frozenset(int(year) for year in _YEAR.findall(sentence))
            for planet, role, day, month, year in _period_bindings(sentence):
                table.setdefault((planet, day, month), []).append((role, year, years))
    return table


def _period_stated(binding: PeriodBinding, table: PeriodTable) -> bool:
    planet, role, day, month, year = binding
    for stated_role, stated_year, years in table.get((planet, day, month), []):
        if role is not None and stated_role is not None and role != stated_role:
            continue
        if year is None or stated_year == year or (stated_year is None and year in years):
            return True
    return False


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
    periods = _period_table(packet.items)
    answer_text = " ".join(item.text for item in packet.items if item.kind != "glossary").lower()
    term_aliases = {
        entry.cite_id: tuple(alias.lower() for alias in entry.aliases) for entry in glossary.entries
    }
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
        ) or _period_or_coverage_rejection(paragraph, packet, periods, answer_text, term_aliases)
        if reason is not None:
            return Rejection(reason, index)
    return None


MIN_PARAGRAPH_CHARS: Final = 40


def _period_or_coverage_rejection(
    paragraph: _ParagraphOutput,
    packet: PlainWordsPacket,
    periods: PeriodTable,
    answer_text: str,
    term_aliases: Mapping[str, tuple[str, ...]],
) -> str | None:
    """Checks added after the pilot (NEXT-EXPLAIN-01): a date stated with a Dasha period must
    be stated for that same period in the packet; a "no date" paragraph must cite the item
    saying a reviewed timing indication applies, when one does; a term paragraph explains only
    terms the answer uses; a paragraph says something (at least 40 characters)."""
    if len(paragraph.text.strip()) < MIN_PARAGRAPH_CHARS:
        return "too_short"
    for sentence in re.split(r"(?<=[.!?;])\s+", paragraph.text):
        for binding in _period_bindings(sentence):
            if not _period_stated(binding, periods):
                return "period_date_not_in_input"
    if (
        paragraph.topic == "no_date_or_ranking"
        and packet.timing_match_ids
        and not set(paragraph.cites) & set(packet.timing_match_ids)
    ):
        return "timing_match_not_cited"
    if paragraph.topic == "term":
        for cite in paragraph.cites:
            aliases = term_aliases.get(cite)
            if aliases and not any(_alias_in(alias, answer_text) for alias in aliases):
                return "term_not_in_answer"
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
        for pair, relation in _related_pairs(clause, implied="placement"):
            if not _pairing_stated(pair, relation, clause, allowed_pairs):
                return f"pairing_not_in_input:{relation}"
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
        "answer they were just given. You explain the answer; you never add to it.",
        "You are not an astrology calculator. Every fact you mention is already in the "
        "packet. Never calculate or infer a position, house, lord, sign, period, number or "
        "date.",
        'Return exactly one JSON object: {"paragraphs": [{"topic": ..., "text": ..., "cites":'
        " [...]}]}. Write at most 6 paragraphs, in this order, and skip any paragraph whose "
        "material is not in the packet:",
        '1. "topic": "derivation" - the chart steps, in 3 to 6 short sentences: the Lagna, '
        "then each house sign in calculated_derivation, that sign's lord, and where the lord "
        "sits. Cite every derivation id you use.",
        '2. "topic": "derivation" - the Dasha steps, in 2 to 4 short sentences: the Moon\'s '
        "nakshatra at birth, its lord, so the first Mahadasha; then the Mahadasha and "
        "Antardashas the answer names, with the dates exactly as an answer sentence gives "
        "them. Cite those derivation ids and that answer sentence id.",
        '3. "topic": "term" - explain up to three terms the answer uses, each only with the '
        "words of its glossary entry. Cite those glossary ids (for example G:mahadasha).",
        '4. "topic": "rule" - the reviewed rule in plain language, reusing its own words; no '
        "meaning, example or consequence it does not state. Cite its evidence id (E1, ...).",
        '5. "topic": "no_date_or_ranking" - why there is no event date and no ranking, from '
        "the timing status, the limits and G:no_date_or_ranking. Cite those ids.",
        '6. "topic": "provisional" - only if provisional_items are present; say the item is '
        "provisional and not yet checked by the expert reviewer, and cite it and "
        "G:provisional.",
        "The topic value is exactly one of derivation, term, rule, no_date_or_ranking, "
        "provisional. Put ids only in cites, never in the text.",
        "Name each Dasha period exactly as an answer sentence names it (planet and Mahadasha "
        "or Antardasha) with that sentence's own dates; never move a date to another period.",
        "If reviewed_timing_applies_in lists ids, the no_date_or_ranking paragraph must say "
        "that the reviewed timing indication applies and cite one of those ids.",
        "Explain only terms the answer itself uses.",
        "Rules for every paragraph: copy planet, sign and house names, numbers and dates "
        "exactly as the cited items give them; a paragraph may mention only what its cited "
        "items contain; never repeat a sentence; one step per sentence.",
        "Never write: will, likely, expect, predict, prediction, promise, good, bad, strong, "
        "weak, favourable, better, worse, more, less, higher, lower, top, significant, "
        "certain, definitely, soon. Never compare or rank periods. Never mention remedies, "
        "health, death, a child's sex, a source, a verse or a reviewer that the cited items "
        "do not name.",
    )
)


Outcome = Literal[
    "accepted", "rejected", "invalid_schema", "timeout", "provider_failed", "cache_hit"
]


@dataclass(frozen=True)
class PlainWordsTrace:
    """One explainer call, for an observer (the real-model gate): never logged."""

    packet: PlainWordsPacket
    outcome: Outcome
    reason: str | None
    paragraph: int | None
    raw_output: str | None
    latency_ms: int
    input_tokens: int | None
    output_tokens: int | None
    explanation: PlainWordsExplanation | None


class _Cache:
    """A bounded, process-local, thread-safe LRU of explainer outcomes by answer hash (the
    packet's SHA-256, the prompt and validator versions and the provider/model).  A rejected
    answer is cached too, so it is not paid for again; a timeout or provider failure is not."""

    def __init__(self, size: int) -> None:
        self._size = size
        self._lock = Lock()
        self._items: OrderedDict[str, PlainWordsExplanation | None] = OrderedDict()

    def get(self, key: str) -> tuple[bool, PlainWordsExplanation | None]:
        with self._lock:
            if key not in self._items:
                return False, None
            self._items.move_to_end(key)
            return True, self._items[key]

    def put(self, key: str, value: PlainWordsExplanation | None) -> None:
        with self._lock:
            self._items[key] = value
            self._items.move_to_end(key)
            while len(self._items) > self._size:
                self._items.popitem(last=False)

    def clear(self) -> None:
        with self._lock:
            self._items.clear()


PLAIN_WORDS_CACHE: Final = _Cache(512)
_POOL: Final = ThreadPoolExecutor(max_workers=4, thread_name_prefix="plain-words")
DEFAULT_DEADLINE_SECONDS: Final = 12.0
VALIDATOR_VERSION: Final = "plain-words-validator-v1"


class PlainWordsExplainer:
    """Calls the model once per answer (cached by answer hash) and returns a validated
    explanation, or None.  Never raises: a timeout, a provider failure, invalid output or a
    rejected paragraph all fall back silently to the deterministic answer (counted, logged)."""

    def __init__(
        self,
        transport: LanguageModelTransport,
        glossary: Glossary | None = None,
        *,
        deadline_seconds: float = DEFAULT_DEADLINE_SECONDS,
        cache: _Cache | None = PLAIN_WORDS_CACHE,
        cache_namespace: str = "",
        observer: Callable[[PlainWordsTrace], None] | None = None,
    ) -> None:
        self._transport = transport
        self._glossary = glossary or active_glossary()
        self._deadline_seconds = deadline_seconds
        self._cache = cache
        self._namespace = cache_namespace or type(transport).__name__
        self._observer = observer

    @property
    def glossary(self) -> Glossary:
        return self._glossary

    def explain(self, packet: PlainWordsPacket) -> PlainWordsExplanation | None:
        key = hashlib.sha256(
            "|".join(
                (packet.content_sha256(), PROMPT_VERSION, VALIDATOR_VERSION, self._namespace)
            ).encode()
        ).hexdigest()
        if self._cache is not None:
            hit, cached = self._cache.get(key)
            if hit:
                PLAIN_WORDS_COUNTER.increment("cache_hit")
                explanation = cached.model_copy(update={"cached": True}) if cached else None
                self._trace(packet, "cache_hit", None, None, None, 0, None, None, explanation)
                return explanation
        PLAIN_WORDS_COUNTER.increment("attempted")
        request = CompositionProviderRequest(
            system_instructions=_INSTRUCTIONS,
            user_payload_json=json.dumps(packet.model_payload(), ensure_ascii=False),
        )
        started = time.monotonic()
        future = _POOL.submit(self._transport.complete, request)
        try:
            response = future.result(timeout=self._deadline_seconds)
        except FutureTimeout:
            future.cancel()
            latency = _elapsed_ms(started)
            total = PLAIN_WORDS_COUNTER.increment("timeout")
            _LOGGER.warning("plain_words_timeout latency_ms=%d total=%d", latency, total)
            self._trace(packet, "timeout", None, None, None, latency, None, None, None)
            return None
        except Exception:  # noqa: BLE001 - any provider error falls back silently
            latency = _elapsed_ms(started)
            total = PLAIN_WORDS_COUNTER.increment("provider_failed")
            _LOGGER.warning("plain_words_provider_failed latency_ms=%d total=%d", latency, total)
            self._trace(packet, "provider_failed", None, None, None, latency, None, None, None)
            return None
        latency = _elapsed_ms(started)
        tokens = (response.input_tokens, response.output_tokens)
        try:
            output = _Output.model_validate_json(response.output_json)
        except ValidationError:
            self._reject("invalid_schema", -1, response.model_id, latency)
            self._remember(key, None)
            self._trace(
                packet,
                "invalid_schema",
                "invalid_schema",
                -1,
                response.output_json,
                latency,
                *tokens,
                None,
            )
            return None
        cleaned = _without_inline_markers(output.paragraphs, packet)
        if cleaned is None:
            self._reject("inline_citation_not_cited", -1, response.model_id, latency)
            self._remember(key, None)
            self._trace(
                packet,
                "rejected",
                "inline_citation_not_cited",
                -1,
                response.output_json,
                latency,
                *tokens,
                None,
            )
            return None
        output = _Output(paragraphs=cleaned)
        rejection = validate_plain_words(output.paragraphs, packet, self._glossary)
        if rejection is not None:
            self._reject(rejection.reason, rejection.paragraph, response.model_id, latency)
            self._remember(key, None)
            self._trace(
                packet,
                "rejected",
                rejection.reason,
                rejection.paragraph,
                response.output_json,
                latency,
                *tokens,
                None,
            )
            return None
        PLAIN_WORDS_COUNTER.increment("accepted")
        _LOGGER.info(
            "plain_words_accepted paragraphs=%d model_id=%s latency_ms=%d input_tokens=%s "
            "output_tokens=%s",
            len(output.paragraphs),
            response.model_id,
            latency,
            response.input_tokens,
            response.output_tokens,
        )
        items = packet.by_id()
        explanation = PlainWordsExplanation(
            glossary_id=self._glossary.glossary_id,
            glossary_version=self._glossary.version,
            glossary_status=self._glossary.status,
            provider_id=response.provider_id,
            model_id=response.model_id,
            input_sha256=packet.content_sha256(),
            latency_ms=latency,
            input_tokens=response.input_tokens,
            output_tokens=response.output_tokens,
            paragraphs=tuple(_resolved(paragraph, items) for paragraph in output.paragraphs),
        )
        self._remember(key, explanation)
        self._trace(
            packet, "accepted", None, None, response.output_json, latency, *tokens, explanation
        )
        return explanation

    def _remember(self, key: str, value: PlainWordsExplanation | None) -> None:
        if self._cache is not None:
            self._cache.put(key, value)

    def _trace(
        self,
        packet: PlainWordsPacket,
        outcome: Outcome,
        reason: str | None,
        paragraph: int | None,
        raw: str | None,
        latency: int,
        input_tokens: int | None,
        output_tokens: int | None,
        explanation: PlainWordsExplanation | None,
    ) -> None:
        if self._observer is not None:
            self._observer(
                PlainWordsTrace(
                    packet,
                    outcome,
                    reason,
                    paragraph,
                    raw,
                    latency,
                    input_tokens,
                    output_tokens,
                    explanation,
                )
            )

    @staticmethod
    def _reject(reason: str, paragraph: int, model_id: str, latency: int) -> None:
        total = PLAIN_WORDS_COUNTER.increment(f"rejected:{reason}")
        _LOGGER.warning(
            "plain_words_rejected reason=%s paragraph=%d model_id=%s latency_ms=%d total=%d",
            reason,
            paragraph,
            model_id,
            latency,
            total,
        )


_INLINE_MARKER: Final = re.compile(r"\s*[(\[]\s*((?:G:)?\w+(?:\s*,\s*(?:G:)?\w+)*)\s*[)\]]")


def _without_inline_markers(
    paragraphs: Sequence[_ParagraphOutput], packet: PlainWordsPacket
) -> list[_ParagraphOutput] | None:
    """Citation markers the model wrote into the text ("(D1)", "(D6, D8)", "[G:mahadasha]")
    are removed from it; each must also be in the paragraph's ``cites`` (else None: the
    explanation is rejected).  Parentheses holding anything but packet ids are kept."""
    ids = set(packet.by_id())
    cleaned: list[_ParagraphOutput] = []
    for paragraph in paragraphs:
        text = paragraph.text
        for match in reversed(list(_INLINE_MARKER.finditer(text))):
            names = [name.strip() for name in match.group(1).split(",")]
            if not all(name in ids for name in names):
                continue  # ordinary parentheses, e.g. "(primary)"
            if not set(names) <= set(paragraph.cites):
                return None
            text = text[: match.start()] + text[match.end() :]
        text = re.sub(r"\s+([.,;:])", r"\1", " ".join(text.split()))
        cleaned.append(paragraph.model_copy(update={"text": text}))
    return cleaned


def _elapsed_ms(started: float) -> int:
    return int((time.monotonic() - started) * 1000)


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
