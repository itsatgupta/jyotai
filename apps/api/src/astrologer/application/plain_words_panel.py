"""NEXT-PLAINWORDS-01: the deterministic "In plain words" panel (no language model at runtime).

Design: ``docs/review/pre-approved-plain-words.md``.  Under every domain answer the panel
explains, from code and fixed templates only, what the answer already contains:

1. **How the chart facts are worked out**: the Lagna, then for each house the answer is about
   its sign, the sign's ruler (the house lord) and where that lord is placed; then the
   domain's kārakas the answer names.  Each step is stated once: the Lagna is never restated
   as "your 1st house", a planet's placement is given once even when it rules two houses or is
   also a kāraka.
2. **The Dasha walkthrough**: the Moon's birth nakshatra and its lord, which Mahadasha the
   Vimshottari sequence began with, the fixed order, the Mahadasha and Antardasha running on
   the answer's date, and the other periods the answer names, each with its dates.
3. **Commentaries** (NEXT-TIMING-FIX, owner decision of 2026-12-11; Career and Marriage): at most
   two of the astrologer's commentaries written in advance (``knowledge.commentary``) whose
   situation the code finds in the chart, each verbatim with its label, chosen exactly as the
   Astrologer's view chooses them (``application.commentary_selection``).  Fixed texts: no
   language model, and no text written at runtime.
4. **Rules in plain words**: for each reviewed or timing rule the answer shows whose
   paraphrase the project owner approved, the admitted text verbatim, then the paraphrase
   with its label ("owner-approved, not independently certified").  A rule without an
   approved paraphrase gets nothing.
5. **Terms**: at most three glossary entries, the domain's own terms first (the house lord,
   the kāraka, the D9 for marriage), then the answer's Dasha and rule terms, then generic ones.
6. **A timing note** in plain words (never a status code such as "NO_MATCH").
7. **Provisional items**: each provisional rule (and Career timing reading) the answer shows
   with an approved paraphrase, with its own badge.  NEXT-GENERAL-APPROVAL: one the reviewer's
   general approval covers is explained by default under the general-approval label, a DRAFT
   one only with the beta toggle;
   and the timing note says what the Career timing readings under general approval are.

NEXT-PANEL-FIX-2 (owner decision, 2026-12-12; template v5): when two or more of the paraphrases a
panel shows end with the same closing sentence (two owner-approved Wealth paraphrases end "This is
what the text says."), that sentence is rendered only after the last of them
(:func:`shared_closings`).  No approved text is changed: an earlier paraphrase is shown without
its closing sentence, which the last one then states for both.  The Astrologer's view's reference
form keeps each paraphrase whole.

NEXT-MATCHING-01 (owner decision, 2026-12-12; template v6): after that, any sentence the panel would
say twice is shown only the first time (:func:`said_once`; the P5a and P5b plain words share two
middle sentences).  No record is changed and a commentary is never shortened.

Every value (sign, planet, house, nakshatra, date) comes from the calculated chart, the Dasha
engine or the finished answer; nothing is interpreted.  The panel fills the same
``PlainWordsExplanation`` contract as the live explainer, with model "none".

NEXT-ASTRO-VIEW-01 (owner decision, 2026-12-05): :meth:`PlainWordsPanel.build_with_view_form`
also returns the panel as the Astrologer's view's models read it (:class:`PanelViewForm`): the
walkthroughs with every chart value (the Lagna sign, house signs, house lords, placements, the
kārakas' placements, the birth nakshatra and its lord, the first Mahadasha, the answer's date
and every period with its dates) replaced by its reference id (``{fact:lagna_sign}``), each with
a fixed, value-free role; the app keeps the values and renders them.  The reference form never
says what the values imply either: each sentence about a house lord or a kāraka has one fixed
shape (no "as well", no placement left out because it was stated before), and it covers only the
houses the app reads for the area (houses the answer names only through a lord stay out).  The
panel the reader sees is unchanged.
"""

import hashlib
import re
from collections.abc import Collection, Mapping, Sequence
from dataclasses import dataclass, field
from datetime import datetime, timedelta
from typing import Final

from astrologer.application.commentary_selection import (
    placed_commentaries,
    shown_provisional_rules,
)
from astrologer.application.domain_pipeline import DomainConfig
from astrologer.application.plain_words_input import (
    build_plain_words_packet,
    shown_provisional_items,
)
from astrologer.astrology.chart import Chart, ChartPlanet
from astrologer.astrology.dasha import DashaChain, DashaLord, lord_for_nakshatra
from astrologer.composition.models import (
    DETERMINISTIC_EXPLAINER_VERSION,
    DETERMINISTIC_TEMPLATE_VERSION,
    SHOWN_BY_DEFAULT,
    DetailedComposedAnswer,
    PlainWordsExplanation,
    PlainWordsParagraph,
    ProvisionalInterpretation,
    ShownCommentary,
)
from astrologer.composition.no_repeat import say_once
from astrologer.composition.plain_words import PlainWordsPacket, _alias_in, lord_houses
from astrologer.knowledge.commentary import (
    CommentaryContext,
    CommentaryLibrary,
    SelectedCommentary,
)
from astrologer.knowledge.gentle_wordings import wording_release
from astrologer.knowledge.glossary import Glossary, GlossaryEntry, active_glossary
from astrologer.knowledge.plain_words_paraphrases import (
    ParaphraseCorpus,
    ParaphraseRecord,
    active_paraphrase_corpus,
    approved_paraphrases,
    statement_sha256,
)
from astrologer.knowledge.plain_words_paraphrases import _sentences as _paraphrase_sentences
from astrologer.knowledge.reviewer_identity import REVIEWER_NAME

PANEL_PROVIDER_ID: Final = "jyotai-deterministic"
MAX_TERMS: Final = 3

# Glossary entries by relevance: the domain's own terms first, then the answer's Dasha and
# rule terms, then generic method terms.  An entry is chosen only when the answer or the
# panel's walkthrough uses its term.
_DOMAIN_TERMS: Final[Mapping[str, tuple[str, ...]]] = {
    "career": ("house_lord",),
    "marriage": ("house_lord", "karaka", "d9", "vargottama"),
    "wealth": ("house_lord", "karaka"),
    "property": ("house_lord", "karaka"),
    "children": ("house_lord", "karaka"),
    "education": ("house_lord", "karaka"),
}
_OTHER_DOMAIN_TERMS: Final = ("house_lord", "reviewed_rule")
_ANSWER_TERMS: Final = (
    "mahadasha",
    "antardasha",
    "reviewed_rule",
    "dignity",
    "period_themes",
    "primary_secondary",
    "calculated_link",
    "provisional",
    "d9",
    "vargottama",
    "aspect",
    "retrograde",
)
_GENERIC_TERMS: Final = (
    "lagna",
    "house",
    "placement",
    "nakshatra",
    "vimshottari",
    "d1",
    "sidereal_lahiri",
)
# Never chosen: "calculated_fact" (until glossary v2 it spoke of "the AI that writes this
# explanation"; reworded on the owner's instruction, NEXT-PLAINWORDS-02, and kept out of the
# panel until the owner approves the glossary and decides) and "no_date_or_ranking" (said by the
# timing note itself).
_NOT_IN_PANEL: Final = frozenset({"calculated_fact", "no_date_or_ranking"})

# How a domain is named in the timing note.
_DOMAIN_NAMES: Final[Mapping[str, str]] = {
    "general": "an overall reading",
    "travel": "residence away from the birthplace",
    "friends": "friendships",
}
_FIXED_ORDER: Final = ", ".join(lord.value.title() for lord in DashaLord)

# Fixed texts (owner sign-off: docs/review/plain-words-review.md, "Panel texts").
LAGNA_SENTENCE: Final = (
    "Your Lagna, the sign rising in the east at your birth, is {lagna}; your houses are "
    "counted from it, one whole sign per house."
)
DASHA_START_SENTENCE: Final = (
    "Your Dasha periods start from the Moon: at your birth it was in {nakshatra} nakshatra, "
    "whose lord is {lord}, so your Vimshottari sequence began with the {first} Mahadasha."
)
DASHA_ORDER_SENTENCE: Final = (
    f"The Mahadashas then follow a fixed order, {_FIXED_ORDER}, and the order repeats; "
    "inside each Mahadasha the Antardashas follow the same order, starting with the "
    "Mahadasha's own planet."
)
RUNNING_SENTENCE: Final = (
    "On {date}, the date of this answer, {mahadasha} is running, and inside it {antardasha}."
)
# Part C, C14-C16 (owner's change, 2026-12-04): the paraphrase line no longer quotes the
# statement, which the answer shows just above (template v2; v1 read 'The reviewed rule above
# reads: "{statement}" In plain words ({label}): {text}').
RULE_LEAD: Final = "In plain words, the reviewed rule above means ({label}): {text}"
TIMING_RULE_LEAD: Final = "In plain words, the reviewed timing rule above means ({label}): {text}"
PROVISIONAL_LEAD: Final = "In plain words, the provisional item above means ({label}): {text}"
# NEXT-GENERAL-APPROVAL (the owner asked for the panel to follow the answers, 2026-12-11; these two
# wordings await the owner's sign-off as Part C, C25 and C26).  ``{label}`` is the paraphrase's own
# label, not the reading's: the reading's is the paragraph's badge.
GENERAL_APPROVAL_LEAD: Final = (
    "In plain words, the reading above under general approval means ({label}): {text}"
)
# NEXT-V11-REVIEWED: the same two wordings for the readings the reviewer approved.
REVIEWED_LEAD: Final = (
    "In plain words, the reading above reviewed by Pandit Shastri means ({label}): {text}"
)
REVIEWED_TIMING_NOTE: Final = (
    "The dates of the timing readings shown are those of the calculated Dasha periods, not the "
    "dates of events."
)
GENERAL_APPROVAL_TIMING_NOTE: Final = (
    "The timing readings shown under general approval have not been reviewed one by one yet. "
    "Their dates are those of the calculated Dasha periods, not the dates of events."
)
TIMING_NOTES: Final[Mapping[str, str]] = {
    "comparison": (
        "JyotAI has no reviewed method for ranking periods, so the two years are set side by "
        "side and neither is put above the other. The Dasha dates shown are calculated "
        "periods, not dates of events."
    ),
    "MATCH": (
        "A reviewed timing rule matches your chart for the period shown above. Its dates are "
        "those of the calculated Dasha period the rule applies to, not the date of an event."
    ),
    "NO_MATCH": (
        "No reviewed timing rule matches your chart for this period, so the answer gives no "
        "date for an event. The Dasha dates shown are calculated periods, not dates of events."
    ),
    "UNKNOWN": (
        "The reviewed timing rules could not be checked from the chart facts available, so "
        "the answer gives no date for an event."
    ),
    "UNSUPPORTED": (
        "No reviewed method answers this kind of timing question, so the answer gives no date "
        "for an event."
    ),
    "natal": (
        "This answer reads your birth chart, not a period of time, so it gives no date. "
        "JyotAI gives a date only when a reviewed timing rule matches your chart."
    ),
    "domain_periods": (
        "No reviewed timing rule exists for {domain} yet, so the answer gives no date. The "
        "Dasha dates shown are calculated periods, not dates of events."
    ),
    "domain_natal": (
        "This answer reads your birth chart, not a period of time, so it gives no date. No "
        "reviewed timing rule exists for {domain} yet."
    ),
}


def _title(value: str) -> str:
    return value.replace("_", " ").title()


def _ordinal(number: int) -> str:
    suffix = (
        "th" if 10 <= number % 100 <= 20 else {1: "st", 2: "nd", 3: "rd"}.get(number % 10, "th")
    )
    return f"{number}{suffix}"


def _planet(name: str) -> str:
    """ "Jupiter"; "the Sun" and "the Moon" (a sentence start is capitalised by the caller)."""
    title = _title(name)
    return f"the {title}" if name in {"sun", "moon"} else title


def _capital(text: str) -> str:
    return text[:1].upper() + text[1:]


def _date(value: datetime) -> str:
    return f"{value.day} {value.strftime('%b %Y')}"


def _join(items: Sequence[str]) -> str:
    if len(items) <= 1:
        return "".join(items)
    return "; ".join(items[:-1]) + "; and " + items[-1]


@dataclass(frozen=True)
class PanelValue:
    """NEXT-ASTRO-VIEW-01: one chart value of the panel.  The view's models see ``id`` and
    ``role`` only (a role holds no value: no sign, planet, nakshatra, house position, date or
    digit); the app renders ``text`` in its place.  ``form``: how the reference reads."""

    id: str
    role: str
    text: str
    form: str = "noun phrase"

    @property
    def ref(self) -> str:
        return "{" + self.id + "}"


@dataclass(frozen=True)
class PanelViewParagraph:
    topic: str
    text: str
    provisional: bool = False


@dataclass(frozen=True)
class PanelViewForm:
    """The panel as the Astrologer's view's models read it: each paragraph the reader sees,
    with every chart value replaced by its reference id, and the values (kept in the app)."""

    paragraphs: tuple[PanelViewParagraph, ...]
    values: tuple[PanelValue, ...]


@dataclass
class _Paragraph:
    """Sentences and their citations, collected while a paragraph is written, and the
    paragraph's reference form for the Astrologer's view (``views``; a fixed sentence reads the
    same in both)."""

    sentences: list[str] = field(default_factory=list)
    cites: list[str] = field(default_factory=list)
    fact_ids: list[str] = field(default_factory=list)
    views: list[str] = field(default_factory=list)
    values: dict[str, PanelValue] = field(default_factory=dict)

    def add(
        self,
        sentence: str,
        cites: Sequence[str] = (),
        fact_ids: Sequence[str] = (),
        *,
        view: str | None = None,
        values: Sequence[PanelValue] = (),
    ) -> None:
        """Add a sentence the reader sees; ``view`` is its reference form ("" leaves it out of
        the view form; None: the sentence holds no chart value and reads the same)."""
        self.sentences.append(sentence)
        self.cites.extend(cites)
        self.fact_ids.extend(fact_ids)
        self.view(sentence if view is None else view, values)

    def view(self, sentence: str, values: Sequence[PanelValue] = ()) -> None:
        """Add a sentence to the reference form only."""
        if sentence:
            self.views.append(sentence)
            for value in values:
                self.values.setdefault(value.id, value)

    def build(self, topic: str) -> PlainWordsParagraph:
        return PlainWordsParagraph.model_validate(
            {
                "topic": topic,
                "text": " ".join(self.sentences),
                "cites": tuple(dict.fromkeys(self.cites)),
                "fact_ids": tuple(dict.fromkeys(self.fact_ids)),
            }
        )

    def view_form(self, topic: str) -> PanelViewParagraph:
        return PanelViewParagraph(topic=topic, text=" ".join(self.views))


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


class PlainWordsPanel:
    """Builds the deterministic panel; loads the glossary and the approved paraphrases once.
    ``commentary``: the library its commentaries come from (the app's; None: no commentary)."""

    def __init__(
        self,
        glossary: Glossary | None = None,
        paraphrases: ParaphraseCorpus | None = None,
        commentary: CommentaryLibrary | None = None,
    ) -> None:
        self._glossary = glossary or active_glossary()
        self._commentary = commentary
        self._corpus = paraphrases or active_paraphrase_corpus()
        self._approved = approved_paraphrases(self._corpus)

    @property
    def glossary(self) -> Glossary:
        return self._glossary

    @property
    def corpus(self) -> ParaphraseCorpus:
        return self._corpus

    @property
    def approved_count(self) -> int:
        return len(self._approved)

    @property
    def approved(self) -> Mapping[str, ParaphraseRecord]:
        """The owner-approved paraphrases by statement SHA-256 (NEXT-ASTRO-VIEW-01: the
        Astrologer's view reads them too)."""
        return self._approved

    @property
    def commentary(self) -> CommentaryLibrary | None:
        """The library its commentaries come from (NEXT-V150: the readings section reads it)."""
        return self._commentary

    @property
    def shows_commentaries(self) -> bool:
        """True when a commentary can appear: the caller then passes ``context``."""
        return self._commentary is not None and self._commentary.active

    def build(
        self,
        answer: DetailedComposedAnswer,
        *,
        chart: Chart,
        facts: Mapping[str, object],
        domain: str,
        config: DomainConfig | None,
        include_provisional: bool,
        active_dasha: DashaChain | None,
        as_of: datetime,
        context: CommentaryContext | None = None,
    ) -> PlainWordsExplanation | None:
        """The panel for a finished domain answer, or None when the answer has nothing to
        explain (no sentence at all)."""
        built = self.build_with_view_form(
            answer,
            chart=chart,
            facts=facts,
            domain=domain,
            config=config,
            include_provisional=include_provisional,
            active_dasha=active_dasha,
            as_of=as_of,
            context=context,
        )
        return None if built is None else built[0]

    def build_with_view_form(
        self,
        answer: DetailedComposedAnswer,
        *,
        chart: Chart,
        facts: Mapping[str, object],
        domain: str,
        config: DomainConfig | None,
        include_provisional: bool,
        active_dasha: DashaChain | None,
        as_of: datetime,
        context: CommentaryContext | None = None,
    ) -> tuple[PlainWordsExplanation, PanelViewForm] | None:
        """The panel (as :meth:`build`) and its reference form for the Astrologer's view.
        ``context``: what the commentary conditions read for this answer (None: no commentary)."""
        packet = build_plain_words_packet(
            answer,
            chart=chart,
            facts=facts,
            domain=domain,
            config=config,
            include_provisional=include_provisional,
            glossary=self._glossary,
        )
        if packet is None:
            return None
        # NEXT-VARGAS-01: the answer's divisional facts (Wealth D2, Property D4, Children D7,
        # Education D24) have their own walkthrough (``application.vargas``); the panel neither
        # explains them nor picks a glossary term from them (its "vargottama" entry is the D9's).
        answer_text = " ".join(
            item.text
            for item in packet.items
            if item.kind != "gloss" and item.label != "varga_factors"
        )
        derivation_parts = _derivation(chart, facts, config, answer_text, domain)
        dasha_parts = _dasha(chart, packet, active_dasha, as_of)
        walkthroughs = [
            ("derivation", derivation_parts),
            *([("dasha", dasha_parts)] if dasha_parts is not None else []),
        ]
        paragraphs = [parts.build(topic) for topic, parts in walkthroughs]
        paragraphs += self._rules(answer)
        shown_items = shown_provisional_items(answer, include_provisional)
        shown_text = " ".join((answer_text, *(item.statement for item in shown_items)))
        panel_text = " ".join(paragraph.text for paragraph in paragraphs)
        # "Reviewed rule" only when the answer shows one ("No reviewed interpretation is shown"
        # also says "reviewed"); "Provisional" (an item shown only with the toggle) only when a
        # DRAFT item is shown.
        shows_rule = bool(answer.evidence) or (
            answer.timing is not None and answer.timing.status == "MATCH"
        )
        shows_provisional = any(item.approval == "DRAFT" for item in shown_items)
        skip = {
            *(() if shows_rule else ("reviewed_rule",)),
            *(() if shows_provisional else ("provisional",)),
        }
        paragraphs += self._terms(domain, shown_text, panel_text, skip)
        readings = {item.approval for item in shown_items if item.kind == "timing"}
        paragraphs.append(_timing_note(answer, domain, packet, readings=readings))
        paragraphs += self._provisional(shown_items)
        # NEXT-TIMING-FIX: chosen and placed last, so that nothing above (the terms, the rules,
        # the view's reference form) reads them.
        commentaries = self._commentaries(
            answer,
            context,
            include_provisional=include_provisional,
            periods_shown=dasha_parts is not None and active_dasha is not None,
        )
        digest = hashlib.sha256(
            "|".join(
                (
                    packet.content_sha256(),
                    self._corpus.content_sha256(),
                    DETERMINISTIC_TEMPLATE_VERSION,
                    *(item.record.model_dump_json() for item in commentaries),
                )
            ).encode()
        ).hexdigest()
        # The reference form: the walkthroughs with their values as references; every other
        # paragraph (rule paraphrases, terms, the timing note, provisional items) is fixed or
        # owner-approved text and reads the same.
        values: dict[str, PanelValue] = {}
        forms = []
        for topic, parts in walkthroughs:
            forms.append(parts.view_form(topic))
            values.update(parts.values)
        forms += [
            PanelViewParagraph(
                topic=paragraph.topic, text=paragraph.text, provisional=paragraph.provisional
            )
            for paragraph in paragraphs[len(walkthroughs) :]
        ]
        view_form = PanelViewForm(paragraphs=tuple(forms), values=tuple(values.values()))
        # NEXT-PANEL-FIX-2: in the panel the reader sees, a closing sentence two paraphrases share
        # is said once, after the last.  The reference form keeps each paraphrase whole, as the
        # view renders a rule's plain words in full by its reference (so every view request is
        # unchanged).
        paragraphs = shared_closings(paragraphs, self._approved.values())
        # After the walkthroughs (owner, 2026-12-11).  Not part of the view's form: the view
        # carries its own commentaries.
        # NEXT-PANEL-FIX: the provisional rules shown by default (under the general approval).
        by_default = {
            item.rule_id
            for item in answer.provisional_interpretations
            if item.approval in SHOWN_BY_DEFAULT
        }
        paragraphs[len(walkthroughs) : len(walkthroughs)] = [
            _commentary_paragraph(item, rules_by_default=by_default) for item in commentaries
        ]
        # NEXT-MATCHING-01 (owner decision, 2026-12-12): any other sentence the panel would say
        # twice is said the first time only (template v6).
        paragraphs = said_once(paragraphs)
        explanation = PlainWordsExplanation(
            explainer_version=DETERMINISTIC_EXPLAINER_VERSION,
            prompt_version="none",
            validator_version="none",
            packet_version=packet.packet_version,
            template_version=DETERMINISTIC_TEMPLATE_VERSION,
            paraphrase_corpus=self._corpus.release_id,
            commentary_release=(
                self._commentary.release_id if self._commentary and commentaries else None
            ),
            glossary_id=self._glossary.glossary_id,
            glossary_version=self._glossary.version,
            glossary_status=self._glossary.status,
            glossary_owner_approved=self._glossary.approvals.project_owner == "approved",
            provider_id=PANEL_PROVIDER_ID,
            model_id="none",
            input_sha256=digest,
            latency_ms=0,
            paragraphs=tuple(paragraphs),
        )
        return explanation, view_form

    def _approved_for(self, statement: str) -> ParaphraseRecord | None:
        return self._approved.get(statement_sha256(statement))

    def _commentaries(
        self,
        answer: DetailedComposedAnswer,
        context: CommentaryContext | None,
        *,
        include_provisional: bool,
        periods_shown: bool,
    ) -> tuple[SelectedCommentary, ...]:
        """The commentaries the Astrologer's view would carry for this answer (the same selection:
        ``commentary_selection.placed_commentaries``)."""
        if self._commentary is None or context is None:
            return ()
        shown = [item.reviewed_statement for item in answer.evidence]
        if answer.timing is not None and answer.timing.status == "MATCH":
            shown += [window.reviewed_statement for window in answer.timing.windows]
        # NEXT-PANEL-FIX: a provisional rule wherever the reader sees it (by default under the
        # general approval, a draft one only with the toggle).
        shown += [
            item.statement
            for item in shown_provisional_rules(answer, include_provisional=include_provisional)
        ]
        explained = {statement_sha256(statement) for statement in shown} & self._approved.keys()
        return placed_commentaries(
            self._commentary, context, explained=explained, periods_shown=periods_shown
        )

    def _rules(self, answer: DetailedComposedAnswer) -> list[PlainWordsParagraph]:
        paragraphs: list[PlainWordsParagraph] = []
        seen: set[str] = set()
        shown: list[tuple[str, str]] = [
            (RULE_LEAD, item.reviewed_statement) for item in answer.evidence
        ]
        if answer.timing is not None and answer.timing.status == "MATCH":
            shown += [
                (TIMING_RULE_LEAD, window.reviewed_statement) for window in answer.timing.windows
            ]
        for lead, statement in shown:
            record = self._approved_for(statement)
            if record is None or record.rule_id in seen:
                continue
            seen.add(record.rule_id)
            paragraphs.append(_rule_paragraph("rule", lead, statement, record))
        return paragraphs

    def _provisional(self, items: Sequence[ProvisionalInterpretation]) -> list[PlainWordsParagraph]:
        paragraphs: list[PlainWordsParagraph] = []
        for item in items:
            if item.kind not in {"rule", "timing"} or item.wording_held:
                continue
            record = self._approved_for(item.statement)
            if record is None or record.kind not in {"provisional", "timing_reading"}:
                continue
            approved = item.approval == "REVIEWER_GENERAL_APPROVAL"
            reviewed = item.approval == "REVIEWER_APPROVED"
            lead = GENERAL_APPROVAL_LEAD if approved else PROVISIONAL_LEAD
            if reviewed:
                lead = REVIEWED_LEAD
            paragraph = _rule_paragraph("provisional", lead, item.statement, record)
            paragraphs.append(
                paragraph.model_copy(
                    update={
                        "provisional": not reviewed,
                        "badge": item.badge,
                        "general_approval": approved,
                        "reviewed_on": item.reviewed_on,
                    }
                )
            )
        return paragraphs

    def _terms(
        self, domain: str, shown: str, panel: str, skip: set[str]
    ) -> list[PlainWordsParagraph]:
        """At most three entries: the domain's own terms (used in the answer or the panel),
        then the other terms the answer itself uses, then those only the panel's walkthrough
        uses."""
        shown_lower, panel_lower = shown.lower(), panel.lower()
        either = f"{shown_lower} {panel_lower}"
        head = _DOMAIN_TERMS.get(domain, _OTHER_DOMAIN_TERMS)
        rest = (*_ANSWER_TERMS, *_GENERIC_TERMS)
        passes = ((head, either), (rest, shown_lower), (rest, panel_lower))
        chosen: dict[str, GlossaryEntry] = {}
        for entry_ids, text in passes:
            for entry_id in entry_ids:
                entry = self._glossary.entry(entry_id)
                if entry is None or entry_id in _NOT_IN_PANEL | skip or entry_id in chosen:
                    continue
                if any(_alias_in(alias.lower(), text) for alias in entry.aliases):
                    chosen[entry_id] = entry
        return [
            PlainWordsParagraph(
                topic="term",
                text=f"{entry.term}: {entry.text}",
                cites=(f"gloss:{entry.id}",),
                glossary_ids=(entry.id,),
            )
            for entry in list(chosen.values())[:MAX_TERMS]
        ]


_PARAPHRASE_CITE: Final = "paraphrase:"


def closing_sentence(text: str) -> str | None:
    """The last sentence of a paraphrase of two or more sentences (None for one sentence)."""
    sentences = _paraphrase_sentences(text)
    return sentences[-1].strip() if len(sentences) >= 2 else None


def shared_closings(
    paragraphs: Sequence[PlainWordsParagraph], records: Collection[ParaphraseRecord]
) -> list[PlainWordsParagraph]:
    """NEXT-PANEL-FIX-2 (owner decision, 2026-12-12): ``paragraphs`` with each closing sentence
    that two or more of the paraphrases shown end with ("This is what the text says.") rendered
    only after the last of them.  A paraphrase paragraph is one citing ``paraphrase:<rule id>``
    (a rule's, a timing rule's or a provisional item's plain words), whose text ends with the
    record's text; the records themselves are never changed."""
    by_rule = {record.rule_id: record for record in records}
    closings: dict[int, str] = {}
    for index, paragraph in enumerate(paragraphs):
        record = next(
            (
                by_rule[cite.removeprefix(_PARAPHRASE_CITE)]
                for cite in paragraph.cites
                if cite.startswith(_PARAPHRASE_CITE)
                and cite.removeprefix(_PARAPHRASE_CITE) in by_rule
            ),
            None,
        )
        if record is None or not paragraph.text.endswith(record.text):
            continue
        closing = closing_sentence(record.text)
        if closing is not None and paragraph.text.endswith(" " + closing):
            closings[index] = closing
    last = {closing: index for index, closing in closings.items()}
    result = list(paragraphs)
    for index, closing in closings.items():
        if last[closing] != index:
            text = paragraphs[index].text
            result[index] = paragraphs[index].model_copy(
                update={"text": text[: len(text) - len(closing)].rstrip()}
            )
    return result


def said_once(paragraphs: Sequence[PlainWordsParagraph]) -> list[PlainWordsParagraph]:
    """NEXT-MATCHING-01 (owner decision, 2026-12-12; panel template v6): the panel's paragraphs
    with any sentence said earlier in the panel shown only the first time (the shared middle
    sentences of the P5a and P5b plain words, say).  It runs after :func:`shared_closings`, which
    keeps a shared closing sentence after the last paraphrase that ends with it.  No record is
    changed; a commentary is never shortened (it is shown word for word, with its label); a
    paragraph left with no sentence is dropped."""
    texts = say_once(
        [paragraph.text for paragraph in paragraphs],
        protected={i for i, paragraph in enumerate(paragraphs) if paragraph.topic == "commentary"},
    )
    return [
        paragraph if text == paragraph.text else paragraph.model_copy(update={"text": text})
        for paragraph, text in zip(paragraphs, texts, strict=True)
        if text
    ]


def _rule_paragraph(
    topic: str, lead: str, statement: str, record: ParaphraseRecord
) -> PlainWordsParagraph:
    return PlainWordsParagraph.model_validate(
        {
            "topic": topic,
            "text": lead.format(statement=statement, label=record.label, text=record.text),
            "cites": (f"paraphrase:{record.rule_id}",),
            "rule_ids": (f"{record.rule_id}@{record.rule_version}",),
        }
    )


def _commentary_paragraph(
    item: SelectedCommentary, *, rules_by_default: Collection[str]
) -> PlainWordsParagraph:
    """A commentary verbatim with its label.  Until the reviewer approved it one by one it is
    marked like every item under his general approval (shown by default, badged).  NEXT-PANEL-FIX:
    one on a provisional rule shows by default where that rule does (``rules_by_default``: under
    the general approval); on a draft rule, chosen only with the beta toggle, only while the toggle
    is on."""
    record, situation = item.record, item.situation
    by_default = not situation.provisional or situation.rule_id in rules_by_default
    return PlainWordsParagraph(
        topic="commentary",
        text=item.text,
        cites=(f"commentary:{record.commentary_id}",),
        rule_ids=(f"{situation.rule_id}@{situation.rule_version}",) if situation.rule_id else (),
        provisional=situation.provisional or record.status != "REVIEWER_APPROVED",
        # The web's sign that a paragraph not yet reviewed shows without the toggle.
        general_approval=by_default
        and record.status
        in {"REVIEWER_GENERAL_APPROVAL", "OWNER_APPROVED_REVIEW_PENDING", "OWNER_APPROVED_FINAL"},
        badge=record.label,
        reviewed_on=record.reviewed_on,
        commentary=ShownCommentary(
            commentary_id=record.commentary_id,
            commentary_version=record.commentary_version,
            label=record.label,
            reviewer=REVIEWER_NAME,
            sources=record.sources,
            reviewed_on=record.reviewed_on,
            wording_release=wording_release(record.commentary_id),
        ),
    )


def _place(planet: ChartPlanet) -> str:
    """ "Sagittarius, your 7th house" (the reference form's placement value, always whole)."""
    return f"{_title(planet.sign.value)}, your {_ordinal(planet.house_number)} house"


def _derivation(
    chart: Chart,
    facts: Mapping[str, object],
    config: DomainConfig | None,
    answer_text: str,
    domain: str,
) -> _Paragraph:
    """Lagna -> house -> sign -> lord -> placement, each step once: a house's sign is stated
    once (the Lagna is the 1st house's; a placement "in Leo, your 6th house" states the 6th
    house's sign too), a planet's placement once, and a planet that rules two of the houses,
    or is also the kāraka, is not placed again.

    The reference form (NEXT-ASTRO-VIEW-01) covers the houses the app reads for the area and the
    kārakas, each sentence in one fixed shape whatever the chart: the lord's and each kāraka's
    placement always, never "as well" or "also"."""
    planets = {planet.body.value: planet for planet in chart.planets}
    paragraph = _Paragraph()
    lagna = _title(chart.ascendant.sign.value)
    lagna_value = PanelValue("fact:lagna_sign", "the sign of your Lagna (the rising sign)", lagna)
    paragraph.add(
        LAGNA_SENTENCE.format(lagna=lagna),
        ("fact:lagna",),
        ("jyotish.d1.house.1.sign",),
        view=LAGNA_SENTENCE.format(lagna=lagna_value.ref),
        values=(lagna_value,),
    )
    known: dict[int, str] = {1: lagna}  # house -> its sign, once stated
    placed: set[str] = set()
    lords: set[str] = set()
    area = set(config.houses if config else ())

    def placement(planet: str) -> str:
        where = planets[planet]
        house = where.house_number
        placed.add(planet)
        if house in known:
            return f"your {_ordinal(house)} house"
        known[house] = _title(where.sign.value)
        return f"{known[house]}, your {_ordinal(house)} house"

    houses = list(dict.fromkeys((*(config.houses if config else ()), *lord_houses(answer_text))))
    for number in houses:
        sign = facts.get(f"jyotish.d1.house.{number}.sign")
        lord = facts.get(f"jyotish.d1.house.{number}.lord")
        if not isinstance(sign, str) or not isinstance(lord, str) or lord not in planets:
            continue
        nth = _ordinal(number)
        word = _nth_word(number)
        in_view = number in area
        sign_value = (
            lagna_value
            if number == 1
            else PanelValue(
                f"fact:house{number}_sign", f"the sign of your {word} house", _title(sign)
            )
        )
        lord_value = PanelValue(
            f"fact:lord{number}_planet",
            f"the planet that rules the sign of your {word} house, so it is your {word} lord",
            _planet(lord),
        )
        place_value = PanelValue(
            f"fact:lord{number}_place",
            f"where your {word} lord is placed: its sign and its house",
            _place(planets[lord]),
        )
        if number not in known:
            known[number] = _title(sign)
            paragraph.add(
                f"Your {nth} house is {_title(sign)}.",
                (f"fact:house{number}",),
                (f"jyotish.d1.house.{number}.sign",),
                view=f"Your {nth} house is {sign_value.ref}." if in_view else "",
                values=(sign_value,),
            )
        also = " as well" if lord in lords else ""
        paragraph.add(
            f"{_title(sign)} is ruled by {_planet(lord)}, so {_planet(lord)} is your {nth} "
            f"lord{also}.",
            (f"fact:ruler{number}", f"fact:lord{number}"),
            (f"jyotish.d1.house.{number}.lord",),
            view=(
                f"{sign_value.ref} is ruled by {lord_value.ref}, so {lord_value.ref} is your "
                f"{nth} lord."
                if in_view
                else ""
            ),
            values=(sign_value, lord_value),
        )
        lords.add(lord)
        if lord not in placed:
            paragraph.add(
                f"{_capital(_planet(lord))} is placed in {placement(lord)}.",
                (f"fact:lord{number}_in",),
                (f"jyotish.d1.planet.{lord}.placement_house",),
                view="",
            )
        if in_view:
            paragraph.view(f"{lord_value.ref} is placed in {place_value.ref}.", (place_value,))
    karakas = [
        karaka
        for karaka in (config.karakas if config else ())
        if karaka in planets and re.search(rf"\b{karaka}\b", answer_text, re.I)
    ]
    name = {
        karaka: PanelValue(f"name:{karaka}", _planet(karaka), _planet(karaka)) for karaka in karakas
    }
    where = {
        karaka: PanelValue(
            f"fact:karaka_{karaka}_place",
            f"where {_planet(karaka)}, a kāraka JyotAI shows for {domain}, is placed: its sign "
            "and its house",
            _place(planets[karaka]),
        )
        for karaka in karakas
    }
    if len(karakas) == 1:
        (karaka,) = karakas
        sentence = (
            f"{_capital(_planet(karaka))} is also the kāraka JyotAI shows for {domain}."
            if karaka in placed
            else f"{_capital(_planet(karaka))}, the kāraka JyotAI shows for {domain}, is placed "
            f"in {placement(karaka)}."
        )
        paragraph.add(
            sentence,
            (f"fact:planet_{karaka}",),
            (f"jyotish.d1.planet.{karaka}.placement_house",),
            view=f"{name[karaka].ref}, the kāraka JyotAI shows for {domain}, is placed in "
            f"{where[karaka].ref}.",
            values=(where[karaka],),
        )
    elif karakas:
        names = [_planet(karaka) for karaka in karakas]
        listed = ", ".join(names[:-1]) + " and " + names[-1]
        refs = [name[karaka].ref for karaka in karakas]
        paragraph.add(
            f"The kārakas JyotAI shows for {domain} are {listed}.",
            view=f"The kārakas JyotAI shows for {domain} are "
            + ", ".join(refs[:-1])
            + " and "
            + refs[-1]
            + ".",
        )
        for karaka in karakas:
            if karaka not in placed:
                paragraph.add(
                    f"{_capital(_planet(karaka))} is placed in {placement(karaka)}.",
                    (f"fact:planet_{karaka}",),
                    (f"jyotish.d1.planet.{karaka}.placement_house",),
                    view="",
                )
            paragraph.view(
                f"{name[karaka].ref} is placed in {where[karaka].ref}.", (where[karaka],)
            )
    return paragraph


# "the Venus Antardasha in the Mercury Mahadasha (5 Sep 2027 to 6 Jul 2030)", "the Jupiter
# (your 7th lord) Antardasha ...", "the Mercury Mahadasha (11 Apr 2024 to 11 Apr 2041)".
_PERIOD_PHRASE: Final = re.compile(
    r"^the (?P<lord>[A-Z][a-z]+)(?: \([^)]*\))? (?P<kind>Mahadasha|Antardasha)\b.*?"
    r"\((?P<start>\d{1,2} [A-Z][a-z]{2} \d{4}) to "
)


def _period_key(phrase: str) -> tuple[str, str, str] | None:
    match = _PERIOD_PHRASE.match(phrase)
    if match is None:
        return None
    return match.group("lord").lower(), match.group("kind"), match.group("start")


def _dasha(
    chart: Chart, packet: PlainWordsPacket, active_dasha: DashaChain | None, as_of: datetime
) -> _Paragraph | None:
    """The birth nakshatra and its lord, the first Mahadasha, the fixed order, the periods
    running on the answer's date and the other periods the answer names, with dates."""
    moon = next((planet for planet in chart.planets if planet.body.value == "moon"), None)
    if moon is None:
        return None
    nakshatra = moon.nakshatra.nakshatra
    first = lord_for_nakshatra(nakshatra).value
    paragraph = _Paragraph()
    star = PanelValue(
        "fact:birth_nakshatra",
        "the name of the nakshatra the Moon was in at your birth",
        _title(nakshatra.value),
    )
    star_lord = PanelValue(
        "fact:birth_nakshatra_lord", "the planet that rules your birth nakshatra", _planet(first)
    )
    first_period = PanelValue(
        "period:first_mahadasha",
        "the Mahadasha your Vimshottari sequence began with (without dates)",
        f"the {_title(first)} Mahadasha",
    )
    paragraph.add(
        DASHA_START_SENTENCE.format(
            nakshatra=_title(nakshatra.value), lord=_planet(first), first=_title(first)
        ),
        ("fact:moon_nakshatra", "fact:nakshatra_lord", "fact:first_mahadasha"),
        view=DASHA_START_SENTENCE.replace("the {first} Mahadasha", "{first}").format(
            nakshatra=star.ref, lord=star_lord.ref, first=first_period.ref
        ),
        values=(star, star_lord, first_period),
    )
    paragraph.add(DASHA_ORDER_SENTENCE, ("fact:mahadasha_order",))
    running: set[tuple[str, str, str]] = set()
    if active_dasha is not None:
        zone = as_of.tzinfo
        mahadasha, antardasha = active_dasha.mahadasha, active_dasha.antardasha

        def phrase(lord: DashaLord, kind: str, start: datetime, end: datetime) -> str:
            local_start = start.astimezone(zone)
            local_end = (end - timedelta(microseconds=1)).astimezone(zone)
            running.add((lord.value, kind, _date(local_start)))
            return f"the {_title(lord.value)} {kind} ({_date(local_start)} to {_date(local_end)})"

        date = PanelValue("name:answer_date", "the date of this answer", _date(as_of))
        running_md = PanelValue(
            "period:running_md",
            "the Mahadasha running on the date of this answer, with its dates",
            phrase(mahadasha.lord, "Mahadasha", mahadasha.start, mahadasha.end),
        )
        running_ad = PanelValue(
            "period:running_ad",
            "the Antardasha running on the date of this answer, inside that Mahadasha, with its "
            "dates",
            phrase(antardasha.lord, "Antardasha", antardasha.start, antardasha.end),
        )
        paragraph.add(
            RUNNING_SENTENCE.format(
                date=date.text, mahadasha=running_md.text, antardasha=running_ad.text
            ),
            ("fact:running_mahadasha", "fact:running_antardasha"),
            view=RUNNING_SENTENCE.format(
                date=date.ref, mahadasha=running_md.ref, antardasha=running_ad.ref
            ),
            values=(date, running_md, running_ad),
        )
    named = [item for item in packet.items if item.kind == "period"]
    others = [item for item in named if _period_key(item.text) not in running]
    if others:
        lead = (
            "Other periods the answer names"
            if len(others) < len(named)
            else ("Periods the answer names")
        )
        values = [PanelValue(item.id, _period_value_role(item.text), item.text) for item in others]
        paragraph.add(
            f"{lead}: {_join([item.text for item in others])}.",
            tuple(item.id for item in others),
            view=f"{lead}: {_join([value.ref for value in values])}.",
            values=values,
        )
    return paragraph


def _period_value_role(phrase: str) -> str:
    """A period's type only (no lord, no date)."""
    if "Mahadasha and Antardasha" in phrase:
        return "a Mahadasha and its own Antardasha the answer names, with their dates"
    if "Antardasha" in phrase and "Mahadasha" in phrase:
        return "an Antardasha the answer names and the Mahadasha it falls in, with its dates"
    if "Antardasha" in phrase:
        return "an Antardasha the answer names, with its dates"
    return "a Mahadasha the answer names, with its dates"


def _timing_note(
    answer: DetailedComposedAnswer,
    domain: str,
    packet: PlainWordsPacket,
    *,
    readings: Collection[str] = (),
) -> PlainWordsParagraph:
    """The answer's timing position in plain words; never a status code.  ``readings``: the
    approvals of the Career timing readings the answer also shows."""
    has_periods = any(item.kind == "period" for item in packet.items)
    name = _DOMAIN_NAMES.get(domain, domain)
    if answer.career_comparison is not None:
        text = TIMING_NOTES["comparison"]
    elif answer.timing is not None:
        text = TIMING_NOTES[answer.timing.status]
    elif domain == "career":
        text = TIMING_NOTES["natal"]
    elif has_periods:
        text = TIMING_NOTES["domain_periods"].format(domain=name)
    else:
        text = TIMING_NOTES["domain_natal"].format(domain=name)
    if "REVIEWER_GENERAL_APPROVAL" in readings:
        text = f"{text} {GENERAL_APPROVAL_TIMING_NOTE}"
    elif "REVIEWER_APPROVED" in readings:
        text = f"{text} {REVIEWED_TIMING_NOTE}"
    cites = [item.id for item in packet.items if item.label == "timing status"]
    return PlainWordsParagraph(
        topic="no_date_or_ranking",
        text=text,
        cites=(*cites, "template:timing_note"),
    )
