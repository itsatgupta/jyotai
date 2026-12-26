"""NEXT-PROVISIONAL-01: attach matched provisional rules to an answer, apart from it.

This runs after the reviewed answer is complete and never changes it: no reviewed text,
claim, ledger, evidence item or rule review type depends on it.

NEXT-GENERAL-APPROVAL (owner decision, 2026-12-11): an item the reviewer's general approval covers
(``knowledge.general_approval``) is attached by default, badged with the general-approval label; a
DRAFT item only when the request sets ``include_provisional`` (the beta toggle).  Neither is
REVIEWED.  Every guard below runs on both alike, and held wording is shown in neither.

Guards: every displayed provisional sentence passes the ranking and evaluative guards and
may not call itself reviewed.  A sentence that fails is dropped (fail closed).

NEXT-MARRIAGE-01: a rule whose wording is held shows only the held notice; its draft
translation is not sent (it stays in the final review pack).  Marriage items also pass the
marriage wording guard (no fear-based or fatalistic wording).

NEXT-WEALTH-01: Wealth items pass the wealth wording guard (no poverty, loss or debt
wording); a shown rule whose translation is held sends the reason instead of the translation.

NEXT-PROPERTY-01: Property items pass the property wording guard (no loss, dispute or accident
wording, no buy/sell advice).

NEXT-CHILDREN-01: Children items also pass the children domain guard (no medical, fatalistic or
promising wording).

NEXT-EDUCATION-01: Education items also pass the education guard (no exam outcome, marks, rank,
admission, subject advice, ability comparison, insulting or fear-based wording).

NEXT-CHILDREN-GUARD-01: in every domain, every text an item sends (statement, placement,
reasoning, conventions, notes, held reason and any sent translation) passes the children
wording guard: no child-sex word outside the पुत्र / सुत gloss, no childlessness or loss
wording, and पुत्र or सुत only in a record with the gloss convention (NEXT-EDUCATION-01:
``CHILD_GLOSS_CONVENTION``; a frozen record version with the earlier convention is held).
The source verse is quoted verbatim, except one with a child-sex or childlessness clause
(``source_child_clause``) or with पुत्र / सुत but no recorded convention: it is held.  Text the
guard holds is replaced by a notice and the item stays: a held statement by the held
statement (``wording_held``), a held source verse by ``SOURCE_HELD_NOTICE``
(``original_text_held``), a held translation by the app's held-translation line, any other
held field by ``CHILD_HELD_NOTICE``.  The record itself is unchanged and the review pack
keeps every verse in full.

NEXT-V122 (owner, 2026-12-24): a source verse with a word of death, a fall from position or any
other misfortune the fear rule names (``fear_guard.source_fear_clause``) is held in the same way;
the item stays when its own statement passes the guards.

NEXT-CONSOLIDATE-01: an item whose only content would be the held-wording notice (a rule with
held wording, or any item whose statement the children guard holds) is not sent at all: it
says nothing about the chart.  It stays in the final review pack (``knowledge.review_pack``
reads the corpus, not answers), and the record is unchanged.

NEXT-V125 (owner, 2026-12-24): the evidence of a reviewed item says the review it has now
(``knowledge.review_status``), before every guard above runs on it.
"""

import logging
import re
from collections.abc import Callable, Mapping
from datetime import datetime, timedelta, tzinfo
from typing import NamedTuple

from astrologer.application.lord_dignity import lord_dignity
from astrologer.astrology.chart import Chart
from astrologer.astrology.dasha import VimshottariDashaEngine
from astrologer.composition.children_domain_guard import children_domain_violation
from astrologer.composition.children_guard import (
    CHILD_GLOSS_CONVENTION,
    CHILD_HELD_NOTICE,
    SOURCE_HELD_NOTICE,
    child_wording_violation,
    has_child_term,
    source_child_clause,
)
from astrologer.composition.comparison_guard import ranking_violation
from astrologer.composition.education_guard import education_wording_violation
from astrologer.composition.evaluative_guard import evaluative_violation
from astrologer.composition.fear_guard import (
    NOTE_HELD_BY_GUARD,
    TRANSLATION_HELD_BY_GUARD,
    evidence_note_violation,
    names_death_or_royal_fall,
    source_fear_clause,
)
from astrologer.composition.marriage_guard import marriage_wording_violation
from astrologer.composition.models import (
    GENERAL_APPROVAL_LABEL,
    CareerTimingContext,
    ProvisionalBadge,
    ProvisionalInterpretation,
    ProvisionalJustificationView,
)
from astrologer.composition.property_guard import property_wording_violation
from astrologer.composition.wealth_guard import wealth_wording_violation
from astrologer.knowledge.career_timing_readings import (
    CareerTimingReading,
    CareerTimingReadingCorpus,
)
from astrologer.knowledge.general_approval import (
    NO_GENERAL_APPROVAL,
    ApprovalStatus,
    GeneralApprovalRegister,
)
from astrologer.knowledge.gentle_wordings import (
    GentleWording,
    reviewed_on,
    shown_wording,
    wording_release,
)
from astrologer.knowledge.owner_approval import OWNER_FINAL, REVIEWER_LABEL, reading_label
from astrologer.knowledge.provisional import (
    HELD_STATEMENT,
    ProvisionalCorpus,
    ProvisionalJustification,
    ProvisionalRule,
    evaluate_provisional,
    provisional_badge,
)
from astrologer.knowledge.provisional_signification import ProvisionalSignificationCorpus
from astrologer.knowledge.review_status import as_gentle, as_reviewed, review_note, review_scope
from astrologer.knowledge.wording_checks import quoted_translation_violation

# Domain wording guards applied to every provisional statement and placement line.
_DOMAIN_GUARDS: dict[str, Callable[[str], str | None]] = {
    "marriage": marriage_wording_violation,
    "wealth": wealth_wording_violation,
    "property": property_wording_violation,
    "children": children_domain_violation,
    "education": education_wording_violation,
}
_LOGGER = logging.getLogger(__name__)
_PLACEMENT = re.compile(r"^jyotish\.d1\.house_lord\.(?P<lord>[1-9]|1[0-2])\.placement_house$")
_REVIEWED = re.compile(r"\b(?:reviewed|approved|admitted|certified|verified)\b", re.IGNORECASE)
_ORDINALS = {
    1: "first",
    2: "second",
    3: "third",
    4: "fourth",
    5: "fifth",
    6: "sixth",
    7: "seventh",
    8: "eighth",
    9: "ninth",
    10: "tenth",
    11: "eleventh",
    12: "twelfth",
}


def _badge(status: ApprovalStatus, justification: ProvisionalJustification) -> ProvisionalBadge:
    """The general-approval label for an item the approval covers, else the author's confidence."""
    if status == "REVIEWER_APPROVED":
        return REVIEWER_LABEL
    if status == "REVIEWER_GENERAL_APPROVAL":
        return GENERAL_APPROVAL_LABEL
    return provisional_badge(justification.confidence)


def provisional_interpretations(
    corpus: ProvisionalCorpus,
    facts: Mapping[str, object],
    domain: str,
    approvals: GeneralApprovalRegister = NO_GENERAL_APPROVAL,
    include_drafts: bool = True,
) -> tuple[ProvisionalInterpretation, ...]:
    """The domain's matched provisional rules, each with its full justification: those
    ``approvals`` covers, and the DRAFT ones with ``include_drafts``."""
    items: list[ProvisionalInterpretation] = []
    for rule, result in evaluate_provisional(corpus, facts, domain):
        # NEXT-GENTLE-LIVE: a held rule with a gentler wording to show; the wording that is held,
        # its translation and the notes on it are not sent.
        if (gentle := shown_wording(rule.rule_id)) is not None:
            item = _gentle_item(rule, gentle, result.resolved_fact_ids, facts, corpus.release_id)
            if item is not None:
                items.append(item)
            continue
        status = approvals.status(rule)
        if status == "HELD" or (status == "DRAFT" and not include_drafts):
            continue
        placement = _placement(result.resolved_fact_ids, facts)
        if placement is None or not _passes_guards(rule.statement, placement):
            continue
        if _domain_guard_fails(domain, rule.statement, placement):
            continue
        held = rule.wording == "held"
        shown = _children_guarded(
            rule.rule_id,
            as_reviewed(approvals, rule),
            statement=rule.statement,
            placement=placement,
            wording_held=held,
            translation_held=held or rule.translation_held_reason is not None,
            held_reason=rule.held_reason or rule.translation_held_reason,
        )
        if _only_held_notice(rule.rule_id, shown):
            continue
        items.append(
            ProvisionalInterpretation(
                rule_id=rule.rule_id,
                rule_version=rule.rule.rule_version,
                badge=_badge(status, rule.justification),
                approval=status,
                reviewed_on=approvals.reviewed_on(rule),
                review_scope=review_scope(approvals, rule),
                review_note=review_note(approvals, rule),
                domain=rule.domain.value,
                placement_explanation=shown.placement,
                statement=shown.statement,
                fact_ids=result.resolved_fact_ids,
                corpus_release=corpus.release_id,
                justification=shown.justification,
                wording_held=shown.wording_held,
            )
        )
    return tuple(items)


def _gentle_item(
    rule: ProvisionalRule,
    gentle: GentleWording,
    fact_ids: tuple[str, ...],
    facts: Mapping[str, object],
    corpus_release: str,
) -> ProvisionalInterpretation | None:
    """A held rule shown in its gentler wording (``knowledge.gentle_wordings``), through every guard
    of its domain; None when one bars it."""
    statement, placement = gentle.english, _placement(fact_ids, facts)
    if statement is None or placement is None or not _passes_guards(statement, placement):
        return None
    if _domain_guard_fails(rule.domain.value, statement, placement):
        return None
    shown = _children_guarded(
        rule.rule_id,
        as_gentle(rule, gentle),
        statement=statement,
        placement=placement,
        wording_held=False,
        translation_held=True,
        held_reason=TRANSLATION_HELD_BY_GUARD,
    )
    if _only_held_notice(rule.rule_id, shown):
        return None
    reviewed = gentle.status == "REVIEWER_APPROVED"
    return ProvisionalInterpretation(
        rule_id=rule.rule_id,
        rule_version=rule.rule.rule_version,
        badge=reading_label(gentle.status),
        approval="REVIEWER_APPROVED"
        if reviewed
        else "OWNER_APPROVED_FINAL"
        if gentle.status == OWNER_FINAL
        else "OWNER_APPROVED_REVIEW_PENDING",
        reviewed_on=reviewed_on(gentle),
        review_scope="individual" if reviewed else None,
        domain=rule.domain.value,
        placement_explanation=shown.placement,
        statement=shown.statement,
        fact_ids=fact_ids,
        corpus_release=corpus_release,
        justification=shown.justification,
        wording_release=wording_release(rule.rule_id),
    )


def _placement(fact_ids: tuple[str, ...], facts: Mapping[str, object]) -> str | None:
    if len(fact_ids) != 1 or (match := _PLACEMENT.fullmatch(fact_ids[0])) is None:
        return None
    house = facts.get(fact_ids[0])
    if not isinstance(house, int) or house not in _ORDINALS:
        return None
    lord = _ORDINALS[int(match.group("lord"))]
    return f"Your D1 {lord}-house lord is placed in the {_ORDINALS[house]} house."


def _domain_guard_fails(domain: str, *texts: str) -> bool:
    guard = _DOMAIN_GUARDS.get(domain)
    return guard is not None and any(guard(text) is not None for text in texts)


class _Shown(NamedTuple):
    statement: str
    placement: str
    wording_held: bool
    justification: ProvisionalJustificationView


def _children_guarded(
    item_id: str,
    justification: ProvisionalJustification,
    *,
    statement: str,
    placement: str,
    wording_held: bool,
    translation_held: bool,
    held_reason: str | None,
) -> _Shown:
    """The item's display fields after the children guard (NEXT-CHILDREN-GUARD-01): every
    field the guard holds shows a notice instead; the item is never dropped for it."""
    glossed = CHILD_GLOSS_CONVENTION in justification.conventions
    held_fields: list[str] = []

    def holds(text: str) -> bool:
        return (
            child_wording_violation(text) is not None
            or source_child_clause(text) is not None
            or (has_child_term(text) and not glossed)
        )

    def guarded(name: str, text: str) -> str:
        if not holds(text):
            return text
        held_fields.append(name)
        return CHILD_HELD_NOTICE

    def guarded_note(name: str, text: str) -> str:
        """An author's note (the reasoning, the transcription notes, why a translation is held):
        also held when it names what the owner's fear rule bars (NEXT-V11-REVIEWED), death and a
        fall from royal position among them (NEXT-V121), or quotes a word of misfortune from the
        verse (NEXT-V122)."""
        shown_text = guarded(name, text)
        if shown_text != text or evidence_note_violation(text) is None:
            return shown_text
        held_fields.append(name)
        return TRANSLATION_HELD_BY_GUARD if name == "held_reason" else NOTE_HELD_BY_GUARD

    def guarded_convention(text: str) -> str:
        """JyotAI's own convention: held only for a word of death or of a fall from royal
        position (NEXT-V121)."""
        shown_text = guarded("convention", text)
        if shown_text != text or names_death_or_royal_fall(text) is None:
            return shown_text
        held_fields.append("convention")
        return NOTE_HELD_BY_GUARD

    if holds(statement):
        held_fields.append("statement")
        statement, wording_held, translation_held = HELD_STATEMENT, True, True
        held_reason = CHILD_HELD_NOTICE
    original = justification.original_text
    # NEXT-V122: the owner's fear rule reaches the quoted verse as well.
    original_held = (
        source_child_clause(original) is not None
        or source_fear_clause(original) is not None
        or (has_child_term(original) and not glossed)
    )
    if original_held:
        held_fields.append("original_text")
    translation = None if translation_held else justification.draft_translation
    if translation is not None and holds(translation):
        held_fields.append("draft_translation")
        translation = None
        held_reason = held_reason or CHILD_HELD_NOTICE
    if translation is not None and (
        quoted_translation_violation(translation) is not None
        or source_fear_clause(translation) is not None
    ):
        held_fields.append("draft_translation")
        translation = None
        held_reason = held_reason or TRANSLATION_HELD_BY_GUARD
    notes = justification.transcription_notes
    view = ProvisionalJustificationView(
        source_work=justification.source_work,
        locator=justification.locator,
        original_text=SOURCE_HELD_NOTICE if original_held else original,
        original_text_held=original_held,
        draft_translation=translation,
        interpretive_reasoning=guarded_note("reasoning", justification.interpretive_reasoning),
        conventions=tuple(
            dict.fromkeys(guarded_convention(item) for item in justification.conventions)
        ),
        confidence=justification.confidence.value,
        author=justification.author,
        status="provisional",
        transcription_notes=guarded_note("notes", notes) if notes is not None else None,
        held_reason=guarded_note("held_reason", held_reason) if held_reason is not None else None,
    )
    shown = _Shown(statement, guarded("placement", placement), wording_held, view)
    if held_fields:
        _LOGGER.info("provisional item %s: children guard holds %s", item_id, held_fields)
    return shown


def _only_held_notice(item_id: str, shown: _Shown) -> bool:
    """NEXT-CONSOLIDATE-01: True for an item whose statement is the held-wording notice (its
    only content); such an item is not shown (it stays in the review pack)."""
    if not shown.wording_held:
        return False
    _LOGGER.info("provisional item %s: wording held, not shown", item_id)
    return True


def _passes_guards(*texts: str) -> bool:
    return all(
        ranking_violation(text) is None
        and evaluative_violation(text) is None
        and _REVIEWED.search(text) is None
        for text in texts
    )


def provisional_signification_items(
    corpus: ProvisionalSignificationCorpus,
    facts: Mapping[str, object],
    domain: str,
    approvals: GeneralApprovalRegister = NO_GENERAL_APPROVAL,
    include_drafts: bool = True,
) -> tuple[ProvisionalInterpretation, ...]:
    """NEXT-MARRIAGE-02: the domain's provisional signification terms, each with the chart's
    calculated D1 subject (the house's sign and lord, or the graha's house) and its full
    justification.  A term whose subject facts are unavailable is left out (UNKNOWN)."""
    items: list[ProvisionalInterpretation] = []
    for term in corpus.for_domain(domain):
        status = approvals.status(term)
        if status == "HELD" or (status == "DRAFT" and not include_drafts):
            continue
        lead = "Provisional signification" if status == "DRAFT" else "Signification"
        subject = _subject(term.subject_kind, term.subject, facts, lead)
        if subject is None:
            continue
        placement, fact_ids = subject
        if not _passes_guards(term.statement, placement):
            continue
        if _domain_guard_fails(domain, term.statement, placement):
            continue
        shown = _children_guarded(
            term.term_id,
            as_reviewed(approvals, term),
            statement=term.statement,
            placement=placement,
            wording_held=False,
            translation_held=term.translation_held_reason is not None,
            held_reason=term.translation_held_reason,
        )
        if _only_held_notice(term.term_id, shown):
            continue
        items.append(
            ProvisionalInterpretation(
                rule_id=term.term_id,
                rule_version=term.term_version,
                badge=_badge(status, term.justification),
                approval=status,
                reviewed_on=approvals.reviewed_on(term),
                review_scope=review_scope(approvals, term),
                review_note=review_note(approvals, term),
                domain=domain,
                placement_explanation=shown.placement,
                statement=shown.statement,
                fact_ids=fact_ids,
                corpus_release=corpus.release_id,
                justification=shown.justification,
                wording_held=shown.wording_held,
                kind="signification",
            )
        )
    return tuple(items)


def career_timing_reading_items(
    corpus: CareerTimingReadingCorpus,
    facts: Mapping[str, object],
    *,
    chart: Chart,
    engine: VimshottariDashaEngine,
    timing: CareerTimingContext | None,
    as_of: datetime,
    approvals: GeneralApprovalRegister = NO_GENERAL_APPROVAL,
    include_drafts: bool = True,
) -> tuple[ProvisionalInterpretation, ...]:
    """NEXT-GENERAL-APPROVAL: the Career timing readings (P1–P6) whose natal condition holds and
    whose Dasha overlaps the range the reviewed Career timing was evaluated for, each with its
    calculated periods.  Nothing for an answer without an evaluated range (a birth-chart question,
    a comparison, a month or date question, a past period).  Readings stay separate; none is
    ranked or combined, and none changes the reviewed timing status.

    NEXT-TIMING-FIX: a held reading (corpus v2's P1, P3, P4, P6) is never an item, with the beta
    toggle or without.  NEXT-PANEL-FIX: corpus v3 holds none (all seven shown again)."""
    if timing is None or timing.evaluated_start is None or timing.evaluated_end is None:
        return ()
    zone = as_of.tzinfo
    assert zone is not None  # validated by the request model
    start, end = timing.evaluated_start, timing.evaluated_end
    timeline = engine.calculate(chart, end)
    items: list[ProvisionalInterpretation] = []
    for reading in corpus.readings:
        if reading.wording == "held":
            continue
        status = approvals.status(reading)
        if status == "HELD" or (status == "DRAFT" and not include_drafts):
            continue
        lord = reading.lord(facts)
        if lord is None:
            continue
        periods: list[str] = []
        for major in timeline.mahadashas:
            if major.end <= start or major.start >= end:
                continue
            if major.lord.value == lord:
                # The Mahadasha already covers its own lord's Antardasha inside it.
                periods.append(
                    _period_line(
                        f"{lord.title()} Mahadasha (primary)", major.start, major.end, zone, end
                    )
                )
                continue
            if not reading.antardasha_secondary:
                continue
            periods.extend(
                _period_line(
                    f"{lord.title()} Antardasha (secondary) in the {major.lord.value.title()} "
                    "Mahadasha",
                    minor.start,
                    minor.end,
                    zone,
                    end,
                )
                for minor in major.antardashas
                if minor.lord.value == lord and minor.end > start and minor.start < end
            )
        if not periods:
            continue
        placement = _reading_placement(reading, lord, facts)
        if not _passes_guards(reading.statement, placement, *periods):
            continue
        shown = _children_guarded(
            reading.reading_id,
            as_reviewed(approvals, reading),
            statement=reading.statement,
            placement=placement,
            wording_held=False,
            translation_held=False,
            held_reason=None,
        )
        if _only_held_notice(reading.reading_id, shown):
            continue
        items.append(
            ProvisionalInterpretation(
                rule_id=reading.reading_id,
                rule_version=reading.reading_version,
                badge=_badge(status, reading.justification),
                approval=status,
                reviewed_on=approvals.reviewed_on(reading),
                review_scope=review_scope(approvals, reading),
                review_note=review_note(approvals, reading),
                domain="career",
                placement_explanation=shown.placement,
                statement=shown.statement,
                fact_ids=reading.fact_ids(lord, facts),
                corpus_release=corpus.release_id,
                justification=shown.justification,
                wording_held=shown.wording_held,
                kind="timing",
                periods=tuple(periods),
            )
        )
    return tuple(items)


def _period_line(
    label: str, start: datetime, end: datetime, zone: tzinfo, window_end: datetime
) -> str:
    def day(value: datetime) -> str:
        local = value.astimezone(zone)
        return f"{local.day} {local.strftime('%b %Y')}"

    last = day(end - timedelta(microseconds=1))
    past = " (continues past the period asked about)" if end > window_end else ""
    return f"{label}: {day(start)} to {last}{past}."


def _reading_placement(reading: CareerTimingReading, lord: str, facts: Mapping[str, object]) -> str:
    """What the chart has, then, when the lord is in its own, exaltation or debilitation sign, that
    calculated fact (a modifier only: v.80 speaks of it, and it changes nothing here; the 10th
    lord's is already in every Career answer's natal section)."""
    subject = f"Your D1 {_ORDINALS[reading.house]}-house lord is {_named(lord)}"
    if reading.joined_with is not None:
        other = _named(str(facts[f"jyotish.d1.house.{reading.joined_with}.lord"]))
        text = (
            f"{subject}, in the same sign as your {_ORDINALS[reading.joined_with]}-house lord, "
            f"{other}."
        )
    elif len(reading.placements) == 2:
        other_house = next(ruled for ruled, _ in reading.placements if ruled != reading.house)
        placed = dict(reading.placements)
        other = _named(str(facts[f"jyotish.d1.house.{other_house}.lord"]))
        text = (
            f"{subject}, placed in the {_ORDINALS[placed[reading.house]]} house, and your "
            f"{_ORDINALS[other_house]}-house lord, {other}, is in the "
            f"{_ORDINALS[placed[other_house]]} house."
        )
    elif reading.placements:
        text = f"{subject}, placed in the {_ORDINALS[reading.placements[0][1]]} house."
    else:
        text = f"{subject}."
    dignity = lord_dignity(facts, reading.house) if reading.house != 10 else None
    if dignity is None or "is in none of" in dignity.text:
        return text
    return f"{text} {dignity.text}"


def _named(planet: str) -> str:
    """ "Saturn"; "the Sun" and "the Moon"."""
    return f"the {planet.title()}" if planet in {"sun", "moon"} else planet.title()


def _subject(
    kind: str, subject: str, facts: Mapping[str, object], lead: str = "Provisional signification"
) -> tuple[str, tuple[str, ...]] | None:
    if kind == "graha":
        fact_id = f"jyotish.d1.planet.{subject}.placement_house"
        house = facts.get(fact_id)
        if not isinstance(house, int) or isinstance(house, bool) or house not in _ORDINALS:
            return None
        return (
            f"{lead}: {subject.title()}, placed in your D1 {_numeric_ordinal(house)} house.",
            (fact_id,),
        )
    sign_id, lord_id = f"jyotish.d1.house.{subject}.sign", f"jyotish.d1.house.{subject}.lord"
    sign, lord = facts.get(sign_id), facts.get(lord_id)
    if not isinstance(sign, str) or not isinstance(lord, str):
        return None
    return (
        f"{lead}: your D1 {_numeric_ordinal(int(subject))} house, "
        f"{sign.title()}, whose lord is {lord.title()}.",
        (sign_id, lord_id),
    )


def _numeric_ordinal(number: int) -> str:
    suffix = (
        "th" if 10 <= number % 100 <= 20 else {1: "st", 2: "nd", 3: "rd"}.get(number % 10, "th")
    )
    return f"{number}{suffix}"
