"""NEXT-PLAINWORDS-01: the owner's review sheet for "In plain words", and recording its ticks.

``--write PATH`` renders ``docs/review/plain-words-review.md``: every rule the app can show
with its admitted text and its draft paraphrase side by side (Part A), every glossary entry
(Part B, open item 29) and the deterministic panel's fixed texts (Part C), each with
checkboxes for the owner.

``--apply PATH --approved-on YYYY-MM-DD`` reads the ticked sheet back and records it:

* Part A: "Approve as drafted" -> status ``OWNER_APPROVED`` with the date; "Approve with my
  edit" -> the edited text (it must pass the same checks, else it is refused and named) with
  ``edited: true``; "Reject" -> ``REJECTED``.  A block with no tick, or more than one, is left
  as it is.  The corpus version goes up by one when anything changed.
* Part B: when every entry is ticked "Approve", the glossary is recorded owner-approved
  (``approvals.project_owner: approved`` with the date, both copies); its status stays
  PROVISIONAL until the reviewer approves.  Otherwise nothing changes and the open entries
  are listed.
* Part C (panel texts) is recorded by hand in ``docs/LAUNCH_CHECKLIST.md`` and in
  :data:`PANEL_TEXTS_APPROVED_ON` (NEXT-ASTRO-VIEW-01: approved 2026-12-04, C14-C16 changed).

Owner-only approval of astrology wording is labelled "owner-approved, not independently
certified" (owner decision, 2026-12-02).
"""

import argparse
import json
import re
import sys
from collections.abc import Sequence
from dataclasses import dataclass
from datetime import date
from pathlib import Path
from typing import Final

from astrologer.application.plain_words_panel import (
    DASHA_ORDER_SENTENCE,
    DASHA_START_SENTENCE,
    GENERAL_APPROVAL_LEAD,
    GENERAL_APPROVAL_TIMING_NOTE,
    LAGNA_SENTENCE,
    PROVISIONAL_LEAD,
    RULE_LEAD,
    RUNNING_SENTENCE,
    TIMING_NOTES,
    TIMING_RULE_LEAD,
)
from astrologer.knowledge.glossary import GLOSSARY_FILE, Glossary, active_glossary
from astrologer.knowledge.plain_words_paraphrases import (
    CORPUS_FILE,
    OWNER_APPROVED_LABEL,
    CatalogueRule,
    OwnerApproval,
    ParaphraseCorpus,
    ParaphraseRecord,
    active_paraphrase_corpus,
    paraphrase_violation,
    rule_catalogue,
)

API_DATA: Final = Path(__file__).resolve().parent / "data"
REPO: Final = Path(__file__).resolve().parents[5]
DOCS_GLOSSARY: Final = REPO / "docs" / "glossary" / GLOSSARY_FILE

# The web panel's fixed texts (apps/web/src/components/PlainWords.tsx; a test keeps them equal).
WEB_PANEL_LABEL: Final = (
    "Prepared by JyotAI from the answer above with fixed texts, without AI; the evidence is "
    "the source of truth."
)
WEB_GLOSSARY_NOTE_PROVISIONAL: Final = (
    "Term explanations come from a provisional glossary, pending owner and expert review."
)
WEB_GLOSSARY_NOTE_OWNER: Final = (
    "Term explanations are owner-approved, not independently certified."
)

_KIND_LABELS: Final = {
    "reviewed": "reviewed rule",
    "timing": "reviewed timing rule",
    "provisional": "provisional rule",
    "timing_reading": "Career timing reading under general approval",
}
_DOMAIN_LABELS: Final = {"travel": "Residence away from birthplace"}
_MODEL_NAMES: Final = {"claude-haiku-5-5": "Claude Haiku 5.5", "claude-opus-5-5": "Claude Opus 5.5"}

# Engineering's notes on Part A (NEXT-PLAINWORDS-02, 2026-12-03).  Round 1: the owner's ticked
# sheet (``docs/review/plain-words-review.owner-2026-12-03.md``) recorded 34 records; ``--apply``
# refused six owner edits.  Round 2: the owner's written instruction of the same day for those six,
# ticked by engineering into ``docs/review/plain-words-review.owner-2026-12-03-round2.md`` and
# recorded with ``--apply`` (corpus v3, 40 of 40 owner-approved).  Keyed by rule id.
_ROUND2: Final = "Round 2 (2026-12-03): recorded as the owner's edit"
# NEXT-PANEL-FIX-2 (found while checking the new drafts): P5a and P5b share two sentences besides
# their closing one, which the panel says once (owner decision, 2026-12-12); these two it would say
# twice in a Career answer showing both readings, once both are approved.
_P5_SHARED: Final = (
    "Note (NEXT-PANEL-FIX-2): its middle sentences ('That word is about the quality of the "
    "period.' and 'The text names no result for work or status, so read it as context only.') are "
    "the same as the other P5 reading's. A Career answer can show both readings. NEXT-MATCHING-01 "
    "(owner decision, 2026-12-12): both approved as written, and any sentence a panel would say "
    "twice is shown only the first time, so the second reading's plain words leave these two "
    "sentences out; the record is unchanged."
)
ENGINEERING_NOTES: Final[dict[str, str]] = {
    "bphs.d1.house_lord.10.equals_9.v1": (
        f"{_ROUND2}, with engineering's fix 'family support, companions or friends, maternal "
        "devotion and worship' (round 1's 'good companions or friends' failed "
        "`evaluative_wording:good`)."
    ),
    "bphs.d1.house_lord.5.in_11.children.v1": (
        f"{_ROUND2}, ending with engineering's fix 'It does not establish children or their "
        "number, or give timing.' (round 1's 'does not guarantee children' failed "
        "`domain_wording:guarantee`). The owner's round-2 ending 'It does not say whether "
        "there will be children, how many, or when.' failed `new_meaning:will` (and without "
        "'will' it drops the 'number' limit), so the fix was used, as the owner instructed."
    ),
    "bphs.d1.house_lord.11.in_2_or_5.children.v1": (
        f"{_ROUND2}, ending with engineering's fix 'It does not establish children or timing.' "
        "(round 1's 'does not guarantee children' failed `domain_wording:guarantee`). The "
        "owner's round-2 ending 'It does not say whether there will be children or when.' "
        "failed `new_meaning:will` (and without 'will' it drops the 'timing' limit), so the fix "
        "was used, as the owner instructed."
    ),
    **{
        rule_id: (
            "NEXT-TIMING-FIX (2026-12-11): written by Claude Opus 5.5 in the engineering session, "
            "without an API call, for a timing reading still shown under the reviewer's general "
            "approval; it passed every check below and every wording guard strictly. "
            "Owner-approved as written (2026-12-12, NEXT-MATCHING-01); shown in the panel "
            "since. " + note
        )
        for rule_id, note in (
            (
                "provisional.bphs.timing.career.11th_lord.dasha.v1",
                "P2: the planet that rules the 11th house is named by its role, never by name.",
            ),
            (
                "provisional.bphs.timing.career.exchange_4_10.4th_lord.md.v1",
                "P5 (fourth lord): शुभ is left untranslated, as in the reading itself: the "
                "wording guard does not allow its English word ('auspicious') in any text the app "
                "writes, so the reader is pointed to the translation in the evidence. "
                + _P5_SHARED,
            ),
            (
                "provisional.bphs.timing.career.exchange_4_10.10th_lord.md.v1",
                "P5 (tenth lord): as for the fourth lord; the two readings stay separate. "
                + _P5_SHARED,
            ),
        )
    },
    # NEXT-PANEL-FIX (owner decision, 2026-12-12): P1, P3, P4 and P6 shown again (A44-A47);
    # NEXT-PANEL-FIX-2 (owner decision, the same day): their plain words drafted, DRAFT.
    **{
        rule_id: (
            "NEXT-PANEL-FIX-2 (2026-12-12): written by Claude Opus 5.5 in the engineering "
            f"session, without an API call, for {code}, shown again under the reviewer's general "
            "approval "
            "since NEXT-PANEL-FIX; it passed every check below and every wording guard strictly, "
            "at the first attempt. Owner-approved as written (2026-12-12, NEXT-MATCHING-01); "
            "shown in the panel since. " + note
        )
        for code, rule_id, note in (
            (
                "P1",
                "provisional.bphs.timing.career.10th_lord.dasha.v1",
                "The planet that rules the 10th house is named by its role, never by name. The "
                "question for Pandit Shastri (whether the verse speaks of the 8th lord) is "
                "unchanged: these plain words follow the wording the app shows.",
            ),
            (
                "P3",
                "provisional.bphs.timing.career.9th_lord.in_10.md.v1",
                "राज्य is kept with its reading (authority, office or status), as in the wording "
                "the app shows.",
            ),
            (
                "P4",
                "provisional.bphs.timing.career.5th_lord.in_10.md.v1",
                "सम्पत् is kept with its reading (prosperity, wealth or resources), as in the "
                "wording the app shows.",
            ),
            (
                "P6",
                "provisional.bphs.timing.career.5th_lord.joined_10th_lord.md.v1",
                "As for P5: शुभ is left untranslated (the wording guard does not allow its English "
                "word in any text the app writes), and 'as the edition's Hindi reads it' is kept. "
                "Its middle sentence is worded differently from P5's, so a panel showing both "
                "repeats no sentence.",
            ),
        )
    },
    "bphs.d1.house_lord.10.equals_1.v1": (
        f"{_ROUND2}, with 'greater comfort later in life' (round 1's 'more comfort' failed "
        "`ranking_wording:more`)."
    ),
    "provisional.bphs.d1.house_lord.2.equals_10.wealth.v1": (
        f"{_ROUND2} plus the second sentence 'This is what the text says.' (round 1's single "
        "sentence failed `sentence_count`)."
    ),
    "provisional.bphs.d1.house_lord.2.equals_5.wealth.v1": (
        f"{_ROUND2} plus the second sentence 'This is what the text says.' (round 1's single "
        "sentence failed `sentence_count`)."
    ),
}
# Part C (NEXT-ASTRO-VIEW-01): the owner's UX sign-off of the panel texts, 2026-12-04 (handed-back
# sheet ``docs/review/plain-words-review.owner-2026-12-04.md``): C1-C13 and C17-C24 approved as
# written; C14-C16 changed on the owner's instruction (the paraphrase line no longer quotes the
# statement, which the answer shows just above; template v2).  Recorded here and in
# ``docs/LAUNCH_CHECKLIST.md``; the sheet then shows no checkboxes for Part C.
PANEL_TEXTS_APPROVED_ON: Final[date | None] = date(2026, 12, 4)
PANEL_TEXT_NOTES: Final[dict[str, str]] = {
    title: (
        "Changed on the owner's instruction (2026-12-04): it no longer quotes the statement, "
        "which the answer shows just above. Was: '" + old + "'."
    )
    for title, old in (
        (
            "Rule paraphrase line",
            'The reviewed rule above reads: "{statement}" In plain words ({label}): {text}',
        ),
        (
            "Timing rule paraphrase line",
            'The reviewed timing rule above reads: "{statement}" In plain words ({label}): {text}',
        ),
        (
            "Provisional item paraphrase line (with the item's own badge)",
            'The provisional item above reads: "{statement}" In plain words ({label}): {text}',
        ),
    )
}
# NEXT-GENERAL-APPROVAL (2026-12-11): the owner asked for the panel to follow the answers now
# that items under the reviewer's general approval are shown by default.  Engineering wrote these
# two texts (C25, C26); NEXT-MATCHING-01: the owner approved both as written on 2026-12-12
# (handed-back sheet ``docs/review/plain-words-review.owner-2026-12-12.md``, "owner-approved, not
# independently certified").  A text in use that still awaits the owner's sign-off goes in
# :data:`PANEL_TEXTS_AWAITING_SIGN_OFF`; none does now.
PANEL_TEXTS_APPROVED_LATER: Final[dict[str, date]] = {
    "General-approval item paraphrase line (with the general-approval label)": date(2026, 12, 12),
    "Timing note, added when the answer shows timing readings under general approval": date(
        2026, 12, 12
    ),
}
PANEL_TEXTS_AWAITING_SIGN_OFF: Final[frozenset[str]] = frozenset()
# Glossary entries the deterministic panel never shows, and why.
GLOSSARY_NOTES: Final[dict[str, str]] = {
    "calculated_fact": (
        "Reworded in glossary v2 (2026-12-03, on the owner's instruction): its last sentence "
        "read 'The AI that writes this explanation never calculates them; it only explains the "
        "facts shown above.', wrong for a panel no AI writes. Owner-approved in this v2 wording "
        "with the whole glossary (2026-12-04). Still not shown by the deterministic panel "
        "(it describes the panel itself; kept out until the owner decides otherwise)."
    ),
    "no_date_or_ranking": (
        "Not shown as a term by the deterministic panel: the panel's timing note (Part C) says "
        "the same in each answer's own words."
    ),
}


def panel_texts() -> list[tuple[str, str]]:
    """Part C: the deterministic panel's fixed texts, for the owner's UX sign-off."""
    texts = [
        ("Panel label (under the heading 'In plain words')", WEB_PANEL_LABEL),
        ("Glossary note while the glossary is not owner-approved", WEB_GLOSSARY_NOTE_PROVISIONAL),
        ("Glossary note once the owner approves the glossary", WEB_GLOSSARY_NOTE_OWNER),
        ("Walkthrough: the Lagna", LAGNA_SENTENCE),
        ("Walkthrough: a house's sign", "Your {nth} house is {sign}."),
        (
            "Walkthrough: the sign's ruler (the house lord)",
            "{Sign} is ruled by {planet}, so {planet} is your {nth} lord. (A planet that "
            "already rules another house named above: '… is your {nth} lord as well.')",
        ),
        (
            "Walkthrough: the lord's placement (given once per planet)",
            "{Planet} is placed in {sign}, your {nth} house.",
        ),
        (
            "Walkthrough: one kāraka",
            "{Planet}, the kāraka JyotAI shows for {domain}, is placed in {sign}, your {nth} "
            "house. (Already placed above as a lord: '{Planet} is also the kāraka JyotAI shows "
            "for {domain}.')",
        ),
        (
            "Walkthrough: several kārakas",
            "The kārakas JyotAI shows for {domain} are {planets}. {Planet} is placed in {sign}, "
            "your {nth} house.",
        ),
        ("Dasha walkthrough: the start", DASHA_START_SENTENCE),
        ("Dasha walkthrough: the fixed order", DASHA_ORDER_SENTENCE),
        ("Dasha walkthrough: running periods", RUNNING_SENTENCE),
        (
            "Dasha walkthrough: periods the answer names",
            "Periods the answer names: {periods}. (When the running periods are among them: "
            "'Other periods the answer names: …')",
        ),
        (
            "Rule paraphrase line",
            RULE_LEAD.replace("{label}", OWNER_APPROVED_LABEL),
        ),
        (
            "Timing rule paraphrase line",
            TIMING_RULE_LEAD.replace("{label}", OWNER_APPROVED_LABEL),
        ),
        (
            "Provisional item paraphrase line (with the item's own badge)",
            PROVISIONAL_LEAD.replace("{label}", OWNER_APPROVED_LABEL),
        ),
    ]
    situations = {
        "comparison": "Timing note: a comparison of two years",
        "MATCH": "Timing note: Career, a reviewed timing rule matches",
        "NO_MATCH": "Timing note: Career, no reviewed timing rule matches",
        "UNKNOWN": "Timing note: Career, timing rules could not be checked",
        "UNSUPPORTED": "Timing note: a timing question no reviewed method answers",
        "natal": "Timing note: Career, a birth-chart (natal) answer",
        "domain_periods": "Timing note: another area, the answer lists periods",
        "domain_natal": "Timing note: another area, a birth-chart answer",
    }
    texts += [(situations[key], TIMING_NOTES[key]) for key in situations]
    # Last, so C1-C24 keep their numbers.
    texts += [
        (
            "General-approval item paraphrase line (with the general-approval label)",
            GENERAL_APPROVAL_LEAD.replace("{label}", OWNER_APPROVED_LABEL),
        ),
        (
            "Timing note, added when the answer shows timing readings under general approval",
            GENERAL_APPROVAL_TIMING_NOTE,
        ),
    ]
    return texts


def matching_texts() -> list[tuple[str, str]]:
    """Part D (NEXT-MATCHING-01): the fixed texts of "Match two charts", in use and awaiting the
    owner's sign-off; the walkthrough filled from a synthetic pair (an example of its values)."""
    from astrologer.application.matching import (
        MARS_HEADING_LINE,
        MATCHING_PANEL_LABEL,
        NO_EXCEPTIONS_LINE,
        NO_VERDICT_LINE,
        PENDING_READINGS_LINE,
        TOTAL_LINE,
        build_matching,
    )
    from astrologer.application.matching_questions import MATCHING_REPLIES
    from astrologer.astrology.ashtakoot import COMPARES, KOOTA_NAMES, MatchSide
    from astrologer.astrology.chart import ChartEngine
    from astrologer.astrology.swiss_ephemeris import SwissEphemerisProvider
    from astrologer.birth.models import BirthInput

    texts = [
        ("Panel label (under 'In plain words')", MATCHING_PANEL_LABEL),
        ("Total line", TOTAL_LINE),
        ("Note: no verdict", NO_VERDICT_LINE),
        ("Note: no exception applied", NO_EXCEPTIONS_LINE),
        ("Mars heading line", MARS_HEADING_LINE),
        ("Note: readings pending", PENDING_READINGS_LINE),
        *((f"What it compares: {KOOTA_NAMES[k]}", line) for k, line in COMPARES.items()),
        *(
            (f"Reply to a question beside a match: {kind.value}", line)
            for kind, line in MATCHING_REPLIES.items()
        ),
    ]
    engine = ChartEngine(SwissEphemerisProvider())
    first, second = (
        engine.calculate(
            BirthInput.model_validate(
                {
                    "birth_date": day,
                    "birth_time": clock,
                    "timezone": "Asia/Kolkata",
                    "latitude": lat,
                    "longitude": lon,
                }
            )
        )
        for day, clock, lat, lon in (
            ("1995-02-20", "18:00:00", 13.08, 80.27),
            ("1992-08-08", "12:00:00", 22.57, 88.36),
        )
    )
    example = build_matching(first, second, first_side=MatchSide.BRIDE)
    assert example.plain_words is not None
    texts += [
        (
            f"Walkthrough ({paragraph.koota.value if paragraph.koota else paragraph.topic})",
            paragraph.text,
        )
        for paragraph in example.plain_words.paragraphs
    ]
    return texts


def _cell(text: str) -> str:
    return " ".join(text.split()).replace("|", "\\|")


def _model_name(model_id: str) -> str:
    return f"{_MODEL_NAMES.get(model_id, model_id)} (`{model_id}`)"


def render(
    corpus: ParaphraseCorpus,
    glossary: Glossary,
    catalogue: Sequence[CatalogueRule] | None = None,
) -> str:
    """The review sheet as Markdown."""
    rules = tuple(catalogue if catalogue is not None else rule_catalogue())
    records = {record.rule_id: record for record in corpus.records}
    statuses = [record.status for record in corpus.records]
    lines = [
        '# "In plain words": owner review of paraphrases, glossary and panel texts',
        "",
        "Generated by `cd apps/api && uv run python -m astrologer.knowledge.plain_words_review "
        "--write ../../docs/review/plain-words-review.md` (NEXT-PLAINWORDS-01). Edit only the "
        "checkboxes and the `Edit:` / `Change:` lines; engineering records them with `--apply`.",
        "",
        f"- Paraphrase corpus `{corpus.release_id}`: {len(corpus.records)} records for "
        f"{len(rules)} rules; {statuses.count('DRAFT')} DRAFT, "
        f"{statuses.count('OWNER_APPROVED')} OWNER_APPROVED, "
        f"{statuses.count('REJECTED')} REJECTED.",
        f"- Glossary `{glossary.glossary_id}@{glossary.version}`: {len(glossary.entries)} "
        f"entries, status {glossary.status}, project owner {glossary.approvals.project_owner}"
        + (
            f" ({glossary.approvals.project_owner_on.isoformat()})"
            if glossary.approvals.project_owner_on
            else ""
        )
        + f", reviewer {glossary.approvals.reviewer}.",
        "- The panel shows a paraphrase only once it is approved here, labelled "
        f'"{OWNER_APPROVED_LABEL}"; until then it shows nothing for that rule. The admitted '
        "text is never changed: the answer quotes it as before, and the panel's paraphrase line "
        "refers to it ('the reviewed rule above') without quoting it again (Part C, C14 to C16, "
        "owner's change of 2026-12-04). Promotion to 'reviewed' needs the independent reviewer "
        "(Pandit Shastri).",
        "",
        "## How to review",
        "",
        (
            f"1. **Part A** ({statuses.count('DRAFT')} of {len(rules)} rules still open; about "
            "two to five minutes each): compare the admitted text (left) with the draft (right). "
            "Tick exactly one box per open rule: `Approve as drafted`; `Approve with "
            "my edit` and write your text after `Edit:` on the same line (two to four sentences; "
            "it must pass the same checks as the draft, or `--apply` names the check it failed); "
            "or `Reject` (the panel then shows nothing for that rule; a new draft can be asked "
            "for)."
            if statuses.count("DRAFT")
            else f"1. **Part A** is complete: no rule is open ({statuses.count('OWNER_APPROVED')} "
            f"of {len(rules)} owner-approved, {statuses.count('REJECTED')} rejected). Nothing to "
            "tick."
        ),
        (
            "2. **Part B** is complete: the glossary is owner-approved "
            f"({glossary.approvals.project_owner_on.isoformat()}, "
            f'"{OWNER_APPROVED_LABEL}"; open item 29 closed). Nothing to tick.'
            if glossary.approvals.project_owner == "approved"
            and glossary.approvals.project_owner_on is not None
            else "2. **Part B** (23 glossary entries, about 45 to 60 minutes; open item 29): "
            "tick `Approve` or `Change requested` and write the change after `Change:`."
        ),
        (
            "3. **Part C** is complete: C1 to C24 are owner-approved "
            f"({PANEL_TEXTS_APPROVED_ON.isoformat()}; C14 to C16 as changed by the owner), C25 "
            "and C26 too (2026-12-12, as written). Nothing to tick."
            if PANEL_TEXTS_APPROVED_ON is not None and not PANEL_TEXTS_AWAITING_SIGN_OFF
            else "3. **Part C**: C1 to C24 are owner-approved; tick `Approve` or `Change "
            "requested` for each text still open."
            if PANEL_TEXTS_APPROVED_ON is not None
            else "3. **Part C** (the panel's fixed texts; UX sign-off): tick `Approve` or "
            "`Change requested`."
        ),
        '4. **Part D** (NEXT-MATCHING-01): the texts of "Match two charts", in use, await your '
        "sign-off: tick `Approve` or `Change requested`.",
        "5. Hand the sheet back with the date of approval. Engineering runs `--apply` with "
        "that date, re-renders this sheet and records Parts C and D in "
        "`docs/LAUNCH_CHECKLIST.md`.",
        "",
        "Every draft below already passed the automated checks: two to four sentences; no "
        "number, date, planet, sign, nakshatra, house, technical term or Sanskrit word the "
        "admitted text lacks; no interpretive or outcome word the admitted text lacks; every "
        "limit kept ('by itself', each item of 'does not establish/guarantee', 'context', the "
        "attribution to the text); the ranking, evaluative, certainty, banned-term, "
        "children and domain wording guards; no fear-based wording. The checks cannot judge "
        "sense; that is the owner's reading.",
        "",
        "## Engineering notes on the drafts",
        "",
    ]
    for rule_id, note in ENGINEERING_NOTES.items():
        lines.append(f"- `{rule_id}`: {note}")
    lines += ["", f"## Part A. Rule paraphrases ({len(rules)})", ""]
    for index, rule in enumerate(rules, 1):
        record = records.get(rule.rule_id)
        domain = _DOMAIN_LABELS.get(rule.domain, rule.domain.title())
        lines += [
            f"### A{index}. {domain} · {_KIND_LABELS[rule.kind]} · `{rule.rule_id}` "
            f"({rule.rule_version})",
            "",
            "| Admitted text (unchanged in the answer) | "
            f"{'Paraphrase' if record and record.status != 'DRAFT' else 'Draft paraphrase'} |",
            "| --- | --- |",
            f"| {_cell(rule.statement)} | {_cell(record.text) if record else '(no draft)'} |",
            "",
        ]
        if record is None:
            lines += ["No draft yet.", ""]
            continue
        bound = record.statement_sha256 == rule.statement_sha256
        drafted = record.drafted_by
        meta = (
            f"Source: {rule.reference}. Draft: {_model_name(drafted.model_id)}, prompt "
            f"`{drafted.prompt_version}`, {drafted.drafted_on.isoformat()}, "
            f"{drafted.attempts} attempt{'s' if drafted.attempts != 1 else ''}. Status: "
            f"**{record.status}**"
        )
        if record.owner_approval is not None:
            meta += (
                f" ({record.owner_approval.approved_on.isoformat()}"
                f"{', edited by the owner' if record.owner_approval.edited else ''})"
            )
        meta += (
            f". Bound to the displayed statement (SHA-256 `{record.statement_sha256[:12]}…`)."
            if bound
            else ". **Stale: the statement changed since this draft; it cannot be shown.**"
        )
        lines += [meta, ""]
        if record.status == "DRAFT":
            lines += [
                "- [ ] Approve as drafted",
                "- [ ] Approve with my edit",
                "- [ ] Reject",
                "",
                "Edit:",
                "",
            ]
    lines += [f"## Part B. Glossary entries ({len(glossary.entries)}; open item 29)", ""]
    for index, entry in enumerate(glossary.entries, 1):
        lines += [
            f"### B{index}. `{entry.id}` · {entry.term}",
            "",
            f"> {_cell(entry.text)}",
            "",
            f"Aliases: {', '.join(entry.aliases)}.",
            "",
        ]
        if entry.id in GLOSSARY_NOTES:
            lines += [f"Note: {GLOSSARY_NOTES[entry.id]}", ""]
        if glossary.approvals.project_owner != "approved":
            lines += ["- [ ] Approve", "- [ ] Change requested", "", "Change:", ""]
    texts = panel_texts()
    lines += [f"## Part C. Panel texts ({len(texts)}; UX sign-off)", ""]
    lines += [
        "Words in braces are filled from the chart, the Dasha engine or the answer. Each "
        "domain answer shows: the walkthrough, the Dasha walkthrough, up to two of the "
        "astrologer's commentaries (Career and Marriage; each verbatim with its label, chosen as "
        "the Astrologer's view chooses them), each rule whose paraphrase is approved, at most "
        "three glossary entries (the domain's own terms first), the timing note, and each "
        "provisional rule or timing reading whose paraphrase is approved: one under the reviewer's "
        "general "
        "approval by default, a draft one with the beta toggle on.",
        "",
    ]
    for index, (title, text) in enumerate(texts, 1):
        lines += [f"### C{index}. {title}", "", f"> {_cell(text)}", ""]
        if title in PANEL_TEXT_NOTES:
            lines += [f"Note: {PANEL_TEXT_NOTES[title]}", ""]
        if PANEL_TEXTS_APPROVED_ON is not None and title not in PANEL_TEXTS_AWAITING_SIGN_OFF:
            approved_on = PANEL_TEXTS_APPROVED_LATER.get(title, PANEL_TEXTS_APPROVED_ON)
            lines += [f"Owner-approved ({approved_on.isoformat()}).", ""]
        else:
            lines += ["- [ ] Approve", "- [ ] Change requested", "", "Change:", ""]
    matching = matching_texts()
    lines += [
        f'## Part D. "Match two charts" texts ({len(matching)}; NEXT-MATCHING-01, in use)',
        "",
        "Written by engineering for the matching view (2026-12-13) and in use; they await your "
        "sign-off of the wording. Every one passes the matching guard (no verdict, advice, "
        "ranking, threshold, dosha, remedy or fear word). The walkthrough is shown filled from a "
        "synthetic pair (1995-02-20 18:00 Chennai, read on the bride's side, and 1992-08-08 "
        "12:00 Kolkata); its values change with each match. The replies to a child's sex, "
        "health and distress questions are the existing approved lines, unchanged.",
        "",
    ]
    for index, (title, text) in enumerate(matching, 1):
        lines += [
            f"### D{index}. {title}",
            "",
            f"> {_cell(text)}",
            "",
            "- [ ] Approve",
            "- [ ] Change requested",
            "",
            "Change:",
            "",
        ]
    return "\n".join(lines).rstrip() + "\n"


# --- applying the owner's ticks ----------------------------------------------------------------

_RULE_HEADING: Final = re.compile(r"^### A\d+\. .*?`(?P<rule_id>[^`]+)`", re.M)
_ENTRY_HEADING: Final = re.compile(r"^### B\d+\. `(?P<entry_id>[^`]+)`", re.M)
_TICK: Final = re.compile(r"^- \[[xX]\] (?P<choice>.+?)\s*$", re.M)
_EDIT: Final = re.compile(r"^Edit:[ \t]*(?P<text>.*)$", re.M)


@dataclass(frozen=True)
class Outcome:
    approved: tuple[str, ...]
    edited: tuple[str, ...]
    rejected: tuple[str, ...]
    refused: tuple[tuple[str, str], ...]
    unticked: tuple[str, ...]
    glossary_approved: bool
    glossary_open: tuple[str, ...]


def _blocks(text: str, heading: re.Pattern[str], key: str) -> dict[str, str]:
    matches = list(heading.finditer(text))
    blocks: dict[str, str] = {}
    for index, match in enumerate(matches):
        end = matches[index + 1].start() if index + 1 < len(matches) else len(text)
        part = text[match.end() : end]
        blocks[match.group(key)] = part.split("\n## ", 1)[0]
    return blocks


def apply_review(
    sheet: str,
    corpus: ParaphraseCorpus,
    glossary: Glossary,
    approved_on: date,
    catalogue: Sequence[CatalogueRule] | None = None,
) -> tuple[ParaphraseCorpus, Glossary, Outcome]:
    """The corpus and glossary with the sheet's ticks recorded, and what happened."""
    rules = {rule.rule_id: rule for rule in (catalogue or rule_catalogue())}
    records = {record.rule_id: record for record in corpus.records}
    approved: list[str] = []
    edited: list[str] = []
    rejected: list[str] = []
    unticked: list[str] = []
    refused: list[tuple[str, str]] = []
    for rule_id, block in _blocks(sheet, _RULE_HEADING, "rule_id").items():
        record = records.get(rule_id)
        if record is None or record.status != "DRAFT":
            continue
        choices = [match.group("choice") for match in _TICK.finditer(block)]
        if len(choices) != 1:
            unticked.append(rule_id)
            continue
        choice = choices[0]
        if choice.startswith("Reject"):
            records[rule_id] = record.model_copy(update={"status": "REJECTED"})
            rejected.append(rule_id)
            continue
        text = record.text
        is_edit = choice.startswith("Approve with my edit")
        if is_edit:
            match = _EDIT.search(block)
            text = " ".join((match.group("text") if match else "").split())
            if not text:
                refused.append((rule_id, "edit_missing"))
                continue
        rule = rules.get(rule_id)
        problem = (
            "unknown_rule"
            if rule is None
            else "stale_binding"
            if rule.statement_sha256 != record.statement_sha256
            else paraphrase_violation(text, rule)
        )
        if problem is not None:
            refused.append((rule_id, problem))
            continue
        records[rule_id] = ParaphraseRecord.model_validate(
            {
                **record.model_dump(),
                "text": text,
                "status": "OWNER_APPROVED",
                "owner_approval": OwnerApproval(approved_on=approved_on, edited=is_edit),
            }
        )
        (edited if is_edit else approved).append(rule_id)
    changed = bool(approved or edited or rejected)
    updated = corpus
    if changed:
        version = f"v{int(corpus.version.removeprefix('v')) + 1}"
        updated = ParaphraseCorpus.model_validate(
            {
                **corpus.model_dump(),
                "version": version,
                "records": [records[record.rule_id].model_dump() for record in corpus.records],
            }
        )
    entry_blocks = _blocks(sheet, _ENTRY_HEADING, "entry_id")
    open_entries = tuple(
        entry.id
        for entry in glossary.entries
        if [match.group("choice") for match in _TICK.finditer(entry_blocks.get(entry.id, ""))]
        != ["Approve"]
    )
    glossary_approved = glossary.approvals.project_owner != "approved" and not open_entries
    new_glossary = glossary
    if glossary_approved:
        new_glossary = Glossary.model_validate(
            {
                **glossary.model_dump(),
                "approvals": {
                    **glossary.approvals.model_dump(),
                    "project_owner": "approved",
                    "project_owner_on": approved_on,
                },
            }
        )
    return (
        updated,
        new_glossary,
        Outcome(
            approved=tuple(approved),
            edited=tuple(edited),
            rejected=tuple(rejected),
            refused=tuple(refused),
            unticked=tuple(unticked),
            glossary_approved=glossary_approved,
            glossary_open=open_entries if glossary.approvals.project_owner != "approved" else (),
        ),
    )


def _write_json(path: Path, value: object) -> None:
    path.write_text(json.dumps(value, indent=2, ensure_ascii=False) + "\n")


def main(argv: Sequence[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description="Owner review sheet for 'In plain words'.")
    parser.add_argument("--write", type=Path, help="render the review sheet to this path")
    parser.add_argument("--apply", type=Path, help="record the ticks of this review sheet")
    parser.add_argument("--approved-on", type=date.fromisoformat, help="the approval date")
    args = parser.parse_args(argv)
    corpus = active_paraphrase_corpus()
    glossary = active_glossary()
    if args.apply is not None:
        if args.approved_on is None:
            parser.error("--apply needs --approved-on YYYY-MM-DD")
        corpus, glossary, outcome = apply_review(
            args.apply.read_text(), corpus, glossary, args.approved_on
        )
        _write_json(API_DATA / CORPUS_FILE, corpus.model_dump(mode="json"))
        if outcome.glossary_approved:
            for path in (API_DATA / GLOSSARY_FILE, DOCS_GLOSSARY):
                _write_json(path, glossary.model_dump(mode="json", exclude_none=True))
        print(json.dumps(outcome.__dict__, indent=2, default=list))
    if args.write is not None:
        args.write.write_text(render(corpus, glossary))
    return 0


if __name__ == "__main__":
    sys.exit(main())
