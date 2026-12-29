"""NEXT-HINDI-01: the Hindi version of a finished English response, built without a language model.

The English pipeline is untouched: an endpoint builds its English response as before and, only
when the request asks for ``language="hi"``, this module returns a copy whose displayed texts are
Hindi.  Each text is matched whole, or sentence by sentence, against the fixed patterns of
``localization.catalogue`` (the owner's texts, Part H, owner-approved 2026-12-23).

Expert-held texts are kept apart: admitted rule texts, their plain-words paraphrases, the
astrologer's commentaries, the readings under general approval with their justifications, the
readings of the matching, yoga, transit and divisional-chart packs, and quotations.  One whose
Hindi is approved (``knowledge.hindi_expert_texts``: by Pandit Shastri, or since
NEXT-V1-ENABLE-ALL by the owner with his review pending, which one note says) is shown in that
Hindi; its guard words must be those its listed exceptions allow.  Any other stays in English,
word for word, and is listed in ``localization`` so the web shows one short Hindi note.  The
notices inside that evidence (a verse, note or translation is held) are JyotAI's own and are shown
in Hindi (``localization.texts_notices``, NEXT-V123).

A sentence no pattern matches stays in English and is counted (``untranslated``); a Hindi text
that fails the Hindi wording guard is never shown: the whole response falls back to English
(``fallback``), which passed the English guards.
"""

import logging
import re
from collections.abc import Iterable
from dataclasses import dataclass, field
from functools import lru_cache
from typing import Any, Final

from pydantic import BaseModel, ValidationError

from astrologer.composition.hindi_guard import hindi_guard_violations
from astrologer.knowledge.fear_sweep import held_rule_statements
from astrologer.knowledge.hindi_expert_texts import (
    ApprovedHindi,
    approved_for,
    approved_hindi,
    approved_sentences,
)
from astrologer.localization.catalogue import CATALOGUE
from astrologer.localization.expert_texts import admitted_texts
from astrologer.localization.models import Language, Localization
from astrologer.localization.patterns import Entry, Rendering, fill
from astrologer.localization.special import FALLBACK, SPECIAL
from astrologer.localization.terms import MONTHS
from astrologer.localization.texts_evidence import EVIDENCE_TEXTS, reference_hindi, terms_hindi
from astrologer.localization.texts_notices import AUTHOR_PREFIX, EVIDENCE_NOTICES
from astrologer.localization.texts_panel import (
    OWNER_APPROVED_NOTE,
    READINGS_HINDI_REVIEWED_NOTE,
    SOME_ENGLISH_NOTE,
)

logger = logging.getLogger(__name__)

# Keys whose values are never displayed as prose (codes, ids, versions, internals) or are not the
# app's own words (the user's question, a question a choice sends back).
SKIP_KEYS: Final[frozenset[str]] = frozenset(
    {
        "question",
        "routing",
        "context",
        "evidence_package",
        "selections",
        "state",
        "provenance",
        "career_answer_plan",
        "kind",
        "status",
        "domain",
        "topic",
        "tier",
        "precision",
        "scope",
        "review_scope",
        "posture",
        "chart_scope",
        "weight",
        "answerability",
        "evaluation_status",
        "authorized_precision",
        "reviewer",
        "original_text",
        "author",
        "confidence",
        "calculation_version",
        "methodology_version",
        "chart_type",
        "yoga_id",
        "family",
        "side",
        "first_side",
        "url",
        "href",
        "name_sanskrit",
        "values_as_entered",
        "name_as_entered",
        "shown_as_entered",
        "url_as_entered",
        "cites",
        "glossary_ids",
        # Fixed English labels typed as Literals; the web shows them from its Hindi dictionary.
        "badge",
        "review_type",
    }
)
_SKIP_SUFFIXES: Final[tuple[str, ...]] = ("_id", "_ids", "_version", "_sha256", "_hash", "_code")

# Expert-held fields: kept verbatim (English), listed in ``localization.english_pending_review``.
EXPERT_KEYS: Final[frozenset[str]] = frozenset(
    {"reviewed_statement", "reviewed_interpretations", "statement", "justification", "quote"}
)
# Panel paragraphs whose text carries a paraphrase or a commentary (expert-held after a fixed
# Hindi lead-in).
EXPERT_TOPICS: Final[frozenset[str]] = frozenset({"rule", "provisional", "commentary", "reading"})

_PROSE: Final = re.compile(r"[A-Za-z]{2,}[,;:]?\s+[A-Za-z]{2,}")
# NEXT-V184: fields that hold a line even without two words in a row ("Total: 14 of 36 points.").
# A matching table's ``cites`` is a line too (a string); a panel paragraph's is a list of ids.
_TERSE_KEYS: Final[frozenset[str]] = frozenset({"total_line", "locator"})
_LINE_OR_IDS: Final[frozenset[str]] = frozenset({"cites"})
_WORD: Final = re.compile(r"[A-Za-z]{2}")
_SENTENCE: Final = re.compile(r"(?<=[.!?])\s+(?=[A-Z\"'(])")
_LATIN_RUN: Final = re.compile(r"[A-Za-z]")

PENDING_NOTE: Final = (
    "इस उत्तर में समीक्षित नियमों के पाठ, उनके सरल शब्दों में अर्थ और ज्योतिषी की टिप्पणियाँ अंग्रेज़ी में हैं: "
    "उनका हिंदी संस्करण विशेषज्ञ समीक्षा (पंडित शास्त्री) के लिए लंबित है।"
)

"""The note of an answer whose expert-held texts are all in English (no Hindi approved)."""


@dataclass
class _Context:
    expert: set[str] = field(default_factory=set)
    used_expert: list[str] = field(default_factory=list)
    untranslated: list[str] = field(default_factory=list)
    hindi: list[str] = field(default_factory=list)


class _Index:
    def __init__(self, entries: Iterable[Entry]) -> None:
        self.by_word: dict[str, list[Entry]] = {}
        self.general: list[Entry] = []
        for entry in entries:
            word = entry.first_word
            (self.by_word.setdefault(word, []) if word else self.general).append(entry)

    def candidates(self, text: str) -> Iterable[Entry]:
        yield from self.by_word.get(text.split(" ", 1)[0], ())
        yield from self.general


_INDEX: Final = _Index(CATALOGUE)
# Expert texts a special handler kept (the signification glosses of a Period themes line): its
# strict parse is what makes them trusted, as a field's place does for the other expert texts.
TRUSTED_EXPERT: Final[set[str]] = set()


@lru_cache(maxsize=65536)
def _translate_whole(text: str) -> tuple[str, tuple[str, ...]] | None:
    """The Hindi of ``text`` matched as one pattern, with the expert texts it kept."""
    for handler in SPECIAL:
        special = handler(text)
        if special is not None:
            TRUSTED_EXPERT.update(special[1])
            return special
    for entry in _INDEX.candidates(text):
        match = entry.regex.fullmatch(text)
        if match is None:
            continue
        out = Rendering()
        hindi = fill(entry, match, _nested, out)
        if hindi is not None:
            return hindi, tuple(out.expert_texts)
    # NEXT-HINDI-02: the parsers that compose a line from fixed clauses, after every entry.
    for handler in FALLBACK:
        composed = handler(text)
        if composed is not None:
            return composed
    return None


def _held_hindi(text: str) -> str | None:
    """NEXT-V11-REVIEWED: the Hindi of the fixed wording a held rule shows instead of its own."""
    if not any(text in statement for statement in held_rule_statements()):
        return None
    found = translate_text(text)
    return found[0] if found is not None and not found[1] else None


def _author_hindi(text: str) -> str | None:
    """NEXT-V126: the Hindi of a reading's author line, with the owner's adoption and its date."""
    if not text.startswith(AUTHOR_PREFIX):
        return None
    found = translate_text(text)
    return None if found is None else found[0]


def _own_hindi(text: str) -> str | None:
    """The Hindi of a fixed line of JyotAI's own in an expert-held field: an evidence notice
    (NEXT-V123), the author line (NEXT-V126) or a held rule's wording."""
    return (
        EVIDENCE_NOTICES.get(text)
        or _author_hindi(text)
        or _held_hindi(text)
        or EVIDENCE_TEXTS.get(text)  # NEXT-V192: the reasoning, conventions and notes
    )


def _nested(text: str, out: Rendering) -> str | None:
    approved = approved_hindi().get(text)
    if approved is None and text in admitted_texts():
        approved = approved_for(text)
    if approved is not None:
        return approved.hindi
    if (held := _held_hindi(text)) is not None:
        return held
    if text in admitted_texts():
        if (terms := terms_hindi(text)) is not None:
            return terms
        out.expert_texts.append(text)
        return text
    translated = translate_text(text)
    if translated is None:
        return None
    hindi, experts = translated
    out.expert_texts.extend(experts)
    return hindi


@lru_cache(maxsize=65536)
def translate_text(text: str) -> tuple[str, tuple[str, ...]] | None:
    """The Hindi of a whole text (one pattern, or every sentence), or None if any part lacks one."""
    whole = _translate_whole(text)
    if whole is not None:
        return whole
    sentences = _SENTENCE.split(text)
    if len(sentences) == 1:
        return None
    parts: list[str] = []
    experts: list[str] = []
    for sentence in sentences:
        found = _translate_whole(sentence)
        if found is None:
            return None
        parts.append(found[0])
        experts.extend(found[1])
    return " ".join(parts), tuple(experts)


def untranslated_sentences(text: str) -> list[str]:
    """The sentences of ``text`` no pattern matches (empty when it translates)."""
    if translate_text(text) is not None:
        return []
    return [s for s in _SENTENCE.split(text) if _translate_whole(s) is None]


def _trusted(text: str, ctx: _Context) -> bool:
    return text in ctx.expert or text in TRUSTED_EXPERT or text in admitted_texts()


def _skip(key: str) -> bool:
    return key in SKIP_KEYS or key.endswith(_SKIP_SUFFIXES)


def _is_reading(value: dict[str, Any]) -> bool:
    """A shown reading of a koota, yoga, transit or divisional chart (its ``text`` is
    expert-held)."""
    return "reading_id" in value and "label" in value


def _collect_expert(value: Any, ctx: _Context, expert: bool = False) -> None:
    if isinstance(value, str):
        if expert:
            ctx.expert.add(value)
            ctx.expert.update(s for s in _SENTENCE.split(value))
        return
    if isinstance(value, dict):
        approved = str(value.get("kind", "")).startswith("APPROVED")
        reading = _is_reading(value)
        for key, item in value.items():
            _collect_expert(
                item,
                ctx,
                expert
                or key in EXPERT_KEYS
                or (approved and key == "permitted_wording")
                or (reading and key == "text"),
            )
    elif isinstance(value, list):
        for item in value:
            _collect_expert(item, ctx, expert)


_DATE_ONLY: Final = re.compile(
    r"(?P<day>\d{1,2}) (?P<month>Jan|Feb|Mar|Apr|May|Jun|Jul|Aug|Sep|Oct|Nov|Dec)[a-z]* "
    r"(?P<year>\d{4})"
)


def hindi_date(value: str) -> str | None:
    """ "3 Jun 2027" → "3 जून 2027" (Western digits); None if ``value`` is not such a date."""
    found = _DATE_ONLY.fullmatch(value)
    if found is None:
        return None
    return f"{found.group('day')} {MONTHS[found.group('month')]} {found.group('year')}"


def _localize_string(value: str, ctx: _Context, allow_any_expert: bool, key: str = "") -> str:
    if (quoted := reference_hindi(value)) is not None:
        return quoted
    if not _PROSE.search(value) and not (key in _TERSE_KEYS and _WORD.search(value)):
        return hindi_date(value) or value
    if value in ctx.expert or value in admitted_texts():
        return _expert(value, ctx)
    translated = translate_text(value)
    if translated is not None:
        hindi, experts = translated
        if allow_any_expert or all(_trusted(text, ctx) for text in experts):
            ctx.used_expert.extend(experts)
            ctx.hindi.append(hindi)
            return hindi
    if allow_any_expert:
        # A paraphrase or commentary with no Hindi lead-in: the whole text is expert-held.
        return _expert(value, ctx)
    # Sentence by sentence, keeping any that has no Hindi (counted).
    parts: list[str] = []
    for sentence in _SENTENCE.split(value):
        if sentence in ctx.expert or sentence in admitted_texts():
            parts.append(_expert(sentence, ctx))
            continue
        found = _translate_whole(sentence)
        if found is not None and (allow_any_expert or all(_trusted(t, ctx) for t in found[1])):
            ctx.used_expert.extend(found[1])
            ctx.hindi.append(found[0])
            parts.append(found[0])
        else:
            ctx.untranslated.append(sentence)
            parts.append(sentence)
    return " ".join(parts)


def _walk(value: Any, ctx: _Context, key: str = "", allow_any_expert: bool = False) -> Any:
    if isinstance(value, str):
        return _localize_string(value, ctx, allow_any_expert, key)
    if isinstance(value, list):
        return [_walk(item, ctx, key, allow_any_expert) for item in value]
    if not isinstance(value, dict):
        return value
    approved = str(value.get("kind", "")).startswith("APPROVED")
    expert_paragraph = value.get("topic") in EXPERT_TOPICS
    result: dict[str, Any] = {}
    for name, item in value.items():
        if _skip(name) and not (name in _LINE_OR_IDS and isinstance(item, str)):
            result[name] = item
        elif (
            name in EXPERT_KEYS
            or (approved and name == "permitted_wording")
            or (name == "text" and _is_reading(value))
        ):
            result[name] = _record_expert(item, ctx)
        elif name == "commentary" and isinstance(item, dict):
            # The commentary's label is the paragraph's badge (a fixed label, see SKIP_KEYS).
            result[name] = {
                key: part if key == "label" or _skip(key) else _walk(part, ctx, key)
                for key, part in item.items()
            }
        else:
            result[name] = _walk(item, ctx, name, allow_any_expert or expert_paragraph)
    return result


def _expert(text: str, ctx: _Context) -> str:
    """An expert-held text: its approved Hindi when there is one, else the English
    kept verbatim (listed, so the answer shows the note)."""
    approved = approved_for(text)
    if approved is not None:
        ctx.hindi.append(approved.hindi)
        return approved.hindi
    if (own := _own_hindi(text)) is not None:
        ctx.hindi.append(own)
        return own
    if (quoted := reference_hindi(text)) is not None:
        # A page reference, or the source's own words: quoted, so the wording guard is not asked.
        return quoted
    ctx.used_expert.append(text)
    return text


def _record_expert(value: Any, ctx: _Context) -> Any:
    """An expert-held field: each text with approved Hindi in Hindi, every other one kept and
    listed."""
    if isinstance(value, str):
        return _expert(value, ctx) if _LATIN_RUN.search(value) else value
    if isinstance(value, dict):
        # NEXT-V192: a code ("high", "provisional") and a source verse are no English text; the
        # notice in place of a held verse is.
        return {
            key: item
            if _skip(key) and not (isinstance(item, str) and _own_hindi(item))
            else _record_expert(item, ctx)
            for key, item in value.items()
        }
    if isinstance(value, list):
        return [_record_expert(item, ctx) for item in value]
    return value


def _hindi_reviewed_note(shown: list[ApprovedHindi]) -> str | None:
    """NEXT-V130: that Pandit Shastri reviewed the Hindi of the readings shown, with the date (the
    date beside a reading's label is that of the reading itself)."""
    dates = [item.confirmed_on for item in shown if item.confirmed_on is not None]
    if not dates:
        return None
    on = max(dates)
    return READINGS_HINDI_REVIEWED_NOTE.format(D1=f"{on.day} {MONTHS[f'{on:%b}']} {on.year}")


def localize_payload(payload: dict[str, Any]) -> tuple[dict[str, Any], Localization]:
    """The Hindi copy of a response's JSON and its ``localization`` block.

    Falls back to the English payload (``fallback="english"``) if any Hindi text fails the Hindi
    wording guard."""
    ctx = _Context()
    _collect_expert(payload, ctx)
    localized = _walk(payload, ctx)
    # NEXT-HINDI-02: an approved Hindi expert text may use only its approved exceptions' words;
    # checked on its own, then set aside for the check of the texts around it.
    known: list[ApprovedHindi] = [*approved_hindi().values(), *approved_sentences().values()]
    shown = [a for a in known if any(a.hindi in text for text in ctx.hindi)]
    violations = [v for a in shown for v in hindi_guard_violations(a.hindi) if v not in a.allowed]
    allowed = [*ctx.used_expert, *(a.hindi for a in shown)]
    violations += [v for text in ctx.hindi for v in hindi_guard_violations(text, allowed)]
    if violations:
        logger.warning("hindi_guard_fallback violations=%d", len(violations))
        return payload, Localization(fallback="english")
    if ctx.untranslated:
        logger.info("hindi_untranslated sentences=%d", len(ctx.untranslated))
    pending = tuple(dict.fromkeys(ctx.used_expert))
    return localized, Localization(
        english_pending_review=pending,
        pending_note=None
        if not pending
        else SOME_ENGLISH_NOTE
        if approved_hindi()
        else PENDING_NOTE,
        owner_approved_note=OWNER_APPROVED_NOTE if any(a.review_pending for a in shown) else None,
        hindi_reviewed_note=_hindi_reviewed_note(shown),
        untranslated=tuple(dict.fromkeys(ctx.untranslated)),
    )


def _restore(localized: Any, original: Any, path: tuple[int | str, ...]) -> None:
    """Put the English value back at ``path`` (a fixed label typed as a Literal)."""
    *head, last = path
    target, source = localized, original
    for step in head:
        target, source = target[step], source[step]
    target[last] = source[last]


def localize_model[M: BaseModel](response: M, language: Language) -> M:
    """``response`` itself in English; in Hindi, a copy with Hindi texts and ``localization``.

    A field typed as a fixed English label (a review type, the general-approval badge, a
    commentary's label) keeps its English value: the web shows those labels from its own
    Hindi dictionary."""
    if language != "hi":
        return response
    payload = response.model_dump(mode="json")
    localized, block = localize_payload(payload)
    localized["localization"] = block.model_dump(mode="json")
    model = type(response)
    try:
        return model.model_validate(localized)
    except ValidationError as error:
        for problem in error.errors():
            if problem["type"] != "literal_error":
                raise
            _restore(localized, payload, tuple(problem["loc"]))
    return model.model_validate(localized)
