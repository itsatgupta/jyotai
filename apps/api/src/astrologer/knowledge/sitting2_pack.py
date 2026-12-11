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
2. the held timing verses P1–P6 and the X18 and P5 readings;
3. the eight held Marriage rules of the 7th lord (verse, translation, why held).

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

from astrologer.knowledge.commentary import (
    GENERAL_APPROVAL_LABEL,
    MAX_COMMENTARIES_PER_VIEW,
    REVIEWED_COMMENTARY_LABEL,
    CommentaryCorpus,
    active_commentary_corpus,
    situation_catalogue,
)
from astrologer.knowledge.commentary_review import specific_judgement
from astrologer.knowledge.plain_words_paraphrases import active_paraphrase_corpus, rule_catalogue
from astrologer.knowledge.provisional import ProvisionalCorpus
from astrologer.knowledge.provisional_pack_v7 import ACTIVE_PROVISIONAL_CORPUS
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
PREPARED_ON: Final = "2026-12-06"
_TYPE_LABELS: Final = {
    "natal_rule": "natal rule",
    "timing_rule": "timing rule",
    "dasha_role": "running period",
    "synthesis": "synthesis point",
}
_DOMAIN_LABELS: Final = {"career": "Career", "marriage": "Marriage"}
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
class TimingVerse:
    """A held Dasha-for-Career principle of the Part 1 packet
    (``research/next_dasha_01_review/review-packet.md``) with the verdicts recorded so far
    (``docs/admissions/jyotish.admit02.sitting-1-2.admission.v1.md``)."""

    code: str
    title: str
    locator: str
    reading: str
    reading_note: str
    translation: str
    condition: str
    so_far: str
    asked: str


TIMING_VERSES: Final[tuple[TimingVerse, ...]] = (
    TimingVerse(
        code="P1",
        title="Dasha of the tenth-house lord (v.79, clause)",
        locator="अथ दशाफलाध्यायः (Dasha-phala), verse 79 (vv. 78–79 together); printed p. 438, "
        "PDF p. 436",
        reading="वित्तं राज्यपतेर्नृपाश्रयम्",
        reading_note="Probable reading of the clause (unverified): the PDF's text layer reads "
        "राजपतेर्मपाश्रयम; please check the page image.",
        translation="[The Dasha] of the lord of the tenth (rājya) house gives wealth through "
        "the shelter or patronage of the king. (Draft translation, unreviewed.)",
        condition="The Mahadasha lord is the 10th lord (an Antardasha secondary, Sitting 2 "
        "item 17). No natal precondition.",
        so_far="Sitting 2 item 11: hold pending source. Item 13: whether v.78's Dasha frame "
        "governs v.79 must be resolved before P1 and P2.",
        asked="Does the Dasha frame of v.78 (लग्नेशस्य दशा…) govern every clause of v.79? Is the "
        "reading right? Wording for a Career claim, or keep it held.",
    ),
    TimingVerse(
        code="P2",
        title="Dasha of the eleventh-house lord (v.79, clause)",
        locator="Same verse as P1; printed p. 438, PDF p. 436",
        reading="अथो लाभं हि लाभेशितुः",
        reading_note="Probable reading of the clause (unverified); the edition's Hindi agrees.",
        translation="…and [the Dasha] of the lord of the eleventh (lābha) house, gain. (Draft "
        "translation, unreviewed.)",
        condition="The Mahadasha lord is the 11th lord (an Antardasha secondary). No natal "
        "precondition.",
        so_far="Sitting 2 item 12: hold until item 13 (the v.78 frame) is resolved. X8 "
        "convention: लाभ → gains or benefits; the question chooses the domain.",
        asked="As P1: the v.78 frame, the reading, and wording or hold.",
    ),
    TimingVerse(
        code="P3",
        title="Dasha of the ninth lord placed in the tenth (v.89, second line)",
        locator="अथ दशाफलाध्यायः, verse 89; printed p. 440, PDF p. 438",
        reading="दशमस्थ धर्मेशदशा राज्यप्रदायिनी ॥ ८९ ॥",
        reading_note="The project's existing reading. The PDF's text layer reads मास्ति तपोधीश "
        "दशा राज्यप्रदायिनी: is the original मानस्थित-तपोधीश… (मान = 10th, तपोधीश = 9th lord)?",
        translation="The Dasha of the ninth-house lord placed in the tenth house gives "
        "rājya-related results. (Internal translation.)",
        condition="Natal: the 9th lord in the 10th house. Dasha: the Mahadasha of the 9th lord.",
        so_far="Sitting 2 item 14: hold, high priority. The rule exists as a candidate only "
        "(not shown).",
        asked="Authenticate the printed wording; then: promote v.89 on the same terms as the "
        "reviewed v.87 (Mahadasha only, broad context, no guarantee), or not.",
    ),
    TimingVerse(
        code="P4",
        title="Dasha of the fifth lord placed in the tenth (v.89, first line)",
        locator="अथ दशाफलाध्यायः, verse 89; printed p. 440, PDF p. 438",
        reading="कर्मस्थानस्थ पञ्चमेशदशा सम्पत्करी भवेत् ।",
        reading_note="The project's existing reading. The PDF's text layer has वुद्धीश (= "
        "बुद्धीश, lord of the 5th): which word does the edition print?",
        translation="The Dasha of the fifth-house lord placed in the tenth house gives "
        "prosperity. (Internal translation.)",
        condition="Natal: the 5th lord in the 10th house. Dasha: the Mahadasha of the 5th lord.",
        so_far="Sitting 2 item 15: a conditional yes, if the text is confirmed; held pending "
        "source verification. X8 convention: सम्पत् → prosperity, wealth or resources.",
        asked="Confirm the printed word; then the wording, or keep it held.",
    ),
    TimingVerse(
        code="P5",
        title="Exchange of the fourth and tenth lords (v.85)",
        locator="अथ दशाफलाध्यायः, verse 85; printed p. 439, PDF p. 437",
        reading="सुखेशो मानभावस्थो मानेशः सुखराशिगः । तयोर्दशां शुभां प्राहुर्ज्योतिःशास्त्रविदो जनाः ॥ ८५ ॥",
        reading_note="Probable reading (unverified), from the PDF's text layer and the "
        "edition's Hindi.",
        translation="When the lord of the fourth is in the tenth house and the lord of the tenth "
        "is in the fourth, the knowers of jyotiṣa declare the Dashas of both to be auspicious. "
        "(Draft translation, unreviewed.)",
        condition="Natal: the 4th lord in the 10th AND the 10th lord in the 4th (a mutual "
        "exchange). Dasha: the Mahadasha of either lord, two separate claims.",
        so_far="Sitting 2 item 16: confirmed the amendment (separate claims, both placements; "
        "not 'śubha = good career'); held, not admitted, because no reviewer-approved wording "
        "exists for either lord's Dasha (see 'The P5 reading' below).",
        asked="See 'The P5 reading' below.",
    ),
    TimingVerse(
        code="P6",
        title="Fifth lord joined with the tenth lord (v.83, second line)",
        locator="अथ दशाफलाध्यायः, verse 83 (the text layer prints '४३' between vv. 82 and 84); "
        "printed p. 439, PDF p. 437",
        reading="सपञ्चमेशस्य तपोऽधिपस्य दशा भवेद्राज्यसुखार्थलाभदा । तथैव मानाधिपसंयुतस्य "
        "सुतेश्वरस्यापि दशा शुभा स्यात् ॥ ८३ ॥",
        reading_note="Probable reading (unverified). Critical sandhi: दशाशुभास्यात् splits as "
        "दशा शुभा स्यात् ('is auspicious') or दशा अशुभा स्यात् ('is inauspicious').",
        translation="Likewise, the Dasha of the fifth lord joined with the lord of the tenth "
        "(māna) is also auspicious. (Draft translation, unreviewed; on the शुभा split.)",
        condition="Natal: the 5th lord in the same sign as the 10th lord ('joined' = same sign, "
        "Sitting 2 item 19). Dasha: the Mahadasha of the 5th lord.",
        so_far="Sitting 1 item 25: provisionally 'auspicious', pending scan or expert "
        "confirmation; not live on that inference. Held. śubha is a modifier, never standalone "
        "evidence (Sitting 2 item 21).",
        asked="Decide the split from the page image and confirm the verse number; then wording "
        "for a Career claim (if any), or keep it held.",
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


def timing_items() -> tuple[Item, ...]:
    return tuple(
        Item(
            heading=f"{verse.code}. {verse.title}",
            fields=(
                Field_("Locator", verse.locator, sanskrit=True),
                Field_("Reading", verse.reading_note, sanskrit=True),
                Field_("Draft translation", verse.translation),
                Field_("Proposed condition", verse.condition),
                Field_("Your verdicts so far", verse.so_far),
                Field_("Asked now", verse.asked),
            ),
            quote=verse.reading,
            quote_label="Verse",
            quote_sanskrit=True,
            choices=() if verse.code == "P5" else ("Source verified", "Keep held", "Reject"),
            write_lines=() if verse.code == "P5" else ("Reading or wording", "Notes"),
        )
        for verse in TIMING_VERSES
    )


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
                "invent a verse; label it a convention).",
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
    p5 = Item(
        heading="The P5 reading (v.85, the exchange of the 4th and 10th lords)",
        fields=(
            Field_(
                "Your reading (Sitting 2 item 16)",
                "Two separate claims, one for each lord's Dasha; both placements are required "
                "(a mutual exchange); not 'śubha = good career'. Item 21: śubha is a modifier, "
                "never standalone evidence for a Career claim.",
            ),
            Field_(
                "Why it is still held",
                "The packet holds no reviewer-approved wording, only an unreviewed draft "
                "translation whose sole result is 'auspicious' (śubha), so a Career claim built "
                "from it would rest on śubha alone.",
            ),
            Field_(
                "Related",
                "The reviewed timing rule v.87 (the 10th lord in the 4th, Mahadasha only) is "
                "already shown on its own; commentary K11 accompanies it. P5 would add the 4th "
                "lord's Dasha, under the exchange only.",
            ),
            Field_(
                "Asked now (open item 2)",
                "The wording for the 4th lord's Dasha and for the 10th lord's Dasha under the "
                "exchange, each as its own claim; or keep P5 held.",
            ),
        ),
        choices=("Wording below", "Keep held"),
        write_lines=("4th lord's Dasha", "10th lord's Dasha", "Notes"),
    )
    return (x18, p5)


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
    held_marriage = marriage_items(provisional or ACTIVE_PROVISIONAL_CORPUS)
    approval = (
        f"Your general approval of all {len(corpus.records)} commentaries for launch is recorded "
        f"({general.approved_on.isoformat()}; {general.channel}) as its own status, not as an "
        f'item-by-item approval: the app labels each "{GENERAL_APPROVAL_LABEL}". It made no '
        "provisional rule reviewed, released no held or paused verse and changed no guard."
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
            title="Part 2. The held timing verses P1–P6, and the X18 and P5 readings",
            intro=(
                "From the Part 1 packet of 2026-11-23 (research/next_dasha_01_review/"
                "review-packet.md); every reading below is the preparer's from the PDF's text "
                "layer and the edition's Hindi, not a transcription from the page images: please "
                "work from the page images (selected edition, PDF pp. 436–438). None of P1–P6 is "
                "shown in the app; the Dasha interpretation corpus is empty.",
            ),
            items=timing_items(),
            subsections=(
                Section(
                    title="The X18 and P5 readings",
                    intro=("Two readings you have already given, with what is still asked.",),
                    items=reading_items(),
                ),
            ),
        ),
        Section(
            title=f"Part 3. The {len(held_marriage)} held Marriage rules of the 7th lord",
            intro=(
                "Provisional rules from अथ सप्तमेशभावफलम् (vv. 50–55): each verse is located and "
                "recorded in full, but its marriage clause is accusatory, a judgement of conduct "
                "or a health statement, so the app shows only a held notice. The 12th-house rule "
                "(v.56) is shown as provisional; the 3rd, 5th and 11th have no marriage clause "
                "and were not drafted.",
                "Since 2026-12-06 no synthesis commentary is shown where the 7th lord sits in one "
                "of these houses. Please write the wording the app should show (it must not be "
                "fear-based or accusatory), keep the rule held, or reject it.",
            ),
            items=held_marriage,
        ),
    )


# --- rendering ---------------------------------------------------------------------------------


def _front_matter() -> list[str]:
    return [
        f"Prepared {PREPARED_ON} by engineering (NEXT-COMMENTARY-02) for {reviewer_record_line()}.",
        "Contents: Part 1, the 35 commentaries (your itemised review after the general "
        "approval); Part 2, the held timing verses P1–P6 and the X18 and P5 readings; Part 3, the "
        "8 held Marriage rules of the 7th lord.",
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
                lines.extend([f"**{item.quote_label}:**", "", f"> {item.quote}", ""])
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
