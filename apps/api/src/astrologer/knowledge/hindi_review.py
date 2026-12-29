"""NEXT-HINDI-01: the owner's sign-off sheet for the Hindi texts (DRAFT, in use).

``python -m astrologer.knowledge.hindi_review --write ../../docs/review/hindi-texts-review.md``
renders the sheet: every Hindi text the app can show, by section (H1 the web's own texts, H2 the
answers, H3 the one-line replies, H4 the "In plain words" panel, H5 the chart page), each with
its English source.  ``--apply SHEET --approved-on YYYY-MM-DD`` records the sections the owner
ticked in ``knowledge/data/jyotish-hindi-texts.json`` ("owner-approved, not independently
certified"): each approval lists the SHA-256 of every text it covers (an English text and its
Hindi), so a changed text is no longer approved, and a text added after a section's approval is
listed in that section as new, DRAFT and in use, with its own tick (NEXT-HINDI-02).  A line that
the Hindi guard allows by name (:data:`ALLOWED_LINES`) has a tick of its own, recorded under
``allowed_lines`` (NEXT-V1-RELEASE).

Admitted rule texts, paraphrases and commentaries are not here: their Hindi versions are DRAFT
for Pandit Shastri (``docs/review/hindi-review-pack.md``) and the app keeps them in English.
"""

import argparse
import hashlib
import json
import re
from collections.abc import Collection, Sequence
from dataclasses import dataclass
from datetime import date
from pathlib import Path
from typing import Final

from astrologer.common.brand import APP_NAME, APP_NAME_HINDI, shown
from astrologer.localization import (
    special,
    texts_answers,
    texts_charts,
    texts_evidence,
    texts_in_short,
    texts_notices,
    texts_panel,
    texts_pdf,
    texts_replies,
    texts_voice,
)
from astrologer.localization.catalogue import CATALOGUE_VERSION
from astrologer.localization.patterns import Text
from astrologer.localization.terms import KOOTA_GROUPS, KOOTAS, THEMES, TOPICS

RECORD: Final = Path(__file__).parent / "data" / "jyotish-hindi-texts.json"
WEB_HINDI: Final = Path(__file__).resolve().parents[5] / "apps" / "web" / "src" / "lib" / "hindi.ts"
LABEL: Final = "owner-approved, not independently certified"
# The web's own texts called the app by either name.
FORMER_NAMES: Final = ("JyotAI", "JyotishAI")
# Lines the Hindi guard allows by name although they hold one of its words, which the owner signs
# off apart from their wording: (section, English, the guard word, why it is allowed).  The fixed
# safety lines (child sex, health, distress ...) name what they decline and are not listed here.
ALLOWED_LINES: Final = (
    (
        "H3",
        "Choose a year to see its full answer, or ask what would allow a ranking.",
        "चाहिए",
        '"क्या चाहिए" is "what is needed" (what a ranking would need), not advice',
    ),
)


@dataclass(frozen=True)
class Section:
    section_id: str
    title: str
    texts: tuple[tuple[str, str], ...]

    @property
    def sha256(self) -> str:
        payload = json.dumps(self.texts, ensure_ascii=False, separators=(",", ":"))
        return hashlib.sha256(payload.encode()).hexdigest()


def web_texts(path: Path = WEB_HINDI) -> tuple[tuple[str, str], ...]:
    """The web's own texts and their Hindi (``apps/web/src/lib/hindi.ts``)."""
    source = path.read_text()
    body = source[source.index("export const HINDI") :]
    pairs = re.findall(r'^\s*("(?:[^"\\]|\\.)*"):\s*("(?:[^"\\]|\\.)*"),\s*$', body, re.M)
    return tuple((json.loads(key), json.loads(value)) for key, value in pairs)


def _parser_pieces() -> tuple[tuple[str, str], ...]:
    """The fixed Hindi a parser fills (``localization.special``); the glosses are in H10."""
    frames = (
        (
            "{P} Mahadasha (primary) ({PERIOD}): reviewed themes — {P}: {gloss}; {label}: "
            "{N} house ({gloss}); …",
            "{P1} महादशा (प्रमुख) ({PERIOD1}): समीक्षित विषय — {P2}: {gloss}; {label}: {N1} भाव "
            "({gloss}); …",
        ),
        ("throughout {Y}", "पूरे {Y1} में"),
        (
            "Period themes: {P}: {N}, {N} houses · {P}: {N} house.",
            "अवधि के विषय: {P1}: {N1} और {N2} भाव · {P2}: {N3} भाव।",
        ),
        (
            "your {N} lord, {P}, is in the {N} house and {P} is in the {N} house.",
            "आपके {N1:e} भाव का स्वामी, {P1}, {N2:e} भाव में है और {P2} {N3:e} भाव में है।",
        ),
        (
            "In {Y}, the Mahadasha and Antardasha periods of your {N} lord, {P}, and of {P} are "
            "listed below.",
            "{Y1} में आपके {N1:e} भाव के स्वामी {P1} और {P2} की महादशा और अंतर्दशा अवधियाँ नीचे दी गई हैं।",
        ),
        (
            "In {Y}, there is no Mahadasha or Antardasha period of {list}.",
            "{Y1} में {list} की कोई महादशा या अंतर्दशा अवधि नहीं है।",
        ),
        (
            "In {Y}, neither {A} nor {B} has a Mahadasha or Antardasha period.",
            "{Y1} में न {A} की और न {B} की कोई महादशा या अंतर्दशा अवधि है।",
        ),
    )
    # NEXT-HINDI-02: one subject without periods, and the relationship clauses.
    added = (
        (
            "In {Y}, {P} has no Mahadasha or Antardasha period.",
            "{Y1} में {P1} की कोई महादशा या अंतर्दशा अवधि नहीं है।",
        ),
        ("{P} <clause>, <clause> and <clause>.", "{P1} <उपवाक्य>, <उपवाक्य> और <उपवाक्य>।"),
        *special.LINKAGE_CLAUSES,
    )
    # NEXT-V1-RELEASE (owner-approved 2026-12-23): any number of periods, indications and houses,
    # in the wording of the approved H2 lines (``special.period_list``, ``special.synthesis_line``).
    composed = (
        (
            "In {Y} your calculated Vimshottari periods are the {P} Mahadasha with the {P} "
            "Antardasha ({PERIOD}), … and the {P} Antardasha ({PERIOD}), then the {P} Mahadasha "
            "with …",
            "{Y1} में आपकी गणना की गई विंशोत्तरी अवधियाँ हैं: {P1} महादशा, साथ में {P2} अंतर्दशा "
            "({PERIOD1}), … और {P3} अंतर्दशा ({PERIOD2}), फिर {P4} महादशा, साथ में …",
        ),
        (
            "Periods: {P} Mahadasha ({PERIOD}), with {P} Antardasha ({PERIOD}), then {P} "
            "Antardasha ({PERIOD}) …; then {P} Mahadasha ({PERIOD}), with …",
            "अवधियाँ: {P1} महादशा ({PERIOD1}), साथ में {P2} अंतर्दशा ({PERIOD2}), फिर {P3} "
            "अंतर्दशा ({PERIOD3}) …; फिर {P4} महादशा ({PERIOD4}), साथ में …",
        ),
        (
            "Shared house, the {N}: the reviewed timing indication for {P} Mahadasha with {P} "
            "Antardasha concerns your {N} house, and {P}, the Antardasha lord ({PERIOD}), rules "
            "your {N} house.",
            "साझा भाव, {N1}: {P1} महादशा के साथ {P2} अंतर्दशा का समीक्षित समय-संकेत आपके {N2:e} "
            "भाव से संबंधित है, और अंतर्दशा का स्वामी {P3} ({PERIOD1}) आपके {N3:e} भाव का स्वामी है।",
        ),
        (
            "Both reviewed indications concern your {N} house; <indication>; and {P}, the "
            "Antardasha lord ({PERIOD}), occupies your {N} house and rules your {N} house.",
            "दोनों समीक्षित संकेत आपके {N1:e} भाव से संबंधित हैं; <संकेत>; और अंतर्दशा का स्वामी "
            "{P1} ({PERIOD1}) आपके {N2:e} भाव में स्थित है और आपके {N3:e} भाव का स्वामी है।",
        ),
    )
    return (
        *frames,
        *special._KIND.items(),
        *special._ROLE.items(),
        *special._LABELS.items(),
        *added,
        *composed,
        # NEXT-V184: the names in the match tables.
        *KOOTA_GROUPS.items(),
        *KOOTAS.items(),
    )


def sections(web: Path = WEB_HINDI) -> tuple[Section, ...]:
    def pairs(texts: Sequence[Text]) -> tuple[tuple[str, str], ...]:
        return tuple((item[0], item[1]) for item in texts)

    return (
        Section(
            "H1", "The web's own texts (header, forms, headings, labels, notices)", web_texts(web)
        ),
        Section(
            "H2",
            "Answers (direct line, at a glance, periods, natal, Dasha, evidence)",
            pairs(
                (
                    *texts_answers.TEXTS,
                    *texts_notices.TEXTS,
                    *texts_notices.REVIEW_NOTE_TEXTS,
                    *texts_notices.AUTHOR_TEXTS,
                    *texts_notices.GENTLE_TEXTS,
                )
            ),
        ),
        Section(
            "H3",
            "One-line replies (guards, out of scope, health and distress, comparisons)",
            pairs(texts_replies.TEXTS),
        ),
        Section(
            "H4",
            'The "In plain words" panel (walkthroughs, glossary, labels)',
            pairs(
                (*texts_panel.TEXTS, *texts_panel.TEXTS_SAY_TEXTS, *texts_panel.HOUSE_LORD_TEXTS)
            ),
        ),
        Section(
            "H5",
            "The chart page (transits, divisional charts, yogas, matching)",
            pairs(texts_charts.TEXTS),
        ),
        Section(
            "H6",
            "The pieces of the lines built by parsers (Period themes, factor and period lists)",
            _parser_pieces(),
        ),
        Section("H7", 'The horoscope PDF ("Download my horoscope")', _pdf_texts(web)),
        Section(
            "H8",
            'The "In short" summaries (their English and how they are made: '
            "`docs/review/in-short-sheet.md`)",
            (*pairs(texts_in_short.TEXTS), *TOPICS.items()),
        ),
        Section(
            "H9",
            "The answers in the astrologer's voice (approved samples: "
            "`docs/review/astrologer-voice-samples.md`)",
            # A theme H8 lists with the same Hindi is not listed twice.
            (*pairs(texts_voice.TEXTS), *(t for t in THEMES.items() if t not in TOPICS.items())),
        ),
        Section(
            "H10",
            "The evidence under a reading (conventions, notes, reasoning, themes, page references)",
            (
                *pairs(texts_evidence.TEXTS),
                *texts_evidence.TERMS.items(),
                *texts_evidence.REFERENCE_WORDS,
            ),
        ),
    )


def _pdf_texts(web: Path) -> tuple[tuple[str, str], ...]:
    """NEXT-V150: the PDF's own texts and words; one the web already has with the same Hindi is in
    H1, and is not listed twice."""
    known = {_renamed(pair, FORMER_NAMES[0]) for pair in web_texts(web)}
    texts = (
        *(
            (item[0], item[1])
            for item in (*texts_pdf.TEXTS, *texts_pdf.V180_TEXTS, *texts_pdf.DISCLAIMER_TEXTS)
        ),
        *texts_pdf.WORDS.items(),
        *texts_pdf.ABBREVIATIONS.values(),
    )
    return tuple(pair for pair in texts if pair not in known)


Approval = dict[str, object]


def pair_sha256(pair: tuple[str, str]) -> str:
    """The SHA-256 of one text (its English and its Hindi)."""
    payload = json.dumps(list(pair), ensure_ascii=False, separators=(",", ":"))
    return hashlib.sha256(payload.encode()).hexdigest()


def approvals(record: Path = RECORD) -> dict[str, list[Approval]]:
    """Each section's approvals, oldest first: ``approved_on``, ``texts_sha256`` (the texts the
    approval covered, in order) and ``text_sha256`` (each of them)."""
    if not record.exists():
        return {}
    data: dict[str, dict[str, list[Approval]]] = json.loads(record.read_text())
    return data.get("approvals", {})


def allowed_lines(record: Path = RECORD) -> dict[str, str]:
    """The SHA-256 of each allowed line the owner approved, and the date."""
    if not record.exists():
        return {}
    data: dict[str, dict[str, str]] = json.loads(record.read_text())
    return data.get("allowed_lines", {})


def _allowed_in(section: Section) -> tuple[tuple[tuple[str, str], str, str], ...]:
    """The section's :data:`ALLOWED_LINES`: the text (English, Hindi), the word and the reason."""
    hindi = dict(section.texts)
    return tuple(
        ((english, hindi[english]), word, why)
        for section_id, english, word, why in ALLOWED_LINES
        if section_id == section.section_id
    )


def _allowed_tick(word: str) -> str:
    return f"Approve the allowed line with “{word}”"


def _approved_dates(section: Section, given: dict[str, list[Approval]]) -> dict[str, str]:
    """Each approved text of ``section`` (by its SHA-256) and the date it was approved."""
    found: dict[str, str] = {}
    for approval in given.get(section.section_id, ()):
        hashes = approval["text_sha256"]
        assert isinstance(hashes, list)
        for sha in hashes:
            found.setdefault(str(sha), str(approval["approved_on"]))
    return found


def _covered(pair: tuple[str, str], dates: dict[str, str]) -> str | None:
    """The date ``pair`` was approved.  NEXT-V180 (owner decision, 2026-12-29): the app's new name
    in place of a former one is a name-only change, which the approval of the text covers."""
    for former in ("", *FORMER_NAMES):
        found = dates.get(pair_sha256(_renamed(pair, former) if former else pair))
        if found is not None:
            return found
    return None


def _renamed(pair: tuple[str, str], former: str) -> tuple[str, str]:
    english, hindi = pair
    return english.replace(APP_NAME, former), hindi.replace(APP_NAME_HINDI, former)


def covered_on(
    section_id: str, pair: tuple[str, str], given: dict[str, list[Approval]]
) -> str | None:
    """The date the owner approved ``pair`` in ``section_id``, if they did."""
    return _covered(pair, _approved_dates(Section(section_id, "", ()), given))


def record_texts(
    texts: Collection[tuple[str, str]],
    approved: date,
    *,
    web: Path = WEB_HINDI,
    record: Path = RECORD,
) -> dict[str, int]:
    """NEXT-V181: record the owner's approval of exactly ``texts`` in each section that lists them
    and has no approval of them yet; returns how many were recorded, by section."""
    given = approvals(record)
    counts: dict[str, int] = {}
    for part in sections(web):
        fresh = tuple(pair for pair in new_texts(part, given) if pair in texts)
        if fresh:
            _add(given, Section(part.section_id, part.title, fresh), approved)
            counts[part.section_id] = len(fresh)
    _write(record, given, allowed_lines(record))
    return counts


def _add(given: dict[str, list[Approval]], batch: Section, approved: date) -> None:
    given.setdefault(batch.section_id, []).append(
        {
            "approved_on": approved.isoformat(),
            "texts_sha256": batch.sha256,
            "text_sha256": [pair_sha256(pair) for pair in batch.texts],
        }
    )


def _write(record: Path, given: dict[str, list[Approval]], allowed: dict[str, str]) -> None:
    record.write_text(
        json.dumps(
            {"label": LABEL, "approvals": given, "allowed_lines": allowed},
            ensure_ascii=False,
            indent=2,
        )
        + "\n"
    )


def new_texts(
    section: Section, given: dict[str, list[Approval]] | None = None
) -> tuple[tuple[str, str], ...]:
    """The texts of ``section`` no approval covers (DRAFT, in use)."""
    dates = _approved_dates(section, approvals() if given is None else given)
    return tuple(pair for pair in section.texts if _covered(pair, dates) is None)


def approved_on(section: Section, given: dict[str, list[Approval]] | None = None) -> str | None:
    """The date (or dates, comma-separated) the section's texts were approved, when every one of
    them is; None while any text is DRAFT."""
    dates = _approved_dates(section, approvals() if given is None else given)
    given_on = [_covered(pair, dates) for pair in section.texts]
    days = {day for day in given_on if day is not None}
    return ", ".join(sorted(days)) if given_on and None not in given_on else None


def _cell(text: str, *, hindi: bool = False) -> str:
    """A text as readers see it (``common.brand``): the approvals keep it under the former name."""
    return shown(text, hindi=hindi).replace("|", "\\|").replace("\n", " ")


def render(web: Path = WEB_HINDI, record: Path = RECORD) -> str:
    given = approvals(record)
    allowed = allowed_lines(record)
    parts = sections(web)
    total = sum(len(part.texts) for part in parts)
    approved = sum(len(part.texts) - len(new_texts(part, given)) for part in parts)
    lines = [
        "# Hindi (हिंदी): owner review of the app's Hindi texts (Part H)",
        "",
        "Generated by `cd apps/api && uv run python -m astrologer.knowledge.hindi_review --write "
        "../../docs/review/hindi-texts-review.md` (NEXT-HINDI-01). Tick each section's `Approve` "
        "or `Change requested`; engineering records it with `--apply` and the date.",
        "",
        f"- Catalogue `{CATALOGUE_VERSION}`: {total} Hindi texts in {len(parts)} sections; "
        f'{approved} owner-approved ("{LABEL}"), {total - approved} DRAFT. All are in use '
        "when a reader chooses हिंदी, as earlier sections' texts were before the owner's "
        "sign-off; a text added after its section's approval is listed there as new.",
        "- Written by Claude Opus 5.5 in the engineering session, without an API call. Natural "
        "Hindi; astrology terms in their usual Hindi/Sanskrit form (लग्न, महादशा, भाव, दशा, "
        "राशि, नक्षत्र); numbers and dates with Western digits (3 जून 2027, 10वाँ भाव).",
        "- An English template's values are slots: `{P}` planet, `{S}` sign, `{N}` ordinal "
        "(`{N1:e}` the oblique form, 10वें), `{D}` date, `{Y}` year, `{DEG}` degrees, "
        "`{NUM}` number, `{G}` and `{K}` a group and a koota of the match tables, `{TZ}` a time "
        "zone, `{DOM}` the answer's area, `{T}` a nested sentence, `{X}` an "
        "expert-held English text (kept word for word), `{Q}` a quotation or name.",
        "- Every Hindi text passes the Hindi wording guard (fear, fatalism, ranking, judgement, "
        "certainty, a child's sex, childlessness, health, dosha, remedies); only the fixed replies "
        "that must name what they decline (the health, distress and children lines) use those "
        "words. Routing never depends on the language.",
        "- Not here: admitted rule texts, their paraphrases, the astrologer's commentaries and "
        "the readings. Pandit Shastri reviewed their Hindi: that of the readings on 2026-12-25 "
        "(`docs/review/hindi-readings-pack.md`), the rest on 2026-12-23 and 2026-12-24 "
        "(`docs/review/hindi-review-pack.md`); a text with no Hindi yet stays in English.",
        "",
    ]
    for part in parts:
        day = approved_on(part, given)
        fresh = new_texts(part, given)
        earlier = [pair for pair in part.texts if pair not in fresh]
        dates = _approved_dates(part, given)
        status = (
            f"Owner-approved ({day})."
            if day
            else (
                f"Owner-approved ({', '.join(sorted(set(dates.values())))}): "
                f"{len(earlier)} texts. {len(fresh)} new since then, DRAFT, in use (below)."
                if earlier
                else "DRAFT, in use."
            )
        )
        lines += [
            f"## {part.section_id}. {part.title} ({len(part.texts)})",
            "",
            status,
            "",
            "| English | Hindi |",
            "| --- | --- |",
            *(f"| {_cell(en)} | {_cell(hi, hindi=True)} |" for en, hi in (earlier or part.texts)),
            "",
        ]
        if earlier and fresh:
            lines += [
                f"New since the owner's approval ({len(fresh)}, DRAFT, in use):",
                "",
                "| English | Hindi |",
                "| --- | --- |",
                *(f"| {_cell(en)} | {_cell(hi, hindi=True)} |" for en, hi in fresh),
                "",
                f"- [ ] Approve the {len(fresh)} new texts of {part.section_id} as written",
                "- [ ] Change requested",
                "",
                "Change:",
                "",
            ]
        elif not day:
            lines += [
                f"- [ ] Approve all {len(part.texts)} texts of {part.section_id} as written",
                "- [ ] Change requested",
                "",
                "Change:",
                "",
            ]
        for pair, word, why in _allowed_in(part):
            when = allowed.get(pair_sha256(pair))
            lines += [
                f"Allowed by name in the Hindi wording guard (the word “{word}”): “{pair[1]}” "
                f"({why}).",
                "",
                f"Owner-approved ({when})." if when else f"- [ ] {_allowed_tick(word)}",
                "",
            ]
    return "\n".join(lines).rstrip() + "\n"


def _sheet_sections(sheet: str) -> dict[str, str]:
    """Each section's part of a ticked sheet, by its id (``## H1. …`` up to the next heading)."""
    found: dict[str, str] = {}
    for chunk in re.split(r"(?m)^(?=## )", sheet):
        heading = re.match(r"## (H\d+)\.", chunk)
        if heading:
            found[heading.group(1)] = chunk
    return found


def apply_sheet(
    sheet: str, approved: date, web: Path = WEB_HINDI, record: Path = RECORD
) -> dict[str, list[str]]:
    """Record the sections ticked ``Approve`` (each text bound to its SHA-256); returns the
    outcome.  A section already approved in part offers only its new texts."""
    given = approvals(record)
    allowed = allowed_lines(record)
    ticked = _sheet_sections(sheet)
    outcome: dict[str, list[str]] = {"approved": [], "change_requested": [], "unticked": []}
    for part in sections(web):
        fresh = new_texts(part, given)
        chunk = ticked.get(part.section_id, "")
        for pair, word, _ in _allowed_in(part):
            if pair_sha256(pair) not in allowed and f"- [x] {_allowed_tick(word)}" in chunk:
                allowed[pair_sha256(pair)] = approved.isoformat()
        if not fresh:
            continue
        box = (
            f"- [x] Approve all {len(part.texts)} texts of {part.section_id} as written"
            if len(fresh) == len(part.texts)
            else f"- [x] Approve the {len(fresh)} new texts of {part.section_id} as written"
        )
        if box in chunk:
            _add(given, Section(part.section_id, part.title, fresh), approved)
            outcome["approved"].append(part.section_id)
        elif "- [x] Change requested" in chunk:
            outcome["change_requested"].append(part.section_id)
        else:
            outcome["unticked"].append(part.section_id)
    _write(record, given, allowed)
    return outcome


def main(argv: Sequence[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--write", type=Path, help="render the sheet to this path")
    parser.add_argument("--apply", type=Path, help="record the ticks of this sheet")
    parser.add_argument("--approved-on", type=date.fromisoformat, help="the approval date")
    args = parser.parse_args(argv)
    if args.apply:
        if not args.approved_on:
            parser.error("--apply needs --approved-on YYYY-MM-DD")
        print(json.dumps(apply_sheet(args.apply.read_text(), args.approved_on), indent=2))
    if args.write:
        args.write.write_text(render())
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
