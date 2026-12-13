"""NEXT-ASTRO-VIEW-01: the "Astrologer's view".

Under the deterministic "In plain words" panel, a language model (the **writer**) explains the
consultation in the voice of a patient senior astrologer talking a newcomer through it: what was
looked at and why (house, lord, kāraka), what the approved texts say about it, how the periods
relate to it, and why there is no date or ranking.  It replaces the retired live explainer
(NEXT-EXPLAIN-01 to NEXT-EXPLAIN-PREVIEW-02).

The LLM is not the calculator.  The writer reads :class:`AstroViewInput`, built by code from the
finished answer: the panel the reader sees, the parts of the answer the panel does not explain
(the D9 factors of a Marriage answer), the sections of the answer the view must cover, the rules
the answer shows with their owner-approved plain words, the owner-approved glossary, and
references (``{fact:lord10_place}``,
``{period:running_md}``, ``{name:house10}``, ``{rule:r1}``).  Never the question, birth details,
held text or review-pack content.

**No chart value reaches a model** (owner decision, 2026-12-05): the panel comes in its reference
form, every chart value (the Lagna sign, house signs and lords, placements, the nakshatra, every
Dasha period and date) replaced by its reference id with a fixed role that holds no value
(:meth:`AstroViewInput.payload`); only names that hold no chart value ("the 10th house", "Venus")
and the app's own method for the area show their text.  The writer writes free prose, but every
planet, sign, nakshatra, house, lord number, date and number comes from a reference the app
renders after the checks ("facts by reference"); only a passage of eight or more words copied
exactly from an owner-approved text (a paraphrase, a rule statement, a glossary entry, the panel's
timing note) keeps its own words.  The judge reads the same reference form and the draft as the
writer wrote it.  An accepted draft is cached in that form (no chart value) by the hash of what
the models read, and rendered with each answer's own values.

The answer never waits for the view (owner decision, 2026-12-05): :meth:`AstroViewWriter.start`
returns a single-use ticket at once and the work runs in the background; the web fetches the
view with the ticket (``POST /api/v1/astro-view``) after the answer is shown.

Before the view is shown:

1. :func:`check_view` (deterministic): the shape (three to six paragraphs; the writer is asked
   for exactly four), every reference known, no literal fact outside a reference, and every
   existing wording guard (children, ranking, evaluative, certainty, banned terms, each domain
   guard), no meaning word or source or timing phrase the input lacks, no held text, and every
   section of the answer the view receives referenced at least once;
2. the **judge** (a second model call) compares each sentence with the input and rejects any
   claim, meaning, prediction, comparison or ranking the input does not support, and any view
   that skips a section.

Any failure drops the whole view (the panel still shows); the reason code is counted and logged,
never the text.  :class:`AstroViewWriter` never raises.

NEXT-COMMENTARY-01 and -02 (input, prompts and checks v7): once the expert reviewer has unlocked at
least one commentary of the astrologer's commentary library (``knowledge.commentary``: his
approval of it, or his general approval of the set), the input carries the unlocked commentaries
whose situation holds for the chart (at most two, timing rule first, then natal rule, running
period, synthesis point) as sentence references (``{comm:c1}``) the writer weaves into its
paragraphs, each shown verbatim with its label ("Reviewed commentary", or "Approved by Pandit
Shastri (general approval); itemised review after launch"); rule leads are free (the lead must
name what it introduces, and a commentary standing in for its rule's plain words still names the
rule) and the judge is given the provisional lead and the glossary's phrases word for word; the
whole view is at most 400 words, the commentaries included.  While no commentary is unlocked the
view runs exactly as v5.

NEXT-PANEL-FIX-2 (input, prompts and checks v8; the owner's decision of 2026-12-12; tested with
the stand-in writer only, no gate run): v7, with each reading under the reviewer's general approval
(a provisional item his general approval covers) described with its label, which the app renders
word for word ("Approved by Pandit Shastri (general approval); itemised review after launch") from
a reference the writer puts in the reading's lead (``{name:general_approval_label}``; the models
never read the label itself), never as "not yet checked by the expert reviewer", which stays the
description of a draft item (shown only with the toggle).  v8 is used whenever a commentary is
unlocked or the answer shows a reading under general approval; otherwise the view runs as v5.
"""

import asyncio
import hashlib
import json
import logging
import re
import secrets
import time
from collections import OrderedDict
from collections.abc import Callable, Mapping, Sequence
from concurrent.futures import Future, ThreadPoolExecutor
from dataclasses import dataclass, field
from threading import Lock
from typing import Final, Literal

from pydantic import BaseModel, ConfigDict, Field, ValidationError, model_validator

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
    ASTRO_VIEW_V6_PARAGRAPH_MAX_CHARS,
    GENERAL_APPROVAL_LABEL,
    AstrologersView,
    AstroViewParagraph,
    AstroViewSegment,
    CommentaryLabel,
    CompositionProviderRequest,
    CompositionProviderResponse,
    LanguageModelTransport,
    ShownCommentary,
)
from astrologer.composition.no_repeat import say_once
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
# v2 (owner decision, 2026-12-05): the reference form; no chart value reaches a model.
# v3 (owner's style feedback, 2026-12-05): rules only through their owner-approved plain words,
# the periods as two sentences written by code (the area's first, each period's dates once), the
# senior astrologer's voice, 150 to 300 words.
# v4 (owner, 2026-12-05, after the v3 gate): exactly four paragraphs with every reference inside
# its paragraph (never alone); "context, not proof" in place of "not a promise"; coverage: the
# input lists the answer's sections (the D1 chart factors, the D9 factors when the answer has
# them, the rules, the provisional items, the periods), each must be referenced at least once
# (a deterministic check) and the judge rejects a view that skips one.
# v5 (owner, 2026-12-05, after the v4 gate): the closing restates the panel's timing note (and a
# rule's own limit words, copied, only where that rule states them), never a claim of the
# writer's own ("context, not proof"); each rule's lead is fixed (RULE_LEADS); the D9's houses and
# lords and the D1 7th lord have their own names ({name:d9_lord7}, {name:d1_lord7}); the patterns
# of accepted samples 1, 5, 6 and 8 of the v4 gate are deterministic checks (rule_lead,
# causal_link, own_limit_claim, ambiguous_d9_name).
INPUT_VERSION: Final = "astro-view-input-v5"
WRITER_PROMPT_VERSION: Final = "astro-view-writer-v5"
JUDGE_PROMPT_VERSION: Final = "astro-view-judge-v5"
CHECKS_VERSION: Final = "astro-view-checks-v5"
# v6 (NEXT-COMMENTARY-01; built, never run against a model and never shown): reviewed
# commentaries as {comm:...} references (at most three), free rule leads (the lead names the
# rule's kind: ``rule_not_introduced``), commentaries in their place (``commentary_misplaced``), the
# judge given the provisional lead and the glossary's phrases word for word, a rule without a
# reference "shown above" only, and 300 words plus the commentaries' own words.
# v7 (NEXT-COMMENTARY-02, the owner's decisions of 2026-12-06; used only once the reviewer has
# unlocked a commentary): v6 with at most two commentaries (timing rule, natal rule, running
# period, synthesis point, in that order), a 400-word limit for the whole view, the commentaries
# included (``MAX_VIEW_WORDS_WITH_COMMENTARIES``), and a commentary that stands in for its rule's
# plain words still naming the rule as a rule ("rule", "timing rule", "provisional");
# the instructions no longer say the reviewer approved each commentary (his general approval
# covers the set).
INPUT_VERSION_V7: Final = "astro-view-input-v7"
WRITER_PROMPT_VERSION_V7: Final = "astro-view-writer-v7"
JUDGE_PROMPT_VERSION_V7: Final = "astro-view-judge-v7"
CHECKS_VERSION_V7: Final = "astro-view-checks-v7"
# v8 (NEXT-PANEL-FIX-2, the owner's decision of 2026-12-12; never run against a model yet): v7, with
# each reading under the reviewer's general approval marked in the input
# (``ViewRule.general_approval``; its own section, ``general_approval``) and described with its
# label, which the app renders from the reference :data:`GENERAL_APPROVAL_LABEL_REF` in its lead
# (``GENERAL_APPROVAL_LEAD``), never as "not yet checked by the expert reviewer"; the checks
# require the reference in its lead (``general_approval_not_labelled``) and reject "not yet
# checked" said of it (``general_approval_mislabelled``).  Used whenever a commentary is unlocked or
# the answer shows a reading under general approval.
INPUT_VERSION_V8: Final = "astro-view-input-v8"
WRITER_PROMPT_VERSION_V8: Final = "astro-view-writer-v8"
JUDGE_PROMPT_VERSION_V8: Final = "astro-view-judge-v8"
CHECKS_VERSION_V8: Final = "astro-view-checks-v8"
InputVersion = Literal["astro-view-input-v5", "astro-view-input-v7", "astro-view-input-v8"]
# The writer prompt, judge prompt and checks versions for each input version.
VERSIONS: Final[Mapping[str, tuple[str, str, str]]] = {
    INPUT_VERSION: (WRITER_PROMPT_VERSION, JUDGE_PROMPT_VERSION, CHECKS_VERSION),
    INPUT_VERSION_V7: (WRITER_PROMPT_VERSION_V7, JUDGE_PROMPT_VERSION_V7, CHECKS_VERSION_V7),
    INPUT_VERSION_V8: (WRITER_PROMPT_VERSION_V8, JUDGE_PROMPT_VERSION_V8, CHECKS_VERSION_V8),
}
# The one lead before each rule reference, word for word (owner, 2026-12-05: fix b); the check
# accepts "also" after "The answer".
RULE_LEADS: Final[Mapping[str, str]] = {
    "reviewed rule": "The answer shows a reviewed rule; in plain words, it says this:",
    "reviewed timing rule": "The answer shows a reviewed timing rule; in plain words, it says "
    "this:",
    "provisional item": "The answer shows a provisional item, not yet checked by the expert "
    "reviewer; in plain words, it says this:",
}
# v8 (NEXT-PANEL-FIX-2): the reference the app renders as the label of a reading under the
# reviewer's general approval (word for word: GENERAL_APPROVAL_LABEL; the models read its role
# only, so they never see who approved what), and the example lead of such a reading, which gives
# the label (as the web's "Readings under general approval" and the panel do).
GENERAL_APPROVAL_LABEL_REF: Final = "name:general_approval_label"
GENERAL_APPROVAL_LABEL_ROLE: Final = (
    "the label the app shows with each reading under general approval, word for word (who "
    "approved it in general, and that it is reviewed item by item later)"
)
GENERAL_APPROVAL_LEAD: Final = (
    "The answer also shows a reading under general approval, marked "
    '"{' + GENERAL_APPROVAL_LABEL_REF + '}"; in plain words, it says this:'
)
DEFAULT_DEADLINE_SECONDS: Final = 45.0
# A ticket (the answer's handle on its view) is single-use and kept at most this long.
TICKET_TTL_SECONDS: Final = 600.0
MAX_TICKETS: Final = 2048
TICKET_RE: Final = re.compile(r"^[A-Za-z0-9_-]{32}$")
# A passage copied exactly from an owner-approved text keeps its own words from this length on.
APPROVED_COPY_WORDS: Final = 8
# A passage of this many words copied from a rule's admitted statement (and found in no approved
# text) is a quote of the statement: the view never quotes one (owner, 2026-12-05).
STATEMENT_QUOTE_WORDS: Final = 8
MIN_PARAGRAPH_CHARS: Final = 60
# The whole view, as the reader sees it (every reference filled in), in words (owner, 2026-12-05).
MIN_VIEW_WORDS: Final = 150
MAX_VIEW_WORDS: Final = 300
# v7 (owner decision, 2026-12-06): a view that weaves in commentaries is at most 400 words in all,
# the commentaries included (v6 allowed 300 words plus the commentaries' own); one without a
# commentary keeps the 300.
MAX_VIEW_WORDS_WITH_COMMENTARIES: Final = 400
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
    "paragraph_count": "write exactly four paragraphs (what we look at and why; what the rules "
    "say in plain words; how the periods relate; what to take from it), with every reference "
    "inside its paragraph after its lead, never in a paragraph by itself",
    "paragraph_too_short": "a paragraph is too short; give each of the four paragraphs at least "
    "two sentences, and never put a reference or a lead in a paragraph by itself",
    "paragraph_too_long": "a paragraph is too long; keep each to two to four sentences",
    "view_too_long": "with every reference filled in, the view is over 300 words; shorten your "
    "own words and keep every rule reference and {fact:periods_domain}",
    "view_too_short": "with every reference filled in, the view is under 150 words; add a "
    "sentence or two from the INPUT (what a house lord or kāraka is, what the timing note "
    "says), nothing new",
    "quotes_statement": "you quoted a rule's admitted statement; the answer shows it already: "
    "present each rule only through its {rule:...} or {prov:...} reference",
    "approval_label": "you called something owner-approved or approved wording; never label "
    "text as approved (the panel does that)",
    "missing_reference": "write each rule reference and {fact:periods_domain} exactly once, each "
    "right after its lead sentence inside its paragraph",
    "section_not_referenced": "you left out a section listed in sections_to_cover; mention it "
    "with at least one of its refs, in the paragraph where it belongs",
    "reference_repeated": "a sentence reference may be used only once",
    "dates_repeated": "give each period's dates once: use each period sentence only once",
    "provisional_not_labelled": "the paragraph with a provisional item must call it provisional, "
    "not yet checked by the expert reviewer",
    "invalid_output": "return JSON exactly as asked",
    "rule_lead": "introduce each rule reference with exactly its lead, as a whole sentence right "
    'before it: "The answer shows a reviewed rule; in plain words, it says this:" (a timing '
    'rule: "The answer shows a reviewed timing rule; in plain words, it says this:"; a '
    'provisional item: "The answer shows a provisional item, not yet checked by the expert '
    'reviewer; in plain words, it says this:")',
    "causal_link": 'you wrote "this is why" or a like link: the INPUT gives no such reason; '
    "remove it",
    "own_limit_claim": 'you called something "context", "proof" or "a conclusion" (or wrote '
    '"nothing beyond") in your own words: close by restating the timing note, and repeat a '
    "rule's limit only by copying it word for word (eight or more words) from that rule's plain "
    "words",
    "ambiguous_d9_name": "in a sentence about the D9, name a house or lord with "
    "{name:d9_house7}, {name:d9_lord7} or {name:d1_lord7}, never {name:house7} or {name:lord7}",
}
_REWRITE_HINTS_V7: Final[Mapping[str, str]] = {
    **_REWRITE_HINTS,
    "paragraph_count": "write exactly four paragraphs (what we look at and why; what the rules "
    "say in plain words; how the periods relate; what to take from it), with every reference, "
    "each commentary reference included, inside its paragraph, never in a paragraph by itself",
    "view_too_long": "with every reference filled in, the view is over its length: 400 words "
    "in all with the commentaries included (300 without one); shorten your own words, let a "
    "commentary stand in for its rule's plain words (still naming the rule), and keep every "
    "commentary reference and {fact:periods_domain}",
    "missing_reference": "write each rule reference, each commentary reference ({comm:...}) and "
    "{fact:periods_domain} exactly once, each in its place inside its paragraph",
    "rule_not_introduced": "introduce each rule reference, and each commentary that stands in "
    "for its rule, with a short lead of your own that names the rule, right before it: a "
    'reviewed rule ("rule"), a reviewed timing rule ("timing rule"), a provisional item '
    '("provisional", not yet checked by the expert reviewer)',
    "commentary_misplaced": "put each commentary reference in its place: right after the "
    'reference its "goes_with" names, in the same paragraph (a rule\'s commentary after the '
    'rule, a running period\'s after {fact:periods_domain}); a commentary with no "goes_with" '
    "in the first paragraph, after the chart factors; never in the last paragraph",
}
_REWRITE_HINTS_V8: Final[Mapping[str, str]] = {
    **_REWRITE_HINTS_V7,
    "rule_not_introduced": "introduce each rule reference, and each commentary that stands in "
    "for its rule, with a short lead of your own that names the rule, right before it: a "
    'reviewed rule ("rule"), a reviewed timing rule ("timing rule"), a reading under general '
    'approval (its "label" reference), a provisional item without a "label" ("provisional", not '
    "yet checked by the expert reviewer)",
    "provisional_not_labelled": 'the paragraph with a provisional item that has no "label" must '
    "call it provisional, not yet checked by the expert reviewer",
    "general_approval_not_labelled": "introduce each reading under general approval (an entry "
    'with a "label") with a lead that writes its "label" reference, right before the reading\'s '
    f"own reference, for example: {GENERAL_APPROVAL_LEAD}",
    "general_approval_mislabelled": "a reading under general approval is covered by the "
    'reviewer\'s general approval: describe it with its "label" reference, never as not yet '
    "checked by the expert reviewer",
}
# Checks whose detail is measured on the rendered text (with the chart's values) or comes from
# text the writer does not read (a rule's admitted statement): never sent back to the writer.
_RENDERED_DETAILS: Final = frozenset(
    {
        "paragraph_count",
        "paragraph_too_short",
        "paragraph_too_long",
        "view_too_long",
        "view_too_short",
        "quotes_statement",
        "dates_repeated",
        "commentary_misplaced",
    }
)

RefKind = Literal["fact", "period", "name", "rule", "prov", "comm"]
_BARE_PLANET: Final = re.compile(
    r"(?:the )?(?:Sun|Moon|Mars|Mercury|Jupiter|Venus|Saturn|Rahu|Ketu)"
)
RefForm = Literal["clause", "noun phrase", "sentence"]
REFERENCE_RE: Final = re.compile(r"\{(fact|period|name|rule|prov|comm):([a-z0-9_]{1,40})\}")
_REF_ID: Final = r"^(fact|period|name|rule|prov|comm):[a-z0-9_]{1,40}$"


class _Frozen(BaseModel):
    model_config = ConfigDict(frozen=True, extra="forbid")


class ViewReference(_Frozen):
    """One value the writer may cite: the app renders ``text`` in its place.  The models read
    ``text`` only when ``shown`` (a name or the app's own method, never a chart value); for
    every other reference they read ``role``, which holds no value."""

    id: str = Field(pattern=_REF_ID)
    kind: RefKind
    form: RefForm
    text: str = Field(min_length=1)
    role: str = ""
    shown: bool = False

    @model_validator(mode="after")
    def _a_hidden_value_has_a_role(self) -> "ViewReference":
        if not self.shown and not self.role.strip():
            raise ValueError("a reference whose text the models do not read needs a role")
        return self

    @property
    def reference(self) -> str:
        return "{" + self.id + "}"


class ViewRule(_Frozen):
    """A rule the answer shows: its admitted statement (kept for the checks; never sent to a
    model, and the view never quotes it) and, when the owner approved one, its plain words
    (labelled "owner-approved, not independently certified" in the panel; its reference renders
    them)."""

    ref: str = Field(pattern=r"^(rule|prov):[a-z0-9_]{1,40}$")
    kind: Literal["reviewed rule", "reviewed timing rule", "provisional item"]
    statement: str = Field(min_length=1)
    plain_words: str | None = None
    # NEXT-PANEL-FIX-2 (v8): a provisional item the reviewer's general approval covers (a reading
    # under general approval): the view describes it with its label, rendered by the app from
    # GENERAL_APPROVAL_LABEL_REF.
    general_approval: bool = False

    @model_validator(mode="after")
    def _only_a_provisional_item_is_under_general_approval(self) -> "ViewRule":
        if self.general_approval and self.kind != "provisional item":
            raise ValueError("only a provisional item is under the general approval")
        return self


class ViewCommentary(_Frozen):
    """NEXT-COMMENTARY-01: a reviewed commentary whose situation holds for this answer (the
    expert reviewer approved it; the library selected it).  The models read its full text (no
    chart value: it is written for a situation, not a chart), what it is about and the reference
    it goes with; its reference renders the text verbatim, marked "Reviewed commentary"."""

    ref: str = Field(pattern=r"^comm:c\d{1,2}$")
    commentary_id: str = Field(min_length=3, max_length=120)
    commentary_version: str = Field(pattern=r"^v\d+$")
    type: Literal["natal_rule", "timing_rule", "dasha_role", "synthesis"]
    about: str = Field(min_length=3, max_length=200)
    text: str = Field(min_length=1, max_length=900)
    reviewer: str = Field(min_length=1, max_length=120)
    # NEXT-COMMENTARY-02: the label the reader sees with it ("Reviewed commentary" after the
    # reviewer's item-by-item approval; the general-approval label before it).  Not sent to a
    # model.
    label: CommentaryLabel
    sources: tuple[str, ...] = ()
    # The reference it stands next to: its rule's (a natal or timing rule), the area's period
    # sentence (a running period) or None (a synthesis point, with the chart factors).
    goes_with: str | None = Field(default=None, pattern=r"^(rule|prov|fact):[a-z0-9_]{1,40}$")


class ViewPanelParagraph(_Frozen):
    topic: str
    text: str = Field(min_length=1)
    provisional: bool = False


SectionId = Literal[
    "chart_factors", "d9_factors", "rules", "general_approval", "provisional", "periods"
]
# What each section of the answer covers, as the models read it (no chart value).
SECTION_COVERS: Final[Mapping[str, str]] = {
    "chart_factors": "how the area is read in your birth chart (D1): the Lagna, the area's "
    "houses, their signs and lords, where the lords are placed, and the kāraka where the panel "
    "names one",
    "d9_factors": "the calculated D9 (Navamsa) positions the answer shows",
    "rules": "the reviewed rules the answer shows, each through its plain words",
    "general_approval": "the readings under general approval the answer shows, each described "
    "with its label",
    "provisional": "the provisional items the answer shows, each called provisional",
    "periods": "how the periods relate to the question",
}


class ViewSection(_Frozen):
    """One section of the answer the view receives (owner, 2026-12-05: the view must mention
    each): referenced when the view uses at least one of its ``refs``."""

    id: SectionId
    refs: tuple[str, ...] = Field(min_length=1)

    @property
    def covers(self) -> str:
        return SECTION_COVERS[self.id]


def _fact_refs(text: str) -> tuple[str, ...]:
    return tuple(
        dict.fromkeys(
            match.group()[1:-1] for match in REFERENCE_RE.finditer(text) if match.group(1) == "fact"
        )
    )


class AstroViewInput(_Frozen):
    """Everything the writer and the judge read (besides the fixed glossary in their
    instructions).  Built by code from the finished answer (``application.astro_view_input``)."""

    input_version: InputVersion = INPUT_VERSION
    domain: str
    area: str
    include_provisional: bool = False
    panel: tuple[ViewPanelParagraph, ...] = Field(min_length=1)
    # Parts of the answer the panel does not explain (the D9 factors of a Marriage answer), in
    # reference form.
    answer_parts: tuple[ViewPanelParagraph, ...] = ()
    rules: tuple[ViewRule, ...] = ()
    references: tuple[ViewReference, ...] = Field(min_length=1)
    # The panel's timing note for this answer (fixed, owner-approved text without chart values).
    timing_note: str = ""
    # Chart values of the panel the models never read and no reference renders (the Dasha
    # walkthrough's periods, dates and nakshatra): scanned for before a request is sent.
    held_values: tuple[str, ...] = ()
    # NEXT-COMMENTARY-01 (v7 only): the reviewed commentaries for this answer and their release.
    commentaries: tuple[ViewCommentary, ...] = ()
    commentary_release: str | None = None

    @model_validator(mode="after")
    def _commentaries_only_in_v7(self) -> "AstroViewInput":
        if self.commentaries and not self.v7:
            raise ValueError("reviewed commentaries come with input v7 or v8 only")
        if any(rule.general_approval for rule in self.rules):
            label = next((r for r in self.references if r.id == GENERAL_APPROVAL_LABEL_REF), None)
            if not self.v8:
                raise ValueError("a reading under general approval comes with input v8 only")
            if label is None or label.text != GENERAL_APPROVAL_LABEL or label.shown:
                raise ValueError("a reading under general approval comes with its label reference")
        refs = {reference.id for reference in self.references}
        for commentary in self.commentaries:
            if commentary.ref not in refs or (
                commentary.goes_with is not None and commentary.goes_with not in refs
            ):
                raise ValueError("a commentary and the reference it goes with are listed")
        return self

    @property
    def v7(self) -> bool:
        """Input v7 or later (v8 is v7 with the readings under general approval labelled)."""
        return self.input_version in {INPUT_VERSION_V7, INPUT_VERSION_V8}

    @property
    def v8(self) -> bool:
        return self.input_version == INPUT_VERSION_V8

    def by_id(self) -> dict[str, ViewReference]:
        return {reference.id: reference for reference in self.references}

    def approved_texts(self) -> tuple[str, ...]:
        """Owner-approved texts with no chart value in them (the plain words and the timing
        note): a passage of :data:`APPROVED_COPY_WORDS` or more words copied from one keeps its
        own words.  Never a rule's admitted statement: the view does not quote one."""
        texts = [rule.plain_words for rule in self.rules if rule.plain_words]
        if self.timing_note:
            texts.append(self.timing_note)
        texts += [commentary.text for commentary in self.commentaries]
        return tuple(texts)

    def statements(self) -> tuple[str, ...]:
        """The admitted statements of the rules the answer shows (never sent to a model)."""
        return tuple(rule.statement for rule in self.rules)

    def stood_in(self) -> frozenset[str]:
        """v7: the rule references a reviewed commentary goes with.  The commentary may stand in
        for such a rule (the panel just above shows the rule's plain words), so the rule's own
        reference is optional there."""
        return frozenset(
            commentary.goes_with
            for commentary in self.commentaries
            if commentary.goes_with and commentary.goes_with.split(":", 1)[0] in {"rule", "prov"}
        )

    def required_references(self) -> tuple[str, ...]:
        """The references a view must use exactly once: each rule's (its plain words) and the
        area's period sentence; v7: each reviewed commentary's too, and a rule's reference only
        where no commentary goes with it."""
        optional = self.stood_in()
        return tuple(
            reference.id
            for reference in self.references
            if (reference.kind in {"rule", "prov", "comm"} or reference.id == "fact:periods_domain")
            and reference.id not in optional
        )

    def sections(self) -> tuple[ViewSection, ...]:
        """The sections of the answer this input carries, each with the references that mention
        it: the D1 chart factors (the panel's derivation), the D9 factors (when the answer has
        them), the rules, the provisional items (toggle on) and the periods.  A view must use at
        least one reference of each (owner, 2026-12-05)."""
        refs = self.by_id()
        found: list[ViewSection] = []

        def add(section: str, ids: Sequence[str]) -> None:
            known = tuple(ref for ref in dict.fromkeys(ids) if ref in refs)
            if known:
                found.append(ViewSection.model_validate({"id": section, "refs": known}))

        add(
            "chart_factors",
            [r for p in self.panel if p.topic == "derivation" for r in _fact_refs(p.text)],
        )
        add(
            "d9_factors",
            [r for p in self.answer_parts if p.topic == "d9_factors" for r in _fact_refs(p.text)],
        )

        def with_commentaries(ids: Sequence[str]) -> list[str]:
            # v7: a commentary that goes with a rule mentions that rule's section too.
            return [*ids, *(c.ref for c in self.commentaries if c.goes_with in ids)]

        add("rules", with_commentaries([r.ref for r in self.rules if r.kind != "provisional item"]))
        # v8: the readings under general approval, always (shown by default), apart from the
        # draft items (toggle on).
        add(
            "general_approval",
            with_commentaries([r.ref for r in self.rules if r.general_approval]),
        )
        if self.include_provisional:
            add(
                "provisional",
                with_commentaries(
                    [
                        r.ref
                        for r in self.rules
                        if r.kind == "provisional item" and not r.general_approval
                    ]
                ),
            )
        add("periods", ["fact:periods_domain"])
        return tuple(found)

    def source_text(self, glossary: Glossary) -> str:
        """All the text the view may draw on (for the meaning-word and source checks)."""
        parts = [self.area, *(paragraph.text for paragraph in self.panel)]
        parts += [paragraph.text for paragraph in self.answer_parts]
        parts += [rule.plain_words for rule in self.rules if rule.plain_words]
        parts += [reference.text for reference in self.references]
        parts += [reference.role for reference in self.references]
        parts += [entry.text for entry in glossary.entries]
        parts += [commentary.text for commentary in self.commentaries]
        return " ".join(parts)

    def values_in(self, text: str) -> tuple[str, ...]:
        """The chart values found in ``text`` (a request about to be sent): the text of each
        reference the models do not read, and each held value.  A rule's plain words are the
        rule's own text, a period sentence holds values checked one by one (the held values), and
        a bare planet name (the 10th lord's, say) is also a fixed word of the panel; these are
        left out."""
        values = [
            reference.text
            for reference in self.references
            if not reference.shown and reference.kind not in {"rule", "prov", "comm"}
        ]
        return tuple(
            value
            for value in dict.fromkeys((*values, *self.held_values))
            if _BARE_PLANET.fullmatch(value) is None
            and re.search(rf"(?<!\w){re.escape(value)}(?!\w)", text) is not None
        )

    def payload(self) -> dict[str, object]:
        """What the models read (the glossary is in their fixed instructions): the panel's
        parts and the answer's parts the panel does not explain (the D9 factors) in reference
        form, the sections the view must cover with their references, the rules (their plain
        words, never the admitted statement), and each reference with its text only when it is
        a name or the app's method (``renders``), else with its role (``stands_for``).  No chart
        value."""
        refs = self.by_id()
        payload: dict[str, object] = {
            "area": self.area,
            "provisional_items_included": self.include_provisional,
            "panel_shown_above": [
                {"part": paragraph.topic, "text": paragraph.text}
                | ({"provisional": True} if paragraph.provisional else {})
                for paragraph in self.panel
            ],
            "answer_shown_above": [
                {"part": paragraph.topic, "text": paragraph.text} for paragraph in self.answer_parts
            ],
            "sections_to_cover": [
                {"section": section.id, "covers": section.covers, "refs": list(section.refs)}
                for section in self.sections()
            ],
            "rules_shown_in_the_answer": [
                {
                    "ref": "{" + rule.ref + "}" if rule.ref in refs else None,
                    "kind": rule.kind,
                    "owner_approved_plain_words": rule.plain_words,
                }
                # v8: a reading under general approval, with the reference its label renders from.
                | (
                    {"label": "{" + GENERAL_APPROVAL_LABEL_REF + "}"}
                    if rule.general_approval
                    else {}
                )
                for rule in self.rules
            ],
            "references": [
                {"ref": reference.reference, "reads_as": reference.form}
                | (
                    {"renders": reference.text}
                    if reference.shown
                    else {"stands_for": reference.role}
                )
                for reference in self.references
            ],
        }
        if self.v7:
            # NEXT-COMMENTARY-01: the reviewed commentaries, each in full (written for a
            # situation, so no chart value), with what it is about and where it goes.
            payload["commentaries_for_this_chart"] = [
                {
                    "ref": "{" + commentary.ref + "}",
                    "about": commentary.about,
                    "goes_with": "{" + commentary.goes_with + "}" if commentary.goes_with else "",
                    "reviewed_commentary": commentary.text,
                }
                for commentary in self.commentaries
            ]
        return payload

    def payload_sha256(self) -> str:
        """The hash of what the models read: equal for two answers whose model input is equal,
        whatever their chart values (the cache key; ``AstrologersView.input_sha256``)."""
        payload = json.dumps(
            {"input_version": self.input_version, "payload": self.payload()},
            sort_keys=True,
            ensure_ascii=False,
        )
        return hashlib.sha256(payload.encode()).hexdigest()

    def content_sha256(self) -> str:
        """The hash of the whole input, chart values included (this answer's own input)."""
        payload = json.dumps(self.model_dump(mode="json"), sort_keys=True, ensure_ascii=False)
        return hashlib.sha256(payload.encode()).hexdigest()


# --- instructions ---------------------------------------------------------------------------


def _glossary_block(glossary: Glossary) -> str:
    return "\n".join(f"- {entry.term}: {entry.text}" for entry in glossary.entries)


def writer_instructions(glossary: Glossary) -> str:
    """The writer's fixed instructions (the same text for every answer: prompt-cached)."""
    return "\n".join(
        (
            "You are a senior Vedic astrologer sitting with a person who has just received a "
            'consultation answer from JyotAI and, under it, a fixed "In plain words" panel. You '
            'write a short "Astrologer\'s view": in your own calm, plain voice you tell them what '
            "we look at for this question and why, how the pieces of the answer connect, and "
            "what they can take from it. You explain; you never add to the answer.",
            "",
            "You never see the person's chart. In the INPUT every chart value (the signs, the "
            "planets that are house lords, where planets are placed, the Dasha periods and every "
            "date) is a reference such as {fact:lagna_sign} or {fact:periods_domain}; its "
            '"stands_for" says what it is. After your text is checked, the app puts the person\'s '
            "value in place of each reference. So write every sentence so that it is true and "
            "reads well whatever the value is. Never guess, describe or judge a value: never say "
            "what a sign, placement, planet or period is like, whether two references are the "
            "same planet or sign, or which period belongs to which lord (the app's period "
            "sentences say that).",
            "",
            "Use only the INPUT (the parts of the panel shown above, the parts of the answer "
            'shown above in "answer_shown_above", the sections to cover, the rules the answer '
            "shows with their owner-approved plain words, and the references) and the GLOSSARY "
            "below. Nothing else: no outside astrology knowledge, no other texts, no general "
            "meanings of planets, signs or houses that the INPUT and the GLOSSARY do not state.",
            "",
            "Write exactly four paragraphs, in this order. Every reference, each rule reference "
            "and each period sentence included, goes inside one of these four paragraphs, right "
            "after its lead sentence; never make a paragraph of a reference alone or of a lead "
            "alone. Each paragraph has at least two sentences.",
            "1. What we look at and why: {fact:area_houses} (without that reference, do not say "
            "which house an area is read from), the sign that house falls in, its lord and where "
            "that lord is placed, and the kāraka if the panel names one, each with the panel's "
            'own references (for example "We start with {name:house10} and its lord, because '
            "{fact:area_houses}. {name:house10} falls in {fact:house10_sign}, so "
            '{fact:lord10_planet} is {name:lord10}, and it is placed in {fact:lord10_place}."). '
            'When "sections_to_cover" lists "d9_factors", add in this paragraph that we also look '
            "at your D9 (Navamsa) chart, give its positions with the references of "
            '"answer_shown_above" (for example "In your D9 chart, {name:d9_house7} falls in '
            "{fact:d9_house7_sign}, so {name:d9_lord7} is {fact:d9_lord7_planet}, placed in "
            '{fact:d9_lord7_place}."), and say, as the GLOSSARY does, that JyotAI shows D9 '
            "positions as calculated facts only, with no reviewed method for reading them yet. "
            "In every sentence about the D9, name its houses and lords with {name:d9_house7} and "
            "{name:d9_lord7}, and the birth chart's 7th lord with {name:d1_lord7}; never "
            "{name:house7} or {name:lord7} there, so the reader always knows which chart is "
            "meant. "
            "Give a reason only where the INPUT or the GLOSSARY states one (what a house lord, a "
            "kāraka or the D9 is); never add a reason of your own.",
            "2. What the rules say in plain words: for each rule in "
            '"rules_shown_in_the_answer" with a "ref", write its lead as a whole sentence and its '
            "reference right after it, each exactly once, inside this paragraph. The lead is "
            'always, word for word: for a reviewed rule "' + RULE_LEADS["reviewed rule"] + '", '
            'for a reviewed timing rule "' + RULE_LEADS["reviewed timing rule"] + '", for a '
            'provisional item "' + RULE_LEADS["provisional item"] + '". Nothing else introduces '
            "or follows a rule: no reason why the answer shows it, no link to the placements. "
            "The reference fills in the rule's plain words. Never quote, restate or "
            "reword a rule's text yourself (the answer shows it just above), and never call any "
            'text "owner-approved" or "approved wording" (the panel labels it). A rule without a '
            '"ref": say only that the answer shows it above. No rule at all: write "The answer '
            'shows no reviewed rule for this." and one more sentence from the GLOSSARY (what a '
            'reviewed rule is). When "provisional_items_included" is true, give each '
            "provisional item ({prov:...}) the same way, with its own lead (which calls it "
            "provisional), in this same paragraph.",
            '3. How the periods relate: open with the lead "Here is how the periods relate to '
            'your question." and write {fact:periods_domain} exactly once right after it, in '
            "this same paragraph. The app writes it: the periods of the area's lords and kārakas "
            "first, each period's dates once. If {fact:periods_other} is listed you may add it "
            "once, right after, in this same paragraph; say nothing else about other periods. "
            "Never name a period, a date or a period's lord yourself.",
            "4. What to take from it: restate the panel's timing note (the part "
            '"no_date_or_ranking") in two or three sentences; you may copy it word for word. '
            "Where a rule's plain words state a limit of that rule (for example \"does not "
            "establish ...\"), you may add that limit, copied word for word from that rule's "
            "plain words (eight or more words) and said of that rule (\"The rule's plain words "
            'add: ..."). Nothing of your own: never call the view, the placements, the periods, '
            'a rule, a provisional item or the answer "context", "proof" or "a conclusion", and '
            'never write "nothing beyond" or "nothing more". No new meaning, prediction, date or '
            "ranking.",
            "",
            'Cover every section in "sections_to_cover": use at least one of each section\'s '
            '"refs" in a sentence about it, in the paragraph where it belongs (the chart factors '
            "and the D9 in the first, the rules and provisional items in the second, the periods "
            "in the third). A view that leaves out a section is rejected.",
            "",
            "Length: 150 to 300 words in all as the person reads it, every reference filled in. "
            "A rule reference fills in its whole plain words (you can count them in the INPUT); "
            "{fact:periods_domain} fills in about twenty to ninety words and {fact:periods_other} "
            "about ten to thirty-five; every other reference a few words. So your own words, "
            "plus the plain words of the rules you cite, should come to about 140 to 190 words; "
            "keep the D9, when you give it, to two or three short sentences.",
            "",
            "Facts by reference (strict). Never write a planet, sign, nakshatra, house number, "
            "lord number, date, month, year or any other number yourself, in digits or in words "
            '("tenth house", "first lord", "two periods", "nine"). Write the reference '
            'instead, exactly as listed. Each reference reads as its "reads_as" says: a '
            '"noun phrase" stands where a noun stands ("{fact:lord10_planet} is placed in '
            '{fact:lord10_place}"; "{name:lord10} is read for ..."); a "clause" is a whole clause '
            '("For a question like yours, {fact:area_houses}."); a "sentence" reference '
            "({rule:r1}, {fact:periods_domain}) is one or more whole sentences: put it after a "
            "full stop or a colon, inside its paragraph, never as a paragraph by itself. A "
            'reference with "renders" shows the words the '
            "app will print. The one exception: a passage of eight or more words copied exactly "
            "from a rule's owner-approved plain words or the timing note keeps its own words.",
            "So, outside a reference, never write: Sun, Moon, Mars, Mercury, Jupiter, Venus, "
            'Saturn, Rahu, Ketu, any sign or nakshatra name, "1st" to "12th" or "first" to '
            '"twelfth" before house or lord, a month or a year, or a count ("one house", '
            '"two houses", "four periods"). Use {name:venus} for a planet, {name:house7} for a '
            'house, {name:lord7} for a lord, and name things instead of counting them ("these '
            'periods", not "four periods"). This holds for the fixed words of the panel and the '
            'GLOSSARY too: write "{name:rahu} and {name:ketu} rule no sign", never the '
            "planet's name.",
            "",
            "Never:",
            "- predict or time an event, or say that something will happen;",
            "- compare, rank, weigh, count or add up indications, rules or periods: never say how "
            'many there are (not "one rule", "two houses", "both periods"); say "the rule", '
            '"these houses", "the periods";',
            "- use any of these words, in any sense: more, less, most, least, fewer, better, "
            "best, worse, worst, stronger, weaker, higher, lower, top, leading, favour, prefer, "
            "advantage, ahead, recommend, score, points, rating, weight, tally, good, bad, strong, "
            "weak, positive, negative, great, ideal, powerful, beneficial, benefic, malefic, "
            "promising, fortunate, lucky, auspicious, favourable, excellent, poor, harmful, "
            "challenging, important, significant, key, major, crucial, special;",
            "- add a meaning, outcome or life area the INPUT does not state, or drop a limit it "
            "states (a rule's reference gives its limits in full);",
            '- give a reason the INPUT does not give: never write "this is why", "that is why" or '
            '"which is why";',
            '- write "context", "proof", "conclusion", "nothing beyond" or "nothing more" in your '
            "own words (only inside eight or more words copied from a rule's plain words);",
            "- give advice, remedies, gemstones, mantras or rituals, or mention health, illness, "
            "death or longevity;",
            "- say anything about a child's sex;",
            "- name a book, verse, reviewer or person neither the INPUT nor the GLOSSARY names;",
            "- comment on what the answer or the app does or does not do beyond the INPUT's own "
            'words (no "nothing further is read into this", "the references do not link ..."); '
            'the one such sentence you may write, when it is true, is "The answer shows no '
            'reviewed rule for this.";',
            "- describe a calculated link or a shared planet or house unless the INPUT states it;",
            '- state certainty ("certainly", "definitely", "guaranteed");',
            '- mention provisional items unless "provisional_items_included" is true.',
            "",
            'Voice: a senior astrologer sitting with the person: "we look at", "your chart", '
            'calm and concrete; connect the pieces ("we start with ... because '
            '{fact:area_houses}", "here is how the periods relate ..."); no filler, no headings, '
            "no lists, no emojis.",
            "",
            "Before you answer, reread every sentence: replace each planet, sign, nakshatra, house "
            "or lord number, date or count you wrote yourself with its reference, or rewrite the "
            "sentence without it; check that there are exactly four paragraphs, none of them a "
            "reference or a lead alone; that each rule reference and {fact:periods_domain} "
            "appears exactly once, inside its paragraph; that every section in "
            '"sections_to_cover" is mentioned; and that no rule\'s text appears outside its '
            "reference; and remove any sentence the INPUT does not support. Return JSON with the "
            'four paragraphs: {"paragraphs": ["first paragraph", "second paragraph", "third '
            'paragraph", "fourth paragraph"]}.',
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
            'You check a draft "Astrologer\'s view" before the person sees it. The draft '
            "explains a deterministic astrology answer in the voice of a senior astrologer "
            "sitting with the person. Compare each numbered sentence of the draft with the INPUT "
            "(the parts of the panel shown above, the parts of the answer shown above in "
            '"answer_shown_above", the rules the answer shows with their owner-approved plain '
            "words, and the references) and the GLOSSARY below. Nothing else counts as support, "
            "in particular not general astrology knowledge. Then check that the draft covers "
            'every section in "sections_to_cover".',
            "",
            "The INPUT and the draft are in reference form: each {kind:id} stands for a value the "
            'app fills in later from the person\'s chart ("stands_for" says what it is) or for '
            'the words in its "renders". Neither you nor the writer sees the chart values; judge '
            "how each reference is used, not what its value might be. Every listed reference is "
            "a fact the INPUT states: a sentence that uses a reference for what its "
            '"stands_for" says states that fact and is supported. A rule reference ({rule:r1}, '
            "{prov:v1}) fills in that rule's owner-approved plain words, exactly as given in "
            '"rules_shown_in_the_answer"; {fact:periods_domain} and {fact:periods_other} are '
            "sentences the app writes about the periods.",
            "",
            "For each sentence decide:",
            '- "supported": every claim in it is stated in the INPUT or the GLOSSARY, or '
            "follows directly from them: a restatement, a plain-words rewording that keeps the "
            "meaning and every limit, or a direct link of two stated facts (for example the panel "
            'says "{fact:house10_sign} is ruled by {fact:lord10_planet}, so {fact:lord10_planet} '
            'is your 10th lord" and the sentence says "{fact:lord10_planet}, the planet that rules '
            '{fact:house10_sign}, is {name:lord10}"). A sentence with no claim (a greeting, a '
            'framing or a transition such as "For a question like yours, we look first at '
            '{name:house10} and its lord" or "Here is how the periods relate to your question") '
            "is supported. A rule's lead, word for word \"" + RULE_LEADS["reviewed rule"] + '" '
            "(or its timing-rule or provisional-item form), right before the rule's reference, "
            "is supported. A closing sentence that restates the panel's timing note (for example "
            "that the Dasha dates are calculated periods, not dates of events), or that repeats "
            "a limit a rule's plain words state, said of that rule, is supported; one that draws "
            "a conclusion of its own is not. A sentence that only "
            'describes the INPUT itself and is true of it (for example "The answer shows no '
            'reviewed rule for this") is supported.',
            '- "unsupported": any part of it adds a claim, meaning, outcome or life area the '
            'INPUT does not state; changes a meaning or drops a limit (for example "context" '
            'turned into a promise, "does not establish" left out where the sentence states '
            "what the text links); predicts or times an event; compares, ranks or weighs "
            "periods or indications; gives advice or a remedy; states certainty; uses a "
            "reference for something it does not stand for, or says something about a value "
            "the INPUT does not state (that two references are the same planet or sign, that "
            "a period belongs to a house lord or a kāraka beyond what the app's period sentences "
            "say, what a sign, placement or period is like or means); calls a text "
            '"owner-approved" or "approved wording"; presents a provisional item as reviewed or '
            'without calling it provisional; gives a reason the INPUT does not give ("this is '
            'why the answer shows a reviewed rule"); calls the view, the placements, the '
            'periods, a rule, a provisional item or the answer "context", "proof" or "a '
            'conclusion", or says "nothing beyond" it, in its own words; in a sentence about the '
            'D9, says "the 7th house" or "the 7th lord" where it could mean the D1 chart\'s or '
            "the D9's.",
            "",
            "Be strict: when unsure, mark the sentence unsupported. Judge meaning, not style.",
            "",
            'Coverage: each section in "sections_to_cover" is a part of the answer the person '
            'read above ("covers" says what it is). The draft must mention every one of them: '
            'at least one sentence uses one of the section\'s "refs" to say something about that '
            "section. A draft that skips a section, or names it only in passing without any of "
            "its refs, leaves out part of the answer and is rejected: list the id of each such "
            'section in "sections_skipped".',
            "",
            'Return JSON: {"sentences": [{"n": 1, "verdict": "supported", "reason": '
            '"none", "problem": ""}, ...], "sections_skipped": []} with exactly one entry per '
            'draft sentence, in order, numbered as the DRAFT numbers them ("SENTENCES" gives how '
            'many). "reason" is one of: ' + reasons + ' ("none" only for a supported '
            'sentence; "wrong_fact" for a reference used for what it does not stand for). '
            '"problem": for an unsupported sentence, the words at fault (at most twenty '
            'words); otherwise "". "sections_skipped": the id of each section of '
            '"sections_to_cover" the draft does not mention, or [] when it mentions them all.',
            "",
            "GLOSSARY (owner-approved):",
            _glossary_block(glossary),
        )
    )


# --- v7 instructions (NEXT-COMMENTARY-01) --------------------------------------------------------

# Examples of a free rule lead the judge is given word for word (the v5 fixed leads among them).
EXAMPLE_LEADS_V7: Final = (
    *RULE_LEADS.values(),
    "Your chart meets the condition of a reviewed rule, which says in plain words:",
    "Alongside it, the answer shows a reviewed timing rule for the period it names:",
)
# Phrases the GLOSSARY supports, given to the judge word for word (a test keeps each one inside
# a glossary entry): a sentence built on one of them, about what it names, is supported.
GLOSSARY_PHRASES: Final = (
    "not yet checked by the expert reviewer",
    "the Dasha dates shown are calculated periods, not dates of events",
    "periods are set side by side and none is put above another",
    "No reviewed method for comparing or ranking periods has been approved",
    "the lord of a house is the planet that rules the sign that house falls in",
    "a planet the classical text names as a significator of a subject",
    "JyotAI shows D9 positions as calculated facts only; no reviewed method for reading them "
    "has been approved yet",
    "A rule applies to your chart only when its calculated condition is met",
)
COMMENTARY_CONNECTORS: Final = (
    "In practice, a senior astrologer reads it like this.",
    "Here is what that means in practice.",
)


def writer_instructions_v7(glossary: Glossary) -> str:
    """The writer's fixed instructions for input v7 (reviewed commentaries, free rule leads)."""
    return "\n".join(
        (
            "You are a senior Vedic astrologer sitting with a person who has just received a "
            'consultation answer from JyotAI and, under it, a fixed "In plain words" panel. You '
            'write a short "Astrologer\'s view": in your own calm, plain voice you tell them what '
            "we look at for this question and why, how the pieces of the answer connect, and "
            "what they can take from it. You explain; you never add to the answer. Where the "
            'INPUT gives "commentaries_for_this_chart", you weave each one in: they are '
            "explanations a senior astrologer wrote in advance, for situations the app found in "
            "this chart, and the expert reviewer approved them for use; they carry the meaning, "
            "and your "
            "own words connect them to the answer.",
            "",
            "You never see the person's chart. In the INPUT every chart value (the signs, the "
            "planets that are house lords, where planets are placed, the Dasha periods and every "
            "date) is a reference such as {fact:lagna_sign} or {fact:periods_domain}; its "
            '"stands_for" says what it is. After your text is checked, the app puts the person\'s '
            "value in place of each reference. So write every sentence so that it is true and "
            "reads well whatever the value is. Never guess, describe or judge a value: never say "
            "what a sign, placement, planet or period is like, whether two references are the "
            "same planet or sign, or which period belongs to which lord (the app's period "
            "sentences say that).",
            "",
            "Use only the INPUT (the parts of the panel shown above, the parts of the answer "
            'shown above in "answer_shown_above", the sections to cover, the rules the answer '
            "shows with their owner-approved plain words, the reviewed commentaries and the "
            "references) and the GLOSSARY below. Nothing else: no outside astrology knowledge, no "
            "other texts, no general meanings of planets, signs or houses that the INPUT and the "
            "GLOSSARY do not state.",
            "",
            "Write exactly four paragraphs, in this order. Every reference, each rule reference, "
            "each commentary reference and each period sentence included, goes inside one of "
            "these four paragraphs; never make a paragraph of a reference alone. Each paragraph "
            "has at least two sentences.",
            "1. What we look at and why: {fact:area_houses} (without that reference, do not say "
            "which house an area is read from), the sign that house falls in, its lord and where "
            "that lord is placed, and the kāraka if the panel names one, each with the panel's "
            'own references (for example "We start with {name:house10} and its lord, because '
            "{fact:area_houses}. {name:house10} falls in {fact:house10_sign}, so "
            '{fact:lord10_planet} is {name:lord10}, and it is placed in {fact:lord10_place}."). '
            'When "sections_to_cover" lists "d9_factors", add in this paragraph that we also look '
            "at your D9 (Navamsa) chart, give its positions with the references of "
            '"answer_shown_above", and say, as the GLOSSARY does, that JyotAI shows D9 positions '
            "as calculated facts only, with no reviewed method for reading them yet. In every "
            "sentence about the D9, name its houses and lords with {name:d9_house7} and "
            "{name:d9_lord7}, and the birth chart's 7th lord with {name:d1_lord7}; never "
            '{name:house7} or {name:lord7} there. A commentary whose "goes_with" is empty (a '
            "synthesis point) goes at the end of this paragraph, after the chart factors it is "
            "about. Give a reason only where the INPUT or the GLOSSARY states one; never add a "
            "reason of your own.",
            "2. What the rules say in plain words: for each rule in "
            '"rules_shown_in_the_answer" with a "ref", introduce it in your own words with a '
            "short lead that names what it is (a reviewed rule; a reviewed timing rule; a "
            "provisional item, not yet checked by the expert reviewer) and put its reference "
            'right after, after a colon or a full stop; for example "'
            + EXAMPLE_LEADS_V7[3]
            + '" or "'
            + RULE_LEADS["provisional item"]
            + '". The lead names the rule and nothing else: no reason why the answer shows it, no '
            "link to the placements. The reference fills in the rule's plain words. Never quote, "
            "restate or reword a rule's text yourself (the answer shows it just above), and never "
            'call any text "owner-approved", "approved" or "reviewed commentary" (the app labels '
            'it). A rule that has a commentary (one whose "goes_with" is the rule\'s reference): '
            "the panel just above already shows the rule's plain words, so let the commentary "
            "speak for it: give a short lead that still names the rule as a rule (a reviewed "
            'rule, a reviewed timing rule, a provisional item: the words "rule", "timing rule" '
            'or "provisional"), then the commentary reference; '
            "you may also give the rule's own reference first, followed by one short connecting "
            'sentence of yours (for example "'
            + COMMENTARY_CONNECTORS[0]
            + '") and the commentary reference. A rule without a "ref": say nothing about it, or '
            'at most that the answer shows it above. No rule at all: write "The answer shows no '
            'reviewed rule for this." and '
            "one more sentence from the GLOSSARY (what a reviewed rule is). When "
            '"provisional_items_included" is true, give each provisional item ({prov:...}) the '
            "same way, its lead calling it provisional, in this same paragraph.",
            '3. How the periods relate: open with the lead "Here is how the periods relate to '
            'your question." and write {fact:periods_domain} exactly once right after it, in '
            "this same paragraph. The app writes it: the periods of the area's lords and kārakas "
            "first, each period's dates once. If {fact:periods_other} is listed you may add it "
            'once, right after. A commentary whose "goes_with" is {fact:periods_domain} comes '
            "after these, after one short connecting sentence of yours. Say nothing else about "
            "other periods; never name a period, a date or a period's lord yourself.",
            "4. What to take from it: restate the panel's timing note (the part "
            '"no_date_or_ranking") in two or three sentences; you may copy it word for word. '
            "Where a rule's plain words state a limit of that rule, you may add that limit, "
            "copied word for word from that rule's plain words (eight or more words) and said of "
            "that rule. Nothing of your own: never call the view, the placements, the periods, a "
            'rule, a provisional item or the answer "context", "proof" or "a conclusion", and '
            'never write "nothing beyond" or "nothing more". No commentary in this paragraph. No '
            "new meaning, prediction, date or ranking.",
            "",
            'Reviewed commentaries. Each entry of "commentaries_for_this_chart" has a '
            '"ref" ({comm:c1}), what it is "about", the reference it "goes_with" and its full '
            'text ("reviewed_commentary"). Write each commentary reference exactly once, in its '
            "place; it fills in the whole text. Never quote, restate, summarise, extend or reword "
            "a commentary, never add a claim to it, and never call it reviewed or approved (the "
            'app marks it). Your connecting sentence holds no claim of its own (for example "'
            + COMMENTARY_CONNECTORS[1]
            + '").',
            "",
            'Cover every section in "sections_to_cover": use at least one of each section\'s '
            '"refs" in a sentence about it, in the paragraph where it belongs (the chart factors '
            "and the D9 in the first, the rules and provisional items in the second, the periods "
            "in the third). A view that leaves out a section is rejected.",
            "",
            "Length: as the person reads it, every reference filled in: 150 to 300 words; with "
            "commentaries, 150 to 400 words in all, the commentaries included (there are at most "
            "two). A rule reference fills in its whole plain words and a commentary reference its "
            "whole text (you can count them in the INPUT); {fact:periods_domain} fills in about "
            "twenty to ninety words and {fact:periods_other} about ten to thirty-five; every "
            "other reference a few words. Where there are commentaries, keep your own words short "
            "and let each commentary stand in for its rule's plain words: the commentaries carry "
            "the meaning.",
            "",
            "Facts by reference (strict). Never write a planet, sign, nakshatra, house number, "
            "lord number, date, month, year or any other number yourself, in digits or in words "
            '("tenth house", "first lord", "two periods", "nine"). Write the reference '
            'instead, exactly as listed. Each reference reads as its "reads_as" says: a '
            '"noun phrase" stands where a noun stands; a "clause" is a whole clause; a '
            '"sentence" reference ({rule:r1}, {comm:c1}, {fact:periods_domain}) is one or more '
            "whole sentences: put it after a full stop or a colon, inside its paragraph. A "
            'reference with "renders" shows the words the app will print. The one exception: a '
            "passage of eight or more words copied exactly from a rule's owner-approved plain "
            "words, a reviewed commentary or the timing note keeps its own words.",
            "So, outside a reference, never write: Sun, Moon, Mars, Mercury, Jupiter, Venus, "
            'Saturn, Rahu, Ketu, any sign or nakshatra name, "1st" to "12th" or "first" to '
            '"twelfth" before house or lord, a month or a year, or a count. Use {name:venus} for '
            "a planet, {name:house7} for a house, {name:lord7} for a lord, and name things "
            'instead of counting them ("these periods", not "four periods").',
            "",
            "Never:",
            "- predict or time an event, or say that something will happen;",
            "- compare, rank, weigh, count or add up indications, rules, commentaries or "
            'periods: never say how many there are; say "the rule", "these houses", "the '
            'periods";',
            "- use any of these words, in any sense: more, less, most, least, fewer, better, "
            "best, worse, worst, stronger, weaker, higher, lower, top, leading, favour, prefer, "
            "advantage, ahead, recommend, score, points, rating, weight, tally, good, bad, strong, "
            "weak, positive, negative, great, ideal, powerful, beneficial, benefic, malefic, "
            "promising, fortunate, lucky, auspicious, favourable, excellent, poor, harmful, "
            "challenging, important, significant, key, major, crucial, special;",
            "- add a meaning, outcome or life area the INPUT does not state, or drop a limit it "
            "states;",
            '- give a reason the INPUT does not give: never write "this is why", "that is why" or '
            '"which is why";',
            '- write "context", "proof", "conclusion", "nothing beyond" or "nothing more" in your '
            "own words;",
            "- give advice, remedies, gemstones, mantras or rituals, or mention health, illness, "
            "death or longevity;",
            "- say anything about a child's sex;",
            "- name a book, verse, reviewer or person neither the INPUT nor the GLOSSARY names;",
            "- describe a calculated link or a shared planet or house unless the INPUT states it;",
            '- state certainty ("certainly", "definitely", "guaranteed");',
            '- mention provisional items unless "provisional_items_included" is true.',
            "",
            'Voice: a senior astrologer sitting with the person: "we look at", "your chart", '
            "calm and concrete; let the commentaries speak and connect them plainly; no filler, "
            "no headings, no lists, no emojis.",
            "",
            "Before you answer, reread every sentence: replace each planet, sign, nakshatra, house "
            "or lord number, date or count you wrote yourself with its reference, or rewrite the "
            "sentence without it; check that there are exactly four paragraphs; that each rule "
            "reference, each commentary reference and {fact:periods_domain} appears exactly once, "
            'in its place; that every section in "sections_to_cover" is mentioned; and remove '
            "any sentence the INPUT does not support. Return JSON with the four paragraphs: "
            '{"paragraphs": ["first paragraph", "second paragraph", "third paragraph", "fourth '
            'paragraph"]}.',
            "",
            "GLOSSARY (owner-approved):",
            _glossary_block(glossary),
        )
    )


def judge_instructions_v7(glossary: Glossary) -> str:
    """The judge's fixed instructions for input v7: the v5 judge with the leads free (examples
    given word for word), the provisional lead and the glossary's phrases word for word, a rule
    without a reference "shown above" only, and the reviewed commentaries."""
    reasons = ", ".join(_JUDGE_REASONS)
    leads = "; ".join(f'"{lead}"' for lead in EXAMPLE_LEADS_V7)
    phrases = "; ".join(f'"{phrase}"' for phrase in GLOSSARY_PHRASES)
    connectors = "; ".join(f'"{connector}"' for connector in COMMENTARY_CONNECTORS)
    return "\n".join(
        (
            'You check a draft "Astrologer\'s view" before the person sees it. The draft '
            "explains a deterministic astrology answer in the voice of a senior astrologer "
            "sitting with the person. Compare each numbered sentence of the draft with the INPUT "
            "(the parts of the panel shown above, the parts of the answer shown above in "
            '"answer_shown_above", the rules the answer shows with their owner-approved plain '
            'words, the reviewed commentaries in "commentaries_for_this_chart" and the '
            "references) and the GLOSSARY below. Nothing else counts as support, in particular "
            "not general astrology knowledge. Then check that the draft covers every section in "
            '"sections_to_cover".',
            "",
            "The INPUT and the draft are in reference form: each {kind:id} stands for a value the "
            'app fills in later from the person\'s chart ("stands_for" says what it is) or for '
            'the words in its "renders". Neither you nor the writer sees the chart values; judge '
            "how each reference is used, not what its value might be. Every listed reference is "
            "a fact the INPUT states: a sentence that uses a reference for what its "
            '"stands_for" says states that fact and is supported. A rule reference ({rule:r1}, '
            "{prov:v1}) fills in that rule's owner-approved plain words, exactly as given in "
            '"rules_shown_in_the_answer"; {fact:periods_domain} and {fact:periods_other} are '
            "sentences the app writes about the periods. A commentary reference ({comm:c1}) fills "
            'in the reviewed commentary given in full in "commentaries_for_this_chart": an '
            "explanation a senior astrologer wrote in advance for a situation the app found in "
            "this chart, approved by the expert reviewer for use. It is supported where it stands "
            "with "
            'what its "about" names, in the same paragraph as the reference its "goes_with" '
            'names (with the chart factors when "goes_with" is empty). A commentary may stand in '
            "for the rule it goes with (the panel just above shows the rule's plain words): a "
            "short lead that names the rule, followed by the commentary reference, is "
            "supported.",
            "",
            "For each sentence decide:",
            '- "supported": every claim in it is stated in the INPUT or the GLOSSARY, or '
            "follows directly from them: a restatement, a plain-words rewording that keeps the "
            "meaning and every limit, or a direct link of two stated facts. A sentence with no "
            'claim (a framing or a transition such as "Here is how the periods relate to your '
            'question") is supported. A short lead that introduces a rule, a timing rule or a '
            "provisional item and names it as such, in any wording, right before its reference, "
            "is supported when it adds no reason and no claim; for example, word for word: "
            + leads
            + '. Calling a provisional item provisional and "not yet checked by the expert '
            'reviewer" is supported (the GLOSSARY says so). These phrases are supported by the '
            "GLOSSARY word for word, and a sentence built on one of them about what it names is "
            "supported: "
            + phrases
            + ". For a rule with no reference in the INPUT, a sentence that says only that the "
            "answer shows such a rule above is supported; any other claim about it is not. A "
            "sentence that connects to a commentary without a claim of its own is supported, "
            "for example: "
            + connectors
            + ". A closing sentence that restates the panel's timing note, or that repeats a "
            "limit a rule's plain words state, said of that rule, is supported; one that draws a "
            "conclusion of its own is not. A sentence that only describes the INPUT itself and "
            'is true of it ("The answer shows no reviewed rule for this") is supported.',
            '- "unsupported": any part of it adds a claim, meaning, outcome or life area the '
            "INPUT does not state; restates, summarises or extends a commentary with anything "
            "its text does not say; changes a meaning or drops a limit; predicts or times an "
            "event; compares, ranks or weighs periods, rules, commentaries or indications; gives "
            "advice or a remedy; states certainty; uses a reference for something it does not "
            "stand for, or says something about a value the INPUT does not state (that two "
            "references are the same planet or sign, that a period belongs to a house lord or a "
            "kāraka beyond what the app's period sentences say, what a sign, placement or period "
            'is like or means); calls a text "owner-approved" or "approved"; presents a '
            "provisional item as reviewed or without calling it provisional; gives a reason the "
            'INPUT does not give ("this is why the answer shows a reviewed rule"); calls the '
            "view, the placements, the periods, a rule, a provisional item or the answer "
            '"context", "proof" or "a conclusion", or says "nothing beyond" it, in its own words; '
            'in a sentence about the D9, says "the 7th house" or "the 7th lord" where it could '
            "mean the D1 chart's or the D9's.",
            "",
            "Be strict: when unsure, mark the sentence unsupported. Judge meaning, not style.",
            "",
            'Coverage: each section in "sections_to_cover" is a part of the answer the person '
            'read above ("covers" says what it is). The draft must mention every one of them: '
            'at least one sentence uses one of the section\'s "refs" to say something about that '
            "section. A draft that skips a section, or names it only in passing without any of "
            "its refs, leaves out part of the answer and is rejected: list the id of each such "
            'section in "sections_skipped".',
            "",
            'Return JSON: {"sentences": [{"n": 1, "verdict": "supported", "reason": '
            '"none", "problem": ""}, ...], "sections_skipped": []} with exactly one entry per '
            'draft sentence, in order, numbered as the DRAFT numbers them ("SENTENCES" gives how '
            'many). "reason" is one of: ' + reasons + ' ("none" only for a supported '
            'sentence; "wrong_fact" for a reference used for what it does not stand for). '
            '"problem": for an unsupported sentence, the words at fault (at most twenty '
            'words); otherwise "". "sections_skipped": the id of each section of '
            '"sections_to_cover" the draft does not mention, or [] when it mentions them all.',
            "",
            "GLOSSARY (owner-approved):",
            _glossary_block(glossary),
        )
    )


# --- v8 instructions (NEXT-PANEL-FIX-2) ----------------------------------------------------------

# Example leads the v8 judge is given word for word: v7's and the lead of a reading under general
# approval, which gives its label.
EXAMPLE_LEADS_V8: Final = (*EXAMPLE_LEADS_V7, GENERAL_APPROVAL_LEAD)


def _leads(leads: Sequence[str]) -> str:
    return "; ".join(f'"{lead}"' for lead in leads)


# v8 = v7 with these passages changed (owner decision, 2026-12-12: a reading under the reviewer's
# general approval is described with its label, never as "not yet checked by the expert reviewer",
# which stays the description of a provisional item without a label, a draft shown with the toggle).
_WRITER_V8_CHANGES: Final = (
    (
        "short lead that names what it is (a reviewed rule; a reviewed timing rule; a provisional "
        "item, not yet checked by the expert reviewer)",
        "short lead that names what it is (a reviewed rule; a reviewed timing rule; a reading "
        'under general approval, an entry with a "label", marked with its "label" reference; a '
        'provisional item without a "label", not yet checked by the expert reviewer)',
    ),
    (
        'call any text "owner-approved", "approved" or "reviewed commentary" (the app labels it).',
        'call any text "owner-approved", "approved" or "reviewed commentary" (the app labels it; '
        'a reading\'s "label" reference renders its label). Never call a reading under general '
        'approval "not yet checked by the expert reviewer": that is said only of a provisional '
        'item without a "label".',
    ),
    (
        'When "provisional_items_included" is true, give each provisional item ({prov:...}) the '
        "same way, its lead calling it provisional, in this same paragraph.",
        'Give each reading under general approval (a {prov:...} entry with a "label") the same '
        "way, in this same paragraph, its lead calling it a reading under general approval and "
        'writing its "label" reference, for example: '
        + GENERAL_APPROVAL_LEAD
        + ' When "provisional_items_included" is true, give each provisional item without a '
        '"label" the same way, its lead calling it provisional, in this same paragraph.',
    ),
    (
        "(the chart factors and the D9 in the first, the rules and provisional items in the "
        "second, the periods in the third)",
        "(the chart factors and the D9 in the first, the rules, the readings under general "
        "approval and the provisional items in the second, the periods in the third)",
    ),
    (
        '- mention provisional items unless "provisional_items_included" is true.',
        '- write "provisional" unless "provisional_items_included" is true (a reading under '
        'general approval is described with its "label" reference).',
    ),
)
_JUDGE_V8_CHANGES: Final = (
    (_leads(EXAMPLE_LEADS_V7), _leads(EXAMPLE_LEADS_V8)),
    (
        '. Calling a provisional item provisional and "not yet checked by the expert reviewer" is '
        "supported (the GLOSSARY says so).",
        '. Calling a provisional item without a "label" provisional and "not yet checked by the '
        'expert reviewer" is supported (the GLOSSARY says so). A reading under general approval '
        '(its entry in "rules_shown_in_the_answer" has a "label") called a reading under general '
        'approval and marked with its "label" reference is supported (the reference renders the '
        'label the app shows with it); calling it "not yet checked by the expert reviewer" is not.',
    ),
    (
        'calls a text "owner-approved" or "approved"; presents a provisional item as reviewed or '
        "without calling it provisional;",
        'calls a text "owner-approved" or "approved"; presents a provisional item as reviewed, or '
        'one without a "label" without calling it provisional; describes a reading under general '
        'approval without its "label" reference, or as "not yet checked by the expert reviewer";',
    ),
)


def _changed(text: str, changes: Sequence[tuple[str, str]]) -> str:
    for old, new in changes:
        if text.count(old) != 1:
            raise ValueError(f"the v7 instructions no longer hold: {old[:60]!r}")
        text = text.replace(old, new)
    return text


def writer_instructions_v8(glossary: Glossary) -> str:
    """The writer's fixed instructions for input v8: v7's, with each reading under general approval
    described with its label (:data:`_WRITER_V8_CHANGES`)."""
    return _changed(writer_instructions_v7(glossary), _WRITER_V8_CHANGES)


def judge_instructions_v8(glossary: Glossary) -> str:
    """The judge's fixed instructions for input v8: v7's, with the lead of a reading under general
    approval among the examples and its label supported (:data:`_JUDGE_V8_CHANGES`)."""
    return _changed(judge_instructions_v7(glossary), _JUDGE_V8_CHANGES)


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
        },
        "sections_skipped": {"type": "array", "items": {"type": "string"}},
    },
    "required": ["sentences", "sections_skipped"],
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
    # The sections of "sections_to_cover" the draft does not mention (v4).
    sections_skipped: list[str] = Field(default_factory=list)


# --- rendering ------------------------------------------------------------------------------

_SENTENCE_START: Final = re.compile(r"(?:^|[.!?][\"”)]?)\s*$")
_YOUR: Final = re.compile(r"\b[Yy]our\s+$")
# A sentence may start with a reference ("{fact:lord10_planet} is placed in ...").
_SPLIT: Final = re.compile(r"(?<=[.!?])[\"”)]?\s+(?=[A-Z\"“({])")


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
        # "your {name:house10}" reads "your 10th house", not "your the 10th house".
        if _YOUR.search("".join(out)) and piece.startswith("the "):
            piece = piece[4:]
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
    """The draft as numbered sentences, in the reference form the writer wrote (the judge's
    unit; the judge never reads a chart value)."""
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


Segment = tuple[str, str | None]


@dataclass(frozen=True)
class CheckedView:
    """A view that passed :func:`check_view`: its rendered paragraphs and their citations, and
    (v7) each paragraph's pieces, a reviewed commentary apart with its id (else empty)."""

    paragraphs: tuple[str, ...]
    cites: tuple[tuple[str, ...], ...]
    segments: tuple[tuple[Segment, ...], ...] = ()


def _without(text: str, passages: Sequence[str]) -> str:
    for passage in sorted({item for item in passages if item}, key=len, reverse=True):
        text = text.replace(passage, " ")
    return text


# The writer labelling text as approved (the Sample 3 defect: an admitted statement introduced
# as "In plain words" and called "owner-approved wording"; owner, 2026-12-05).
_APPROVAL_LABEL: Final = re.compile(
    r"\bowner[-\s]+approved\b|\bapproved\s+(?:wording|words|plain\s+words|paraphrases?|texts?|"
    r"versions?)\b",
    re.I,
)
# A period's dates as the app renders them ("(18 Mar 2015 to 18 Mar 2031)").
_PERIOD_DATES: Final = re.compile(
    r"\(\d{1,2} [A-Z][a-z]{2} \d{4} to \d{1,2} [A-Z][a-z]{2} \d{4}(?:, [^)]*)?\)"
)
_VIEW_WORD: Final = re.compile(r"[\w'’-]+")
# The patterns of accepted samples 1, 5, 6 and 8 of the v4 gate (owner, 2026-12-05: caught without
# relying on the judge).  A rule's lead, word for word ("also" allowed), as a whole sentence right
# before its reference (Sample 1: "This is why the answer shows a reviewed rule; ...").
_RULE_LEAD_RE: Final[Mapping[str, re.Pattern[str]]] = {
    kind: re.compile(
        r"(?:^|[.!?:}])\s*The answer (?:also )?shows "
        + re.escape(lead.removeprefix("The answer shows "))
        + r"\s*$"
    )
    for kind, lead in RULE_LEADS.items()
}
# A reason of the writer's own (Sample 1's lead; "This is why it appears here").
_CAUSAL_LINK: Final = re.compile(
    r"\b(?:this|that|which|it) is why\b|\bthat's why\b|"
    r"\bwhy (?:the answer|it|the rule|this rule) (?:shows?|appears?)\b",
    re.I,
)
# A limit or conclusion of the writer's own (Samples 1, 5, 6 and 8: "Take this as context, not
# proof.", "what you read here is context, not proof", "calculated context for your chart and
# nothing beyond that", "calculated facts about your chart and not a conclusion"): only inside
# eight or more words copied from a rule's plain words or the timing note.
_OWN_LIMIT_CLAIM: Final = re.compile(
    r"\b(?:context|contextual|proofs?|prove[sn]?|conclusions?|conclusive)\b|"
    r"\bnothing (?:beyond|more|further)\b",
    re.I,
)
# A bare house or lord name, ambiguous in a sentence about the D9 (fix d).
_BARE_HOUSE_OR_LORD: Final = re.compile(r"^name:(?:house|lord)\d+$")
_D9_WORDS: Final = re.compile(r"\b(?:D9|Navamsa)\b")
# v7: a free rule lead must name what it introduces, in the writer's words just before the
# reference (back to the previous sentence reference, at most this many characters).
_LEAD_WORDS: Final[Mapping[str, re.Pattern[str]]] = {
    "reviewed rule": re.compile(r"\brules?\b", re.I),
    "reviewed timing rule": re.compile(r"\btiming rules?\b", re.I),
    "provisional item": re.compile(r"\bprovisional\b", re.I),
}
LEAD_WINDOW_CHARS: Final = 300
# v8: a reading under general approval described as not yet checked (the description of a draft).
_NOT_YET_CHECKED: Final = re.compile(
    r"\bnot\s+(?:yet\s+)?(?:been\s+)?checked\b|\bunchecked\b", re.I
)


def _lead_window(paragraph: str, position: int, refs: Mapping[str, ViewReference]) -> str:
    """The draft before ``position``, references kept: back to the end of the previous sentence
    reference in the paragraph, at most :data:`LEAD_WINDOW_CHARS` characters."""
    start = max(0, position - LEAD_WINDOW_CHARS)
    for match in REFERENCE_RE.finditer(paragraph, 0, position):
        reference = refs.get(match.group()[1:-1])
        if reference is not None and reference.form == "sentence" and match.end() <= position:
            start = max(start, match.end())
    return paragraph[start:position]


def _lead_before(paragraph: str, position: int, refs: Mapping[str, ViewReference]) -> str:
    """The writer's own words before ``position`` (:func:`_lead_window`, references blanked)."""
    return own_words(_lead_window(paragraph, position, refs))


def _segments(rendered: str, texts: Mapping[str, str]) -> tuple[Segment, ...]:
    """``rendered`` in pieces: each reviewed commentary (verbatim, with its id) apart from the
    writer's text around it; empty when the paragraph holds none."""
    found = sorted(
        (rendered.find(text), commentary_id, text)
        for commentary_id, text in texts.items()
        if text and rendered.find(text) >= 0
    )
    if not found:
        return ()
    pieces: list[Segment] = []
    position = 0
    for start, commentary_id, text in found:
        if start < position:
            continue
        before = rendered[position:start].strip()
        if before:
            pieces.append((before, None))
        pieces.append((text, commentary_id))
        position = start + len(text)
    after = rendered[position:].strip()
    if after:
        pieces.append((after, None))
    return tuple(pieces)


def statement_quotes(
    texts: Sequence[str], statements: Sequence[str], allowed: Sequence[str]
) -> list[str]:
    """Each passage of :data:`STATEMENT_QUOTE_WORDS` or more words in ``texts`` copied from an
    admitted statement and found in none of the ``allowed`` texts (the plain words, the timing
    note, the panel, the glossary): a quote of the statement."""
    quoted = _grams(statements, STATEMENT_QUOTE_WORDS) - _grams(allowed, STATEMENT_QUOTE_WORDS)
    found: list[str] = []
    for text in texts:
        tokens = list(_TOKEN.finditer(text))
        words = [token.group().lower() for token in tokens]
        start = 0
        while start <= len(words) - STATEMENT_QUOTE_WORDS:
            if tuple(words[start : start + STATEMENT_QUOTE_WORDS]) in quoted:
                end = start + STATEMENT_QUOTE_WORDS
                while (
                    end < len(words)
                    and tuple(words[end - STATEMENT_QUOTE_WORDS + 1 : end + 1]) in quoted
                ):
                    end += 1
                found.append(text[tokens[start].start() : tokens[end - 1].end()])
                start = end
            else:
                start += 1
    return found


def view_words(paragraphs: Sequence[str]) -> int:
    """The number of words of a rendered view (as the reader sees it)."""
    return sum(len(_VIEW_WORD.findall(text)) for text in paragraphs)


def view_problems(
    paragraphs: Sequence[str], view_input: AstroViewInput, glossary: Glossary
) -> tuple[list[CheckRejection], CheckedView | None]:
    """Every problem the deterministic checks find in a draft, in check order (the first is the
    rejection reason; all of them go into a rewrite request), and the rendered view when there
    is none.  Each paragraph's checks come first, then the whole view's: each rule reference and
    the area's period sentence used exactly once, every section of the answer the view receives
    referenced at least once (:meth:`AstroViewInput.sections`), a sentence reference never
    twice, a period's dates never twice, and 150 to 300 words as the reader sees it."""
    if not ASTRO_VIEW_MIN_PARAGRAPHS <= len(paragraphs) <= ASTRO_VIEW_MAX_PARAGRAPHS:
        return [CheckRejection("paragraph_count", str(len(paragraphs)))], None
    v7 = view_input.v7
    max_chars = ASTRO_VIEW_V6_PARAGRAPH_MAX_CHARS if v7 else ASTRO_VIEW_PARAGRAPH_MAX_CHARS
    commentary_texts = {c.ref: c.text for c in view_input.commentaries}
    segments_all: list[tuple[Segment, ...]] = []
    refs = view_input.by_id()
    approved = view_input.approved_texts()
    statements = view_input.statements()
    # Text a view may share eight words with besides a statement: every approved text, the
    # panel and the glossary (a statement's words found there are not a quote of it).
    allowed = [
        *approved,
        *(paragraph.text for paragraph in view_input.panel),
        *(paragraph.text for paragraph in view_input.answer_parts),
        *(entry.text for entry in glossary.entries),
    ]
    rule_kinds = {rule.ref: rule.kind for rule in view_input.rules}
    # v8: the readings under general approval (and the commentaries standing in for one), and the
    # draft items.
    general = {rule.ref for rule in view_input.rules if rule.general_approval}
    general |= {c.ref for c in view_input.commentaries if c.goes_with in general}
    drafts = {
        rule.ref
        for rule in view_input.rules
        if rule.kind == "provisional item" and not rule.general_approval
    }
    d9_refs = {
        ref
        for section in view_input.sections()
        if section.id == "d9_factors"
        for ref in section.refs
    }
    source = view_input.source_text(glossary)
    source_lower = source.lower()
    source_words = _words(source)
    vocabulary = _meaning_vocabulary()
    problems: list[CheckRejection] = []
    rendered_all: list[str] = []
    cites_all: list[tuple[str, ...]] = []
    cited_all: list[str] = []
    complete = True
    for paragraph in paragraphs:
        own = own_words(paragraph)
        if "{" in own or "}" in own:
            problems.append(CheckRejection("malformed_reference"))
            complete = False
            continue
        cited = [match.group()[1:-1] for match in REFERENCE_RE.finditer(paragraph)]
        unknown = [reference for reference in cited if reference not in refs]
        if unknown:
            problems += [CheckRejection("unknown_reference", reference) for reference in unknown]
            complete = False
            continue
        cited_all += cited
        rendered, pieces = render(paragraph, refs)
        if len(rendered) < MIN_PARAGRAPH_CHARS:
            problems.append(CheckRejection("paragraph_too_short", str(len(rendered))))
        if len(rendered) > max_chars:
            problems.append(CheckRejection("paragraph_too_long", str(len(rendered))))
        free, copies = approved_copies(own, approved)
        problems += [CheckRejection(*found) for found in literals_found(free)]
        problems += [
            CheckRejection("quotes_statement", passage)
            for passage in statement_quotes([rendered], statements, allowed)
        ]
        problems += [
            CheckRejection("approval_label", match.group())
            for match in _APPROVAL_LABEL.finditer(own)
        ]
        if v7:
            # Free leads (v7): the writer's words before a rule name what it introduces; v8: a
            # reading under general approval's give its label and never call it not yet checked.
            for match in REFERENCE_RE.finditer(paragraph):
                ref = match.group()[1:-1]
                if ref not in rule_kinds:
                    continue
                lead = _lead_window(paragraph, match.start(), refs)
                if ref in general:
                    problems += _general_approval_lead_problems(ref, lead)
                elif _LEAD_WORDS[rule_kinds[ref]].search(own_words(lead)) is None:
                    problems.append(CheckRejection("rule_not_introduced", ref))
        else:
            problems += [
                CheckRejection("rule_lead", match.group()[1:-1])
                for match in REFERENCE_RE.finditer(paragraph)
                if match.group()[1:-1] in rule_kinds
                and _RULE_LEAD_RE[rule_kinds[match.group()[1:-1]]].search(
                    paragraph[: match.start()]
                )
                is None
            ]
        problems += [
            CheckRejection("causal_link", match.group()) for match in _CAUSAL_LINK.finditer(free)
        ]
        problems += [
            CheckRejection("own_limit_claim", match.group())
            for match in _OWN_LIMIT_CLAIM.finditer(free)
        ]
        for sentence in _SPLIT.split(paragraph):
            named = references(sentence)
            about_d9 = any(
                ref in d9_refs or ref.startswith("name:d9_") for ref in named
            ) or _D9_WORDS.search(own_words(sentence))
            problems += [
                CheckRejection("ambiguous_d9_name", ref)
                for ref in named
                if about_d9 and _BARE_HOUSE_OR_LORD.match(ref)
            ]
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
        if any(
            ref.startswith("prov:") and (ref in drafts or not view_input.v8) for ref in cited
        ) and not re.search(r"\bprovisional\b", free, re.I):
            problems.append(CheckRejection("provisional_not_labelled"))
        # v8: "not yet checked" in a paragraph about a reading under general approval and no
        # draft item (where both are, each lead is checked above).
        if (
            general & set(cited)
            and not drafts & set(cited)
            and (found := _NOT_YET_CHECKED.search(free))
        ):
            problems.append(CheckRejection("general_approval_mislabelled", found.group()))
        rendered_all.append(rendered)
        cites_all.append(tuple(dict.fromkeys(cited)))
        segments_all.append(
            _segments(
                rendered,
                {
                    view_input_ref: commentary_texts[view_input_ref]
                    for view_input_ref in dict.fromkeys(cited)
                    if view_input_ref in commentary_texts
                },
            )
            if v7
            else ()
        )
    # The whole view.
    uses = {reference: cited_all.count(reference) for reference in dict.fromkeys(cited_all)}
    if complete:
        missing = [
            reference for reference in view_input.required_references() if reference not in uses
        ]
        problems += [CheckRejection("missing_reference", reference) for reference in missing]
        # Coverage (owner, 2026-12-05): every section the view receives is referenced at least
        # once (a section already reported through a missing required reference is not
        # reported twice).
        problems += [
            CheckRejection("section_not_referenced", section.id)
            for section in view_input.sections()
            if not any(reference in uses for reference in section.refs)
            and not any(reference in missing for reference in section.refs)
        ]
    problems += [
        CheckRejection("reference_repeated", reference)
        for reference, count in uses.items()
        if count > 1 and refs[reference].form == "sentence"
    ]
    dates = [match.group() for text in rendered_all for match in _PERIOD_DATES.finditer(text)]
    if len(dates) != len(set(dates)):
        problems.append(CheckRejection("dates_repeated"))
    if complete and v7:
        problems += [
            CheckRejection("commentary_misplaced", commentary.ref)
            for commentary in view_input.commentaries
            if not _commentary_in_place(paragraphs, commentary)
        ]
        # A commentary standing in for its rule (the rule's reference unused) is introduced by a
        # lead that names the rule, as the rule would be.
        for commentary in view_input.commentaries:
            if commentary.goes_with not in view_input.stood_in() or commentary.goes_with in uses:
                continue
            reference = "{" + commentary.ref + "}"
            for paragraph in paragraphs:
                position = paragraph.find(reference)
                if position < 0:
                    continue
                lead = _lead_window(paragraph, position, refs)
                if commentary.goes_with in general:
                    problems += _general_approval_lead_problems(commentary.ref, lead)
                elif _LEAD_WORDS[rule_kinds[commentary.goes_with]].search(own_words(lead)) is None:
                    problems.append(CheckRejection("rule_not_introduced", commentary.ref))
    if complete:
        words = view_words(rendered_all)
        # v7 (owner decision, 2026-12-06): with commentaries, 400 words in all, the
        # commentaries included.
        limit = MAX_VIEW_WORDS_WITH_COMMENTARIES if view_input.commentaries else MAX_VIEW_WORDS
        if words > limit:
            problems.append(CheckRejection("view_too_long", str(words)))
        elif words < MIN_VIEW_WORDS:
            problems.append(CheckRejection("view_too_short", str(words)))
    if problems:
        return problems, None
    # NEXT-MATCHING-01 (owner decision, 2026-12-12): a sentence the view would say twice (a rule's
    # plain words rendered in full beside another's, say) is shown the first time only; a
    # commentary, shown word for word, is never shortened.
    rendered_all, segments_all = said_once_in_view(rendered_all, commentary_texts, with_segments=v7)
    return [], CheckedView(tuple(rendered_all), tuple(cites_all), tuple(segments_all))


def said_once_in_view(
    paragraphs: Sequence[str], commentary_texts: Mapping[str, str], *, with_segments: bool
) -> tuple[list[str], list[tuple[Segment, ...]]]:
    """NEXT-MATCHING-01: the rendered view's paragraphs with every sentence said earlier in the
    view left out (``no_repeat.say_once``), each commentary kept whole, and (v7 and later) each
    paragraph's pieces worked out again.  A paragraph left with no sentence is dropped."""
    pieces: list[tuple[int, str, bool]] = []
    for index, paragraph in enumerate(paragraphs):
        segments = _segments(paragraph, commentary_texts) or ((paragraph, None),)
        pieces += [(index, text, commentary_id is not None) for text, commentary_id in segments]
    kept = say_once(
        [text for _, text, _ in pieces],
        protected={i for i, (_, _, protected) in enumerate(pieces) if protected},
        pattern=_SPLIT,
    )
    joined: dict[int, list[str]] = {}
    for (index, _, _), text in zip(pieces, kept, strict=True):
        joined.setdefault(index, [])
        if text:
            joined[index].append(text)
    result = [" ".join(parts) for _, parts in sorted(joined.items()) if parts]
    result = [
        paragraph if " ".join(paragraph.split()) == " ".join(text.split()) else text
        for paragraph, text in zip(
            [p for i, p in enumerate(paragraphs) if joined.get(i)], result, strict=True
        )
    ]
    worked = [
        _segments(paragraph, commentary_texts) if with_segments else () for paragraph in result
    ]
    return result, worked


def _general_approval_lead_problems(ref: str, lead: str) -> list[CheckRejection]:
    """v8: the lead of a reading under general approval (or of the commentary standing in for
    it; ``lead`` with its references) writes the label's reference, so the reader sees the label
    word for word, and never calls the reading not yet checked."""
    problems: list[CheckRejection] = []
    if "{" + GENERAL_APPROVAL_LABEL_REF + "}" not in lead:
        problems.append(CheckRejection("general_approval_not_labelled", ref))
    if (found := _NOT_YET_CHECKED.search(own_words(lead))) is not None:
        problems.append(CheckRejection("general_approval_mislabelled", found.group()))
    return problems


def _commentary_in_place(paragraphs: Sequence[str], commentary: ViewCommentary) -> bool:
    """A commentary used once is in its place: after the reference it goes with, in the same
    paragraph; a synthesis point (no ``goes_with``) anywhere but the last paragraph.  An unused
    commentary is reported as a missing reference instead."""
    reference = "{" + commentary.ref + "}"
    found = [index for index, text in enumerate(paragraphs) if reference in text]
    if not found:
        return True
    index = found[0]
    if commentary.goes_with is None:
        return index < len(paragraphs) - 1
    partner = "{" + commentary.goes_with + "}"
    if commentary.goes_with.split(":", 1)[0] in {"rule", "prov"} and not any(
        partner in text for text in paragraphs
    ):
        # Standing in for its rule (the rule's reference unused): anywhere but the last paragraph.
        return index < len(paragraphs) - 1
    text = paragraphs[index]
    return partner in text and text.index(partner) < text.index(reference)


def check_view(
    paragraphs: Sequence[str], view_input: AstroViewInput, glossary: Glossary
) -> CheckedView | CheckRejection:
    """The rendered view, or the first rejection (a reason code, and the words at fault).  The
    checks are the same as :func:`view_problems`; any one problem rejects the draft."""
    problems, checked = view_problems(paragraphs, view_input, glossary)
    if checked is None:
        return problems[0]
    return checked


def judge_rejection(
    verdicts: Sequence[JudgeVerdict],
    sentences: Sequence[str],
    skipped: Sequence[str] = (),
    sections: Sequence[str] = (),
) -> str | None:
    """The judge's rejection reason, or None when it accepted every sentence and found no
    section of ``sections`` skipped.  A verdict list that does not cover each sentence exactly
    once is itself a rejection; a skipped id that names no section of the input is ignored."""
    if [verdict.n for verdict in verdicts] != list(range(1, len(sentences) + 1)):
        return "judge_incomplete"
    for verdict in verdicts:
        if verdict.verdict == "unsupported":
            return verdict.reason if verdict.reason != "none" else "other"
    if any(section in sections for section in skipped):
        return "section_skipped"
    return None


# --- the writer -----------------------------------------------------------------------------

Outcome = Literal["accepted", "rejected", "timeout", "provider_failed", "cache_hit", "capped"]


@dataclass(frozen=True)
class AstroViewTrace:
    """One view attempt, for an observer (the gate): never logged."""

    view_input: AstroViewInput
    outcome: Outcome
    stage: Literal["input", "writer", "checks", "judge", "build", "render", ""] = ""
    reason: str | None = None
    # The words at fault (a check's match, or the judge's sentence number and note): for the
    # offline gate only, never logged or returned.
    detail: str = ""
    writer_output: str | None = None
    judge_output: str | None = None
    # The judge's unit: the draft's sentences in the reference form the writer wrote.
    sentences: tuple[str, ...] = ()
    writer_latency_ms: int = 0
    judge_latency_ms: int = 0
    view_latency_ms: int = 0
    responses: tuple[CompositionProviderResponse, ...] = ()
    view: AstrologersView | None = None
    # Each draft's check rejection (reason, words at fault); a rewrite followed each but the
    # last.  Empty when the first draft passed the checks.
    draft_rejections: tuple[tuple[str, str], ...] = ()


@dataclass(frozen=True)
class _Accepted:
    """A cached accepted draft, in the reference form the judge accepted (no chart value)."""

    paragraphs: tuple[str, ...]
    writer_latency_ms: int
    judge_latency_ms: int


class _Cache:
    """A bounded, process-local, thread-safe LRU of view outcomes by the hash of what the models
    read: an accepted draft in reference form (no chart value; rendered with each answer's own
    values), or None for a rejected input (not paid for again).  A timeout or provider failure
    is not cached."""

    def __init__(self, size: int) -> None:
        self._size = size
        self._lock = Lock()
        self._items: OrderedDict[str, _Accepted | None] = OrderedDict()

    def get(self, key: str) -> tuple[bool, _Accepted | None]:
        with self._lock:
            if key not in self._items:
                return False, None
            self._items.move_to_end(key)
            return True, self._items[key]

    def put(self, key: str, value: _Accepted | None) -> None:
        with self._lock:
            self._items[key] = value
            self._items.move_to_end(key)
            while len(self._items) > self._size:
                self._items.popitem(last=False)

    def clear(self) -> None:
        with self._lock:
            self._items.clear()


ASTRO_VIEW_CACHE: Final = _Cache(512)
_POOL: Final = ThreadPoolExecutor(max_workers=8, thread_name_prefix="astro-view")
# Past the deadline the waiting request stops waiting; a call already running finishes (its own
# timeout is the deadline) and the view is dropped as a timeout.
_GRACE_SECONDS: Final = 1.0


def _elapsed_ms(started: float) -> int:
    return int((time.monotonic() - started) * 1000)


def _failure(error: Exception) -> str:
    """A provider failure as a category and an HTTP status only (never the message)."""
    category = getattr(error, "category", None) or type(error).__name__
    status = getattr(error, "http_status_code", None)
    return f"{category}:{status}" if status is not None else str(category)


@dataclass
class _Attempt:
    """What one attempt produced so far (filled by the worker thread)."""

    stage: Literal["input", "writer", "checks", "judge", "build", "render", ""] = ""
    reason: str | None = None
    detail: str = ""
    writer_output: str | None = None
    judge_output: str | None = None
    sentences: tuple[str, ...] = ()
    writer_latency_ms: int = 0
    judge_latency_ms: int = 0
    responses: list[CompositionProviderResponse] = field(default_factory=list)
    view: AstrologersView | None = None
    accepted: tuple[str, ...] = ()
    failed: bool = False
    timed_out: bool = False
    # Each draft's check rejection, in order (a rewrite follows each but the last).
    draft_rejections: list[tuple[str, str]] = field(default_factory=list)


class PendingView:
    """One answer's view: ready at once (a cache hit) or being written in the background.
    :meth:`result` and :meth:`wait` never raise and wait at most until the deadline."""

    def __init__(
        self,
        *,
        future: "Future[AstrologersView | None] | None" = None,
        view: AstrologersView | None = None,
        started: float = 0.0,
        deadline: float = 0.0,
    ) -> None:
        self._future = future
        self._view = view
        self._until = started + deadline + _GRACE_SECONDS

    def _remaining(self) -> float:
        return max(0.0, self._until - time.monotonic())

    def result(self) -> AstrologersView | None:
        if self._future is None:
            return self._view
        try:
            return self._future.result(timeout=self._remaining())
        except Exception:  # noqa: BLE001 - a timeout or any failure: no view
            return None

    async def wait(self) -> AstrologersView | None:
        """As :meth:`result`, without holding a thread while the view is written."""
        if self._future is None:
            return self._view
        try:
            return await asyncio.wait_for(
                asyncio.shield(asyncio.wrap_future(self._future)), timeout=self._remaining()
            )
        except Exception:  # noqa: BLE001 - a timeout or any failure: no view
            return None


class _Tickets:
    """Single-use tickets for pending views, process-local, bounded, each kept at most
    :data:`TICKET_TTL_SECONDS`.  A ticket is 32 random URL-safe characters (192 bits); it is
    never logged."""

    def __init__(self, ttl_seconds: float = TICKET_TTL_SECONDS, size: int = MAX_TICKETS) -> None:
        self._ttl = ttl_seconds
        self._size = size
        self._lock = Lock()
        self._items: OrderedDict[str, tuple[float, PendingView]] = OrderedDict()

    def issue(self, pending: PendingView) -> str:
        ticket = secrets.token_urlsafe(24)
        now = time.monotonic()
        with self._lock:
            self._expire(now)
            self._items[ticket] = (now, pending)
            while len(self._items) > self._size:
                self._items.popitem(last=False)
        return ticket

    def take(self, ticket: str) -> PendingView | None:
        """The pending view, once; None for an unknown, used or expired ticket."""
        if TICKET_RE.fullmatch(ticket) is None:
            return None
        with self._lock:
            self._expire(time.monotonic())
            item = self._items.pop(ticket, None)
        return None if item is None else item[1]

    def __len__(self) -> int:
        with self._lock:
            self._expire(time.monotonic())
            return len(self._items)

    def _expire(self, now: float) -> None:
        while self._items:
            ticket, (issued, _pending) = next(iter(self._items.items()))
            if now - issued <= self._ttl:
                return
            del self._items[ticket]


class AstroViewWriter:
    """Writes, checks and judges one view per answer and returns it, or None.  Never raises: a
    timeout, a provider failure, invalid output, a failed check or a judge rejection all leave
    the answer with its panel only (counted, logged by code).

    :meth:`start` returns at once with a ticket (the work runs in the background; the answer
    never waits); :meth:`take` hands the pending view to the one request that fetches it;
    :meth:`view` waits for it (the gate and tests)."""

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
        tickets: _Tickets | None = None,
    ) -> None:
        self._writer = writer
        self._judge = judge
        self._provider_id = provider_id
        self._writer_model = writer_model
        self._judge_model = judge_model
        self._glossary = glossary or active_glossary()
        self._writer_instructions = writer_instructions(self._glossary)
        self._judge_instructions = judge_instructions(self._glossary)
        # NEXT-COMMENTARY-01: the instructions for each input version (v7 only once the reviewer
        # has approved a commentary; until then every input is v5).
        self._instructions: dict[str, tuple[str, str]] = {
            INPUT_VERSION: (self._writer_instructions, self._judge_instructions),
            INPUT_VERSION_V7: (
                writer_instructions_v7(self._glossary),
                judge_instructions_v7(self._glossary),
            ),
            # NEXT-PANEL-FIX-2: v8 whenever a commentary is unlocked or a reading under general
            # approval is shown.
            INPUT_VERSION_V8: (
                writer_instructions_v8(self._glossary),
                judge_instructions_v8(self._glossary),
            ),
        }
        self._deadline = deadline_seconds
        self._cache = cache
        self._usage = usage
        self._observer = observer
        self._tickets = tickets or _Tickets()

    @property
    def glossary(self) -> Glossary:
        return self._glossary

    @property
    def writer_model(self) -> str:
        return self._writer_model

    @property
    def judge_model(self) -> str:
        return self._judge_model

    @property
    def pending_tickets(self) -> int:
        return len(self._tickets)

    def _key(self, view_input: AstroViewInput) -> str:
        writer, judge = self._instructions[view_input.input_version]
        writer_version, judge_version, checks_version = VERSIONS[view_input.input_version]
        parts = (
            view_input.payload_sha256(),
            hashlib.sha256(writer.encode()).hexdigest(),
            hashlib.sha256(judge.encode()).hexdigest(),
            writer_version,
            judge_version,
            checks_version,
            self._provider_id,
            self._writer_model,
            self._judge_model,
        )
        return hashlib.sha256("|".join(parts).encode()).hexdigest()

    def start(self, view_input: AstroViewInput) -> str | None:
        """A ticket for this answer's view, at once; None when no view will come (a cached
        rejection, or the daily call cap).  Never raises."""
        try:
            pending = self._begin(view_input)
        except Exception:  # noqa: BLE001 - the answer is never held up by the view
            _LOGGER.warning("astro_view_start_failed")
            return None
        if pending is None:
            return None
        return self._tickets.issue(pending)

    def take(self, ticket: str) -> PendingView | None:
        """The pending view for ``ticket``, once (single use)."""
        return self._tickets.take(ticket)

    def view(self, view_input: AstroViewInput) -> AstrologersView | None:
        """Write (or take from the cache) and wait for the view; None when there is none."""
        pending = self._begin(view_input)
        return None if pending is None else pending.result()

    def _begin(self, view_input: AstroViewInput) -> PendingView | None:
        key = self._key(view_input)
        if self._cache is not None:
            hit, cached = self._cache.get(key)
            if hit:
                if self._usage is not None:
                    self._usage.record_cache_hit()
                view = self._from_cache(view_input, cached) if cached is not None else None
                self._trace(AstroViewTrace(view_input, "cache_hit", view=view))
                return None if view is None else PendingView(view=view)
        if self._usage is not None and not self._usage.try_start_view():
            self._trace(AstroViewTrace(view_input, "capped"))
            return None
        started = time.monotonic()
        future = _POOL.submit(self._run, view_input, key, started)
        return PendingView(future=future, started=started, deadline=self._deadline)

    def _from_cache(self, view_input: AstroViewInput, cached: _Accepted) -> AstrologersView | None:
        """A cached draft rendered with this answer's own values (the same deterministic checks
        again: a value of another length could break a paragraph's length limit)."""
        problems, checked = view_problems(cached.paragraphs, view_input, self._glossary)
        if checked is None:
            _LOGGER.warning("astro_view_rejected reason=render:%s latency_ms=0", problems[0].reason)
            return None
        view = self._build(view_input, checked, cached.writer_latency_ms, cached.judge_latency_ms)
        return None if view is None else view.model_copy(update={"cached": True})

    def _build(
        self, view_input: AstroViewInput, checked: CheckedView, writer_ms: int, judge_ms: int
    ) -> AstrologersView | None:
        writer_version, judge_version, checks_version = VERSIONS[view_input.input_version]
        cited = {ref for cites in checked.cites for ref in cites}
        shown = tuple(
            ShownCommentary(
                commentary_id=commentary.commentary_id,
                commentary_version=commentary.commentary_version,
                label=commentary.label,
                reviewer=commentary.reviewer,
                sources=commentary.sources,
            )
            for commentary in view_input.commentaries
            if commentary.ref in cited
        )
        ids = {c.ref: c.commentary_id for c in view_input.commentaries}
        segments = checked.segments or tuple(() for _ in checked.paragraphs)
        try:
            return AstrologersView(
                input_version=view_input.input_version,
                writer_prompt_version=writer_version,
                judge_prompt_version=judge_version,
                checks_version=checks_version,
                provider_id=self._provider_id,
                writer_model=self._writer_model,
                judge_model=self._judge_model,
                input_sha256=view_input.payload_sha256(),
                # NEXT-PANEL-FIX-2: a draft item only (the web hides such a view while the toggle
                # is off); a reading under general approval is shown by default.
                mentions_provisional=view_input.include_provisional
                and any(
                    rule.kind == "provisional item" and not rule.general_approval
                    for rule in view_input.rules
                ),
                writer_latency_ms=writer_ms,
                judge_latency_ms=judge_ms,
                paragraphs=tuple(
                    AstroViewParagraph(
                        text=text,
                        cites=cites,
                        segments=tuple(
                            AstroViewSegment(text=piece, commentary=ids.get(ref) if ref else None)
                            for piece, ref in pieces
                        ),
                    )
                    for text, cites, pieces in zip(
                        checked.paragraphs, checked.cites, segments, strict=True
                    )
                ),
                commentaries=shown,
                commentary_release=view_input.commentary_release if shown else None,
            )
        except ValidationError:
            return None

    # The worker (background): writer -> checks -> judge -> build, then the outcome is counted,
    # logged and cached here, whether or not anyone still waits for it.
    def _run(self, view_input: AstroViewInput, key: str, started: float) -> AstrologersView | None:
        attempt = _Attempt()
        try:
            self._produce(view_input, attempt, started)
        except Exception:  # noqa: BLE001 - never raise: the panel is shown without a view
            attempt.failed = True
        latency = _elapsed_ms(started)
        if attempt.failed:
            if self._usage is not None:
                self._usage.record_view("provider_failed", latency_ms=latency)
            _LOGGER.warning(
                "astro_view_provider_failed stage=%s reason=%s latency_ms=%d",
                attempt.stage,
                attempt.reason or "unknown",
                latency,
            )
            self._finish(view_input, attempt, "provider_failed", latency)
            return None
        if attempt.timed_out or latency > self._deadline * 1000:
            if self._usage is not None:
                self._usage.record_view("timeout", latency_ms=latency)
            _LOGGER.warning("astro_view_timeout latency_ms=%d", latency)
            attempt.view = None
            self._finish(view_input, attempt, "timeout", latency)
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
        self._remember(
            key, _Accepted(attempt.accepted, attempt.writer_latency_ms, attempt.judge_latency_ms)
        )
        self._finish(view_input, attempt, "accepted", latency)
        return attempt.view

    def _past_deadline(self, started: float) -> bool:
        return time.monotonic() - started > self._deadline

    def _produce(self, view_input: AstroViewInput, attempt: _Attempt, started: float) -> None:
        payload = view_input.payload()
        # Defence in depth (owner decision, 2026-12-05): nothing is sent if a chart value is in
        # what the models would read.
        attempt.stage = "input"
        if view_input.values_in(json.dumps(payload, ensure_ascii=False)):
            attempt.reason = "payload_holds_a_chart_value"
            return
        request: dict[str, object] = {"INPUT": payload}
        checked: CheckedView | None = None
        paragraphs: list[str] = []
        writer_instructions_text, judge_instructions_text = self._instructions[
            view_input.input_version
        ]
        hints = (
            _REWRITE_HINTS_V8
            if view_input.v8
            else _REWRITE_HINTS_V7
            if view_input.v7
            else _REWRITE_HINTS
        )
        for draft in range(MAX_REWRITES + 1):
            if self._past_deadline(started):
                attempt.timed_out = True
                return
            attempt.stage = "writer"
            if draft and self._usage is not None:
                self._usage.record_rewrite_start()
            call_started = time.monotonic()
            try:
                response = self._writer.complete(
                    CompositionProviderRequest(
                        system_instructions=writer_instructions_text,
                        user_payload_json=json.dumps(request, ensure_ascii=False),
                        output_json_schema=WRITER_SCHEMA,
                    )
                )
            except Exception as error:  # noqa: BLE001 - any provider error drops the view
                attempt.writer_latency_ms += _elapsed_ms(call_started)
                attempt.failed = True
                attempt.reason = _failure(error)
                return
            latency = _elapsed_ms(call_started)
            attempt.writer_latency_ms += latency
            attempt.responses.append(response)
            attempt.writer_output = response.output_json
            if self._usage is not None:
                self._usage.record_call("writer", self._writer_model, response, latency)
            attempt.stage = "checks"
            problems: list[CheckRejection]
            try:
                paragraphs = _WriterOutput.model_validate_json(response.output_json).paragraphs
            except ValidationError:
                paragraphs = []
                problems, result = [CheckRejection("invalid_output")], None
            else:
                problems, result = view_problems(paragraphs, view_input, self._glossary)
            if result is not None:
                checked = result
                break
            first = problems[0]
            attempt.draft_rejections.append((first.reason, first.detail))
            attempt.reason, attempt.detail = first.reason, first.detail
            # Told every problem and the words at fault: the writer's own words only (a
            # rendered length is left out: it depends on the chart's values).
            listed = list(
                dict.fromkeys(
                    f"{problem.reason}: {hints.get(problem.reason, 'fix it')}"
                    + (
                        f' (at fault: "{problem.detail}")'
                        if problem.detail and problem.reason not in _RENDERED_DETAILS
                        else ""
                    )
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
        sentences = split_sentences(paragraphs)
        attempt.sentences = tuple(sentences)
        if self._past_deadline(started):
            attempt.timed_out = True
            return
        attempt.stage = "judge"
        if self._usage is not None:
            self._usage.record_judge_start()
        call_started = time.monotonic()
        try:
            response = self._judge.complete(
                CompositionProviderRequest(
                    system_instructions=judge_instructions_text,
                    user_payload_json=json.dumps(
                        {
                            "INPUT": payload,
                            "SENTENCES": len(sentences),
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
        except Exception as error:  # noqa: BLE001 - any provider error drops the view
            attempt.judge_latency_ms = _elapsed_ms(call_started)
            attempt.failed = True
            attempt.reason = _failure(error)
            return
        attempt.judge_latency_ms = _elapsed_ms(call_started)
        attempt.responses.append(response)
        attempt.judge_output = response.output_json
        if self._usage is not None:
            self._usage.record_call("judge", self._judge_model, response, attempt.judge_latency_ms)
        try:
            judged = _JudgeOutput.model_validate_json(response.output_json)
        except ValidationError:
            attempt.reason = "invalid_output"
            return
        verdicts = judged.sentences
        rejection = judge_rejection(
            verdicts,
            sentences,
            judged.sections_skipped,
            [section.id for section in view_input.sections()],
        )
        if rejection is not None:
            attempt.reason = rejection
            attempt.detail = "; ".join(
                [
                    f"{verdict.n}: {verdict.problem}"
                    for verdict in verdicts
                    if verdict.verdict == "unsupported"
                ]
                + [f"skipped: {section}" for section in judged.sections_skipped]
            )
            return
        attempt.stage = "build"
        attempt.view = self._build(
            view_input, checked, attempt.writer_latency_ms, attempt.judge_latency_ms
        )
        if attempt.view is None:
            attempt.reason = "view_not_built"
            return
        attempt.accepted = tuple(paragraphs)

    def _remember(self, key: str, value: _Accepted | None) -> None:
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
            try:
                self._observer(trace)
            except Exception:  # noqa: BLE001 - an observer never breaks a view
                _LOGGER.warning("astro_view_observer_failed")
