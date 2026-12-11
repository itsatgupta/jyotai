"""NEXT-COMMENTARY-02: the printable pack for the expert reviewer's post-launch sitting.

Usage (from ``apps/api``)::

    uv run python -m astrologer.knowledge.sitting2_pack          # Markdown only
    uv run python -m astrologer.knowledge.sitting2_pack --pdf    # + PDF (local headless Chrome)

Writes ``docs/review/sitting-2-pack.md`` (the diffable copy, kept current by a test) and, with
``--pdf``, ``docs/review/sitting-2-pack.pdf`` plus a copy at
``~/Desktop/jyotai-review/sitting-2-pack.pdf`` (A4, 11.5 pt, verses in Devanagari where the
repository holds them).  In order:

1. the 35 commentaries (Pandit Shastri's general approval of 2026-12-06 is recorded; this is the
   itemised review): each with its condition, the rule it accompanies, the source it cites, its
   text and space for the verdict; the debilitation (nīca), sign-dignity, vargottama and kendra
   commentaries flagged for his specific judgement;
2. the Career timing readings P1–P6, shown since 2026-12-11 under his general approval
   (NEXT-GENERAL-APPROVAL), with the printed verse, the wording (drafted by AI) and the questions
   still open; and the X18 reading;
3. the eight held Marriage rules of the 7th lord (verse, translation, why held);
4. the 14 provisional rules and 5. the 19 provisional significations shown since 2026-12-11 under
   his general approval, each with space for his itemised verdict.

It reads records only: building it changes nothing, and a tick in it admits nothing.  The
reviewer's decisions are recorded by engineering afterwards (commentaries:
``commentary_review --apply --approved-by reviewer``; the rest through their admission paths).
"""

import argparse
import html
import re
import shutil
import subprocess
import sys
from collections.abc import Sequence
from dataclasses import dataclass, field
from pathlib import Path
from typing import Final

from astrologer.knowledge.career_timing_readings import (
    ACTIVE_CAREER_TIMING_READINGS,
    CareerTimingReading,
)
from astrologer.knowledge.commentary import (
    GENERAL_APPROVAL_LABEL,
    MAX_COMMENTARIES_PER_VIEW,
    REVIEWED_COMMENTARY_LABEL,
    CommentaryCorpus,
    active_commentary_corpus,
    situation_catalogue,
)
from astrologer.knowledge.commentary_review import specific_judgement
from astrologer.knowledge.general_approval import active_general_approvals
from astrologer.knowledge.plain_words_paraphrases import active_paraphrase_corpus, rule_catalogue
from astrologer.knowledge.provisional import ProvisionalCorpus, ProvisionalJustification
from astrologer.knowledge.provisional_pack_v7 import ACTIVE_PROVISIONAL_CORPUS
from astrologer.knowledge.provisional_signification import ACTIVE_PROVISIONAL_SIGNIFICATION_CORPUS
from astrologer.knowledge.review_pack import export_pdf, find_repository_root
from astrologer.knowledge.reviewer_identity import reviewer_record_line
from astrologer.knowledge.signification_admit02_v1 import (
    PERIOD_THEMES_CLOSING_V2,
    X18_BASIS_LABEL,
)

TITLE: Final = "JyotAI: the expert reviewer's post-launch sitting (Sitting 2 pack)"
PACK_MD: Final = Path("docs/review/sitting-2-pack.md")
PACK_PDF: Final = Path("docs/review/sitting-2-pack.pdf")
DESKTOP_PDF: Final = Path.home() / "Desktop" / "jyotai-review" / "sitting-2-pack.pdf"
PREPARED_ON: Final = "2026-12-11"
_TYPE_LABELS: Final = {
    "natal_rule": "natal rule",
    "timing_rule": "timing rule",
    "dasha_role": "running period",
    "synthesis": "synthesis point",
}
_DOMAIN_LABELS: Final = {"career": "Career", "marriage": "Marriage"}
_AREAS: Final = {
    "career": "Career",
    "marriage": "Marriage",
    "wealth": "Wealth",
    "property": "Property",
    "children": "Children",
    "education": "Education",
    "spirituality": "Spirituality",
}
_ORDINAL: Final = {
    1: "1st",
    2: "2nd",
    3: "3rd",
    4: "4th",
    5: "5th",
    6: "6th",
    7: "7th",
    8: "8th",
    9: "9th",
    10: "10th",
    11: "11th",
    12: "12th",
}


# --- the pack's content --------------------------------------------------------------------------


@dataclass(frozen=True)
class Field_:
    """A labelled line of an item ("Condition", "Source cited", ...)."""

    label: str
    text: str
    sanskrit: bool = False


@dataclass(frozen=True)
class Item:
    """One thing the reviewer decides: a heading, labelled lines, an optional quoted text (the
    commentary or the verse) and the verdict choices with ruled space."""

    heading: str
    fields: tuple[Field_, ...]
    quote: str = ""
    quote_label: str = ""
    quote_sanskrit: bool = False
    # NEXT-GENERAL-APPROVAL: the statement the app shows, quoted after the verse.
    shown: str = ""
    flag: str = ""
    choices: tuple[str, ...] = ()
    write_lines: tuple[str, ...] = ()


@dataclass(frozen=True)
class Section:
    title: str
    intro: tuple[str, ...]
    items: tuple[Item, ...] = ()
    subsections: tuple["Section", ...] = field(default_factory=tuple)


@dataclass(frozen=True)
class TimingQuestion:
    """What the reviewer said about a Career timing verse of the Part 1 packet so far
    (``docs/admissions/jyotish.admit02.sitting-1-2.admission.v1.md``) and what is still asked.
    The verse, its printed text and the wording come from ``career_timing_readings``."""

    code: str
    title: str
    so_far: str
    asked: str


TIMING_QUESTIONS: Final[tuple[TimingQuestion, ...]] = (
    TimingQuestion(
        code="P1",
        title="Dasha of the tenth-house lord (v.79, clause)",
        so_far="Sitting 2 item 11: hold pending source. Item 13: whether v.78's Dasha frame "
        "governs v.79 must be resolved before P1 and P2.",
        asked="The edition's Sanskrit and Hindi disagree here. Does राजपति stand for the tenth "
        "lord, as the Sanskrit order (8th, 9th, राजपति, 11th, 12th) suggests, although the Hindi "
        "gives the clause to the eighth lord? Does the Dasha frame of v.78 govern v.79?",
    ),
    TimingQuestion(
        code="P2",
        title="Dasha of the eleventh-house lord (v.79, clause)",
        so_far="Sitting 2 item 12: hold until item 13 (the v.78 frame) is resolved. X8 "
        "convention: लाभ → gains or benefits; the question chooses the domain.",
        asked="Does the Dasha frame of v.78 govern v.79 (the edition's Hindi repeats 'in the "
        "Dasha of' for this lord)?",
    ),
    TimingQuestion(
        code="P3",
        title="Dasha of the ninth lord placed in the tenth (v.89, second line)",
        so_far="Sitting 2 item 14: hold for text verification, high priority.",
        asked="The edition prints मानस्ति तपोधीश. Is मानस्थित-तपोधीश the right reading? May this "
        "rule stand on the same terms as the reviewed v.87 (Mahadasha only, broad context)?",
    ),
    TimingQuestion(
        code="P4",
        title="Dasha of the fifth lord placed in the tenth (v.89, first line)",
        so_far="Sitting 2 item 15: a conditional yes, if the text is confirmed. X8 convention: "
        "सम्पत् → prosperity, wealth or resources.",
        asked="The edition prints बुद्धीश (the fifth lord). Is that confirmed? Does the fifth lord "
        "count when it also rules the tenth and sits there in its own sign?",
    ),
    TimingQuestion(
        code="P5a",
        title="Exchange of the fourth and tenth lords: the fourth lord's Dasha (v.85)",
        so_far="Sitting 2 item 16: yes, as separate claims, both placements required; not 'śubha "
        "= good career'. Item 21: śubha is a modifier, never standalone Career evidence. You had "
        "given no wording for either lord's Dasha.",
        asked="Is this wording right for the fourth lord's Dasha, or please write your own.",
    ),
    TimingQuestion(
        code="P5b",
        title="Exchange of the fourth and tenth lords: the tenth lord's Dasha (v.85)",
        so_far="As P5a. The reviewed rule v.87 (the tenth lord in the fourth) is already shown on "
        "its own; commentary K11 accompanies it.",
        asked="Is this wording right for the tenth lord's Dasha, or please write your own. Should "
        "it be shown at all beside v.87?",
    ),
    TimingQuestion(
        code="P6",
        title="Fifth lord joined with the tenth lord (v.83, second line)",
        so_far="Sitting 1 item 25: provisionally 'auspicious', pending scan or expert "
        "confirmation; not live on that inference. śubha is a modifier, never standalone evidence "
        "(Sitting 2 item 21).",
        asked="Please decide the split of दशाशुभास्यात्: शुभा or अशुभा. If it is अशुभा, reject this "
        "reading. It is shown now only because your general approval covers the packs.",
    ),
)

_VERDICT_LINES: Final = ("Your text (for Edit)", "Notes")


def commentary_items(corpus: CommentaryCorpus) -> tuple[Item, ...]:
    """The 35 commentaries, numbered K1–K35 in the order of ``commentary-review.md``."""
    catalogue = situation_catalogue()
    records = {record.commentary_id: record for record in corpus.records}
    rules = {rule.rule_id: rule for rule in rule_catalogue()}
    paraphrases = {record.rule_id: record for record in active_paraphrase_corpus().records}
    items: list[Item] = []
    number = 0
    for domain in ("career", "marriage"):
        for kind in ("natal_rule", "timing_rule", "dasha_role", "synthesis"):
            for situation in catalogue:
                if situation.domain != domain or situation.type != kind:
                    continue
                number += 1
                record = records[situation.situation_id]
                fields = [
                    Field_("Situation", situation.title),
                    Field_("Condition (calculated by code)", situation.condition.describe()),
                ]
                if (exclusion := situation.exclusion()) is not None:
                    fields.append(Field_("Never shown with", exclusion))
                if situation.rule_id is not None and (rule := rules.get(situation.rule_id)):
                    fields.append(
                        Field_(
                            "Accompanies the rule"
                            + (" (provisional)" if situation.provisional else ""),
                            rule.statement,
                        )
                    )
                    paraphrase = paraphrases.get(rule.rule_id)
                    if paraphrase is not None and paraphrase.status == "OWNER_APPROVED":
                        fields.append(
                            Field_(
                                "Its plain words (owner-approved, not independently certified)",
                                paraphrase.text,
                            )
                        )
                fields.append(Field_("Source cited", " · ".join(record.sources), sanskrit=True))
                if situation.note:
                    fields.append(Field_("Engineering's note", situation.note))
                status = (
                    f"general approval ({record.general_approval.approved_on.isoformat()}); "
                    f'labelled "{GENERAL_APPROVAL_LABEL}"'
                    if record.general_approval is not None
                    and record.status == "REVIEWER_GENERAL_APPROVAL"
                    else record.status
                )
                fields.append(Field_("Status", status))
                items.append(
                    Item(
                        heading=f"K{number}. {_DOMAIN_LABELS[domain]} · {_TYPE_LABELS[kind]} · "
                        f"{situation.situation_id}",
                        fields=tuple(fields),
                        quote=record.text,
                        quote_label="The commentary",
                        flag=specific_judgement(situation) or "",
                        choices=("Approve", "Edit", "Reject"),
                        write_lines=_VERDICT_LINES,
                    )
                )
    return tuple(items)


_AI_WORDING: Final = (
    "Wording drafted by AI under your general approval, on 2026-12-11; you have not seen it before"
)
_ITEMISED: Final = ("Approve", "Edit", "Reject")


def _evidence_fields(justification: ProvisionalJustification) -> list[Field_]:
    fields = [
        Field_("Draft translation", justification.draft_translation, sanskrit=True),
        Field_("Reading", justification.interpretive_reasoning, sanskrit=True),
        Field_("Confidence (the author's own)", justification.confidence.value),
        Field_("Author", justification.author),
    ]
    if justification.transcription_notes:
        fields.append(Field_("Notes", justification.transcription_notes, sanskrit=True))
    return fields


def _timing_condition(reading: CareerTimingReading) -> str:
    natal = [f"the {_ORDINAL[r]} lord in the {_ORDINAL[o]} house" for r, o in reading.placements]
    if reading.joined_with is not None:
        natal.append(
            f"the {_ORDINAL[reading.house]} lord in the same sign as the "
            f"{_ORDINAL[reading.joined_with]} lord (two different planets)"
        )
    period = f"the Mahadasha of the {_ORDINAL[reading.house]} lord"
    if reading.antardasha_secondary:
        period += " (primary) or its Antardasha (secondary)"
    return f"Natal: {' and '.join(natal) if natal else 'none'}. Dasha: {period}."


def timing_items() -> tuple[Item, ...]:
    readings = {reading.code: reading for reading in ACTIVE_CAREER_TIMING_READINGS.readings}
    items = []
    for question in TIMING_QUESTIONS:
        reading = readings[question.code]
        items.append(
            Item(
                heading=f"{question.code}. {question.title}",
                fields=(
                    Field_("Reading id", f"`{reading.reading_id}` ({reading.reading_version})"),
                    Field_("Locator", reading.justification.locator, sanskrit=True),
                    Field_("Condition (calculated by code)", _timing_condition(reading)),
                    *_evidence_fields(reading.justification),
                    Field_("Wording", f"{_AI_WORDING}."),
                    Field_("Your verdicts so far", question.so_far, sanskrit=True),
                    Field_("Asked now", question.asked, sanskrit=True),
                ),
                quote=reading.justification.original_text,
                quote_label="Verse, as the edition prints it",
                quote_sanskrit=True,
                shown=reading.statement,
                choices=_ITEMISED,
                write_lines=_VERDICT_LINES,
            )
        )
    return tuple(items)


def newly_shown_rule_items(corpus: ProvisionalCorpus) -> tuple[Item, ...]:
    """The provisional rules shown by default under the general approval."""
    register = active_general_approvals()
    items: list[Item] = []
    for rule in corpus.rules:
        if register.status(rule) != "REVIEWER_GENERAL_APPROVAL":
            continue
        house = int(str(rule.rule.condition.expected_value))
        match = re.search(r"house_lord\.(\d+)\.", str(rule.rule.condition.fact_id))
        assert match is not None
        fields = [
            Field_("Rule", f"`{rule.rule_id}` ({rule.rule.rule_version})"),
            Field_("Locator", rule.justification.locator, sanskrit=True),
            *_evidence_fields(rule.justification),
        ]
        if rule.translation_held_reason:
            fields.append(
                Field_("Translation not shown in the app", rule.translation_held_reason, True)
            )
        items.append(
            Item(
                heading=f"N{len(items) + 1}. {_AREAS[rule.domain.value]}: the "
                f"{_ORDINAL[int(match.group(1))]} lord in the {_ORDINAL[house]} house",
                fields=tuple(fields),
                quote=rule.justification.original_text,
                quote_label="Verse",
                quote_sanskrit=True,
                shown=rule.statement,
                choices=_ITEMISED,
                write_lines=_VERDICT_LINES,
            )
        )
    return tuple(items)


def newly_shown_signification_items() -> tuple[Item, ...]:
    """The provisional significations shown by default under the general approval."""
    register = active_general_approvals()
    items: list[Item] = []
    for term in ACTIVE_PROVISIONAL_SIGNIFICATION_CORPUS.terms:
        if register.status(term) != "REVIEWER_GENERAL_APPROVAL":
            continue
        subject = (
            term.subject.title()
            if term.subject_kind == "graha"
            else f"{_ORDINAL[int(term.subject)]} house"
        )
        areas = ", ".join(_AREAS[tag.domain.value] for tag in term.tags)
        fields = [
            Field_("Term", f"`{term.term_id}` ({term.term_version})"),
            Field_("Locator", term.justification.locator, sanskrit=True),
            *_evidence_fields(term.justification),
        ]
        if term.translation_held_reason:
            fields.append(
                Field_("Translation not shown in the app", term.translation_held_reason, True)
            )
        items.append(
            Item(
                heading=f"S{len(items) + 1}. {areas}: {subject}, {term.sanskrit} ({term.display})",
                fields=tuple(fields),
                quote=term.justification.original_text,
                quote_label="Verse",
                quote_sanskrit=True,
                shown=term.statement,
                choices=_ITEMISED,
                write_lines=_VERDICT_LINES,
            )
        )
    return tuple(items)


def reading_items() -> tuple[Item, ...]:
    x18 = Item(
        heading="The X18 reading (the lordship principle)",
        fields=(
            Field_(
                "As admitted",
                "A Dasha lord brings forward the reviewed significations of the houses it rules "
                "and occupies: the Mahadasha primary, an Antardasha secondary (Sitting 2 items "
                "10 and 17; Sitting 1 item 27). Shown in each answer's 'Period themes' in the "
                "compact form period-themes-v2, with one closing: "
                f'"{PERIOD_THEMES_CLOSING_V2}"',
            ),
            Field_(
                "Its basis, as labelled in the app",
                f"{X18_BASIS_LABEL[:1].upper()}{X18_BASIS_LABEL[1:]} (Sitting 2 item 30: do not "
                "invent a verse; label it a convention). Your general approval changes nothing "
                "here: X18 already rests on your own itemised verdicts and keeps that label.",
            ),
            Field_(
                "Why it matters now",
                "The six running-period commentaries (K13, K14, K22–K25) rest on X18: they speak "
                "of the Mahadasha or Antardasha of the 10th lord, the 7th lord or Venus.",
            ),
            Field_(
                "Asked now (open item 6)",
                "A verse of the selected edition that states this principle, if one exists, to be "
                "recorded as its source; or confirm that it stays a labelled convention.",
            ),
        ),
        choices=("Verse below", "Stays a convention"),
        write_lines=("Verse and locator", "Notes"),
    )
    return (x18,)


def marriage_items(corpus: ProvisionalCorpus) -> tuple[Item, ...]:
    held = sorted(
        (
            rule
            for rule in corpus.rules
            if rule.wording == "held"
            and rule.rule.condition.fact_id == "jyotish.d1.house_lord.7.placement_house"
        ),
        key=lambda rule: int(str(rule.rule.condition.expected_value)),
    )
    items: list[Item] = []
    for rule in held:
        house = int(str(rule.rule.condition.expected_value))
        justification = rule.justification
        fields = [
            Field_("Rule", f"{rule.rule.rule_id} (provisional, wording held)"),
            Field_("Locator", justification.locator, sanskrit=True),
            Field_("Draft translation", justification.draft_translation or "(none recorded)"),
            Field_("Reading", justification.interpretive_reasoning, sanskrit=True),
            Field_("Why held", rule.held_reason or ""),
            Field_("Confidence", str(justification.confidence.value)),
        ]
        if justification.transcription_notes:
            fields.append(Field_("Transcription", justification.transcription_notes, sanskrit=True))
        items.append(
            Item(
                heading=f"M{len(items) + 1}. The 7th lord in the {_ORDINAL[house]} house",
                fields=tuple(fields),
                quote=justification.original_text,
                quote_label="Verse",
                quote_sanskrit=True,
                choices=("Wording below", "Keep held", "Reject"),
                write_lines=("Wording the app should show", "Notes"),
            )
        )
    return tuple(items)


def build_sections(
    corpus: CommentaryCorpus | None = None, provisional: ProvisionalCorpus | None = None
) -> tuple[Section, ...]:
    corpus = corpus or active_commentary_corpus()
    commentaries = commentary_items(corpus)
    flagged = [item.heading.split(".", 1)[0] for item in commentaries if item.flag]
    general = next(
        (r.general_approval for r in corpus.records if r.general_approval is not None), None
    )
    provisional = provisional or ACTIVE_PROVISIONAL_CORPUS
    held_marriage = marriage_items(provisional)
    new_rules = newly_shown_rule_items(provisional)
    new_terms = newly_shown_signification_items()
    packs = active_general_approvals().approval
    recorded = f"{packs.approved_on.isoformat()}; {packs.channel}" if packs else "not recorded"
    approval = (
        f"Your general approval of all {len(corpus.records)} commentaries for launch is recorded "
        f"({general.approved_on.isoformat()}; {general.channel}) as its own status, not as an "
        f'item-by-item approval: the app labels each "{GENERAL_APPROVAL_LABEL}". It made no '
        "provisional rule reviewed, released no held or paused verse and changed no guard. "
        "(Parts 2, 4 and 5: your general approval of the rest of the packs, 2026-12-11.)"
        if general is not None
        else "No approval of the commentaries is recorded yet."
    )
    return (
        Section(
            title="Part 1. The astrologer's commentaries: your itemised review",
            intro=(
                approval,
                "Please mark one box for each: Approve (the text, its condition and its source "
                f'are right; it is then labelled "{REVIEWED_COMMENTARY_LABEL}"), Edit (write '
                "your text, three to five sentences; the app's checks run on it) or Reject (it is "
                "removed from the app).",
                f"How the app uses them: at most {MAX_COMMENTARIES_PER_VIEW} per answer, in this "
                "order: a timing rule's, a natal rule's, a running period's, a synthesis point's; "
                "each only when its condition holds. A synthesis point is never shown where the "
                "lord it speaks about sits in a placement whose own rule is held or paused. A "
                "commentary may stand in for its rule's plain words, but the rule is still named. "
                "The whole Astrologer's view stays within 400 words. The view is switched off at "
                "launch: the public sees the deterministic answer and the 'In plain words' panel.",
                "Flagged for your specific judgement (⚑): " + ", ".join(flagged) + " (the "
                "debilitation (nīca), sign-dignity, vargottama and kendra commentaries).",
            ),
            items=commentaries,
        ),
        Section(
            title="Part 2. The Career timing readings P1–P6, and the X18 reading",
            intro=(
                "Since 2026-12-11 these seven readings (P5 gives two) are shown in Career answers "
                f'about a period, labelled "{GENERAL_APPROVAL_LABEL}", because the project owner '
                f"recorded that your general approval covers the review packs ({recorded}). They "
                "are not reviewed rules: your earlier verdicts on them, given in each entry, were "
                "to hold, and what you asked to have settled is still asked here.",
                "The wording of all seven was drafted by AI from the verse. Two things to weigh: "
                "the app's wording guard does not allow 'auspicious', so P5 and P6 quote शुभ and "
                "claim no result for work; and v.80 (a lord in an enemy or debilitation sign) is "
                "not applied, only the lord's sign dignity is stated.",
                "On 2026-12-11 the verses were read again from the page images (PDF pp. 436–438) "
                "and are quoted as printed. This corrects three readings in the earlier pack, "
                "which came from the PDF's text layer: P1 (the edition's Hindi names the eighth "
                "lord, not the tenth), P3 and P4 (the printed words). Please check them against "
                "the page.",
            ),
            items=timing_items(),
            subsections=(
                Section(
                    title="The X18 reading",
                    intro=("A reading you have already given, with what is still asked.",),
                    items=reading_items(),
                ),
            ),
        ),
        Section(
            title=f"Part 3. The {len(held_marriage)} held Marriage rules of the 7th lord",
            intro=(
                "Provisional rules from अथ सप्तमेशभावफलम् (vv. 50–55): each verse is located and "
                "recorded in full, but its marriage clause is accusatory, a judgement of conduct "
                "or a health statement, so the app shows nothing for it. Your general approval "
                "does not cover them (owner rule: nothing fear-based, fatalistic or accusatory is "
                "shown). The 12th-house rule (v.56) is in Part 4; the 3rd, 5th and 11th have no "
                "marriage clause and were not drafted.",
                "Since 2026-12-06 no synthesis commentary is shown where the 7th lord sits in one "
                "of these houses. Please write the wording the app should show (it must not be "
                "fear-based or accusatory), keep the rule held, or reject it.",
            ),
            items=held_marriage,
        ),
        Section(
            title=f"Part 4. The {len(new_rules)} provisional rules now shown by default",
            intro=(
                "Drafted by AI from the verses and shown since 2026-12-11 under your general "
                f'approval, labelled "{GENERAL_APPROVAL_LABEL}". Until then a user saw them only '
                "after switching on provisional interpretations.",
                "Please mark one box for each: Approve (it becomes a reviewed rule under your "
                "name), Edit (write your wording or condition) or Reject (it is removed). The ten "
                "held rules of Wealth, Children and Education are not shown and are not here; they "
                "are in the final review pack (research/final-review/review-pack.md), with the "
                "open questions about each area.",
            ),
            items=new_rules,
        ),
        Section(
            title=f"Part 5. The {len(new_terms)} significations now shown by default",
            intro=(
                "Single terms the text gives for a planet or a house, shown since 2026-12-11 in "
                "the answers of the area named, under the same label. Mark one box for each, as "
                "in Part 4.",
            ),
            items=new_terms,
        ),
    )


# --- rendering ---------------------------------------------------------------------------------


def _front_matter() -> list[str]:
    return [
        f"Prepared {PREPARED_ON} by engineering (NEXT-COMMENTARY-02; extended by "
        f"NEXT-GENERAL-APPROVAL) for {reviewer_record_line()}.",
        "Contents: Part 1, the 35 commentaries (your itemised review after the general "
        "approval); Part 2, the Career timing readings P1–P6, now shown under your general "
        "approval, and the X18 reading; Part 3, the 8 held Marriage rules of the 7th lord; Part 4, "
        "the 14 provisional rules and Part 5, the 19 significations now shown under your general "
        "approval.",
        "Mark your choice in each box and write on the lines; nothing here is decided by "
        "engineering, the project owner or any AI. Engineering records your marked pack "
        "afterwards, with the date and how it reached us.",
    ]


def to_markdown(sections: Sequence[Section]) -> str:
    lines = [f"# {TITLE}", "", *(f"{p}\n" for p in _front_matter())]
    lines += [
        "This file is the diffable copy of `docs/review/sitting-2-pack.pdf`; regenerate both with "
        "`cd apps/api && uv run python -m astrologer.knowledge.sitting2_pack --pdf`.",
        "",
    ]

    def section(part: Section, level: int) -> None:
        lines.extend([f"{'#' * level} {part.title}", ""])
        for paragraph in part.intro:
            lines.extend([paragraph, ""])
        for item in part.items:
            lines.extend([f"{'#' * (level + 1)} {item.heading}", ""])
            if item.flag:
                lines.extend([f"**⚑ For your specific judgement:** {item.flag}", ""])
            lines.extend(f"- **{f.label}:** {f.text}" for f in item.fields)
            lines.append("")
            if item.quote:
                verse = "\n> ".join(item.quote.splitlines())
                lines.extend([f"**{item.quote_label}:**", "", f"> {verse}", ""])
            if item.shown:
                lines.extend(["**Shown in the app:**", "", f"> {item.shown}", ""])
            if item.choices:
                lines.extend([*(f"- [ ] {choice}" for choice in item.choices), ""])
            lines.extend(f"{label}:\n" for label in item.write_lines)
        for sub in part.subsections:
            section(sub, level + 1)

    for part in sections:
        section(part, 2)
    return "\n".join(lines).rstrip() + "\n"


_STYLE: Final = """
@page { size: A4; margin: 15mm 16mm 17mm 16mm; }
html { font-size: 11.5pt; }
body { font-family: Georgia, 'Times New Roman', 'Kohinoor Devanagari', 'Noto Serif Devanagari',
  serif; color: #1d1b16; line-height: 1.42; margin: 0; }
.sa { font-family: 'Kohinoor Devanagari', 'Noto Serif Devanagari', 'Devanagari MT',
  Georgia, serif; }
h1 { font-size: 17pt; margin: 0 0 8pt; }
h2 { font-size: 14pt; border-bottom: 1.2pt solid #8a6d3b; padding-bottom: 3pt; margin: 0 0 8pt;
  break-before: page; break-after: avoid; }
.front + h2 { break-before: auto; margin-top: 14pt; }
code { font-family: Menlo, Consolas, monospace; font-size: 9.5pt; }
h3 { font-size: 13pt; margin: 14pt 0 6pt; break-after: avoid; }
h4 { font-size: 11.5pt; margin: 0 0 5pt; break-after: avoid; }
p { margin: 0 0 6pt; }
.front p { font-size: 11.5pt; }
.item { break-inside: avoid; border: 0.8pt solid #b9a47a; border-radius: 4pt; padding: 8pt 10pt;
  margin: 0 0 9pt; }
.fields { margin: 0 0 5pt; padding: 0; list-style: none; }
.fields li { margin: 0 0 2.5pt; font-size: 11pt; }
.fields b { font-weight: 700; }
.quote { background: #faf5ea; border-left: 2.5pt solid #c98a2b; padding: 5pt 8pt; margin: 5pt 0;
  font-size: 11.5pt; }
.verse .sa { font-size: 12pt; line-height: 1.6; }
.flag { background: #fdeccf; border: 0.8pt solid #c98a2b; padding: 4pt 7pt; margin: 0 0 6pt;
  font-size: 11pt; }
.choices { margin: 6pt 0 3pt; font-size: 11.5pt; }
.choices span { margin-right: 16pt; white-space: nowrap; }
.box { display: inline-block; width: 9pt; height: 9pt; border: 0.9pt solid #1d1b16;
  margin-right: 4pt; vertical-align: -1pt; }
.write { margin: 4pt 0 0; font-size: 10.5pt; color: #4a4434; }
.rule { border-bottom: 0.6pt solid #8f8a7c; height: 15pt; }
"""


# A run of Devanagari (with the spaces, dandas and digits inside it): set in a Devanagari face,
# the Latin text around it in the body face.
_DEVANAGARI_RUN: Final = re.compile(r"[\u0900-\u097F](?:[\u0900-\u097F\s]*[\u0900-\u097F])?")


def _html_text(text: str, sanskrit: bool = False) -> str:
    """``text`` as HTML: `code` spans as code, Devanagari runs in the Devanagari face."""
    del sanskrit  # every field gets the same treatment; kept for the call sites' clarity
    pieces = text.split("`")
    out: list[str] = []
    for index, piece in enumerate(pieces):
        escaped = html.escape(piece)
        if index % 2:
            out.append(f"<code>{escaped}</code>")
            continue
        out.append(
            _DEVANAGARI_RUN.sub(
                lambda match: f'<span class="sa" lang="sa">{match.group()}</span>', escaped
            )
        )
    return "".join(out)


def to_html(sections: Sequence[Section]) -> str:
    body = [f"<h1>{html.escape(TITLE)}</h1>", '<div class="front">']
    body += [f"<p>{html.escape(paragraph)}</p>" for paragraph in _front_matter()]
    body.append("</div>")

    def section(part: Section, level: int) -> None:
        body.append(f"<h{level}>{html.escape(part.title)}</h{level}>")
        body.extend(f"<p>{html.escape(paragraph)}</p>" for paragraph in part.intro)
        for item in part.items:
            body.append('<div class="item">')
            body.append(f"<h4>{html.escape(item.heading)}</h4>")
            if item.flag:
                body.append(
                    '<div class="flag"><b>⚑ For your specific judgement:</b> '
                    f"{html.escape(item.flag)}</div>"
                )
            body.append('<ul class="fields">')
            body.extend(
                [
                    f"<li><b>{html.escape(f.label)}:</b> {_html_text(f.text, f.sanskrit)}</li>"
                    for f in item.fields
                ]
            )
            body.append("</ul>")
            if item.quote:
                css = "quote verse" if item.quote_sanskrit else "quote"
                lang = ' lang="sa"' if item.quote_sanskrit else ""
                body.append(
                    f'<div class="{css}"{lang}><b>{html.escape(item.quote_label)}:</b> '
                    f"{_html_text(item.quote)}</div>"
                )
            if item.shown:
                body.append(
                    f'<div class="quote"><b>Shown in the app:</b> {_html_text(item.shown)}</div>'
                )
            if item.choices:
                body.append(
                    '<div class="choices">'
                    + "".join(
                        f'<span><span class="box"></span>{html.escape(c)}</span>'
                        for c in item.choices
                    )
                    + "</div>"
                )
            for label in item.write_lines:
                body.append(
                    f'<div class="write">{html.escape(label)}:</div>'
                    '<div class="rule"></div><div class="rule"></div>'
                )
            body.append("</div>")
        for sub in part.subsections:
            section(sub, level + 1)

    for part in sections:
        section(part, 2)
    return (
        '<!doctype html><html lang="en"><head><meta charset="utf-8">'
        f"<title>{html.escape(TITLE)}</title><style>{_STYLE}</style></head><body>"
        + "\n".join(body)
        + "</body></html>\n"
    )


def main(argv: Sequence[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description=__doc__.splitlines()[0] if __doc__ else None)
    parser.add_argument("--pdf", action="store_true", help="also export the PDF (A4)")
    parser.add_argument("--desktop", type=Path, default=DESKTOP_PDF, help="the PDF's copy")
    args = parser.parse_args(argv)
    root = find_repository_root(Path.cwd())
    sections = build_sections()
    (root / PACK_MD).write_text(to_markdown(sections), encoding="utf-8")
    print(f"wrote {root / PACK_MD}")
    if not args.pdf:
        return 0
    html_path = root / PACK_PDF.with_suffix(".html")
    html_path.write_text(to_html(sections), encoding="utf-8")
    pdf_path = root / PACK_PDF
    try:
        export_pdf(html_path, pdf_path)
    except (RuntimeError, subprocess.SubprocessError, OSError) as error:
        print(f"PDF export failed: {error}", file=sys.stderr)
        return 1
    finally:
        html_path.unlink(missing_ok=True)
    desktop: Path = args.desktop
    desktop.parent.mkdir(parents=True, exist_ok=True)
    shutil.copyfile(pdf_path, desktop)
    print(f"wrote {pdf_path} and {desktop}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
