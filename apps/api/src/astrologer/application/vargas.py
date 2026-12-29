"""NEXT-VARGAS-01: the divisional charts D2, D4, D7 and D24 as calculated facts.

What is shown (owner's brief, 2026-12-20):

* **Beside an answer**, as the answer's own section ``varga_factors``: the D2 (Hora) in a Wealth
  answer, the D4 (Chaturthamsha) in a Property answer, the D7 (Saptamsha) in a Children answer and
  the D24 (Chaturvimshamsha) in an Education answer: the divisional chart's Lagna, the divisional
  sign of the area's lords and kārakas (those the area's D1 answer already names), and, where a
  point is in the same sign in the D1 and the divisional chart, that it is vargottama there; then a
  framing line (no reviewed interpretation exists, so no meaning is read into them).  The
  "In plain words" walkthrough of how each of those signs is worked out (panel template
  ``vargas-panel-v1``, fixed texts filled with calculated values, no language model) travels with
  the answer (:class:`~astrologer.composition.varga_models.VargaInAnswer`) behind the panel's
  switch.
* **On the chart page** (``POST /api/v1/vargas``): each of the four charts with its method, its
  verse, the Lagna's and every planet's sign, part and house, and the walkthrough for every point.

Every value comes from ``astrology.vargas`` (``vargas-v2``, the edition's method; see its
docstring).  No verdict, outcome, ranking or reading is shown: the readings
(``knowledge.varga_interpretation``) are DRAFT until Pandit Shastri approves them.  The D7 never
names a sign odd or even about its result, never a sex, a count of children or whether children
are to come: every children hard guard applies (``composition.varga_guard``).  Every text is
guarded at runtime: a failing fixed text is a code defect, never shown.

The texts are engineering's, in use and DRAFT for the owner (Part G of
``docs/review/plain-words-review.md``).
"""

import logging
from collections.abc import Callable, Iterable, Mapping, Sequence
from decimal import ROUND_HALF_EVEN, Decimal
from typing import Final

from astrologer.application.in_short import vargas_in_short
from astrologer.astrology.chart import Chart, ZodiacSign
from astrologer.astrology.ephemeris import CelestialBody
from astrologer.astrology.vargas import (
    VARGAS_VERSION,
    DivisionalChartType,
    VargaEngine,
    VargaPart,
    varga_part,
)
from astrologer.composition.models import SynthesisSentence
from astrologer.composition.no_repeat import say_once
from astrologer.composition.varga_guard import varga_reading_violation, varga_wording_violation
from astrologer.composition.varga_models import (
    ShownVargaReading,
    VargaChartShown,
    VargaDomain,
    VargaHouse,
    VargaInAnswer,
    VargaKey,
    VargaPanel,
    VargaParagraph,
    VargaPoint,
    VargasResponse,
)
from astrologer.knowledge.owner_approval import reading_label, reviewed_on
from astrologer.knowledge.varga_interpretation import (
    METHOD_SOURCE_IDS,
    VARGA_SOURCES,
    VargaInterpretationCorpus,
    active_varga_interpretation,
)

_LOGGER = logging.getLogger(__name__)

VARGA_CHARTS: Final = (
    DivisionalChartType.D2,
    DivisionalChartType.D4,
    DivisionalChartType.D7,
    DivisionalChartType.D24,
)
SHORT: Final[dict[DivisionalChartType, str]] = {
    DivisionalChartType.D2: "D2",
    DivisionalChartType.D4: "D4",
    DivisionalChartType.D7: "D7",
    DivisionalChartType.D24: "D24",
}
NAMES: Final[dict[DivisionalChartType, str]] = {
    DivisionalChartType.D2: "D2 (Hora)",
    DivisionalChartType.D4: "D4 (Chaturthamsha)",
    DivisionalChartType.D7: "D7 (Saptamsha)",
    DivisionalChartType.D24: "D24 (Chaturvimshamsha)",
}
DOMAIN_VARGAS: Final[dict[str, DivisionalChartType]] = {
    "wealth": DivisionalChartType.D2,
    "property": DivisionalChartType.D4,
    "children": DivisionalChartType.D7,
    "education": DivisionalChartType.D24,
}
"""The owner's display choice (brief of 2026-12-20): which divisional chart beside which area."""
_AREAS: Final[dict[str, str]] = {
    "wealth": "wealth",
    "property": "property",
    "children": "children",
    "education": "education",
}

# --- fixed texts (Part G of the owner's sheet) --------------------------------------------------

ODD_SIGNS: Final = "Aries, Gemini, Leo, Libra, Sagittarius and Aquarius"
EVEN_SIGNS: Final = "Taurus, Cancer, Virgo, Scorpio, Capricorn and Pisces"
METHODS: Final[dict[DivisionalChartType, str]] = {
    DivisionalChartType.D2: (
        "The D2 (Hora) halves each sign: 0° to 15° and 15° to 30°. In an odd sign "
        f"({ODD_SIGNS}) the first half is the Sun's hora and the second half the Moon's; in an "
        f"even sign ({EVEN_SIGNS}) the first half is the Moon's hora and the second half the "
        "Sun's. The D2 chart draws the Sun's hora as Leo and the Moon's hora as Cancer, the signs "
        "the Sun and the Moon rule."
    ),
    DivisionalChartType.D4: (
        "The D4 (Chaturthamsha) divides each sign into four parts of 7°30′. The 1st part is the "
        "sign itself, the 2nd part is the 4th sign from it, the 3rd part is the 7th sign from it "
        "and the 4th part is the 10th sign from it."
    ),
    DivisionalChartType.D7: (
        "The D7 (Saptamsha) divides each sign into seven equal parts of 4°17′08″ (30° divided "
        f"by 7). In an odd sign ({ODD_SIGNS}) the parts are counted from the sign itself; in an "
        f"even sign ({EVEN_SIGNS}) they are counted from the 7th sign from it. The sign the count "
        "starts from is the 1st."
    ),
    DivisionalChartType.D24: (
        "The D24 (Chaturvimshamsha) divides each sign into 24 parts of 1°15′. In an odd sign "
        f"({ODD_SIGNS}) the parts are counted from Leo; in an even sign ({EVEN_SIGNS}) they are "
        "counted from Cancer. The sign the count starts from is the 1st, and the count goes "
        "forward through the signs, round the zodiac twice."
    ),
}
VARGOTTAMA_METHOD: Final = (
    "Vargottama in the {short} means here that the Lagna or a planet is in the same sign in the "
    "D1 and the {short}."
)
FRAMING: Final = (
    "These are calculated {name} positions; the reviewed reading of the {short} chart says "
    "only what the chart is considered for, so JyotAI reads no meaning for {area} into them."
)
PENDING: Final = (
    "What the {short} is read to mean awaits Pandit Shastri's review, so JyotAI shows no reading "
    "of it."
)
VARGAS_LEAD: Final = (
    "Four divisional charts besides the D9 and D10, each calculated from your D1: the D2 (Hora), "
    "the D4 (Chaturthamsha), the D7 (Saptamsha) and the D24 (Chaturvimshamsha). Each shows the "
    "sign your Lagna and each planet fall in, and the verse it is calculated by."
)
NO_VERDICT_NOTE: Final = (
    "These are calculated positions: JyotAI gives no verdict on a divisional chart and reads no "
    "meaning into it."
)
PENDING_READINGS_NOTE: Final = (
    "What each divisional chart is read to mean awaits Pandit Shastri's review, so no reading is "
    "shown."
)
D7_NOTE: Final = (
    "The D7 is shown as positions only: JyotAI does not read from it a child's sex, a count of "
    "children or whether children are to come."
)
DISPLAY_NOTE: Final = (
    "Beside an answer, the D2 goes with Wealth, the D4 with Property, the D7 with Children and "
    "the D24 with Education."
)
HOUSE_NOTE: Final = (
    "A divisional chart's houses are counted from its own Lagna, one whole sign per house."
)


def fixed_texts() -> list[tuple[str, str]]:
    """Every fixed text of the divisional charts, titled (Part G of the owner's sheet)."""
    return [
        ("Chart page: lead", VARGAS_LEAD),
        ("Chart page: no verdict", NO_VERDICT_NOTE),
        ("Chart page: readings pending", PENDING_READINGS_NOTE),
        ("Chart page: the D7", D7_NOTE),
        ("Chart page: which chart beside which answer", DISPLAY_NOTE),
        ("Chart page: houses", HOUSE_NOTE),
        *((f"Method: {NAMES[kind]}", METHODS[kind]) for kind in VARGA_CHARTS),
        ("Answer and walkthrough: vargottama", VARGOTTAMA_METHOD),
        ("Answer: framing line", FRAMING),
        ("Walkthrough: readings pending", PENDING),
    ]


# --- formatting ----------------------------------------------------------------------------------

_SIGN: Final = Decimal("30")


def _title(value: str) -> str:
    return value.replace("_", " ").title()


def _p(name: str) -> str:
    """A planet's name in running text: "the Sun", "the Moon", "Mars"."""
    return f"the {_title(name)}" if name in ("sun", "moon") else _title(name)


def _cap(text: str) -> str:
    return text[:1].upper() + text[1:]


def _ordinal(number: int) -> str:
    if 10 <= number % 100 <= 20:
        return f"{number}th"
    return f"{number}{ {1: 'st', 2: 'nd', 3: 'rd'}.get(number % 10, 'th') }"


def degrees(value: Decimal, *, seconds: bool = False) -> str:
    """A degree within a sign as DD°MM′ (or DD°MM′SS″), truncated, never rounded up; 30 is
    written 30°00′ (a part's end).  The value is first normalised to 1e-9 of the last unit shown,
    so a boundary Decimal cannot hold exactly (30/7) is shown as the boundary."""
    unit = 3600 if seconds else 60
    if value >= _SIGN:
        total = 30 * unit
    else:
        total = int((value * unit).quantize(Decimal("1e-9"), rounding=ROUND_HALF_EVEN))
    if seconds:
        return f"{total // 3600:02d}°{total // 60 % 60:02d}′{total % 60:02d}″"
    return f"{total // 60:02d}°{total % 60:02d}′"


def _odd(part: VargaPart) -> str:
    return "an odd sign" if part.odd_sign else "an even sign"


def _range(part: VargaPart, seconds: bool) -> str:
    return (
        f"{degrees(part.part_start, seconds=seconds)} to {degrees(part.part_end, seconds=seconds)}"
    )


def _counting(part: VargaPart) -> str:
    """'from the sign itself, Aries' / 'from the 7th sign from Taurus, Scorpio' / 'from Leo'."""
    assert part.count_from is not None
    start = _title(part.count_from.value)
    if part.chart_type is DivisionalChartType.D24:
        return f"from {start}"
    if part.count_from is part.d1_sign:
        return f"from the sign itself, {start}"
    return f"from the 7th sign from {_title(part.d1_sign.value)}, {start}"


_D4_STEPS: Final = (
    "the sign itself",
    "the 4th sign from {sign}",
    "the 7th sign from {sign}",
    "the 10th sign from {sign}",
)


def _point_sentence(subject: str, result: str, part: VargaPart) -> str:
    """One point's walkthrough: its D1 degree and sign, its part, and the sign that gives."""
    d1 = _title(part.d1_sign.value)
    sign = _title(part.sign.value)
    kind = part.chart_type
    if kind is DivisionalChartType.D2:
        half = "first" if part.part_number == 1 else "second"
        lord = "the Sun's" if part.hora_lord == "sun" else "the Moon's"
        return (
            f"{subject} is at {degrees(part.degree_in_sign)} in {d1}, {_odd(part)}, in the {half} "
            f"half: {lord} hora, so {result}."
        )
    if kind is DivisionalChartType.D4:
        step = _D4_STEPS[part.part_number - 1].format(sign=d1)
        which = f"{step}, {sign}" if part.part_number > 1 else f"{step}, {d1}"
        return (
            f"{subject} is at {degrees(part.degree_in_sign)} in {d1}, in the "
            f"{_ordinal(part.part_number)} part ({_range(part, False)}): {which}, so {result}."
        )
    seconds = kind is DivisionalChartType.D7
    return (
        f"{subject} is at {degrees(part.degree_in_sign, seconds=seconds)} in {d1}, {_odd(part)}, "
        f"in the {_ordinal(part.part_number)} part ({_range(part, seconds)}). Counting "
        f"{_counting(part)}, the {_ordinal(part.part_number)} sign is {sign}, so {result}."
    )


# --- calculation --------------------------------------------------------------------------------


def _points(chart: Chart, kind: DivisionalChartType) -> tuple[VargaPoint, list[VargaPoint]]:
    """The Lagna's and every planet's point in ``kind`` (houses from the varga Lagna)."""
    lagna_part = varga_part(chart.ascendant.longitude, kind)
    signs = tuple(ZodiacSign)
    lagna_index = signs.index(lagna_part.sign)

    def point(body: str, part: VargaPart) -> VargaPoint:
        return VargaPoint(
            body=body,
            d1_sign=part.d1_sign,
            d1_degree=degrees(part.degree_in_sign, seconds=kind is DivisionalChartType.D7),
            parts=part.parts,
            part_number=part.part_number,
            sign=part.sign,
            house_number=(signs.index(part.sign) - lagna_index) % 12 + 1,
            hora=part.hora_lord,
            same_sign=part.sign is part.d1_sign,
        )

    planets = [point(p.body.value, varga_part(p.longitude, kind)) for p in chart.planets]
    return point("lagna", lagna_part), planets


def _parts(chart: Chart, kind: DivisionalChartType) -> dict[str, VargaPart]:
    found = {"lagna": varga_part(chart.ascendant.longitude, kind)}
    found.update({p.body.value: varga_part(p.longitude, kind) for p in chart.planets})
    return found


def _check_engine(chart: Chart, kind: DivisionalChartType, parts: Mapping[str, VargaPart]) -> None:
    """The walkthrough's signs are the engine's (``VargaEngine``): a mismatch is a code defect."""
    varga = VargaEngine().calculate(chart, kind)
    engine = {"lagna": varga.ascendant.sign, **{p.body.value: p.sign for p in varga.planets}}
    if any(engine[body] is not part.sign for body, part in parts.items()):
        raise VargaWordingError(f"{kind.value}: the walkthrough disagrees with the engine")


class VargaWordingError(RuntimeError):
    """A fixed varga text failed its guard (a code defect; nothing is shown)."""


def _guarded(texts: Iterable[str], check: Callable[[str], str | None]) -> None:
    for text in texts:
        if (problem := check(text)) is not None:
            raise VargaWordingError(f"{problem}: {text!r}")


# --- the walkthrough ----------------------------------------------------------------------------


def _walkthrough(
    kind: DivisionalChartType,
    parts: Mapping[str, VargaPart],
    order: Sequence[str],
    roles: Mapping[str, str],
    *,
    vargottama: bool,
    readings: Sequence[ShownVargaReading] = (),
) -> VargaPanel:
    """How each point's sign in ``kind`` is worked out: the method once, then one paragraph per
    point in ``order`` (the Lagna first), then the chart's reading with its label, or the note
    that none is shown; each sentence said once."""
    short = SHORT[kind]
    method = METHODS[kind]
    if vargottama:
        method = f"{method} {VARGOTTAMA_METHOD.format(short=short)}"
    paragraphs = [VargaParagraph(topic="method", text=method)]
    for body in order:
        part = parts[body]
        sign = _title(part.sign.value)
        if body == "lagna":
            subject, result = "Your Lagna", f"your {short} Lagna is {sign}"
        else:
            name = _p(body)
            role = roles.get(body)
            subject = _cap(f"{name} ({role})" if role else name)
            result = f"{name} is in {sign} in your {short}"
        paragraphs.append(
            VargaParagraph(topic="point", text=_point_sentence(subject, result, part), body=body)
        )
    paragraphs += [
        VargaParagraph(
            topic="reading",
            text=reading.text,
            label=reading.label,
            reviewed_on=reading.reviewed_on,
        )
        for reading in readings
    ]
    if not readings:
        paragraphs.append(VargaParagraph(topic="pending", text=PENDING.format(short=short)))
    kept = say_once([paragraph.text for paragraph in paragraphs])
    shown = [
        paragraph.model_copy(update={"text": text})
        for paragraph, text in zip(paragraphs, kept, strict=True)
        if text
    ]
    return VargaPanel(chart_type=kind.value, paragraphs=tuple(shown))  # type: ignore[arg-type]


# --- beside an answer -----------------------------------------------------------------------------


def _house_list(houses: Sequence[int]) -> str:
    named = [_ordinal(house) for house in houses]
    return named[0] if len(named) == 1 else f"{', '.join(named[:-1])} and {named[-1]}"


def _targets(
    houses: Sequence[int], karakas: Sequence[str], facts: Mapping[str, object]
) -> tuple[list[str], dict[str, tuple[int, ...]]]:
    """The planets the area's answer names (its house lords in house order, then its kārakas),
    each once, and the houses each lord rules."""
    ruled: dict[str, list[int]] = {}
    for house in houses:
        lord = facts.get(f"jyotish.d1.house.{house}.lord")
        if isinstance(lord, str):
            ruled.setdefault(lord, []).append(house)
    order = list(dict.fromkeys((*ruled, *karakas)))
    return order, {lord: tuple(found) for lord, found in ruled.items()}


def varga_answer_sentences(
    kind: DivisionalChartType,
    area: str,
    chart: Chart,
    facts: Mapping[str, object],
    houses: Sequence[int],
    karakas: Sequence[str],
) -> tuple[SynthesisSentence, ...]:
    """The answer's ``varga_factors`` section: the divisional Lagna, each target's divisional
    sign, the vargottama points, then the framing line.  Empty if the chart cannot be read."""
    parts = _parts(chart, kind)
    _check_engine(chart, kind, parts)
    short, name = SHORT[kind], NAMES[kind]
    code = kind.value
    methods = (f"{VARGAS_VERSION}:{code}",)
    order, ruled = _targets(houses, karakas, facts)
    sentences: list[SynthesisSentence] = []

    def hora(part: VargaPart) -> str:
        if kind is not DivisionalChartType.D2:
            return ""
        return ", the Sun's hora" if part.hora_lord == "sun" else ", the Moon's hora"

    lagna = parts["lagna"]
    sentences.append(
        SynthesisSentence(
            text=f"Your {name} Lagna is {_title(lagna.sign.value)}{hora(lagna)}.",
            fact_ids=(f"jyotish.{code}.lagna.sign",),
            calc_method_ids=methods,
        )
    )
    for planet in order:
        part = parts.get(planet)
        if part is None:
            continue
        lord_of = ruled.get(planet)
        subject = (
            f"Your {_house_list(lord_of)} lord, {_p(planet)}," if lord_of else _cap(_p(planet))
        )
        where = f"{_title(part.sign.value)}{hora(part)}{',' if hora(part) else ''}"
        sentences.append(
            SynthesisSentence(
                text=f"{subject} is in {where} in your {short}.",
                fact_ids=(
                    *(f"jyotish.d1.house.{house}.lord" for house in lord_of or ()),
                    f"jyotish.{code}.planet.{planet}.sign",
                ),
                calc_method_ids=methods,
            )
        )
    for body in ("lagna", *order):
        part = parts.get(body)
        if part is None or part.sign is not part.d1_sign:
            continue
        sign = _title(part.sign.value)
        who = "Your Lagna" if body == "lagna" else _cap(_p(body))
        sentences.append(
            SynthesisSentence(
                text=(
                    f"{who} is in {sign} in both your D1 and your {short} (vargottama in the "
                    f"{short})."
                ),
                fact_ids=(
                    f"jyotish.d1.{'lagna' if body == 'lagna' else f'planet.{body}'}.sign",
                    f"jyotish.{code}.{'lagna' if body == 'lagna' else f'planet.{body}'}.sign",
                ),
                calc_method_ids=methods,
            )
        )
    sentences.append(
        SynthesisSentence(text=FRAMING.format(name=name, short=short, area=_AREAS[area]))
    )
    _guarded((sentence.text for sentence in sentences), varga_wording_violation)
    return tuple(sentences)


def varga_factors_for(
    area: str, houses: Sequence[int], karakas: Sequence[str]
) -> Callable[[Chart, Mapping[str, object]], tuple[SynthesisSentence, ...]]:
    """The ``DomainConfig.varga_factors`` builder of one area (its divisional chart)."""
    kind = DOMAIN_VARGAS[area]

    def build(chart: Chart, facts: Mapping[str, object]) -> tuple[SynthesisSentence, ...]:
        try:
            return varga_answer_sentences(kind, area, chart, facts, houses, karakas)
        except VargaWordingError as error:  # a code defect: the section is left out, logged
            _LOGGER.error("varga_section_dropped domain=%s reason=%s", area, type(error).__name__)
            return ()

    return build


def answer_vargas(
    chart: Chart,
    domain: str,
    facts: Mapping[str, object],
    houses: Sequence[int],
    karakas: Sequence[str],
    *,
    include_panel: bool,
    corpus: VargaInterpretationCorpus | None = None,
) -> VargaInAnswer | None:
    """Beside a Wealth, Property, Children or Education answer: the walkthrough of its varga
    facts (with the panel's switch) and the chart's reading; None for another domain, or when
    there is nothing to show."""
    kind = DOMAIN_VARGAS.get(domain)
    if kind is None:
        return None
    readings = _readings(kind, corpus)
    panel = None
    if include_panel:
        parts = _parts(chart, kind)
        order, ruled = _targets(houses, karakas, facts)
        roles = {planet: f"your {_house_list(found)} lord" for planet, found in ruled.items()}
        shown = ["lagna", *(planet for planet in order if planet in parts)]
        panel = _walkthrough(
            kind,
            parts,
            shown,
            roles,
            vargottama=any(parts[body].sign is parts[body].d1_sign for body in shown),
            readings=readings,
        )
        problems = [
            problem
            for paragraph in panel.paragraphs
            if paragraph.topic != "reading"
            and (problem := varga_wording_violation(paragraph.text)) is not None
        ]
        if problems:  # a code defect: the walkthrough is left out, logged
            _LOGGER.error("varga_walkthrough_dropped domain=%s reason=%s", domain, problems[0])
            panel = None
    if panel is None and not readings:
        return None
    return VargaInAnswer(
        domain=_domain(domain),
        chart_type=_key(kind),
        name=NAMES[kind],
        plain_words=panel,
        readings=readings,
        interpretation_release=(corpus or active_varga_interpretation()).release_id,
    )


def _domain(domain: str) -> VargaDomain:
    for known in ("wealth", "property", "children", "education"):
        if domain == known:
            return known
    raise ValueError(f"no divisional chart beside {domain}")


def _key(kind: DivisionalChartType) -> VargaKey:
    for known in ("d2", "d4", "d7", "d24"):
        if kind.value == known:
            return known
    raise ValueError(f"{kind} is not shown")


def _readings(
    kind: DivisionalChartType, corpus: VargaInterpretationCorpus | None
) -> tuple[ShownVargaReading, ...]:
    """The reading of ``kind`` that may be shown, word for word with its label, else nothing."""
    reading = (corpus or active_varga_interpretation()).shown().get(kind.value)
    if reading is None:
        return ()
    if (problem := varga_reading_violation(reading.text)) is not None:
        _LOGGER.warning("varga_reading_held reading=%s reason=%s", reading.reading_id, problem)
        return ()
    return (
        ShownVargaReading(
            reading_id=reading.reading_id,
            chart_type=_key(kind),
            text=reading.text,
            label=reading_label(reading.status),
            reviewed_on=reviewed_on(reading.status, reading.reviewer_approval),
            source_ids=reading.source_ids,
        ),
    )


# --- the chart page -----------------------------------------------------------------------------


def build_vargas(
    chart: Chart,
    *,
    include_panel: bool,
    corpus: VargaInterpretationCorpus | None = None,
) -> VargasResponse:
    """The chart page's four divisional charts (``POST /api/v1/vargas``)."""
    corpus = corpus or active_varga_interpretation()
    charts: list[VargaChartShown] = []
    for kind in VARGA_CHARTS:
        parts = _parts(chart, kind)
        _check_engine(chart, kind, parts)
        lagna, planets = _points(chart, kind)
        signs = tuple(ZodiacSign)
        start = signs.index(lagna.sign)
        order = ["lagna", *(body.value for body in CelestialBody if body.value in parts)]
        readings = _readings(kind, corpus)
        panel = (
            _walkthrough(
                kind,
                parts,
                order,
                {},
                vargottama=any(part.sign is part.d1_sign for part in parts.values()),
                readings=readings,
            )
            if include_panel
            else None
        )
        charts.append(
            VargaChartShown(
                chart_type=_key(kind),
                name=NAMES[kind],
                method=METHODS[kind],
                source_ids=(METHOD_SOURCE_IDS[kind],),
                lagna=lagna,
                planets=tuple(planets),
                houses=tuple(
                    VargaHouse(number=number, sign=signs[(start + number - 1) % 12])
                    for number in range(1, 13)
                ),
                plain_words=panel,
                readings=readings,
            )
        )
    pending = () if any(shown.readings for shown in charts) else (PENDING_READINGS_NOTE,)
    notes = (NO_VERDICT_NOTE, *pending, D7_NOTE, DISPLAY_NOTE, HOUSE_NOTE)
    texts = [VARGAS_LEAD, *notes]
    for shown in charts:
        texts.append(shown.method)
        if shown.plain_words is not None:
            texts += [
                paragraph.text
                for paragraph in shown.plain_words.paragraphs
                if paragraph.topic != "reading"
            ]
    _guarded(texts, varga_wording_violation)
    return VargasResponse(
        in_short=vargas_in_short(
            {shown.chart_type.upper(): shown.lagna.sign.value.title() for shown in charts},
            [reading for shown in charts for reading in shown.readings],
        ),
        lead=VARGAS_LEAD,
        charts=tuple(charts),
        notes=notes,
        sources=tuple(VARGA_SOURCES[METHOD_SOURCE_IDS[kind]] for kind in VARGA_CHARTS),
        interpretation_release=corpus.release_id,
    )
