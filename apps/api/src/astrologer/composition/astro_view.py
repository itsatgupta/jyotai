"""NEXT-ASTRO-VIEW-01: the "Astrologer's view".

Under the deterministic "In plain words" panel, a language model (the **writer**) explains the
consultation in the voice of a patient senior astrologer talking a newcomer through it: what was
looked at and why (house, lord, kāraka), what the approved texts say about it, how the periods
relate to it, and why there is no date or ranking.  It replaces the retired live explainer
(NEXT-EXPLAIN-01 to NEXT-EXPLAIN-PREVIEW-02).

The LLM is not the calculator.  The writer reads :class:`AstroViewInput`, built by code from the
finished answer: the panel the reader sees, the rules the answer shows with their owner-approved
plain words, the owner-approved glossary, and references (``{fact:lord10_in}``,
``{period:p2}``, ``{name:house10}``, ``{rule:r1}``) with the text each renders.  Never the
question, birth details, held text or review-pack content.  It writes free prose, but every
planet, sign, nakshatra, house, lord number, date and number comes from a reference the app
renders ("facts by reference"); only a passage of eight or more words copied exactly from an
owner-approved text (a paraphrase, a rule statement, a glossary entry, the panel's timing note)
keeps its own words.

Before the view is shown:

1. :func:`check_view` (deterministic): the shape (three to six paragraphs), every reference
   known, no literal fact outside a reference, and every existing wording guard (children,
   ranking, evaluative, certainty, banned terms, each domain guard), no meaning word or source
   or timing phrase the input lacks, no held text;
2. the **judge** (a second model call) compares each sentence with the input and rejects any
   claim, meaning, prediction, comparison or ranking the input does not support.

Any failure drops the whole view (the panel still shows); the reason code is counted and logged,
never the text.  :class:`AstroViewWriter` never raises.
"""

import hashlib
import json
import logging
import re
import threading
import time
from collections import OrderedDict
from collections.abc import Callable, Mapping, Sequence
from concurrent.futures import ThreadPoolExecutor
from concurrent.futures import TimeoutError as FutureTimeout
from dataclasses import dataclass, field
from threading import Lock
from typing import Final, Literal

from pydantic import BaseModel, ConfigDict, Field, ValidationError

from astrologer.composition.children_guard import (
    CHILD_HELD_NOTICE,
    SOURCE_HELD_NOTICE,
    child_wording_violation,
)
from astrologer.composition.comparison_guard import MATCH_TALLY, RANKING_LANGUAGE
from astrologer.composition.evaluative_guard import EVALUATIVE_LANGUAGE
from astrologer.composition.explainer_usage import ExplainerUsage
from astrologer.composition.models import (
    ASTRO_VIEW_MAX_PARAGRAPHS,
    ASTRO_VIEW_MIN_PARAGRAPHS,
    ASTRO_VIEW_PARAGRAPH_MAX_CHARS,
    AstrologersView,
    AstroViewParagraph,
    CompositionProviderRequest,
    CompositionProviderResponse,
    LanguageModelTransport,
)
from astrologer.composition.plain_words import (
    _CARDINAL_RE,
    _CERTAINTY_RE,
    _DIGITS_RE,
    _DOMAIN_GUARDS,
    _LIMITATION_POSTURE,
    _MONTH_RE,
    _MUST_BE_CITED,
    _NAKSHATRA_RE,
    _PLANET_RE,
    _SIGN_RE,
    _STRICT_BANNED,
    _entity_spans,
    _meaning_vocabulary,
    _sentences,
    _word_present,
    _words,
)
from astrologer.knowledge.glossary import Glossary, active_glossary
from astrologer.knowledge.provisional import HELD_STATEMENT

_LOGGER = logging.getLogger(__name__)

# The web section's fixed label (apps/web/src/components/AstrologersView.tsx; a test keeps the
# two equal), from the owner's brief.
ASTRO_VIEW_HEADING: Final = "Astrologer's view"
ASTRO_VIEW_LABEL: Final = (
    "Written by AI from the evidence above; the evidence is the source of truth."
)
INPUT_VERSION: Final = "astro-view-input-v1"
WRITER_PROMPT_VERSION: Final = "astro-view-writer-v1"
JUDGE_PROMPT_VERSION: Final = "astro-view-judge-v1"
CHECKS_VERSION: Final = "astro-view-checks-v1"
DEFAULT_DEADLINE_SECONDS: Final = 45.0
# A passage copied exactly from an owner-approved text keeps its own words from this length on.
APPROVED_COPY_WORDS: Final = 8
MIN_PARAGRAPH_CHARS: Final = 60
# A draft that fails a deterministic check is rewritten (at most twice), told every problem and
# the words at fault; the final draft must pass every check and then the judge.  A judge
# rejection is final.
MAX_REWRITES: Final = 2
_REWRITE_HINTS: Final[Mapping[str, str]] = {
    "literal_number": "you wrote a number or a count yourself; name things instead of counting "
    "them, and take every number from a reference",
    "literal_date": "you wrote a month or date yourself; take every date from a reference",
    "literal_chart_name": "you wrote a planet, sign or nakshatra name yourself; use its {name:...} "
    "or {fact:...} reference",
    "literal_house": "you wrote a house or lord number yourself; use {name:houseN} or {name:lordN}",
    "ranking_wording": "you used a ranking, comparison or counting word; remove it",
    "evaluative_wording": "you used a word that judges something good or bad, strong or weak; "
    "remove it",
    "certainty_wording": "you stated certainty; remove it",
    "banned_term": "you used a word the app never shows (remedies, health and the like); remove it",
    "new_meaning": "you used a meaning or life-area word the INPUT does not contain; remove it or "
    "use the INPUT's own words",
    "uncited_source_or_timing": "you named a source or a time the INPUT does not name; remove it",
    "domain_wording": "you used wording the app never shows for this area; remove it",
    "children_wording": "you used wording the app never shows about children; remove it",
    "provisional_without_toggle": "provisional items are not included; do not mention them",
    "unknown_reference": "you used a reference that is not in the INPUT; use only listed ones",
    "malformed_reference": "a reference is malformed; write references exactly as listed",
    "paragraph_count": "write three to six paragraphs",
    "paragraph_too_short": "a paragraph is too short; write two to four sentences each",
    "paragraph_too_long": "a paragraph is too long; keep each to two to four sentences",
    "view_too_long": "the view is too long; keep it short",
    "invalid_output": "return JSON exactly as asked",
}
MAX_VIEW_CHARS: Final = 5000

RefKind = Literal["fact", "period", "name", "rule", "prov"]
RefForm = Literal["clause", "noun phrase", "sentence"]
REFERENCE_RE: Final = re.compile(r"\{(fact|period|name|rule|prov):([a-z0-9_]{1,40})\}")
_REF_ID: Final = r"^(fact|period|name|rule|prov):[a-z0-9_]{1,40}$"


class _Frozen(BaseModel):
    model_config = ConfigDict(frozen=True, extra="forbid")


class ViewReference(_Frozen):
    """One value the writer may cite: the app renders ``text`` in its place."""

    id: str = Field(pattern=_REF_ID)
    kind: RefKind
    form: RefForm
    text: str = Field(min_length=1)

    @property
    def reference(self) -> str:
        return "{" + self.id + "}"


class ViewRule(_Frozen):
    """A rule the answer shows: its admitted statement and, when the owner approved one, its
    plain words (labelled "owner-approved, not independently certified" in the panel)."""

    ref: str = Field(pattern=r"^(rule|prov):[a-z0-9_]{1,40}$")
    kind: Literal["reviewed rule", "reviewed timing rule", "provisional item"]
    statement: str = Field(min_length=1)
    plain_words: str | None = None


class ViewPanelParagraph(_Frozen):
    topic: str
    text: str = Field(min_length=1)
    provisional: bool = False


class AstroViewInput(_Frozen):
    """Everything the writer and the judge read (besides the fixed glossary in their
    instructions).  Built by code from the finished answer (``application.astro_view_input``)."""

    input_version: Literal["astro-view-input-v1"] = INPUT_VERSION
    domain: str
    area: str
    include_provisional: bool = False
    panel: tuple[ViewPanelParagraph, ...] = Field(min_length=1)
    rules: tuple[ViewRule, ...] = ()
    references: tuple[ViewReference, ...] = Field(min_length=1)
    # The panel's timing note for this answer (fixed, owner-approved text without chart values).
    timing_note: str = ""

    def by_id(self) -> dict[str, ViewReference]:
        return {reference.id: reference for reference in self.references}

    def approved_texts(self) -> tuple[str, ...]:
        """Owner-approved and admitted texts with no chart value in them: a passage of
        :data:`APPROVED_COPY_WORDS` or more words copied from one keeps its own words."""
        texts = [rule.statement for rule in self.rules]
        texts += [rule.plain_words for rule in self.rules if rule.plain_words]
        if self.timing_note:
            texts.append(self.timing_note)
        return tuple(texts)

    def source_text(self, glossary: Glossary) -> str:
        """All the text the view may draw on (for the meaning-word and source checks)."""
        parts = [self.area, *(paragraph.text for paragraph in self.panel)]
        parts += [rule.statement for rule in self.rules]
        parts += [rule.plain_words for rule in self.rules if rule.plain_words]
        parts += [reference.text for reference in self.references]
        parts += [entry.text for entry in glossary.entries]
        return " ".join(parts)

    def payload(self) -> dict[str, object]:
        """What the models read (the glossary is in their fixed instructions)."""
        return {
            "area": self.area,
            "provisional_items_included": self.include_provisional,
            "panel_shown_above": [
                {"part": paragraph.topic, "text": paragraph.text}
                | ({"provisional": True} if paragraph.provisional else {})
                for paragraph in self.panel
            ],
            "rules_shown_in_the_answer": [
                {
                    "ref": "{" + rule.ref + "}",
                    "kind": rule.kind,
                    "statement": rule.statement,
                    "owner_approved_plain_words": rule.plain_words,
                }
                for rule in self.rules
            ],
            "references": [
                {"ref": reference.reference, "reads_as": reference.form, "renders": reference.text}
                for reference in self.references
            ],
        }

    def content_sha256(self) -> str:
        payload = json.dumps(self.model_dump(mode="json"), sort_keys=True, ensure_ascii=False)
        return hashlib.sha256(payload.encode()).hexdigest()


# --- instructions ---------------------------------------------------------------------------


def _glossary_block(glossary: Glossary) -> str:
    return "\n".join(f"- {entry.term}: {entry.text}" for entry in glossary.entries)


def writer_instructions(glossary: Glossary) -> str:
    """The writer's fixed instructions (the same text for every answer: prompt-cached)."""
    return "\n".join(
        (
            "You are a patient senior Vedic astrologer. A newcomer has just received a "
            'consultation answer from JyotAI and, under it, a fixed "In plain words" panel. '
            'You write a short "Astrologer\'s view" that explains, warmly and plainly, how '
            "that answer was reached. You explain; you never add to the answer.",
            "",
            "Use only the INPUT (the panel shown above the view, the rules the answer shows with "
            "their owner-approved plain words, and the references) and the GLOSSARY below. "
            "Nothing else: no outside astrology knowledge, no other texts, no general meanings "
            "of planets, signs or houses that the INPUT and the GLOSSARY do not state.",
            "",
            "Write three to six short paragraphs of two to four sentences each, in this order, "
            "as far as the INPUT allows:",
            "1. What was looked at and why: the house the area is read from (only as "
            "{fact:area_houses} states it; without that reference, do not say which house an "
            "area is read from), its lord and where that lord sits, the kāraka if the panel "
            "names one. Give a reason only where the INPUT or the GLOSSARY states it (for "
            "example what a house lord or a kāraka is); never add a reason of your own.",
            "2. What the approved texts say about it: each rule the answer shows, in plain "
            "words. You may reuse the owner-approved plain words and the rule's own wording. If "
            "the answer shows no rule, say so plainly and explain only what was calculated.",
            "3. How the periods relate to it: the Dasha periods the panel names, and which of "
            "their lords are the house lords or kārakas above, only as the references state it.",
            "4. Why there is no date or ranking: from the panel's timing note and the GLOSSARY.",
            "",
            "Facts by reference (strict). Never write a planet, sign, nakshatra, house number, "
            "lord number, date, month, year or any other number yourself, in digits or in words "
            '("tenth house", "first lord", "two periods", "nine"). Write the reference '
            "instead, exactly as listed: {name:house10}, {fact:lord10_in}, {period:p1}. The app "
            'replaces each reference with the text in its "renders" field, so build each '
            'sentence around that text: a "clause" reference is a whole clause '
            '("{fact:lord10_in}." or "Here, {fact:lord10_in}, and ..."); a "noun phrase" '
            'reference stands where a noun stands ("During {period:p1}, ..."; '
            '"{name:lord10} is read for ..."); a "sentence" reference ({rule:r1}) quotes the '
            "whole rule and stands as its own sentence. The one exception: a passage of eight "
            "or more words copied exactly from an owner-approved plain-words text, a rule "
            "statement, the timing note or the GLOSSARY keeps its own words.",
            "So, outside a reference, never write: Sun, Moon, Mars, Mercury, Jupiter, Venus, "
            'Saturn, Rahu, Ketu, any sign or nakshatra name, "1st" to "12th" or "first" to '
            '"twelfth" before house or lord, a month or a year, or a count ("one house", '
            '"two houses", "four periods"). Use {name:venus} for a planet, {name:house7} for a '
            'house, {name:lord7} for a lord, and name things instead of counting them ("these '
            'periods", not "four periods").',
            "",
            "Never:",
            "- predict, promise or time an event, or say something will happen;",
            "- compare, rank, weigh, count or add up indications, rules or periods: never say how "
            'many there are (not "one rule", "two houses", "both periods"); say "the rule", '
            '"these houses", "the periods";',
            "- use any of these words, in any sense: more, less, most, least, fewer, better, "
            "best, worse, worst, stronger, weaker, higher, lower, top, leading, favour, prefer, "
            "advantage, ahead, recommend, score, points, rating, weight, tally, good, bad, strong, "
            "weak, positive, negative, great, ideal, powerful, beneficial, benefic, malefic, "
            "promising, fortunate, lucky, auspicious, favourable, excellent, poor, harmful, "
            "challenging;",
            "- add a meaning, outcome or life area the INPUT does not state, or drop a limit it "
            'states ("context", "does not establish");',
            "- give advice, remedies, gemstones, mantras or rituals, or mention health, illness, "
            "death or longevity;",
            "- say anything about a child's sex;",
            "- name a book, verse, reviewer or person the INPUT does not name;",
            "- comment on what the answer or the app does or does not do beyond the INPUT's own "
            'words (no "nothing further is read into this", "this is where we start", "the '
            'references do not link ..."); the one such sentence you may write, when it is true, '
            'is "The answer shows no reviewed rule for this.";',
            "- describe a calculated link or a shared planet or house unless the INPUT states it;",
            '- state certainty ("certainly", "definitely", "guaranteed");',
            '- mention provisional items unless "provisional_items_included" is true; when you '
            "do, call them provisional, not yet checked by the expert reviewer.",
            "",
            'Voice: second person ("your chart"), calm and concrete, no filler, no headings, no '
            "lists, no emojis.",
            "",
            "Before you answer, reread every sentence: replace each planet, sign, nakshatra, house "
            "or lord number, date or count you wrote yourself with its reference, or rewrite the "
            "sentence without it; and remove any sentence the INPUT does not support. Return "
            "JSON: "
            '{"paragraphs": ["first paragraph", "second paragraph", "..."]}.',
            "",
            "GLOSSARY (owner-approved):",
            _glossary_block(glossary),
        )
    )


JudgeReason = Literal[
    "none",
    "claim_not_in_input",
    "meaning_changed",
    "limit_dropped",
    "prediction",
    "comparison_or_ranking",
    "advice_or_remedy",
    "certainty",
    "wrong_fact",
    "provisional_not_labelled",
    "other",
]
_JUDGE_REASONS: Final = (
    "none",
    "claim_not_in_input",
    "meaning_changed",
    "limit_dropped",
    "prediction",
    "comparison_or_ranking",
    "advice_or_remedy",
    "certainty",
    "wrong_fact",
    "provisional_not_labelled",
    "other",
)


def judge_instructions(glossary: Glossary) -> str:
    """The judge's fixed instructions (prompt-cached)."""
    reasons = ", ".join(_JUDGE_REASONS)
    return "\n".join(
        (
            'You check a draft "Astrologer\'s view" before a newcomer sees it. The draft '
            "explains a deterministic astrology answer. Compare each numbered sentence of the "
            "draft with the INPUT (the panel the reader sees, the rules the answer shows with "
            "their owner-approved plain words, the references and what each renders) and the "
            "GLOSSARY below. Nothing else counts as support, in particular not general "
            "astrology knowledge.",
            "",
            "For each sentence decide:",
            '- "supported": every claim in it is stated in the INPUT or the GLOSSARY, or '
            "follows directly from them: a restatement, a plain-words rewording that keeps the "
            "meaning and every limit, or a direct link of two stated facts (for example "
            '"Jupiter is your 10th lord" and "the Jupiter Mahadasha" give "the Jupiter '
            'Mahadasha is a period of your 10th lord"). A sentence with no claim (a greeting, '
            'a transition such as "Let me walk you through how this was read") is supported. A '
            "sentence that only describes the INPUT itself and is true of it (for example "
            '"The answer shows no reviewed rule for this", "The panel names no kāraka for this '
            'area") is supported.',
            '- "unsupported": any part of it adds a claim, meaning, outcome or life area the '
            'INPUT does not state; changes a meaning or drops a limit (for example "context" '
            'turned into a promise, "does not establish" left out where the sentence states '
            "what the text links); predicts or times an event; compares, ranks or weighs "
            "periods or indications; gives advice or a remedy; states certainty; gets a fact "
            "wrong; presents a provisional item as reviewed or without calling it provisional.",
            "",
            "Be strict: when unsure, mark the sentence unsupported. Judge meaning, not style.",
            "",
            'Return JSON: {"sentences": [{"n": 1, "verdict": "supported", "reason": '
            '"none", "problem": ""}, ...]} with exactly one entry per draft sentence, in '
            'order. "reason" is one of: ' + reasons + ' ("none" only for a supported '
            'sentence). "problem": for an unsupported sentence, the words at fault (at most '
            'twenty words); otherwise "".',
            "",
            "GLOSSARY (owner-approved):",
            _glossary_block(glossary),
        )
    )


WRITER_SCHEMA: Final[dict[str, object]] = {
    "type": "object",
    "properties": {"paragraphs": {"type": "array", "items": {"type": "string"}}},
    "required": ["paragraphs"],
    "additionalProperties": False,
}
JUDGE_SCHEMA: Final[dict[str, object]] = {
    "type": "object",
    "properties": {
        "sentences": {
            "type": "array",
            "items": {
                "type": "object",
                "properties": {
                    "n": {"type": "integer"},
                    "verdict": {"type": "string", "enum": ["supported", "unsupported"]},
                    "reason": {"type": "string", "enum": list(_JUDGE_REASONS)},
                    "problem": {"type": "string"},
                },
                "required": ["n", "verdict", "reason", "problem"],
                "additionalProperties": False,
            },
        }
    },
    "required": ["sentences"],
    "additionalProperties": False,
}


class _WriterOutput(BaseModel):
    model_config = ConfigDict(frozen=True, extra="forbid", strict=True)

    paragraphs: list[str] = Field(min_length=1, max_length=12)


class JudgeVerdict(BaseModel):
    model_config = ConfigDict(frozen=True, extra="forbid", strict=True)

    n: int
    verdict: Literal["supported", "unsupported"]
    reason: JudgeReason
    problem: str = Field(max_length=400)


class _JudgeOutput(BaseModel):
    model_config = ConfigDict(frozen=True, extra="forbid", strict=True)

    sentences: list[JudgeVerdict]


# --- rendering ------------------------------------------------------------------------------

_SENTENCE_START: Final = re.compile(r"(?:^|[.!?][\"”)]?)\s*$")
_SPLIT: Final = re.compile(r"(?<=[.!?])[\"”)]?\s+(?=[A-Z\"“(])")


def references(text: str) -> tuple[str, ...]:
    """The reference ids ``text`` uses, in order, each once."""
    return tuple(dict.fromkeys(match.group()[1:-1] for match in REFERENCE_RE.finditer(text)))


def own_words(text: str) -> str:
    """The writer's own words: ``text`` with every reference blanked."""
    return REFERENCE_RE.sub(" ", text)


def render(text: str, refs: Mapping[str, ViewReference]) -> tuple[str, tuple[str, ...]]:
    """``text`` with every reference replaced by its text (capitalised at a sentence start; a
    full stop after a sentence reference that already ends with one is dropped), and the
    rendered pieces."""
    out: list[str] = []
    pieces: list[str] = []
    position = 0
    for match in REFERENCE_RE.finditer(text):
        out.append(text[position : match.start()])
        reference = refs[match.group()[1:-1]]
        piece = reference.text
        if _SENTENCE_START.search("".join(out)):
            piece = piece[:1].upper() + piece[1:]
        out.append(piece)
        pieces.append(piece)
        position = match.end()
        if piece.endswith((".", "!", "?")) and text[position : position + 1] == ".":
            position += 1
    out.append(text[position:])
    rendered = re.sub(r"\s+([.,;:!?])", r"\1", " ".join("".join(out).split()))
    return rendered, tuple(pieces)


def split_sentences(paragraphs: Sequence[str]) -> list[str]:
    """The rendered view as numbered sentences (the judge's unit)."""
    return [part.strip() for text in paragraphs for part in _SPLIT.split(text) if part.strip()]


# --- the deterministic checks ---------------------------------------------------------------

_TOKEN: Final = re.compile(r"[\w'’°′-]+")


def _grams(texts: Sequence[str], size: int) -> set[tuple[str, ...]]:
    grams: set[tuple[str, ...]] = set()
    for text in texts:
        words = [token.lower() for token in _TOKEN.findall(text)]
        grams.update(tuple(words[i : i + size]) for i in range(len(words) - size + 1))
    return grams


def approved_copies(own: str, approved: Sequence[str]) -> tuple[str, list[str]]:
    """``own`` with every passage of :data:`APPROVED_COPY_WORDS` or more words copied exactly
    from an approved text blanked, and those passages (for the guards' quoted text)."""
    tokens = list(_TOKEN.finditer(own))
    words = [token.group().lower() for token in tokens]
    grams = _grams(approved, APPROVED_COPY_WORDS)
    covered = [False] * len(tokens)
    for start in range(len(words) - APPROVED_COPY_WORDS + 1):
        if tuple(words[start : start + APPROVED_COPY_WORDS]) in grams:
            for index in range(start, start + APPROVED_COPY_WORDS):
                covered[index] = True
    passages: list[str] = []
    out: list[str] = []
    position = 0
    index = 0
    while index < len(tokens):
        if not covered[index]:
            index += 1
            continue
        end = index
        while end + 1 < len(tokens) and covered[end + 1]:
            end += 1
        start_char, end_char = tokens[index].start(), tokens[end].end()
        passages.append(own[start_char:end_char])
        out.append(own[position:start_char])
        out.append(" ")
        position = end_char
        index = end + 1
    out.append(own[position:])
    return "".join(out), passages


# Divisional-chart names are glossary terms ("D1", "D9"), not numbers.
_CHART_NAME: Final = re.compile(r"\bD(?:1|9|10)\b")


def literals_found(text: str) -> list[tuple[str, str]]:
    """Every literal fact in the writer's own words (a number, a month, a planet, sign or
    nakshatra name, or a house or lord reference) as (reason, the words), in that order of
    kinds.  Under "facts by reference" the app renders every one of these; the writer may not
    write one."""
    text = _CHART_NAME.sub(" ", text)
    found: list[tuple[str, str]] = []
    for reason, patterns in (
        ("literal_number", (_DIGITS_RE, _CARDINAL_RE)),
        ("literal_date", (_MONTH_RE,)),
        ("literal_chart_name", (_PLANET_RE, _SIGN_RE, _NAKSHATRA_RE)),
    ):
        for pattern in patterns:
            found += [(reason, match.group()) for match in pattern.finditer(text)]
    found += [
        ("literal_house", text[start:end])
        for (kind, _value), start, end in _entity_spans(text)
        if kind in {"H", "L"}
    ]
    return found


def literal_found(text: str) -> tuple[str, str] | None:
    """The first of :func:`literals_found`, or None."""
    found = literals_found(text)
    return found[0] if found else None


@dataclass(frozen=True)
class CheckRejection:
    """Why a draft failed :func:`check_view`: a reason code (counted and logged) and the words
    at fault (``detail``: for the offline gate only, never logged or returned)."""

    reason: str
    detail: str = ""


@dataclass(frozen=True)
class CheckedView:
    """A view that passed :func:`check_view`: its rendered paragraphs and their citations."""

    paragraphs: tuple[str, ...]
    cites: tuple[tuple[str, ...], ...]


def _without(text: str, passages: Sequence[str]) -> str:
    for passage in sorted({item for item in passages if item}, key=len, reverse=True):
        text = text.replace(passage, " ")
    return text


def view_problems(
    paragraphs: Sequence[str], view_input: AstroViewInput, glossary: Glossary
) -> tuple[list[CheckRejection], CheckedView | None]:
    """Every problem the deterministic checks find in a draft, in check order (the first is the
    rejection reason; all of them go into a rewrite request), and the rendered view when there
    is none."""
    if not ASTRO_VIEW_MIN_PARAGRAPHS <= len(paragraphs) <= ASTRO_VIEW_MAX_PARAGRAPHS:
        return [CheckRejection("paragraph_count", str(len(paragraphs)))], None
    refs = view_input.by_id()
    approved = view_input.approved_texts()
    source = view_input.source_text(glossary)
    source_lower = source.lower()
    source_words = _words(source)
    vocabulary = _meaning_vocabulary()
    problems: list[CheckRejection] = []
    rendered_all: list[str] = []
    cites_all: list[tuple[str, ...]] = []
    for paragraph in paragraphs:
        own = own_words(paragraph)
        if "{" in own or "}" in own:
            problems.append(CheckRejection("malformed_reference"))
            continue
        cited = [match.group()[1:-1] for match in REFERENCE_RE.finditer(paragraph)]
        unknown = [reference for reference in cited if reference not in refs]
        if unknown:
            problems += [CheckRejection("unknown_reference", reference) for reference in unknown]
            continue
        rendered, pieces = render(paragraph, refs)
        if len(rendered) < MIN_PARAGRAPH_CHARS:
            problems.append(CheckRejection("paragraph_too_short", str(len(rendered))))
        if len(rendered) > ASTRO_VIEW_PARAGRAPH_MAX_CHARS:
            problems.append(CheckRejection("paragraph_too_long", str(len(rendered))))
        free, copies = approved_copies(own, approved)
        problems += [CheckRejection(*found) for found in literals_found(free)]
        quoted = [*approved, *copies, *pieces]
        if any(
            held in rendered for held in (CHILD_HELD_NOTICE, SOURCE_HELD_NOTICE, HELD_STATEMENT)
        ):
            problems.append(CheckRejection("held_text"))
        problems += [
            CheckRejection("banned_term", match.group()) for match in _STRICT_BANNED.finditer(free)
        ]
        if (bad_word := child_wording_violation(rendered, quoted)) is not None:
            problems.append(CheckRejection("children_wording", bad_word))
        problems += [
            CheckRejection("ranking_wording", match.group())
            for pattern in (RANKING_LANGUAGE, MATCH_TALLY)
            for match in pattern.finditer(free)
        ]
        problems += [
            CheckRejection("evaluative_wording", match.group())
            for match in EVALUATIVE_LANGUAGE.finditer(_without(rendered, quoted))
        ]
        problems += [
            CheckRejection("certainty_wording", sentence[:120])
            for sentence in _sentences([free])
            if _CERTAINTY_RE.search(sentence) and not _LIMITATION_POSTURE.search(sentence)
        ]
        for domain, guard in _DOMAIN_GUARDS.items():
            bad = guard(rendered, quoted)
            if bad is not None and (domain == view_input.domain or bad.lower() not in source_lower):
                problems.append(CheckRejection("domain_wording", bad))
        problems += [
            CheckRejection("new_meaning", word)
            for word in sorted(_words(free))
            if word in vocabulary and not _word_present(word, source_words)
        ]
        problems += [
            CheckRejection("uncited_source_or_timing", match.group())
            for match in _MUST_BE_CITED.finditer(free)
            if match.group().lower() not in source_lower
        ]
        if not view_input.include_provisional and re.search(r"\bprovisional\b", free, re.I):
            problems.append(CheckRejection("provisional_without_toggle"))
        rendered_all.append(rendered)
        cites_all.append(tuple(dict.fromkeys(cited)))
    if not problems and sum(len(text) for text in rendered_all) > MAX_VIEW_CHARS:
        problems.append(CheckRejection("view_too_long"))
    if problems:
        return problems, None
    return [], CheckedView(tuple(rendered_all), tuple(cites_all))


def check_view(
    paragraphs: Sequence[str], view_input: AstroViewInput, glossary: Glossary
) -> CheckedView | CheckRejection:
    """The rendered view, or the first rejection (a reason code, and the words at fault).  The
    checks are the same as :func:`view_problems`; any one problem rejects the draft."""
    problems, checked = view_problems(paragraphs, view_input, glossary)
    if checked is None:
        return problems[0]
    return checked


def judge_rejection(verdicts: Sequence[JudgeVerdict], sentences: Sequence[str]) -> str | None:
    """The judge's rejection reason, or None when it accepted every sentence.  A verdict list
    that does not cover each sentence exactly once is itself a rejection."""
    if [verdict.n for verdict in verdicts] != list(range(1, len(sentences) + 1)):
        return "judge_incomplete"
    for verdict in verdicts:
        if verdict.verdict == "unsupported":
            return verdict.reason if verdict.reason != "none" else "other"
    return None


# --- the writer -----------------------------------------------------------------------------

Outcome = Literal["accepted", "rejected", "timeout", "provider_failed", "cache_hit", "capped"]


@dataclass(frozen=True)
class AstroViewTrace:
    """One view attempt, for an observer (the gate): never logged."""

    view_input: AstroViewInput
    outcome: Outcome
    stage: Literal["writer", "checks", "judge", "build", ""] = ""
    reason: str | None = None
    # The words at fault (a check's match, or the judge's sentence number and note): for the
    # offline gate only, never logged or returned.
    detail: str = ""
    writer_output: str | None = None
    judge_output: str | None = None
    sentences: tuple[str, ...] = ()
    writer_latency_ms: int = 0
    judge_latency_ms: int = 0
    view_latency_ms: int = 0
    responses: tuple[CompositionProviderResponse, ...] = ()
    view: AstrologersView | None = None
    # Each draft's check rejection (reason, words at fault); a rewrite followed each but the
    # last.  Empty when the first draft passed the checks.
    draft_rejections: tuple[tuple[str, str], ...] = ()


class _Cache:
    """A bounded, process-local, thread-safe LRU of view outcomes by input hash; a rejected
    input is cached too (not paid for again); a timeout or provider failure is not."""

    def __init__(self, size: int) -> None:
        self._size = size
        self._lock = Lock()
        self._items: OrderedDict[str, AstrologersView | None] = OrderedDict()

    def get(self, key: str) -> tuple[bool, AstrologersView | None]:
        with self._lock:
            if key not in self._items:
                return False, None
            self._items.move_to_end(key)
            return True, self._items[key]

    def put(self, key: str, value: AstrologersView | None) -> None:
        with self._lock:
            self._items[key] = value
            self._items.move_to_end(key)
            while len(self._items) > self._size:
                self._items.popitem(last=False)

    def clear(self) -> None:
        with self._lock:
            self._items.clear()


ASTRO_VIEW_CACHE: Final = _Cache(512)
_POOL: Final = ThreadPoolExecutor(max_workers=4, thread_name_prefix="astro-view")


def _elapsed_ms(started: float) -> int:
    return int((time.monotonic() - started) * 1000)


@dataclass
class _Attempt:
    """What one attempt produced so far (filled by the worker thread)."""

    stage: Literal["writer", "checks", "judge", "build", ""] = ""
    reason: str | None = None
    detail: str = ""
    writer_output: str | None = None
    judge_output: str | None = None
    sentences: tuple[str, ...] = ()
    writer_latency_ms: int = 0
    judge_latency_ms: int = 0
    responses: list[CompositionProviderResponse] = field(default_factory=list)
    view: AstrologersView | None = None
    failed: bool = False
    # Each draft's check rejection, in order (a rewrite follows each but the last).
    draft_rejections: list[tuple[str, str]] = field(default_factory=list)


class AstroViewWriter:
    """Writes, checks and judges one view per answer (cached by input hash) and returns it, or
    None.  Never raises: a timeout, a provider failure, invalid output, a failed check or a
    judge rejection all leave the answer with its panel only (counted, logged by code)."""

    def __init__(
        self,
        writer: LanguageModelTransport,
        judge: LanguageModelTransport,
        *,
        provider_id: str,
        writer_model: str,
        judge_model: str,
        glossary: Glossary | None = None,
        deadline_seconds: float = DEFAULT_DEADLINE_SECONDS,
        cache: _Cache | None = ASTRO_VIEW_CACHE,
        usage: ExplainerUsage | None = None,
        observer: Callable[[AstroViewTrace], None] | None = None,
    ) -> None:
        self._writer = writer
        self._judge = judge
        self._provider_id = provider_id
        self._writer_model = writer_model
        self._judge_model = judge_model
        self._glossary = glossary or active_glossary()
        self._writer_instructions = writer_instructions(self._glossary)
        self._judge_instructions = judge_instructions(self._glossary)
        self._deadline = deadline_seconds
        self._cache = cache
        self._usage = usage
        self._observer = observer

    @property
    def glossary(self) -> Glossary:
        return self._glossary

    @property
    def writer_model(self) -> str:
        return self._writer_model

    @property
    def judge_model(self) -> str:
        return self._judge_model

    def _key(self, view_input: AstroViewInput) -> str:
        parts = (
            view_input.content_sha256(),
            hashlib.sha256(self._writer_instructions.encode()).hexdigest(),
            hashlib.sha256(self._judge_instructions.encode()).hexdigest(),
            WRITER_PROMPT_VERSION,
            JUDGE_PROMPT_VERSION,
            CHECKS_VERSION,
            self._provider_id,
            self._writer_model,
            self._judge_model,
        )
        return hashlib.sha256("|".join(parts).encode()).hexdigest()

    def view(self, view_input: AstroViewInput) -> AstrologersView | None:
        key = self._key(view_input)
        if self._cache is not None:
            hit, cached = self._cache.get(key)
            if hit:
                if self._usage is not None:
                    self._usage.record_cache_hit()
                view = cached.model_copy(update={"cached": True}) if cached else None
                self._trace(AstroViewTrace(view_input, "cache_hit", view=view))
                return view
        if self._usage is not None and not self._usage.try_start_view():
            self._trace(AstroViewTrace(view_input, "capped"))
            return None
        started = time.monotonic()
        attempt = _Attempt()
        stop = threading.Event()
        future = _POOL.submit(self._produce, view_input, attempt, stop)
        try:
            future.result(timeout=self._deadline)
        except FutureTimeout:
            stop.set()
            latency = _elapsed_ms(started)
            if self._usage is not None:
                self._usage.record_view("timeout", latency_ms=latency)
            _LOGGER.warning("astro_view_timeout latency_ms=%d", latency)
            self._finish(view_input, attempt, "timeout", latency)
            return None
        except Exception:  # noqa: BLE001 - never raise: the panel is shown without a view
            attempt.failed = True
        latency = _elapsed_ms(started)
        if attempt.failed:
            if self._usage is not None:
                self._usage.record_view("provider_failed", latency_ms=latency)
            _LOGGER.warning(
                "astro_view_provider_failed stage=%s latency_ms=%d", attempt.stage, latency
            )
            self._finish(view_input, attempt, "provider_failed", latency)
            return None
        if attempt.view is None:
            reason = f"{attempt.stage}:{attempt.reason or 'unknown'}"
            if self._usage is not None:
                self._usage.record_view("rejected", reason=reason, latency_ms=latency)
            _LOGGER.warning("astro_view_rejected reason=%s latency_ms=%d", reason, latency)
            self._remember(key, None)
            self._finish(view_input, attempt, "rejected", latency)
            return None
        if self._usage is not None:
            self._usage.record_view("accepted", latency_ms=latency)
        _LOGGER.info(
            "astro_view_accepted paragraphs=%d writer_ms=%d judge_ms=%d latency_ms=%d",
            len(attempt.view.paragraphs),
            attempt.writer_latency_ms,
            attempt.judge_latency_ms,
            latency,
        )
        self._remember(key, attempt.view)
        self._finish(view_input, attempt, "accepted", latency)
        return attempt.view

    # The worker: writer -> checks -> judge -> build.  It records into ``attempt`` as it goes,
    # so a timeout still reports what happened; ``stop`` keeps it from calling the judge after
    # the deadline.
    def _produce(
        self, view_input: AstroViewInput, attempt: _Attempt, stop: threading.Event
    ) -> None:
        payload = view_input.payload()
        request: dict[str, object] = {"INPUT": payload}
        checked: CheckedView | None = None
        for draft in range(MAX_REWRITES + 1):
            if draft and stop.is_set():
                attempt.reason = "deadline"
                return
            attempt.stage = "writer"
            if draft and self._usage is not None:
                self._usage.record_rewrite_start()
            started = time.monotonic()
            try:
                response = self._writer.complete(
                    CompositionProviderRequest(
                        system_instructions=self._writer_instructions,
                        user_payload_json=json.dumps(request, ensure_ascii=False),
                        output_json_schema=WRITER_SCHEMA,
                    )
                )
            except Exception:  # noqa: BLE001 - any provider error drops the view
                attempt.writer_latency_ms += _elapsed_ms(started)
                attempt.failed = True
                return
            latency = _elapsed_ms(started)
            attempt.writer_latency_ms += latency
            attempt.responses.append(response)
            attempt.writer_output = response.output_json
            if self._usage is not None:
                self._usage.record_call("writer", self._writer_model, response, latency)
            attempt.stage = "checks"
            paragraphs: list[str] = []
            problems: list[CheckRejection]
            try:
                paragraphs = _WriterOutput.model_validate_json(response.output_json).paragraphs
            except ValidationError:
                problems, result = [CheckRejection("invalid_output")], None
            else:
                problems, result = view_problems(paragraphs, view_input, self._glossary)
            if result is not None:
                checked = result
                break
            first = problems[0]
            attempt.draft_rejections.append((first.reason, first.detail))
            attempt.reason, attempt.detail = first.reason, first.detail
            listed = list(
                dict.fromkeys(
                    f"{problem.reason}: {_REWRITE_HINTS.get(problem.reason, 'fix it')}"
                    + (f' (at fault: "{problem.detail}")' if problem.detail else "")
                    for problem in problems
                )
            )
            request = {
                "INPUT": payload,
                "YOUR_DRAFT": paragraphs,
                "PROBLEMS": listed[:30],
                "TASK": "Return the whole view again with every problem fixed, following every "
                "instruction; change nothing else that is not needed.",
            }
        if checked is None:
            return
        attempt.reason, attempt.detail = None, ""
        sentences = split_sentences(checked.paragraphs)
        attempt.sentences = tuple(sentences)
        if stop.is_set():
            attempt.reason = "deadline"
            return
        attempt.stage = "judge"
        if self._usage is not None:
            self._usage.record_judge_start()
        started = time.monotonic()
        try:
            response = self._judge.complete(
                CompositionProviderRequest(
                    system_instructions=self._judge_instructions,
                    user_payload_json=json.dumps(
                        {
                            "INPUT": payload,
                            "DRAFT": [
                                {"n": number, "sentence": sentence}
                                for number, sentence in enumerate(sentences, 1)
                            ],
                        },
                        ensure_ascii=False,
                    ),
                    output_json_schema=JUDGE_SCHEMA,
                )
            )
        except Exception:  # noqa: BLE001 - any provider error drops the view
            attempt.judge_latency_ms = _elapsed_ms(started)
            attempt.failed = True
            return
        attempt.judge_latency_ms = _elapsed_ms(started)
        attempt.responses.append(response)
        attempt.judge_output = response.output_json
        if self._usage is not None:
            self._usage.record_call("judge", self._judge_model, response, attempt.judge_latency_ms)
        try:
            verdicts = _JudgeOutput.model_validate_json(response.output_json).sentences
        except ValidationError:
            attempt.reason = "invalid_output"
            return
        rejection = judge_rejection(verdicts, sentences)
        if rejection is not None:
            attempt.reason = rejection
            attempt.detail = "; ".join(
                f"{verdict.n}: {verdict.problem}"
                for verdict in verdicts
                if verdict.verdict == "unsupported"
            )
            return
        attempt.stage = "build"
        try:
            attempt.view = AstrologersView(
                input_version=view_input.input_version,
                writer_prompt_version=WRITER_PROMPT_VERSION,
                judge_prompt_version=JUDGE_PROMPT_VERSION,
                checks_version=CHECKS_VERSION,
                provider_id=self._provider_id,
                writer_model=self._writer_model,
                judge_model=self._judge_model,
                input_sha256=view_input.content_sha256(),
                mentions_provisional=view_input.include_provisional
                and any(rule.kind == "provisional item" for rule in view_input.rules),
                writer_latency_ms=attempt.writer_latency_ms,
                judge_latency_ms=attempt.judge_latency_ms,
                paragraphs=tuple(
                    AstroViewParagraph(text=text, cites=cites)
                    for text, cites in zip(checked.paragraphs, checked.cites, strict=True)
                ),
            )
        except ValidationError:
            attempt.reason = "view_not_built"

    def _remember(self, key: str, value: AstrologersView | None) -> None:
        if self._cache is not None:
            self._cache.put(key, value)

    def _finish(
        self, view_input: AstroViewInput, attempt: _Attempt, outcome: Outcome, latency: int
    ) -> None:
        self._trace(
            AstroViewTrace(
                view_input,
                outcome,
                stage=attempt.stage,
                reason=attempt.reason,
                detail=attempt.detail,
                writer_output=attempt.writer_output,
                judge_output=attempt.judge_output,
                sentences=attempt.sentences,
                writer_latency_ms=attempt.writer_latency_ms,
                judge_latency_ms=attempt.judge_latency_ms,
                view_latency_ms=latency,
                responses=tuple(attempt.responses),
                view=attempt.view,
                draft_rejections=tuple(attempt.draft_rejections),
            )
        )

    def _trace(self, trace: AstroViewTrace) -> None:
        if self._observer is not None:
            self._observer(trace)
