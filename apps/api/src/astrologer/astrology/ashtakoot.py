"""NEXT-MATCHING-01: Ashtakoot Guna Milan (eight kootas, 36 points) from two calculated charts.

Calculation only.  Each koota reads the two D1 Moons (sidereal, Lahiri, as every chart in the app):
Varna 1, Vashya 2, Tara 3, Yoni 4, Graha Maitri 5, Gana 6, Bhakoot 7, Nadi 8, 36 in all.  Every
table is data in this module and names its published source (:data:`TABLE_SOURCES`; each was read
in this task, word for word, and the access date is recorded).  The traditional tables are written
for a bride's side and a groom's side; the caller says which chart takes which side.

What this module never does:

* apply an exception or cancellation (parihara) that some texts list for a koota: every number is
  the table's, as printed;
* say what a koota or a total means, or give a verdict on a match: the meanings are DRAFT for the
  expert reviewer (``knowledge.matching_interpretation``) and carry their review label;
* judge Mars: :func:`mars_placement` gives only Mars's house counted from the Lagna, the Moon and
  Venus, as whole signs.

Where published tables differ (the Gana cells, the Vashya grid, the Varna of the earth and air
signs, the Graha Maitri values for a friend and an enemy, two Yoni cells), the variant used is the
one the cited source prints; the others are listed for the reviewer (``docs/review/
matching-review-pack.md``) and explained in ``docs/validation/MATCHING-CROSSCHECK.md``.
"""

from collections.abc import Mapping
from datetime import date
from decimal import Decimal
from enum import StrEnum
from typing import Final, Literal

from pydantic import BaseModel, ConfigDict, Field

from astrologer.astrology.chart import Chart, Nakshatra, ZodiacSign
from astrologer.astrology.ephemeris import CelestialBody

ASHTAKOOT_VERSION: Final = "ashtakoot-v1"
MAX_TOTAL: Final = 36.0

_SIGNS: Final = tuple(ZodiacSign)
_NAKSHATRAS: Final = tuple(Nakshatra)


class MatchSide(StrEnum):
    """The two sides the traditional tables are written for."""

    BRIDE = "bride"
    GROOM = "groom"


class Koota(StrEnum):
    VARNA = "varna"
    VASHYA = "vashya"
    TARA = "tara"
    YONI = "yoni"
    GRAHA_MAITRI = "graha_maitri"
    GANA = "gana"
    BHAKOOT = "bhakoot"
    NADI = "nadi"


KOOTA_NAMES: Final[dict[Koota, str]] = {
    Koota.VARNA: "Varna",
    Koota.VASHYA: "Vashya",
    Koota.TARA: "Tara",
    Koota.YONI: "Yoni",
    Koota.GRAHA_MAITRI: "Graha Maitri",
    Koota.GANA: "Gana",
    Koota.BHAKOOT: "Bhakoot",
    Koota.NADI: "Nadi",
}
MAX_POINTS: Final[dict[Koota, float]] = {
    Koota.VARNA: 1,
    Koota.VASHYA: 2,
    Koota.TARA: 3,
    Koota.YONI: 4,
    Koota.GRAHA_MAITRI: 5,
    Koota.GANA: 6,
    Koota.BHAKOOT: 7,
    Koota.NADI: 8,
}
# One neutral line each: what the koota compares (shown with its points).  What a koota is read to
# mean is interpretation, DRAFT for the reviewer.
COMPARES: Final[dict[Koota, str]] = {
    Koota.VARNA: "Compares the varna groups of the two Moon signs.",
    Koota.VASHYA: "Compares the vashya groups of the two Moon signs.",
    Koota.TARA: "Counts the nakshatras from each Moon to the other, both ways.",
    Koota.YONI: "Compares the animal symbols (yoni) of the two Moon nakshatras.",
    Koota.GRAHA_MAITRI: "Compares the natural relationship of the two Moon-sign lords.",
    Koota.GANA: "Compares the gana groups of the two Moon nakshatras.",
    Koota.BHAKOOT: "Compares how far apart the two Moon signs are, counted both ways.",
    Koota.NADI: "Compares the nadi groups of the two Moon nakshatras.",
}


# --- sources ----------------------------------------------------------------------------------


class TableSource(BaseModel):
    """A published table this module implements, as read in NEXT-MATCHING-01."""

    model_config = ConfigDict(frozen=True)

    source_id: str
    title: str
    url: str
    accessed_on: date
    cites: str = Field(description="What the page itself cites for the table, as printed.")
    note: str = ""


_ACCESSED: Final = date(2026, 12, 13)
_OJ: Final = "https://www.onlinejyotish.com/articles/marriage-matching/english/"
TABLE_SOURCES: Final[dict[str, TableSource]] = {
    source.source_id: source
    for source in (
        TableSource(
            source_id="onlinejyotish.varna",
            title="Varna Koota Analysis (OnlineJyotish)",
            url=f"{_OJ}varna-kootam.php",
            accessed_on=_ACCESSED,
            cites=(
                "A Sanskrit verse numbered 22 (द्विजा झषालिकर्कटास्ततो …); no text named on the page."
            ),
            note="Moon-sign varnas and the bride-by-groom grid, as printed.",
        ),
        TableSource(
            source_id="onlinejyotish.vashya",
            title="Vashya Koota Analysis (OnlineJyotish)",
            url=f"{_OJ}vashya-kootam.php",
            accessed_on=_ACCESSED,
            cites="A Sanskrit verse numbered 23 (हित्वा मृगेन्द्रं …); no text named on the page.",
            note=(
                "Groups and the bride-by-groom grid as printed. The page splits Sagittarius and "
                "Capricorn by halves without a degree; JyotAI splits each at 15 degrees."
            ),
        ),
        TableSource(
            source_id="onlinejyotish.tara",
            title="Tara Koota Analysis (OnlineJyotish)",
            url=f"{_OJ}tara-kootam.php",
            accessed_on=_ACCESSED,
            cites="A Sanskrit verse numbered 24 (कन्यर्धा द्वरभं …); no text named on the page.",
            note=(
                "Count both ways, divide by 9; a remainder of 3, 5 or 7 scores nothing. The "
                "page's 9-by-9 grid gives 3, 1.5 or 0; JyotAI counts inclusively (a Moon's own "
                "nakshatra is 1), as the second source states."
            ),
        ),
        TableSource(
            source_id="saravali.dina",
            title="Dina Koota (Saravali, the Maitreya software's tables)",
            url="https://saravali.github.io/astrology/koota_dina.html",
            accessed_on=_ACCESSED,
            cites="The Maitreya software's implementation; no classical text named.",
            note="Same rule as the first source: 1.5 points for each direction whose remainder "
            "is not 3, 5 or 7.",
        ),
        TableSource(
            source_id="onlinejyotish.yoni",
            title="Yoni Koota Analysis (OnlineJyotish)",
            url=f"{_OJ}yoni-kootam.php",
            accessed_on=_ACCESSED,
            cites=(
                "Verses numbered 25 and 26; the page names Muhurta Chintamani for verse 26 "
                "(परस्परमहावैरं भयोन्योस्त्यजेत्)."
            ),
            note=(
                "Nakshatra animals, the 4/3/2/1/0 levels and the seven pairs scored 0. The page "
                "prints no full 14-by-14 grid."
            ),
        ),
        TableSource(
            source_id="saravali.yoni",
            title="Yoni Koota (Saravali, the Maitreya software's tables)",
            url="https://saravali.github.io/astrology/koota_yoni.html",
            accessed_on=_ACCESSED,
            cites="The Maitreya software's implementation; no classical text named.",
            note=(
                "The full 14-by-14 grid. Two cells differ from their mirror (Horse and Deer: 3 and "
                "1; Buffalo and Lion: 1 and 2); JyotAI uses the symmetric reading another "
                "published grid prints (aaps.space), 3 and 1."
            ),
        ),
        TableSource(
            source_id="aaps.yoni",
            title="Yoni matching chart (aaps.space)",
            url="https://aaps.space/blog/yoni-matching-chart/",
            accessed_on=_ACCESSED,
            cites="No classical text named.",
            note="Equal to the Saravali grid in 194 of 196 cells; symmetric.",
        ),
        TableSource(
            source_id="onlinejyotish.graha_maitri",
            title="Graha Maitri Koota Analysis (OnlineJyotish)",
            url=f"{_OJ}graha-maitri-kootam.php",
            accessed_on=_ACCESSED,
            cites=(
                "Sanskrit verses numbered 27 and 28 on natural planetary relationships "
                "(मित्राणि द्युमणेः …); no text named on the page."
            ),
            note="The 7-by-7 bride-by-groom grid, as printed.",
        ),
        TableSource(
            source_id="onlinejyotish.gana",
            title="Gana Koota Analysis (OnlineJyotish)",
            url=f"{_OJ}gana-kootam.php",
            accessed_on=_ACCESSED,
            cites="A Sanskrit verse numbered 29 (रक्षोनरामरगणाः …); no text named on the page.",
            note="Nakshatra ganas and the bride-by-groom grid, as printed.",
        ),
        TableSource(
            source_id="saravali.gana",
            title="Gana Koota (Saravali, the Maitreya software's tables)",
            url="https://saravali.github.io/astrology/koota_gana.html",
            accessed_on=_ACCESSED,
            cites="The Maitreya software's implementation; no classical text named.",
            note="The same bride-by-groom grid as the first source.",
        ),
        TableSource(
            source_id="onlinejyotish.bhakoota",
            title="Bhakoota Analysis (OnlineJyotish)",
            url=f"{_OJ}bhakoota-kootam.php",
            accessed_on=_ACCESSED,
            cites=(
                "A Sanskrit verse numbered 31 naming the 6/8, 5/9 and 2/12 positions; no text "
                "named for it on the page."
            ),
            note="Maximum 7; the page prints no scoring table.",
        ),
        TableSource(
            source_id="saravali.rasi",
            title="Rasi Koota (Saravali, the Maitreya software's tables)",
            url="https://saravali.github.io/astrology/koota_rasi.html",
            accessed_on=_ACCESSED,
            cites="The Maitreya software's implementation; no classical text named.",
            note="0 points for the 2/12, 5/9 and 6/8 positions, else 7.",
        ),
        TableSource(
            source_id="onlinejyotish.nadi",
            title="Nadi Koota Analysis (OnlineJyotish)",
            url=f"{_OJ}nadi-kootam.php",
            accessed_on=_ACCESSED,
            cites=(
                "A Sanskrit verse numbered 34; the page names Muhurta Chintamani for it "
                "(ज्येष्ठार्यम्णे शनीहराधिपभयुगयुगं …)."
            ),
            note="Nakshatra nadis; the same nadi 0, different nadis 8.",
        ),
    )
}
KOOTA_SOURCES: Final[dict[Koota, tuple[str, ...]]] = {
    Koota.VARNA: ("onlinejyotish.varna",),
    Koota.VASHYA: ("onlinejyotish.vashya",),
    Koota.TARA: ("onlinejyotish.tara", "saravali.dina"),
    Koota.YONI: ("onlinejyotish.yoni", "saravali.yoni", "aaps.yoni"),
    Koota.GRAHA_MAITRI: ("onlinejyotish.graha_maitri",),
    Koota.GANA: ("onlinejyotish.gana", "saravali.gana"),
    Koota.BHAKOOT: ("onlinejyotish.bhakoota", "saravali.rasi"),
    Koota.NADI: ("onlinejyotish.nadi",),
}


# --- tables -------------------------------------------------------------------------------------

S = ZodiacSign
N = Nakshatra

# Varna (onlinejyotish.varna): Moon sign to varna, in the table's order.
VARNAS: Final = ("brahmin", "kshatriya", "vaishya", "shudra")
VARNA_OF_SIGN: Final[dict[ZodiacSign, str]] = {
    **dict.fromkeys((S.CANCER, S.SCORPIO, S.PISCES), "brahmin"),
    **dict.fromkeys((S.ARIES, S.LEO, S.SAGITTARIUS), "kshatriya"),
    **dict.fromkeys((S.TAURUS, S.VIRGO, S.CAPRICORN), "vaishya"),
    **dict.fromkeys((S.GEMINI, S.LIBRA, S.AQUARIUS), "shudra"),
}
# Rows the bride's varna, columns the groom's (as printed: 1 when the groom's is the same or
# comes before it in the order above).
VARNA_POINTS: Final[dict[str, dict[str, float]]] = {
    "brahmin": {"brahmin": 1, "kshatriya": 0, "vaishya": 0, "shudra": 0},
    "kshatriya": {"brahmin": 1, "kshatriya": 1, "vaishya": 0, "shudra": 0},
    "vaishya": {"brahmin": 1, "kshatriya": 1, "vaishya": 1, "shudra": 0},
    "shudra": {"brahmin": 1, "kshatriya": 1, "vaishya": 1, "shudra": 1},
}

# Vashya (onlinejyotish.vashya).  Sagittarius: first half Nara, latter half Chatushpada;
# Capricorn: first half Chatushpada, latter half Jalachara (split at 15 degrees).
VASHYA_GROUPS: Final = ("chatushpada", "nara", "jalachara", "vanachara", "keeta")
VASHYA_SPLIT_DEGREE: Final = Decimal("15")
_VASHYA_OF_SIGN: Final[dict[ZodiacSign, str | tuple[str, str]]] = {
    S.ARIES: "chatushpada",
    S.TAURUS: "chatushpada",
    S.GEMINI: "nara",
    S.CANCER: "jalachara",
    S.LEO: "vanachara",
    S.VIRGO: "nara",
    S.LIBRA: "nara",
    S.SCORPIO: "keeta",
    S.SAGITTARIUS: ("nara", "chatushpada"),
    S.CAPRICORN: ("chatushpada", "jalachara"),
    S.AQUARIUS: "nara",
    S.PISCES: "jalachara",
}
# Rows the bride's group, columns the groom's, as printed.
VASHYA_POINTS: Final[dict[str, dict[str, float]]] = {
    "chatushpada": {"chatushpada": 2, "nara": 1, "jalachara": 1, "vanachara": 0, "keeta": 1},
    "nara": {"chatushpada": 1, "nara": 2, "jalachara": 0.5, "vanachara": 0, "keeta": 1},
    "jalachara": {"chatushpada": 1, "nara": 0.5, "jalachara": 2, "vanachara": 1, "keeta": 1},
    "vanachara": {"chatushpada": 0, "nara": 0, "jalachara": 1, "vanachara": 2, "keeta": 0},
    "keeta": {"chatushpada": 1, "nara": 0, "jalachara": 1, "vanachara": 0, "keeta": 2},
}

# Tara (onlinejyotish.tara, saravali.dina): remainders that score nothing.
TARA_UNFAVOURABLE: Final = frozenset({3, 5, 7})
TARA_POINTS_PER_DIRECTION: Final = 1.5

# Yoni: nakshatra to animal (onlinejyotish.yoni; Saravali's list is the same).
YONI_ANIMALS: Final = (
    "horse",
    "elephant",
    "sheep",
    "serpent",
    "dog",
    "cat",
    "rat",
    "cow",
    "buffalo",
    "tiger",
    "deer",
    "monkey",
    "mongoose",
    "lion",
)
YONI_OF_NAKSHATRA: Final[dict[Nakshatra, str]] = {
    **dict.fromkeys((N.ASHWINI, N.SHATABHISHA), "horse"),
    **dict.fromkeys((N.BHARANI, N.REVATI), "elephant"),
    **dict.fromkeys((N.PUSHYA, N.KRITTIKA), "sheep"),
    **dict.fromkeys((N.ROHINI, N.MRIGASHIRSHA), "serpent"),
    **dict.fromkeys((N.MULA, N.ARDRA), "dog"),
    **dict.fromkeys((N.ASHLESHA, N.PUNARVASU), "cat"),
    **dict.fromkeys((N.MAGHA, N.PURVA_PHALGUNI), "rat"),
    **dict.fromkeys((N.UTTARA_PHALGUNI, N.UTTARA_BHADRAPADA), "cow"),
    **dict.fromkeys((N.SWATI, N.HASTA), "buffalo"),
    **dict.fromkeys((N.VISHAKHA, N.CHITRA), "tiger"),
    **dict.fromkeys((N.JYESHTHA, N.ANURADHA), "deer"),
    **dict.fromkeys((N.SHRAVANA, N.PURVA_ASHADHA), "monkey"),
    N.UTTARA_ASHADHA: "mongoose",
    **dict.fromkeys((N.DHANISHTHA, N.PURVA_BHADRAPADA), "lion"),
}
# saravali.yoni, rows as printed (rows the bride's animal, in YONI_ANIMALS order); the two cells
# that differ from their mirror are read as aaps.yoni prints them (Deer-Horse 3, Lion-Buffalo 1),
# so the grid is symmetric.
_YONI_ROWS: Final = (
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
    "3 2 2 2 0 3 2 3 2 1 4 2 2 1",
    "3 3 0 2 2 3 2 2 2 1 2 4 3 2",
    "2 2 3 0 1 2 1 2 2 2 2 3 4 2",
    "1 0 1 2 1 1 2 1 1 1 1 2 2 4",
)
YONI_POINTS: Final[dict[str, dict[str, float]]] = {
    row_animal: {
        column_animal: float(value)
        for column_animal, value in zip(YONI_ANIMALS, row.split(), strict=True)
    }
    for row_animal, row in zip(YONI_ANIMALS, _YONI_ROWS, strict=True)
}
# The seven pairs onlinejyotish.yoni lists at 0 (Mahavaira).
YONI_ZERO_PAIRS: Final = frozenset(
    frozenset(pair)
    for pair in (
        ("horse", "buffalo"),
        ("elephant", "lion"),
        ("sheep", "monkey"),
        ("serpent", "mongoose"),
        ("dog", "deer"),
        ("cat", "rat"),
        ("cow", "tiger"),
    )
)

# Graha Maitri (onlinejyotish.graha_maitri): Moon-sign lords, and the grid (rows the bride's lord).
SIGN_LORD: Final[dict[ZodiacSign, CelestialBody]] = {
    S.ARIES: CelestialBody.MARS,
    S.TAURUS: CelestialBody.VENUS,
    S.GEMINI: CelestialBody.MERCURY,
    S.CANCER: CelestialBody.MOON,
    S.LEO: CelestialBody.SUN,
    S.VIRGO: CelestialBody.MERCURY,
    S.LIBRA: CelestialBody.VENUS,
    S.SCORPIO: CelestialBody.MARS,
    S.SAGITTARIUS: CelestialBody.JUPITER,
    S.CAPRICORN: CelestialBody.SATURN,
    S.AQUARIUS: CelestialBody.SATURN,
    S.PISCES: CelestialBody.JUPITER,
}
_MAITRI_ORDER: Final = (
    CelestialBody.SUN,
    CelestialBody.MOON,
    CelestialBody.MARS,
    CelestialBody.MERCURY,
    CelestialBody.JUPITER,
    CelestialBody.VENUS,
    CelestialBody.SATURN,
)
_MAITRI_ROWS: Final = (
    "5 5 5 4 5 0 0",
    "5 5 4 1 4 0.5 0.5",
    "5 4 5 0.5 5 3 0.5",
    "4 1 0.5 5 0.5 5 4",
    "5 4 5 0.5 5 0.5 3",
    "0 0.5 3 5 0.5 5 5",
    "0 0.5 0.5 4 3 5 5",
)
GRAHA_MAITRI_POINTS: Final[dict[CelestialBody, dict[CelestialBody, float]]] = {
    row_lord: {
        column_lord: float(value)
        for column_lord, value in zip(_MAITRI_ORDER, row.split(), strict=True)
    }
    for row_lord, row in zip(_MAITRI_ORDER, _MAITRI_ROWS, strict=True)
}

# Gana (onlinejyotish.gana, saravali.gana): nakshatra to gana, and the grid (rows the bride's).
GANAS: Final = ("deva", "manushya", "rakshasa")
GANA_OF_NAKSHATRA: Final[dict[Nakshatra, str]] = {
    **dict.fromkeys(
        (
            N.ASHWINI,
            N.MRIGASHIRSHA,
            N.PUNARVASU,
            N.PUSHYA,
            N.HASTA,
            N.SWATI,
            N.ANURADHA,
            N.SHRAVANA,
            N.REVATI,
        ),
        "deva",
    ),
    **dict.fromkeys(
        (
            N.BHARANI,
            N.ROHINI,
            N.ARDRA,
            N.PURVA_PHALGUNI,
            N.UTTARA_PHALGUNI,
            N.PURVA_ASHADHA,
            N.UTTARA_ASHADHA,
            N.PURVA_BHADRAPADA,
            N.UTTARA_BHADRAPADA,
        ),
        "manushya",
    ),
    **dict.fromkeys(
        (
            N.KRITTIKA,
            N.ASHLESHA,
            N.MAGHA,
            N.CHITRA,
            N.VISHAKHA,
            N.JYESHTHA,
            N.MULA,
            N.DHANISHTHA,
            N.SHATABHISHA,
        ),
        "rakshasa",
    ),
}
GANA_POINTS: Final[dict[str, dict[str, float]]] = {
    "deva": {"deva": 6, "manushya": 6, "rakshasa": 0},
    "manushya": {"deva": 5, "manushya": 6, "rakshasa": 0},
    "rakshasa": {"deva": 1, "manushya": 0, "rakshasa": 6},
}

# Bhakoot (onlinejyotish.bhakoota, saravali.rasi): the sign positions that score 0.
BHAKOOT_ZERO_POSITIONS: Final = frozenset(
    {frozenset({2, 12}), frozenset({5, 9}), frozenset({6, 8})}
)
BHAKOOT_FULL: Final = 7.0

# Nadi (onlinejyotish.nadi): nakshatra to nadi.
NADIS: Final = ("adi", "madhya", "antya")
NADI_OF_NAKSHATRA: Final[dict[Nakshatra, str]] = {
    **dict.fromkeys(
        (
            N.ASHWINI,
            N.ARDRA,
            N.PUNARVASU,
            N.UTTARA_PHALGUNI,
            N.HASTA,
            N.JYESHTHA,
            N.MULA,
            N.SHATABHISHA,
            N.PURVA_BHADRAPADA,
        ),
        "adi",
    ),
    **dict.fromkeys(
        (
            N.BHARANI,
            N.MRIGASHIRSHA,
            N.PUSHYA,
            N.PURVA_PHALGUNI,
            N.CHITRA,
            N.ANURADHA,
            N.PURVA_ASHADHA,
            N.DHANISHTHA,
            N.UTTARA_BHADRAPADA,
        ),
        "madhya",
    ),
    **dict.fromkeys(
        (
            N.KRITTIKA,
            N.ROHINI,
            N.ASHLESHA,
            N.MAGHA,
            N.SWATI,
            N.VISHAKHA,
            N.UTTARA_ASHADHA,
            N.SHRAVANA,
            N.REVATI,
        ),
        "antya",
    ),
}
NADI_DIFFERENT: Final = 8.0


# --- results ----------------------------------------------------------------------------------


class MoonFacts(BaseModel):
    """The calculated D1 Moon the kootas read."""

    model_config = ConfigDict(frozen=True)

    sign: ZodiacSign
    degree_in_sign: Decimal
    nakshatra: Nakshatra
    pada: int = Field(ge=1, le=4)


class KootaResult(BaseModel):
    """One koota: its points from the table and the values it was read from."""

    model_config = ConfigDict(frozen=True)

    koota: Koota
    name: str
    max_points: float
    points: float
    compares: str
    bride_value: str
    groom_value: str
    # Tara and Bhakoot: the two counts (bride's side to groom's, then back); Tara: each remainder.
    counts: tuple[int, int] | None = None
    remainders: tuple[int, int] | None = None
    source_ids: tuple[str, ...]


class AshtakootResult(BaseModel):
    """The eight kootas and their total out of 36.  No exception is applied to any koota."""

    model_config = ConfigDict(frozen=True)

    version: Literal["ashtakoot-v1"] = ASHTAKOOT_VERSION
    bride: MoonFacts
    groom: MoonFacts
    kootas: tuple[KootaResult, ...]
    total: float
    max_total: float = MAX_TOTAL
    exceptions_applied: Literal[False] = False


class MarsPlacement(BaseModel):
    """Calculated facts only: the sign Mars occupies and its house counted, as whole signs, from
    the Lagna, the Moon and Venus (the counting sign is the 1st)."""

    model_config = ConfigDict(frozen=True)

    mars_sign: ZodiacSign
    from_lagna: int = Field(ge=1, le=12)
    from_moon: int = Field(ge=1, le=12)
    from_venus: int = Field(ge=1, le=12)


# --- calculation ------------------------------------------------------------------------------


def moon_facts(chart: Chart) -> MoonFacts:
    moon = next(planet for planet in chart.planets if planet.body == CelestialBody.MOON)
    return MoonFacts(
        sign=moon.sign,
        degree_in_sign=moon.degree_in_sign,
        nakshatra=moon.nakshatra.nakshatra,
        pada=moon.nakshatra.pada,
    )


def house_from(reference: ZodiacSign, sign: ZodiacSign) -> int:
    """The whole-sign house of ``sign`` counted from ``reference`` (``reference`` itself is 1)."""
    return (_SIGNS.index(sign) - _SIGNS.index(reference)) % 12 + 1


def nakshatra_count(start: Nakshatra, end: Nakshatra) -> int:
    """Counting nakshatras from ``start`` to ``end``, ``start`` being 1 (inclusive)."""
    return (_NAKSHATRAS.index(end) - _NAKSHATRAS.index(start)) % 27 + 1


def vashya_group(moon: MoonFacts) -> str:
    group = _VASHYA_OF_SIGN[moon.sign]
    if isinstance(group, str):
        return group
    return group[0] if moon.degree_in_sign < VASHYA_SPLIT_DEGREE else group[1]


def mars_placement(chart: Chart) -> MarsPlacement:
    by_body = {planet.body: planet for planet in chart.planets}
    mars = by_body[CelestialBody.MARS]
    return MarsPlacement(
        mars_sign=mars.sign,
        from_lagna=house_from(chart.ascendant.sign, mars.sign),
        from_moon=house_from(by_body[CelestialBody.MOON].sign, mars.sign),
        from_venus=house_from(by_body[CelestialBody.VENUS].sign, mars.sign),
    )


def _koota(koota: Koota, points: float, bride: str, groom: str, **extra: object) -> KootaResult:
    return KootaResult.model_validate(
        {
            "koota": koota,
            "name": KOOTA_NAMES[koota],
            "max_points": MAX_POINTS[koota],
            "points": points,
            "compares": COMPARES[koota],
            "bride_value": bride,
            "groom_value": groom,
            "source_ids": KOOTA_SOURCES[koota],
            **extra,
        }
    )


def ashtakoot(bride: MoonFacts, groom: MoonFacts) -> AshtakootResult:
    """The eight kootas for a bride's-side Moon and a groom's-side Moon."""
    varna = (VARNA_OF_SIGN[bride.sign], VARNA_OF_SIGN[groom.sign])
    vashya = (vashya_group(bride), vashya_group(groom))
    tara_counts = (
        nakshatra_count(bride.nakshatra, groom.nakshatra),
        nakshatra_count(groom.nakshatra, bride.nakshatra),
    )
    remainders = (tara_counts[0] % 9 or 9, tara_counts[1] % 9 or 9)
    yoni = (YONI_OF_NAKSHATRA[bride.nakshatra], YONI_OF_NAKSHATRA[groom.nakshatra])
    lords = (SIGN_LORD[bride.sign], SIGN_LORD[groom.sign])
    gana = (GANA_OF_NAKSHATRA[bride.nakshatra], GANA_OF_NAKSHATRA[groom.nakshatra])
    positions = (house_from(bride.sign, groom.sign), house_from(groom.sign, bride.sign))
    nadi = (NADI_OF_NAKSHATRA[bride.nakshatra], NADI_OF_NAKSHATRA[groom.nakshatra])
    kootas = (
        _koota(Koota.VARNA, VARNA_POINTS[varna[0]][varna[1]], *varna),
        _koota(Koota.VASHYA, VASHYA_POINTS[vashya[0]][vashya[1]], *vashya),
        _koota(
            Koota.TARA,
            TARA_POINTS_PER_DIRECTION * sum(r not in TARA_UNFAVOURABLE for r in remainders),
            bride.nakshatra.value,
            groom.nakshatra.value,
            counts=tara_counts,
            remainders=remainders,
        ),
        _koota(Koota.YONI, YONI_POINTS[yoni[0]][yoni[1]], *yoni),
        _koota(
            Koota.GRAHA_MAITRI,
            GRAHA_MAITRI_POINTS[lords[0]][lords[1]],
            lords[0].value,
            lords[1].value,
        ),
        _koota(Koota.GANA, GANA_POINTS[gana[0]][gana[1]], *gana),
        _koota(
            Koota.BHAKOOT,
            0.0 if frozenset(positions) in BHAKOOT_ZERO_POSITIONS else BHAKOOT_FULL,
            bride.sign.value,
            groom.sign.value,
            counts=positions,
        ),
        _koota(Koota.NADI, 0.0 if nadi[0] == nadi[1] else NADI_DIFFERENT, *nadi),
    )
    return AshtakootResult(
        bride=bride,
        groom=groom,
        kootas=kootas,
        total=sum(item.points for item in kootas),
    )


def sides(first_side: MatchSide) -> Mapping[MatchSide, Literal["first", "second"]]:
    """Which chart (the first, the reader's own; the second, the other person's) takes each side."""
    if first_side == MatchSide.BRIDE:
        return {MatchSide.BRIDE: "first", MatchSide.GROOM: "second"}
    return {MatchSide.BRIDE: "second", MatchSide.GROOM: "first"}
