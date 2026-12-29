"""NEXT-V150: the content of "Download my horoscope (PDF)".

Everything in it is what the app already shows for the chart, gathered in one document: the birth
details as entered, the D1 with its planet table, the D9, D10, D2, D4, D7 and D24, the full Dasha
timeline, the yogas, the transits of the chosen instant, and every approved reading that applies,
with its label ("What the texts say for your chart", asked once for each area).  Nothing is
calculated here and no language model is involved.

The English document is built first; the Hindi one is its localized copy.  Every string of
JyotAI's own is then checked by the wording guards: a reading that fails one is left out (and
logged by its id), any other failure stops the PDF, and a Hindi failure gives the English one.
"""

import logging
from collections.abc import Callable, Iterable, Sequence
from datetime import datetime
from typing import Final, Literal
from zoneinfo import ZoneInfo

from pydantic import ValidationError

from astrologer.application.answer import AskJyotAIResult
from astrologer.application.dasha_timeline import (
    DashaTimelineResponse,
    TimelineAntardasha,
    TimelineMahadasha,
)
from astrologer.application.in_short import (
    BIRTH_IN_SHORT,
    NOTES_IN_SHORT,
    chart_in_short,
    collection_in_short,
    dasha_in_short,
    fixed_in_short,
    house_lords_in_short,
    transits_in_short,
    vargas_in_short,
    yogas_in_short,
)
from astrologer.application.texts_say import (
    AREA_NAMES,
    AREA_NONE,
    AREA_TITLE,
    CHART_TITLE,
    LEAD,
    said_once,
)
from astrologer.application.transits import date_label
from astrologer.astrology.chart import Chart
from astrologer.astrology.combustion import CombustionBundle
from astrologer.astrology.vargas import DivisionalChart
from astrologer.birth.models import BirthInput
from astrologer.common.brand import as_approved, shown_payload
from astrologer.composition.children_guard import child_wording_violation
from astrologer.composition.fear_guard import fear_sweep_violation
from astrologer.composition.hindi_guard import hindi_guard_violations
from astrologer.composition.horoscope_models import (
    BirthBlock,
    Block,
    ChartDrawing,
    ChartHouse,
    ChartsBlock,
    Consultation,
    Cover,
    DashaBlock,
    HoroscopeDocument,
    PeriodCard,
    PeriodRow,
    ReadingBlock,
    Section,
    SubheadingBlock,
    TableBlock,
    TextBlock,
    YogaBlock,
)
from astrologer.composition.house_lord_models import HouseLordsResponse
from astrologer.composition.texts_say_models import TextsSayItem
from astrologer.composition.transit_models import TransitsResponse
from astrologer.composition.varga_models import VargasResponse
from astrologer.composition.yoga_models import YogasResponse
from astrologer.knowledge.fear_sweep import HOLDS
from astrologer.knowledge.gentle_wordings import shown_wordings
from astrologer.knowledge.hindi_expert_texts import approved_hindi, approved_sentences
from astrologer.localization.localize import hindi_date, localize_payload
from astrologer.localization.terms import NAKSHATRAS, PLANETS, SIGNS
from astrologer.localization.texts_pdf import ABBREVIATIONS, ADVICE_LINE, DISCLAIMER_LINES, WORDS

_LOGGER = logging.getLogger(__name__)

HoroscopeLanguage = Literal["en", "hi"]
TITLE: Final = "Your horoscope"
TAGLINE: Final = "Your chart, calculated exactly and explained simply"
MADE_BY: Final = "Calculated by JyotAI; no AI is used"
UNREADABLE_NAME: Final = "This name uses letters this PDF cannot show."
# The areas asked about, each with the question whose answer's section is used (Health has none).
QUESTIONS: Final[tuple[tuple[str, str], ...]] = (
    ("career", "What does my chart say about career?"),
    ("career", "When is a career-related period indicated?"),
    *(
        (area, f"What does my chart say about {area}?")
        for area in (
            "wealth",
            "marriage",
            "children",
            "education",
            "property",
            "business",
            "friends",
            "travel",
            "spirituality",
        )
    ),
)
AREA_IN_HOUSE_LORDS: Final = (
    'The readings about {area} that come from a house lord\'s place are under "Your house lords".'
)
_NOTES: Final = (
    "Astrology is an interpretive tradition, not a science. JyotAI's chart positions are "
    "calculated; what they mean is interpretation, and no answer is a prediction or a certainty.",
    *DISCLAIMER_LINES,
    "This PDF was made for you on request and sent only to your browser; JyotAI keeps no copy.",
)
_EXEMPT: Final = frozenset({ADVICE_LINE, DISCLAIMER_LINES[ADVICE_LINE]})
_BODIES: Final = ("sun", "moon", "mars", "mercury", "jupiter", "venus", "saturn", "rahu", "ketu")


class HoroscopeWordingError(RuntimeError):
    """A string of the document failed a wording guard."""


class _Words:
    """The short words of tables and charts, in the document's language."""

    def __init__(self, language: HoroscopeLanguage) -> None:
        self.hindi = language == "hi"

    def __call__(self, word: str) -> str:
        if not self.hindi:
            return word
        for table in (WORDS, PLANETS, SIGNS, NAKSHATRAS):
            if word in table:
                return table[word]
        return word

    def abbreviation(self, body: str) -> str:
        return ABBREVIATIONS[body][1 if self.hindi else 0]


def _title(value: str) -> str:
    return value.replace("_", " ").title()


def _drawing(title: str, chart: Chart | DivisionalChart, word: _Words) -> ChartDrawing:
    signs = list(SIGNS)
    return ChartDrawing(
        title=title,
        lagna=word("Lagna"),
        houses=tuple(
            ChartHouse(
                number=house.number,
                sign_number=signs.index(_title(house.sign.value)) + 1,
                sign=word(_title(house.sign.value)),
                planets=tuple(
                    word.abbreviation(planet.body.value)
                    + (f" {word('(R)')}" if _retrograde(planet) else "")
                    for planet in chart.planets
                    if planet.house_number == house.number
                ),
            )
            for house in chart.houses
        ),
    )


def _retrograde(planet: object) -> bool:
    """The D1 fact (``retrograde_input``) or the one a divisional chart inherits from it.  Rahu
    and Ketu are left unmarked where the app leaves them so (no motion fact)."""
    value = getattr(planet, "retrograde_input", None)
    return bool(getattr(planet, "inherited_retrograde", None) if value is None else value)


def _birth_section(
    birth: BirthInput, as_of: str, word: _Words, can_show: Callable[[str], bool]
) -> Section:
    rows = [
        ("Date of birth", birth.birth_date.strftime("%d-%m-%Y")),
        ("Time of birth", birth.birth_time.strftime("%H:%M:%S")),
        ("Place of birth", birth.place_name or "–"),
        ("Latitude, longitude", f"{birth.latitude:.4f}, {birth.longitude:.4f}"),
        ("Time zone", birth.timezone),
        ("Periods and transits as of", (hindi_date(as_of) or as_of) if word.hindi else as_of),
    ]
    if birth.display_name:
        rows.insert(0, (word("Name"), birth.display_name))
    unreadable = [index for index, (_, value) in enumerate(rows) if not can_show(value)]
    rows = [
        (name, "–" if index in unreadable else value) for index, (name, value) in enumerate(rows)
    ]
    return Section(
        heading="Birth details",
        in_short=fixed_in_short("birth", BIRTH_IN_SHORT),
        blocks=(
            BirthBlock(
                names=tuple(name for name, _ in rows),
                values_as_entered=tuple(value for _, value in rows),
            ),
            *([TextBlock(text=UNREADABLE_NAME, small=True)] if unreadable else []),
            TextBlock(
                text="Method: Vedic (Jyotish), sidereal zodiac, Lahiri ayanamsa, whole-sign "
                "houses, Vimshottari Dasha. Positions are from the Swiss Ephemeris.",
                small=True,
            ),
        ),
    )


def _cover(birth: BirthInput, as_of: str, word: _Words, can_show: Callable[[str], bool]) -> Cover:
    """NEXT-V180: the first page: the name, the birth details and the date."""
    name = birth.display_name
    place = birth.place_name
    return Cover(
        tagline=TAGLINE,
        name_as_entered=name if name and can_show(name) else None,
        names=("Date of birth", "Time of birth", "Place of birth", "Periods and transits as of"),
        values_as_entered=(
            birth.birth_date.strftime("%d-%m-%Y"),
            birth.birth_time.strftime("%H:%M:%S"),
            place if place and can_show(place) else "–",
            (hindi_date(as_of) or as_of) if word.hindi else as_of,
        ),
    )


def _named(offer: Consultation | None, word: _Words) -> Consultation | None:
    if offer is None:
        return None
    links = tuple(link.model_copy(update={"name": word(link.name)}) for link in offer.links)
    return offer.model_copy(update={"links": links})


def _d1_section(chart: Chart, combustion: CombustionBundle, word: _Words) -> Section:
    facts = combustion.by_body()
    lagna = chart.ascendant
    rows = [
        (
            word("Lagna"),
            word(_title(lagna.sign.value)),
            lagna.degree_in_sign_dms,
            "1",
            f"{word(_title(lagna.nakshatra.nakshatra.value))} ({lagna.nakshatra.pada})",
            "–",
        )
    ]
    for planet in chart.planets:
        fact = facts.get(planet.body)
        marks = [word("Retrograde")] if _retrograde(planet) else []
        marks += [word("Combust")] if fact is not None and fact.combust else []
        rows.append(
            (
                word(_title(planet.body.value)),
                word(_title(planet.sign.value)),
                planet.degree_in_sign_dms,
                str(planet.house_number),
                f"{word(_title(planet.nakshatra.nakshatra.value))} ({planet.nakshatra.pada})",
                ", ".join(marks) or "–",
            )
        )
    return Section(
        heading="Your birth chart (D1)",
        new_page=True,
        in_short=chart_in_short(chart),
        blocks=(
            ChartsBlock(charts=(_drawing("", chart, word),)),
            TextBlock(
                text="In the charts, a number is the sign's number (Aries is 1) and (R) marks a "
                "retrograde planet.",
                small=True,
            ),
            TableBlock(
                columns=(
                    word("Planet"),
                    word("Sign"),
                    word("Degree"),
                    word("House"),
                    word("Nakshatra (pada)"),
                    "Retrograde, combust",
                ),
                widths=(1.1, 1.2, 1, 0.7, 1.8, 1.5),
                rows=tuple(rows),
            ),
            TextBlock(
                text="Combust means within the classical distance of the Sun; both are calculated "
                "facts.",
                small=True,
            ),
        ),
    )


def _varga_section(
    d1: Chart, d9: DivisionalChart, d10: DivisionalChart, vargas: VargasResponse, word: _Words
) -> Section:
    signs = list(SIGNS)
    drawings = [
        _drawing(word("D9 (Navamsa)"), d9, word),
        _drawing(word("D10 (Dasamsa)"), d10, word),
    ]
    columns: list[tuple[str, dict[str, str]]] = [
        ("D1", _signs_of(d1)),
        ("D9", _signs_of(d9)),
        ("D10", _signs_of(d10)),
    ]
    retrograde = {planet.body.value for planet in d1.planets if _retrograde(planet)}
    for shown in vargas.charts:
        drawings.append(
            ChartDrawing(
                title=word(shown.name),
                lagna=word("Lagna"),
                houses=tuple(
                    ChartHouse(
                        number=house.number,
                        sign_number=signs.index(_title(house.sign.value)) + 1,
                        sign=word(_title(house.sign.value)),
                        planets=tuple(
                            word.abbreviation(point.body)
                            + (f" {word('(R)')}" if point.body in retrograde else "")
                            for point in shown.planets
                            if point.house_number == house.number
                        ),
                    )
                    for house in shown.houses
                ),
            )
        )
        points = {point.body: _title(point.sign.value) for point in shown.planets}
        columns.append(
            (shown.chart_type.upper(), {"lagna": _title(shown.lagna.sign.value), **points})
        )
    return Section(
        heading="Divisional charts",
        new_page=True,
        in_short=vargas_in_short({name: places["lagna"] for name, places in columns[1:]}, ()),
        blocks=(
            ChartsBlock(charts=tuple(drawings)),
            SubheadingBlock(text="The sign each point falls in"),
            TableBlock(
                columns=(word("Planet"), *(name for name, _ in columns)),
                widths=(1.1, *(1 for _ in columns)),
                rows=tuple(
                    (word(_title(body)), *(word(places.get(body, "–")) for _, places in columns))
                    for body in ("lagna", *_BODIES)
                    if body in columns[0][1]
                ),
            ),
            TextBlock(text=" ".join((vargas.notes[0], vargas.notes[3])), small=True),
        ),
    )


def _signs_of(chart: Chart | DivisionalChart) -> dict[str, str]:
    places = {planet.body.value: _title(planet.sign.value) for planet in chart.planets}
    return {"lagna": _title(chart.ascendant.sign.value), **places}


def _dasha_section(timeline: DashaTimelineResponse, word: _Words) -> Section:
    zone = ZoneInfo(timeline.timezone)
    birth = timeline.birth_instant

    def start(period: TimelineMahadasha | TimelineAntardasha) -> str:
        return date_label(birth if period.running_at_birth else period.start, zone)

    def row(period: TimelineAntardasha) -> PeriodRow:
        before = period.before_birth
        return PeriodRow(
            lord=word(_title(period.lord.value)),
            start=word("Before birth") if before else start(period),
            end="" if before else date_label(period.end, zone),
            current=period.status == "current",
        )

    first = timeline.mahadashas[0]
    return Section(
        heading="Your full Dasha timeline",
        new_page=True,
        in_short=dasha_in_short(timeline),
        blocks=(
            TextBlock(
                text="The nine Mahadashas of the Vimshottari sequence, from the one running at "
                "your birth, each with its nine Antardashas. Each period ends on the day the next "
                "one begins; a Dasha alone does not predict an outcome.",
                small=True,
            ),
            TextBlock(
                text="The first Mahadasha was already running at your birth: it began on "
                f"{date_label(first.start, zone)} and is shown from your birth.",
                small=True,
            ),
            DashaBlock(
                cards=tuple(
                    PeriodCard(
                        title=f"{_title(period.lord.value)} Mahadasha",
                        start=start(period),
                        end=date_label(period.end, zone),
                        status=word(period.status.title()),
                        current=period.status == "current",
                        completed=period.status == "completed",
                        rows=tuple(row(minor) for minor in period.antardashas),
                    )
                    for period in timeline.mahadashas
                )
            ),
        ),
    )


def _yoga_section(yogas: YogasResponse) -> Section:
    return Section(
        heading="Yogas in your chart",
        new_page=True,
        in_short=yogas_in_short([yoga.name for yoga in yogas.yogas], ()),
        blocks=(
            *(
                YogaBlock(
                    name=yoga.name,
                    met=yoga.met,
                    condition_name="The condition:",
                    condition=yoga.condition,
                )
                for yoga in yogas.yogas
            ),
            *(TextBlock(text=note, small=True) for note in yogas.notes),
        ),
    )


def _transit_section(transits: TransitsResponse, word: _Words) -> Section:
    def name(body: str) -> str:
        return word(_title(body))

    return Section(
        heading="Current transits",
        new_page=True,
        in_short=transits_in_short(
            transits.date_label,
            {item.body: (item.sign, item.house_from_moon) for item in transits.highlighted},
            (),
        ),
        blocks=(
            TextBlock(text=transits.lead, small=True),
            TableBlock(
                columns=(
                    word("Planet"),
                    word("Sign"),
                    word("Degree"),
                    "House from Lagna",
                    "Sign from Moon",
                    "Entered the sign",
                    "Leaves the sign",
                ),
                widths=(1, 1.1, 0.8, 0.9, 0.9, 1.2, 1.2),
                rows=tuple(
                    (
                        name(planet.body) + (f" {word('(R)')}" if planet.retrograde else ""),
                        word(planet.sign),
                        planet.degree_in_sign_dms,
                        str(planet.house_from_lagna),
                        str(planet.house_from_moon),
                        planet.entered_on,
                        planet.leaves_on,
                    )
                    for planet in (*transits.highlighted, *transits.planets)
                ),
            ),
            TextBlock(text=transits.notes[1], small=True),
        ),
    )


def _held_ids() -> frozenset[str]:
    return frozenset(HOLDS) - frozenset(shown_wordings())


def _house_lord_items(house_lords: HouseLordsResponse) -> list[TextsSayItem]:
    """The house lords' readings, the first of each lord under its placement."""
    held = _held_ids()
    return [
        reading if index else reading.model_copy(update={"heading": lord.heading})
        for lord in house_lords.lords
        for index, reading in enumerate(_clean(lord.readings, held))
    ]


def _house_lords_section(house_lords: HouseLordsResponse, word: _Words) -> Section:
    """NEXT-V160: the twelve lords, where each one is, and every reading of their placements."""
    items = _house_lord_items(house_lords)
    shown = {item.reading_id for item in items}
    lords = house_lords.lords
    return Section(
        heading="Your house lords",
        new_page=True,
        in_short=house_lords_in_short(
            [[item for item in lord.readings if item.reading_id in shown] for lord in lords]
        ),
        blocks=(
            TextBlock(text=house_lords.lead, small=True),
            TableBlock(
                columns=(word("House"), "Its lord", "The lord is in house", "Approved reading"),
                widths=(1, 1.2, 1.4, 1.4),
                rows=tuple(
                    (
                        str(lord.house),
                        word(_title(lord.planet)),
                        str(lord.placement_house),
                        word("Below")
                        if any(item.reading_id in shown for item in lord.readings)
                        else "–",
                    )
                    for lord in house_lords.lords
                ),
            ),
            TextBlock(text=house_lords.note, small=True),
            *(_reading_block(item) for item in items),
        ),
    )


def _reading_block(item: TextsSayItem) -> ReadingBlock:
    return ReadingBlock(
        reading_id=item.reading_id,
        heading=item.heading,
        text=item.text,
        label=item.label,
        reviewed_on=item.reviewed_on,
        periods=item.periods,
    )


def _readings_section(
    answers: Sequence[tuple[str, AskJyotAIResult]], house_lords: HouseLordsResponse
) -> Section:
    """Every approved reading that applies, by area, each reading and each sentence once; the ones
    "Your house lords" already gives are named there, not repeated."""
    held = _held_ids()
    before = _house_lord_items(house_lords)
    told = {item.reading_id for item in before}
    areas: dict[str, list[TextsSayItem]] = {}
    whole: list[TextsSayItem] = []
    for area, result in answers:
        found = areas.setdefault(area, [])
        for answer in result.answers:
            for group in answer.texts_say.groups if answer.texts_say is not None else ():
                target = found if group.scope == "area" else whole
                target.extend(_clean(group.items, held))
    moved = {area for area, items in areas.items() if any(i.reading_id in told for i in items)}
    _, *groups = said_once([before, *areas.values(), whole])
    blocks: list[Block] = [TextBlock(text=LEAD, small=True)]
    for (area, _), items in zip([*areas.items(), ("", whole)], groups, strict=True):
        name = AREA_NAMES.get(area, area)
        blocks.append(SubheadingBlock(text=AREA_TITLE.format(area=name) if area else CHART_TITLE))
        blocks.extend(_reading_block(item) for item in items)
        if area in moved:
            blocks.append(TextBlock(text=AREA_IN_HOUSE_LORDS.format(area=name), small=True))
        elif not items and area:
            blocks.append(TextBlock(text=AREA_NONE.format(area=name)))
    return Section(
        heading="What the texts say for your chart",
        new_page=True,
        in_short=collection_in_short(areas, [item for items in groups for item in items]),
        blocks=tuple(blocks),
    )


def _clean(items: Iterable[TextsSayItem], held: frozenset[str]) -> list[TextsSayItem]:
    kept = []
    for item in items:
        texts = (item.text, item.label, *(item.periods), item.heading or "")
        if item.reading_id in held or any(english_violation(text) for text in texts):
            _LOGGER.error("horoscope_reading_dropped reading=%s", item.reading_id)
            continue
        kept.append(item)
    return kept


def english_violation(text: str) -> str | None:
    """The first English guard ``text`` fails (the disclaimer's line on advice excepted)."""
    if as_approved(text) in _EXEMPT:
        return None
    return fear_sweep_violation(text) or child_wording_violation(text)


def hindi_violations(text: str) -> list[str]:
    """The Hindi guard words in ``text``, as the localization layer checks them: an approved
    Hindi reading may use only the words its listed exceptions allow."""
    text = as_approved(text)  # The approved records keep the app's former name.
    if text in _EXEMPT:
        return []
    known = [*approved_hindi().values(), *approved_sentences().values()]
    shown = [record for record in known if record.hindi in text]
    found = [
        violation
        for record in shown
        for violation in hindi_guard_violations(record.hindi)
        if violation not in record.allowed
    ]
    return [*found, *hindi_guard_violations(text, [record.hindi for record in shown])]


def _english(
    *,
    word: _Words,
    chart: Chart,
    d9: DivisionalChart,
    d10: DivisionalChart,
    combustion: CombustionBundle,
    vargas: VargasResponse,
    timeline: DashaTimelineResponse,
    yogas: YogasResponse,
    transits: TransitsResponse,
    answers: Sequence[tuple[str, AskJyotAIResult]],
    house_lords: HouseLordsResponse,
    as_of: datetime,
    can_show: Callable[[str], bool],
    consultation: Consultation | None,
) -> HoroscopeDocument:
    birth = chart.birth_input
    date = date_label(as_of, ZoneInfo(birth.timezone))
    return HoroscopeDocument(
        language="en",
        title=TITLE,
        made_by=MADE_BY,
        cover=_cover(birth, date, word, can_show),
        contents=word("Contents"),
        consultation=_named(consultation, word),
        sections=(
            _birth_section(birth, date, word, can_show),
            _d1_section(chart, combustion, word),
            _varga_section(chart, d9, d10, vargas, word),
            _dasha_section(timeline, word),
            _yoga_section(yogas),
            _transit_section(transits, word),
            _house_lords_section(house_lords, word),
            _readings_section(answers, house_lords),
            Section(
                heading="Please note",
                in_short=fixed_in_short("notes", NOTES_IN_SHORT),
                blocks=tuple(TextBlock(text=note) for note in _NOTES),
            ),
        ),
    )


def build_horoscope(
    language: HoroscopeLanguage,
    *,
    chart: Chart,
    d9: DivisionalChart,
    d10: DivisionalChart,
    combustion: CombustionBundle,
    vargas: VargasResponse,
    timeline: DashaTimelineResponse,
    yogas: YogasResponse,
    transits: TransitsResponse,
    answers: Sequence[tuple[str, AskJyotAIResult]],
    house_lords: HouseLordsResponse,
    as_of: datetime,
    can_show: Callable[[str], bool] = lambda text: True,
    consultation: Consultation | None = None,
) -> HoroscopeDocument:
    """The guarded document in ``language`` (English when a Hindi string fails its guard)."""

    def english(word_language: HoroscopeLanguage) -> HoroscopeDocument:
        return _english(
            word=_Words(word_language),
            chart=chart,
            d9=d9,
            d10=d10,
            combustion=combustion,
            vargas=vargas,
            timeline=timeline,
            yogas=yogas,
            transits=transits,
            answers=answers,
            house_lords=house_lords,
            as_of=as_of,
            can_show=can_show,
            consultation=consultation,
        )

    if language == "hi":
        hindi = _hindi(_checked(english("hi")))
        if hindi is not None:
            return _with_name(hindi)
    return _with_name(_checked(english("en")))


def _with_name(document: HoroscopeDocument) -> HoroscopeDocument:
    """NEXT-V180: ``document`` with the app's name as readers see it (``common.brand``)."""
    payload = shown_payload(document.model_dump(mode="json"), hindi=document.language == "hi")
    return HoroscopeDocument.model_validate(payload)


def _checked(document: HoroscopeDocument) -> HoroscopeDocument:
    """``document`` once every string of it has passed the English guards."""
    for text in document.strings():
        if (problem := english_violation(text)) is not None:
            _LOGGER.error("horoscope_guard_stopped reason=%s", problem.split(":", 1)[0])
            raise HoroscopeWordingError("a horoscope text failed a wording guard")
    return document


def _hindi(document: HoroscopeDocument) -> HoroscopeDocument | None:
    """The Hindi copy of a checked English document; None if a string has none or fails a guard."""
    payload, localization = localize_payload(document.model_dump(mode="json"))
    problems = len(localization.untranslated) + len(localization.english_pending_review)
    if localization.fallback is not None or problems:
        _LOGGER.error("horoscope_hindi_fallback untranslated=%d", problems)
        return None
    try:
        hindi = HoroscopeDocument.model_validate({**payload, "language": "hi"})
    except ValidationError:
        _LOGGER.error("horoscope_hindi_fallback reason=invalid")
        return None
    if any(hindi_violations(text) for text in hindi.strings()):
        _LOGGER.error("horoscope_hindi_fallback reason=guard")
        return None
    return hindi
