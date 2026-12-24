"""NEXT-ASTRO-VIEW-01: the input of the Astrologer's view, built by code from the finished answer.

What the writer and the judge read (``composition.astro_view.AstroViewInput.payload``; input v3,
the owner's style feedback of 2026-12-05):

* the parts of the deterministic panel the view explains, in their **reference form** (owner
  decision, 2026-12-05): the derivation (the Lagna, the area's houses, their lords and where they
  are placed, the kārakas) with every chart value replaced by its reference id
  (``{fact:lagna_sign}``, ``{fact:lord10_place}``), the rule paraphrase paragraphs, the terms,
  the timing note and (toggle on) the provisional paragraphs.  The Dasha walkthrough is left out:
  the periods come as two sentences written by code (below);
* the parts of the answer the panel does not explain, in reference form too (input v4, the
  owner's coverage instruction of 2026-12-05): the D9 factors of a Marriage answer
  (``application.marriage_d9.d9_marriage_view_form``), every D9 value a reference with a role;
* the sections the view must cover (``AstroViewInput.sections``: the D1 chart factors, the D9
  factors, the rules, the provisional items, the periods), each with its references;
* the rules the answer shows (each reviewed rule, each matched timing rule and, toggle on, each
  provisional rule), each with its **owner-approved plain words** and a reference that renders
  them.  Never the admitted statement: the answer already shows it, and the view must not quote
  it (owner, 2026-12-05);
* the references: for each chart value its id, how it reads and a fixed role that holds no value
  ("the sign of your Lagna (the rising sign)"); the two period sentences
  (``{fact:periods_domain}``: the periods of the area's lords and kārakas, running on the
  answer's date or named by the answer, each period's dates once and a Mahadasha in its own
  Antardasha said once; ``{fact:periods_other}``: the other periods in one short sentence without
  dates), role only, so no model learns which period belongs to which lord; and the names the
  input mentions with their text, which hold no chart value ("the 10th house", "the 10th lord",
  "Venus"), and the houses the app reads for the area.

The app keeps every value and renders it after the checks; the models never see one.  Never
included: the question text, birth details, held text (every held notice and held item) or
review-pack content.  The glossary goes in the models' fixed instructions.
"""

import re
from collections.abc import Mapping, Sequence
from typing import Final

from astrologer.application.commentary_selection import (
    placed_commentaries,
    shown_provisional_rules,
)
from astrologer.application.domain_pipeline import DomainConfig
from astrologer.application.plain_words_panel import PanelViewForm
from astrologer.composition.astro_view import (
    GENERAL_APPROVAL_LABEL_REF,
    GENERAL_APPROVAL_LABEL_ROLE,
    INPUT_VERSION,
    INPUT_VERSION_V8,
    AstroViewInput,
    InputVersion,
    ViewCommentary,
    ViewPanelParagraph,
    ViewReference,
    ViewRule,
)
from astrologer.composition.children_guard import CHILD_HELD_NOTICE, SOURCE_HELD_NOTICE
from astrologer.composition.models import (
    GENERAL_APPROVAL_LABEL,
    SHOWN_BY_DEFAULT,
    DetailedComposedAnswer,
)
from astrologer.composition.plain_words import PLANETS, _entities
from astrologer.knowledge.commentary import CommentaryContext, CommentaryLibrary
from astrologer.knowledge.plain_words_paraphrases import ParaphraseRecord, statement_sha256
from astrologer.knowledge.provisional import HELD_STATEMENT
from astrologer.knowledge.reviewer_identity import REVIEWER_NAME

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
# A period's text: its name, then its dates ("(18 Mar 2015 to 18 Mar 2031)", or "..., continuing
# past the window)"); a named period may carry a note such as "(your 4th lord)".
_PERIOD_DATES: Final = re.compile(
    r"\s*(\(\d{1,2} [A-Z][a-z]{2} \d{4} to \d{1,2} [A-Z][a-z]{2} \d{4}(?:, [^)]*)?\))$"
)
_LORD_NOTE: Final = re.compile(r" \(your [^)]*\)")
_OWN_ANTARDASHA_IN: Final = re.compile(rf"the ({_NAMES}) Antardasha in the \1 Mahadasha")
_OWN_ANTARDASHA_SLASH: Final = re.compile(rf"the ({_NAMES}) Mahadasha / \1 Antardasha")
_NAMED_PERIOD: Final = re.compile(r"^period:p\d+$")
_NAME_REF: Final = re.compile(r"\{name:([a-z0-9_]{1,40})\}")
# Relevant periods the domain sentence lists with their dates (the rest: "with further ones").
MAX_LISTED_PERIODS: Final = 2
PERIODS_DOMAIN_ROLE: Final = (
    "a whole sentence or two, written by the app: the periods running on the date of this "
    "answer and those the answer names that belong to a lord of the houses JyotAI reads for the "
    "area or to a kāraka it shows, each period's dates once, and which lord or kāraka each "
    "belongs to (or that none of them does)"
)
PERIODS_OTHER_ROLE: Final = (
    "one short sentence, written by the app: the other periods running on the date of this "
    "answer or named by the answer, without dates"
)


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


def _period_parts(text: str) -> tuple[str, str]:
    """A period's name (without a "(your 4th lord)" note, a Mahadasha in its own Antardasha said
    once) and its dates ("(18 Mar 2015 to 18 Mar 2031)", or "" when it has none)."""
    match = _PERIOD_DATES.search(text)
    name = text[: match.start()] if match else text
    dates = match.group(1) if match else ""
    name = _LORD_NOTE.sub("", name)
    name = _OWN_ANTARDASHA_IN.sub(r"the \1 Mahadasha's own Antardasha", name)
    name = _OWN_ANTARDASHA_SLASH.sub(r"the \1 Mahadasha and its own Antardasha", name)
    return name, dates


def _period_lord(text: str) -> str | None:
    """A period's own lord: for a sub-period the Antardasha's planet."""
    match = _ANTARDASHA_LORD.search(text) or _PERIOD_LORD.match(text)
    return match.group(1).lower() if match is not None else None


class _Roles:
    """Which planets the area's periods are read for: the lords of the houses the app reads for
    the area and the kārakas the panel shows, each with its role ("your 10th lord", "the kāraka
    JyotAI shows for marriage")."""

    def __init__(
        self,
        facts: Mapping[str, object],
        config: DomainConfig | None,
        karakas: Sequence[str],
        domain: str,
    ) -> None:
        self.lords: dict[str, list[int]] = {}
        for number in config.houses if config else ():
            lord = facts.get(f"jyotish.d1.house.{number}.lord")
            if isinstance(lord, str):
                self.lords.setdefault(lord, []).append(number)
        self.karakas = list(karakas)
        self.domain = domain

    def order(self) -> list[str]:
        return list(dict.fromkeys((*self.lords, *self.karakas)))

    def __contains__(self, planet: object) -> bool:
        return planet in self.lords or planet in self.karakas

    def _karaka_role(self, several: bool) -> str:
        if len(self.karakas) == 1:
            return f"the kāraka JyotAI shows for {self.domain}"
        return f"{'kārakas' if several else 'a kāraka'} JyotAI shows for {self.domain}"

    def role(self, planet: str) -> str:
        parts = []
        if planet in self.lords:
            parts.append(f"your {_join([_ordinal(n) for n in self.lords[planet]])} lord")
        if planet in self.karakas:
            parts.append(self._karaka_role(several=False))
        return " and ".join(parts)

    def groups(self, planets: Sequence[str]) -> str:
        """ "Mercury, your 4th lord, and of Venus and Jupiter, kārakas JyotAI shows for
        property": the lords one by one, then the kārakas that are not lords together."""
        lords = [p for p in planets if p in self.lords]
        others = [p for p in planets if p not in self.lords]
        parts = [f"{_planet(p)}, {self.role(p)}" for p in lords]
        if others:
            names = _join([_planet(p) for p in others])
            parts.append(f"{names}, {self._karaka_role(several=len(others) > 1)}")
        return ", and of ".join(parts)


def _period_sentences(values: Mapping[str, object], roles: _Roles) -> tuple[str | None, str | None]:
    """The two period sentences (code, not a model): the periods of the area's lords and
    kārakas first, each period's dates once and a Mahadasha in its own Antardasha said once;
    then the other periods in one short sentence without dates."""
    texts = {key: str(value) for key, value in values.items()}
    domain: list[str] = []
    other_running = ""
    md, ad = texts.get("period:running_md", ""), texts.get("period:running_ad", "")
    date = texts.get("name:answer_date")
    md_lord, ad_lord = _period_lord(md), _period_lord(ad)
    if date and md_lord is not None and ad_lord is not None:
        md_name, md_dates = _period_parts(md)
        ad_name, ad_dates = _period_parts(ad)
        lead = f"On {date}, the date of this answer, "
        if md_lord == ad_lord:
            running = f"{md_name} {md_dates} is running in its own Antardasha {ad_dates}"
            if md_lord in roles:
                domain.append(f"{lead}{running}, and {_planet(md_lord)} is {roles.role(md_lord)}.")
            else:
                other_running = f"{lead}{md_name} is running in its own Antardasha"
        elif md_lord in roles and ad_lord in roles:
            domain.append(
                f"{lead}{md_name} {md_dates} is running, and inside it {ad_name} {ad_dates}; "
                f"{_planet(md_lord)} is {roles.role(md_lord)}, and {_planet(ad_lord)} is "
                f"{roles.role(ad_lord)}."
            )
        elif md_lord in roles:
            domain.append(
                f"{lead}{md_name} {md_dates} is running, and {_planet(md_lord)} is "
                f"{roles.role(md_lord)}."
            )
            other_running = f"Also running, inside {md_name}, is {ad_name}"
        elif ad_lord in roles:
            domain.append(
                f"{lead}{ad_name} {ad_dates} is running inside {md_name}, and "
                f"{_planet(ad_lord)} is {roles.role(ad_lord)}."
            )
        else:
            other_running = f"{lead}{md_name} is running, and inside it {ad_name}"
    # A period the answer names twice under two names ("the Mars Antardasha in the Jupiter
    # Mahadasha" and "the Jupiter Mahadasha / Mars Antardasha", the same dates) is given once.
    named: list[str] = []
    seen: set[tuple[str | None, str]] = set()
    for key, text in texts.items():
        period = (_period_lord(text), _period_parts(text)[1])
        if _NAMED_PERIOD.match(key) and period not in seen:
            seen.add(period)
            named.append(text)
    relevant = [text for text in named if _period_lord(text) in roles]
    others = [text for text in named if _period_lord(text) not in roles]
    if relevant:
        lords = {_period_lord(text) for text in relevant}
        planets = [planet for planet in roles.order() if planet in lords]
        listed = [" ".join(_period_parts(text)).strip() for text in relevant]
        shown = listed[:MAX_LISTED_PERIODS]
        more = len(listed) > MAX_LISTED_PERIODS
        domain.append(
            f"The answer names {'periods' if len(listed) > 1 else 'a period'} of "
            f"{roles.groups(planets)}: {_join(shown)}"
            + (", with further ones listed above with their dates." if more else ".")
        )
    if not domain and roles.order() and (md or named):
        domain.append(
            "None of the periods running on the date of this answer or named in it belongs to "
            f"{roles.groups(roles.order()).replace(', and of ', ', or to ')}."
        )
    other_named = ""
    if others:
        names = [_period_parts(text)[0] for text in others]
        other_named = (
            f"the answer also names {_join(names)}"
            if len(names) <= MAX_LISTED_PERIODS
            else "the answer also names other periods, listed above with their dates"
        )
    parts = [part for part in (other_running, other_named) if part]
    other = "; ".join(parts) + "." if parts else None
    if other is not None:
        other = other[:1].upper() + other[1:]
    return (" ".join(domain) or None), other


def build_astro_view_input(
    answer: DetailedComposedAnswer,
    form: PanelViewForm,
    *,
    facts: Mapping[str, object],
    domain: str,
    config: DomainConfig | None,
    include_provisional: bool,
    approved: Mapping[str, ParaphraseRecord],
    answer_form: PanelViewForm | None = None,
    commentary: CommentaryLibrary | None = None,
    context: CommentaryContext | None = None,
) -> AstroViewInput | None:
    """The view's input for ``answer`` under the panel whose reference form is ``form``, or
    None when there is nothing to explain.  ``approved`` maps a statement's SHA-256 to its
    owner-approved paraphrase; ``answer_form`` is the reference form of the answer's parts the
    panel does not explain (the D9 factors), when it has any.

    NEXT-COMMENTARY-01 and -02: with ``commentary`` active (the reviewer unlocked at least one
    commentary: his approval of it or his general approval of the set) the input is v7 and
    carries the unlocked commentaries whose situation holds in ``context``, at most two, in the
    owner's order (timing rule, natal rule, running period, synthesis point), each bound to the
    reference it goes with (its rule's, or the area's period sentence) and carrying its label;
    otherwise it is v5, exactly as before.

    NEXT-PANEL-FIX-2 (owner decision, 2026-12-12): the input is v8 (v7 with each reading under the
    reviewer's general approval given with its label, which the view describes it with) whenever
    a commentary is unlocked or the answer shows a reading under general approval."""
    refs = _References()
    rules: list[ViewRule] = []

    def rule(ref: str, kind: str, statement: str, *, general_approval: bool = False) -> None:
        if _held(statement):
            return
        record = approved.get(statement_sha256(statement))
        plain_words = record.text if record is not None else None
        rules.append(
            ViewRule.model_validate(
                {
                    "ref": ref,
                    "kind": kind,
                    "statement": statement,
                    "plain_words": plain_words,
                    "general_approval": general_approval,
                }
            )
        )
        # The reference renders the owner-approved plain words, never the admitted statement
        # (the answer shows it just above; owner, 2026-12-05).  No plain words: no reference.
        if plain_words is not None and not _held(plain_words):
            refs.add(
                ref,
                "sentence",
                plain_words,
                role=f"the owner-approved plain words of this {kind}, in full",
            )

    for index, evidence in enumerate(answer.evidence, 1):
        rule(f"rule:r{index}", "reviewed rule", evidence.reviewed_statement)
    if answer.timing is not None and answer.timing.status == "MATCH":
        for index, window in enumerate(answer.timing.windows, 1):
            rule(f"rule:t{index}", "reviewed timing rule", window.reviewed_statement)
    # NEXT-PANEL-FIX (owner decision, 2026-12-12): a provisional rule the reader sees, as the panel
    # and the commentaries read it: under the general approval by default, a draft one only with
    # the toggle (numbered by its place in the answer, as before).
    seen = {
        id(item)
        for item in shown_provisional_rules(answer, include_provisional=include_provisional)
    }
    for index, provisional in enumerate(answer.provisional_interpretations, 1):
        if id(provisional) in seen:
            rule(
                f"prov:v{index}",
                "provisional item",
                provisional.statement,
                # NEXT-V11-REVIEWED: the view (off) gives a reviewed reading the weaker label.
                general_approval=provisional.approval in SHOWN_BY_DEFAULT,
            )
    # NEXT-PANEL-FIX-2 (v8): the label of the readings under general approval, rendered by the app
    # from its reference (the models read its role only).
    if any(item.general_approval for item in rules):
        refs.add(
            GENERAL_APPROVAL_LABEL_REF,
            "noun phrase",
            GENERAL_APPROVAL_LABEL,
            role=GENERAL_APPROVAL_LABEL_ROLE,
        )
    # The parts of the panel the view explains, in reference form: everything but the Dasha
    # walkthrough (its periods come as the two sentences below).
    panel_paragraphs = [
        ViewPanelParagraph(
            topic=paragraph.topic, text=paragraph.text, provisional=paragraph.provisional
        )
        for paragraph in form.paragraphs
        if paragraph.topic != "dasha"
        and (include_provisional or not paragraph.provisional)
        and paragraph.text
        and not _held(paragraph.text)
    ]
    panel_text = " ".join(paragraph.text for paragraph in panel_paragraphs)
    # The answer's parts the panel does not explain (the D9 factors), in reference form.
    answer_parts = [
        ViewPanelParagraph(topic=paragraph.topic, text=paragraph.text)
        for paragraph in (answer_form.paragraphs if answer_form is not None else ())
        if paragraph.text and not _held(paragraph.text)
    ]
    parts_text = " ".join(paragraph.text for paragraph in answer_parts)
    # The chart values those parts use: the models read the id and the role only.  Every other
    # value of the panel (the Dasha walkthrough's) is held back and scanned for (``held``).
    held: list[str] = []
    values = (*form.values, *(answer_form.values if answer_form is not None else ()))
    for value in values:
        if value.ref not in panel_text and value.ref not in parts_text:
            held.append(value.text)
            continue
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
    # The periods, as two sentences written by code: the area's lords and kārakas first.
    karakas = [
        value.id.removeprefix("fact:karaka_").removesuffix("_place")
        for value in form.values
        if value.id.startswith("fact:karaka_") and value.ref in panel_text
    ]
    roles = _Roles(facts, config, karakas, domain)
    periods_domain, periods_other = _period_sentences(
        {value.id: value.text for value in form.values}, roles
    )
    if periods_domain is not None:
        refs.add("fact:periods_domain", "sentence", periods_domain, role=PERIODS_DOMAIN_ROLE)
    if periods_other is not None:
        refs.add("fact:periods_other", "sentence", periods_other, role=PERIODS_OTHER_ROLE)
    timing_note = next((p.text for p in panel_paragraphs if p.topic == "no_date_or_ranking"), "")
    # NEXT-COMMENTARY-01 and -02: the unlocked commentaries for this answer (input v7, now v8).
    # NEXT-PANEL-FIX-2: v8 also for a reading under general approval without any commentary.
    unlocked = commentary is not None and commentary.active
    version: InputVersion = (
        INPUT_VERSION_V8
        if unlocked or any(item.general_approval for item in rules)
        else INPUT_VERSION
    )
    commentaries: list[ViewCommentary] = []
    if commentary is not None and unlocked:
        rule_refs = {
            statement_sha256(item.statement): item.ref for item in rules if item.ref in refs.items
        }
        # The panel's selection too (``commentary_selection``): in the owner's order, at most two,
        # each with its place in this answer.
        chosen = (
            placed_commentaries(
                commentary,
                context,
                explained=rule_refs.keys(),
                periods_shown="fact:periods_domain" in refs.items,
            )
            if context is not None
            else ()
        )
        for selected in chosen:
            situation = selected.situation
            goes_with: str | None = None
            if situation.type in {"natal_rule", "timing_rule"}:
                goes_with = rule_refs.get(situation.statement_sha256 or "")
            elif situation.type == "dasha_role":
                goes_with = "fact:periods_domain"
            ref = f"comm:c{len(commentaries) + 1}"
            refs.add(
                ref,
                "sentence",
                selected.text,
                role=f"a senior astrologer's commentary on {situation.about}, in full",
            )
            commentaries.append(
                ViewCommentary(
                    ref=ref,
                    commentary_id=selected.record.commentary_id,
                    commentary_version=selected.record.commentary_version,
                    type=situation.type,
                    about=situation.about,
                    text=selected.text,
                    reviewer=REVIEWER_NAME,
                    label=selected.record.label,
                    sources=selected.record.sources,
                    goes_with=goes_with,
                )
            )
    # Names of the houses, lords and planets the input mentions (none is a chart value: the
    # texts scanned are the reference form, the plain words and the app's own method).
    texts = [paragraph.text for paragraph in panel_paragraphs]
    texts += [paragraph.text for paragraph in answer_parts]
    texts += [r.plain_words or "" for r in rules]
    texts += [item.text for item in commentaries]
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
    # A name the answer's parts use in reference form ("{name:venus}", "{name:d9_lord7}": "the D9
    # 7th lord", "{name:d1_lord7}": "the D1 7th lord").
    for match in _NAME_REF.finditer(parts_text):
        name = match.group(1)
        numbered = re.fullmatch(r"(?:(d1|d9)_)?(house|lord)(\d+)", name)
        if numbered is not None:
            chart = f"{numbered.group(1).upper()} " if numbered.group(1) else ""
            text = f"the {chart}{_ordinal(int(numbered.group(3)))} {numbered.group(2)}"
        elif name in PLANETS:
            text = _planet(name)
        else:
            continue
        refs.add(f"name:{name}", "noun phrase", text, shown=True)
    if not panel_paragraphs:
        return None
    return AstroViewInput(
        input_version=version,
        domain=domain,
        area=_AREAS.get(domain, domain),
        # NEXT-PANEL-FIX: also when a provisional rule is read by default, so that the view labels
        # it and must cover it; NEXT-PANEL-FIX-2: a draft one only (a reading under general
        # approval has its own section and is described with its label, never as provisional
        # with the toggle off).
        include_provisional=include_provisional
        or any(item.kind == "provisional item" and not item.general_approval for item in rules),
        panel=tuple(panel_paragraphs),
        answer_parts=tuple(answer_parts),
        rules=tuple(rules),
        references=tuple(refs.items.values()),
        timing_note=timing_note,
        held_values=tuple(dict.fromkeys(text for text in held if text)),
        commentaries=tuple(commentaries),
        commentary_release=commentary.release_id if commentary is not None and unlocked else None,
    )
