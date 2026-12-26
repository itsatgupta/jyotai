"""NEXT-YOGAS-01: "Yogas in your chart" (calculation only, cited conditions, labelled readings).

Synthetic births only.  Unit cases build a D1 from a calculated chart with the planets moved to
the signs a case names (only signs, houses and rulers are read by the detection)."""

import json
import logging
import re
from datetime import date
from functools import cache
from pathlib import Path
from typing import Any

import pytest
from fastapi.testclient import TestClient

import astrologer.api.analyze as analyze_api
from astrologer.application.consultation import ConsultationStore
from astrologer.application.yogas import (
    CHECKED_NOTE,
    CONDITIONS,
    DOMAIN_FAMILIES,
    NAMES,
    NO_VERDICT_NOTE,
    answer_yogas,
    build_yogas,
    fixed_texts,
)
from astrologer.astrology.chart import Chart, ChartEngine, ZodiacSign
from astrologer.astrology.ephemeris import CelestialBody
from astrologer.astrology.swiss_ephemeris import SwissEphemerisProvider
from astrologer.astrology.yogas import (
    FAMILY_OF,
    YOGAS_VERSION,
    KendraCount,
    Relation,
    YogaFamily,
    YogaKind,
    detect_yogas,
)
from astrologer.birth.models import BirthInput
from astrologer.common.config import Settings
from astrologer.composition.yoga_guard import reading_violation, yoga_wording_violation
from astrologer.knowledge.owner_approval import (
    OWNER_APPROVED,
    OWNER_APPROVED_LABEL,
    REVIEWER_LABEL,
    before_whole_approval,
)
from astrologer.knowledge.yoga_interpretation import (
    CONDITION_SOURCES,
    YOGA_SOURCES,
    ReviewerApproval,
    YogaInterpretationCorpus,
    active_yoga_interpretation,
)
from astrologer.knowledge.yoga_review_pack import apply_review, render
from astrologer.main import create_app
from astrologer.validation.yogas_crosscheck import CASES, check, run

REPO = Path(__file__).resolve().parents[3]
PACK = REPO / "docs" / "review" / "yoga-review-pack.md"
SENTENCE = re.compile(r"(?<=[.!?])\s+(?=[A-Z\"'(])")
SIGNS = list(ZodiacSign)
B = CelestialBody
S = ZodiacSign
DELHI = {"timezone": "Asia/Kolkata", "latitude": 28.61, "longitude": 77.21}
# Every kind of yoga in one synthetic chart (see the cross-check, XC7).
ALL_FAMILIES_BIRTH = {"birth_date": "2020-11-28", "birth_time": "15:00:00", **DELHI}


@cache
def _calculated(birth: tuple[tuple[str, Any], ...]) -> Chart:
    return ChartEngine(SwissEphemerisProvider()).calculate(BirthInput.model_validate(dict(birth)))


def _birth_chart(birth: dict[str, Any]) -> Chart:
    return _calculated(tuple(sorted(birth.items())))


BASE = {"birth_date": "1990-01-01", "birth_time": "12:00:00", **DELHI}
# Default signs, found by a search so that, from an Aries Lagna, no yoga's condition is met by
# them alone (placements in a unit case need not be astronomically possible).
DEFAULT_SIGNS = {
    B.SUN: S.LEO,
    B.MOON: S.ARIES,
    B.MARS: S.LIBRA,
    B.MERCURY: S.SAGITTARIUS,
    B.JUPITER: S.AQUARIUS,
    B.VENUS: S.TAURUS,
    B.SATURN: S.GEMINI,
    B.RAHU: S.CANCER,
    B.KETU: S.CAPRICORN,
}


def chart(lagna: ZodiacSign, **signs: ZodiacSign) -> Chart:
    """A D1 with ``lagna`` rising and each planet in the sign given (else its default)."""
    base = _birth_chart(BASE)
    start = SIGNS.index(lagna)
    houses = tuple(
        house.model_copy(update={"sign": SIGNS[(start + house.number - 1) % 12]})
        for house in base.houses
    )
    planets = []
    for planet in base.planets:
        sign = signs.get(planet.body.value, DEFAULT_SIGNS[planet.body])
        house = (SIGNS.index(sign) - start) % 12 + 1
        planets.append(planet.model_copy(update={"sign": sign, "house_number": house}))
    return base.model_copy(
        update={
            "ascendant": base.ascendant.model_copy(update={"sign": lagna}),
            "houses": houses,
            "planets": tuple(planets),
        }
    )


def ids(c: Chart) -> set[str]:
    return {fact.yoga_id for fact in detect_yogas(c)}


def fact(c: Chart, yoga_id: str) -> Any:
    return next(item for item in detect_yogas(c) if item.yoga_id == yoga_id)


# --- the calculation ------------------------------------------------------------------------


def test_the_defaults_meet_no_yoga() -> None:
    assert ids(chart(S.ARIES)) == set()


def test_thirteen_kinds_in_seven_families_and_no_fear_based_yoga() -> None:
    assert [kind.value for kind in YogaKind] == [
        "raja",
        "dhana",
        "gajakesari",
        "budhaditya",
        "ruchaka",
        "bhadra",
        "hamsa",
        "malavya",
        "sasa",
        "neecha_bhanga_raja",
        "harsha",
        "sarala",
        "vimala",
    ]
    assert {FAMILY_OF[kind] for kind in YogaKind} == set(YogaFamily)
    source = (REPO / "apps/api/src/astrologer/astrology/yogas.py").read_text()
    code = source.split('"""', 2)[2]  # the module's code, after its docstring
    assert re.search(r"kemadrum|daridr|shakat", code, re.IGNORECASE) is None


def test_raja_yoga_by_conjunction() -> None:
    # Leo Lagna: the Sun rules the 1st, Jupiter the 5th (Sagittarius) and the 8th.
    c = chart(S.LEO, sun=S.LIBRA, jupiter=S.LIBRA)
    raja = fact(c, "raja:sun+jupiter")
    assert raja.relations == (Relation.CONJUNCTION,)
    assert [(p.planet, p.rules) for p in raja.planets] == [(B.SUN, (1,)), (B.JUPITER, (5,))]
    assert raja.houses == (1, 3, 5)


def test_raja_yoga_by_exchange_the_9th_and_10th_lords() -> None:
    # Libra Lagna: Mercury rules the 9th (Gemini), the Moon the 10th (Cancer).
    c = chart(S.LIBRA, mercury=S.CANCER, moon=S.GEMINI)
    assert fact(c, "raja:moon+mercury").relations == (Relation.EXCHANGE,)


def test_raja_yoga_by_mutual_aspect_and_not_by_a_one_way_aspect() -> None:
    # Aries Lagna: Mars rules the 1st, the Sun the 5th (Leo).  Opposite: each aspects the other.
    assert fact(chart(S.ARIES, mars=S.LIBRA, sun=S.ARIES), "raja:sun+mars").relations == (
        Relation.MUTUAL_ASPECT,
    )
    # Mars in the 1st aspects the 4th, where the Sun is; the Sun aspects only the 10th.
    assert "raja:sun+mars" not in ids(chart(S.ARIES, mars=S.ARIES, sun=S.CANCER))


def test_one_planet_ruling_a_kendra_and_a_trikona_is_no_raja_yoga_by_itself() -> None:
    # Taurus Lagna: Saturn rules the 9th and the 10th; no other lord is related to it here.
    c = chart(
        S.TAURUS,
        sun=S.CAPRICORN,
        moon=S.LIBRA,
        mars=S.LEO,
        mercury=S.ARIES,
        jupiter=S.GEMINI,
        venus=S.CANCER,
        saturn=S.VIRGO,
    )
    assert ids(c) == set()


def test_dhana_yoga_the_2nd_and_9th_lords() -> None:
    # Aries Lagna: Venus rules the 2nd and 7th, Jupiter the 9th and 12th.
    dhana = fact(chart(S.ARIES, venus=S.CAPRICORN, jupiter=S.CAPRICORN), "dhana:jupiter+venus")
    assert [(p.planet, p.rules) for p in dhana.planets] == [(B.JUPITER, (9,)), (B.VENUS, (2,))]
    # The 2nd and 11th lords together are not a Dhana yoga as the brief defines it.
    assert "dhana:venus+saturn" not in ids(chart(S.ARIES, venus=S.CAPRICORN, saturn=S.CAPRICORN))


def test_gajakesari_counts_the_kendras_from_the_moon_inclusively() -> None:
    assert fact(chart(S.ARIES, moon=S.PISCES, jupiter=S.GEMINI), "gajakesari:jupiter+moon")
    assert fact(chart(S.ARIES, moon=S.PISCES, jupiter=S.GEMINI), "gajakesari:jupiter+moon")
    assert (
        fact(
            chart(S.ARIES, moon=S.PISCES, jupiter=S.PISCES), "gajakesari:jupiter+moon"
        ).count_from_moon
        == 1
    )
    assert "gajakesari:jupiter+moon" not in ids(chart(S.ARIES, moon=S.PISCES, jupiter=S.ARIES))


def test_budhaditya_needs_one_sign() -> None:
    assert "budhaditya:sun+mercury" in ids(chart(S.ARIES, sun=S.LEO, mercury=S.LEO))
    assert "budhaditya:sun+mercury" not in ids(chart(S.ARIES, sun=S.LEO, mercury=S.VIRGO))


@pytest.mark.parametrize(
    ("lagna", "planet", "sign", "kind", "dignities"),
    [
        (S.ARIES, "mars", S.ARIES, "ruchaka", ("own_sign",)),
        (S.LIBRA, "mars", S.CAPRICORN, "ruchaka", ("exaltation_sign",)),
        (S.GEMINI, "mercury", S.VIRGO, "bhadra", ("own_sign", "exaltation_sign")),
        (S.ARIES, "jupiter", S.CANCER, "hamsa", ("exaltation_sign",)),
        (S.GEMINI, "venus", S.PISCES, "malavya", ("exaltation_sign",)),
        (S.CANCER, "saturn", S.LIBRA, "sasa", ("exaltation_sign",)),
    ],
)
def test_pancha_mahapurusha(
    lagna: ZodiacSign, planet: str, sign: ZodiacSign, kind: str, dignities: tuple[str, ...]
) -> None:
    found = fact(chart(lagna, **{planet: sign}), f"{kind}:{planet}")
    assert found.dignities == dignities and found.houses[0] in (1, 4, 7, 10)


def test_pancha_mahapurusha_needs_a_kendra_and_a_dignity() -> None:
    # The published non-example: Jupiter in Gemini in the 1st.
    assert "hamsa:jupiter" not in ids(chart(S.GEMINI, jupiter=S.GEMINI))
    # Jupiter exalted but in the 2nd.
    assert "hamsa:jupiter" not in ids(chart(S.GEMINI, jupiter=S.CANCER))


def test_neecha_bhanga_raja_yoga() -> None:
    # Mars debilitated in Cancer; Saturn (lord of Capricorn, Mars's exaltation) in the 1st.
    nbry = fact(
        chart(S.CAPRICORN, mars=S.CANCER, saturn=S.CAPRICORN, moon=S.TAURUS),
        "neecha_bhanga_raja:mars",
    )
    assert (
        KendraCount(
            lord=B.SATURN,
            lord_of="exaltation_sign",
            sign=S.CAPRICORN,
            counted_from="lagna",
            count=1,
        )
        in nbry.kendra_counts
    )
    # The Moon (lord of Cancer) in a kendra from the Lagna: the debilitation sign's lord.
    nbry = fact(chart(S.ARIES, mars=S.CANCER, moon=S.LIBRA), "neecha_bhanga_raja:mars")
    assert [(k.lord, k.lord_of, k.counted_from) for k in nbry.kendra_counts] == [
        (B.MOON, "debilitation_sign", "lagna")
    ]
    # Neither lord in a kendra from the Lagna or the Moon: none.
    assert "neecha_bhanga_raja:mars" not in ids(
        chart(S.ARIES, mars=S.CANCER, moon=S.TAURUS, saturn=S.GEMINI)
    )


def test_neecha_bhanga_counts_from_the_moon_and_never_the_planet_itself() -> None:
    # Mercury debilitated in Pisces: Jupiter rules Pisces; Mercury itself rules Virgo (its
    # exaltation) and is never counted.  Jupiter in the 4th from the Moon only.
    nbry = fact(
        chart(S.ARIES, mercury=S.PISCES, sun=S.PISCES, moon=S.GEMINI, jupiter=S.VIRGO),
        "neecha_bhanga_raja:mercury",
    )
    assert [(k.lord, k.counted_from, k.count) for k in nbry.kendra_counts] == [
        (B.JUPITER, "moon", 4)
    ]


def test_viparita_raja_yogas() -> None:
    # Aries Lagna: Mercury rules the 6th, Mars the 8th, Jupiter the 12th.
    c = chart(S.ARIES, mercury=S.SCORPIO, sun=S.SCORPIO, mars=S.PISCES, jupiter=S.VIRGO)
    assert {"harsha:mercury", "sarala:mars", "vimala:jupiter"} <= ids(c)
    assert fact(c, "harsha:mercury").houses == (6, 8)
    # The 6th lord in the 6th counts (Phaladeepika 6.57); in the 7th it does not.
    assert "harsha:mercury" in ids(chart(S.ARIES, mercury=S.VIRGO, sun=S.VIRGO))
    assert "harsha:mercury" not in ids(chart(S.ARIES, mercury=S.LIBRA, sun=S.LIBRA))


def test_rahu_and_ketu_are_never_part_of_a_yoga_and_the_order_is_fixed() -> None:
    c = _birth_chart(ALL_FAMILIES_BIRTH)
    facts = detect_yogas(c)
    assert facts == detect_yogas(c)
    assert all(p.planet not in (B.RAHU, B.KETU) for f in facts for p in f.planets)
    order = [list(YogaKind).index(f.kind) for f in facts]
    assert order == sorted(order)


# --- the cross-check against published examples ---------------------------------------------


def test_every_cross_check_case_passes() -> None:
    results = run()
    assert [r.case.case_id for r in results] == [
        "XC1",
        "XC2",
        "XC3",
        "XC4",
        "XC5",
        "XC5n",
        "XC6",
        "XC7",
    ]
    assert all(r.passed for r in results), [r.problems for r in results if not r.passed]
    families = {FAMILY_OF[f.kind] for r in results for f in r.found}
    assert families == set(YogaFamily)  # one published example per type


def test_the_cross_check_notices_a_wrong_expectation() -> None:
    case = CASES[0]
    wrong = type(case)(**{**case.__dict__, "expect_yoga_ids": ("raja:sun+venus",)})
    assert not check(wrong).passed


# --- the texts shown ------------------------------------------------------------------------


def _all_texts(result: Any) -> list[str]:
    panel = result.plain_words
    return [
        result.lead,
        *result.notes,
        *(t for y in result.yogas for t in (y.condition, y.met, y.source_note) if t),
        *(p.text for p in (panel.paragraphs if panel else ()) if p.topic != "reading"),
        *(p.heading or "" for p in (panel.paragraphs if panel else ())),
    ]


@pytest.mark.usefixtures("before_v11_reviewed")
def test_one_synthetic_chart_meets_one_yoga_of_every_family() -> None:
    from astrologer.application import yogas as yogas_app

    result = build_yogas(_birth_chart(ALL_FAMILIES_BIRTH))
    assert {y.family for y in result.yogas} == set(YogaFamily)
    assert result.calculation_version == YOGAS_VERSION
    assert result.notes == (NO_VERDICT_NOTE, CHECKED_NOTE)
    assert [r.kind for r in result.readings] == list(dict.fromkeys(y.kind for y in result.yogas))
    assert all(reading_violation(reading.text) is None for reading in result.readings)
    for item in result.yogas:
        assert item.condition == CONDITIONS[item.kind] and item.name == NAMES[item.kind]
        # The wording of the replayed release (``before_v130``).
        assert item.source_ids or item.source_note == yogas_app.NO_VERSE_LOCATED
        assert set(item.source_ids) == set(CONDITION_SOURCES[item.kind])
    for text in _all_texts(result):
        assert yoga_wording_violation(text) is None, text


def test_the_walkthrough_explains_each_yoga_once_and_repeats_no_sentence() -> None:
    result = build_yogas(_birth_chart(ALL_FAMILIES_BIRTH))
    assert result.plain_words is not None
    paragraphs = result.plain_words.paragraphs
    assert paragraphs[0].topic == "lagna" and paragraphs[-1].topic == "reading"
    assert [p.yoga_id for p in paragraphs if p.topic == "yoga"] == [y.yoga_id for y in result.yogas]
    sentences = [s for p in paragraphs for s in SENTENCE.split(p.text) if s.strip()]
    assert len(sentences) == len(set(sentences))
    assert result.plain_words.model_id == "none"
    assert build_yogas(_birth_chart(ALL_FAMILIES_BIRTH), include_panel=False).plain_words is None


def test_a_yoga_whose_steps_were_all_said_keeps_its_heading_and_says_so() -> None:
    from astrologer.application.yogas import STEPS_GIVEN_ABOVE

    # Synthetic: a Raja and a Dhana yoga formed by Jupiter and Saturn (each step said once).
    c = _birth_chart({"birth_date": "1990-01-21", "birth_time": "12:00:00", **DELHI})
    result = build_yogas(c)
    assert result.plain_words is not None
    walked = {p.yoga_id: p for p in result.plain_words.paragraphs if p.topic == "yoga"}
    assert list(walked) == [y.yoga_id for y in result.yogas]
    assert walked["dhana:jupiter+saturn"].text == STEPS_GIVEN_ABOVE.format(
        planets="Dhana yoga (Jupiter and Saturn)"
    )
    assert walked["dhana:jupiter+saturn"].heading == "Dhana yoga: Jupiter and Saturn"
    sentences = [s for p in result.plain_words.paragraphs for s in SENTENCE.split(p.text)]
    assert len(sentences) == len(set(sentences))


def test_no_yoga_met_says_so() -> None:
    result = build_yogas(chart(S.ARIES))
    assert result.yogas == () and result.plain_words is None
    assert result.notes[0].startswith("None of these yogas has its condition met")


def test_the_web_texts_on_the_owners_sheet_are_the_web_sections_own() -> None:
    from astrologer.knowledge.plain_words_review import WEB_YOGA_TEXTS

    web = (REPO / "apps/web/src/components/Yogas.tsx").read_text()
    for title, text in WEB_YOGA_TEXTS:
        for part in text.split(" · "):
            assert part in web, title


def test_every_fixed_text_and_example_passes_the_yoga_guard() -> None:
    from astrologer.knowledge.plain_words_review import yoga_texts

    for title, text in [*fixed_texts(), *yoga_texts()]:
        assert yoga_wording_violation(text) is None, title


@pytest.mark.parametrize(
    "text",
    [
        "This is a strong Raja yoga.",
        "The yoga is cancelled by combustion.",
        "You will become rich.",
        "It guarantees success.",
        "Kemadruma yoga is present.",
        "This is the best yoga in your chart.",
        "Its score is 7.",
        "Shakata yoga brings poverty.",
    ],
)
def test_the_yoga_guard_bars_verdicts_outcomes_rankings_and_fear(text: str) -> None:
    assert yoga_wording_violation(text) is not None


def test_a_reading_may_attribute_an_outcome_to_its_verse_but_not_promise_it() -> None:
    assert reading_violation("The verse links it with wealth and fame.") is None
    assert yoga_wording_violation("The verse links it with wealth and fame.") is not None
    assert reading_violation("It guarantees wealth.") is not None
    assert reading_violation("A strong yoga.") is not None


# --- domain answers -------------------------------------------------------------------------


def test_career_shows_raja_families_and_wealth_shows_dhana_only() -> None:
    c = _birth_chart(ALL_FAMILIES_BIRTH)
    career = answer_yogas(c, "career", include_panel=False)
    wealth = answer_yogas(c, "wealth", include_panel=False)
    assert career is not None and wealth is not None
    assert {y.family for y in career.yogas} == set(DOMAIN_FAMILIES["career"])
    assert {y.family for y in wealth.yogas} == {YogaFamily.DHANA}
    assert career.domain == "career" and wealth.domain == "wealth"
    assert "the answer above does not use them" in career.lead
    for domain in ("marriage", "property", "children", "education", "health"):
        assert answer_yogas(c, domain, include_panel=True) is None
    assert answer_yogas(chart(S.ARIES), "career", include_panel=True) is None


def _client(**settings: Any) -> TestClient:
    analyze_api.consultation_store = ConsultationStore()
    return TestClient(
        create_app(Settings(_env_file=None, llm_enabled=False, **settings))  # type: ignore[call-arg]
    )


def _ask(client: TestClient, question: str) -> dict[str, Any]:
    response = client.post(
        "/api/v1/consultation",
        json={
            "birth_input": ALL_FAMILIES_BIRTH,
            "as_of": "2026-01-01T00:00:00+00:00",
            "question": question,
        },
    )
    assert response.status_code == 200, response.text
    return response.json()


def test_a_career_answer_carries_the_yogas_beside_it_and_its_own_text_is_unchanged(
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    from astrologer.application import answer

    data = _ask(_client(), "How is my career?")
    (career,) = data["analysis"]["answers"]
    assert career["yogas"]["domain"] == "career"
    assert {y["family"] for y in career["yogas"]["yogas"]} <= {
        "raja",
        "neecha_bhanga_raja",
        "viparita_raja",
    }
    assert "plain_words" not in career["yogas"]  # the walkthrough only with the switch on
    monkeypatch.setattr(answer, "answer_yogas", lambda *a, **k: None)
    (without,) = _ask(_client(), "How is my career?")["analysis"]["answers"]
    assert {k: v for k, v in career.items() if k != "yogas"} == without
    # Marriage: no yogas.
    (marriage,) = _ask(_client(), "When will I get married?")["analysis"]["answers"]
    assert "yogas" not in marriage


def test_the_walkthrough_beside_an_answer_follows_the_panel_switch() -> None:
    (on,) = _ask(_client(plain_words_enabled=True), "What does my chart say about wealth?")[
        "analysis"
    ]["answers"]
    assert on["yogas"]["plain_words"]["template_version"] == "yogas-panel-v1"


# --- the endpoint ---------------------------------------------------------------------------


def test_the_chart_page_endpoint(caplog: pytest.LogCaptureFixture) -> None:
    caplog.set_level(logging.INFO)
    off = _client().post("/api/v1/yogas", json={"birth_input": ALL_FAMILIES_BIRTH})
    on = _client(plain_words_enabled=True).post(
        "/api/v1/yogas", json={"birth_input": ALL_FAMILIES_BIRTH}
    )
    assert off.status_code == on.status_code == 200
    assert "plain_words" not in off.json() and "plain_words" in on.json()
    assert {k: v for k, v in on.json().items() if k != "plain_words"} == off.json()
    assert off.json()["response_version"] == "yogas-response-v1"
    logged = " ".join(record.getMessage() for record in caplog.records)
    assert "yogas_answered yogas=" in logged
    assert "2020-11-28" not in logged and "28.61" not in logged


def test_the_endpoint_rejects_extra_fields_and_a_bad_birth() -> None:
    client = _client()
    assert (
        client.post(
            "/api/v1/yogas", json={"birth_input": ALL_FAMILIES_BIRTH, "name": "x"}
        ).status_code
        == 422
    )
    assert (
        client.post("/api/v1/yogas", json={"birth_input": {"birth_date": "x"}}).status_code == 422
    )


# --- sources and readings -------------------------------------------------------------------


def test_every_condition_source_is_quoted_and_dhana_and_budhaditya_say_no_verse_was_found() -> None:
    for source_ids in CONDITION_SOURCES.values():
        for source_id in source_ids:
            source = YOGA_SOURCES[source_id]
            assert source.quote and source.cite and source.locator
    assert CONDITION_SOURCES[YogaKind.DHANA] == CONDITION_SOURCES[YogaKind.BUDHADITYA] == ()
    assert "॥२४॥" in YOGA_SOURCES["bphs.hi.rajayogadi.v24"].quote
    assert "॥११॥" in YOGA_SOURCES["bphs.hi.rajayogadi.v11"].quote
    assert "गजकेसरी" in YOGA_SOURCES["bphs.hi.anekayoga.v1-2"].quote


@pytest.mark.usefixtures("before_v11_reviewed")
def test_thirteen_readings_owner_approved_cited_and_guarded() -> None:
    corpus = before_whole_approval(active_yoga_interpretation())
    assert corpus.release_id == "jyotish.yoga.interpretation@v2"
    assert [r.kind for r in corpus.readings] == list(YogaKind)
    assert {r.status for r in corpus.readings} == {OWNER_APPROVED} and corpus.approved() == {}
    assert list(corpus.shown()) == list(YogaKind)
    for reading in corpus.readings:
        assert reading_violation(reading.text) is None, reading.reading_id
        assert set(reading.source_ids) <= set(YOGA_SOURCES)
        # Fear-based parts of a verse (lifespan, death) are left out; a reading may say so.
        assert not re.search(r"\b(?:death|die|dies|years? of life)\b", reading.text, re.I)
        for sentence in SENTENCE.split(reading.text):
            if "lifespan" in sentence:
                assert "left out" in sentence, reading.reading_id
        assert reading.drafted_by.model_id == "claude-opus-5-5"


@pytest.mark.usefixtures("before_v11_reviewed")
def test_each_met_yogas_reading_is_shown_with_its_label_once_per_kind() -> None:
    corpus = active_yoga_interpretation()
    result = (
        _client(plain_words_enabled=True)
        .post("/api/v1/yogas", json={"birth_input": ALL_FAMILIES_BIRTH})
        .json()
    )
    kinds = list(dict.fromkeys(yoga["kind"] for yoga in result["yogas"]))
    assert [reading["kind"] for reading in result["readings"]] == kinds
    assert {reading["label"] for reading in result["readings"]} == {OWNER_APPROVED_LABEL}
    paragraphs = result["plain_words"]["paragraphs"]
    in_panel = [p["text"] for p in paragraphs if p["topic"] == "reading"]
    assert len(in_panel) == len(kinds)
    full = {reading.kind.value: reading.text for reading in corpus.readings}
    for reading in result["readings"]:
        assert full[reading["kind"]].startswith(SENTENCE.split(reading["text"])[0])
    assert all(("label" in p) == (p["topic"] == "reading") for p in paragraphs)
    assert not any(p["topic"] == "pending" for p in paragraphs)
    # A kind the chart does not meet sends no reading; a sentence is said once.
    sent = json.dumps(result, ensure_ascii=False)
    assert not any(r.text in sent for r in corpus.readings if r.kind.value not in kinds)
    for texts in (paragraphs, result["readings"]):
        said = [s for item in texts for s in SENTENCE.split(item["text"])]
        assert len(said) == len(set(said))


def test_a_source_only_a_reading_cites_is_sent_without_its_note_for_the_reviewer() -> None:
    result = build_yogas(_birth_chart(ALL_FAMILIES_BIRTH))
    conditions = {sid for yoga in result.yogas for sid in yoga.source_ids}
    others = [source for source in result.sources if source.source_id not in conditions]
    assert others and all(source.note == "" for source in others)
    assert "manner of death" not in result.model_dump_json()


def test_a_reading_the_reviewer_approved_is_shown_word_for_word_with_its_label() -> None:
    corpus = active_yoga_interpretation()
    approved = YogaInterpretationCorpus.model_validate(
        {
            **corpus.model_dump(),
            "readings": [
                {
                    **r.model_dump(),
                    "status": "REVIEWER_APPROVED",
                    "reviewer_approval": ReviewerApproval(
                        reviewer="Pandit Shastri", approved_on=date(2027, 1, 1), channel="test"
                    ).model_dump(),
                }
                if r.kind is YogaKind.HARSHA
                else r.model_dump()
                for r in corpus.readings
            ],
        }
    )
    result = build_yogas(_birth_chart(ALL_FAMILIES_BIRTH), interpretation=approved)
    reading = next(r for r in result.readings if r.kind is YogaKind.HARSHA)
    assert reading.label == REVIEWER_LABEL
    # Its sentences are the approved ones; one another reading said before is not said again.
    text = next(r.text for r in corpus.readings if r.kind is YogaKind.HARSHA)
    assert reading.text and text.startswith(reading.text)


def _tick(sheet: str, reading_id: str, choice: str, edit: str = "") -> str:
    start = sheet.index(f"`{reading_id}`")
    end = sheet.find("\n### ", start)
    end = len(sheet) if end < 0 else end
    block = sheet[start:end].replace(f"- [ ] {choice}\n", f"- [x] {choice}\n", 1)
    if edit:
        block = block.replace("Edit:", f"Edit: {edit}", 1)
    return sheet[:start] + block + sheet[end:]


def test_the_review_pack_is_current_and_only_the_reviewers_ticks_make_a_reading_reviewed() -> None:
    shipped = active_yoga_interpretation()
    assert PACK.read_text() == render(shipped)
    assert "- [ ] Approve\n" not in PACK.read_text()  # NEXT-V11-REVIEWED: none is open
    corpus = before_whole_approval(shipped)
    text = render(corpus)
    assert text.count("- [ ] Approve\n") == 13
    assert "Kemadruma" in text  # named only as left out, on the owner's instruction
    updated, outcome = apply_review(
        _tick(text, "yoga.harsha.v1", "Approve"), corpus, approved_on=date(2027, 1, 1)
    )
    assert outcome["approved"] == ["yoga.harsha.v1"] and updated.version == "v3"
    assert list(updated.approved()) == [YogaKind.HARSHA]
    # An edit that fails the reading guard is refused; nothing is unlocked.
    sheet = _tick(text, "yoga.raja.v1", "Approve with my edit", "It guarantees a strong rise.")
    unchanged, outcome = apply_review(sheet, corpus, approved_on=date(2027, 1, 1))
    assert outcome["refused"] and outcome["approved"] == [] and unchanged.approved() == {}
