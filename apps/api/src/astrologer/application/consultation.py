"""Short-lived, evidence-linked Ask consultation state and deterministic follow-ups."""

import hashlib
import hmac
import json
import logging
import re
import secrets
import time
from collections.abc import Iterable
from dataclasses import dataclass
from dataclasses import replace as dataclass_replace
from datetime import UTC, date, datetime, timedelta
from datetime import time as datetime_time
from threading import Lock
from typing import Annotated, Final, Literal
from uuid import uuid4

from pydantic import BaseModel, ConfigDict, Field, SecretStr

from astrologer.application import friendly
from astrologer.application.analyze import DeterministicAnalysisRequest
from astrologer.application.answer import AskJyotAIResult, AskJyotAIService
from astrologer.application.answer_plan import dasha_segment_id
from astrologer.application.career_synthesis import claim_labels, why_section
from astrologer.application.domain_pipeline import DomainStages, DomainTexts, YearDashaTexts
from astrologer.application.domains import DOMAIN_CONFIGS, comparison_domains, domain_config
from astrologer.composition.career_claims import CareerClaim, ClaimKind
from astrologer.composition.models import (
    CareerSynthesis,
    CareerYearComparison,
    ConsultationSection,
    DetailedComposedAnswer,
    PlannedDashaSegment,
)
from astrologer.knowledge import ACTIVE_PRODUCTION_RELEASE
from astrologer.localization.models import Localization, localization_field
from astrologer.questions import devanagari as hi
from astrologer.questions.children_scope import child_question_scope
from astrologer.questions.education_scope import education_question_scope
from astrologer.questions.health_scope import health_question_scope
from astrologer.questions.models import (
    QuestionDomain,
    QuestionIntent,
    QuestionRequest,
    RoutingStatus,
    TimeRangeKind,
)
from astrologer.questions.router import (
    QuestionIntentRouter,
    bare_year_comparison,
    question_domains,
)
from astrologer.questions.topics import current_dasha_question, names_dasha, period_question
from astrologer.questions.transit_scope import transit_question
from astrologer.timing_rules.registry import get_active_timing_release

logger = logging.getLogger(__name__)

FINGERPRINT_KEY_MIN_LENGTH = 32


class ConsultationError(ValueError):
    """A stale, cross-profile, or forged consultation reference."""


class ConsultationRequest(DeterministicAnalysisRequest):
    consultation_id: str | None = Field(default=None, max_length=64)
    reference_turn_id: str | None = Field(default=None, max_length=64)
    claim_ids: tuple[Annotated[str, Field(min_length=1, max_length=256)], ...] = Field(
        default=(), max_length=20
    )
    evidence_item_ids: tuple[Annotated[str, Field(min_length=1, max_length=256)], ...] = Field(
        default=(), max_length=20
    )
    timing_references: tuple[Annotated[str, Field(min_length=1, max_length=256)], ...] = Field(
        default=(), max_length=20
    )


class ConsultationTurn(BaseModel):
    model_config = ConfigDict(frozen=True, extra="forbid")

    consultation_id: str
    turn_id: str
    domain: QuestionDomain | None = None
    intent: QuestionIntent | None = None
    claim_ids: tuple[str, ...] = ()
    evidence_item_ids: tuple[str, ...] = ()
    timing_references: tuple[str, ...] = ()
    manifest_id: str
    manifest_version: str
    methodology_version: str
    timing_release_id: str
    timing_release_version: str
    limitation: bool = False


class ConsultationChoice(BaseModel):
    """A plain-language follow-up option; ids travel in ``claim_ids``, never in the label."""

    model_config = ConfigDict(frozen=True, extra="forbid")

    label: str = Field(min_length=1)
    question: str = Field(min_length=1)
    claim_ids: tuple[str, ...] = ()


class ConsultationResponse(BaseModel):
    model_config = ConfigDict(frozen=True, extra="forbid")

    # NEXT-HINDI-01: only a Hindi response carries it (every English one is unchanged).
    localization: Localization | None = localization_field()
    state: ConsultationTurn
    analysis: AskJyotAIResult | None = None
    reply: str | None = None
    status: Literal["answered", "clarification", "unsupported"] = "answered"
    source_references: tuple[str, ...] = ()
    resolved_claim_ids: tuple[str, ...] = ()
    resolved_evidence_item_ids: tuple[str, ...] = ()
    resolved_timing_references: tuple[str, ...] = ()
    consultation_sections: tuple[ConsultationSection, ...] = ()
    choices: tuple[ConsultationChoice, ...] = ()
    career_comparison: CareerYearComparison | None = None


# Fixed comparison follow-up texts (no ranking words; see comparison_guard).
COMPARISON_WHY_REPLY = (
    "I don't rank {a} and {b} because JyotAI has no reviewed method for ranking periods. "
    "The reviewed rules describe context only: none of them has an approved direction, none "
    "is tagged with the part of career it speaks to, and there is no approved convention for "
    "two periods that carry different indications. "
    "An indication not applying in a year is not evidence against that year. "
    "Choose a year to see its full answer, or ask what would allow a ranking."
)
COMPARISON_RANKING_PRECONDITIONS_REPLY = (
    "A ranking would need all of the following, and none of them is in place today. "
    "First, an independent Jyotish reviewer approves, for each rule, whether its stated result "
    "has a direction or is context only. "
    "Second, the reviewer tags each rule with the part of career it speaks to, such as "
    "opportunity, stability, income, or recognition, so that any ranking is made for one part "
    "at a time and never overall. "
    "Third, a reviewed, source-backed convention says what to do when two periods carry "
    "different indications. "
    "Fourth, the reviewer signs off on the method with worked test cases. "
    "Even then, matches would never be added up or counted to decide between periods."
)


# Domains with an active year-vs-year comparison method (only Career today); a bare
# comparison with no Career turn offers one button per entry.  NEXT-CONSOLIDATE-01: read from
# the domain registry (the domains whose stages include a comparison).
COMPARISON_DOMAINS: tuple[QuestionDomain, ...] = comparison_domains()
BARE_COMPARISON_CLARIFICATION = "Which area should I compare {a} and {b} for?"
BARE_COMPARISON_CHOICE_QUESTION = "Compare {a} and {b} for my {domain}"


def _choice(label: str, question: str, *claim_ids: str) -> ConsultationChoice:
    return ConsultationChoice(
        label=label[0].upper() + label[1:], question=question, claim_ids=claim_ids
    )


def _join_or(items: tuple[str, ...] | list[str]) -> str:
    values = list(items)
    if len(values) <= 1:
        return "".join(values)
    return ", ".join(values[:-1]) + " or " + values[-1]


def _label_topic(label: str) -> str | None:
    """The part of a plain label after 'about'/'for', for matching a typed mention."""
    for joiner in (" about ", " for "):
        if joiner in label:
            return label.split(joiner, 1)[-1].lower()
    return None


def _without_labels(question: str, anchor: "_Anchor") -> str:
    """The question with any plain claim label removed, before keyword routing.

    A label such as "the reviewed timing indication for Moon Mahadasha with Venus
    Antardasha" names a claim; its period words must not route the turn to the Dasha path.
    """
    ledger = anchor.answer.claim_ledger
    labels = claim_labels(_approved(ledger.claims if ledger else ()))
    for label in sorted(labels.values(), key=len, reverse=True):
        question = question.replace(label.lower(), " ")
    return question


_YEAR = re.compile(r"\b(?:19|20)\d{2}\b")
_COMPARISON_WORDS = re.compile(
    r"\b(compare|better|versus|vs\.?|worse|more favorable)\b"
    # NEXT-HINDI-02: तुलना, बेहतर, बनाम (Hinglish behtar, tulna).
    + "|"
    + hi.COMPARE.pattern
)

# NEXT-HINDI-02: the follow-ups in Hindi and Hinglish, each beside the English words it mirrors.
_HI_YEAR: Final = r"(?:19|20)\d{2}"
_HI_END: Final = r"\s*[?।.!]?\s*"
# "dasha", "antardasha" (the year's Dasha after a Career year answer).
_DASHA_HI: Final = re.compile(hi.words("दशा", "दशाएँ", "दशाएं", "दशाओं", "अंतर्दशा", "अन्तर्दशा"))
# "dasha", "dashas", "antardasha", "mahadasha", "period(s)", "timing".
_DASHA_PERIOD_HI: Final = re.compile(
    hi.words(
        "दशा",
        "दशाएँ",
        "दशाएं",
        "दशाओं",
        "महादशा",
        "अंतर्दशा",
        "अन्तर्दशा",
        "अवधि",
        "अवधियाँ",
        "अवधियां",
        "समय",
    )
    + r"|\b(?:samay|awadhi|avadhi)\b"
)
# "dasha", "antardasha", "period".
_DASHA_NARROW_HI: Final = re.compile(
    hi.words("दशा", "दशाएँ", "दशाएं", "अंतर्दशा", "अन्तर्दशा", "अवधि") + r"|\b(?:awadhi|avadhi)\b"
)
# "why", "explain", "detail", "more".
_EXPLAIN_HI: Final = re.compile(
    hi.words(
        "क्यों",
        "क्यूँ",
        "क्यूं",
        "समझाइए",
        "समझाइये",
        "समझाओ",
        "समझाएँ",
        "समझाएं",
        "समझा दीजिए",
        "विस्तार",
        "विस्तार से",
        "और बताइए",
        "और बताओ",
        "अधिक जानकारी",
    )
    + r"|\b(?:kyon|kyun|kyu|samjhaiye|samjhao|samjhaao|vistar)\b"
)
# "why", "explain", "what did you say / mean", "you said" (a year-only follow-up).
_YEAR_ONLY_HI: Final = re.compile(
    hi.words(
        "क्यों",
        "क्यूँ",
        "क्यूं",
        "समझाइए",
        "समझाइये",
        "समझाओ",
        "समझाएँ",
        "समझाएं",
        "कहा",
        "कहा था",
        "कहते",
        "मतलब",
        "तात्पर्य",
    )
    + r"|\b(?:kyon|kyun|kyu|samjhaiye|samjhao|kaha|matlab)\b"
)
# "limitations", "how certain", "does this not establish".
_LIMITS_HI: Final = re.compile(
    hi.words("सीमा", "सीमाएँ", "सीमाएं", "सीमाओं", "कितना निश्चित", "कितना पक्का", "स्थापित नहीं")
    + r"|\b(?:seema|seemayen)\b"
)
# "placement", "planetary".
_PLACEMENT_HI: Final = re.compile(hi.words("ग्रह स्थिति", "ग्रह-स्थिति", "ग्रहों की स्थिति", "स्थिति"))
# "What about 2028?": "और 2028?", "2028 के बारे में क्या?", "2028 का क्या?" (Hinglish "aur 2028?").
_WHAT_ABOUT_YEAR_HI: Final = re.compile(
    rf"(?:और|तो)\s*({_HI_YEAR})\s*(?:(?:के\s*बारे\s*में|का|में)\s*)?(?:क्या\s*)?{_HI_END}"
    rf"|({_HI_YEAR})\s*(?:के\s*बारे\s*में|का|में)\s*क्या\s*(?:है\s*)?{_HI_END}"
    rf"|({_HI_YEAR})\s*के\s*बारे\s*में{_HI_END}"
    rf"|(?:aur|to)\s+({_HI_YEAR})(?:\s+(?:ke\s+baare\s+mein|ke\s+bare\s+mein|ka|mein|me))?"
    r"(?:\s+kya)?\s*\??\s*"
    rf"|({_HI_YEAR})\s+(?:ke\s+baare\s+mein|ke\s+bare\s+mein|ka|mein|me)\s+kya(?:\s+hai)?\s*\??\s*"
)
# "And next year?", "What about next year?": "और अगले साल?", "अगले साल के बारे में क्या?".
_WHAT_ABOUT_NEXT_HI: Final = re.compile(
    rf"(?:और|तो)\s*(?:{hi.NEXT_YEAR.pattern})\s*(?:(?:के\s*बारे\s*में|का|में)\s*)?(?:क्या\s*)?"
    rf"{_HI_END}"
    rf"|(?:{hi.NEXT_YEAR.pattern})\s*(?:के\s*बारे\s*में|का|में)\s*क्या\s*(?:है\s*)?{_HI_END}"
    r"|(?:aur|to)\s+(?:agle|agla)\s+(?:saal|sal)(?:\s+(?:ke\s+baare\s+mein|ka|mein))?"
    r"(?:\s+kya)?\s*\??\s*"
)
# "Explain 2027" after a comparison: "2027 समझाइए", "2027 के बारे में बताइए", "समझाइए 2027".
_EXPLAIN_YEAR_HI: Final = re.compile(
    rf"({_HI_YEAR})\s*(?:को\s*)?(?:समझाइए|समझाइये|समझाओ|समझाएँ|समझाएं|के\s*बारे\s*में\s*"
    rf"(?:बताइए|बताओ|बताएँ|बताएं))\s*(?:क्या\s*)?{_HI_END}"
    rf"|(?:समझाइए|समझाइये|समझाओ|समझाएँ|समझाएं)\s*({_HI_YEAR}){_HI_END}"
    rf"|({_HI_YEAR})\s+(?:samjhaiye|samjhao|ke\s+baare\s+mein\s+(?:batao|bataiye))\s*\??\s*"
    rf"|(?:samjhaiye|samjhao)\s+({_HI_YEAR})\s*\??\s*"
)
# "Why?" after a comparison: "क्यों?" (Hinglish "kyon?").
_WHY_ONLY_HI: Final = re.compile(rf"(?:क्यों|क्यूँ|क्यूं){hi.E}[^0-9]*|(?:kyon|kyun|kyu)\b[^0-9]*")
# "What would allow a ranking?": "रैंकिंग के लिए क्या चाहिए?", "रैंकिंग कैसे संभव होगी?".
_RANKING_HI: Final = re.compile(
    r"(?:रैंक|रैंकिंग|क्रम)[ऀ-ॿ]*.*(?:के\s*लिए\s*क्या|कैसे|संभव|चाहिए)"
    r"|\b(?:ranking|rank)\b.*\b(?:kaise|chahiye|sambhav)\b"
)


def _whole_question(question: str) -> bool:
    """A question the app offers whole, which a button may send with the turn it stands under."""
    return bool(_YEAR_CHOICE.fullmatch(question) or _OWN_QUESTION.fullmatch(question))


def _year_question(anchor: "_Anchor", year: int) -> str:
    """The earlier answer's subject asked again for one year."""
    if anchor.intent.domain is QuestionDomain.GENERAL:
        return f"How will {year} be for me?"
    return f"What about {anchor.intent.domain.value} in {year}?"


def _first_group(match: re.Match[str]) -> str:
    return next(value for value in match.groups() if value)


def _single_year(intent: QuestionIntent) -> int | None:
    scope = intent.time_range
    if (
        scope is not None
        and scope.range_kind is TimeRangeKind.CALENDAR_YEAR
        and scope.start_date.year == scope.end_date.year
    ):
        return scope.start_date.year
    return None


# NEXT-VOICE: the app's own whole questions, which the web offers to ask next: each is a new
# question even about the area just answered.
_OWN_QUESTION = re.compile(
    r"what does my chart say about [a-z]+\?|when is a career-related period indicated\?|"
    r"which dasha am i in now\?|how will next year be for me\?"
)
# NEXT-V192: words that ask about the answer already given; any other question that names an area,
# even the same one ("When will I get married?" after a Marriage answer), is a new question.
_ABOUT_THE_ANSWER = re.compile(
    r"\b(?:dashas?|antardasha|mahadasha|periods?|timing|window|limitations?|establish|certain|"
    r"conclude|placements?|planetary|why|explain|details?|claims?|said|mean|evidence|rules?|"
    r"interpretation)\b"
)


def _asks_about_the_answer(question: str) -> bool:
    return any(
        pattern.search(question) is not None
        for pattern in (_ABOUT_THE_ANSWER, _DASHA_PERIOD_HI, _EXPLAIN_HI, _LIMITS_HI, _PLACEMENT_HI)
    )


def _new_question(
    request: ConsultationRequest, anchor: "_Anchor | None", record: "_Record"
) -> bool:
    """NEXT-CONSOLIDATE-01 (open item 27): a typed question asked inside an open consultation
    that is a new question rather than a follow-up, so it gets a fresh answer:

    * it names a domain other than the earlier answer's ("When will I get married in 2027?"
      after a Children answer), or names any domain after an answer that covered several;
    * it names the earlier answer's own domain with a year other than the earlier answer's
      single year, and compares nothing ("How is my career in 2029?" after 2027).

    True follow-ups name no domain ("Which Dasha applies?", "What about 2028?", "Why?") and
    keep their follow-up handling, as do comparisons and plain claim labels (removed first, so
    a label's words never count as a domain).  A reply without a year to the which-area
    question of a bare comparison ("Wealth") is that clarification's answer, not a new
    question.  Language only; nothing is calculated here."""
    question = " ".join(request.question.lower().split())
    if record.pending_comparison and not _YEAR.search(question):
        return False
    text = _without_labels(question, anchor) if anchor is not None else question
    named = question_domains(text)
    if not named:
        # NEXT-V192: the running Dasha, or a year as a whole, is a question of its own.
        if anchor is None and names_dasha(text):
            return True
        return current_dasha_question(text) or period_question(text)
    if anchor is None or _OWN_QUESTION.fullmatch(question):
        return True
    if any(domain is not anchor.intent.domain for domain in named):
        return True
    years = {int(year) for year in _YEAR.findall(text)}
    if not years and hi.NEXT_YEAR.search(text) is None and "next year" not in text:
        return not _asks_about_the_answer(text)
    if not years or _COMPARISON_WORDS.search(text) or bare_year_comparison(text) is not None:
        return False
    return years != {_single_year(anchor.intent)}


# NEXT-LAUNCH-01: a follow-up that asks about what was said for one year and names no domain.
_YEAR_ONLY_WORDS = re.compile(
    r"\b(?:why|explain|how come|what did you (?:say|mean)|what do you mean|you said|said)\b"
)
# The question of each which-area choice (``_which_area_for_year``), lower-cased.
_YEAR_CHOICE = re.compile(
    r"what about (?:"
    + "|".join(domain.value for domain in DOMAIN_CONFIGS)
    + r") in (?:19|20)\d{2}\?"
)
YEAR_ONLY_WHICH_AREA = (
    "My {domain} answer did not cover {year}. Which area should I answer for {year}?"
)


def _year_only_followup(question: str, anchor: "_Anchor") -> int | None:
    """The one calendar year of a follow-up such as "Why did you say that about 2029?": it
    names no domain, compares nothing and asks about what was said (language only)."""
    text = _without_labels(question, anchor)
    years = {int(year) for year in _YEAR.findall(text)}
    if (
        len(years) != 1
        or question_domains(text)
        or _COMPARISON_WORDS.search(text)
        or bare_year_comparison(text) is not None
        or (_YEAR_ONLY_WORDS.search(text) is None and _YEAR_ONLY_HI.search(text) is None)
    ):
        return None
    return years.pop()


def _covers_year(anchor: "_Anchor", year: int, as_of: datetime) -> bool:
    """Whether the anchor answer covered ``year``: its asked time range, or, for a
    domain-template timing answer without one, the domain's window from ``as_of``."""
    scope = anchor.intent.time_range
    if scope is not None:
        return scope.start_date.year <= year <= scope.end_date.year
    config = domain_config(anchor.intent.domain)
    kinds = {section.kind for section in anchor.answer.consultation_sections}
    if config is None or config.texts is None or "timing_status" not in kinds:
        return False
    end = as_of + timedelta(days=365.25 * config.timing_horizon_years)
    return as_of.year <= year <= end.year


def _one_line_scope(question: str) -> bool:
    """A question answered with one fixed line in any flow: the children hard guards, an
    education out-of-scope question, a health or distress message, a transit question
    (language only)."""
    return (
        child_question_scope(question) is not None
        or education_question_scope(question) is not None
        or health_question_scope(question) is not None
        or transit_question(question) is not None
    )


def _stages(anchor: "_Anchor") -> DomainStages | None:
    """The anchor domain's reviewed stages (NEXT-CONSOLIDATE-01; only Career has them)."""
    config = domain_config(anchor.intent.domain)
    return config.stages if config is not None else None


def _approved(claims: tuple[CareerClaim, ...]) -> tuple[CareerClaim, ...]:
    return tuple(
        claim
        for claim in claims
        if claim.kind
        in {ClaimKind.APPROVED_INTERPRETATION, ClaimKind.APPROVED_TIMING_INTERPRETATION}
    )


@dataclass(frozen=True)
class _Anchor:
    intent: QuestionIntent
    answer: DetailedComposedAnswer


@dataclass(frozen=True)
class _Record:
    profile_fingerprint: str
    as_of: str
    anchor: _Anchor | None
    anchor_turn_id: str
    domains: tuple[QuestionDomain, ...]
    release: tuple[str, ...]
    expires_at: float
    # The two calendar years of the latest comparison turn, if the latest turn compared.
    comparison: tuple[int, ...] = ()
    # The two years of a bare comparison awaiting its domain (clarification turn).
    pending_comparison: tuple[int, ...] = ()


CONSULTATION_TTL_SECONDS = 1800


class ConsultationForgetRequest(BaseModel):
    """NEXT-LAUNCH-02: the consultation ids this browser was issued, to delete now."""

    model_config = ConfigDict(frozen=True, extra="forbid")

    consultation_ids: tuple[Annotated[str, Field(min_length=1, max_length=64)], ...] = Field(
        default=(), max_length=100
    )


class ConsultationForgetResponse(BaseModel):
    model_config = ConfigDict(frozen=True, extra="forbid")

    status: Literal["deleted"] = "deleted"


def fingerprint_key(configured: SecretStr | None) -> bytes:
    """NEXT-EXPLAIN-01: the server secret for the birth-details fingerprint
    (``CONSULTATION_FINGERPRINT_KEY``).  Never logged; an error names the variable only.

    Unset: a random per-process key.  The store is process-local and lost on restart, so a
    per-process key binds follow-ups exactly as well; a warning says the variable is unset."""
    value = configured.get_secret_value() if configured is not None else ""
    if not value:
        logger.warning("consultation_fingerprint_key_unset using=per_process_random_key")
        return secrets.token_bytes(FINGERPRINT_KEY_MIN_LENGTH)
    if len(value) < FINGERPRINT_KEY_MIN_LENGTH:
        raise ValueError(
            f"CONSULTATION_FINGERPRINT_KEY must be at least {FINGERPRINT_KEY_MIN_LENGTH} characters"
        )
    return value.encode()


class ConsultationStore:
    """Process-local bounded state; holds no birth input, chart, or question transcript.

    A record keeps a pseudonymised (keyed) fingerprint of the birth fields, HMAC-SHA256
    under a server secret (NEXT-EXPLAIN-01; was a plain SHA-256), to bind follow-ups to one
    profile; the as-of instant; the last answer and its routing (a combined question's part
    text is dropped, NEXT-LAUNCH-02).  Records expire after ``CONSULTATION_TTL_SECONDS`` and
    are lost on restart; :meth:`forget` deletes them at once."""

    def __init__(self, fingerprint_key: bytes | None = None) -> None:
        self._records: dict[str, _Record] = {}
        self._lock = Lock()
        self._fingerprint_key = fingerprint_key or secrets.token_bytes(FINGERPRINT_KEY_MIN_LENGTH)

    def __repr__(self) -> str:
        return f"ConsultationStore(records={len(self._records)})"

    def fingerprint(self, request: ConsultationRequest) -> str:
        """HMAC-SHA256 of the birth fields under the server key (display name and place
        name excluded, so a display-name edit keeps the binding)."""
        fields = request.birth_input.model_dump(exclude={"display_name", "place_name"}, mode="json")
        message = json.dumps(fields, sort_keys=True).encode()
        return hmac.new(self._fingerprint_key, message, hashlib.sha256).hexdigest()

    def _evict_expired(self, now: float) -> None:
        self._records = {
            key: value for key, value in self._records.items() if value.expires_at > now
        }

    def put(self, consultation_id: str, record: _Record) -> None:
        with self._lock:
            now = time.monotonic()
            self._evict_expired(now)
            if len(self._records) >= 500:
                oldest = min(self._records, key=lambda key: self._records[key].expires_at)
                del self._records[oldest]
            self._records[consultation_id] = record

    def replace(self, consultation_id: str, expected: _Record, record: _Record) -> None:
        with self._lock:
            self._evict_expired(time.monotonic())
            if self._records.get(consultation_id) is not expected:
                raise ConsultationError(
                    "Previous consultation is no longer available. Start a new consultation."
                )
            self._records[consultation_id] = record

    def forget(self, consultation_ids: Iterable[str]) -> int:
        """NEXT-LAUNCH-02 ("Delete my data"): drop these consultations now; returns how many
        were held.  Unknown or expired ids are ignored, so the call is idempotent."""
        with self._lock:
            removed = 0
            for consultation_id in set(consultation_ids):
                if self._records.pop(consultation_id, None) is not None:
                    removed += 1
            return removed

    def __contains__(self, consultation_id: object) -> bool:
        with self._lock:
            self._evict_expired(time.monotonic())
            return consultation_id in self._records

    def get(self, consultation_id: str) -> _Record:
        with self._lock:
            self._evict_expired(time.monotonic())
            record = self._records.get(consultation_id)
            if record is None:
                raise ConsultationError(
                    "Previous consultation is no longer available. Start a new consultation."
                )
            return record


def _anchor(result: AskJyotAIResult) -> _Anchor | None:
    """The stored anchor, without a combined question's part text (no question text is held;
    follow-ups never read it)."""
    anchor = _full_anchor(result)
    if anchor is None or anchor.intent.part is None:
        return anchor
    return _Anchor(anchor.intent.model_copy(update={"part": None}), anchor.answer)


def _full_anchor(result: AskJyotAIResult) -> _Anchor | None:
    if len(result.answers) != len(result.routing.intents):
        return None
    if len(result.answers) == 1:
        return _Anchor(result.routing.intents[0], result.answers[0])
    # NEXT-CONSOLIDATE-01: a combined question's follow-ups belong to its one answered part
    # (the guarded part's one line has nothing to follow up).
    answered = [
        _Anchor(intent, answer)
        for intent, answer in zip(result.routing.intents, result.answers, strict=True)
        if not intent.guarded_part
    ]
    if len(answered) == 1 and any(intent.guarded_part for intent in result.routing.intents):
        return answered[0]
    return None


def _active_release() -> tuple[str, ...]:
    timing = get_active_timing_release()
    return (
        ACTIVE_PRODUCTION_RELEASE.manifest.manifest_id,
        ACTIVE_PRODUCTION_RELEASE.manifest.manifest_version,
        ACTIVE_PRODUCTION_RELEASE.fact_contract.methodology_id,
        ACTIVE_PRODUCTION_RELEASE.fact_contract.contract_version,
        timing.release_id,
        timing.release_version,
    )


def _state(
    consultation_id: str, anchor: _Anchor | None, turn_id: str | None = None
) -> ConsultationTurn:
    timing = anchor.answer.timing if anchor else None
    answer = anchor.answer if anchor else None
    claims = answer.claim_ledger.claims if answer and answer.claim_ledger else ()
    release = get_active_timing_release()
    return ConsultationTurn(
        consultation_id=consultation_id,
        turn_id=turn_id or uuid4().hex,
        domain=anchor.intent.domain if anchor else None,
        intent=anchor.intent if anchor else None,
        claim_ids=tuple(claim.claim_id for claim in claims),
        evidence_item_ids=answer.referenced_evidence_item_ids if answer else (),
        timing_references=tuple(
            claim.timing_reference for claim in claims if claim.timing_reference
        ),
        manifest_id=answer.manifest_id
        if answer
        else ACTIVE_PRODUCTION_RELEASE.manifest.manifest_id,
        manifest_version=answer.manifest_version
        if answer
        else ACTIVE_PRODUCTION_RELEASE.manifest.manifest_version,
        methodology_version=(
            f"{ACTIVE_PRODUCTION_RELEASE.fact_contract.methodology_id}:"
            f"{ACTIVE_PRODUCTION_RELEASE.fact_contract.contract_version}"
        ),
        timing_release_id=timing.timing_release_id if timing else release.release_id,
        timing_release_version=timing.timing_release_version if timing else release.release_version,
        limitation=bool(
            answer and (answer.corpus_limitation or (timing and timing.status != "MATCH"))
        ),
    )


class ConsultationService:
    def __init__(self, ask: AskJyotAIService, store: ConsultationStore) -> None:
        self._ask = ask
        self._store = store

    def respond(self, request: ConsultationRequest) -> ConsultationResponse:
        if request.consultation_id is None:
            if (
                request.reference_turn_id
                or request.claim_ids
                or request.evidence_item_ids
                or request.timing_references
            ):
                raise ConsultationError("Evidence references require an active consultation.")
            # NEXT-CHILDREN-GUARD-01 / NEXT-EDUCATION-01 / NEXT-LAUNCH-01: answered with one
            # fixed line before any other flow.
            if _one_line_scope(request.question):
                return self._analyze(request, uuid4().hex)
            bare = bare_year_comparison(request.question)
            if bare is not None:
                return self._clarify_comparison_domain(request, uuid4().hex, bare, None, None)
            return self._analyze(request, uuid4().hex)
        record = self._store.get(request.consultation_id)
        if (
            not hmac.compare_digest(record.profile_fingerprint, self._store.fingerprint(request))
            or record.as_of != request.as_of.isoformat()
        ):
            raise ConsultationError(
                "Previous consultation is no longer available. Start a new consultation."
            )
        if record.release != _active_release():
            raise ConsultationError(
                "Previous consultation is no longer available. Start a new consultation."
            )
        # NEXT-CHILDREN-GUARD-01 / NEXT-EDUCATION-01 / NEXT-LAUNCH-01: a follow-up is a new
        # turn with the one-line reply (an exam result, marks, rank, admission, subject or
        # ability question; a health or distress message).
        if _one_line_scope(request.question):
            return self._analyze(request, request.consultation_id, record)
        has_references = bool(
            request.claim_ids or request.evidence_item_ids or request.timing_references
        )
        if (has_references or request.reference_turn_id is not None) and (
            request.reference_turn_id != record.anchor_turn_id
        ):
            raise ConsultationError("The supplied evidence reference is no longer current.")
        anchor = record.anchor
        if anchor is None:
            if request.claim_ids or request.evidence_item_ids or request.timing_references:
                raise ConsultationError("This consultation has no approved references to resolve.")
            bare = bare_year_comparison(request.question)
            if bare is not None:
                return self._clarify_comparison_domain(
                    request, request.consultation_id, bare, None, record
                )
            chosen = self._comparison_domain_choice(request, record)
            if chosen is not None:
                return self._analyze(chosen, request.consultation_id, record)
            if not has_references and _new_question(request, None, record):
                return self._analyze(request, request.consultation_id, record)
            if not record.domains or not _asks_about_the_answer(request.question.lower()):
                return self._friendly(request.consultation_id, None)
            areas = [domain.value for domain in record.domains]
            return self._friendly(
                request.consultation_id,
                None,
                friendly.WHICH_PART,
                areas,
            )
        state = _state(request.consultation_id, anchor)
        if (
            anchor.answer.manifest_id != ACTIVE_PRODUCTION_RELEASE.manifest.manifest_id
            or anchor.answer.manifest_version != ACTIVE_PRODUCTION_RELEASE.manifest.manifest_version
            or (
                anchor.answer.timing is not None
                and (
                    anchor.answer.timing.timing_release_id != get_active_timing_release().release_id
                    or anchor.answer.timing.timing_release_version
                    != get_active_timing_release().release_version
                )
            )
        ):
            raise ConsultationError(
                "The approved evidence release changed. Start a new consultation."
            )
        if (
            not set(request.claim_ids) <= set(state.claim_ids)
            or not set(request.evidence_item_ids) <= set(state.evidence_item_ids)
            or not set(request.timing_references) <= set(state.timing_references)
        ):
            raise ConsultationError(
                "The supplied claim or evidence reference is not in this consultation."
            )
        question = " ".join(request.question.lower().split())
        if record.pending_comparison and not has_references:
            chosen = self._comparison_domain_choice(request, record)
            if chosen is not None:
                return self._analyze(chosen, request.consultation_id, record)
        if record.comparison and not has_references:
            comparison_reply = self._comparison_followup(request, anchor, record, question)
            if comparison_reply is not None:
                return comparison_reply
        if (
            not has_references
            and (request.reference_turn_id is None or _whole_question(question))
            and _new_question(request, anchor, record)
        ):
            # NEXT-LAUNCH-01: a which-area choice ("What about marriage in 2029?") is sent with
            # the turn reference the web attaches to every button; it is still a new question.
            return self._analyze(request, request.consultation_id, record)
        years = tuple(
            dict.fromkeys(int(year) for year in re.findall(r"\b(?:19|20)\d{2}\b", question))
        )
        previous_year = (
            anchor.intent.time_range.start_date.year
            if anchor.intent.time_range
            and anchor.intent.time_range.range_kind is TimeRangeKind.CALENDAR_YEAR
            and anchor.intent.time_range.start_date.year == anchor.intent.time_range.end_date.year
            else None
        )
        relative_year = bool(
            re.search(r"\b(?:next year|following year|year after that)\b", question)
            or re.search(r"\bis it more favorable than this year\b", question)
            or hi.NEXT_YEAR.search(question)
        )
        if relative_year:
            # "The year after that" needs one earlier year; "next year" is the one after today's.
            follows = previous_year is None and re.search(r"following year|after that", question)
            if years or follows:
                return self._reply(
                    request.consultation_id,
                    anchor,
                    friendly.WHICH_YEAR.format(year=request.as_of.year + 1),
                    "clarification",
                )
            years = ((previous_year or request.as_of.year) + 1,)
        bare = bare_year_comparison(question)
        comparison = bare is not None or bool(_COMPARISON_WORDS.search(question))
        if comparison:
            if anchor.intent.domain not in COMPARISON_DOMAINS:
                if bare is not None and not has_references:
                    # No Career turn to bind the bare question to: ask which area.
                    return self._clarify_comparison_domain(
                        request, request.consultation_id, bare, anchor, record
                    )
                named = question_domains(question)
                if named and named[0] in COMPARISON_DOMAINS and not has_references:
                    # The question names Career itself: answer it as a new Career turn.
                    return self._analyze(request, request.consultation_id, record)
                # NEXT-V192: the area's own answer covers both years; with no two years to put
                # side by side, the question is read as one of its own.
                both = sorted({*years, *((previous_year,) if previous_year else ())})
                asked = (
                    f"Compare {both[0]} and {both[1]} for my {anchor.intent.domain.value}"
                    if len(both) == 2
                    else request.question
                )
                return self._analyze(
                    request.model_copy(update={"question": asked}), request.consultation_id, record
                )
            if len(years) == 1 and previous_year is not None:
                years = (previous_year, years[0])
            if not years and previous_year is None and "compare" not in question:
                return self._analyze(request, request.consultation_id, record)
            if len(set(years)) < 2:
                return self._reply(
                    request.consultation_id,
                    anchor,
                    "Which two years would you like to compare?",
                    "clarification",
                )
            return self._compare(request, anchor, record, (years[0], years[1]))
        if len(years) == 1 and (
            re.fullmatch(r"(?:and )?what about (?:in )?(?:19|20)\d{2}\??", question)
            or _WHAT_ABOUT_YEAR_HI.fullmatch(question)
            or (
                relative_year
                and (
                    re.fullmatch(
                        r"(?:(?:and |how )?what about|and|how about) (?:the )?"
                        r"(?:next year|following year|year after that)\??",
                        question,
                    )
                    or _WHAT_ABOUT_NEXT_HI.fullmatch(question)
                )
            )
        ):
            return self._analyze(
                request.model_copy(update={"question": _year_question(anchor, years[0])}),
                request.consultation_id,
                record,
            )
        year_only = _year_only_followup(question, anchor)
        if year_only is not None and year_only != previous_year:
            # NEXT-LAUNCH-01: "Why did you say that about 2029?" names no domain: answered for
            # the current domain and year (as "What about 2029?") when the earlier answer
            # covered that year, otherwise a which-area question.
            if _covers_year(anchor, year_only, request.as_of):
                return self._analyze(
                    request.model_copy(update={"question": _year_question(anchor, year_only)}),
                    request.consultation_id,
                    record,
                )
            return self._which_area_for_year(request.consultation_id, anchor, year_only)
        if years and (previous_year is None or any(year != previous_year for year in years)):
            if names_dasha(question) and not has_references:
                return self._analyze(request, request.consultation_id, record)
            named_year = next(year for year in years if year != previous_year)
            return self._which_area_for_year(request.consultation_id, anchor, named_year)
        anchor_stages = _stages(anchor)
        year_dasha = anchor_stages.year_dasha if anchor_stages is not None else None
        unlabelled = _without_labels(question, anchor)
        if (
            year_dasha is not None
            and (re.search(r"\b(?:dasha|antardasha)\b", unlabelled) or _DASHA_HI.search(unlabelled))
            and previous_year is not None
        ):
            return self._dasha_for_year(request, anchor, previous_year, year_dasha)
        return self._explain(request, anchor, record)

    def _which_area_for_year(
        self, consultation_id: str, anchor: _Anchor, year: int
    ) -> ConsultationResponse:
        """NEXT-LAUNCH-01: a year-only follow-up the earlier answer did not cover: which area
        (one choice per registered domain, each asked as that domain's question for the
        year)."""
        domain = anchor.intent.domain.value
        return self._reply(
            consultation_id,
            anchor,
            YEAR_ONLY_WHICH_AREA.format(domain=domain, year=year),
            "clarification",
        ).model_copy(
            update={
                "choices": tuple(
                    _choice(f"{option.value} in {year}", f"What about {option.value} in {year}?")
                    for option in DOMAIN_CONFIGS
                )
            }
        )

    def _dasha_for_year(
        self, request: ConsultationRequest, anchor: _Anchor, year: int, texts: YearDashaTexts
    ) -> ConsultationResponse:
        """Report calculated source periods and their calendar overlap separately."""
        zone = request.as_of.tzinfo
        assert zone is not None
        start = datetime.combine(date(year, 1, 1), datetime_time.min, tzinfo=zone).astimezone(UTC)
        end = datetime.combine(date(year + 1, 1, 1), datetime_time.min, tzinfo=zone).astimezone(UTC)
        try:
            timeline = self._ask.dasha_timeline(
                DeterministicAnalysisRequest(
                    birth_input=request.birth_input,
                    as_of=request.as_of,
                    question=request.question,
                ),
                end,
            )
        except (ValueError, RuntimeError):
            return self._reply(
                request.consultation_id or "",
                anchor,
                f"Calculated Dasha facts for {year} are unavailable for this profile.",
                "unsupported",
            )
        segments: list[str] = []
        planned: list[PlannedDashaSegment] = []
        for major in timeline.mahadashas:
            for minor in major.antardashas:
                overlap_start = max(start, major.start, minor.start)
                overlap_end = min(end, major.end, minor.end)
                if overlap_start >= overlap_end:
                    continue
                planned.append(
                    PlannedDashaSegment(
                        segment_id=dasha_segment_id(major.start, minor.start),
                        mahadasha_lord=major.lord.value,
                        antardasha_lord=minor.lord.value,
                        mahadasha_start=major.start,
                        mahadasha_end=major.end,
                        antardasha_start=minor.start,
                        antardasha_end=minor.end,
                        effective_start=overlap_start,
                        effective_end=overlap_end,
                        local_start=overlap_start.astimezone(zone),
                        local_end=overlap_end.astimezone(zone),
                    )
                )
                segments.append(
                    f"{major.lord.title()} Mahadasha, {minor.lord.title()} Antardasha: "
                    f"source MD {_day(major.start)} to {_day(major.end)} UTC; "
                    f"local source MD {_day(major.start.astimezone(zone))} to "
                    f"{_day(major.end.astimezone(zone))}; "
                    f"source AD {_day(minor.start)} to {_day(minor.end)} UTC; "
                    f"local source AD {_day(minor.start.astimezone(zone))} to "
                    f"{_day(minor.end.astimezone(zone))}; "
                    f"overlap with {year} {_day(overlap_start)} to "
                    f"{_day(overlap_end)} UTC (end exclusive); "
                    f"local overlap {_day(overlap_start.astimezone(zone))} to "
                    f"{_day(overlap_end.astimezone(zone))} (end exclusive)."
                )
        if not segments:
            return self._reply(
                request.consultation_id or "",
                anchor,
                f"Calculated Dasha facts for {year} are unavailable for this profile.",
                "unsupported",
            )
        timing = anchor.answer.timing
        ledger_claims = anchor.answer.claim_ledger.claims if anchor.answer.claim_ledger else ()
        timing_claims = tuple(
            claim
            for claim in ledger_claims
            if claim.kind is ClaimKind.APPROVED_TIMING_INTERPRETATION
        )
        if timing is None:
            interpretation = texts.not_evaluated
        elif timing.status == "MATCH":
            interpretation = texts.match_prefix + " ".join(
                f"{window.source.dasha_scope}: {window.reviewed_statement} "
                f"Source period {_day(window.source_start)} to "
                f"{_day(window.source_end)} UTC; requested intersection "
                f"{_day(window.effective_start)} to {_day(window.effective_end)} UTC "
                "(end exclusive)."
                for window in timing.windows
            )
        elif timing.status == "NO_MATCH":
            interpretation = texts.no_match.format(year=year)
        elif timing.status == "UNKNOWN":
            interpretation = texts.unknown
        else:
            interpretation = timing.message
        context = self._ask.dasha_context(
            DeterministicAnalysisRequest(
                birth_input=request.birth_input,
                as_of=request.as_of,
                question=request.question,
            ),
            tuple(planned),
        )
        reply = self._reply(
            request.consultation_id or "",
            anchor,
            f"For {year}, the calculated Vimshottari periods are: "
            + " ".join(segments)
            + " "
            + (context.text + " " if context is not None else "")
            + interpretation
            + texts.closing,
            claims=timing_claims,
        )
        if context is None:
            return reply
        return reply.model_copy(update={"consultation_sections": (context,)})

    def _clarify_comparison_domain(
        self,
        request: ConsultationRequest,
        consultation_id: str,
        years: tuple[int, int],
        anchor: _Anchor | None,
        previous: _Record | None,
    ) -> ConsultationResponse:
        """A bare year-vs-year question with no Career turn: ask which area, with buttons.

        The existing anchor (if any) is kept; the years wait in ``pending_comparison``.
        """
        a, b = years
        if previous is None:
            self._store.put(
                consultation_id,
                _Record(
                    self._store.fingerprint(request),
                    request.as_of.isoformat(),
                    None,
                    uuid4().hex,
                    (),
                    _active_release(),
                    time.monotonic() + CONSULTATION_TTL_SECONDS,
                    pending_comparison=years,
                ),
            )
        else:
            self._store.replace(
                consultation_id, previous, dataclass_replace(previous, pending_comparison=years)
            )
        state = _state(consultation_id, anchor)
        return ConsultationResponse(
            state=state.model_copy(update={"limitation": True}),
            reply=BARE_COMPARISON_CLARIFICATION.format(a=a, b=b),
            status="clarification",
            choices=tuple(
                _choice(
                    domain.value,
                    BARE_COMPARISON_CHOICE_QUESTION.format(a=a, b=b, domain=domain.value),
                )
                for domain in COMPARISON_DOMAINS
            ),
        )

    @staticmethod
    def _comparison_domain_choice(
        request: ConsultationRequest, record: _Record
    ) -> ConsultationRequest | None:
        """The answer to a pending bare comparison, as a request to analyze afresh.

        Only when the consultation holds pending years from a which-area clarification (with
        or without an anchor).  The reply must name a comparison domain ("Career", or the
        button's question).  A reply without years is completed with the pending years; one
        with years is used as asked.  A new analysed turn replaces the record, clearing them.
        """
        if len(record.pending_comparison) != 2:
            return None
        named = question_domains(request.question)
        if not named or named[0] not in COMPARISON_DOMAINS:
            return None
        if re.search(r"\b(?:19|20)\d{2}\b", request.question):
            return request
        a, b = record.pending_comparison
        return request.model_copy(
            update={
                "question": BARE_COMPARISON_CHOICE_QUESTION.format(a=a, b=b, domain=named[0].value)
            }
        )

    def _compare(
        self,
        request: ConsultationRequest,
        anchor: _Anchor,
        record: _Record,
        years: tuple[int, int],
    ) -> ConsultationResponse:
        """A factual side-by-side of two independently evaluated years, without ranking."""
        comparison = self._ask.compare_years(
            anchor.intent.domain,
            DeterministicAnalysisRequest(
                birth_input=request.birth_input, as_of=request.as_of, question=request.question
            ),
            years,
        )
        if comparison is None:
            return self._reply(
                request.consultation_id or "",
                anchor,
                f"Calculated Career facts for {min(years)} and {max(years)} are unavailable for "
                "this profile, so no side-by-side can be shown.",
                "unsupported",
            )
        self._store.replace(
            request.consultation_id or "",
            record,
            dataclass_replace(record, comparison=comparison.years),
        )
        return self._reply(
            request.consultation_id or "", anchor, comparison.text(), "unsupported"
        ).model_copy(update={"career_comparison": comparison})

    def _comparison_followup(
        self,
        request: ConsultationRequest,
        anchor: _Anchor,
        record: _Record,
        question: str,
    ) -> ConsultationResponse | None:
        """'Why?', 'Explain <year>' and 'What would allow a ranking?' after a comparison."""
        a, b = record.comparison[0], record.comparison[1]
        stages = _stages(anchor)
        domain = re.escape(anchor.intent.domain.value)
        explain = re.fullmatch(
            rf"(?:explain|show|tell me about|what about|how is my {domain} in) "
            rf"(?:my {domain} in |the year )?((?:19|20)\d{{2}})\??",
            question,
        ) or _EXPLAIN_YEAR_HI.fullmatch(question)
        if (
            explain is not None
            and int(_first_group(explain)) in record.comparison
            and stages is not None
            and stages.year_question is not None
        ):
            year = int(_first_group(explain))
            return self._analyze(
                request.model_copy(update={"question": stages.year_question.format(year=year)}),
                request.consultation_id or "",
                record,
            )
        explain_choices = (
            _choice(f"Explain {a}", f"Explain {a}"),
            _choice(f"Explain {b}", f"Explain {b}"),
        )
        if re.search(
            r"\b(?:allow|permit|enable|make possible|needed|take)\b.*\brank", question
        ) or _RANKING_HI.search(question):
            return self._reply(
                request.consultation_id or "",
                anchor,
                COMPARISON_RANKING_PRECONDITIONS_REPLY,
                "unsupported",
            ).model_copy(update={"choices": explain_choices})
        if re.fullmatch(r"why\b[^0-9]*", question) or _WHY_ONLY_HI.fullmatch(question):
            return self._reply(
                request.consultation_id or "",
                anchor,
                COMPARISON_WHY_REPLY.format(a=a, b=b),
                "unsupported",
            ).model_copy(
                update={
                    "choices": (
                        *explain_choices,
                        _choice("What would allow a ranking?", "What would allow a ranking?"),
                    )
                }
            )
        return None

    def _analyze(
        self,
        request: ConsultationRequest,
        consultation_id: str,
        previous: _Record | None = None,
    ) -> ConsultationResponse:
        routing = QuestionIntentRouter().route(
            QuestionRequest(question=request.question, reference_instant=request.as_of)
        )
        if routing.status is not RoutingStatus.ROUTABLE:
            # NEXT-V192: no question is answered with the router's own status.
            if previous is None:
                self._store.put(
                    consultation_id,
                    _Record(
                        self._store.fingerprint(request),
                        request.as_of.isoformat(),
                        None,
                        uuid4().hex,
                        (),
                        _active_release(),
                        time.monotonic() + CONSULTATION_TTL_SECONDS,
                    ),
                )
            return self._friendly(consultation_id, previous.anchor if previous else None)
        result = self._ask.answer(
            DeterministicAnalysisRequest.model_validate(
                request.model_dump(
                    include={"birth_input", "as_of", "question", "include_provisional"}
                )
            )
        )
        anchor = _anchor(result)
        anchor_turn_id = uuid4().hex
        comparison = anchor.answer.career_comparison if anchor else None
        record = _Record(
            self._store.fingerprint(request),
            request.as_of.isoformat(),
            anchor,
            anchor_turn_id,
            tuple(intent.domain for intent in result.routing.intents),
            _active_release(),
            time.monotonic() + CONSULTATION_TTL_SECONDS,
            comparison.years if comparison else (),
        )
        if anchor and len(anchor.answer.model_dump_json()) > 131_072:
            raise ConsultationError(
                "Consultation state exceeds the available limit. Start a new consultation."
            )
        if previous is None:
            self._store.put(consultation_id, record)
        else:
            self._store.replace(consultation_id, previous, record)
        return ConsultationResponse(
            state=_state(consultation_id, anchor, anchor_turn_id), analysis=result
        )

    @staticmethod
    def _friendly(
        consultation_id: str,
        anchor: _Anchor | None,
        reply: str = friendly.UNRECOGNISED,
        areas: Iterable[str] = friendly.AREAS,
    ) -> ConsultationResponse:
        """NEXT-V192: a plain line and whole questions to tap; the earlier answer is kept."""
        asks = [friendly.ABOUT.format(area=area) for area in areas]
        return ConsultationResponse(
            state=_state(consultation_id, anchor).model_copy(update={"limitation": True}),
            reply=reply,
            status="clarification",
            choices=tuple(_choice(ask, ask) for ask in asks),
        )

    def _dasha_now(
        self, request: ConsultationRequest, anchor: _Anchor, record: _Record
    ) -> ConsultationResponse:
        """The periods running now, where the earlier answer has none of its own to show."""
        return self._analyze(
            request.model_copy(update={"question": "Which Dasha am I in now?"}),
            request.consultation_id or "",
            record,
        )

    def _reply(
        self,
        consultation_id: str,
        anchor: _Anchor,
        reply: str,
        status: Literal["answered", "clarification", "unsupported"] = "answered",
        claims: tuple[CareerClaim, ...] = (),
    ) -> ConsultationResponse:
        state = _state(consultation_id, anchor)
        return ConsultationResponse(
            state=state.model_copy(update={"limitation": status != "answered" or state.limitation}),
            reply=reply,
            status=status,
            source_references=tuple(
                dict.fromkeys(
                    claim.source_reference
                    for claim in claims
                    if claim.kind
                    in {
                        ClaimKind.APPROVED_INTERPRETATION,
                        ClaimKind.APPROVED_TIMING_INTERPRETATION,
                    }
                )
            ),
            resolved_claim_ids=tuple(claim.claim_id for claim in claims),
            resolved_evidence_item_ids=tuple(
                dict.fromkeys(
                    evidence_id for claim in claims for evidence_id in claim.evidence_item_ids
                )
            ),
            resolved_timing_references=tuple(
                claim.timing_reference for claim in claims if claim.timing_reference
            ),
        )

    def _explain_synthesis(
        self,
        request: ConsultationRequest,
        anchor: _Anchor,
        synthesis: CareerSynthesis,
        claims: tuple[CareerClaim, ...],
    ) -> ConsultationResponse:
        """Explain the bound year answer's synthesis first, then offer plain-language choices."""
        section = why_section(synthesis)
        linked = set(synthesis.co_referenced_claim_ids) or set(synthesis.reviewed_claim_ids)
        chosen = tuple(claim for claim in claims if claim.claim_id in linked)
        labels = claim_labels(_approved(claims))
        names = [labels[claim.claim_id] for claim in chosen if claim.claim_id in labels]
        offer = (
            f"To go deeper, choose {_join_or(names)} for its rule, source and calculated "
            "facts, or ask about a named Dasha period."
            if names
            else "To go deeper, ask about a named Dasha period for its calculated facts."
        )
        return self._reply(
            request.consultation_id or "",
            anchor,
            f"For {synthesis.year}: {section.text} {offer}",
            claims=chosen,
        ).model_copy(
            update={
                "consultation_sections": (section,),
                "choices": tuple(
                    _choice(
                        labels[claim.claim_id], f"Explain {labels[claim.claim_id]}", claim.claim_id
                    )
                    for claim in chosen
                    if claim.claim_id in labels
                ),
            }
        )

    def _domain_dasha_reply(
        self, request: ConsultationRequest, anchor: _Anchor, texts: DomainTexts
    ) -> ConsultationResponse:
        """NEXT-CHILDREN-01 (open item 19): "Which Dasha applies?" after a domain-template
        answer (Marriage, Wealth, Property, Children) points to the calculated periods that
        answer already lists; they are calculated facts, and no reviewed timing rule reads
        them.  Nothing is recalculated and nothing new is interpreted."""
        sections = {section.kind: section for section in anchor.answer.consultation_sections}
        periods = sections.get("periods")
        if periods is not None:
            status = ConsultationSection(kind="timing_status", text=texts.timing_status_periods)
            reply = (
                "The Dasha periods for this answer are the calculated periods it already lists: "
                f"{periods.text} {status.text}"
            )
            shown: tuple[ConsultationSection, ...] = (periods, status)
        elif "timing_status" in sections:
            direct = sections["direct"].text if "direct" in sections else ""
            body = direct.removeprefix(texts.no_timing_rule).strip()
            running = sections.get("dasha")
            parts = [body] if body else []
            if running is not None:
                parts.append(f"The periods running in that window are listed: {running.text}")
            parts.append(texts.timing_status)
            reply = " ".join(parts)
            shown = (running,) if running is not None else ()
        else:
            domain = anchor.intent.domain.value
            reply = (
                "This answer lists no Dasha periods because the question gave no time range. "
                f"{texts.timing_status} Ask a timing question about {domain}, such as "
                f'"When …?", to see the calculated Mahadasha and Antardasha periods of the '
                f"{domain} factors."
            )
            shown = ()
        return self._reply(request.consultation_id or "", anchor, reply).model_copy(
            update={"consultation_sections": shown}
        )

    def _explain(
        self, request: ConsultationRequest, anchor: _Anchor, record: _Record
    ) -> ConsultationResponse:
        question = request.question.lower()
        answer = anchor.answer
        ledger = answer.claim_ledger
        claims = ledger.claims if ledger else ()
        config = domain_config(anchor.intent.domain)
        if (
            config is not None
            and config.texts is not None
            and (
                re.search(
                    r"\b(dasha|dashas|antardasha|mahadasha|period|periods|timing)\b", question
                )
                or _DASHA_PERIOD_HI.search(question)
            )
        ):
            return self._domain_dasha_reply(request, anchor, config.texts)
        if not claims:
            if re.search(r"\b(dasha|antardasha|period|timing)\b", question) or (
                _DASHA_PERIOD_HI.search(question)
            ):
                return self._dasha_now(request, anchor, record)
            if _asks_about_the_answer(question):
                return self._friendly(request.consultation_id or "", anchor, friendly.BEHIND)
            return self._analyze(request, request.consultation_id or "", record)
        timing = answer.timing
        unlabelled = _without_labels(question, anchor)
        if re.search(r"\b(dasha|antardasha|period)\b", unlabelled) or _DASHA_NARROW_HI.search(
            unlabelled
        ):
            chosen = tuple(
                claim for claim in claims if claim.kind is ClaimKind.APPROVED_TIMING_INTERPRETATION
            )
            if request.timing_references:
                chosen = tuple(
                    claim for claim in chosen if claim.timing_reference in request.timing_references
                )
            if timing is not None and timing.scope == "precision_unsupported":
                return self._reply(
                    request.consultation_id or "", anchor, friendly.NO_MONTH, "unsupported"
                )
            if timing is None or not chosen:
                return self._dasha_now(request, anchor, record)
            if len(chosen) != 1:
                return self._reply(
                    request.consultation_id or "",
                    anchor,
                    "Which of the periods in the answer do you mean?",
                    "clarification",
                )
            claim = chosen[0]
            window = next(
                (
                    item
                    for item in timing.windows
                    if f"[{item.effective_start.isoformat()},{item.effective_end.isoformat()})"
                    == claim.timing_reference
                ),
                None,
            )
            if window is None:
                raise ConsultationError(
                    "The timing reference no longer matches its approved window."
                )
            if window.mahadasha_lord is None:
                return self._dasha_now(request, anchor, record)
            dasha_label = f"{window.mahadasha_lord.title()} Mahadasha"
            if window.antardasha_lord:
                dasha_label += f", {window.antardasha_lord.title()} Antardasha"
            return self._reply(
                request.consultation_id or "",
                anchor,
                (
                    f"Calculated period: {window.source.dasha_scope} ({dasha_label}), "
                    f"{_day(window.source_start)} to {_day(window.source_end)} "
                    "(end exclusive). The requested-date intersection is "
                    f"{_day(window.effective_start)} to {_day(window.effective_end)} "
                    f"(end exclusive). Approved interpretation: {window.reviewed_statement} "
                    f"Condition: {window.why_this_period_applies} "
                    f"Precision: {_precision(window.precision)}. "
                    "This does not establish an event or exact date."
                ),
                claims=(claim,),
            )
        if re.search(
            r"\b(?:limitations?|can't you conclude|cannot you conclude|"
            r"does (?:this|that) not establish|how certain|unsupported)\b",
            question,
        ) or _LIMITS_HI.search(question):
            approved = tuple(
                claim
                for claim in claims
                if claim.kind
                in {ClaimKind.APPROVED_INTERPRETATION, ClaimKind.APPROVED_TIMING_INTERPRETATION}
            )
            selected = tuple(claim for claim in approved if claim.claim_id in request.claim_ids)
            if request.claim_ids and not selected:
                return self._friendly(request.consultation_id or "", anchor, friendly.BEHIND)
            if len(approved) > 1 and len(selected) != 1:
                labels = claim_labels(approved)
                options = [labels[claim.claim_id] for claim in approved[:4]]
                return self._reply(
                    request.consultation_id or "",
                    anchor,
                    f"Whose limitations do you mean: {_join_or(options)}?",
                    "clarification",
                ).model_copy(
                    update={
                        "choices": tuple(
                            _choice(
                                labels[claim.claim_id],
                                f"What are the limitations of {labels[claim.claim_id]}?",
                                claim.claim_id,
                            )
                            for claim in approved[:4]
                        )
                    }
                )
            selected = (
                selected
                or approved
                or tuple(
                    claim
                    for claim in claims
                    if claim.kind
                    in {ClaimKind.INSUFFICIENT_EVIDENCE, ClaimKind.UNSUPPORTED_REQUEST}
                )
            )
            limits = (
                list(answer.limitations)
                if not any(
                    claim.kind is ClaimKind.APPROVED_TIMING_INTERPRETATION for claim in selected
                )
                else []
            )
            if timing:
                limits.extend(
                    item
                    for claim in selected
                    if claim.kind is ClaimKind.APPROVED_TIMING_INTERPRETATION
                    for window in timing.windows
                    if claim.timing_reference
                    == f"[{window.effective_start.isoformat()},{window.effective_end.isoformat()})"
                    for item in window.limitations
                )
            limits.extend(
                claim.missing_evidence[0]
                for claim in claims
                if claim.kind is ClaimKind.UNSUPPORTED_REQUEST and claim.missing_evidence
            )
            return self._reply(
                request.consultation_id or "",
                anchor,
                "This interpretation does not establish: " + "; ".join(dict.fromkeys(limits))
                if limits
                else "The available evidence does not establish an exact outcome or event date.",
                claims=selected,
            )
        # An explicitly selected claim (a plain-language choice) is explained as that claim,
        # even when its label mentions a placement.
        if (
            re.search(r"\b(placement|planetary)\b", question) or _PLACEMENT_HI.search(question)
        ) and not request.claim_ids:
            chosen = tuple(claim for claim in claims if claim.kind is ClaimKind.CALCULATED_FACT)
            interpreted = tuple(
                claim for claim in claims if claim.kind is ClaimKind.APPROVED_INTERPRETATION
            )
            if len(chosen) != 1 or len(interpreted) != 1:
                return self._friendly(request.consultation_id or "", anchor, friendly.BEHIND)
            fact, interpretation = chosen[0], interpreted[0]
            if not set(fact.evidence_item_ids) & set(interpretation.evidence_item_ids):
                raise ConsultationError("The placement claim is not linked to that interpretation.")
            return self._reply(
                request.consultation_id or "",
                anchor,
                (
                    f"Calculated placement: {fact.permitted_wording} "
                    f"Approved rule: {claim_labels((interpretation,))[interpretation.claim_id]}. "
                    f"The reviewed source permits: {interpretation.permitted_wording} "
                    "The placement matched that rule's required chart fact. "
                    "It does not establish a profession, promotion, or event date."
                ),
                claims=(fact, interpretation),
            )
        if re.search(r"\b(why|explain|detail|more)\b", question) or _EXPLAIN_HI.search(question):
            plain = claim_labels(_approved(claims))
            mentioned_ids = tuple(
                claim.claim_id
                for claim in claims
                if re.search(rf"(?<![\w.-]){re.escape(claim.claim_id)}(?![\w.-])", question)
                or (
                    claim.claim_id in plain
                    and (topic := _label_topic(plain[claim.claim_id])) is not None
                    and topic in question
                )
            )
            explicit_ids = request.claim_ids or mentioned_ids
            plan = answer.career_answer_plan
            synthesis = plan.synthesis if plan is not None else None
            # A bound year answer with reviewed claims is explained from its synthesis.
            # Narrower existing paths keep priority: explicit claim/evidence/timing
            # references, a named year (resolves the timing claim), timing/natal keywords,
            # and a request about one "claim".  A turn without reviewed claims keeps its
            # direct status reply.
            if (
                synthesis is not None
                and plan is not None
                and synthesis.reviewed_claim_ids
                and not explicit_ids
                and not re.search(r"\b(?:19|20)\d{2}\b", question)
                and not request.evidence_item_ids
                and not request.timing_references
                and not re.search(
                    r"\b(?:timing|window|natal|interpretation|rule matched|claim)\b", question
                )
            ):
                return self._explain_synthesis(request, anchor, synthesis, claims)
            approved = tuple(
                claim
                for claim in claims
                if claim.kind
                in {ClaimKind.APPROVED_INTERPRETATION, ClaimKind.APPROVED_TIMING_INTERPRETATION}
            )
            timing_status = next(
                (claim for claim in claims if claim.claim_id == "career-timing-status"), None
            )
            if timing_status and timing and timing.status in {"NO_MATCH", "UNKNOWN"}:
                natal = tuple(
                    claim for claim in approved if claim.kind is ClaimKind.APPROVED_INTERPRETATION
                )
                wants_timing = timing_status.claim_id in explicit_ids or bool(
                    re.search(r"\b(?:timing|window|rule matched)\b", question)
                )
                wants_natal = bool(
                    re.search(r"\b(?:natal|fifth.house|eleventh.house|interpretation)\b", question)
                )
                if (wants_timing or not natal) and not wants_natal:
                    period = (
                        str(anchor.intent.time_range.start_date.year)
                        if anchor.intent.time_range
                        else "the requested period"
                    )
                    return self._reply(
                        request.consultation_id or "",
                        anchor,
                        (
                            friendly.NO_CAREER_TIMING
                            if timing.status == "NO_MATCH"
                            else friendly.CAREER_TIMING_UNCHECKED
                        ).format(period=period),
                        "unsupported",
                        (timing_status,),
                    )
                if natal and not explicit_ids and not wants_natal:
                    period = (
                        str(anchor.intent.time_range.start_date.year)
                        if anchor.intent.time_range
                        else "the requested period"
                    )
                    timing_question = (
                        f"Why no reviewed Career timing rule matched {period}"
                        if timing.status == "NO_MATCH"
                        else "Why Career timing could not be evaluated"
                    )
                    natal_names = claim_labels(natal)
                    # The prompt names each option with exactly its button label.
                    return self._reply(
                        request.consultation_id or "",
                        anchor,
                        "Would you like me to explain "
                        + _join_or([natal_names[claim.claim_id] for claim in natal])
                        + f", or {timing_question[0].lower()}{timing_question[1:]}?",
                        "clarification",
                    ).model_copy(
                        update={
                            "choices": (
                                *(
                                    _choice(
                                        natal_names[claim.claim_id],
                                        f"Explain {natal_names[claim.claim_id]}",
                                        claim.claim_id,
                                    )
                                    for claim in natal
                                ),
                                _choice(
                                    timing_question,
                                    f"{timing_question}?",
                                    timing_status.claim_id,
                                ),
                            )
                        }
                    )
            if explicit_ids:
                chosen = tuple(claim for claim in claims if claim.claim_id in explicit_ids)
            elif anchor.intent.requires_timing and re.search(r"\b(?:19|20)\d{2}\b", question):
                chosen = tuple(
                    claim
                    for claim in approved
                    if claim.kind is ClaimKind.APPROVED_TIMING_INTERPRETATION
                )
            else:
                chosen = approved
            if len(chosen) != 1:
                labels = claim_labels(chosen[:4])
                options = [labels[claim.claim_id] for claim in chosen[:4]]
                if not options:
                    return self._friendly(request.consultation_id or "", anchor, friendly.BEHIND)
                return self._reply(
                    request.consultation_id or "",
                    anchor,
                    f"Which reviewed indication do you mean: {_join_or(options)}?",
                    "clarification",
                ).model_copy(
                    update={
                        "choices": tuple(
                            _choice(
                                labels[claim.claim_id],
                                f"Explain {labels[claim.claim_id]}",
                                claim.claim_id,
                            )
                            for claim in chosen[:4]
                        )
                    }
                )
            claim = chosen[0]
            if claim.kind is ClaimKind.CALCULATED_FACT:
                return self._reply(
                    request.consultation_id or "",
                    anchor,
                    f"Calculated placement: {claim.permitted_wording} "
                    "This fact alone does not establish an outcome or event date.",
                    claims=(claim,),
                )
            if claim.kind in {ClaimKind.UNSUPPORTED_REQUEST, ClaimKind.INSUFFICIENT_EVIDENCE}:
                return self._reply(
                    request.consultation_id or "",
                    anchor,
                    claim.permitted_wording
                    + (
                        " Missing: " + ", ".join(claim.missing_evidence)
                        if claim.missing_evidence
                        else ""
                    ),
                    "unsupported",
                    (claim,),
                )
            if claim.kind is ClaimKind.APPROVED_TIMING_INTERPRETATION and timing:
                matched_window = next(
                    (
                        item
                        for item in timing.windows
                        if f"[{item.effective_start.isoformat()},{item.effective_end.isoformat()})"
                        == claim.timing_reference
                    ),
                    None,
                )
                if matched_window is None:
                    raise ConsultationError(
                        "The timing reference no longer matches its approved window."
                    )
                reply = (
                    f"{claim.permitted_wording} The condition matched because "
                    f"{matched_window.why_this_period_applies} The authorized intersection is "
                    f"{_day(matched_window.effective_start)} to "
                    f"{_day(matched_window.effective_end)} (end exclusive); "
                    f"the complete source period is {_day(matched_window.source_start)} "
                    f"to {_day(matched_window.source_end)} (end exclusive). "
                    f"Precision: {_precision(matched_window.precision)}. "
                    "This does not establish an event date or promotion."
                )
            else:
                matched_fact = next(
                    (
                        item
                        for item in claims
                        if item.kind is ClaimKind.CALCULATED_FACT
                        and set(item.evidence_item_ids) & set(claim.evidence_item_ids)
                    ),
                    None,
                )
                placement = (
                    f"Calculated placement: {matched_fact.permitted_wording} "
                    if matched_fact
                    else ""
                )
                if not placement:
                    display_placement = next(
                        (
                            item.placement_explanation
                            for evidence_id, item in zip(
                                answer.referenced_evidence_item_ids, answer.evidence, strict=True
                            )
                            if evidence_id in claim.evidence_item_ids
                        ),
                        None,
                    )
                    if display_placement:
                        placement = f"Calculated placement: {display_placement} "
                reply = (
                    f"{placement}Approved rule: {claim_labels((claim,))[claim.claim_id]}. "
                    f"The reviewed source permits: {claim.permitted_wording} "
                    "This matched the rule's required chart fact. "
                    "It does not establish a profession, promotion, or event date."
                )
            return self._reply(request.consultation_id or "", anchor, reply, claims=(claim,))
        return self._analyze(request, request.consultation_id or "", record)


def _day(value: datetime) -> str:
    """NEXT-PLAINWORDS-02: a period bound in a follow-up reply as a date ("1 Jan 2027"), in
    the value's own zone (a UTC bound gives its UTC date, a local one its local date); the
    reply never prints an ISO timestamp.  The calculated bounds themselves are unchanged."""
    return f"{value.day} {value.strftime('%b %Y')}"


def _precision(precision: str) -> str:
    """NEXT-PLAINWORDS-01: a timing window's precision in words, as the answer's timing
    section already says it ("broad period" / "sub-period"); never the raw code."""
    return "broad period" if precision == "BROAD_PERIOD" else "sub-period"
