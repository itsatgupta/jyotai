"""NEXT-ASTRO-VIEW-01: the input of the Astrologer's view, built by code from the finished answer.

What the writer and the judge read (``composition.astro_view.AstroViewInput.payload``):

* the deterministic panel the reader sees above the view, in its **reference form** (owner
  decision, 2026-12-05): every chart value (the Lagna sign, house signs, house lords and their
  placements, the kārakas' placements, the birth nakshatra and its lord, the first Mahadasha, the
  answer's date and every Dasha period with its dates) replaced by its reference id
  (``{fact:lagna_sign}``, ``{period:running_md}``); provisional paragraphs only with the toggle
  on; and its timing note;
* the rules the answer shows: each reviewed rule's admitted statement, each matched timing
  rule's, and (toggle on) each provisional rule's, with the owner-approved plain words where the
  owner approved them;
* the references: for each chart value its id, how it reads and a fixed role that holds no value
  ("the sign of your Lagna (the rising sign)"); each period's lord's houses and placement as
  clauses (``{fact:running_md_lord_rules}``, ``{fact:p1_lord_in}``), role only; and the names the
  input mentions with their text, which hold no chart value ("the 10th house", "the 10th lord",
  "Venus"), and the houses the app reads for the area.

The app keeps every value and renders it after the checks; the models never see one.  Never
included: the question text, birth details, held text (every held notice and held item) or
review-pack content.  The glossary goes in the models' fixed instructions.
"""

import re
from collections.abc import Mapping, Sequence
from typing import Final

from astrologer.application.domain_pipeline import DomainConfig
from astrologer.application.plain_words_panel import PanelViewForm
from astrologer.astrology.chart import Chart
from astrologer.composition.astro_view import (
    AstroViewInput,
    ViewPanelParagraph,
    ViewReference,
    ViewRule,
)
from astrologer.composition.children_guard import CHILD_HELD_NOTICE, SOURCE_HELD_NOTICE
from astrologer.composition.models import DetailedComposedAnswer
from astrologer.composition.plain_words import PLANETS, _entities
from astrologer.knowledge.plain_words_paraphrases import ParaphraseRecord, statement_sha256
from astrologer.knowledge.provisional import HELD_STATEMENT

_HELD: Final = (CHILD_HELD_NOTICE, SOURCE_HELD_NOTICE, HELD_STATEMENT)
# How an area is named to the writer (as in the panel's timing note).
_AREAS: Final[Mapping[str, str]] = {
    "general": "an overall reading",
    "travel": "residence away from the birthplace",
    "friends": "friendships",
}
# A period's own lord: for a sub-period the Antardasha's planet ("the Venus Antardasha in the
# Mercury Mahadasha (...)" and "the Mercury Mahadasha / Venus Antardasha (...)" are Venus's; "the
# Jupiter (your 7th lord) Antardasha" is Jupiter's); otherwise the Mahadasha's planet.
_NAMES: Final = "|".join(name.title() for name in PLANETS)
_ANTARDASHA_LORD: Final = re.compile(
    rf"\b({_NAMES})(?: \([^)]*\))? (?:Mahadasha and )?Antardasha\b"
)
_PERIOD_LORD: Final = re.compile(rf"^the ({_NAMES})\b")
# A reference whose text the models may read: a name or the app's own method, never a value.
_SHOWN_NAMES: Final = re.compile(r"^name:(house\d+|lord\d+|[a-z]+)$")


def _held(text: str) -> bool:
    return any(notice in text for notice in _HELD)


def _ordinal(number: int) -> str:
    suffix = (
        "th" if 10 <= number % 100 <= 20 else {1: "st", 2: "nd", 3: "rd"}.get(number % 10, "th")
    )
    return f"{number}{suffix}"


def _planet(name: str) -> str:
    title = name.replace("_", " ").title()
    return f"the {title}" if name in {"sun", "moon"} else title


def _join(items: Sequence[str]) -> str:
    return items[0] if len(items) == 1 else ", ".join(items[:-1]) + " and " + items[-1]


class _References:
    def __init__(self) -> None:
        self.items: dict[str, ViewReference] = {}

    def add(
        self, ref_id: str, form: str, text: str, *, role: str = "", shown: bool = False
    ) -> None:
        text = " ".join(text.split())
        if text and not _held(text) and ref_id not in self.items:
            self.items[ref_id] = ViewReference.model_validate(
                {
                    "id": ref_id,
                    "kind": ref_id.split(":", 1)[0],
                    "form": form,
                    "text": text,
                    "role": role,
                    "shown": shown,
                }
            )


def build_astro_view_input(
    answer: DetailedComposedAnswer,
    form: PanelViewForm,
    *,
    chart: Chart,
    facts: Mapping[str, object],
    domain: str,
    config: DomainConfig | None,
    include_provisional: bool,
    approved: Mapping[str, ParaphraseRecord],
) -> AstroViewInput | None:
    """The view's input for ``answer`` under the panel whose reference form is ``form``, or
    None when there is nothing to explain.  ``approved`` maps a statement's SHA-256 to its
    owner-approved paraphrase."""
    refs = _References()
    rules: list[ViewRule] = []

    def rule(ref: str, kind: str, statement: str) -> None:
        if _held(statement):
            return
        record = approved.get(statement_sha256(statement))
        rules.append(
            ViewRule.model_validate(
                {
                    "ref": ref,
                    "kind": kind,
                    "statement": statement,
                    "plain_words": record.text if record is not None else None,
                }
            )
        )
        refs.add(ref, "sentence", statement, role=f"quotes this {kind}'s statement in full")

    for index, evidence in enumerate(answer.evidence, 1):
        rule(f"rule:r{index}", "reviewed rule", evidence.reviewed_statement)
    if answer.timing is not None and answer.timing.status == "MATCH":
        for index, window in enumerate(answer.timing.windows, 1):
            rule(f"rule:t{index}", "reviewed timing rule", window.reviewed_statement)
    if include_provisional:
        for index, provisional in enumerate(answer.provisional_interpretations, 1):
            if provisional.kind == "rule" and not provisional.wording_held:
                rule(f"prov:v{index}", "provisional item", provisional.statement)
    # The panel's chart values: the models read the id and the role only.
    for value in form.values:
        refs.add(
            value.id,
            value.form,
            value.text,
            role=value.role,
            shown=_SHOWN_NAMES.match(value.id) is not None and value.id != "name:answer_date",
        )
    # The app's own method for the area: the houses it reads (from the domain configuration).
    if config is not None and config.houses:
        read = [_ordinal(number) for number in config.houses]
        refs.add(
            "fact:area_houses",
            "clause",
            f"JyotAI reads {_AREAS.get(domain, domain)} from your {_join(read)} "
            + ("house and its lord" if len(read) == 1 else "houses and their lords"),
            shown=True,
        )
    # Each period's lord: the houses it rules and where it is placed (code, not a model).
    planets = {planet.body.value: planet for planet in chart.planets}
    for value in form.values:
        if not value.id.startswith("period:") or value.id == "period:first_mahadasha":
            continue
        match = _ANTARDASHA_LORD.search(value.text) or _PERIOD_LORD.match(value.text)
        if match is None:
            continue
        lord = match.group(1).lower()
        name = _planet(lord)
        period = value.id.split(":", 1)[1]
        ruled = [
            number
            for number in range(1, 13)
            if facts.get(f"jyotish.d1.house.{number}.lord") == lord
        ]
        # Every period gets the same clauses, so their presence says nothing about the lord
        # (Rahu and Ketu rule no sign: the glossary's "house lord" entry).
        ruling = (
            f"{name} rules your {_join([_ordinal(number) for number in ruled])} "
            + ("house" if len(ruled) == 1 else "houses")
            if ruled
            else f"{name} rules no house here (Rahu and Ketu rule no sign)"
        )
        refs.add(
            f"fact:{period}_lord_rules",
            "clause",
            ruling,
            role=f"a whole clause naming the lord of {value.ref} (for a sub-period, the "
            "Antardasha's planet) and the houses it rules",
        )
        placed = planets.get(lord)
        if placed is not None:
            where = f"{placed.sign.value.title()}, your {_ordinal(placed.house_number)} house"
            refs.add(
                f"fact:{period}_lord_in",
                "clause",
                f"{name} is placed in {where}",
                role=f"a whole clause naming the lord of {value.ref} (for a sub-period, the "
                "Antardasha's planet) and where it is placed (its sign and its house)",
            )
    # The panel the reader sees above the view, in reference form.
    panel_paragraphs = [
        ViewPanelParagraph(
            topic=paragraph.topic, text=paragraph.text, provisional=paragraph.provisional
        )
        for paragraph in form.paragraphs
        if (include_provisional or not paragraph.provisional)
        and paragraph.text
        and not _held(paragraph.text)
    ]
    timing_note = next((p.text for p in panel_paragraphs if p.topic == "no_date_or_ranking"), "")
    # Names of the houses, lords and planets the input mentions (none is a chart value: the
    # texts scanned are the reference form, the rules and the app's own method).
    texts = [paragraph.text for paragraph in panel_paragraphs]
    texts += [rule_.statement for rule_ in rules] + [r.plain_words or "" for r in rules]
    texts += [reference.text for reference in refs.items.values() if reference.shown]
    entities = {entity for text in texts for entity in _entities(text)}
    houses = sorted(
        {int(value) for kind, value in entities if kind in {"H", "L"}}
        | set(config.houses if config else ())
    )
    for number in houses:
        refs.add(f"name:house{number}", "noun phrase", f"the {_ordinal(number)} house", shown=True)
        refs.add(f"name:lord{number}", "noun phrase", f"the {_ordinal(number)} lord", shown=True)
    for planet in PLANETS:
        if any(value == planet for kind, value in entities if kind == "P"):
            refs.add(f"name:{planet}", "noun phrase", _planet(planet), shown=True)
    if not panel_paragraphs:
        return None
    return AstroViewInput(
        domain=domain,
        area=_AREAS.get(domain, domain),
        include_provisional=include_provisional,
        panel=tuple(panel_paragraphs),
        rules=tuple(rules),
        references=tuple(refs.items.values()),
        timing_note=timing_note,
    )
