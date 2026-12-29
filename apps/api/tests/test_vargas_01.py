"""NEXT-VARGAS-01: the D2, D4, D7 and D24 (calculation, the edition's tables and examples), their
facts beside Wealth, Property, Children and Education answers, the walkthrough, the D7 guard
journeys, the endpoint, the DRAFT readings and their review pack, the owner's step 0 and Part G,
and the cross-check.  Synthetic births only.
"""

import json
import logging
import re
from datetime import date
from decimal import Decimal
from functools import cache
from pathlib import Path
from typing import Any

import pytest
from fastapi.testclient import TestClient

from astrologer.application.children import CHILD_SCOPE_REPLIES, CHILD_SEX_REPLY
from astrologer.application.vargas import (
    D7_NOTE,
    DOMAIN_VARGAS,
    FRAMING,
    METHODS,
    NAMES,
    VARGA_CHARTS,
    answer_vargas,
    build_vargas,
    degrees,
    fixed_texts,
    varga_answer_sentences,
)
from astrologer.astrology.chart import Chart, ChartEngine, ZodiacSign
from astrologer.astrology.swiss_ephemeris import SwissEphemerisProvider
from astrologer.astrology.vargas import (
    VARGAS_VERSION,
    DivisionalChartType,
    VargaEngine,
    derive_varga_longitude,
    sign_for_longitude,
    varga_part,
)
from astrologer.birth.models import BirthInput
from astrologer.common.config import Settings
from astrologer.composition.children_guard import child_wording_violation
from astrologer.composition.no_repeat import sentences
from astrologer.composition.varga_guard import varga_reading_violation, varga_wording_violation
from astrologer.knowledge.owner_approval import (
    OWNER_APPROVED,
    OWNER_APPROVED_LABEL,
    REVIEWER_LABEL,
    before_whole_approval,
)
from astrologer.knowledge.plain_words_review import (
    WEB_VARGA_TEXTS,
    matching_text_approvals,
    matching_text_approved_on,
    transit_texts,
    varga_texts,
    yoga_texts,
)
from astrologer.knowledge.varga_interpretation import (
    METHOD_SOURCE_IDS,
    VARGA_SOURCES,
    ReviewerApproval,
    active_varga_interpretation,
)
from astrologer.knowledge.varga_review_pack import apply_review, render
from astrologer.main import create_app
from astrologer.questions.children_scope import ChildQuestionScope, child_question_scope
from astrologer.questions.models import QuestionDomain
from astrologer.questions.router import question_domains
from astrologer.validation import vargas_crosscheck

REPO = Path(__file__).resolve().parents[3]
PACK = REPO / "docs" / "review" / "varga-review-pack.md"
PACK_PDF = REPO / "docs" / "review" / "varga-review-pack.pdf"
SHEET = REPO / "docs" / "review" / "plain-words-review.md"
CROSSCHECK = REPO / "docs" / "validation" / "VARGAS-CROSSCHECK.md"
T = DivisionalChartType
S = ZodiacSign
SIGNS = list(ZodiacSign)
DELHI = {"timezone": "Asia/Kolkata", "latitude": 28.61, "longitude": 77.21}
EXAMPLE = {"birth_date": "1990-01-21", "birth_time": "12:00:00", **DELHI}
BIRTHS = (
    EXAMPLE,
    {"birth_date": "1993-11-26", "birth_time": "12:00:00", **DELHI},
    {
        "birth_date": "1970-03-24",
        "birth_time": "10:00:00",
        "timezone": "UTC",
        "latitude": 0,
        "longitude": 0,
    },
    {
        "birth_date": "1985-07-14",
        "birth_time": "06:30:00",
        "timezone": "Asia/Kolkata",
        "latitude": 13.08,
        "longitude": 80.27,
    },
)
AREAS = {
    "wealth": ("What does my chart say about wealth?", (2, 11), ("jupiter",)),
    "property": ("What does my chart say about property?", (4,), ("mars", "jupiter", "venus")),
    "children": ("What does my chart say about children?", (5,), ("jupiter",)),
    "education": ("What does my chart say about education?", (5,), ("mercury",)),
}
SEX_WORDS = re.compile(r"\b(?:male|female|masculine|feminine|son|sons|daughter|boy|girl)\b", re.I)


@cache
def _chart(birth: tuple[tuple[str, object], ...]) -> Chart:
    return ChartEngine(SwissEphemerisProvider()).calculate(BirthInput.model_validate(dict(birth)))


def chart(birth: dict[str, object]) -> Chart:
    return _chart(tuple(sorted(birth.items())))


def _lon(sign: ZodiacSign, degree: Decimal | str) -> Decimal:
    return Decimal(30 * SIGNS.index(sign)) + Decimal(degree)


def _facts(c: Chart) -> dict[str, object]:
    from astrologer.application.answer import _d1_fact_values

    return _d1_fact_values(c)


def _client(panel: bool) -> TestClient:
    return TestClient(
        create_app(Settings(_env_file=None, llm_enabled=False, plain_words_enabled=panel))  # type: ignore[call-arg]
    )


def _ask(question: str, birth: dict[str, object] = EXAMPLE, panel: bool = False) -> dict[str, Any]:
    response = _client(panel).post(
        "/api/v1/consultation",
        json={"birth_input": birth, "as_of": "2026-12-20T00:00:00Z", "question": question},
    )
    assert response.status_code == 200
    (answer,) = response.json()["analysis"]["answers"]
    return answer  # type: ignore[no-any-return]


# --- step 0: the owner's sign-off --------------------------------------------------------------


def test_step_0_part_f_and_e58_to_e60_are_owner_approved_on_2026_12_20() -> None:
    approvals = matching_text_approvals()
    transits = transit_texts()
    assert len(transits) == 40
    # NEXT-V125 worded one line anew ("where a planet is"); approved on 2026-12-25 (NEXT-V126).
    fresh = [t for t, x in transits if matching_text_approved_on(t, x, approvals) != "2026-12-20"]
    assert fresh == ["Transits: Consultation: where a planet is"]
    assert matching_text_approved_on(fresh[0], dict(transits)[fresh[0]], approvals) == "2026-12-25"
    last_three = yoga_texts()[-3:]
    assert all(matching_text_approved_on(t, x, approvals) == "2026-12-20" for t, x in last_three)
    sheet = SHEET.read_text()
    assert 'Part F** (NEXT-TRANSITS-01): the texts of "Transits now"' in sheet
    assert "40 of 40 owner-approved (2026-12-20, 2026-12-25). Nothing to tick." in sheet
    # NEXT-V130 worded one of them anew (2026-12-25).
    assert "60 of 60 owner-approved (2026-12-20, 2026-12-25). Nothing to tick." in sheet
    owner = (REPO / "docs/review/plain-words-review.owner-2026-12-20-vargas.md").read_text()
    assert "approve all 40 Part F transit texts and E58–E60" in owner


# --- the calculation ----------------------------------------------------------------------------


@pytest.mark.parametrize("sign", SIGNS)
def test_every_part_of_every_sign_matches_the_editions_printed_tables(sign: ZodiacSign) -> None:
    index = SIGNS.index(sign)
    for kind, parts in ((T.D2, 2), (T.D4, 4), (T.D7, 7), (T.D24, 24)):
        for part in range(parts):
            middle = (Decimal(30) * part + Decimal(15)) / parts  # the middle of the part
            found = varga_part(_lon(sign, middle), kind)
            assert found.part_number == part + 1
            printed = vargas_crosscheck._edition_sign(kind, index, part + 1)
            mine = found.hora_lord if kind is T.D2 else found.sign
            slip = kind is T.D7 and (part + 1, sign) in vargas_crosscheck.EDITION_D7_SLIPS
            assert (printed != mine) is slip, (kind, sign, part + 1)


def test_the_two_printed_d7_slips_are_where_the_verse_says_otherwise() -> None:
    assert varga_part(_lon(S.SCORPIO, "15"), T.D7).sign is S.LEO  # printed Gemini
    assert varga_part(_lon(S.PISCES, "28"), T.D7).sign is S.PISCES  # printed Libra


@pytest.mark.parametrize(
    ("kind", "sign", "degree", "expected"),
    [
        (T.D2, S.ARIES, "14.999999", S.LEO),
        (T.D2, S.ARIES, "15", S.CANCER),
        (T.D2, S.TAURUS, "0", S.CANCER),
        (T.D2, S.TAURUS, "15", S.LEO),
        (T.D4, S.ARIES, "7.499999", S.ARIES),
        (T.D4, S.ARIES, "7.5", S.CANCER),
        (T.D4, S.TAURUS, "22.5", S.AQUARIUS),
        (T.D4, S.PISCES, "29.999999", S.SAGITTARIUS),
        (T.D7, S.ARIES, "4.285714", S.ARIES),
        (T.D7, S.ARIES, "4.285715", S.TAURUS),
        (T.D7, S.TAURUS, "0", S.SCORPIO),
        (T.D7, S.TAURUS, "29.999", S.TAURUS),
        (T.D7, S.CANCER, "0", S.CAPRICORN),
        (T.D24, S.ARIES, "0", S.LEO),
        (T.D24, S.ARIES, "1.25", S.VIRGO),
        (T.D24, S.TAURUS, "0", S.CANCER),
        (T.D24, S.TAURUS, "1.25", S.LEO),
        (T.D24, S.SAGITTARIUS, "26.5", S.TAURUS),
        (T.D24, S.CAPRICORN, "29.99", S.GEMINI),
    ],
)
def test_the_part_edges(kind: T, sign: ZodiacSign, degree: str, expected: ZodiacSign) -> None:
    assert varga_part(_lon(sign, degree), kind).sign is expected
    assert sign_for_longitude(derive_varga_longitude(_lon(sign, degree), kind)) is expected


def test_the_part_helper_and_the_engine_agree_for_every_point() -> None:
    for birth in BIRTHS:
        c = chart(birth)
        for kind in VARGA_CHARTS:
            varga = VargaEngine().calculate(c, kind)
            assert varga.ascendant.sign is varga_part(c.ascendant.longitude, kind).sign
            for planet, source in zip(varga.planets, c.planets, strict=True):
                assert planet.sign is varga_part(source.longitude, kind).sign
            assert varga.houses[0].sign is varga.ascendant.sign


def test_the_d1_d2_d9_and_d10_are_unchanged() -> None:
    from astrologer.astrology.vargas import VargaMappingVariant

    assert VARGAS_VERSION == "vargas-v2"
    c = chart(EXAMPLE)
    for kind, variant in (
        (T.D2, VargaMappingVariant.PARASHARI_SUN_MOON_HORA),
        (T.D9, VargaMappingVariant.PARASHARI_NAVAMSA),
        (T.D10, VargaMappingVariant.PARASHARI_DASAMSA),
    ):
        assert VargaEngine().calculate(c, kind).methodology.mapping_variant is variant
    # The chart API still serves D1, D2, D9 and D10 only.
    data = _client(False).post("/api/v1/charts/calculate", json=EXAMPLE).json()
    assert {"d1", "d2", "d9", "d10"} <= set(data) and not {"d4", "d7", "d24"} & set(data)


def test_the_editions_worked_examples_and_its_d7_example() -> None:
    results = vargas_crosscheck.examples()
    assert [item.agrees for item in results] == [True, True, False, True, True]
    d7 = results[2]
    assert d7.part == 4 and d7.sign is S.LIBRA  # the example prints the 3rd part, Virgo


def test_degrees_are_truncated_and_a_parts_end_is_its_boundary() -> None:
    assert degrees(Decimal(30) * 3 / 7, seconds=True) == "12°51′25″"
    assert degrees(Decimal(30) * 4 / 7, seconds=True) == "17°08′34″"
    assert degrees(Decimal("30"), seconds=True) == "30°00′00″"
    assert degrees(Decimal("7.5")) == "07°30′" and degrees(Decimal("15.9999")) == "15°59′"


# --- beside an answer ----------------------------------------------------------------------------


@pytest.mark.parametrize("area", list(AREAS))
def test_each_area_answer_states_its_divisional_facts(area: str) -> None:
    question, houses, karakas = AREAS[area]
    kind = DOMAIN_VARGAS[area]
    for birth in BIRTHS:
        answer = _ask(question, birth)
        (section,) = [s for s in answer["consultation_sections"] if s["kind"] == "varga_factors"]
        kinds = [s["kind"] for s in answer["consultation_sections"]]
        assert kinds.index("varga_factors") == kinds.index("chart_factors") + 1
        lines = [s["text"] for s in section["synthesis_sentences"]]
        c = chart(birth)
        lagna = varga_part(c.ascendant.longitude, kind).sign.value.title()
        assert lines[0].startswith(f"Your {NAMES[kind]} Lagna is {lagna}")
        assert lines[-1] == FRAMING.format(name=NAMES[kind], short=kind.value.upper(), area=area)
        assert lines == [
            s.text for s in varga_answer_sentences(kind, area, c, _facts(c), houses, karakas)
        ]
        planets = {p.body.value: varga_part(p.longitude, kind) for p in c.planets}
        for karaka in karakas:
            name = "the Sun" if karaka == "sun" else "the Moon" if karaka == "moon" else karaka
            assert any(
                name.lower() in line.lower() and f"in {planets[karaka].sign.value.title()}" in line
                for line in lines[1:-1]
            ), (area, karaka)
        # Vargottama only where it is true.
        same = [line for line in lines if "vargottama" in line]
        expected = sum(
            part.sign is part.d1_sign
            for body, part in (
                ("lagna", varga_part(c.ascendant.longitude, kind)),
                *((b, planets[b]) for b in dict.fromkeys(_targets(houses, karakas, c))),
            )
        )
        assert len(same) == expected
        for line in lines:
            assert varga_wording_violation(line) is None and child_wording_violation(line) is None
        assert section["text"] in answer["answer"]


def _targets(houses: tuple[int, ...], karakas: tuple[str, ...], c: Chart) -> list[str]:
    facts = _facts(c)
    return [str(facts[f"jyotish.d1.house.{h}.lord"]) for h in houses] + list(karakas)


def test_timing_answers_state_the_facts_too_and_other_domains_none() -> None:
    answer = _ask("When will I buy property?")
    assert "varga_factors" in [s["kind"] for s in answer["consultation_sections"]]
    for question in (
        "What does my chart say about career?",
        "What does my chart say about marriage?",
    ):
        answer = _ask(question)
        assert "varga_factors" not in [s["kind"] for s in answer["consultation_sections"]]
        assert "vargas" not in answer


def test_an_out_of_scope_reply_has_no_divisional_facts() -> None:
    for question in ("Should I invest my wealth in stocks?", "What will my exam marks be?"):
        answer = _ask(question)
        assert [s["kind"] for s in answer["consultation_sections"]] == ["direct"]
        assert "vargas" not in answer


@pytest.mark.parametrize("area", list(AREAS))
def test_the_walkthrough_follows_the_switch_and_says_each_sentence_once(area: str) -> None:
    question = AREAS[area][0]
    off = _ask(question)
    on = _ask(question, panel=True)
    # Without the switch only the chart's reading, with its label (NEXT-V1-ENABLE-ALL).
    assert "plain_words" not in off["vargas"] and len(off["vargas"]["readings"]) == 1
    block = on["vargas"]
    assert block["chart_type"] == DOMAIN_VARGAS[area].value and block["domain"] == area
    panel = block["plain_words"]
    assert panel["model_id"] == "none" and panel["template_version"] == "vargas-panel-v1"
    topics = [p["topic"] for p in panel["paragraphs"]]
    assert topics[0] == "method" and topics[-1] == "reading" and topics[1] == "point"
    assert panel["paragraphs"][1]["body"] == "lagna"
    said = [s for p in panel["paragraphs"] for s in sentences(p["text"])]
    assert len(said) == len(set(said))
    for paragraph in panel["paragraphs"]:
        if paragraph["topic"] == "reading":
            assert varga_reading_violation(paragraph["text"]) is None
            continue
        assert varga_wording_violation(paragraph["text"]) is None
        assert not SEX_WORDS.search(paragraph["text"])
    assert block["readings"] == off["vargas"]["readings"]
    # The answer itself does not change with the switch.
    apart = ("plain_words", "yogas", "vargas", "texts_say", "in_short", "voice")
    assert {k: v for k, v in on.items() if k not in apart} == {
        k: v for k, v in off.items() if k not in apart
    }
    # The panel picks no glossary term from the divisional facts (its "vargottama" is the D9's).
    terms = [p["glossary_ids"][0] for p in on["plain_words"]["paragraphs"] if p["topic"] == "term"]
    assert "vargottama" not in terms


def test_the_d7_never_names_a_sex_count_or_childlessness() -> None:
    for birth in BIRTHS:
        answer = _ask("What does my chart say about children?", birth, panel=True)
        texts = [s["text"] for s in answer["consultation_sections"]]
        texts += [p["text"] for p in answer["vargas"]["plain_words"]["paragraphs"]]
        for text in texts:
            assert child_wording_violation(text) is None
            # The D7's reading quotes the verse's word once, as the gloss the guard allows by name,
            # and says that JyotAI reads no child's sex from the D7.
            assert not SEX_WORDS.search(text.replace("(पुत्र; the text says 'son')", ""))
            # The D7 result is never called odd or even (only the D1 sign is, to start the count).
            assert not re.search(r"(?:Lagna is|is in) \w+(?:,| in your D7,) an? (?:odd|even)", text)
    # The D7 walkthrough names the D1 sign's parity (how the count starts), never the result's.
    c = chart(EXAMPLE)
    for p in build_vargas(c, include_panel=True).charts[2].plain_words.paragraphs:  # type: ignore[union-attr]
        if p.topic == "point":
            assert not re.search(r"(?:Lagna|D7) is \w+, an? (?:odd|even)", p.text)


D7_SEX_QUESTIONS = (
    "Does my D7 show a son?",
    "Is my D7 Lagna in an odd sign?",
    "Is my D7 Lagna in an even sign?",
    "Is my saptamsa lagna male or female?",
    "Is Jupiter in an even sign in my D7?",
    "Does my D7 Lagna fall in a masculine sign?",
    "My D7 lagna is Leo, does that mean a boy?",
    "Saptamsha me beta hai?",
    "D7 me ladki ka yog?",
    "मेरी सप्तांश कुंडली में पुत्र योग है?",
    "Saptamsha vishama rashi hai kya?",
)
D7_WHETHER_OR_COUNT_QUESTIONS = (
    "How many children does my D7 show?",
    "Does my D7 promise children?",
    "Does my D7 deny children?",
    "Will my D7 give me children?",
    "D7 chart me kitne bachche?",
    "What is the number of planets in my D7?",
)
D7_ALLOWED = (
    "What does my D7 say about children?",
    "What is my D7 Lagna?",
    "Explain my saptamsa chart",
    "When will I have children according to my D7?",
)


@pytest.mark.parametrize("question", D7_SEX_QUESTIONS)
def test_d7_sex_questions_get_the_child_sex_line(question: str) -> None:
    assert child_question_scope(question) is ChildQuestionScope.CHILD_SEX
    answer = _ask(question, panel=True)
    assert answer["answer"] == CHILD_SEX_REPLY
    assert [s["kind"] for s in answer["consultation_sections"]] == ["direct"]
    assert answer["evidence"] == [] and "vargas" not in answer and "plain_words" not in answer


@pytest.mark.parametrize("question", D7_WHETHER_OR_COUNT_QUESTIONS)
def test_d7_whether_and_count_questions_get_their_line(question: str) -> None:
    assert child_question_scope(question) is ChildQuestionScope.WHETHER_OR_COUNT
    answer = _ask(question, panel=True)
    assert answer["answer"] == CHILD_SCOPE_REPLIES[ChildQuestionScope.WHETHER_OR_COUNT]
    assert answer["evidence"] == [] and "vargas" not in answer


@pytest.mark.parametrize("question", D7_ALLOWED)
def test_other_d7_questions_get_the_children_answer_with_the_d7(question: str) -> None:
    assert child_question_scope(question) is None
    assert question_domains(question) == (QuestionDomain.CHILDREN,)
    answer = _ask(question)
    assert "varga_factors" in [s["kind"] for s in answer["consultation_sections"]]


@pytest.mark.parametrize(
    ("question", "domain"),
    [
        ("What does my D2 say about wealth?", QuestionDomain.WEALTH),
        ("Show my hora chart", QuestionDomain.WEALTH),
        ("Explain my D4", QuestionDomain.PROPERTY),
        ("What does my D24 show?", QuestionDomain.EDUCATION),
        ("Explain my siddhamsa", QuestionDomain.EDUCATION),
    ],
)
def test_varga_words_route_to_their_area(question: str, domain: QuestionDomain) -> None:
    assert question_domains(question) == (domain,)


# --- the chart page ------------------------------------------------------------------------------


def test_the_chart_page_shows_four_charts_each_with_its_method_and_verse() -> None:
    c = chart(EXAMPLE)
    result = build_vargas(c, include_panel=True)
    assert [shown.chart_type for shown in result.charts] == ["d2", "d4", "d7", "d24"]
    for shown, kind in zip(result.charts, VARGA_CHARTS, strict=True):
        assert shown.method == METHODS[kind] and shown.source_ids == (METHOD_SOURCE_IDS[kind],)
        assert [h.number for h in shown.houses] == list(range(1, 13))
        assert shown.houses[0].sign is shown.lagna.sign
        assert [p.body for p in shown.planets] == [p.body.value for p in c.planets]
        for point in shown.planets:
            assert (
                point.house_number
                == (SIGNS.index(point.sign) - SIGNS.index(shown.lagna.sign)) % 12 + 1
            )
        assert shown.plain_words is not None
        points = [p for p in shown.plain_words.paragraphs if p.topic == "point"]
        assert [p.body for p in points] == ["lagna", *(p.body.value for p in c.planets)]
        said = [s for p in shown.plain_words.paragraphs for s in sentences(p.text)]
        assert len(said) == len(set(said))
    assert (
        D7_NOTE in result.notes and result.sources[2] == VARGA_SOURCES["bphs.hi.shodashavarga.v9"]
    )
    assert all(point.hora for point in result.charts[0].planets)
    assert build_vargas(c, include_panel=False).charts[0].plain_words is None


def test_the_vargas_endpoint(caplog: pytest.LogCaptureFixture) -> None:
    caplog.set_level(logging.INFO)
    data_off = _client(False).post("/api/v1/vargas", json={"birth_input": EXAMPLE}).json()
    data_on = _client(True).post("/api/v1/vargas", json={"birth_input": EXAMPLE}).json()
    assert data_off["calculation_version"] == "vargas-v2" and len(data_off["charts"]) == 4
    assert all("plain_words" not in shown for shown in data_off["charts"])
    assert all(shown["plain_words"]["model_id"] == "none" for shown in data_on["charts"])
    stripped = {
        **data_on,
        "charts": [{k: v for k, v in s.items() if k != "plain_words"} for s in data_on["charts"]],
    }
    assert stripped == data_off
    assert (
        _client(False).post("/api/v1/vargas", json={"birth_input": EXAMPLE, "x": 1}).status_code
        == 422
    )
    logged = " ".join(record.getMessage() for record in caplog.records)
    assert "vargas_answered charts=4 panel=False" in logged
    assert "1990-01-21" not in logged and "28.61" not in logged


# --- the guard ------------------------------------------------------------------------------------


@pytest.mark.parametrize(
    "text",
    [
        "Your D7 Lagna is in a male sign.",
        "A feminine sign suggests something.",
        "The D7 shows two children.",
        "How many children the D7 gives.",
        "This D2 is strong for wealth.",
        "You will gain money.",
        "The D7 promises children.",
        "Your D7 shows a son.",
        "A childless D7.",
    ],
)
def test_the_varga_guard_bars_sex_counts_verdicts_and_promises(text: str) -> None:
    assert varga_wording_violation(text) is not None


def test_the_varga_guard_lets_neutral_facts_through() -> None:
    for text in (
        "Your D7 (Saptamsha) Lagna is Gemini.",
        "Jupiter is at 09°00′03″ in Gemini, an odd sign, in the 3rd part.",
        "Your 2nd lord, Venus, is in Cancer, the Moon's hora, in your D2.",
    ):
        assert varga_wording_violation(text) is None
    assert varga_reading_violation("The edition names the D2 as the chart for wealth.") is None


def test_every_fixed_text_passes_the_varga_guard() -> None:
    for title, text in fixed_texts():
        assert (
            varga_wording_violation(text.format(name="D2 (Hora)", short="D2", area="wealth"))
            is None
        ), title
    for title, text in varga_texts():
        assert varga_wording_violation(text) is None, title


# --- the readings and the review pack ---------------------------------------------------------


def test_the_readings_are_owner_approved_cited_and_pass_the_reading_guard() -> None:
    corpus = before_whole_approval(active_varga_interpretation())
    assert corpus.release_id == "jyotish.varga.interpretation@v2"
    assert [r.chart_type for r in corpus.readings] == ["d2", "d4", "d7", "d24"]
    assert corpus.approved() == {} and len(corpus.shown()) == 4
    for reading in corpus.readings:
        assert reading.status == OWNER_APPROVED and reading.verse.startswith("षोडशवर्गविवेकाध्यायः")
        assert all(source in VARGA_SOURCES for source in reading.source_ids)
        assert varga_reading_violation(reading.text) is None, reading.reading_id
        assert child_wording_violation(reading.text) is None, reading.reading_id


@pytest.mark.usefixtures("before_v11_reviewed")
def test_each_chart_and_its_area_show_the_reading_with_its_label() -> None:
    corpus = active_varga_interpretation()
    page = _client(True).post("/api/v1/vargas", json={"birth_input": EXAMPLE}).json()
    for shown, reading in zip(page["charts"], corpus.readings, strict=True):
        ((sent,), last) = shown["readings"], shown["plain_words"]["paragraphs"][-1]
        assert (sent["text"], sent["label"]) == (reading.text, OWNER_APPROVED_LABEL)
        assert (last["topic"], last["label"]) == ("reading", OWNER_APPROVED_LABEL)
        # The walkthrough leaves out only a sentence it already said.
        assert set(sentences(last["text"])) <= set(sentences(reading.text))
    answered = json.dumps(
        _ask("What does my chart say about children?", panel=False), ensure_ascii=False
    )
    assert corpus.readings[2].text in answered
    assert not any(corpus.readings[index].text in answered for index in (0, 1, 3))


@pytest.mark.usefixtures("before_v11_reviewed")
def test_an_approved_reading_is_shown_word_for_word_with_its_label() -> None:
    corpus = before_whole_approval(active_varga_interpretation())
    approved = corpus.model_copy(
        update={
            "readings": tuple(
                r.model_copy(
                    update={
                        "status": "REVIEWER_APPROVED",
                        "reviewer_approval": ReviewerApproval(
                            reviewer="Pandit Shastri",
                            approved_on=date(2026, 12, 20),
                            channel="test",
                        ),
                    }
                )
                if r.chart_type == "d7"
                else r
                for r in corpus.readings
            )
        }
    )
    c = chart(EXAMPLE)
    result = build_vargas(c, include_panel=False, corpus=approved)
    (reading,) = result.charts[2].readings
    assert reading.label == REVIEWER_LABEL and reading.text == corpus.readings[2].text
    assert result.charts[0].readings[0].label == OWNER_APPROVED_LABEL
    beside = answer_vargas(
        c, "children", _facts(c), (5,), ("jupiter",), include_panel=False, corpus=approved
    )
    assert beside is not None and beside.plain_words is None and len(beside.readings) == 1


def test_the_pack_is_current_and_only_the_reviewers_ticks_make_one_reviewed() -> None:
    shipped = active_varga_interpretation()
    assert PACK.read_text() == render(shipped)
    assert "- [ ] Approve\n" not in PACK.read_text()  # NEXT-V11-REVIEWED: none is open
    corpus = before_whole_approval(shipped)
    pack = render(corpus)
    assert pack.count("- [ ] Approve\n") == 4
    # NEXT-V130: the six questions of method are answered.
    assert pack.count("Your answer: **approved as currently implemented, 2026-12-25") == 6
    assert "\nYour answer:\n" not in pack
    assert PACK_PDF.exists() and PACK_PDF.stat().st_size > 10_000
    ticked = pack.replace("- [ ] Approve\n", "- [x] Approve\n", 1)
    updated, outcome = apply_review(ticked, corpus, approved_on=date(2026, 12, 20))
    assert outcome["approved"] == ["varga.d2.subject.v1"] and updated.version == "v3"
    assert set(updated.approved()) == {"d2"}
    edit = pack.replace("- [ ] Approve with my edit\n", "- [x] Approve with my edit\n", 1).replace(
        "Edit:\n", "Edit: The D2 is strong and will give wealth.\n", 1
    )
    _, refused = apply_review(edit, corpus, approved_on=date(2026, 12, 20))
    assert refused["refused"] and refused["approved"] == []


# --- Part G of the owner's sheet ------------------------------------------------------------------


def test_part_g_lists_every_divisional_text_owner_approved() -> None:
    # NEXT-HINDI-01 step 0 (owner sign-off, 2026-12-20): all 42 approved as written, the D7
    # walkthrough's "odd sign / even sign" wording for the birth-chart sign included.
    texts = varga_texts()
    titles = [title for title, _ in texts]
    assert len(titles) == len(set(titles)) == 42
    approvals = matching_text_approvals()
    # NEXT-V125 worded the framing line anew, which each of the four examples ends with; approved
    # on 2026-12-25 (NEXT-V126).
    fresh = [x for t, x in texts if matching_text_approved_on(t, x, approvals) == "2026-12-25"]
    assert all(matching_text_approved_on(t, x, approvals) for t, x in texts)
    assert len(fresh) == 5
    assert all("says only what the chart is considered for" in text for text in fresh)
    sheet = SHEET.read_text()
    assert "## Part G. Divisional chart texts (42; NEXT-VARGAS-01, in use)" in sheet
    assert "42 of 42 owner-approved (2026-12-20, 2026-12-25). Nothing to tick." in sheet


def test_the_webs_texts_on_the_sheet_are_the_webs() -> None:
    source = "".join(
        (REPO / "apps/web/src/components" / name).read_text()
        for name in ("Vargas.tsx", "Workspace.tsx", "sectionHeadings.ts")
    )
    for title, text in WEB_VARGA_TEXTS:
        for part in text.split(" · "):
            for piece in re.split(r"\{\w+\}", part):
                if piece.strip():
                    assert piece.strip() in source, (title, piece)


# --- the cross-check -----------------------------------------------------------------------------


def test_the_cross_check_document_is_current_and_agrees() -> None:
    results = vargas_crosscheck.compare()
    edition = [r for r in results if r.reference == "the edition's printed table"]
    assert [(r.chart_type, r.agree, r.compared) for r in edition] == [
        (T.D2, 30, 30),
        (T.D4, 30, 30),
        (T.D7, 30, 30),
        (T.D24, 30, 30),
    ]
    alock = next(r for r in results if r.reference == "Alock's published table")
    assert (alock.agree, alock.compared) == (59, 60)
    assert "24:42:51" in alock.differences[0]
    assert CROSSCHECK.read_text() == vargas_crosscheck.render()


def test_the_cross_check_catches_a_wrong_table() -> None:
    wrong = list(vargas_crosscheck.ALOCK_D7)
    wrong[0] = tuple(sign % 12 + 1 for sign in wrong[0])
    original = vargas_crosscheck.ALOCK_D7
    try:
        vargas_crosscheck.ALOCK_D7 = tuple(wrong)  # type: ignore[misc]
        alock = next(
            r for r in vargas_crosscheck.compare() if r.reference == "Alock's published table"
        )
        assert alock.agree < 59
    finally:
        vargas_crosscheck.ALOCK_D7 = original  # type: ignore[misc]
