"""NEXT-HINDI-01: the owner's sign-off sheet for the Hindi texts (DRAFT, in use).

``python -m astrologer.knowledge.hindi_review --write ../../docs/review/hindi-texts-review.md``
renders the sheet: every Hindi text the app can show, by section (H1 the web's own texts, H2 the
answers, H3 the one-line replies, H4 the "In plain words" panel, H5 the chart page), each with
its English source.  ``--apply SHEET --approved-on YYYY-MM-DD`` records the sections the owner
ticked, each bound to the SHA-256 of its texts (a changed text is no longer approved), in
``knowledge/data/jyotish-hindi-texts.json`` ("owner-approved, not independently certified").

Admitted rule texts, paraphrases and commentaries are not here: their Hindi versions are DRAFT
for Pandit Shastri (``docs/review/hindi-review-pack.md``) and the app keeps them in English.
"""

import argparse
import hashlib
import json
import re
from collections.abc import Sequence
from dataclasses import dataclass
from datetime import date
from pathlib import Path
from typing import Final

from astrologer.localization import special, texts_answers, texts_charts, texts_panel, texts_replies
from astrologer.localization.catalogue import CATALOGUE_VERSION
from astrologer.localization.patterns import Text

RECORD: Final = Path(__file__).parent / "data" / "jyotish-hindi-texts.json"
WEB_HINDI: Final = Path(__file__).resolve().parents[5] / "apps" / "web" / "src" / "lib" / "hindi.ts"
LABEL: Final = "owner-approved, not independently certified"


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
    """The fixed Hindi a parser fills (``localization.special``); the glosses stay in English."""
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
    return (
        *frames,
        *special._KIND.items(),
        *special._ROLE.items(),
        *special._LABELS.items(),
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
            pairs(texts_answers.TEXTS),
        ),
        Section(
            "H3",
            "One-line replies (guards, out of scope, health and distress, comparisons)",
            pairs(texts_replies.TEXTS),
        ),
        Section(
            "H4",
            'The "In plain words" panel (walkthroughs, glossary, labels)',
            pairs(texts_panel.TEXTS),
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
    )


def approvals(record: Path = RECORD) -> dict[str, dict[str, str]]:
    if not record.exists():
        return {}
    data: dict[str, dict[str, dict[str, str]]] = json.loads(record.read_text())
    return data.get("approvals", {})


def approved_on(section: Section, given: dict[str, dict[str, str]] | None = None) -> str | None:
    found = (approvals() if given is None else given).get(section.section_id)
    if found is None or found["texts_sha256"] != section.sha256:
        return None
    return found["approved_on"]


def _cell(text: str) -> str:
    return text.replace("|", "\\|").replace("\n", " ")


def render(web: Path = WEB_HINDI, record: Path = RECORD) -> str:
    given = approvals(record)
    parts = sections(web)
    total = sum(len(part.texts) for part in parts)
    approved = sum(len(part.texts) for part in parts if approved_on(part, given))
    lines = [
        "# Hindi (हिंदी): owner review of the app's Hindi texts (Part H)",
        "",
        "Generated by `cd apps/api && uv run python -m astrologer.knowledge.hindi_review --write "
        "../../docs/review/hindi-texts-review.md` (NEXT-HINDI-01). Tick each section's `Approve` "
        "or `Change requested`; engineering records it with `--apply` and the date.",
        "",
        f"- Catalogue `{CATALOGUE_VERSION}`: {total} Hindi texts in {len(parts)} sections; "
        f"{approved} owner-approved, {total - approved} DRAFT. All are in use when a reader "
        "chooses हिंदी, as earlier sections' texts were before the owner's sign-off.",
        "- Written by Claude Opus 5.5 in the engineering session, without an API call. Natural "
        "Hindi; astrology terms in their usual Hindi/Sanskrit form (लग्न, महादशा, भाव, दशा, "
        "राशि, नक्षत्र); numbers and dates with Western digits (3 जून 2027, 10वाँ भाव).",
        "- An English template's values are slots: `{P}` planet, `{S}` sign, `{N}` ordinal "
        "(`{N1:e}` the oblique form, 10वें), `{D}` date, `{Y}` year, `{DEG}` degrees, "
        "`{NUM}` number, `{DOM}` the answer's area, `{T}` a nested sentence, `{X}` an "
        "expert-held English text (kept word for word), `{Q}` a quotation or name.",
        "- Every Hindi text passes the Hindi wording guard (fear, fatalism, ranking, judgement, "
        "certainty, a child's sex, childlessness, health, dosha, remedies); only the fixed replies "
        "that must name what they decline (the health, distress and children lines) use those "
        "words. Routing never depends on the language.",
        "- Not here: admitted rule texts, their paraphrases, the astrologer's commentaries and "
        "the readings under general approval. Their Hindi versions are DRAFT for Pandit Shastri "
        "(`docs/review/hindi-review-pack.md`); until he approves, Hindi answers show them in "
        "English with one Hindi note.",
        "",
    ]
    for part in parts:
        day = approved_on(part, given)
        lines += [
            f"## {part.section_id}. {part.title} ({len(part.texts)})",
            "",
            f"Owner-approved ({day})." if day else "DRAFT, in use.",
            "",
            "| English | Hindi |",
            "| --- | --- |",
            *(f"| {_cell(en)} | {_cell(hi)} |" for en, hi in part.texts),
            "",
        ]
        if not day:
            lines += [
                f"- [ ] Approve all {len(part.texts)} texts of {part.section_id} as written",
                "- [ ] Change requested",
                "",
                "Change:",
                "",
            ]
    return "\n".join(lines).rstrip() + "\n"


def apply_sheet(
    sheet: str, approved: date, web: Path = WEB_HINDI, record: Path = RECORD
) -> dict[str, list[str]]:
    """Record the sections ticked ``Approve`` (bound to their texts); returns the outcome."""
    given = approvals(record)
    outcome: dict[str, list[str]] = {"approved": [], "change_requested": [], "unticked": []}
    for part in sections(web):
        if approved_on(part, given):
            continue
        if f"- [x] Approve all {len(part.texts)} texts of {part.section_id} as written" in sheet:
            given[part.section_id] = {
                "approved_on": approved.isoformat(),
                "texts_sha256": part.sha256,
            }
            outcome["approved"].append(part.section_id)
        elif re.search(rf"## {part.section_id}\.[\s\S]*?- \[x\] Change requested", sheet):
            outcome["change_requested"].append(part.section_id)
        else:
            outcome["unticked"].append(part.section_id)
    record.write_text(
        json.dumps({"label": LABEL, "approvals": given}, ensure_ascii=False, indent=2) + "\n"
    )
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
