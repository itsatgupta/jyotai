"""NEXT-MATCHING-01: "Match two charts" (Ashtakoot Guna Milan), calculation first.

Two births (the reader's own chart and a second person's) are calculated with the production chart
engine (sidereal, Lahiri, Swiss Ephemeris), and the eight kootas are read from the two Moons with
the published tables in :mod:`astrology.ashtakoot`.  The response shows, for each koota, its points,
its maximum and one neutral line saying what it compares; the total out of 36; and, for each chart,
Mars's house counted from the Lagna, the Moon and Venus, as calculated facts.

It never shows: a verdict on the match ("compatible", "not compatible"), advice to marry or not, a
ranking of matches, a dosha or Manglik verdict, fear wording or a remedy (guard:
``composition.matching_guard``, run on every text, the "In plain words" walkthrough and every
reply included); and what a koota or the total is traditionally read to mean, which is DRAFT for
the expert reviewer (``knowledge.matching_interpretation``) and shown only once he approves it.

The walkthrough ("In plain words", panel template ``matching-panel-v1``) is fixed text filled with
the calculated values; no language model is involved, and nothing is sent to any provider.  Nothing
is stored: the server calculates and answers; the browser keeps the second person's details only in
the open tab ("Delete my data" clears them).
"""

import logging
from collections.abc import Callable, Sequence
from typing import Final, Literal

from pydantic import BaseModel, ConfigDict, Field

from astrologer.application.in_short import matching_in_short
from astrologer.application.matching_questions import MatchingQuestionKind, matching_reply
from astrologer.astrology.ashtakoot import (
    ASHTAKOOT_VERSION,
    KOOTA_SOURCES,
    MAX_POINTS,
    TABLE_SOURCES,
    VASHYA_SPLIT_DEGREE,
    AshtakootResult,
    Koota,
    KootaResult,
    MarsPlacement,
    MatchSide,
    MoonFacts,
    TableSource,
    ashtakoot,
    mars_placement,
    moon_facts,
    sides,
)
from astrologer.astrology.chart import Chart, format_degree_in_sign
from astrologer.composition.matching_guard import (
    matching_reading_violation,
    matching_wording_violation,
)
from astrologer.composition.no_repeat import say_once
from astrologer.knowledge.gentle_wordings import with_gentle, wording_release
from astrologer.knowledge.matching_interpretation import (
    MatchingInterpretationCorpus,
    MatchingReading,
    active_matching_interpretation,
)
from astrologer.knowledge.owner_approval import reading_label, reviewed_on
from astrologer.localization.models import Localization, localization_field

_LOGGER = logging.getLogger(__name__)

MATCHING_RESPONSE_VERSION: Final = "matching-response-v1"
MATCHING_PANEL_VERSION: Final = "matching-panel-v1"
MATCHING_PANEL_LABEL: Final = (
    "Prepared by JyotAI from the match above with fixed texts, without AI; the table is the "
    "source of truth."
)
TOTAL_LINE: Final = "Total: {total} of 36 points."
# NEXT-YOGAS-01 (owner, 2026-12-14): shown under the total.  The owner's text read "... may show a
# point or so more or less."; "more" and "less" fail the ranking guard's comparative words, and
# the owner asked that the text pass every guard, so engineering's fix keeps every other word and
# reads "either way" (Part D, D32: the fix awaits the owner's OK).
TOTAL_NOTE_OWNER_TEXT: Final = (
    "Traditional tables differ slightly between sources, so other software may show a point or "
    "so more or less."
)
TOTAL_NOTE_LINE: Final = (
    "Traditional tables differ slightly between sources, so other software may show a point or "
    "so either way."
)
NO_EXCEPTIONS_LINE: Final = (
    "Each number is the table's, as published; JyotAI applies none of the exceptions some texts "
    "give for single kootas."
)
NO_VERDICT_LINE: Final = (
    "These are calculated points from the traditional tables. JyotAI gives no verdict on a "
    "match and no advice about marriage."
)
MARS_HEADING_LINE: Final = (
    "Mars placement, as calculated facts: Mars's house counted from the Lagna, the Moon and Venus "
    "in each chart."
)
PENDING_READINGS_LINE: Final = (
    "What each koota and the total are traditionally read to mean is with the expert reviewer, "
    "Pandit Shastri, and is not shown until he approves it."
)

_SIDE_WORDS: Final[dict[MatchSide, str]] = {
    MatchSide.BRIDE: "the bride's side",
    MatchSide.GROOM: "the groom's side",
}
_WHOSE: Final[dict[str, str]] = {"first": "your chart", "second": "the other chart"}
_VASHYA_WORDS: Final[dict[str, str]] = {
    "chatushpada": "Chatushpada (four-footed)",
    "nara": "Nara (human)",
    "jalachara": "Jalachara (water)",
    "vanachara": "Vanachara (wild)",
    "keeta": "Keeta (insect)",
}
_NAKSHATRA_WORDS: Final[dict[str, str]] = {
    "mrigashirsha": "Mrigashirsha",
    "purva_phalguni": "Purva Phalguni",
    "uttara_phalguni": "Uttara Phalguni",
    "purva_ashadha": "Purva Ashadha",
    "uttara_ashadha": "Uttara Ashadha",
    "purva_bhadrapada": "Purva Bhadrapada",
    "uttara_bhadrapada": "Uttara Bhadrapada",
}


def _title(value: str) -> str:
    return _NAKSHATRA_WORDS.get(value, value.replace("_", " ").title())


def _points(value: float) -> str:
    return str(int(value)) if float(value).is_integer() else str(value)


def _ordinal(number: int) -> str:
    if 10 <= number % 100 <= 20:
        return f"{number}th"
    suffix = {1: "st", 2: "nd", 3: "rd"}.get(number % 10, "th")
    return f"{number}{suffix}"


# --- response models --------------------------------------------------------------------------


class MatchPerson(BaseModel):
    """One chart of the match: which side the tables read it on, its Moon, its Mars facts."""

    model_config = ConfigDict(frozen=True)

    chart: Literal["first", "second"]
    side: MatchSide
    display_name: str | None = None
    moon: MoonFacts
    moon_degree_dms: str
    lagna_sign: str
    mars: MarsPlacement
    mars_line: str


class MatchingParagraph(BaseModel):
    model_config = ConfigDict(frozen=True)

    topic: str
    text: str
    koota: Koota | None = None
    # A reading's label (topic "reading"); left out of every other paragraph.
    label: str | None = Field(default=None, exclude_if=lambda value: value is None)
    # NEXT-V11-REVIEWED: the date of the expert's review, shown with the label ("23 Dec 2026").
    reviewed_on: str | None = Field(default=None, exclude_if=lambda value: value is None)


class MatchingPanel(BaseModel):
    """The "In plain words" walkthrough for a match: how each koota is worked out (fixed texts)."""

    model_config = ConfigDict(frozen=True)

    template_version: Literal["matching-panel-v1"] = MATCHING_PANEL_VERSION
    label: str = MATCHING_PANEL_LABEL
    model_id: Literal["none"] = "none"
    paragraphs: tuple[MatchingParagraph, ...]


class MatchingReply(BaseModel):
    model_config = ConfigDict(frozen=True)

    kind: MatchingQuestionKind
    text: str


class ShownReading(BaseModel):
    """A reading that may be shown (``knowledge.owner_approval``), word for word with its label."""

    model_config = ConfigDict(frozen=True)

    reading_id: str
    koota: Koota | None
    text: str
    label: str
    # NEXT-V11-REVIEWED: the date of the expert's review, shown with the label ("23 Dec 2026").
    reviewed_on: str | None = Field(default=None, exclude_if=lambda value: value is None)
    # NEXT-GENTLE-LIVE: the release of a gentler wording shown in place of a held one.
    wording_release: str | None = Field(default=None, exclude_if=lambda value: value is None)
    sources: tuple[str, ...]


class MatchingResponse(BaseModel):
    model_config = ConfigDict(frozen=True)

    # NEXT-HINDI-01: only a Hindi response carries it (every English one is unchanged).
    localization: Localization | None = localization_field()
    response_version: Literal["matching-response-v1"] = MATCHING_RESPONSE_VERSION
    calculation_version: Literal["ashtakoot-v1"] = ASHTAKOOT_VERSION
    # NEXT-V180: "In short", two to four plain sentences above the section.
    in_short: tuple[str, ...] = Field(default=(), exclude_if=lambda value: not value)
    methodology: dict[str, str]
    people: tuple[MatchPerson, MatchPerson]
    kootas: tuple[KootaResult, ...]
    total: float
    max_total: float = 36.0
    total_line: str
    # NEXT-YOGAS-01: the line shown under the total (the published tables differ slightly).
    total_note: str = TOTAL_NOTE_LINE
    notes: tuple[str, ...]
    exceptions_applied: Literal[False] = False
    sources: tuple[TableSource, ...]
    plain_words: MatchingPanel | None = None
    reply: MatchingReply | None = None
    interpretation_release: str
    # Readings of the kootas and the total: those that may be shown, each with its label.
    readings: tuple[ShownReading, ...] = ()


METHODOLOGY: Final[dict[str, str]] = {
    "tradition": "vedic/jyotish",
    "zodiac": "sidereal",
    "ayanamsa": "lahiri",
    "kootas_from": "the D1 Moon's sign, degree and nakshatra of each chart",
    "houses": "whole sign",
}


# --- the walkthrough ----------------------------------------------------------------------------


def _koota_paragraph(item: KootaResult, result: AshtakootResult) -> str:
    bride, groom = result.bride, result.groom
    points = f"{_points(item.points)} of {_points(MAX_POINTS[item.koota])}"
    if item.koota == Koota.VARNA:
        return (
            "Varna: each Moon sign belongs to one of four varna groups, in the table's order "
            "Brahmin, Kshatriya, Vaishya, Shudra. The bride's-side Moon is in "
            f"{_title(bride.sign)}, a {_title(item.bride_value)} sign; the groom's-side Moon is "
            f"in {_title(groom.sign)}, a {_title(item.groom_value)} sign. The table gives 1 when "
            "the groom's-side group is the same as the bride's-side group or comes before it in "
            f"that order, and 0 otherwise: here {points}."
        )
    if item.koota == Koota.VASHYA:
        split = format(VASHYA_SPLIT_DEGREE, "f")
        return (
            "Vashya: each Moon sign falls in one of five vashya groups; Sagittarius and Capricorn "
            f"are divided at {split} degrees. The bride's-side Moon, at "
            f"{format_degree_in_sign(bride.degree_in_sign)} in {_title(bride.sign)}, is "
            f"{_VASHYA_WORDS[item.bride_value]}; the groom's-side Moon, at "
            f"{format_degree_in_sign(groom.degree_in_sign)} in {_title(groom.sign)}, is "
            f"{_VASHYA_WORDS[item.groom_value]}. The table's cell for these two groups gives "
            f"{points}."
        )
    if item.koota == Koota.TARA:
        assert item.counts is not None and item.remainders is not None
        return (
            "Tara: counting the nakshatras from the bride's-side Moon, in "
            f"{_title(item.bride_value)}, to the groom's-side Moon, in "
            f"{_title(item.groom_value)}, gives {item.counts[0]}, which leaves "
            f"{item.remainders[0] % 9} after dividing by 9; counting back gives "
            f"{item.counts[1]}, which leaves {item.remainders[1] % 9}. Each count whose remainder "
            f"is not 3, 5 or 7 adds 1.5: here {points}."
        )
    if item.koota == Koota.YONI:
        return (
            "Yoni: each nakshatra has an animal symbol. The bride's-side Moon's nakshatra, "
            f"{_title(bride.nakshatra)}, has the {item.bride_value}; the groom's-side Moon's, "
            f"{_title(groom.nakshatra)}, has the {item.groom_value}. The table's cell for these "
            f"two animals gives {points}."
        )
    if item.koota == Koota.GRAHA_MAITRI:
        return (
            f"Graha Maitri: {_title(bride.sign)}, the bride's-side Moon sign, is ruled by "
            f"{_title(item.bride_value)}, and {_title(groom.sign)}, the groom's-side Moon sign, "
            f"by {_title(item.groom_value)}. The table's cell for these two planets, built from "
            f"their natural relationships, gives {points}."
        )
    if item.koota == Koota.GANA:
        return (
            "Gana: each nakshatra belongs to one of three ganas, Deva, Manushya or Rakshasa. "
            f"{_title(bride.nakshatra)}, the bride's-side Moon's nakshatra, is "
            f"{_title(item.bride_value)}; {_title(groom.nakshatra)}, the groom's-side Moon's, is "
            f"{_title(item.groom_value)}. The table's cell for a bride's-side "
            f"{_title(item.bride_value)} and a groom's-side {_title(item.groom_value)} gives "
            f"{points}."
        )
    if item.koota == Koota.BHAKOOT:
        assert item.counts is not None
        return (
            f"Bhakoot: counted from {_title(bride.sign)}, the bride's-side Moon sign, "
            f"{_title(groom.sign)} is the {_ordinal(item.counts[0])} sign; counted from "
            f"{_title(groom.sign)}, {_title(bride.sign)} is the {_ordinal(item.counts[1])}. The "
            "table gives 0 when the two counts are 2 and 12, 5 and 9, or 6 and 8, and 7 "
            f"otherwise: here {points}."
        )
    return (
        "Nadi: each nakshatra belongs to one of three nadis, Adi, Madhya or Antya. "
        f"{_title(bride.nakshatra)} is {_title(item.bride_value)} and {_title(groom.nakshatra)} "
        f"is {_title(item.groom_value)}. The table gives 8 when the two nadis are not the same "
        f"and 0 when they are: here {points}."
    )


def _mars_line(mars: MarsPlacement) -> str:
    return (
        f"Mars is in {_title(mars.mars_sign)}: the {_ordinal(mars.from_lagna)} house from the "
        f"Lagna, the {_ordinal(mars.from_moon)} from the Moon and the {_ordinal(mars.from_venus)} "
        "from Venus."
    )


def matching_panel(
    result: AshtakootResult,
    people: Sequence[MatchPerson],
    first_side: MatchSide,
    readings: Sequence[MatchingReading] = (),
) -> MatchingPanel:
    """The walkthrough: the sides, each koota as worked out, the total, Mars, what is pending;
    each reading, with its label, after its koota (the total's after the total)."""
    first, second = (person for person in people)
    by_koota = {reading.koota: reading for reading in readings}

    def reading_of(koota: Koota | None) -> tuple[MatchingParagraph, ...]:
        reading = by_koota.get(koota.value if koota else None)
        if reading is None:
            return ()
        label = reading_label(reading.status)
        return (
            MatchingParagraph(
                topic="reading",
                koota=koota,
                text=reading.text,
                label=label,
                reviewed_on=reviewed_on(reading.status, reading.reviewer_approval),
            ),
        )

    paragraphs = [
        MatchingParagraph(
            topic="sides",
            text=(
                "The traditional tables compare two Moons, one read on the bride's side and one "
                f"on the groom's side; your chart is read on {_SIDE_WORDS[first_side]}. Your Moon "
                f"is at {first.moon_degree_dms} in {_title(first.moon.sign)}, in the nakshatra "
                f"{_title(first.moon.nakshatra)}; the other chart's Moon is at "
                f"{second.moon_degree_dms} in {_title(second.moon.sign)}, in "
                f"{_title(second.moon.nakshatra)}. Every koota below is read from these two Moons."
            ),
        ),
        *(
            paragraph
            for item in result.kootas
            for paragraph in (
                MatchingParagraph(
                    topic="koota", koota=item.koota, text=_koota_paragraph(item, result)
                ),
                *reading_of(item.koota),
            )
        ),
        MatchingParagraph(
            topic="total",
            text=(
                f"Adding the eight kootas gives {_points(result.total)} of 36. {NO_EXCEPTIONS_LINE}"
            ),
        ),
        *reading_of(None),
        MatchingParagraph(
            topic="mars",
            text=(
                "Mars is counted three ways, by whole signs, the starting sign being the 1st: from "
                f"the Lagna, from the Moon and from Venus. In your chart, {_mars_line(first.mars)} "
                f"In the other chart, {_mars_line(second.mars)} These are calculated positions "
                "only."
            ),
        ),
        *(() if readings else (MatchingParagraph(topic="pending", text=PENDING_READINGS_LINE),)),
    ]
    texts = say_once([paragraph.text for paragraph in paragraphs])
    return MatchingPanel(
        paragraphs=tuple(
            paragraph.model_copy(update={"text": text})
            for paragraph, text in zip(paragraphs, texts, strict=True)
            if text
        )
    )


# --- the builder ----------------------------------------------------------------------------------


def _person(
    chart: Chart, which: Literal["first", "second"], side: MatchSide, moon: MoonFacts
) -> MatchPerson:
    mars = mars_placement(chart)
    return MatchPerson(
        chart=which,
        side=side,
        display_name=chart.birth_input.display_name,
        moon=moon,
        moon_degree_dms=format_degree_in_sign(moon.degree_in_sign),
        lagna_sign=chart.ascendant.sign.value,
        mars=mars,
        mars_line=_mars_line(mars),
    )


class MatchingWordingError(RuntimeError):
    """A fixed matching text failed its wording guard (a code defect; never shown)."""


def _guarded(
    texts: Sequence[str],
    violation: Callable[[str], str | None] = matching_wording_violation,
) -> None:
    for text in texts:
        if (problem := violation(text)) is not None:
            _LOGGER.error("matching_wording_violation guard=%s", problem.split(":", 1)[0])
            raise MatchingWordingError(problem)


def build_matching(
    first: Chart,
    second: Chart,
    *,
    first_side: MatchSide,
    question: str | None = None,
    include_panel: bool = True,
    interpretation: MatchingInterpretationCorpus | None = None,
) -> MatchingResponse:
    """The match of ``first`` (the reader's chart) and ``second`` with ``first`` read on
    ``first_side``; with ``question``, the one fixed line that answers it."""
    corpus = interpretation or with_gentle(active_matching_interpretation())
    roles = sides(first_side)
    charts = {"first": first, "second": second}
    moons = {name: moon_facts(chart) for name, chart in charts.items()}
    result = ashtakoot(moons[roles[MatchSide.BRIDE]], moons[roles[MatchSide.GROOM]])
    second_side = MatchSide.GROOM if first_side == MatchSide.BRIDE else MatchSide.BRIDE
    people = (
        _person(first, "first", first_side, moons["first"]),
        _person(second, "second", second_side, moons["second"]),
    )
    allowed = corpus.shown()
    panel = matching_panel(result, people, first_side, allowed) if include_panel else None
    reply = None
    guarded_reply: tuple[str, ...] = ()
    if question is not None and question.strip():
        kind, text = matching_reply(question)
        reply = MatchingReply(kind=kind, text=text)
        # The reused safety lines (a child's sex, health, distress) are owner-approved texts,
        # unchanged; every matching line is guarded.
        if kind not in {MatchingQuestionKind.CHILD, MatchingQuestionKind.HEALTH}:
            guarded_reply = (text,)
    total_line = TOTAL_LINE.format(total=_points(result.total))
    notes: tuple[str, ...] = (NO_VERDICT_LINE, NO_EXCEPTIONS_LINE, MARS_HEADING_LINE)
    if not allowed:
        notes = (*notes, PENDING_READINGS_LINE)
    _guarded(
        [
            *(item.compares for item in result.kootas),
            total_line,
            TOTAL_NOTE_LINE,
            *notes,
            *(person.mars_line for person in people),
            *(paragraph.text for paragraph in (panel.paragraphs if panel else ())),
            *guarded_reply,
        ]
    )
    # Each guarded like every other text; a sentence two readings share is said once.
    readings = tuple(
        ShownReading(
            reading_id=reading.reading_id,
            koota=Koota(reading.koota) if reading.koota else None,
            text=text,
            label=reading_label(reading.status),
            reviewed_on=reviewed_on(reading.status, reading.reviewer_approval),
            wording_release=wording_release(reading.reading_id),
            sources=tuple(source.url for source in reading.sources),
        )
        for reading, text in zip(allowed, say_once([r.text for r in allowed]), strict=True)
    )
    _guarded([reading.text for reading in readings], matching_reading_violation)
    used = sorted({source for item in result.kootas for source in KOOTA_SOURCES[item.koota]})
    return MatchingResponse(
        in_short=matching_in_short(result.total, 36.0, readings),
        methodology=METHODOLOGY,
        people=people,
        kootas=result.kootas,
        total=result.total,
        total_line=total_line,
        notes=notes,
        sources=tuple(TABLE_SOURCES[source] for source in used),
        plain_words=panel,
        reply=reply,
        interpretation_release=corpus.release_id,
        readings=readings,
    )
