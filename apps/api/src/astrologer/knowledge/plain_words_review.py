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
* Part D (NEXT-YOGAS-01): each text of "Match two charts" ticked "Approve" is recorded in
  :data:`MATCHING_TEXTS_FILE` with the date and the SHA-256 of the text as the sheet shows it, so a
  text that changes later shows on the sheet again; "Change requested" is listed, nothing else.
  Parts E (NEXT-YOGAS-01) and F (NEXT-TRANSITS-01, "Transits now") are recorded the same way.

Owner-only approval of astrology wording is labelled "owner-approved, not independently
certified" (owner decision, 2026-12-02).
"""

import argparse
import hashlib
import json
import re
import sys
from collections.abc import Sequence
from dataclasses import dataclass
from datetime import UTC, date, datetime
from functools import cache
from pathlib import Path
from typing import TYPE_CHECKING, Final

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
    rules_to_paraphrase,
)

if TYPE_CHECKING:
    from astrologer.astrology.chart import Chart
    from astrologer.astrology.yogas import YogaFact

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
# Parts D and E (recorded since NEXT-YOGAS-01): the owner's sign-off of the "Match two charts"
# texts (D) and the "Yogas in your chart" texts (E), one record per text, bound to the text's
# SHA-256 as the sheet shows it.
MATCHING_TEXTS_FILE: Final = "jyotish-plain-words-texts.json"
MATCHING_TOTAL_NOTE_TITLE: Final = "Note under the total (owner's text with engineering's fix)"
CONSULTATION_COMPATIBILITY_TITLE: Final = (
    "Consultation reply: guna milan, kundli milan or a match (points to Match two charts)"
)
CONSULTATION_MANGAL_TITLE: Final = (
    "Consultation reply: Manglik or Mangal dosha (points to Match two charts)"
)
MATCHING_TEXT_NOTES: Final[dict[str, str]] = {
    CONSULTATION_COMPATIBILITY_TITLE: (
        "NEXT-YOGAS-01 (owner, 2026-12-14: route these questions to a one-line reply pointing to "
        "'Match two charts'): written by engineering. It replaced \"Compatibility and guna milan "
        "need both partners' charts, and JyotAI reads one chart only, so it can't assess a "
        'match." It passes the marriage and matching guards.'
    ),
    CONSULTATION_MANGAL_TITLE: (
        "NEXT-YOGAS-01: as above, keeping the no-verdict wording of the match view's own Mars "
        "reply (D16). It replaced \"JyotAI doesn't offer Mangal (Mars) checks for marriage; no "
        'reviewed method for them is in the app." It passes the marriage and matching guards.'
    ),
    MATCHING_TOTAL_NOTE_TITLE: (
        "NEXT-YOGAS-01: the owner's text (2026-12-14) read 'Traditional tables differ slightly "
        "between sources, so other software may show a point or so more or less.' It failed the "
        "ranking guard (`ranking_wording:more`, and 'less' too), so engineering's fix kept every "
        "other word and reads 'either way'; the owner approved the fix on 2026-12-20."
    ),
}


def text_sha256(text: str) -> str:
    """The SHA-256 of a text as the sheet shows it (whitespace collapsed)."""
    return hashlib.sha256(" ".join(text.split()).encode()).hexdigest()


def matching_text_approvals() -> dict[str, dict[str, str]]:
    """The recorded Part D approvals, by title: ``{"text_sha256": ..., "approved_on": ...}``."""
    path = API_DATA / MATCHING_TEXTS_FILE
    if not path.is_file():
        return {}
    data = json.loads(path.read_text())
    return {
        item["title"]: {"text_sha256": item["text_sha256"], "approved_on": item["approved_on"]}
        for item in data["approvals"]
    }


def matching_text_approved_on(
    title: str, text: str, approvals: dict[str, dict[str, str]] | None = None
) -> str | None:
    """The date ``text`` (under ``title``) was owner-approved, if it is the text approved."""
    record = (approvals if approvals is not None else matching_text_approvals()).get(title)
    if record is None or record["text_sha256"] != text_sha256(text):
        return None
    return record["approved_on"]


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
    from astrologer.application.marriage import COMPATIBILITY_REPLY, MANGAL_REPLY
    from astrologer.application.matching import (
        MARS_HEADING_LINE,
        MATCHING_PANEL_LABEL,
        NO_EXCEPTIONS_LINE,
        NO_VERDICT_LINE,
        PENDING_READINGS_LINE,
        TOTAL_LINE,
        TOTAL_NOTE_LINE,
        build_matching,
    )
    from astrologer.application.matching_questions import MATCHING_REPLIES
    from astrologer.astrology.ashtakoot import COMPARES, KOOTA_NAMES, MatchSide
    from astrologer.astrology.chart import ChartEngine
    from astrologer.astrology.swiss_ephemeris import SwissEphemerisProvider
    from astrologer.birth.models import BirthInput
    from astrologer.knowledge.matching_interpretation import active_matching_interpretation
    from astrologer.knowledge.owner_approval import before_owner_approval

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
    # The fixed texts only: the readings have their own pack (``matching_review_pack``).
    example = build_matching(
        first,
        second,
        first_side=MatchSide.BRIDE,
        interpretation=before_owner_approval(active_matching_interpretation()),
    )
    assert example.plain_words is not None
    texts += [
        (
            f"Walkthrough ({paragraph.koota.value if paragraph.koota else paragraph.topic})",
            paragraph.text,
        )
        for paragraph in example.plain_words.paragraphs
    ]
    # NEXT-YOGAS-01: last, so D1-D31 keep their numbers.
    texts.append((MATCHING_TOTAL_NOTE_TITLE, TOTAL_NOTE_LINE))
    texts += [
        (CONSULTATION_COMPATIBILITY_TITLE, COMPATIBILITY_REPLY),
        (CONSULTATION_MANGAL_TITLE, MANGAL_REPLY),
    ]
    return texts


YOGA_EXAMPLE_START: Final = date(1990, 1, 1)


@cache
def yoga_example_charts() -> dict[str, tuple[date, "Chart", "YogaFact"]]:
    """For each kind of yoga, the first synthetic birth (noon at New Delhi, day by day from
    1990-01-01) whose D1 meets its condition, with the chart: the sheet's worked examples."""
    from datetime import timedelta

    from astrologer.astrology.chart import ChartEngine
    from astrologer.astrology.swiss_ephemeris import SwissEphemerisProvider
    from astrologer.astrology.yogas import YogaKind, detect_yogas
    from astrologer.birth.models import BirthInput

    engine = ChartEngine(SwissEphemerisProvider())
    found: dict[str, tuple[date, Chart, YogaFact]] = {}
    day = YOGA_EXAMPLE_START
    while len(found) < len(YogaKind) and day.year < 1995:
        chart = engine.calculate(
            BirthInput.model_validate(
                {
                    "birth_date": day.isoformat(),
                    "birth_time": "12:00:00",
                    "timezone": "Asia/Kolkata",
                    "latitude": 28.61,
                    "longitude": 77.21,
                }
            )
        )
        for fact in detect_yogas(chart):
            if fact.kind.value not in found:
                found[fact.kind.value] = (day, chart, fact)
        day += timedelta(days=1)
    return found


# The web's own texts of the section (``apps/web/src/components/Yogas.tsx``; tested to occur there).
WEB_YOGA_TEXTS: Final[tuple[tuple[str, str], ...]] = (
    ("Section heading (web)", "Yogas in your chart"),
    ("Section eyebrow (web)", "Calculated facts"),
    ("Sources heading (web)", "Sources for the conditions"),
    ("While loading (web)", "Checking the yogas in your chart…"),
    ("If the yogas cannot be loaded (web)", "The yogas are temporarily unavailable."),
    ("Labels of each yoga (web)", "Condition: · In your chart: · Planets: · Houses: · Source:"),
)


def yoga_texts() -> list[tuple[str, str]]:
    """Part E (NEXT-YOGAS-01, DRAFT): the fixed texts of "Yogas in your chart", then for each kind
    of yoga a worked example of how a chart meets it and of its walkthrough."""
    from astrologer.application.yogas import NAMES, _met, _walkthrough, fixed_texts

    texts = [(f"Yogas: {title}", text) for title, text in fixed_texts()]
    texts += [(f"Yogas: {title}", text) for title, text in WEB_YOGA_TEXTS]
    for day, chart, fact in yoga_example_charts().values():
        name = NAMES[fact.kind]
        texts += [
            (f"Yogas: how a chart meets it, {name} (example: {day.isoformat()})", _met(fact)),
            (f"Yogas: walkthrough, {name} (example: {day.isoformat()})", _walkthrough(chart, fact)),
        ]
    # NEXT-TRANSITS-01 (DRAFT): Gajakesari yoga's second clause, last so E1-E57 keep their numbers.
    from astrologer.application.yogas import GAJAKESARI_SECOND_CONDITION

    day, chart, fact = gajakesari_second_clause_example()
    texts += [
        (
            "Yogas: Condition: Gajakesari yoga, the verse's second condition",
            GAJAKESARI_SECOND_CONDITION,
        ),
        (
            f"Yogas: how a chart meets it, Gajakesari yoga's second condition (example: "
            f"{day.isoformat()})",
            _met(fact),
        ),
        (
            f"Yogas: walkthrough, Gajakesari yoga's second condition (example: {day.isoformat()})",
            _walkthrough(chart, fact),
        ),
    ]
    return texts


@cache
def gajakesari_second_clause_example() -> tuple[date, "Chart", "YogaFact"]:
    """The first synthetic birth (noon at New Delhi, day by day from 1990-01-01) whose D1 meets
    Gajakesari yoga's second clause only (the Moon aspected by Venus, Jupiter and Mercury)."""
    from datetime import timedelta

    from astrologer.astrology.chart import ChartEngine
    from astrologer.astrology.swiss_ephemeris import SwissEphemerisProvider
    from astrologer.astrology.yogas import gajakesari_yoga
    from astrologer.birth.models import BirthInput

    engine = ChartEngine(SwissEphemerisProvider())
    day = YOGA_EXAMPLE_START
    while day.year < 1995:
        chart = engine.calculate(
            BirthInput.model_validate(
                {
                    "birth_date": day.isoformat(),
                    "birth_time": "12:00:00",
                    "timezone": "Asia/Kolkata",
                    "latitude": 28.61,
                    "longitude": 77.21,
                }
            )
        )
        facts = gajakesari_yoga(chart)
        if facts and facts[0].gajakesari_clauses == ("moon_aspected_by_three",):
            return day, chart, facts[0]
        day += timedelta(days=1)
    raise LookupError("no second-clause example before 1995")


# Part F (NEXT-TRANSITS-01): the web's own texts of "Transits now" and of combustion on the planet
# cards (``apps/web/src/components/Transits.tsx`` and ``Workspace.tsx``; tested to occur there).
WEB_TRANSIT_TEXTS: Final[tuple[tuple[str, str], ...]] = (
    ("Section heading (web)", "Transits now"),
    ("Section eyebrow (web)", "Calculated facts"),
    ("Date field and buttons (web)", "Date · Show transits · Today"),
    ("While loading (web)", "Calculating the transits…"),
    ("If the transits cannot be loaded (web)", "The transits are temporarily unavailable."),
    ("Headings of the two groups (web)", "Saturn and Jupiter · The other planets"),
    ("Labels of each planet (web)", "From your Lagna: · From your Moon: · Entered: · Leaves:"),
    (
        "Pointer in the Transits tab (web)",
        "Each planet's house from your Lagna and your Moon, with its dates: see Transits now "
        "below.",
    ),
    ("Planet card: combustion (web)", "Combust"),
    (
        "Planet card: what combust means (web)",
        "Combust: within {orb}° of the Sun (calculated fact)",
    ),
    ("Planet details: combustion column (web)", "Combust · Not combust"),
)
TRANSIT_EXAMPLE_BIRTH: Final = {
    "birth_date": "1990-01-21",
    "birth_time": "12:00:00",
    "timezone": "Asia/Kolkata",
    "latitude": 28.61,
    "longitude": 77.21,
}
TRANSIT_EXAMPLE_DATE: Final = date(2026, 12, 20)
# Unused for a dated example (the date's noon is the instant); kept explicit for instant_for.
TRANSIT_EXAMPLE_DATE_NOW: Final = datetime(2026, 12, 20, tzinfo=UTC)


def transit_texts() -> list[tuple[str, str]]:
    """Part F (NEXT-TRANSITS-01, DRAFT): the fixed texts of "Transits now" and the consultation's
    transit lines, the web's own texts, then the walkthrough filled from a synthetic chart."""
    from astrologer.application.transits import build_transits, fixed_texts, instant_for
    from astrologer.astrology.chart import ChartEngine
    from astrologer.astrology.gochara import GocharaEngine
    from astrologer.astrology.swiss_ephemeris import SwissEphemerisProvider
    from astrologer.birth.models import BirthInput

    texts = [(f"Transits: {title}", text) for title, text in fixed_texts()]
    texts += [(f"Transits: {title}", text) for title, text in WEB_TRANSIT_TEXTS]
    provider = SwissEphemerisProvider()
    birth = BirthInput.model_validate(TRANSIT_EXAMPLE_BIRTH)
    example = build_transits(
        ChartEngine(provider).calculate(birth),
        GocharaEngine(provider),
        instant=instant_for(TRANSIT_EXAMPLE_DATE, birth.timezone, TRANSIT_EXAMPLE_DATE_NOW),
        requested_date=TRANSIT_EXAMPLE_DATE,
    )
    assert example.plain_words is not None
    texts += [
        (
            f"Transits: walkthrough, {paragraph.heading or paragraph.topic} (example: "
            f"{TRANSIT_EXAMPLE_DATE.isoformat()})",
            paragraph.text,
        )
        for paragraph in example.plain_words.paragraphs
        if paragraph.topic in ("basis", "sign")
    ]
    return texts


# Part G (NEXT-VARGAS-01): the web's own texts of the divisional charts
# (``apps/web/src/components/Vargas.tsx`` and ``QuestionAnalysis.tsx``; tested to occur there).
WEB_VARGA_TEXTS: Final[tuple[tuple[str, str], ...]] = (
    ("Chart page: tabs (web)", "D2 · D4 · D7 · D24"),
    ("Chart page: while loading (web)", "Calculating the divisional charts…"),
    (
        "Chart page: if the charts cannot be loaded (web)",
        "The divisional charts are temporarily unavailable.",
    ),
    ("Chart page: the note's heading (web)", "{name} · calculated facts"),
    ("Chart page: the verse (web)", "Calculated by · The verse"),
    ("Chart page: the table's heading (web)", "{name} positions"),
    (
        "Chart page: table columns (web)",
        "Body · In the D1 · Part · Sign · House · Same sign as in the D1",
    ),
    (
        "Chart page: the part and same-sign cells (web)",
        "First half · Second half · the Sun's hora · the Moon's hora · {n} of {parts} · "
        "Yes (vargottama) · No",
    ),
    (
        "Answer: section headings (web)",
        "Calculated D2 (Hora) factors · Calculated D4 (Chaturthamsha) factors · Calculated D7 "
        "(Saptamsha) factors · Calculated D24 (Chaturvimshamsha) factors",
    ),
    (
        "Answer and chart page: walkthrough heading (web)",
        "In plain words: how each sign is worked out",
    ),
)
VARGA_EXAMPLE_BIRTH: Final = TRANSIT_EXAMPLE_BIRTH
VARGA_EXAMPLE_AREAS: Final = (
    ("wealth", (2, 11), ("jupiter",)),
    ("property", (4,), ("mars", "jupiter", "venus")),
    ("children", (5,), ("jupiter",)),
    ("education", (5,), ("mercury",)),
)


def varga_texts() -> list[tuple[str, str]]:
    """Part G (NEXT-VARGAS-01, DRAFT): the fixed texts of the divisional charts, the web's own
    texts, then for each area the answer's section and its walkthrough filled from a synthetic
    chart."""
    from astrologer.application.answer import _d1_fact_values
    from astrologer.application.vargas import (
        DOMAIN_VARGAS,
        SHORT,
        answer_vargas,
        fixed_texts,
        varga_answer_sentences,
    )
    from astrologer.astrology.chart import ChartEngine
    from astrologer.astrology.swiss_ephemeris import SwissEphemerisProvider
    from astrologer.birth.models import BirthInput

    texts = [(f"Vargas: {title}", text) for title, text in fixed_texts()]
    texts += [(f"Vargas: {title}", text) for title, text in WEB_VARGA_TEXTS]
    chart = ChartEngine(SwissEphemerisProvider()).calculate(
        BirthInput.model_validate(VARGA_EXAMPLE_BIRTH)
    )
    facts = _d1_fact_values(chart)
    day = VARGA_EXAMPLE_BIRTH["birth_date"]
    for area, houses, karakas in VARGA_EXAMPLE_AREAS:
        kind = DOMAIN_VARGAS[area]
        short = SHORT[kind]
        section = varga_answer_sentences(kind, area, chart, facts, houses, karakas)
        texts.append(
            (
                f"Vargas: {area.title()} answer, the {short} section (example: {day})",
                " ".join(sentence.text for sentence in section),
            )
        )
        block = answer_vargas(chart, area, facts, houses, karakas, include_panel=True)
        assert block is not None and block.plain_words is not None
        for paragraph in block.plain_words.paragraphs:
            if paragraph.topic == "point":
                body = paragraph.body or ""
                who = {"lagna": "the Lagna", "sun": "the Sun", "moon": "the Moon"}.get(
                    body, body.title()
                )
                texts.append(
                    (
                        f"Vargas: {area.title()} walkthrough, {who} in the {short} "
                        f"(example: {day})",
                        paragraph.text,
                    )
                )
    return texts


# Part I (NEXT-V150): the web's own texts of the Dasha timeline, "What the texts say for your chart"
# and the horoscope PDF's button (tested to occur in ``apps/web/src``).
WEB_V150_TEXTS: Final[tuple[tuple[str, str], ...]] = (
    ("Dasha timeline: heading (web)", "Your full Dasha timeline"),
    (
        "Dasha timeline: note (web)",
        "All nine Mahadashas of the Vimshottari sequence, from the one running at your birth. Open "
        "one to see its nine Antardashas. Each period ends on the day the next one begins.",
    ),
    (
        "Dasha timeline: the first Mahadasha (web)",
        "Already running at your birth; it began on {date}.",
    ),
    ("Dasha timeline: a period's status (web)", "Completed · Current · Upcoming · Before birth"),
    (
        "Dasha timeline: a date after all nine (web)",
        "The chosen date is after the ninth Mahadasha, so none of these periods is current.",
    ),
    ("Dasha timeline: while loading (web)", "Calculating your Dasha timeline…"),
    (
        "Dasha timeline: if it cannot be loaded (web)",
        "The Dasha timeline is temporarily unavailable.",
    ),
    ("What the texts say: heading (web)", "What the texts say for your chart"),
    (
        "What the texts say: the full wordings below it (web)",
        "Full wording of the approved readings",
    ),
    ("Horoscope PDF: button (web)", "Download my horoscope (PDF)"),
    (
        "Horoscope PDF: note beside the button (web)",
        "Made when you press the button and sent only to your browser; JyotAI keeps no copy.",
    ),
    (
        "Horoscope PDF: while it is made (web)",
        "Preparing your PDF… This can take up to half a minute.",
    ),
    ("Horoscope PDF: when it is ready (web)", "Your PDF is ready: look in your downloads."),
    (
        "Privacy notice: why (web, reworded)",
        "Only to calculate your chart, answer your questions and, when you ask for one, calculate "
        "a match or make your horoscope PDF. It is not sold and not used for advertising.",
    ),
    (
        "Privacy notice: how long, the new sentences (web)",
        "A horoscope PDF is made when you press its button and sent only to your own browser; the "
        "server keeps no copy. The file you save stays on your device until you delete it.",
    ),
)


def v150_texts() -> list[tuple[str, str]]:
    """Part I (NEXT-V150): the fixed texts of the Dasha timeline, of "What the texts say
    for your chart" and of the horoscope PDF.  Their readings are approved elsewhere; the PDF's
    disclaimer is the web's own, already approved."""
    from astrologer.application import texts_say
    from astrologer.localization import texts_pdf

    said = (
        ("lead", texts_say.LEAD),
        ("an area's heading", texts_say.AREA_TITLE),
        ("why an area's readings are listed", texts_say.AREA_NOTE),
        ("no reading about the area", texts_say.AREA_NONE),
        ("the heading for a question of no one area", texts_say.QUESTION_TITLE),
        ("no reading for such a question", texts_say.QUESTION_NONE),
        ("the chart's heading", texts_say.CHART_TITLE),
        ("why the chart's readings are listed", texts_say.CHART_NOTE),
        ("no reading for the chart as a whole", texts_say.CHART_NONE),
        ("a later part of the same answer", texts_say.CHART_ABOVE),
        ("a transit's heading", texts_say.TRANSIT_HEADING),
        ("the divisional charts' headings", " · ".join(texts_say.VARGA_HEADINGS.values())),
    )
    texts = [(f"What the texts say: {title}", text) for title, text in said]
    known = {text for _, text in WEB_V150_TEXTS}
    texts += [
        (f"Horoscope PDF: text {index}", english)
        for index, english in enumerate(
            (item[0] for item in texts_pdf.TEXTS if item[0] not in known), 1
        )
    ]
    return [*WEB_V150_TEXTS, *texts]


def _cell(text: str) -> str:
    return " ".join(text.split()).replace("|", "\\|")


def _model_name(model_id: str) -> str:
    return f"{_MODEL_NAMES.get(model_id, model_id)} (`{model_id}`)"


def render(
    corpus: ParaphraseCorpus,
    glossary: Glossary,
    catalogue: Sequence[CatalogueRule] | None = None,
    matching_approvals: dict[str, dict[str, str]] | None = None,
) -> str:
    """The review sheet as Markdown."""
    rules = tuple(catalogue if catalogue is not None else rules_to_paraphrase())
    records = {record.rule_id: record for record in corpus.records}
    statuses = [record.status for record in corpus.records]
    matching = matching_texts()
    approvals = matching_text_approvals() if matching_approvals is None else matching_approvals
    matching_dates = [matching_text_approved_on(t, x, approvals) for t, x in matching]
    matching_open = sum(day is None for day in matching_dates)
    yogas = yoga_texts()
    yoga_dates = [matching_text_approved_on(t, x, approvals) for t, x in yogas]
    yogas_open = sum(day is None for day in yoga_dates)
    transits = transit_texts()
    transit_dates = [matching_text_approved_on(t, x, approvals) for t, x in transits]
    transits_open = sum(day is None for day in transit_dates)
    vargas = varga_texts()
    varga_dates = [matching_text_approved_on(t, x, approvals) for t, x in vargas]
    vargas_open = sum(day is None for day in varga_dates)
    later = v150_texts()
    later_dates = [matching_text_approved_on(t, x, approvals) for t, x in later]
    later_open = sum(day is None for day in later_dates)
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
        (
            f'4. **Part D** (NEXT-MATCHING-01): the texts of "Match two charts", in use: '
            f"{len(matching) - matching_open} of {len(matching)} owner-approved"
            + (
                f" ({', '.join(sorted({day for day in matching_dates if day}))})"
                if matching_open < len(matching)
                else ""
            )
            + (
                f"; {matching_open} await"
                + ("s" if matching_open == 1 else "")
                + " your sign-off: tick `Approve` or `Change requested`."
                if matching_open
                else ". Nothing to tick."
            )
        ),
        (
            '5. **Part E** (NEXT-YOGAS-01): the texts of "Yogas in your chart", in use on the '
            f"chart page and beside Career and Wealth answers: {len(yogas) - yogas_open} of "
            f"{len(yogas)} owner-approved"
            + (
                f" ({', '.join(sorted({day for day in yoga_dates if day}))})"
                if yogas_open < len(yogas)
                else ""
            )
            + (
                f"; {yogas_open} await"
                + ("s" if yogas_open == 1 else "")
                + " your sign-off (Gajakesari yoga's second condition, NEXT-TRANSITS-01): tick "
                "`Approve` or `Change requested`."
                if yogas_open
                else ". Nothing to tick."
            )
        ),
        (
            '6. **Part F** (NEXT-TRANSITS-01): the texts of "Transits now", the '
            "consultation's transit lines and combustion on the planet cards, in use: "
            f"{len(transits) - transits_open} of {len(transits)} owner-approved"
            + (
                f" ({', '.join(sorted({day for day in transit_dates if day}))})"
                if transits_open < len(transits)
                else ""
            )
            + (
                f"; {transits_open} await your sign-off: tick `Approve` or `Change requested`."
                if transits_open
                else ". Nothing to tick."
            )
        ),
        (
            "7. **Part G** (NEXT-VARGAS-01"
            + (", DRAFT" if vargas_open else "")
            + "): the texts of the divisional charts D2, D4, "
            "D7 and D24 (the chart page's tabs and the facts beside Wealth, Property, Children "
            f"and Education answers), in use: {len(vargas) - vargas_open} of {len(vargas)} "
            "owner-approved"
            + (
                f" ({', '.join(sorted({day for day in varga_dates if day}))})"
                if vargas_open < len(vargas)
                else ""
            )
            + (
                f"; {vargas_open} await your sign-off: tick `Approve` or `Change requested`."
                if vargas_open
                else ". Nothing to tick."
            )
        ),
        "8. **Part H** (NEXT-HINDI-01; owner-approved 2026-12-23, NEXT-HINDI-02): the Hindi "
        "texts, in use when a reader chooses हिंदी, are in their own sheet, "
        "`docs/review/hindi-texts-review.md` (by section; a text added later is listed there "
        "as new, with its own tick).",
        (
            "9. **Part I** (NEXT-V150): the texts of the Dasha timeline, "
            '"What the texts say for your chart" and the horoscope PDF, in use: '
            f"{len(later) - later_open} of {len(later)} owner-approved"
            + (
                f" ({', '.join(sorted({day for day in later_dates if day}))})"
                if later_open < len(later)
                else ""
            )
            + (
                f"; {later_open} await your sign-off: tick `Approve` or `Change requested`."
                if later_open
                else ". Nothing to tick."
            )
        ),
        "10. Hand the sheet back with the date of approval. Engineering runs `--apply` with "
        "that date, re-renders this sheet and records Parts C to G and I in "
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
    lines += [
        f'## Part D. "Match two charts" texts ({len(matching)}; NEXT-MATCHING-01, in use)',
        "",
        "Written by engineering for the matching view (2026-12-13) and in use. Every one passes "
        "the matching guard (no verdict, advice, ranking, threshold, dosha, remedy or fear word). "
        "The walkthrough is shown filled from a synthetic pair (1995-02-20 18:00 Chennai, read on "
        "the bride's side, and 1992-08-08 12:00 Kolkata); its values change with each match. The "
        "replies to a child's sex, health and distress questions are the existing approved lines, "
        "unchanged. An approval is bound to the text as shown here: a text that changes later "
        "shows its checkboxes again.",
        "",
    ]
    for index, ((title, text), day) in enumerate(zip(matching, matching_dates, strict=True), 1):
        lines += [f"### D{index}. {title}", "", f"> {_cell(text)}", ""]
        if title in MATCHING_TEXT_NOTES:
            lines += [f"Note: {MATCHING_TEXT_NOTES[title]}", ""]
        if day is not None:
            lines += [f"Owner-approved ({day}).", ""]
        else:
            lines += ["- [ ] Approve", "- [ ] Change requested", "", "Change:", ""]
    lines += [
        f'## Part E. "Yogas in your chart" texts ({len(yogas)}; NEXT-YOGAS-01, in use)',
        "",
        "Written by engineering (2026-12-14) for the yogas section on the chart page and beside "
        "Career and Wealth answers, and in use; E1 to E57 owner-approved on 2026-12-20 with the "
        "display choice (Raja families beside Career, Dhana yogas beside Wealth, every yoga on "
        "the chart page). The last three (NEXT-TRANSITS-01) word Gajakesari yoga's second "
        "condition, now checked with combustion; owner-approved on 2026-12-20 (NEXT-VARGAS-01). "
        "Every one passes the yoga guard (no strength verdict, outcome, certainty, ranking or "
        "fear-based word) and the existing guards. The conditions are the yogas' own (their "
        "sources are in `docs/review/yoga-review-pack.md`, with Pandit Shastri). The worked "
        "examples come from synthetic births at noon in New Delhi (the first day from "
        "1990-01-01 whose chart meets each condition); their values change with each chart. "
        "What each yoga is read to mean is not here: those readings are in his "
        "pack, shown on your approval of 2026-12-23 with his review pending.",
        "",
    ]
    for index, ((title, text), day) in enumerate(zip(yogas, yoga_dates, strict=True), 1):
        lines += [f"### E{index}. {title}", "", f"> {_cell(text)}", ""]
        if day is not None:
            lines += [f"Owner-approved ({day}).", ""]
        else:
            lines += ["- [ ] Approve", "- [ ] Change requested", "", "Change:", ""]
    lines += [
        f'## Part F. "Transits now" texts ({len(transits)}; NEXT-TRANSITS-01, in use)',
        "",
        'Written by engineering (2026-12-20) for the "Transits now" section on the chart page, '
        'the consultation\'s one-line replies to transit questions ("Am I in Sade Sati?", "Is '
        'Saturn bad for me?", "Where is Jupiter now?") and combustion on the planet cards, and '
        "in use; owner-approved on 2026-12-20 (NEXT-VARGAS-01 step 0). Every one passes the "
        "transit guard (no dosha, warning, fear, remedy, verdict or certainty word) and the "
        'existing guards; "Sade Sati" appears only in the neutral reply that says which signs '
        "from the Moon tradition gives that name. The walkthrough is filled from a synthetic birth "
        f"({TRANSIT_EXAMPLE_BIRTH['birth_date']} 12:00 New Delhi) on "
        f"{TRANSIT_EXAMPLE_DATE.isoformat()}; its values change with each chart and date. What a "
        "transit is read to mean is not here: those readings are in Pandit Shastri's pack "
        "(`docs/review/transit-review-pack.md`), shown on your approval of 2026-12-23 with his "
        "review pending.",
        "",
    ]
    for index, ((title, text), day) in enumerate(zip(transits, transit_dates, strict=True), 1):
        lines += [f"### F{index}. {title}", "", f"> {_cell(text)}", ""]
        if day is not None:
            lines += [f"Owner-approved ({day}).", ""]
        else:
            lines += ["- [ ] Approve", "- [ ] Change requested", "", "Change:", ""]
    lines += [
        f"## Part G. Divisional chart texts ({len(vargas)}; NEXT-VARGAS-01, "
        + ("DRAFT, " if any(day is None for day in varga_dates) else "")
        + "in use)",
        "",
        "Written by engineering (2026-12-20) for the D2, D4, D7 and D24: the chart page's tabs "
        "(each chart with its method and verse) and the calculated facts beside a Wealth (D2), "
        "Property (D4), Children (D7) or Education (D24) answer, with the walkthrough of how "
        "each sign is worked out; in use"
        + (
            ", as the earlier sections' texts were before your sign-off"
            if any(day is None for day in varga_dates)
            else "; owner-approved on 2026-12-20 (NEXT-HINDI-01 step 0), the D7 walkthrough's "
            "'odd sign / even sign' wording for the birth-chart sign included"
        )
        + ". Every one passes the varga guard (no verdict, outcome, certainty, ranking or "
        "fear word, and no word naming a sex or a count of children) and the existing guards, "
        "the children hard guards included. The examples are filled from a synthetic birth "
        f"({VARGA_EXAMPLE_BIRTH['birth_date']} 12:00 New Delhi); their values change with each "
        "chart. What each divisional chart is read to mean is not here: those readings are "
        "in Pandit Shastri's pack (`docs/review/varga-review-pack.md`), shown on your approval of "
        "2026-12-23 with his review pending.",
        "",
    ]
    for index, ((title, text), day) in enumerate(zip(vargas, varga_dates, strict=True), 1):
        lines += [f"### G{index}. {title}", "", f"> {_cell(text)}", ""]
        if day is not None:
            lines += [f"Owner-approved ({day}).", ""]
        else:
            lines += ["- [ ] Approve", "- [ ] Change requested", "", "Change:", ""]
    lines += [
        "## Part I. The Dasha timeline, what the texts say, and the horoscope PDF "
        f"({len(later)}; NEXT-V150, " + ("DRAFT, " if later_open else "") + "in use)",
        "",
        "Written in the engineering session (2026-12-28), without an API call: the full Dasha "
        'timeline, the section "What the texts say for your chart" at the top of each domain '
        'answer, and "Download my horoscope (PDF)" with its lines in the privacy notice. Every '
        "one passes the existing guards. The readings themselves are not here: only readings "
        "already approved are listed, in their approved words and with their labels. The Hindi "
        "of these texts is in `docs/review/hindi-texts-review.md`.",
        "",
    ]
    for index, ((title, text), day) in enumerate(zip(later, later_dates, strict=True), 1):
        lines += [f"### I{index}. {title}", "", f"> {_cell(text)}", ""]
        if day is not None:
            lines += [f"Owner-approved ({day}).", ""]
        else:
            lines += ["- [ ] Approve", "- [ ] Change requested", "", "Change:", ""]
    return "\n".join(lines).rstrip() + "\n"


# --- applying the owner's ticks ----------------------------------------------------------------

_RULE_HEADING: Final = re.compile(r"^### A\d+\. .*?`(?P<rule_id>[^`]+)`", re.M)
_ENTRY_HEADING: Final = re.compile(r"^### B\d+\. `(?P<entry_id>[^`]+)`", re.M)
_TICK: Final = re.compile(r"^- \[[xX]\] (?P<choice>.+?)\s*$", re.M)
_EDIT: Final = re.compile(r"^Edit:[ \t]*(?P<text>.*)$", re.M)
_TEXT_HEADING: Final = re.compile(r"^### [DEFGI]\d+\. (?P<title>.+?)\s*$", re.M)
_CHANGE: Final = re.compile(r"^Change:[ \t]*(?P<text>.*)$", re.M)


@dataclass(frozen=True)
class MatchingTextsOutcome:
    approved: tuple[str, ...]
    change_requested: tuple[tuple[str, str], ...]
    unticked: tuple[str, ...]
    unknown: tuple[str, ...]


def apply_matching_texts(
    sheet: str,
    approved_on: date,
    approvals: dict[str, dict[str, str]],
    texts: Sequence[tuple[str, str]] | None = None,
) -> tuple[dict[str, dict[str, str]], MatchingTextsOutcome]:
    """Part D: the approvals with the sheet's ticks recorded, and what happened.  A text ticked
    "Approve" is recorded with ``approved_on`` and its SHA-256 (as the code has it now); one
    already approved as it reads now keeps its date; "Change requested" records nothing."""
    current = dict(
        texts
        if texts is not None
        else [*matching_texts(), *yoga_texts(), *transit_texts(), *varga_texts(), *v150_texts()]
    )
    updated = dict(approvals)
    approved: list[str] = []
    changes: list[tuple[str, str]] = []
    unticked: list[str] = []
    unknown: list[str] = []
    for title, block in _blocks(sheet, _TEXT_HEADING, "title").items():
        if title not in current:
            unknown.append(title)
            continue
        text = current[title]
        if matching_text_approved_on(title, text, approvals) is not None:
            continue
        choices = [match.group("choice") for match in _TICK.finditer(block)]
        if choices == ["Approve"]:
            updated[title] = {
                "text_sha256": text_sha256(text),
                "approved_on": approved_on.isoformat(),
            }
            approved.append(title)
        elif choices == ["Change requested"]:
            match = _CHANGE.search(block)
            changes.append((title, " ".join((match.group("text") if match else "").split())))
        else:
            unticked.append(title)
    return updated, MatchingTextsOutcome(
        approved=tuple(approved),
        change_requested=tuple(changes),
        unticked=tuple(unticked),
        unknown=tuple(unknown),
    )


def matching_texts_record(approvals: dict[str, dict[str, str]]) -> dict[str, object]:
    """The JSON record of the Part D approvals (in the sheet's order, then any other title)."""
    order = [
        title for title, _ in (*matching_texts(), *yoga_texts(), *transit_texts(), *varga_texts())
    ]
    titles = sorted(approvals, key=lambda t: (order.index(t) if t in order else len(order), t))
    return {
        "record_id": "jyotish.plain-words.texts",
        "approved_by": "project owner (Atul)",
        "label": OWNER_APPROVED_LABEL,
        "approvals": [{"title": title, **approvals[title]} for title in titles],
    }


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
    rules = {rule.rule_id: rule for rule in (catalogue or rules_to_paraphrase())}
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
        approvals, texts_outcome = apply_matching_texts(
            args.apply.read_text(), args.approved_on, matching_text_approvals()
        )
        if texts_outcome.approved:
            _write_json(API_DATA / MATCHING_TEXTS_FILE, matching_texts_record(approvals))
        print(json.dumps({"part_d": texts_outcome.__dict__}, indent=2, default=list))
    if args.write is not None:
        args.write.write_text(render(corpus, glossary))
    return 0


if __name__ == "__main__":
    sys.exit(main())
