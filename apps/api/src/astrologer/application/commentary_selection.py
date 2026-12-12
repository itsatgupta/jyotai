"""NEXT-TIMING-FIX: which commentaries an answer shows, one selection for both places.

The "In plain words" panel (no language model) and the Astrologer's view choose their commentaries
here, so they can never differ: the commentaries the reviewer unlocked whose situation holds for
the answer (``knowledge.commentary``), in the owner's order (timing rule, natal rule, running
period, synthesis point), at most :data:`MAX_COMMENTARIES_PER_VIEW`, and only those with their
place in the answer: a rule's commentary where that rule's plain words are shown, a running
period's where the running periods are known.  A held or paused rule is never shown, so no
commentary on one is; and a synthesis point never fires where the house lord's own natal rule is
held or paused (``CommentarySituation.held_out``).

NEXT-PANEL-FIX (owner decisions, 2026-12-12): a provisional rule counts as shown wherever the
reader sees it, by default under the reviewer's general approval and a draft one only with the
toggle (so the commentary on the 7th lord in the 12th shows by default, in the panel and the view);
and a running-period commentary about a house lord is held out like a synthesis point.

NEXT-PANEL-FIX-2 (owner decision, 2026-12-12): where Venus, the kāraka, is also the 7th lord in a
held placement, the Venus running-period and dignity commentaries are held out too
(``CommentarySituation.karaka_lord_of``); this selection, so the panel and the view, follow.
"""

from collections.abc import Collection, Mapping

from astrologer.application.plain_words_input import shown_provisional_items
from astrologer.astrology.dasha import DashaChain
from astrologer.composition.models import DetailedComposedAnswer, ProvisionalInterpretation
from astrologer.knowledge.commentary import (
    MAX_COMMENTARIES_PER_VIEW,
    CommentaryContext,
    CommentaryLibrary,
    SelectedCommentary,
)
from astrologer.knowledge.plain_words_paraphrases import rule_catalogue, statement_sha256


def commentary_context(
    answer: DetailedComposedAnswer,
    *,
    facts: Mapping[str, object],
    domain: str,
    include_provisional: bool,
    active_dasha: DashaChain | None,
    d9_facts: Mapping[str, object] | None = None,
) -> CommentaryContext:
    """NEXT-COMMENTARY-01: what the commentary conditions read for ``answer``, all calculated by
    code: the D1 facts (and the D9 facts when the answer shows D9 factors), the rules the answer
    shows (by their displayed statement), the timing rules that matched, and the lords of the
    Mahadasha and Antardasha running on the answer's date (the panel's running periods).

    NEXT-PANEL-FIX: the provisional rules are those the reader sees (``shown_provisional_items``):
    under the general approval by default, a draft one only with ``include_provisional``."""
    by_statement = {rule.statement_sha256: rule.rule_id for rule in rule_catalogue()}
    shown = {
        rule_id
        for evidence in answer.evidence
        if (rule_id := by_statement.get(statement_sha256(evidence.reviewed_statement)))
    }
    provisional = {
        item.rule_id
        for item in shown_provisional_rules(answer, include_provisional=include_provisional)
    }
    timing = (
        {window.rule_id for window in answer.timing.windows}
        if answer.timing is not None and answer.timing.status == "MATCH"
        else set()
    )
    return CommentaryContext(
        domain=domain,
        facts={**facts, **(d9_facts or {})},
        shown_rule_ids=frozenset(shown),
        provisional_rule_ids=frozenset(provisional),
        matched_timing_rule_ids=frozenset(timing),
        running_md_lord=active_dasha.mahadasha.lord.value if active_dasha else None,
        running_ad_lord=active_dasha.antardasha.lord.value if active_dasha else None,
    )


def shown_provisional_rules(
    answer: DetailedComposedAnswer, *, include_provisional: bool
) -> tuple[ProvisionalInterpretation, ...]:
    """NEXT-PANEL-FIX: the provisional rules (not significations or timing readings) whose wording
    the reader sees under ``answer``: under the general approval by default, a draft one only with
    the toggle.  What a commentary on a provisional rule, and the Astrologer's view, read."""
    return tuple(
        item
        for item in shown_provisional_items(answer, include_provisional)
        if item.kind == "rule" and not item.wording_held
    )


def placed_commentaries(
    library: CommentaryLibrary,
    context: CommentaryContext,
    *,
    explained: Collection[str],
    periods_shown: bool,
) -> tuple[SelectedCommentary, ...]:
    """The commentaries ``context``'s answer shows.  ``explained``: the SHA-256 of each rule
    statement the answer shows with its plain words; ``periods_shown``: the running periods are
    stated.  All that hold are read in the owner's order; the first two that have their place in
    this answer are used."""
    placed: list[SelectedCommentary] = []
    for selected in library.select(context, limit=None):
        if len(placed) >= MAX_COMMENTARIES_PER_VIEW:
            break
        situation = selected.situation
        if situation.type in {"natal_rule", "timing_rule"}:
            has_its_place = (situation.statement_sha256 or "") in explained
        elif situation.type == "dasha_role":
            has_its_place = periods_shown
        else:
            has_its_place = True
        if has_its_place:
            placed.append(selected)
    return tuple(placed)
