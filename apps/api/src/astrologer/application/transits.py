"""NEXT-TRANSITS-01: "Transits now", calculated facts with no verdict.

:func:`build_transits` turns a gochara snapshot (``astrology.gochara``) into what the chart page
shows for one date: each planet's sign, the house that sign is counted from the reader's Lagna and
from the Moon, and the dates it entered the sign and leaves it, Saturn and Jupiter first; for
those two, the plain fact of their passage from the Moon ("Saturn is moving through the 12th sign
from your Moon, from <date> to <date>."); fixed notes; and, behind the same switch as the "In
plain words" panel, a walkthrough of how each house is counted (panel template
``transits-panel-v1``; fixed texts filled with calculated values, no language model).

It never shows a verdict on a transit, a warning, fear wording or a remedy, and never "Sade Sati
dosha": every text passes ``composition.transit_guard`` at runtime (a failing fixed text is a code
defect, never shown).  What a transit is traditionally read to mean is DRAFT for the expert
reviewer (``knowledge.transit_interpretation``) and shown only once he approves it.

:func:`transit_line` gives the consultation its one line for a transit question ("Am I in Sade
Sati?", "Is Saturn bad for me?", "Where is Jupiter now?"): the calculated fact for the question's
planet at the consultation's date, and where to see the rest.

The texts are engineering's, in use, and DRAFT for the owner (``docs/review/plain-words-review.md``,
Part F).
"""

import logging
from collections.abc import Iterable, Sequence
from datetime import UTC, date, datetime, time
from typing import Final
from zoneinfo import ZoneInfo

from astrologer.astrology.chart import Chart, format_degree_in_sign
from astrologer.astrology.ephemeris import CelestialBody
from astrologer.astrology.gochara import (
    HIGHLIGHTED,
    GocharaEngine,
    GocharaPlanet,
    GocharaSnapshot,
)
from astrologer.composition.no_repeat import say_once
from astrologer.composition.transit_guard import (
    transit_reading_violation,
    transit_wording_violation,
)
from astrologer.composition.transit_models import (
    TRANSITS_PANEL_LABEL,
    ShownTransitReading,
    TransitParagraph,
    TransitShown,
    TransitsPanel,
    TransitsResponse,
)
from astrologer.knowledge.gentle_wordings import with_gentle, wording_release
from astrologer.knowledge.owner_approval import reading_label, reviewed_on
from astrologer.knowledge.transit_interpretation import (
    TransitInterpretationCorpus,
    TransitReading,
    active_transit_interpretation,
)
from astrologer.questions.transit_scope import TransitQuestion, TransitQuestionKind

_LOGGER = logging.getLogger(__name__)


# --- fixed texts (Part F of the owner's sheet, DRAFT) --------------------------------------------

TRANSITS_LEAD: Final = (
    "Where each planet is moving on {date}, as calculated facts: its sign, the house that sign is "
    "counted from your Lagna and from your Moon, and the dates it entered the sign and leaves it."
)
HIGHLIGHT_NOTE: Final = (
    "Saturn and Jupiter move slowly: Saturn stays in a sign for about two and a half years and "
    "Jupiter for about a year, so they are shown first."
)
PLANET_LINE: Final = (
    "{planet} is in {sign}: your {lagna_house} house from the Lagna and the {moon_house} sign "
    "from your Moon. It entered {sign} from {entered_from} on {entered_on} and leaves it for "
    "{leaves_for} on {leaves_on}."
)
RETROGRADE_LINE: Final = "It is retrograde (moving backward through the signs) on this date."
MOON_LINE: Final = (
    "{planet} is moving through the {moon_house} sign from your Moon, from {entered_on} to "
    "{leaves_on}."
)
NO_VERDICT_NOTE: Final = (
    "JyotAI shows where the planets are moving as calculated facts. It gives no verdict or advice "
    "on any transit, and the order of the planets says nothing about any of them."
)
PENDING_READINGS_NOTE: Final = (
    "What a transit is traditionally read to mean is with the expert reviewer, Pandit Shastri, "
    "and is not shown until he approves it."
)
TIMEZONE_NOTE: Final = (
    "Dates are given in your birthplace's time zone ({timezone}); near midnight, the date "
    "elsewhere can differ by a day."
)
METHOD_NOTE: Final = (
    "Positions are sidereal (Lahiri) from the Swiss Ephemeris, Rahu and Ketu being the true "
    "nodes; each sign change is found to the second."
)
BASIS_SENTENCE: Final = (
    "Your Lagna is {lagna} and your Moon is in {moon} in your birth chart. A transiting planet's "
    "house is counted by whole signs from each of them: {lagna} is the 1st house from the Lagna, "
    "and {moon} is the 1st sign from the Moon."
)
SAME_SIGN_BASIS_SENTENCE: Final = (
    "Your Lagna is {lagna} and your Moon is in {lagna} too, in your birth chart. A transiting "
    "planet's house is counted by whole signs from that sign, {lagna} being the 1st, so its house "
    "from the Lagna and its sign from the Moon are the same number."
)
SIGN_SENTENCE: Final = (
    "Counting from {lagna} as the 1st, {sign} is the {lagna_house}; counting from {moon} as the "
    "1st, it is the {moon_house}. So {planets} {verb} in your {lagna_house} house from the Lagna "
    "and the {moon_house} sign from your Moon."
)
SAME_SIGN_SENTENCE: Final = (
    "Counting from {lagna} as the 1st, {sign} is the {lagna_house}. So {planets} {verb} in your "
    "{lagna_house} house from the Lagna and the {moon_house} sign from your Moon."
)
DATES_SENTENCE: Final = (
    "Each date comes from the ephemeris: JyotAI finds the moment a planet crossed into its present "
    "sign and the moment it crosses out, to the second, and gives the date in {timezone}. A planet "
    "moving backward (retrograde) leaves a sign into the one before it, so the sign it leaves for "
    "can be the one it came from."
)
NODES_SENTENCE: Final = (
    "Rahu and Ketu are always exactly opposite each other, so they change signs at the same "
    "moment; they usually move backward through the signs."
)

# The consultation's one line for a transit question (Part F; DRAFT).
SADE_SATI_LINE: Final = (
    "As of {date}, Saturn is moving through the {moon_house} sign from your Moon ({sign}), from "
    "{entered_on} to {leaves_on}. Tradition names Saturn's passage through the 12th, 1st and 2nd "
    'signs from the Moon "Sade Sati", and through the 4th or the 8th "Dhaiya"; JyotAI shows it '
    'as a calculated fact, with no verdict, in "Transits now" on your chart page.'
)
VERDICT_LINE: Final = (
    "JyotAI gives no verdict on any planet or transit for you. As of {date}, {planet_in} is moving "
    "through {sign}: your {lagna_house} house from the Lagna and the {moon_house} sign from your "
    'Moon, from {entered_on} to {leaves_on}. "Transits now" on your chart page shows every '
    "planet's transit as calculated facts."
)
POSITION_LINE: Final = (
    "As of {date}, {planet_in} is moving through {sign}: your {lagna_house} house from the "
    "Lagna and the {moon_house} sign from your Moon, from {entered_on} to {leaves_on}. "
    '"Transits now" on your chart page shows every planet\'s transit as calculated facts, '
    "with a reading reviewed by Pandit Shastri where JyotAI shows one."
)
UNAVAILABLE_LINE: Final = (
    'The transit for this date could not be calculated; "Transits now" on your chart page shows '
    "every planet's transit as calculated facts."
)
TRANSIT_LINES: Final[dict[TransitQuestionKind, str]] = {
    TransitQuestionKind.SADE_SATI: SADE_SATI_LINE,
    TransitQuestionKind.VERDICT: VERDICT_LINE,
    TransitQuestionKind.POSITION: POSITION_LINE,
}


def fixed_texts() -> list[tuple[str, str]]:
    """Part F of the owner's sheet: every fixed text of the transits, as written."""
    return [
        ("Section lead", TRANSITS_LEAD),
        ("Note: Saturn and Jupiter first", HIGHLIGHT_NOTE),
        ("Each planet's line", PLANET_LINE),
        ("A retrograde planet", RETROGRADE_LINE),
        ("Saturn's and Jupiter's line from the Moon", MOON_LINE),
        ("Note: no verdict", NO_VERDICT_NOTE),
        ("Note: readings pending", PENDING_READINGS_NOTE),
        ("Note: time zone", TIMEZONE_NOTE),
        ("Note: method", METHOD_NOTE),
        ("Panel label (under 'In plain words')", TRANSITS_PANEL_LABEL),
        ("Walkthrough: the Lagna and the Moon", BASIS_SENTENCE),
        ("Walkthrough: the Lagna and the Moon in one sign", SAME_SIGN_BASIS_SENTENCE),
        ("Walkthrough: a sign's count", SIGN_SENTENCE),
        ("Walkthrough: a sign's count (the Lagna and the Moon in one sign)", SAME_SIGN_SENTENCE),
        ("Walkthrough: the dates", DATES_SENTENCE),
        ("Walkthrough: Rahu and Ketu", NODES_SENTENCE),
        ("Consultation: Sade Sati question", SADE_SATI_LINE),
        ("Consultation: a verdict on a planet or transit", VERDICT_LINE),
        ("Consultation: where a planet is", POSITION_LINE),
        ("Consultation: transit unavailable", UNAVAILABLE_LINE),
    ]


# --- wording helpers ------------------------------------------------------------------------------


def _title(value: str) -> str:
    return value.replace("_", " ").title()


def planet_name(body: CelestialBody) -> str:
    """A planet's name at the start of a sentence: "The Sun", "The Moon", "Saturn"."""
    return (
        f"The {_title(body.value)}"
        if body in (CelestialBody.SUN, CelestialBody.MOON)
        else (_title(body.value))
    )


def _in_text(body: CelestialBody) -> str:
    return (
        f"the {_title(body.value)}"
        if body in (CelestialBody.SUN, CelestialBody.MOON)
        else (_title(body.value))
    )


def _ordinal(number: int) -> str:
    if 10 <= number % 100 <= 20:
        return f"{number}th"
    return f"{number}{ {1: 'st', 2: 'nd', 3: 'rd'}.get(number % 10, 'th') }"


def _and(items: Sequence[str]) -> str:
    if len(items) <= 1:
        return "".join(items)
    return f"{', '.join(items[:-1])} and {items[-1]}"


def _cap(text: str) -> str:
    return text[:1].upper() + text[1:]


def date_label(value: datetime | date, zone: ZoneInfo | None = None) -> str:
    """ "29 Mar 2025" (the app's reply dates); a datetime is shown in ``zone``."""
    if isinstance(value, datetime):
        value = value.astimezone(zone or UTC).date()
    return f"{value.day} {value.strftime('%b %Y')}"


def _facts(planet: GocharaPlanet, zone: ZoneInfo) -> dict[str, str]:
    return {
        "planet": planet_name(planet.body),
        "planet_in": _in_text(planet.body),
        "sign": _title(planet.sign.value),
        "lagna_house": _ordinal(planet.house_from_lagna),
        "moon_house": _ordinal(planet.house_from_moon),
        "entered_from": _title(planet.entered.from_sign.value),
        "entered_on": date_label(planet.entered.instant, zone),
        "leaves_for": _title(planet.leaves.to_sign.value),
        "leaves_on": date_label(planet.leaves.instant, zone),
    }


def _shown(planet: GocharaPlanet, zone: ZoneInfo) -> TransitShown:
    facts = _facts(planet, zone)
    line = PLANET_LINE.format(**facts)
    if planet.retrograde and planet.body not in (CelestialBody.RAHU, CelestialBody.KETU):
        line = f"{line} {RETROGRADE_LINE}"
    return TransitShown(
        body=planet.body.value,
        name=facts["planet"],
        sign=facts["sign"],
        degree_in_sign_dms=format_degree_in_sign(planet.degree_in_sign),
        nakshatra=_title(planet.nakshatra.value),
        pada=planet.pada,
        retrograde=planet.retrograde,
        house_from_lagna=planet.house_from_lagna,
        house_from_moon=planet.house_from_moon,
        entered_on=facts["entered_on"],
        entered_from=facts["entered_from"],
        entered_at_utc=planet.entered.instant.isoformat(),
        leaves_on=facts["leaves_on"],
        leaves_for=facts["leaves_for"],
        leaves_at_utc=planet.leaves.instant.isoformat(),
        line=line,
        moon_line=MOON_LINE.format(**facts) if planet.body in HIGHLIGHTED else None,
    )


# --- the walkthrough ------------------------------------------------------------------------------


def transits_panel(
    snapshot: GocharaSnapshot,
    timezone: str,
    readings: Sequence[TransitReading] = (),
    *,
    pending: bool = True,
) -> TransitsPanel:
    """How each transit house is counted, one paragraph per occupied sign; each sentence once;
    Saturn's and Jupiter's readings, with their label, after the sign each is in."""
    lagna = _title(snapshot.natal_lagna_sign.value)
    moon = _title(snapshot.natal_moon_sign.value)
    same = snapshot.natal_lagna_sign == snapshot.natal_moon_sign
    paragraphs = [
        TransitParagraph(
            topic="basis",
            text=(SAME_SIGN_BASIS_SENTENCE if same else BASIS_SENTENCE).format(
                lagna=lagna, moon=moon
            ),
        )
    ]
    by_sign: dict[str, list[GocharaPlanet]] = {}
    for planet in snapshot.planets:
        by_sign.setdefault(planet.sign.value, []).append(planet)
    for members in by_sign.values():
        first = members[0]
        names = [_in_text(member.body) for member in members]
        sentence = (SAME_SIGN_SENTENCE if same else SIGN_SENTENCE).format(
            lagna=lagna,
            moon=moon,
            sign=_title(first.sign.value),
            lagna_house=_ordinal(first.house_from_lagna),
            moon_house=_ordinal(first.house_from_moon),
            planets=_and(names),
            verb="is" if len(members) == 1 else "are",
        )
        paragraphs.append(
            TransitParagraph(
                topic="sign",
                heading=f"{_title(first.sign.value)}: {_cap(_and(names))}",
                text=_cap(sentence),
            )
        )
        bodies = {member.body.value for member in members}
        paragraphs += [
            TransitParagraph(
                topic="reading",
                text=reading.text,
                label=reading_label(reading.status),
                reviewed_on=reviewed_on(reading.status, reading.reviewer_approval),
            )
            for reading in readings
            if reading.body in bodies
        ]
    paragraphs += [
        TransitParagraph(topic="dates", text=DATES_SENTENCE.format(timezone=timezone)),
        TransitParagraph(topic="nodes", text=NODES_SENTENCE),
    ]
    if pending and not readings:
        paragraphs.append(TransitParagraph(topic="pending", text=PENDING_READINGS_NOTE))
    texts = say_once([paragraph.text for paragraph in paragraphs])
    return TransitsPanel(
        paragraphs=tuple(
            paragraph.model_copy(update={"text": text})
            for paragraph, text in zip(paragraphs, texts, strict=True)
            if text
        )
    )


# --- the builder ----------------------------------------------------------------------------------


class TransitWordingError(RuntimeError):
    """A transit text failed its wording guard (a code defect; never shown)."""


def _guarded(texts: Iterable[str], check: object = transit_wording_violation) -> None:
    assert callable(check)
    for text in texts:
        if (problem := check(text)) is not None:
            _LOGGER.error("transit_wording_violation guard=%s", str(problem).split(":", 1)[0])
            raise TransitWordingError(problem)


def instant_for(on: date | None, timezone: str, now: datetime) -> datetime:
    """The instant shown: ``now``, or 12:00 noon in the birthplace's time zone on ``on``."""
    if on is None:
        return now.astimezone(UTC)
    return datetime.combine(on, time(12, 0), tzinfo=ZoneInfo(timezone)).astimezone(UTC)


def build_transits(
    chart: Chart,
    engine: GocharaEngine,
    *,
    instant: datetime,
    requested_date: date | None = None,
    include_panel: bool = True,
    interpretation: TransitInterpretationCorpus | None = None,
) -> TransitsResponse:
    """Every planet's transit at ``instant`` for ``chart``'s reader."""
    corpus = interpretation or with_gentle(active_transit_interpretation())
    timezone = chart.birth_input.timezone
    zone = ZoneInfo(timezone)
    snapshot = engine.snapshot(chart, instant)
    shown = [_shown(planet, zone) for planet in snapshot.planets]
    highlighted = tuple(item for item in shown if item.body in {b.value for b in HIGHLIGHTED})
    others = tuple(item for item in shown if item.body not in {b.value for b in HIGHLIGHTED})
    label = date_label(snapshot.instant, zone)
    lead = TRANSITS_LEAD.format(date=label)
    available = corpus.shown()
    allowed = [
        reading
        for item in highlighted
        if (reading := available.get((item.body, item.house_from_moon))) is not None
    ]
    _guarded([reading.text for reading in allowed], transit_reading_violation)
    notes = (
        HIGHLIGHT_NOTE,
        NO_VERDICT_NOTE,
        *(() if available else (PENDING_READINGS_NOTE,)),
        TIMEZONE_NOTE.format(timezone=timezone),
        METHOD_NOTE,
    )
    panel = (
        transits_panel(snapshot, timezone, allowed, pending=not available)
        if include_panel
        else None
    )
    _guarded(
        [
            lead,
            *notes,
            *(item.line for item in shown),
            *(item.moon_line for item in shown if item.moon_line),
            *(
                paragraph.text
                for paragraph in (panel.paragraphs if panel else ())
                if paragraph.topic != "reading"
            ),
            *(paragraph.heading or "" for paragraph in (panel.paragraphs if panel else ())),
        ]
    )
    readings = tuple(
        ShownTransitReading(
            reading_id=reading.reading_id,
            body=reading.body,
            house_from_moon=reading.house_from_moon,
            text=text,
            label=reading_label(reading.status),
            reviewed_on=reviewed_on(reading.status, reading.reviewer_approval),
            wording_release=wording_release(reading.reading_id),
            source_ids=reading.source_ids,
        )
        for reading, text in zip(allowed, say_once([r.text for r in allowed]), strict=True)
    )
    return TransitsResponse(
        instant_utc=snapshot.instant.isoformat(),
        date_label=label,
        requested_date=requested_date.isoformat() if requested_date else None,
        timezone=timezone,
        natal_lagna_sign=_title(snapshot.natal_lagna_sign.value),
        natal_moon_sign=_title(snapshot.natal_moon_sign.value),
        lead=lead,
        highlighted=highlighted,
        planets=others,
        notes=notes,
        plain_words=panel,
        interpretation_release=corpus.release_id,
        readings=readings,
    )


def transit_line(
    chart: Chart, engine: GocharaEngine, question: TransitQuestion, as_of: datetime
) -> str:
    """The consultation's one line for a transit question, at ``as_of``."""
    zone = ZoneInfo(chart.birth_input.timezone)
    try:
        snapshot = engine.snapshot(chart, as_of)
    except (ValueError, RuntimeError):
        return UNAVAILABLE_LINE
    planet = snapshot.by_body()[question.body]
    line = TRANSIT_LINES[question.kind].format(date=date_label(as_of, zone), **_facts(planet, zone))
    _guarded([line])
    return line
