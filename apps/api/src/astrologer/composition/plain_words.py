"""The packet and vocabulary of "In plain words" (NEXT-EXPLAIN-01 to NEXT-ASTRO-VIEW-01).

NEXT-ASTRO-VIEW-01 retired the live language-model explainer (NEXT-EXPLAIN-01 to
NEXT-EXPLAIN-PREVIEW-02: its prompt, validator, cache and provider wiring).  What stays is what
the deterministic panel, the paraphrase checks and the Astrologer's view use:

* :class:`PacketItem` and :class:`PlainWordsPacket`: the structured answer as referable items
  (``fact:lord10_in``, ``period:p2``, ``rule:r1``, ...), each with exactly the text the app
  shows (built by ``application.plain_words_input``);
* the vocabulary: planet, sign, nakshatra, month, number and house/lord patterns
  (:func:`literal_fact`), technical terms, meaning words, banned and certainty wording, and
  the domain wording guards by domain.

The live explainer's history (gate runs, samples, validator rules) is kept in
``docs/review/explain-*`` and ``docs/HANDOVER.md``.
"""

import hashlib
import json
import re
from collections.abc import Callable, Iterable, Mapping, Sequence
from functools import cache
from typing import Final, Literal

from pydantic import BaseModel, ConfigDict, Field

from astrologer.astrology.chart import Nakshatra
from astrologer.composition.children_domain_guard import children_domain_violation
from astrologer.composition.education_guard import education_wording_violation
from astrologer.composition.marriage_guard import marriage_wording_violation
from astrologer.composition.property_guard import property_wording_violation
from astrologer.composition.wealth_guard import wealth_wording_violation
from astrologer.knowledge.glossary import Glossary

PACKET_VERSION: Final = "plain-words-packet-v3"

# What a reference can point to.  "answer": an answer sentence, the timing status or a limit,
# verbatim; "period": one Dasha period with its own dates, as the answer states it; "fact": one
# calculated derivation step; "rule": a reviewed rule (placement and statement, verbatim);
# "prov": a provisional item (toggle on only); "gloss": a glossary entry.
PacketKind = Literal["answer", "period", "fact", "rule", "prov", "gloss"]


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


class PlainWordsPacket(_Frozen):
    """The structured answer as referable items (built by ``application.plain_words_input``):
    the deterministic panel and the Astrologer's view read it.  Its fields are unchanged since
    NEXT-EXPLAIN-03, so its content hash (part of the panel's input hash) is too."""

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

    def content_sha256(self) -> str:
        payload = json.dumps(self.model_dump(mode="json"), sort_keys=True, ensure_ascii=False)
        return hashlib.sha256(payload.encode()).hexdigest()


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
