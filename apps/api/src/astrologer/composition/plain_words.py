"""NEXT-EXPLAIN-01/02: the "In plain words" explainer and its fail-closed validator.

Under a domain answer, a language model explains, in the patient voice of a senior astrologer
teaching a newcomer, what the deterministic answer already contains: how each calculated fact
was derived, the terms it uses (only from the fixed glossary), the reviewed rule in plain
language, why there is no date or ranking, and provisional items (only when the toggle is on).

NEXT-EXPLAIN-02 "facts by reference" (owner decision, 2026-12-02): the model never writes a
date, a period, a placement, a planet, a sign, a house or a number.  It writes references to
ids in its input (``{period:p3}``, ``{fact:lord7}``, ``{rule:r1}``, ``{gloss:mahadasha}``,
``{answer:a2}``, ``{prov:v1}``) and the app renders each reference from the answer: the same
text the deterministic answer shows.  A Dasha period therefore always carries its own dates.

The model reads a closed packet (:class:`PlainWordsPacket`) built from the structured answer
only.  It never sees the question text, birth details, held text or review-pack content.  It
returns JSON paragraphs; the references in each paragraph are its citations.

NEXT-EXPLAIN-03 data minimisation (``plain-words-packet-v3``): the provider receives each
reference with its type and a fixed role ("the sign of your tenth house", "an Antardasha the
answer names, with its dates"), never the text it renders, with two exceptions so the model can
explain them in plain words (owner decision, 2026-12-02): the admitted text of each reviewed and
provisional rule the answer shows (its statement exactly as admitted, without the chart's
placement sentence) and the text of each glossary entry the answer uses.  No date, degree,
longitude, Lagna sign, chart placement or house position leaves the app; the app still renders
every reference from the answer.

:func:`validate_plain_words` rejects a paragraph with an unknown or malformed reference, any
literal number, date, planet, sign, nakshatra or house in the model's own words, two facts
joined by anything but "and"/"or", new interpretive or outcome wording, ranking or certainty
wording, or a wording-guard violation (every existing guard is reused).  One rejected
paragraph drops the whole explanation: the page then shows only the deterministic answer, and
the rejection is counted and logged (reason code only, no text).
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

from astrologer.astrology.chart import Nakshatra
from astrologer.composition.children_domain_guard import children_domain_violation
from astrologer.composition.children_guard import (
    CHILD_HELD_NOTICE,
    SOURCE_HELD_NOTICE,
    child_wording_violation,
)
from astrologer.composition.comparison_guard import ranking_violation
from astrologer.composition.education_guard import education_wording_violation
from astrologer.composition.evaluative_guard import evaluative_violation
from astrologer.composition.explainer_usage import ExplainerUsage
from astrologer.composition.marriage_guard import marriage_wording_violation
from astrologer.composition.models import (
    PLAIN_WORDS_PARAGRAPH_MAX_CHARS,
    CompositionProviderRequest,
    LanguageModelTransport,
    PlainWordsExplanation,
    PlainWordsParagraph,
)
from astrologer.composition.property_guard import property_wording_violation
from astrologer.composition.wealth_guard import wealth_wording_violation
from astrologer.knowledge.glossary import Glossary, active_glossary

_LOGGER = logging.getLogger(__name__)

PACKET_VERSION: Final = "plain-words-packet-v3"
MAX_PARAGRAPHS: Final = 8

# What a reference can point to.  "answer": an answer sentence, the timing status or a limit,
# verbatim; "period": one Dasha period with its own dates, as the answer states it; "fact": one
# calculated derivation step; "rule": a reviewed rule (placement and statement, verbatim);
# "prov": a provisional item (toggle on only); "gloss": a glossary entry.
PacketKind = Literal["answer", "period", "fact", "rule", "prov", "gloss"]
# Kinds rendered as one or more whole sentences: a reference to one stands as its own sentence.
SENTENCE_KINDS: Final = frozenset({"answer", "rule", "prov", "gloss"})
# Kinds rendered inside a sentence: a fact is a clause, a period a noun phrase.
CLAUSE_KINDS: Final = frozenset({"fact", "period"})
_GROUPS: Final[Mapping[str, str]] = {
    "answer": "answer_sentences",
    "period": "periods",
    "fact": "facts",
    "rule": "rules",
    "prov": "provisional_items",
    "gloss": "glossary",
}
REFERENCE_RE: Final = re.compile(r"\{(answer|period|fact|rule|prov|gloss):([a-z0-9_]{1,40})\}")


class _Frozen(BaseModel):
    model_config = ConfigDict(frozen=True, extra="forbid")


class PacketItem(_Frozen):
    """One referable piece of the deterministic answer (or one glossary entry).  ``text`` is
    exactly what a reference to it renders; it stays in the app.  ``role`` is all the model
    reads about the item (NEXT-EXPLAIN-03): a fixed description that holds no birth-derived
    value (no date, degree, sign, nakshatra, planet placement or house position)."""

    id: str = Field(pattern=r"^(answer|period|fact|rule|prov|gloss):[a-z0-9_]{1,40}$")
    kind: PacketKind
    label: str | None = None
    text: str = Field(min_length=1)
    role: str = ""
    # The fixed text the provider may read (NEXT-EXPLAIN-03): a reviewed or provisional rule's
    # statement exactly as admitted (never its placement sentence), or a glossary entry the
    # answer uses.  None for everything else, which the provider knows by its role only.
    provider_text: str | None = None
    evidence_item_ids: tuple[str, ...] = ()
    fact_ids: tuple[str, ...] = ()
    rule_ids: tuple[str, ...] = ()

    @property
    def reference(self) -> str:
        return "{" + self.id + "}"


# The role sent for an item built without one (the builder gives every item a role).
_DEFAULT_ROLES: Final[Mapping[str, str]] = {
    "answer": "a sentence of the answer",
    "period": "a Dasha period the answer names, with its dates",
    "fact": "one calculated step behind the answer",
    "rule": "a reviewed rule: its placement and statement",
    "prov": "a provisional item: its placement and statement",
    "gloss": "glossary entry",
}


class PlainWordsPacket(_Frozen):
    """The closed input of the explainer: the structured answer, nothing else.  Only
    :meth:`model_payload` (references and roles) is sent to the provider."""

    packet_version: Literal["plain-words-packet-v3"] = PACKET_VERSION
    domain: str
    timing_status: str | None = None
    include_provisional: bool = False
    items: tuple[PacketItem, ...] = Field(min_length=1)
    # Items that state a reviewed timing indication applies (a "no date" paragraph must
    # reference one).
    timing_match_ids: tuple[str, ...] = ()
    # Glossary entry ids whose term the answer uses (a "term" paragraph may explain only these;
    # the validator checks the same thing against the answer text).
    terms_in_answer: tuple[str, ...] = ()

    def by_id(self) -> dict[str, PacketItem]:
        return {item.id: item for item in self.items}

    def no_date_citation(self) -> tuple[str, ...]:
        """The reference the "no date" paragraph must include: the timing status line whenever
        the answer has one (whether or not a reviewed timing indication applies, so the choice
        itself says nothing about the chart), else the first item saying an indication
        applies.  Every choice satisfies ``timing_match_not_cited``."""
        status = next((item.id for item in self.items if item.label == "timing status"), None)
        if status is not None and (status in self.timing_match_ids or not self.timing_match_ids):
            return (status,)
        return self.timing_match_ids[:1]

    def model_payload(self) -> dict[str, object]:
        """What the model reads (NEXT-EXPLAIN-03): each reference with its type (the group it
        is listed in) and its role, never the text it renders; a rule's admitted statement and
        a used glossary entry's text as ``text``."""
        groups: dict[str, list[dict[str, object]]] = {}
        terms = set(self.terms_in_answer)
        for item in self.items:
            entry: dict[str, object] = {
                "ref": item.reference,
                "role": item.role or _DEFAULT_ROLES[item.kind],
            }
            if item.kind == "gloss":
                entry["answer_uses_term"] = item.id.removeprefix("gloss:") in terms
            if item.provider_text is not None:
                entry["text"] = item.provider_text
            groups.setdefault(_GROUPS[item.kind], []).append(entry)
        return {
            "domain": self.domain,
            "provisional_items_allowed": self.include_provisional,
            "no_date_paragraph_must_cite": [
                "{" + item_id + "}" for item_id in self.no_date_citation()
            ],
            **groups,
        }

    def content_sha256(self) -> str:
        payload = json.dumps(self.model_dump(mode="json"), sort_keys=True, ensure_ascii=False)
        return hashlib.sha256(payload.encode()).hexdigest()


# --- the model's output ---------------------------------------------------------------------


# The live model's topics (NEXT-PLAINWORDS-01 added "dasha" for the deterministic panel only).
_ModelTopic = Literal["derivation", "term", "rule", "no_date_or_ranking", "provisional"]


class _ParagraphOutput(BaseModel):
    model_config = ConfigDict(frozen=True, extra="forbid", strict=True)

    topic: _ModelTopic
    text: str = Field(min_length=1, max_length=1200)


class _Output(BaseModel):
    model_config = ConfigDict(frozen=True, extra="forbid", strict=True)

    paragraphs: list[_ParagraphOutput] = Field(min_length=1, max_length=MAX_PARAGRAPHS)


OUTPUT_JSON_SCHEMA: Final[dict[str, object]] = {
    "type": "object",
    "properties": {
        "paragraphs": {
            "type": "array",
            "items": {
                "type": "object",
                "properties": {
                    "topic": {
                        "type": "string",
                        "enum": ["derivation", "term", "rule", "no_date_or_ranking", "provisional"],
                    },
                    "text": {"type": "string"},
                },
                "required": ["topic", "text"],
                "additionalProperties": False,
            },
        }
    },
    "required": ["paragraphs"],
    "additionalProperties": False,
}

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
_NAKSHATRA_NAMES: Final = tuple(
    sorted(
        {word for n in Nakshatra for word in n.value.split("_") if len(word) > 4},
        key=len,
        reverse=True,
    )
)
_NAKSHATRA_RE: Final = re.compile(rf"\b({'|'.join(_NAKSHATRA_NAMES)})\b", re.I)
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
_DIGITS_RE: Final = re.compile(r"\d+")
_MONTH_RE: Final = re.compile(rf"\b({'|'.join(sorted(_MONTHS, key=len, reverse=True))})\b\.?", re.I)
_CARDINAL_RE: Final = re.compile(rf"\b({'|'.join(_CARDINAL_WORDS)})\b", re.I)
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


# --- entity extraction (literal chart names and house references) ---------------------------

Entity = tuple[str, str]  # ("P", "saturn") | ("S", "leo") | ("H", "6") | ("L", "10")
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


NEGATED: Final = re.compile(r"\b(?:not|no|none|neither|nor|unknown|whether)\b|n't\b", re.I)


def _words(text: str) -> set[str]:
    return {word.lower().removesuffix("'s") for word in _WORD_RE.findall(text)}


def _word_present(word: str, words: set[str]) -> bool:
    candidates = {word, word + "s", word + "es", word.removesuffix("s"), word.removesuffix("es")}
    return bool(candidates & words)


def _sentences(texts: Iterable[str]) -> list[str]:
    return [
        sentence.strip()
        for text in texts
        for sentence in re.split(r"(?<=[.!?])\s+", text)
        if sentence.strip()
    ]


def literal_fact(text: str) -> str | None:
    """The first literal fact in ``text`` (the model's own words, references removed), as a
    rejection reason, else None: a number (digits or spelled out), a month, a planet, sign or
    nakshatra name, or a house or house-lord reference.  Under "facts by reference" the app
    renders every one of these from the answer; the model may not write one."""
    if _DIGITS_RE.search(text) or _CARDINAL_RE.search(text):
        return "literal_number"
    if _MONTH_RE.search(text):
        return "literal_date"
    if _PLANET_RE.search(text) or _SIGN_RE.search(text) or _NAKSHATRA_RE.search(text):
        return "literal_chart_name"
    if any(kind in {"H", "L"} for kind, _value in _entities(text)):
        return "literal_house"
    return None


# --- references: parsing and rendering ------------------------------------------------------


@dataclass(frozen=True)
class _Segment:
    """A paragraph split into the model's own text and its references, in order."""

    text: str  # the model's own words before this reference (or after the last one)
    reference: str | None  # the referenced item id, None for the tail


def _segments(text: str) -> list[_Segment]:
    segments: list[_Segment] = []
    position = 0
    for match in REFERENCE_RE.finditer(text):
        segments.append(_Segment(text[position : match.start()], match.group()[1:-1]))
        position = match.end()
    segments.append(_Segment(text[position:], None))
    return segments


def references(text: str) -> tuple[str, ...]:
    """The item ids ``text`` references, in order, each once."""
    return tuple(dict.fromkeys(match.group()[1:-1] for match in REFERENCE_RE.finditer(text)))


def own_words(text: str) -> str:
    """The model's own words: ``text`` with every reference blanked."""
    return REFERENCE_RE.sub(" ", text)


_SENTENCE_START: Final = re.compile(r"(?:^|[.!?])\s*$")


def render(text: str, items: Mapping[str, PacketItem]) -> tuple[str, tuple[str, ...]]:
    """``text`` with every reference replaced by its item's text, and the rendered pieces.  A
    piece at the start of a sentence starts with a capital; a full stop the model put after a
    sentence-kind reference that already ends with one is dropped."""
    out: list[str] = []
    pieces: list[str] = []
    skip_full_stop = False
    for segment in _segments(text):
        own = segment.text
        if skip_full_stop and own.startswith("."):
            own = own[1:]
        out.append(own)
        skip_full_stop = False
        if segment.reference is None:
            continue
        item = items[segment.reference]
        piece = item.text
        if _SENTENCE_START.search("".join(out)):
            piece = piece[:1].upper() + piece[1:]
        out.append(piece)
        pieces.append(piece)
        skip_full_stop = item.kind in SENTENCE_KINDS and piece.endswith((".", "?", "!"))
    rendered = re.sub(r"\s+([.,;:])", r"\1", " ".join("".join(out).split()))
    return rendered, tuple(pieces)


# Between two facts or periods in one sentence the model may write only these words: the app
# states every relation between facts, so the model lists facts and never links them.
_JOIN_WORDS: Final = frozenset({"and", "or", "also"})
_BOUNDARY: Final = re.compile(r"[.!?;]")
# NEXT-EXPLAIN-PREVIEW-02 (owner-approved, 2026-12-03): a fact reference renders a whole clause,
# so it starts its sentence, follows one step word at a sentence start, or follows "and"/"or"
# right after another fact or period (gate run 5, Sample 16: "Another step is Mercury is in …").
_STEP_LEAD_IN: Final = re.compile(r"(?:^|[.!?]\s+)\s*(?:First|Next|Then|Finally),\s*$", re.I)
_STEP_WORD_AT_END: Final = re.compile(r"(?:First|Next|Then|Finally),\s*$", re.I)
_SENTENCE_END: Final = re.compile(r"[.!?]\s*$")
_FACT_JOIN: Final = re.compile(r"\s*,?\s*(?:and|or)\s+", re.I)


def _fact_reference_placed(before: str, previous: "PacketItem | None") -> bool:
    if not before.strip():
        return previous is None or previous.kind in SENTENCE_KINDS
    if _SENTENCE_END.search(before) or _STEP_LEAD_IN.search(before):
        return True
    return (
        previous is not None
        and previous.kind in CLAUSE_KINDS
        and _FACT_JOIN.fullmatch(before) is not None
    )


def _placement_rejection(
    segments: Sequence[_Segment], items: Mapping[str, PacketItem]
) -> str | None:
    """A sentence-kind reference stands as its own sentence (it may follow a lead-in ending
    with a colon); two clause-kind references in one sentence are joined only by "and"/"or"."""
    previous: PacketItem | None = None
    for index, segment in enumerate(segments):
        if segment.reference is None:
            break
        item = items[segment.reference]
        before = segment.text
        following = segments[index + 1].text
        if item.kind in SENTENCE_KINDS:
            starts = (
                (previous is None and not before.strip())
                or re.search(r"[.!?:]\s*$", before) is not None
                or (previous is not None and previous.kind in SENTENCE_KINDS and not before.strip())
            )
            ends = re.match(r"^\.?(?:\s*$|\s+(?=[A-Z\"'(]))", following) is not None or (
                index + 1 < len(segments) - 1 and not following.strip(" .")
            )
            if not (starts and ends):
                return "sentence_reference_inside_sentence"
        elif (
            previous is not None
            and previous.kind in CLAUSE_KINDS
            and not _BOUNDARY.search(before)
            and not _words(before) <= _JOIN_WORDS
        ):
            return "references_joined_by_claim"
        elif item.kind == "fact" and not _fact_reference_placed(before, previous):
            return "fact_reference_inside_sentence"
        previous = item
    return None


# NEXT-EXPLAIN-PREVIEW-02 (owner-approved, 2026-12-03): no counting or enumeration in the model's
# own words ("Here is the first term … Here is another …", "Last, the answer uses:", "The
# second is this").  The step words "First,", "Next,", "Then," and "Finally," are allowed only as
# the lead-in of a fact reference at a sentence start (the derivation's steps).
_COUNTING_RE: Final = re.compile(
    rf"\b(?:{'|'.join(_ORDINAL_WORDS)}|firstly|secondly|thirdly|lastly|last|another|both|"
    r"several|few|next|then|finally)\b",
    re.I,
)


def _counting_word(segments: Sequence[_Segment], items: Mapping[str, PacketItem]) -> str | None:
    """The first counting or enumeration word in the model's own words, else None."""
    own: list[str] = []
    for segment in segments:
        text = segment.text
        if (
            segment.reference is not None
            and items[segment.reference].kind == "fact"
            and _STEP_LEAD_IN.search(text) is not None
        ):
            text = _STEP_WORD_AT_END.sub("", text)  # the allowed step word itself
        own.append(text)
    match = _COUNTING_RE.search(" ".join(own))
    return match.group() if match else None


_COPY_WORDS: Final = 8


def _normalised(text: str) -> str:
    return " ".join(re.findall(r"[a-z0-9']+", text.lower()))


def _copies_packet_text(own: str, packet: PlainWordsPacket) -> bool:
    """True when the model's own words repeat a run of eight or more words of any packet item
    (a reference renders that text; the model writes connecting words, never the content)."""
    words = _normalised(own).split()
    if len(words) < _COPY_WORDS:
        return False
    texts = [f" {_normalised(item.text)} " for item in packet.items]
    for start in range(len(words) - _COPY_WORDS + 1):
        run = " " + " ".join(words[start : start + _COPY_WORDS]) + " "
        if any(run in text for text in texts):
            return True
    return False


# --- the validator --------------------------------------------------------------------------


@dataclass(frozen=True)
class Rejection:
    reason: str
    paragraph: int


MIN_PARAGRAPH_CHARS: Final = 40
MAX_GLOSSARY_PER_PARAGRAPH: Final = 3
NO_DATE_ENTRY: Final = "gloss:no_date_or_ranking"


def validate_plain_words(
    paragraphs: Sequence[_ParagraphOutput],
    packet: PlainWordsPacket,
    glossary: Glossary,
) -> Rejection | None:
    """The first rejected paragraph and why, or None when every paragraph passes."""
    items = packet.by_id()
    answer_text = " ".join(item.text for item in packet.items if item.kind != "gloss").lower()
    term_aliases = {
        f"gloss:{entry.id}": tuple(alias.lower() for alias in entry.aliases)
        for entry in glossary.entries
    }
    tech_aliases = {
        entry_id: tuple(alias.lower() for alias in entry.aliases)
        for entry_id in _TECH_ENTRY_IDS
        if (entry := glossary.entry(entry_id)) is not None
    }
    vocabulary = _meaning_vocabulary()
    for index, paragraph in enumerate(paragraphs):
        reason = _reference_rejection(paragraph, packet, items) or _content_rejection(
            paragraph, packet, items, tech_aliases, vocabulary, answer_text, term_aliases
        )
        if reason is not None:
            return Rejection(reason, index)
    return None


def _reference_rejection(
    paragraph: _ParagraphOutput, packet: PlainWordsPacket, items: Mapping[str, PacketItem]
) -> str | None:
    """References: well formed, known, each once, at least one; provisional items only in a
    labelled provisional paragraph; a term paragraph references a glossary entry; then the
    model's own words carry no literal fact, and references sit where they cannot be linked
    into a new claim."""
    text = paragraph.text
    own = own_words(text)
    if "{" in own or "}" in own:
        return "malformed_reference"
    found = [match.group()[1:-1] for match in REFERENCE_RE.finditer(text)]
    if any(reference not in items for reference in found):
        return "unknown_reference"
    if not found:
        return "uncited_paragraph"
    if len(set(found)) != len(found):
        return "duplicate_reference"
    literal = literal_fact(own)
    if literal is not None:
        return literal
    if _copies_packet_text(own, packet):
        return "copied_reference_text"
    cited = [items[reference] for reference in found]
    cites_provisional = any(item.kind == "prov" for item in cited)
    if paragraph.topic == "provisional":
        if not packet.include_provisional or not cites_provisional:
            return "provisional_without_provisional_item"
        if "provisional" not in own.lower():
            return "provisional_not_labelled"
    elif cites_provisional:
        return "provisional_item_outside_provisional_paragraph"
    if paragraph.topic == "term" and not any(item.kind == "gloss" for item in cited):
        return "term_without_glossary_entry"
    # NEXT-EXPLAIN-PREVIEW (owner-approved, 2026-12-03): a "rule" paragraph cites a reviewed
    # rule.  Gate run 2 showed answer sentences and the glossary's definition of a reviewed
    # rule presented as "the reviewed rule the answer quotes" where the answer shows none.
    if paragraph.topic == "rule" and not any(item.kind == "rule" for item in cited):
        return "rule_without_rule_reference"
    # NEXT-EXPLAIN-PREVIEW-02 (owner-approved, 2026-12-03): no glossary dump (gate run 5: 15 of
    # 18 term paragraphs cited five to fifteen entries), and the "no date" paragraph cites the
    # no-date entry (Sample 18 listed the answer's sentences instead).
    if sum(item.kind == "gloss" for item in cited) > MAX_GLOSSARY_PER_PARAGRAPH:
        return "too_many_glossary_entries"
    if paragraph.topic == "no_date_or_ranking" and NO_DATE_ENTRY not in found:
        return "no_date_without_no_date_entry"
    return _placement_rejection(_segments(text), items)


def _content_rejection(
    paragraph: _ParagraphOutput,
    packet: PlainWordsPacket,
    items: Mapping[str, PacketItem],
    tech_aliases: Mapping[str, tuple[str, ...]],
    vocabulary: frozenset[str],
    answer_text: str,
    term_aliases: Mapping[str, tuple[str, ...]],
) -> str | None:
    """The model's own words: no banned term, technical term or meaning word its references
    do not carry, no uncited source or timing phrase, no ranking, evaluative or certainty
    wording, every wording guard; then coverage (length, timing indication, terms used)."""
    own = own_words(paragraph.text)
    lowered = own.lower()
    cited_ids = references(paragraph.text)
    cited = [items[reference] for reference in cited_ids]
    cited_text = " ".join(item.text for item in cited)
    cited_lower = cited_text.lower()
    rendered, pieces = render(paragraph.text, items)
    if any(held.lower() in lowered for held in _HELD_TEXTS) or _STRICT_BANNED.search(own):
        return "banned_term"
    for aliases in tech_aliases.values():
        if any(_alias_in(alias, lowered) for alias in aliases) and not any(
            _alias_in(alias, cited_lower) for alias in aliases
        ):
            return "uncited_term"
    cited_words = _words(cited_text)
    for word in _words(own):
        if word in vocabulary and not _word_present(word, cited_words):
            return "new_interpretation"
    for match in _MUST_BE_CITED.finditer(own):
        if match.group().lower() not in cited_lower:
            return "uncited_source_or_timing_claim"
    # Wording guards over the rendered paragraph, the rendered answer text excluded where the
    # pipeline excludes admitted text (it is the answer's own, already guarded, text).
    if child_wording_violation(rendered) is not None:
        return "children_wording"
    if ranking_violation(own) is not None:
        return "ranking_wording"
    if _counting_word(_segments(paragraph.text), items) is not None:
        return "counting_wording"
    if evaluative_violation(rendered, pieces) is not None:
        return "evaluative_wording"
    for sentence in _sentences([own]):
        if _CERTAINTY_RE.search(sentence) and not _LIMITATION_POSTURE.search(sentence):
            return "certainty_wording"
    for domain, guard in _DOMAIN_GUARDS.items():
        bad = guard(rendered, pieces)
        if bad is not None and (domain == packet.domain or bad.lower() not in cited_lower):
            return "domain_wording"
    # Coverage (checks added after the NEXT-EXPLAIN-01 pilot).
    if len(rendered.strip()) < MIN_PARAGRAPH_CHARS:
        return "too_short"
    # NEXT-EXPLAIN-PREVIEW: longer than an explanation paragraph may be (gate run 4: building
    # such an explanation raised, and the answer endpoint answered 503).
    if len(rendered) > PLAIN_WORDS_PARAGRAPH_MAX_CHARS:
        return "too_long"
    if (
        paragraph.topic == "no_date_or_ranking"
        and packet.timing_match_ids
        and not set(cited_ids) & set(packet.timing_match_ids)
    ):
        return "timing_match_not_cited"
    if paragraph.topic == "term":
        for cite in cited_ids:
            term = term_aliases.get(cite)
            if term and not any(_alias_in(alias, answer_text) for alias in term):
                return "term_not_in_answer"
    return None


def _alias_in(alias: str, text: str) -> bool:
    return re.search(rf"(?<![\w]){re.escape(alias)}(?![\w])", text) is not None


def terms_used(items: Sequence[PacketItem], glossary: Glossary) -> tuple[str, ...]:
    """The glossary entry ids whose term the answer uses: the same test ``term_not_in_answer``
    applies to a term paragraph (an alias in the text of the packet's non-glossary items)."""
    answer_text = " ".join(item.text for item in items if item.kind != "gloss").lower()
    return tuple(
        entry.id
        for entry in glossary.entries
        if not entry.aliases
        or any(_alias_in(alias.lower(), answer_text) for alias in entry.aliases)
    )


# --- the explainer --------------------------------------------------------------------------

PROMPT_VERSION: Final = "plain-words-prompt-v7"
# NEXT-EXPLAIN-03: the model reads references and roles (never the rendered text), plus the
# admitted text of the rules the answer shows and the glossary entries it uses.  v4 (after gate
# run 1, 8% accepted): paragraph count, colons before sentence references, one-word lead-ins
# before facts, no number words, short fresh plain-word sentences, never echo a role's words,
# and a worked example.  v5 (NEXT-EXPLAIN-PREVIEW, after reading the gate-run-2 samples): the
# worked example's rule sentence ("In plain words, it is a statement about this placement,
# given as context.", copied into about 15 of 20 samples) and its term lead-ins ("Here is one
# ... another", which invited "a third", "two more") are gone; no counting words; no technical
# term without a glossary entry in the same paragraph; no "rule" paragraph without a listed
# rule (validator v3 rejects one); one "term" paragraph at most.  Gate run 3 (v5): 9.6%
# accepted; its own rule-paragraph instruction ("say what the rule's text says, in simpler
# words") led to paraphrases with new meaning words and house ordinals, and the model still
# counted ("Two more terms", "A few more ideas": "more" is a ranking word), echoed "kāraka" and
# announced houses ("Now for the eleventh house").  v6 (one adjustment after gate run 3): the
# rule reference stands after its lead-in with nothing after it; {gloss:reviewed_rule} belongs
# in the term paragraph; exactly one term paragraph; no "more", "point" or announcing words.
# v7 (NEXT-EXPLAIN-PREVIEW-02): states validator v4's four rules as hard limits (at most three
# glossary entries, chosen for this answer; no counting or ordering words except the step word
# before a fact; where a fact reference may stand; the no-date entry always in its paragraph)
# and says a broken rule drops the whole explanation.
_INSTRUCTIONS: Final = "\n".join(
    (
        "You are a patient, warm senior Vedic astrologer teaching a newcomer how to read the "
        "answer they were just given. You explain the answer; you never add to it.",
        "FACTS BY REFERENCE. You never see the reader's chart and you never write a fact. The "
        "packet lists references such as {fact:lord10}, {period:p2}, {rule:r1}, "
        "{gloss:mahadasha}, {answer:a3} or {prov:v1}, each with its role: what the app will "
        "put in its place, taken from the reader's own answer. For reviewed rules, "
        "provisional items and the glossary entries the answer uses, the packet also gives "
        "their fixed 'text'. You write only short connecting words and a few short plain-word "
        "sentences; the references carry everything else.",
        "Your own words never contain:",
        "- a digit or any number word (two, nine, twelve, twenty-seven, hundred, twice);",
        "- a counting or ordering word: no 'first', 'second', 'third', 'another', 'last', "
        "'both', 'a few', 'several', 'each of the', and never 'more' in any form ('one more', "
        "'two more'). 'First,', 'Next,', 'Then,' and 'Finally,' are allowed only directly "
        "before a fact reference at the start of a sentence (the derivation steps), never "
        "before any other reference ('Next, the answer uses: {gloss:d1}' is rejected). Never "
        "announce what comes next ('Two more terms', 'Now for the eleventh house');"
        "- a month, a planet name (Sun, Moon, Mars, Mercury, Jupiter, Venus, Saturn, Rahu, "
        "Ketu), a sign name or a nakshatra name;",
        "- a house or lord ordinal such as 'tenth house', '7th house', 'seventh lord' or "
        "'lord of the fourth';",
        "- a technical term (Lagna, ascendant, rising sign, nakshatra, Vimshottari, Dasha, "
        "Mahadasha, Antardasha, kāraka, significator, dignity, D1, D9, Navamsa, vargottama, "
        "retrograde, aspect, sidereal, Lahiri, or any other Jyotish word) unless a glossary "
        "reference in the same paragraph defines that very term. A term with no glossary "
        "entry in the packet is never used at all;",
        "- a life-area or meaning word (career, job, profession, wealth, money, income, "
        "marriage, spouse, children, education, learning, property, home, family, status, "
        "success, result, outcome, event, promotion, indicate, signify), except a word that "
        "the text of a rule cited in the same paragraph itself uses.",
        "This holds even when a role or a text contains such a word: a role may name "
        "something (for example 'kāraka') that the rendered clause does not say, so never "
        "echo a role. Never reuse five or more words in a row from any text: put the "
        "reference instead. Say 'this house', 'this planet', 'this period' or 'this step'.",
        "How references fit into sentences:",
        "- A fact reference renders a whole clause with its own subject and verb. It may "
        "stand only (a) at the start of a sentence ('{fact:house10}.'), (b) right after one "
        "step word and a comma at the start of a sentence ('First, {fact:lagna}.', 'Next, "
        "{fact:ruler10}.', 'Then, {fact:lord10_in}.', 'Finally, {fact:lord10}.'), or (c) right "
        "after 'and' or 'or' that follows another fact ('{fact:ruler10}, and {fact:lord10}.'). "
        "No other words before it: not 'Also, {fact:lagna}', not 'Here, {fact:lagna}', not "
        "'The planet that rules it is {fact:ruler10}', not after a colon, not 'Another step "
        "is {fact:lord10_in}'.",
        "- A period reference renders a period with its own dates. Use it as a noun: 'The "
        "answer names {period:p1} and {period:p2}.' Two facts or periods in one sentence may "
        "be joined only by 'and' or 'or'.",
        "- An answer, rule, glossary or provisional reference renders one or more whole "
        "sentences. It starts its own sentence or comes right after a colon, and nothing "
        "follows it in that sentence: 'The answer uses this term: {gloss:d1}' (never "
        "'A term used here is {gloss:d1}' and never '{gloss:lagna} and {gloss:house}'). Any "
        "sentence of your own about it comes after it, as a new sentence.",
        "- Use each reference at most once. Copy references exactly from the packet; never "
        "invent one. Put nothing else in braces.",
        'Return exactly one JSON object: {"paragraphs": [{"topic": ..., "text": ...}]} with '
        "three to six paragraphs in total, each paragraph several sentences long (never one "
        "paragraph per sentence), in this order, skipping any whose references are not in "
        "the packet:",
        '1. "derivation": the chart facts, one per sentence, in the order of the facts list, '
        "leaving out the Dasha facts. Between facts write only the step words: never describe "
        "a fact ('a kāraka planet', 'where this planet sits') and never name the house or "
        "planet that comes next.",
        '2. "derivation": only if the packet lists periods: the Dasha facts (birth '
        "nakshatra, its lord, the first Mahadasha), one per sentence, then 'The answer names "
        "...' with the period references joined by 'and'.",
        '3. "term": exactly one paragraph (never a second one) with at most three glossary '
        "references whose answer_uses_term is true; four or more and the whole explanation is "
        "rejected. Choose the three terms a newcomer most needs for this answer and leave the "
        "rest out. Put each after its own short lead-in ending with a colon that neither "
        "counts nor orders ('The answer uses this term:', 'It also uses this term:', 'This "
        "term appears too:'), each optionally followed by one sentence of at most fifteen "
        "fresh words on what the term is for.",
        '4. "rule": only if the packet has a "rules" group. Put each rule reference after a '
        "short lead-in ending with a colon, and write nothing after it: the rule's own text "
        'is shown as it stands. If the packet has no "rules" group, write no "rule" '
        "paragraph at all. An answer sentence is never a rule, and {gloss:reviewed_rule} is a "
        'glossary entry: it belongs in the "term" paragraph, never in a "rule" paragraph.',
        '5. "no_date_or_ranking": always cite {gloss:no_date_or_ranking} (without it the '
        "paragraph is rejected): a short lead-in, {gloss:no_date_or_ranking}, then each "
        "reference in no_date_paragraph_must_cite after its own lead-in ending with a colon. "
        "List no other answer sentences here.",
        '6. "provisional": only if provisional_items are listed: say that the item is '
        "provisional and not yet checked by the expert reviewer, then reference each item "
        "after a colon without numbering them, then {gloss:provisional} after a colon.",
        "The shape of the first paragraphs (the references in a real packet differ; write "
        "your own words for every other paragraph):",
        '{"paragraphs": [{"topic": "derivation", "text": "Let us read the chart step by '
        "step. First, {fact:lagna}. Next, {fact:house10}. Then, {fact:ruler10}. Then, "
        '{fact:lord10}. Finally, {fact:lord10_in}."}, {"topic": "derivation", "text": "Now '
        "the periods. First, {fact:moon_nakshatra}. Next, {fact:nakshatra_lord}. Then, "
        '{fact:first_mahadasha}. The answer names {period:p1} and {period:p2}."}, ...]}',
        "The app checks every rule above and drops the whole explanation if any paragraph "
        "breaks one.",
        "Never write: will, likely, expect, predict, prediction, promise, good, bad, strong, "
        "weak, favourable, better, worse, more, less, higher, lower, top, point, points, "
        "score, weight, significant, certain, definitely, soon. Never compare or rank "
        "periods. Never mention remedies, "
        "health, death, a child's sex, a source, a verse or a reviewer of your own accord.",
    )
)


Outcome = Literal[
    "accepted", "rejected", "invalid_schema", "timeout", "provider_failed", "cache_hit", "capped"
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
# v3 (NEXT-EXPLAIN-PREVIEW): + ``rule_without_rule_reference`` (owner-approved) and
# ``too_long`` (a rendered paragraph over PLAIN_WORDS_PARAGRAPH_MAX_CHARS, which building the
# explanation used to refuse by raising); every v2 check unchanged.  v4
# (NEXT-EXPLAIN-PREVIEW-02, owner-approved after gate run 5): + ``too_many_glossary_entries`` (more
# than three glossary references in a paragraph), ``counting_wording`` (first/second/…/another/
# last/both/several/few, and next/then/finally except as a step word before a fact),
# ``fact_reference_inside_sentence`` (a fact reference only at a sentence start, after one step
# word or after "and"/"or" following a fact or period) and ``no_date_without_no_date_entry``.
VALIDATOR_VERSION: Final = "plain-words-validator-v4"


class PlainWordsExplainer:
    """Calls the model once per answer (cached by answer hash) and returns a validated
    explanation, or None.  Never raises: a timeout, a provider failure, invalid output or a
    rejected paragraph all fall back silently to the deterministic answer (counted, logged).

    NEXT-EXPLAIN-PREVIEW: with ``usage``, every model call counts against the daily call cap
    (cache hits do not); at the cap no call is sent and the answer has no explanation."""

    def __init__(
        self,
        transport: LanguageModelTransport,
        glossary: Glossary | None = None,
        *,
        deadline_seconds: float = DEFAULT_DEADLINE_SECONDS,
        cache: _Cache | None = PLAIN_WORDS_CACHE,
        cache_namespace: str = "",
        observer: Callable[[PlainWordsTrace], None] | None = None,
        usage: ExplainerUsage | None = None,
    ) -> None:
        self._transport = transport
        self._usage = usage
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
                if self._usage is not None:
                    self._usage.record_cache_hit()
                explanation = cached.model_copy(update={"cached": True}) if cached else None
                self._trace(packet, "cache_hit", None, None, None, 0, None, None, explanation)
                return explanation
        if self._usage is not None and not self._usage.try_start_call():
            # The daily call cap: no model call, no explanation, the answer as it is.
            PLAIN_WORDS_COUNTER.increment("skipped:daily_cap")
            self._trace(packet, "capped", None, None, None, 0, None, None, None)
            return None
        PLAIN_WORDS_COUNTER.increment("attempted")
        request = CompositionProviderRequest(
            system_instructions=_INSTRUCTIONS,
            user_payload_json=json.dumps(packet.model_payload(), ensure_ascii=False),
            output_json_schema=OUTPUT_JSON_SCHEMA,
        )
        started = time.monotonic()
        future = _POOL.submit(self._transport.complete, request)
        if self._usage is not None:
            future.add_done_callback(self._usage.record_completion)
        try:
            response = future.result(timeout=self._deadline_seconds)
        except FutureTimeout:
            future.cancel()
            latency = _elapsed_ms(started)
            self._outcome("timeout", latency_ms=latency)
            total = PLAIN_WORDS_COUNTER.increment("timeout")
            _LOGGER.warning("plain_words_timeout latency_ms=%d total=%d", latency, total)
            self._trace(packet, "timeout", None, None, None, latency, None, None, None)
            return None
        except Exception:  # noqa: BLE001 - any provider error falls back silently
            latency = _elapsed_ms(started)
            self._outcome("provider_failed", latency_ms=latency)
            total = PLAIN_WORDS_COUNTER.increment("provider_failed")
            _LOGGER.warning("plain_words_provider_failed latency_ms=%d total=%d", latency, total)
            self._trace(packet, "provider_failed", None, None, None, latency, None, None, None)
            return None
        latency = _elapsed_ms(started)
        tokens = (response.input_tokens, response.output_tokens)
        try:
            output = _Output.model_validate_json(response.output_json)
        except ValidationError:
            self._outcome("invalid_schema", "invalid_schema", latency)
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
        rejection = validate_plain_words(output.paragraphs, packet, self._glossary)
        if rejection is not None:
            self._outcome("rejected", rejection.reason, latency)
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
        items = packet.by_id()
        try:
            explanation = PlainWordsExplanation(
                packet_version=packet.packet_version,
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
        except Exception:  # noqa: BLE001 - never raise: the answer is shown without one
            # NEXT-EXPLAIN-PREVIEW (gate run 4): an accepted output that cannot be built into
            # an explanation falls back silently, like any rejection.
            self._outcome("rejected", "explanation_not_built", latency)
            self._reject("explanation_not_built", -1, response.model_id, latency)
            self._remember(key, None)
            self._trace(
                packet,
                "rejected",
                "explanation_not_built",
                -1,
                response.output_json,
                latency,
                *tokens,
                None,
            )
            return None
        PLAIN_WORDS_COUNTER.increment("accepted")
        self._outcome("accepted", latency_ms=latency)
        _LOGGER.info(
            "plain_words_accepted paragraphs=%d model_id=%s latency_ms=%d input_tokens=%s "
            "output_tokens=%s",
            len(output.paragraphs),
            response.model_id,
            latency,
            response.input_tokens,
            response.output_tokens,
        )
        self._remember(key, explanation)
        self._trace(
            packet, "accepted", None, None, response.output_json, latency, *tokens, explanation
        )
        return explanation

    def _outcome(
        self, outcome: Outcome, reason: str | None = None, latency_ms: int | None = None
    ) -> None:
        if self._usage is not None:
            self._usage.record_outcome(outcome, reason=reason, latency_ms=latency_ms)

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


def _elapsed_ms(started: float) -> int:
    return int((time.monotonic() - started) * 1000)


def _resolved(paragraph: _ParagraphOutput, items: Mapping[str, PacketItem]) -> PlainWordsParagraph:
    """The paragraph as the user sees it: every reference rendered from the answer."""
    cites = references(paragraph.text)
    cited = [items[cite] for cite in cites]
    text, _pieces = render(paragraph.text, items)
    return PlainWordsParagraph(
        topic=paragraph.topic,
        text=text,
        cites=cites,
        evidence_item_ids=tuple(
            dict.fromkeys(value for item in cited for value in item.evidence_item_ids)
        ),
        fact_ids=tuple(dict.fromkeys(value for item in cited for value in item.fact_ids)),
        rule_ids=tuple(dict.fromkeys(value for item in cited for value in item.rule_ids)),
        glossary_ids=tuple(
            item.id.removeprefix("gloss:") for item in cited if item.kind == "gloss"
        ),
        provisional=paragraph.topic == "provisional",
    )
