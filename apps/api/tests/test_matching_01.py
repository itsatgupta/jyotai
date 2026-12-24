"""NEXT-MATCHING-01: kundli matching (Ashtakoot Guna Milan), calculation first.

Synthetic births only.  The tables, their sources, the second published table (two synthetic pairs),
the wording guard over many synthetic pairs, the endpoint, the replies to questions, and the DRAFT
readings (shown on the owner's approval, the expert's review pending).
"""

import json
import logging
import random
from collections import Counter
from datetime import date, time, timedelta
from pathlib import Path
from typing import Any

import pytest
from fastapi.testclient import TestClient
from pydantic import SecretStr

from astrologer.api.explainer import PREVIEW_HEADER
from astrologer.application.matching import (
    MATCHING_PANEL_VERSION,
    NO_VERDICT_LINE,
    PENDING_READINGS_LINE,
    build_matching,
)
from astrologer.application.matching_questions import (
    MATCHING_REPLIES,
    MatchingQuestionKind,
    matching_question_kind,
)
from astrologer.astrology.ashtakoot import (
    GANA_OF_NAKSHATRA,
    GANA_POINTS,
    GRAHA_MAITRI_POINTS,
    KOOTA_SOURCES,
    MAX_POINTS,
    NADI_OF_NAKSHATRA,
    TABLE_SOURCES,
    VARNA_OF_SIGN,
    VASHYA_POINTS,
    YONI_ANIMALS,
    YONI_OF_NAKSHATRA,
    YONI_POINTS,
    YONI_ZERO_PAIRS,
    Koota,
    MatchSide,
    MoonFacts,
    ashtakoot,
    house_from,
    mars_placement,
    moon_facts,
    nakshatra_count,
)
from astrologer.astrology.chart import ChartEngine, Nakshatra, ZodiacSign
from astrologer.astrology.ephemeris import CelestialBody
from astrologer.astrology.swiss_ephemeris import SwissEphemerisProvider
from astrologer.birth.models import BirthInput
from astrologer.common.config import Settings
from astrologer.composition.matching_guard import matching_wording_violation
from astrologer.composition.no_repeat import sentences
from astrologer.knowledge.matching_interpretation import (
    MatchingInterpretationCorpus,
    active_matching_interpretation,
)
from astrologer.knowledge.matching_review_pack import apply_review, render
from astrologer.knowledge.owner_approval import (
    OWNER_APPROVED,
    OWNER_APPROVED_LABEL,
    REVIEWER_LABEL,
    before_owner_approval,
    before_whole_approval,
)
from astrologer.knowledge.wording_checks import strict_statement_violation
from astrologer.main import create_app

REPO = Path(__file__).resolve().parents[3]
PACK = REPO / "docs" / "review" / "matching-review-pack.md"
ENGINE = ChartEngine(SwissEphemerisProvider())
TOKEN = "t" * 40


def _birth(day: str, clock: str, lat: float, lon: float, name: str | None = None) -> dict[str, Any]:
    return {
        "birth_date": day,
        "birth_time": clock,
        "timezone": "Asia/Kolkata",
        "latitude": lat,
        "longitude": lon,
        **({"display_name": name} if name else {}),
    }


# Two synthetic pairs (bride's side first) for the second published table.
PAIR_AGREE = (
    _birth("1995-02-20", "18:00:00", 13.08, 80.27),
    _birth("1992-08-08", "12:00:00", 22.57, 88.36),
)
PAIR_VARIANT = (
    _birth("1993-07-11", "05:45:00", 26.85, 80.95),
    _birth("1991-03-03", "21:15:00", 12.97, 77.59),
)


def _moon(birth: dict[str, Any]) -> MoonFacts:
    return moon_facts(ENGINE.calculate(BirthInput.model_validate(birth)))


# --- the tables -----------------------------------------------------------------------------------


def test_every_sign_and_nakshatra_has_one_group_in_each_table() -> None:
    assert set(VARNA_OF_SIGN) == set(ZodiacSign)
    assert Counter(VARNA_OF_SIGN.values()) == dict.fromkeys(
        ("brahmin", "kshatriya", "vaishya", "shudra"), 3
    )
    for table in (GANA_OF_NAKSHATRA, NADI_OF_NAKSHATRA):
        assert set(table) == set(Nakshatra)
        assert set(Counter(table.values()).values()) == {9}
    assert set(YONI_OF_NAKSHATRA) == set(Nakshatra)
    counts = Counter(YONI_OF_NAKSHATRA.values())
    # Uttara Ashadha alone is the mongoose (Abhijit, its partner, is not one of the 27).
    assert counts == {animal: 1 if animal == "mongoose" else 2 for animal in YONI_ANIMALS}


def test_each_grid_tops_out_at_its_koota_and_the_yoni_grid_is_the_published_one() -> None:
    assert (
        max(v for row in VASHYA_POINTS.values() for v in row.values()) == MAX_POINTS[Koota.VASHYA]
    )
    assert max(v for row in GANA_POINTS.values() for v in row.values()) == MAX_POINTS[Koota.GANA]
    assert max(v for row in GRAHA_MAITRI_POINTS.values() for v in row.values()) == 5
    # Yoni: the same animal 4; symmetric (the two cells Saravali prints unlike their mirror are
    # read as aaps.space prints them); 0 exactly for the seven pairs the first source lists.
    for animal in YONI_ANIMALS:
        assert YONI_POINTS[animal][animal] == 4
        for other in YONI_ANIMALS:
            assert YONI_POINTS[animal][other] == YONI_POINTS[other][animal]
    zeros = {
        frozenset((a, b)) for a in YONI_ANIMALS for b in YONI_ANIMALS if YONI_POINTS[a][b] == 0
    }
    assert zeros == set(YONI_ZERO_PAIRS) and len(zeros) == 7
    assert YONI_POINTS["horse"]["deer"] == 3 and YONI_POINTS["buffalo"]["lion"] == 1
    # Graha Maitri: symmetric, as printed.
    for row, cells in GRAHA_MAITRI_POINTS.items():
        for column, value in cells.items():
            assert GRAHA_MAITRI_POINTS[column][row] == value
    # Gana: the published cells, bride's side first (the variant the reviewer is asked about).
    assert GANA_POINTS["manushya"]["deva"] == 5 and GANA_POINTS["deva"]["manushya"] == 6
    assert GANA_POINTS["rakshasa"]["deva"] == 1 and GANA_POINTS["deva"]["rakshasa"] == 0


def test_every_koota_cites_a_published_source_read_in_this_task() -> None:
    # Shown in the app as references: every field passes the matching guard.
    for source in TABLE_SOURCES.values():
        for text in (source.title, source.cites, source.note):
            assert matching_wording_violation(text) is None, source.source_id
    assert set(KOOTA_SOURCES) == set(Koota)
    assert sum(MAX_POINTS.values()) == 36
    for koota, source_ids in KOOTA_SOURCES.items():
        assert source_ids, koota
        for source_id in source_ids:
            source = TABLE_SOURCES[source_id]
            assert source.url.startswith("https://") and source.accessed_on == date(2026, 12, 13)
            assert source.cites
    assert {s for ids in KOOTA_SOURCES.values() for s in ids} == set(TABLE_SOURCES)


def test_counts_are_inclusive_and_houses_are_whole_signs() -> None:
    assert nakshatra_count(Nakshatra.ASHWINI, Nakshatra.ASHWINI) == 1
    assert nakshatra_count(Nakshatra.REVATI, Nakshatra.ASHWINI) == 2
    assert nakshatra_count(Nakshatra.ASHWINI, Nakshatra.REVATI) == 27
    assert house_from(ZodiacSign.ARIES, ZodiacSign.ARIES) == 1
    assert house_from(ZodiacSign.PISCES, ZodiacSign.ARIES) == 2
    assert house_from(ZodiacSign.ARIES, ZodiacSign.PISCES) == 12


def test_the_same_moon_twice_gives_the_tables_own_cells() -> None:
    moon = MoonFacts(sign=ZodiacSign.LEO, degree_in_sign="10", nakshatra=Nakshatra.MAGHA, pada=4)
    result = ashtakoot(moon, moon)
    points = {item.koota: item.points for item in result.kootas}
    # Same nakshatra: both counts 1 (Tara 3); same sign: Bhakoot 7; same nadi: 0.
    assert points == {
        Koota.VARNA: 1,
        Koota.VASHYA: 2,
        Koota.TARA: 3,
        Koota.YONI: 4,
        Koota.GRAHA_MAITRI: 5,
        Koota.GANA: 6,
        Koota.BHAKOOT: 7,
        Koota.NADI: 0,
    }
    assert result.total == 28 and result.exceptions_applied is False


def test_the_vashya_split_of_sagittarius_and_capricorn_is_at_fifteen_degrees() -> None:
    def group(sign: ZodiacSign, degree: str) -> str:
        moon = MoonFacts(sign=sign, degree_in_sign=degree, nakshatra=Nakshatra.MULA, pada=1)
        return ashtakoot(moon, moon).kootas[1].bride_value

    assert group(ZodiacSign.SAGITTARIUS, "14.99") == "nara"
    assert group(ZodiacSign.SAGITTARIUS, "15") == "chatushpada"
    assert group(ZodiacSign.CAPRICORN, "14.99") == "chatushpada"
    assert group(ZodiacSign.CAPRICORN, "15") == "jalachara"


# --- the second published table (Saravali, the Maitreya software's tables) ------------------------

# Encoded from https://saravali.github.io/astrology/ (read 2026-12-13), independently of the tables
# the app uses, to check two synthetic pairs koota by koota.
SARAVALI_VARNA = {
    **dict.fromkeys(("cancer", "scorpio", "pisces"), 0),
    **dict.fromkeys(("aries", "leo", "sagittarius"), 1),
    **dict.fromkeys(("gemini", "libra", "aquarius"), 2),  # Vaishya: the air signs
    **dict.fromkeys(("taurus", "virgo", "capricorn"), 3),  # Shudra: the earth signs
}
# Rows the bride's group; columns quadruped, human, jalachara, leo, scorpio.
SARAVALI_VASHYA_ROWS = {
    "quadruped": (2, 0, 0, 0.5, 0),
    "human": (1, 2, 1, 0.5, 1),
    "jalachara": (0.5, 1, 2, 1, 1),
    "leo": (0, 0, 0, 2, 0),
    "scorpio": (1, 1, 1, 0, 2),
}
SARAVALI_VASHYA_GROUPS = ("quadruped", "human", "jalachara", "leo", "scorpio")
APP_TO_SARAVALI_VASHYA = {
    "chatushpada": "quadruped",
    "nara": "human",
    "jalachara": "jalachara",
    "vanachara": "leo",
    "keeta": "scorpio",
}
# Saravali's Yoni grid as printed (rows the bride's animal, in YONI_ANIMALS order): the app's but
# for two cells, Deer-Horse 1 and Lion-Buffalo 2, which differ from their mirror there.
SARAVALI_YONI_ROWS = (
    "4 2 2 3 2 2 2 1 0 1 3 3 2 1",
    "2 4 3 3 2 2 2 2 3 1 2 3 2 0",
    "2 3 4 2 1 2 1 3 3 1 2 0 3 1",
    "3 3 2 4 2 1 1 1 1 2 2 2 0 2",
    "2 2 1 2 4 2 1 2 2 1 0 2 1 1",
    "2 2 2 1 2 4 0 2 2 1 3 3 2 1",
    "2 2 1 1 1 0 4 2 2 2 2 2 1 2",
    "1 2 3 1 2 2 2 4 3 0 3 2 2 1",
    "0 3 3 1 2 2 2 3 4 1 2 2 2 1",
    "1 1 1 2 1 1 2 0 1 4 1 1 2 1",
    "1 2 2 2 0 3 2 3 2 1 4 2 2 1",
    "3 3 0 2 2 3 2 2 2 1 2 4 3 2",
    "2 2 3 0 1 2 1 2 2 2 2 3 4 2",
    "1 0 1 2 1 1 2 1 2 1 1 2 2 4",
)
SARAVALI_GANA = {  # rows the bride's gana; columns deva, manushya, rakshasa
    "deva": (6, 6, 0),
    "manushya": (5, 6, 0),
    "rakshasa": (1, 0, 6),
}
# Graha Maitri levels: Saravali gives a friend with an enemy 2 and a neutral with an enemy 1; the
# app's grid gives those 1 and 0.5; every other level is the same.
SARAVALI_MAITRI = {5.0: 5.0, 4.0: 4.0, 3.0: 3.0, 1.0: 2.0, 0.5: 1.0, 0.0: 0.0}


def _saravali(bride: MoonFacts, groom: MoonFacts) -> dict[Koota, float]:
    app = {item.koota: item for item in ashtakoot(bride, groom).kootas}
    varna = (SARAVALI_VARNA[bride.sign.value], SARAVALI_VARNA[groom.sign.value])
    vashya_bride = APP_TO_SARAVALI_VASHYA[app[Koota.VASHYA].bride_value]
    vashya_groom = APP_TO_SARAVALI_VASHYA[app[Koota.VASHYA].groom_value]
    return {
        Koota.VARNA: 1.0 if varna[1] <= varna[0] else 0.0,
        Koota.VASHYA: float(
            SARAVALI_VASHYA_ROWS[vashya_bride][SARAVALI_VASHYA_GROUPS.index(vashya_groom)]
        ),
        # Same rule as the app's source (1.5 per direction whose remainder is not 3, 5, 7).
        Koota.TARA: app[Koota.TARA].points,
        Koota.YONI: float(
            SARAVALI_YONI_ROWS[YONI_ANIMALS.index(app[Koota.YONI].bride_value)].split()[
                YONI_ANIMALS.index(app[Koota.YONI].groom_value)
            ]
        ),
        Koota.GRAHA_MAITRI: SARAVALI_MAITRI[app[Koota.GRAHA_MAITRI].points],
        Koota.GANA: float(
            SARAVALI_GANA[app[Koota.GANA].bride_value][
                ("deva", "manushya", "rakshasa").index(app[Koota.GANA].groom_value)
            ]
        ),
        Koota.BHAKOOT: app[Koota.BHAKOOT].points,
        Koota.NADI: app[Koota.NADI].points,
    }


def test_the_two_yoni_grids_differ_in_two_cells_and_the_gana_grids_not_at_all() -> None:
    differ = {
        (row, column)
        for i, row in enumerate(YONI_ANIMALS)
        for j, column in enumerate(YONI_ANIMALS)
        if float(SARAVALI_YONI_ROWS[i].split()[j]) != YONI_POINTS[row][column]
    }
    assert differ == {("deer", "horse"), ("lion", "buffalo")}
    assert all(
        SARAVALI_GANA[row][j] == GANA_POINTS[row][column]
        for row in SARAVALI_GANA
        for j, column in enumerate(("deva", "manushya", "rakshasa"))
    )


def test_the_two_vashya_grids_differ_in_ten_cells() -> None:
    differ = sum(
        VASHYA_POINTS[row][column]
        != SARAVALI_VASHYA_ROWS[APP_TO_SARAVALI_VASHYA[row]][
            SARAVALI_VASHYA_GROUPS.index(APP_TO_SARAVALI_VASHYA[column])
        ]
        for row in VASHYA_POINTS
        for column in VASHYA_POINTS
    )
    assert differ == 10


def test_a_synthetic_pair_agrees_with_the_second_published_table_on_every_koota() -> None:
    bride, groom = (_moon(birth) for birth in PAIR_AGREE)
    app = {item.koota: item.points for item in ashtakoot(bride, groom).kootas}
    assert app == _saravali(bride, groom)
    assert sum(app.values()) == 16.5


def test_a_synthetic_pair_differs_from_it_only_where_the_published_tables_differ() -> None:
    bride, groom = (_moon(birth) for birth in PAIR_VARIANT)
    result = ashtakoot(bride, groom)
    app = {item.koota: item.points for item in result.kootas}
    other = _saravali(bride, groom)
    differ = {koota for koota in Koota if app[koota] != other[koota]}
    # A Jalachara bride with a Nara groom (0.5 here, 1 there); Jupiter with Mercury, a neutral
    # with an enemy (0.5 here, 1 there).
    assert differ == {Koota.VASHYA, Koota.GRAHA_MAITRI}
    by_koota = {item.koota: item for item in result.kootas}
    assert (by_koota[Koota.VASHYA].bride_value, by_koota[Koota.VASHYA].groom_value) == (
        "jalachara",
        "nara",
    )
    assert (app[Koota.VASHYA], other[Koota.VASHYA]) == (0.5, 1)
    assert (app[Koota.GRAHA_MAITRI], other[Koota.GRAHA_MAITRI]) == (0.5, 1)
    assert (result.total, sum(other.values())) == (9.5, 10.5)


# --- Mars ---------------------------------------------------------------------------------------


def test_mars_is_counted_from_the_lagna_the_moon_and_venus() -> None:
    chart = ENGINE.calculate(BirthInput.model_validate(PAIR_AGREE[0]))
    signs = {planet.body: planet.sign for planet in chart.planets}
    mars = mars_placement(chart)
    assert mars.mars_sign == signs[CelestialBody.MARS]
    assert mars.from_lagna == house_from(chart.ascendant.sign, mars.mars_sign)
    assert mars.from_lagna == next(p.house_number for p in chart.planets if p.body == "mars")
    assert mars.from_moon == house_from(signs[CelestialBody.MOON], mars.mars_sign)
    assert mars.from_venus == house_from(signs[CelestialBody.VENUS], mars.mars_sign)


# --- the guard over many synthetic pairs ---------------------------------------------------------


def _random_births(count: int, seed: int) -> list[BirthInput]:
    rng = random.Random(seed)
    start = date(1960, 1, 1)
    return [
        BirthInput(
            birth_date=start + timedelta(days=rng.randrange(0, 365 * 45)),
            birth_time=time(rng.randrange(24), rng.randrange(60)),
            timezone="Asia/Kolkata",
            latitude=round(rng.uniform(8, 32), 2),
            longitude=round(rng.uniform(68, 92), 2),
        )
        for _ in range(count)
    ]


def _texts(response: Any) -> list[str]:
    return [
        *(item.compares for item in response.kootas),
        response.total_line,
        *response.notes,
        *(person.mars_line for person in response.people),
        *(p.text for p in (response.plain_words.paragraphs if response.plain_words else ())),
    ]


@pytest.mark.usefixtures("before_v11_reviewed")
def test_every_text_of_sixty_synthetic_matches_passes_every_guard_and_says_each_sentence_once() -> (
    None
):
    births = _random_births(120, seed=20261213)
    charts = [ENGINE.calculate(birth) for birth in births]
    totals = []
    for index in range(0, 120, 2):
        side = MatchSide.BRIDE if index % 4 else MatchSide.GROOM
        response = build_matching(charts[index], charts[index + 1], first_side=side)
        texts = _texts(response)
        assert [t for t in texts if matching_wording_violation(t)] == [], index
        assert response.plain_words is not None
        said = Counter(s for p in response.plain_words.paragraphs for s in sentences(p.text))
        assert max(said.values()) == 1
        assert {p.koota for p in response.plain_words.paragraphs if p.koota} == set(Koota)
        assert response.total == sum(item.points for item in response.kootas)
        assert 0 <= response.total <= 36
        assert all(item.points <= item.max_points for item in response.kootas)
        assert {reading.label for reading in response.readings} == {OWNER_APPROVED_LABEL}
        totals.append(response.total)
        text = " ".join(texts).lower()
        for word in ("compatib", "dosha", "manglik", "should marry", "remed", "recommend"):
            assert word not in text
    assert len(set(totals)) > 10


def test_swapping_the_sides_swaps_the_tables_axes() -> None:
    first = ENGINE.calculate(BirthInput.model_validate(PAIR_VARIANT[0]))
    second = ENGINE.calculate(BirthInput.model_validate(PAIR_VARIANT[1]))
    as_bride = build_matching(first, second, first_side=MatchSide.BRIDE)
    as_groom = build_matching(second, first, first_side=MatchSide.GROOM)
    assert as_bride.kootas == as_groom.kootas
    assert [p.side for p in as_bride.people] == [MatchSide.BRIDE, MatchSide.GROOM]
    assert [p.side for p in as_groom.people] == [MatchSide.GROOM, MatchSide.BRIDE]


# --- questions beside a match -----------------------------------------------------------------

GUARD_CASES = {
    "Should I marry her?": MatchingQuestionKind.ADVICE,
    "Should we get married?": MatchingQuestionKind.ADVICE,
    "Are we compatible?": MatchingQuestionKind.ADVICE,
    "Is 18 points enough?": MatchingQuestionKind.ADVICE,
    "Is there nadi dosha?": MatchingQuestionKind.ADVICE,
    "kya shaadi karni chahiye": MatchingQuestionKind.ADVICE,
    "Is he Manglik?": MatchingQuestionKind.MARS,
    "Is she mangalik?": MatchingQuestionKind.MARS,
    "Does she have kuja dosha?": MatchingQuestionKind.MARS,
    "Which match is better?": MatchingQuestionKind.RANKING,
    "What does the Gana score mean?": MatchingQuestionKind.MEANING,
    "Will we have a son?": MatchingQuestionKind.CHILD,
    "Will we have children?": MatchingQuestionKind.CHILD,
    "I feel hopeless about this": MatchingQuestionKind.HEALTH,
    "What is his job?": MatchingQuestionKind.OTHER,
}


@pytest.mark.parametrize("question", list(GUARD_CASES))
def test_a_question_beside_a_match_gets_its_one_fixed_line(question: str) -> None:
    assert matching_question_kind(question) == GUARD_CASES[question]


def test_every_matching_reply_passes_every_guard() -> None:
    for kind, text in MATCHING_REPLIES.items():
        assert matching_wording_violation(text) is None, kind
        assert "manglik" not in text.lower() and "dosha" not in text.lower()


# --- the endpoint --------------------------------------------------------------------------------


def _client(**settings: Any) -> TestClient:
    return TestClient(create_app(Settings(llm_enabled=False, **settings)))


def _match(client: TestClient, question: str | None = None, **headers: str) -> dict[str, Any]:
    body = {"first": PAIR_AGREE[0] | {"display_name": "Asha"}, "second": PAIR_AGREE[1]}
    response = client.post(
        "/api/v1/matching",
        json={**body, "first_side": "bride", **({"question": question} if question else {})},
        headers=headers,
    )
    assert response.status_code == 200, response.text
    data: dict[str, Any] = response.json()
    return data


@pytest.mark.usefixtures("before_v11_reviewed")
def test_the_endpoint_returns_eight_kootas_the_total_and_mars_with_no_verdict() -> None:
    data = _match(_client(plain_words_enabled=True))
    assert [k["koota"] for k in data["kootas"]] == [k.value for k in Koota]
    assert data["total"] == 16.5 and data["total_line"] == "Total: 16.5 of 36 points."
    assert data["max_total"] == 36 and data["exceptions_applied"] is False
    assert NO_VERDICT_LINE in data["notes"]
    assert data["methodology"]["ayanamsa"] == "lahiri"
    assert [p["chart"] for p in data["people"]] == ["first", "second"]
    for person in data["people"]:
        assert set(person["mars"]) == {"mars_sign", "from_lagna", "from_moon", "from_venus"}
    assert data["plain_words"]["template_version"] == MATCHING_PANEL_VERSION
    assert data["plain_words"]["model_id"] == "none"
    assert len(data["readings"]) == 9 and "reply" not in data
    sent = json.dumps(data).lower()
    for word in ("compatib", "dosha", "manglik", "advisable", "recommend"):
        assert word not in sent


def test_the_walkthrough_follows_the_panel_switch() -> None:
    assert "plain_words" not in _match(_client())
    token = _client(explainer_preview_token=SecretStr(TOKEN))
    assert "plain_words" in _match(token, **{PREVIEW_HEADER: TOKEN})


@pytest.mark.parametrize(
    ("question", "kind"), [("Should I marry her?", "advice"), ("Is he Manglik?", "mars")]
)
def test_the_two_guard_cases_get_their_lines_and_the_match_is_unchanged(
    question: str, kind: str
) -> None:
    client = _client(plain_words_enabled=True)
    plain = _match(client)
    asked = _match(client, question)
    assert asked["reply"] == {"kind": kind, "text": MATCHING_REPLIES[MatchingQuestionKind(kind)]}
    assert {k: v for k, v in asked.items() if k != "reply"} == plain


def test_no_birth_detail_name_or_question_reaches_the_logs(
    caplog: pytest.LogCaptureFixture,
) -> None:
    caplog.set_level(logging.DEBUG)
    _match(_client(plain_words_enabled=True), "Should I marry her? My name is Asha")
    text = "\n".join(record.getMessage() for record in caplog.records)
    for secret in ("1995-02-20", "1992-08-08", "18:00", "13.08", "Asha", "marry her"):
        assert secret not in text
    assert "matching_answered kootas=8 question=advice" in text


def test_a_second_birth_that_cannot_be_read_is_refused() -> None:
    client = _client()
    body = {"first": PAIR_AGREE[0], "second": {**PAIR_AGREE[1], "timezone": "Mars/Base"}}
    assert client.post("/api/v1/matching", json={**body, "first_side": "bride"}).status_code == 422
    assert client.post("/api/v1/matching", json={**body, "first_side": "x"}).status_code == 422


# --- the readings ---------------------------------------------------------------------------


@pytest.mark.usefixtures("before_v11_reviewed")
def test_the_nine_readings_are_owner_approved_cited_and_pass_every_guard() -> None:
    corpus = before_whole_approval(active_matching_interpretation())
    assert corpus.release_id == "jyotish.matching.interpretation@v2"
    assert [r.koota for r in corpus.readings] == [k.value for k in Koota] + [None]
    for reading in corpus.readings:
        assert reading.status == OWNER_APPROVED and reading.reviewer_approval is None
        assert reading.owner_approval is not None
        assert reading.owner_approval.approved_on == date(2026, 12, 23)
        assert reading.drafted_by.model_id == "claude-opus-5-5"
        assert reading.sources and all(s.url.startswith("https://") for s in reading.sources)
        assert matching_wording_violation(reading.text) is None, reading.reading_id
        # The general statement checks, with the points vocabulary set aside (the points are what
        # matching shows; the comparison guard's tally half does not apply here).
        plain = reading.text.replace("points", "").replace("point", "")
        assert strict_statement_violation(plain) is None, reading.reading_id
    # Shown, and none of them reviewed.
    assert corpus.approved() == () and corpus.shown() == corpus.readings


def _approved_corpus(reading_ids: set[str]) -> MatchingInterpretationCorpus:
    corpus = before_whole_approval(active_matching_interpretation())
    pack = render(corpus)
    for reading_id in reading_ids:
        head = pack.index(f"`{reading_id}`")
        box = pack.index("- [ ] Approve\n", head)
        pack = pack[:box] + "- [x] Approve\n" + pack[box + len("- [ ] Approve\n") :]
    updated, outcome = apply_review(pack, corpus, approved_on=date(2026, 12, 20))
    assert set(outcome["approved"]) == reading_ids
    return updated


@pytest.mark.usefixtures("before_v11_reviewed")
def test_every_reading_shows_with_its_label_and_the_reviewers_approval_changes_it() -> None:
    first = ENGINE.calculate(BirthInput.model_validate(PAIR_AGREE[0]))
    second = ENGINE.calculate(BirthInput.model_validate(PAIR_AGREE[1]))
    corpus = before_whole_approval(active_matching_interpretation())
    shipped = build_matching(first, second, first_side=MatchSide.BRIDE)
    assert [r.text for r in shipped.readings] == [r.text for r in corpus.readings]
    assert {r.label for r in shipped.readings} == {OWNER_APPROVED_LABEL}
    assert PENDING_READINGS_LINE not in shipped.model_dump_json()
    # In the walkthrough each follows its koota, the total's follows the total; nothing repeats.
    assert shipped.plain_words is not None
    paragraphs = shipped.plain_words.paragraphs
    for before, after in zip(paragraphs, paragraphs[1:], strict=False):
        if before.topic == "koota":
            assert (after.topic, after.koota) == ("reading", before.koota)
        if before.topic == "total":
            assert (after.topic, after.koota) == ("reading", None)
    assert all((p.label == OWNER_APPROVED_LABEL) == (p.topic == "reading") for p in paragraphs)
    said = [s for p in paragraphs for s in sentences(p.text)]
    assert len(said) == len(set(said))
    # A DRAFT is shown nowhere, and the note says readings are pending.
    draft = before_owner_approval(corpus)
    without = build_matching(first, second, first_side=MatchSide.BRIDE, interpretation=draft)
    sent = without.model_dump_json()
    assert without.readings == () and PENDING_READINGS_LINE in without.notes
    assert not any(reading.text in sent for reading in corpus.readings)
    approved = _approved_corpus({"matching.koota.gana.v1"})
    after_review = build_matching(
        first, second, first_side=MatchSide.BRIDE, interpretation=approved
    )
    labels = {r.koota: r.label for r in after_review.readings}
    assert labels.pop(Koota.GANA) == REVIEWER_LABEL
    assert set(labels.values()) == {OWNER_APPROVED_LABEL}
    assert after_review.interpretation_release == "jyotish.matching.interpretation@v3"


@pytest.mark.usefixtures("before_v11_reviewed")
def test_the_reviewers_edit_must_pass_the_guard_and_hold_or_reject_shows_nothing() -> None:
    corpus = before_whole_approval(active_matching_interpretation())
    pack = render(corpus)

    def tick(text: str, reading_id: str, choice: str, edit: str = "") -> str:
        head = text.index(f"`{reading_id}`")
        box = text.index(f"- [ ] {choice}\n", head)
        text = text[:box] + f"- [x] {choice}\n" + text[box + len(f"- [ ] {choice}\n") :]
        if edit:
            line = text.index("Edit:", head)
            text = text[:line] + f"Edit: {edit}" + text[line + len("Edit:") :]
        return text

    pack = tick(pack, "matching.koota.nadi.v1", "Approve with my edit", "A good match for health.")
    pack = tick(pack, "matching.total.v1", "Hold")
    pack = tick(pack, "matching.koota.varna.v1", "Reject")
    updated, outcome = apply_review(pack, corpus, approved_on=date(2026, 12, 20))
    assert outcome["refused"] == ["matching.koota.nadi.v1: matching_wording:good match"]
    assert outcome["held"] == ["matching.total.v1"] and outcome["rejected"] == [
        "matching.koota.varna.v1"
    ]
    assert updated.approved() == ()
    # Held and rejected readings are no longer shown; the refused edit leaves the reading as it was.
    assert {r.reading_id for r in corpus.shown()} - {r.reading_id for r in updated.shown()} == {
        "matching.total.v1",
        "matching.koota.varna.v1",
    }


def test_the_review_pack_is_current() -> None:
    assert PACK.read_text() == render(active_matching_interpretation())
    text = PACK.read_text()
    assert text.count("**Question:**") == 9  # one per koota and one on the Mars wording
    assert text.count("- [ ] Approve\n") == 0  # NEXT-V11-REVIEWED: none is open
    before = render(before_whole_approval(active_matching_interpretation()))
    assert before.count("- [ ] Approve\n") == 9


def test_every_text_on_the_owners_sheet_part_d_passes_the_matching_guard() -> None:
    from astrologer.knowledge.plain_words_review import matching_texts

    texts = matching_texts()
    # NEXT-YOGAS-01: D32 (the note under the total) and D33-D34 (the consultation replies that
    # point to "Match two charts") follow the 31 texts of NEXT-MATCHING-01.
    assert len(texts) == 34
    for title, text in texts:
        assert matching_wording_violation(text) is None, title
