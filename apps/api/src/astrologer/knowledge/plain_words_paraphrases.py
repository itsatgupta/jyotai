"""NEXT-PLAINWORDS-01: pre-approved plain-English paraphrases of the rules the app can show.

Design: ``docs/review/pre-approved-plain-words.md``.  Every rule an answer can show (reviewed
natal rules, reviewed timing rules and provisional rules whose wording is shown; withheld and
held rules show only a notice and need none) may have one paraphrase: two to four sentences
in plain English, drafted offline by a language model (``tests/plain_words_draft.py``), read
and approved once by the project owner, then shown by the deterministic "In plain words"
panel under the rule's admitted text.  The admitted text itself is never changed.

The paraphrases live in a companion corpus (``jyotish.plain-words.paraphrases``, JSON beside
this module), one record per rule, bound to the exact statement the app displays by its
SHA-256.  A record is shown only when all of these hold:

* its status is ``OWNER_APPROVED`` (with the owner's approval date); ``DRAFT`` and
  ``REJECTED`` records are never shown;
* its rule id, rule version and statement hash match the rule as the app shows it today (a
  new rule version or a reviewer's change makes the record stale: the panel then shows
  nothing for that rule until a new paraphrase is approved);
* its text passes :func:`paraphrase_violation` (the same checks the drafter applies).

Owner-only approval of astrology wording is labelled "owner-approved, not independently
certified" (owner decision, 2026-12-02); promotion to "reviewed" needs the independent
reviewer's record and is not built.
"""

import hashlib
import json
import logging
import re
from collections.abc import Iterable, Mapping
from datetime import date
from functools import cache
from importlib import resources
from typing import Final, Literal

from pydantic import BaseModel, ConfigDict, Field, model_validator

from astrologer.composition.children_guard import child_wording_violation
from astrologer.composition.comparison_guard import ranking_violation
from astrologer.composition.evaluative_guard import evaluative_violation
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
    _TECH_ENTRY_IDS,
    _alias_in,
    _entities,
    _meaning_vocabulary,
    _words,
)
from astrologer.knowledge.glossary import active_glossary

_LOGGER = logging.getLogger(__name__)

CORPUS_FILE: Final = "jyotish-plain-words-paraphrases.json"
CORPUS_ID: Final = "jyotish.plain-words.paraphrases"
OWNER_APPROVED_LABEL: Final = "owner-approved, not independently certified"
MIN_SENTENCES: Final = 2
MAX_SENTENCES: Final = 4
MAX_PARAPHRASE_CHARS: Final = 700

# "timing_reading" (NEXT-TIMING-FIX): a Career timing reading shown under the reviewer's general
# approval (P2, P5), never a reviewed timing rule.
RuleKind = Literal["reviewed", "timing", "provisional", "timing_reading"]
ParaphraseStatus = Literal["DRAFT", "OWNER_APPROVED", "REJECTED"]


class _Frozen(BaseModel):
    model_config = ConfigDict(frozen=True, extra="forbid")


def statement_sha256(statement: str) -> str:
    """The binding hash: SHA-256 of the statement exactly as the app displays it."""
    return hashlib.sha256(statement.encode("utf-8")).hexdigest()


# --- the rules the app can show ------------------------------------------------------------


class CatalogueRule(_Frozen):
    """One rule the app can show, with its statement exactly as displayed."""

    rule_id: str
    rule_version: str
    kind: RuleKind
    domain: str
    statement: str
    # Reviewed natal rules: the admitted interpretation; provisional rules: the badge's
    # confidence; timing rules: the source verse.
    reference: str

    @property
    def statement_sha256(self) -> str:
        return statement_sha256(self.statement)


@cache
def rule_catalogue() -> tuple[CatalogueRule, ...]:
    """Every rule an answer can show today, in a fixed order: reviewed natal rules (active
    manifest order, withheld wording excluded), reviewed timing rules, provisional rules whose
    wording is shown, then the Career timing readings whose wording is shown.  A statement the
    children guard would hold is excluded too (the app shows the held notice instead)."""
    from astrologer.knowledge.career_timing_readings import (
        ACTIVE_CAREER_TIMING_READINGS,
        HOLD_REASONS,
    )
    from astrologer.knowledge.provisional_pack_v7 import ACTIVE_PROVISIONAL_CORPUS
    from astrologer.knowledge.tenth_lord_in_7_pack_v1 import (
        ACTIVE_PRODUCTION_RELEASE,
        WITHHELD_WORDING_RULE_IDS,
    )
    from astrologer.timing_rules.models import ProductionCareerTimingReleaseV2
    from astrologer.timing_rules.registry import get_active_timing_release

    rules: list[CatalogueRule] = []
    interpretations = {
        item.interpretation_id: item for item in ACTIVE_PRODUCTION_RELEASE.registry.interpretations
    }
    for envelope in ACTIVE_PRODUCTION_RELEASE.envelopes:
        if envelope.rule.rule_id in WITHHELD_WORDING_RULE_IDS:
            continue
        interpretation = interpretations[envelope.interpretation_id]
        if child_wording_violation(interpretation.statement) is not None:
            continue
        rules.append(
            CatalogueRule(
                rule_id=envelope.rule.rule_id,
                rule_version=envelope.rule.rule_version,
                kind="reviewed",
                domain=envelope.domain.value,
                statement=interpretation.statement,
                reference=(
                    f"{interpretation.interpretation_id}@{interpretation.interpretation_version}"
                ),
            )
        )
    release = get_active_timing_release()
    if not isinstance(release, ProductionCareerTimingReleaseV2):
        raise TypeError("the active timing release carries no reviewed source records")
    for timing_rule in release.rules:
        source_id = getattr(timing_rule, "source_id", None)
        (source,) = (
            source for source in release.sources if getattr(source, "source_id", None) == source_id
        )
        rules.append(
            CatalogueRule(
                rule_id=timing_rule.rule_id,
                rule_version=timing_rule.rule_version,
                kind="timing",
                domain=timing_rule.domain,
                statement=source.reviewed_interpretation,
                reference=f"{source.source_work}, {source.section}, verse {source.verse}",
            )
        )
    for provisional in ACTIVE_PROVISIONAL_CORPUS.rules:
        if provisional.wording != "shown" or child_wording_violation(provisional.statement):
            continue
        rules.append(
            CatalogueRule(
                rule_id=provisional.rule_id,
                rule_version=provisional.rule.rule_version,
                kind="provisional",
                domain=provisional.domain.value,
                statement=provisional.statement,
                reference=f"{ACTIVE_PROVISIONAL_CORPUS.release_id}, "
                f"{provisional.justification.confidence.value} confidence",
            )
        )
    # Last, so the review sheet's A1-A40 keep their numbers.  NEXT-PANEL-FIX: P1, P3, P4 and P6,
    # shown again, after P2 and P5 (stable sort), so that A41-A43 keep theirs too.
    for reading in sorted(
        ACTIVE_CAREER_TIMING_READINGS.readings, key=lambda reading: reading.code in HOLD_REASONS
    ):
        if reading.wording != "shown" or child_wording_violation(reading.statement):
            continue
        rules.append(
            CatalogueRule(
                rule_id=reading.reading_id,
                rule_version=reading.reading_version,
                kind="timing_reading",
                domain="career",
                statement=reading.statement,
                reference=f"{ACTIVE_CAREER_TIMING_READINGS.release_id} ({reading.code}), "
                f"{reading.justification.confidence.value} confidence",
            )
        )
    return tuple(rules)


# --- the checks ------------------------------------------------------------------------------

_ORDINAL_OR_CHART: Final = re.compile(r"\b(?:(?:1[0-2]|[1-9])(?:st|nd|rd|th)|D\d{1,2})\b")
_DOUBLE_NEGATIVE: Final = re.compile(r"\bneither\b[^.;]*\b(?:not|n't|never)\b", re.I)
_SENTENCE_SPLIT: Final = re.compile(r"(?<=[.!?])\s+(?=[A-Z\"'(])")
_DEVANAGARI: Final = re.compile(r"[ऀ-ॿ]+")
_REVIEWED: Final = re.compile(r"\breview(?:ed|er)?\b", re.I)
# Fear-based or doom wording, barred in every paraphrase whatever the rule says (the domain
# guards add their own lists).
_FEAR: Final = re.compile(
    r"\b(?:fear\w*|afraid|scar(?:y|ed|es)|danger\w*|doom\w*|curse[sd]?|misfortunes?|"
    r"disasters?|disastrous|calamit(?:y|ies)|catastroph\w*|tragic|traged(?:y|ies)|"
    r"ruin\w*|suffer\w*|afflict\w*|malefic|evil|punish\w*|threat\w*|beware|dread\w*|grim|"
    r"bleak|unlucky|bad\s+luck|hardships?|downfall|doomed|cursed)\b",
    re.I,
)
# Limits a paraphrase must keep when its statement has them.
_BY_ITSELF: Final = re.compile(r"\bby\s+(?:it|them)sel(?:f|ves)\b|\bindependently\b", re.I)
_BY_ITSELF_KEPT: Final = re.compile(
    r"\b(?:by\s+(?:it|them)sel(?:f|ves)|on\s+(?:its|their)\s+own|alone|independently)\b", re.I
)
_LIMIT_VERBS: Final = (
    r"establish|guarantee|assert|provide|assess|say|predict|promise|prove|confirm|decide|"
    r"tell|show|fix|mean|determine"
)
_NEGATED_LIMIT: Final = re.compile(
    rf"\b(?:not|never|nor)\b(?:\s+\w+){{0,3}}?\s+(?P<verb>{_LIMIT_VERBS})\w*\b(?P<rest>[^.;]*)",
    re.I,
)
_NEGATED_LIMIT_KEPT: Final = re.compile(
    rf"(?:\b(?:not|never|nor)\b|n't\b)[^.;]{{0,60}}?\b(?:{_LIMIT_VERBS})\w*", re.I
)
_CONTEXT: Final = re.compile(r"\bcontext(?:ual)?\b", re.I)
_CONTEXT_KEPT: Final = re.compile(r"\bcontext(?:ual)?\b|\bbackground\b", re.I)
_ATTRIBUTION: Final = re.compile(
    r"\bthe\s+(?:selected\s+|reviewed\s+)?(?:BPHS\s+)?(?:text|passage|rendering)\b|"
    r"\bShastra\b|\bBPHS\b",
    re.I,
)
_ATTRIBUTION_KEPT: Final = re.compile(
    r"\bthe\s+(?:\w+\s+){0,2}(?:text|passage|rendering|source)\b|\bclassical\b", re.I
)
# A limit item whose own word a wording guard bars ("scores" is tally vocabulary for the
# ranking guard) is kept by a plain synonym.
LIMIT_SYNONYMS: Final[Mapping[str, tuple[str, ...]]] = {"scores": ("marks", "grades")}
_ITEM_SPLIT: Final = re.compile(r",\s*|\s+or\s+|\s+and\s+", re.I)
_ITEM_STOP: Final = frozenset(
    {
        "specific",
        "that",
        "this",
        "these",
        "their",
        "there",
        "they",
        "them",
        "with",
        "from",
        "such",
        "whom",
        "establish",
        "guarantee",
        "provide",
        "assert",
        "assess",
        "independently",
        "whether",
    }
)


def _sentences(text: str) -> list[str]:
    return [part for part in _SENTENCE_SPLIT.split(text.strip()) if part.strip()]


def _present(word: str, words: set[str]) -> bool:
    """``word`` occurs in ``words``: exactly, as a plural, or sharing a stem (the first six
    letters, so "educational" ~ "education"; a shorter word as the start of a longer one, so
    "child" ~ "children")."""
    if len(word) >= 6:
        stem = word[:6]
        return any(candidate.startswith(stem) for candidate in words)
    return any(
        candidate == word
        or candidate in {word + "s", word.removesuffix("s")}
        or (len(word) >= 4 and candidate.startswith(word))
        for candidate in words
    )


def limit_items(statement: str) -> tuple[tuple[str, ...], ...]:
    """The objects of each negated limit in ``statement`` ("does not establish a specific
    profession, promotion, income, or timing" -> (profession,), (promotion,), ...), each as
    its content words: a paraphrase keeps an item when it has one of them."""
    items: list[tuple[str, ...]] = []
    for match in _NEGATED_LIMIT.finditer(statement):
        for part in _ITEM_SPLIT.split(match.group("rest")):
            words = tuple(
                word
                for word in re.findall(r"[a-z]+", part.lower())
                if len(word) >= 4 and word not in _ITEM_STOP
            )
            if words:
                items.append(words)
    return tuple(items)


def _domain_wording(text: str, domain: str, statement: str) -> str | None:
    """Every domain guard: the rule's own domain strictly; another domain's word only where
    the admitted statement has it (as the live explainer's validator does)."""
    for guard_domain, guard in _DOMAIN_GUARDS.items():
        bad = guard(text, ())
        if bad is not None and (guard_domain == domain or bad.lower() not in statement.lower()):
            return f"domain_wording:{bad.lower()}"
    return None


def paraphrase_violation(text: str, rule: CatalogueRule) -> str | None:
    """Why ``text`` cannot be a paraphrase of ``rule``'s statement, or None.

    Shape (two to four sentences, at most 700 characters); no new fact (no number, date,
    planet, sign, nakshatra, house, lord, technical term or Sanskrit word the statement lacks;
    a house whose lord the statement names may be named); no new meaning (no interpretive,
    outcome or life-area word of the controlled vocabulary the statement lacks; never
    "reviewed" unless the statement says so); every limit kept ("by itself", each negated
    "does not establish/guarantee/say" with each object it lists, "contextual", and the
    attribution to the text); every wording guard (ranking, evaluative, certainty, banned
    terms, uncited source or timing claims, children, the domain guards) and no fear-based
    wording."""
    text = " ".join(text.split())
    statement = rule.statement
    if not text:
        return "empty"
    if len(text) > MAX_PARAPHRASE_CHARS:
        return "too_long"
    count = len(_sentences(text))
    if not MIN_SENTENCES <= count <= MAX_SENTENCES:
        return "sentence_count"
    lowered = text.lower()
    statement_lower = statement.lower()
    # No new fact.  A house ordinal ("9th") or chart name ("D1") the statement itself writes
    # may stay (houses are checked as entities below); any other digit is a new number.
    digits_text = _ORDINAL_OR_CHART.sub(
        lambda match: "" if match.group().lower() in statement_lower else match.group(), text
    )
    if _DIGITS_RE.search(digits_text) or (
        (cardinal := _CARDINAL_RE.search(text)) and cardinal.group().lower() not in statement_lower
    ):
        return "literal_number"
    if (month := _MONTH_RE.search(text)) and month.group().lower().rstrip(
        "."
    ) not in statement_lower:
        return "literal_date"
    for pattern in (_PLANET_RE, _SIGN_RE, _NAKSHATRA_RE):
        for match in pattern.finditer(text):
            if match.group().lower() not in statement_lower:
                return "new_chart_name"
    allowed = _entities(statement)
    allowed |= {("H", value) for kind, value in allowed if kind == "L"}
    if not _entities(text) <= allowed:
        return "new_house"
    glossary = active_glossary()
    for entry_id in _TECH_ENTRY_IDS:
        entry = glossary.entry(entry_id)
        if entry is None:
            continue
        aliases = [alias.lower() for alias in entry.aliases]
        if any(_alias_in(alias, lowered) for alias in aliases) and not any(
            _alias_in(alias, statement_lower) for alias in aliases
        ):
            return "new_term"
    if not set(_DEVANAGARI.findall(text)) <= set(_DEVANAGARI.findall(statement)):
        return "new_sanskrit"
    # No new meaning.
    statement_words = _words(statement)
    vocabulary = _meaning_vocabulary()
    # In text order, so the reason names the first such word (a set's order varies by run).
    for word in sorted(_words(text), key=lambda found: (lowered.find(found), found)):
        if word in vocabulary and not _present(word, statement_words):
            return f"new_meaning:{word}"
    if _REVIEWED.search(text) and not _REVIEWED.search(statement):
        return "reviewed_claim"
    if _DOUBLE_NEGATIVE.search(text):
        return "double_negative"
    # Every limit kept.
    if _BY_ITSELF.search(statement) and not _BY_ITSELF_KEPT.search(text):
        return "limit_dropped:by_itself"
    if _NEGATED_LIMIT.search(statement) and not _NEGATED_LIMIT_KEPT.search(text):
        return "limit_dropped:does_not_establish"
    text_words = _words(text)
    for item in limit_items(statement):
        words = (*item, *(synonym for word in item for synonym in LIMIT_SYNONYMS.get(word, ())))
        if not any(_present(word, text_words) for word in words):
            return f"limit_dropped:{item[0]}"
    if _CONTEXT.search(statement) and not _CONTEXT_KEPT.search(text):
        return "limit_dropped:context"
    if _ATTRIBUTION.search(statement) and not _ATTRIBUTION_KEPT.search(text):
        return "limit_dropped:attribution"
    # Every wording guard; no fear-based text.
    if _STRICT_BANNED.search(text):
        return "banned_term"
    for match in _MUST_BE_CITED.finditer(text):
        if match.group().lower() not in statement_lower:
            return "uncited_source_or_timing_claim"
    if (ranking := ranking_violation(text)) is not None:
        return f"ranking_wording:{ranking.lower()}"
    if (evaluative := evaluative_violation(text)) is not None:
        return f"evaluative_wording:{evaluative.lower()}"
    for sentence in _sentences(text):
        certainty = _CERTAINTY_RE.search(sentence)
        if certainty and not _LIMITATION_POSTURE.search(sentence):
            return f"certainty_wording:{certainty.group().lower()}"
    if child_wording_violation(text) is not None:
        return "children_wording"
    if (domain := _domain_wording(text, rule.domain, statement)) is not None:
        return domain
    if (fear := _FEAR.search(text)) is not None:
        return f"fear_wording:{fear.group().lower()}"
    return None


# --- the corpus ------------------------------------------------------------------------------


class DraftProvenance(_Frozen):
    """Who drafted a paraphrase: the model, the drafting prompt version, the date, and how
    many attempts it took to pass the checks."""

    model_id: str = Field(min_length=1, max_length=80)
    prompt_version: str = Field(min_length=1, max_length=80)
    drafted_on: date
    attempts: int = Field(ge=1, le=10)


class OwnerApproval(_Frozen):
    """The project owner's approval (owner decision, 2026-12-02: the owner signs off wording;
    labelled "owner-approved, not independently certified")."""

    approved_by: Literal["project owner"] = "project owner"
    approved_on: date
    # True when the owner approved an edited text rather than the draft as written.
    edited: bool = False


class ParaphraseRecord(_Frozen):
    """One rule's paraphrase, bound to the statement the app displays."""

    rule_id: str = Field(min_length=1, max_length=128)
    rule_version: str = Field(min_length=1, max_length=16)
    kind: RuleKind
    domain: str
    statement_sha256: str = Field(pattern=r"^[0-9a-f]{64}$")
    text: str = Field(min_length=1, max_length=MAX_PARAPHRASE_CHARS)
    status: ParaphraseStatus
    drafted_by: DraftProvenance
    owner_approval: OwnerApproval | None = None

    @model_validator(mode="after")
    def _approval_matches_status(self) -> "ParaphraseRecord":
        if (self.status == "OWNER_APPROVED") != (self.owner_approval is not None):
            raise ValueError("an OWNER_APPROVED record (and only one) carries the owner approval")
        return self

    @property
    def label(self) -> str | None:
        return OWNER_APPROVED_LABEL if self.status == "OWNER_APPROVED" else None


class ParaphraseCorpus(_Frozen):
    corpus_id: Literal["jyotish.plain-words.paraphrases"]
    version: str = Field(pattern=r"^v\d+$")
    language: Literal["en"]
    note: str
    records: tuple[ParaphraseRecord, ...] = ()

    @model_validator(mode="after")
    def _unique(self) -> "ParaphraseCorpus":
        rule_ids = [record.rule_id for record in self.records]
        hashes = [record.statement_sha256 for record in self.records]
        if len(rule_ids) != len(set(rule_ids)) or len(hashes) != len(set(hashes)):
            raise ValueError("one paraphrase record per rule and per statement")
        return self

    @property
    def release_id(self) -> str:
        return f"{self.corpus_id}@{self.version}"

    def content_sha256(self) -> str:
        payload = json.dumps(self.model_dump(mode="json"), sort_keys=True, ensure_ascii=False)
        return hashlib.sha256(payload.encode()).hexdigest()


def record_problem(record: ParaphraseRecord, catalogue: Iterable[CatalogueRule]) -> str | None:
    """Why ``record`` cannot be shown even if approved: no such rule, a stale binding (rule
    version or statement changed), or a failed check; None when it is sound."""
    rule = next((item for item in catalogue if item.rule_id == record.rule_id), None)
    if rule is None:
        return "unknown_rule"
    if (
        rule.rule_version != record.rule_version
        or rule.statement_sha256 != record.statement_sha256
        or rule.kind != record.kind
        or rule.domain != record.domain
    ):
        return "stale_binding"
    return paraphrase_violation(record.text, rule)


def rules_to_paraphrase() -> tuple[CatalogueRule, ...]:
    """The catalogue without the readings already written in plain words (NEXT-V170: Pandit
    Shastri's own, ``REVIEWED_INDIVIDUALLY``): they are shown as they are, with no paraphrase."""
    from astrologer.knowledge.tenth_lord_in_7_pack_v1 import REVIEWED_INDIVIDUALLY

    return tuple(rule for rule in rule_catalogue() if rule.rule_id not in REVIEWED_INDIVIDUALLY)


def approved_paraphrases(
    corpus: ParaphraseCorpus, catalogue: Iterable[CatalogueRule] | None = None
) -> Mapping[str, ParaphraseRecord]:
    """The records the panel may show, by statement hash: owner-approved, bound to the rule as
    it is displayed today and passing every check.  An approved record that fails is refused
    and logged (rule id and reason only)."""
    rules = tuple(catalogue if catalogue is not None else rule_catalogue())
    usable: dict[str, ParaphraseRecord] = {}
    for record in corpus.records:
        if record.status != "OWNER_APPROVED":
            continue
        problem = record_problem(record, rules)
        if problem is not None:
            _LOGGER.warning(
                "plain_words_paraphrase_refused rule_id=%s reason=%s", record.rule_id, problem
            )
            continue
        usable[record.statement_sha256] = record
    return usable


@cache
def active_paraphrase_corpus() -> ParaphraseCorpus:
    """The packaged paraphrase corpus (loaded once)."""
    text = resources.files("astrologer.knowledge.data").joinpath(CORPUS_FILE).read_text("utf-8")
    return ParaphraseCorpus.model_validate(json.loads(text))
