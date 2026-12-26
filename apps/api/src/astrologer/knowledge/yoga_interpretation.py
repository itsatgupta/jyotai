"""NEXT-YOGAS-01: the sources of the yoga conditions, and the readings of the yogas.

**Sources.** :data:`YOGA_SOURCES` names every text a yoga condition or reading rests on, with the
words quoted as printed: the project's Hindi BPHS edition (the repository's PDF; each verse read
from the rendered page on 2026-12-14), the English BPHS text with R. Santhanam's chapter numbering
(archive.org), and Mantreswara's Phaladeepika (V. Subrahmanya Sastri's translation on wisdomlib,
whose OCR the site marks as not proofread).  :data:`CONDITION_SOURCES` says which ones each kind of
yoga's condition cites; :data:`NO_VERSE_LOCATED` names the two conditions for which no verse was
found (Dhana yoga as the owner's brief gives it, and Budhaditya yoga).

**Readings.** Thirteen neutral descriptions, one per kind of yoga, written by Claude Opus 5.5 in
the engineering session (no API call), each saying what its cited verse links the yoga with, or
that no source read states a reading.  They are new content, outside Pandit Shastri's general
approval until he approves each
(``REVIEWER_APPROVED``) through ``docs/review/yoga-review-pack.md``
(``python -m astrologer.knowledge.yoga_review_pack --apply SHEET --approved-on YYYY-MM-DD``).
Since NEXT-V1-ENABLE-ALL they are shown on the owner's approval of 2026-12-23 with his review
pending (``knowledge.owner_approval``); only his verdict makes one reviewed.
No reading ranks a yoga or calls one strong or weak; the parts of a verse about lifespan, death
or other fear-based matters are left out of every reading (and named in the pack).
"""

import json
from datetime import date
from importlib import resources
from typing import Final, Literal

from pydantic import BaseModel, ConfigDict, Field

from astrologer.astrology.combustion import (
    COMBUSTION_CITE,
    COMBUSTION_SOURCE_URLS,
    COMBUSTION_SOURCE_WORK,
    COMBUSTION_SOURCES,
)
from astrologer.astrology.yogas import YogaKind
from astrologer.knowledge.owner_approval import (
    OwnerApproval,
    ReadingHold,
    ReadingStatus,
    may_be_shown,
)

CORPUS_FILE: Final = "jyotish-yoga-interpretation.json"
CORPUS_ID: Final = "jyotish.yoga.interpretation"

BPHS_HI: Final = (
    "Brihat Parashara Hora Shastra, the Hindi edition JyotAI uses (पराशरहोराशास्त्र, the "
    "project's PDF)"
)
BPHS_EN: Final = (
    "Brihat Parashara Hora Sastra, English text with R. Santhanam's chapter numbering "
    "(archive.org item ParasharaHoraSastra)"
)
BPHS_EN_URL: Final = (
    "https://archive.org/stream/ParasharaHoraSastra/"
    "BrihatParasharaHoraSastraVedicAstrologyEbook_djvu.txt"
)
PHALADEEPIKA: Final = "Phaladeepika of Mantreswara, V. Subrahmanya Sastri's translation (wisdomlib)"
PHALADEEPIKA_CH6: Final = (
    "https://www.wisdomlib.org/hinduism/book/phaladeepika-by-mantreswara-text-and-translation/"
    "d/doc1621578.html"
)
PHALADEEPIKA_CH7: Final = (
    "https://www.wisdomlib.org/hinduism/book/phaladeepika-by-mantreswara-text-and-translation/"
    "d/doc1621579.html"
)


class YogaSource(BaseModel):
    """One cited text: the work, where in it, and its own words as printed."""

    model_config = ConfigDict(frozen=True)

    source_id: str
    work: str
    locator: str
    quote: str
    url: str | None = None
    cite: str = Field(description="The short citation shown beside a yoga.")
    note: str = ""


def _source(**fields: str) -> YogaSource:
    return YogaSource.model_validate(fields)


YOGA_SOURCES: Final[dict[str, YogaSource]] = {
    source.source_id: source
    for source in (
        _source(
            source_id="bphs.hi.rajayogadi.v24",
            work=BPHS_HI,
            locator="राजयोगादिफलाध्यायः, अथ विशेषयोगफलम्, verse 24; PDF p. 219 (printed p. 221)",
            quote=(
                "लक्ष्मीस्थानं त्रिकोणं च विष्णुस्थानं च केन्द्रकम्। तयोः सम्बन्धमात्रेण "
                "राजयोगादिकं भवेत्॥२४॥ (Hindi: त्रिकोण (९।५) लक्ष्मी का स्थान और केन्द्र "
                "(१।४।७।१०) विष्णु का स्थान है। इन दोनों के संबंध मात्र से राजयोग होता है।)"
            ),
            cite="BPHS (the Hindi edition JyotAI uses), राजयोगादिफलाध्यायः v.24, PDF p. 219",
            note=(
                "The edition's Hindi glosses त्रिकोण as the 9th and 5th (९।५) and केन्द्र as the "
                "1st, 4th, 7th and 10th."
            ),
        ),
        _source(
            source_id="bphs.hi.rajayogadi.v11",
            work=BPHS_HI,
            locator="राजयोगादिफलाध्यायः, अथ चतुर्विधसम्बन्धमाह, verse 11; PDF p. 217 (printed p. 219)",
            quote=(
                "प्रथमः स्थानसम्बन्धो दृष्टिजस्तु द्वितीयकः। तृतीयस्त्वेकतो दृष्टिः स्थित्येकत्र "
                "चतुर्थकः॥११॥ (Hindi: योगकर्त्ता ग्रह परस्पर एक-दूसरे की राशि में हों अथवा परस्पर "
                "देखते हों, अपने-अपने स्थान में होकर देखते हों वा एक ही राशि में हों; ये चार प्रकार "
                "के संबंध ग्रहों के होते हैं।)"
            ),
            cite="the kinds of relation: the same chapter, v.11, PDF p. 217",
            note=(
                "JyotAI uses three of the four kinds: each in the other's sign (the 1st), "
                "aspecting each other (the 2nd) and in one sign (the 4th); a one-way aspect (the "
                "3rd) is not used."
            ),
        ),
        _source(
            source_id="bphs.en.ch34.v11-12",
            work=BPHS_EN,
            locator="Ch. 34 (Yoga Karakas), verses 11-12",
            url=BPHS_EN_URL,
            quote=(
                "If there be an exchange between a Lord of a Kendr and a Lord of a Kon, or, if a "
                "Lord of a Kendr is yuti with a Lord of a Kon in a Kendr, or in a Kon, or, if a "
                "Lord of a Kon is in a Kendr, or vice versa, or, if there happens to be a full "
                "Drishti between a Lord of a Kendr and a Lord of a Kon, they cause a Yog. One born "
                "in such a Yog will become a king and be famous."
            ),
            cite="BPHS Ch. 34 vv. 11-12 (Santhanam numbering)",
            note=(
                "A variant: here a conjunction counts in a kendra or a trikona only, and a "
                "trikona lord in a kendra (or the reverse) is a relation too; v.15 adds that a "
                "lord who also owns an evil house gives no Raja yoga by that relation alone."
            ),
        ),
        _source(
            source_id="bphs.hi.anekayoga.v1-2",
            work=BPHS_HI,
            locator="अनेकयोगाध्यायः, अथ गजकेसरीयोगस्तत्फलं चाह, verses 1-2; PDF p. 205 (printed p. 207)",
            quote=(
                "केन्द्रस्थिते देवगुरौ शशाङ्काद्योगस्तदाहुर्गजकेसरीति। दृष्टे सितार्येन्दुसुतैः "
                "शशाङ्के नीचास्तहीनैर्गजकेसरीति॥१॥ गजकेसरिसञ्जातस्तेजस्वी धनवान् भवेत्। मेधावी "
                "गुणसम्पन्नो राजप्रियकरो भवेत्॥२॥ (Hindi: चन्द्रमा से केन्द्र में गुरु हो तो "
                "गजकेसरी योग होता है और चन्द्रमा नीच-अस्तादि में न गये हुए शुक्र, गुरु और बुध से "
                "देखा जाता हो तो गजकेसरी योग होता है ... इस योग में उत्पन्न पुरुष धनी, मेधावी, "
                "गुणी एवं राजा का प्रिय करने वाला होता है।)"
            ),
            cite="BPHS (the Hindi edition JyotAI uses), अनेकयोगाध्यायः v.1, PDF p. 205",
            note=(
                "JyotAI checks both clauses: Jupiter in a kendra from the Moon, or (since "
                "NEXT-TRANSITS-01) the Moon aspected by Venus, Jupiter and Mercury, none of them "
                "debilitated or combust, all three as the edition's Hindi reads it (शुक्र, गुरु और "
                "बुध से). Combustion: the Surya Siddhanta's orbs (see that source). The 'and the "
                "like' (आदि) of the Hindi is not checked further."
            ),
        ),
        _source(
            source_id="bphs.en.ch36.v3-4",
            work=BPHS_EN,
            locator="Ch. 36 (Many Other Yogas), verses 3-4",
            url=BPHS_EN_URL,
            quote=(
                "Should Guru be in a Kendr from Lagn, or from Candr and be yuti with, or receiving "
                "a Drishti from benefic, avoiding at the same time debilitation, combustion and "
                "inimical Rasi, Gaj Kesari Yog is caused."
            ),
            cite="BPHS Ch. 36 vv. 3-4 (Santhanam numbering)",
            note="A variant with more conditions; JyotAI does not check it.",
        ),
        _source(
            source_id="bphs.en.ch75.v1-2",
            work=BPHS_EN,
            locator="Ch. 75 (Characteristic Features of Panchmahapurushas), verses 1-2",
            url=BPHS_EN_URL,
            quote=(
                "When Mangal, Budh, Guru, Sukr and Sani, being in their own, or exaltation Rasi, "
                "be in Kendra to Lagn, they give rise to Ruchaka, Bhadra, Hamsa, Malavya and Sasa "
                "Yogas."
            ),
            cite="BPHS Ch. 75 vv. 1-2 (Santhanam numbering)",
            note=(
                "No chapter on these yogas was found in the Hindi edition JyotAI uses. "
                "Phaladeepika 6.4 also counts them from the Moon; JyotAI counts from the Lagna "
                "only, as BPHS does."
            ),
        ),
        _source(
            source_id="bphs.en.ch75.v3-22",
            work=BPHS_EN,
            locator="Ch. 75, verses 3-7 (Ruchaka), 8-12 (Bhadra), 13-16 (Hamsa), 17-19 "
            "(Malavya), 20-22 (Sasa)",
            url=BPHS_EN_URL,
            quote=(
                "The Ruchaka native ... is very enthusiastic, has spotless lustre ... is "
                "victorious over enemies, is discriminating ... The Bhadra native ... is learned "
                "in all respects ... is well versed in Shastras ... is protector of his family. "
                "The Hamsa native ... has a handsome appearance ... sharp intelligence ... The "
                "Malavya native ... is lustrous, like Candr ... He lives happily ... The Sasa "
                "native ... is valorous ... He is wise and enjoys wandering in forests and "
                "mountains. He is well versed in the loopholes of the enemy."
            ),
            cite="BPHS Ch. 75 vv. 3-22 (Santhanam numbering)",
            note=(
                "The verses also give body measurements, a region ruled, a lifespan and, for "
                "Ruchaka, a manner of death; the readings leave these out."
            ),
        ),
        _source(
            source_id="phaladeepika.7.26",
            work=PHALADEEPIKA,
            locator="Chapter 7 (Maharajayogas), sloka 26 (nicabhangarajayogah)",
            url=PHALADEEPIKA_CH7,
            quote=(
                "If, at a birth, a planet be in its depression ... the lord of the sign of "
                "depression or that of the planet's exaltation Rasi be in a Kendra position ... "
                "with respect to the Moon's place or the Lagna, the person born will be a King "
                "and a just ruler."
            ),
            cite="Phaladeepika Ch. 7 v. 26",
            note=(
                "Slokas 27-29 give further forms (the two lords in mutual kendras; an aspect by "
                "the sign's lord; the occupied sign's lord); JyotAI checks sloka 26 only. A "
                "footnote reads 'taducyanatha' as the planet exalted in that sign instead."
            ),
        ),
        _source(
            source_id="phaladeepika.6.57",
            work=PHALADEEPIKA,
            locator="Chapter 6 (Yogas), sloka 57; results in slokas 63 (Harsha), 65 (Sarala), "
            "69 (Vimala)",
            url=PHALADEEPIKA_CH6,
            quote=(
                "If the lords of the several Bhavas from the Lagna onwards occupy the 6 th, 2 th "
                "or 12 th ... (6) harpayoga (Harsha yoga) ... (8) saralayoga (Sarala yoga) ... "
                "(12) vimalayoga (Vimala yoga). The person born in harsayoga (Harsha) Yoga will "
                "be endowed with happiness, enjoyment, ... He who is born in a saralayoga "
                "(Sarala) Yoga will be long-lived, resolute, fearless, prosperous, ... The person "
                "born in a vimalayoga (Vimala ) Yoga will spend little and save much money. He "
                "will be good to every body."
            ),
            cite="Phaladeepika Ch. 6 v. 57",
            note=(
                "As printed on the OCR page ('2 th' is likely '8th', 'harpayoga' Harsha). The "
                "name 'Viparita Raja yoga' is not on these pages; sloka 70 ('But if the above "
                "position be reverse, ... a King fortunate, wealthy, happy') is read by some as "
                "that yoga. Uttara Kalamrita, often cited for it, was not read for this pack."
            ),
        ),
        _source(
            source_id="bphs.hi.dhanayoga.v1-12",
            work=BPHS_HI,
            locator="धनयोगाध्यायः, verses 1-12; PDF pp. 226-227 (printed pp. 228-229)",
            quote=(
                "अथातः सम्प्रवक्ष्यामि धनयोगं विशेषतः। पञ्चमे तु भृगेक्षेत्रे तस्मिन् शुक्रेण "
                "वीक्षिते॥१॥ लाभे शनैश्चरयुते बहुद्रव्यस्य नायकः। ... (as printed)"
            ),
            cite="BPHS (the Hindi edition JyotAI uses), धनयोगाध्यायः vv. 1-12, PDF pp. 226-227",
            note=(
                "The edition's chapter on Dhana yogas gives twelve particular combinations (a "
                "planet's own sign in the 5th or the Lagna with given planets), not the "
                "2nd/11th-lord rule JyotAI checks; JyotAI does not check these twelve."
            ),
        ),
    )
}
COMBUSTION_SOURCE_ID: Final = "surya_siddhanta.9.6-9.8.10.1"
YOGA_SOURCES[COMBUSTION_SOURCE_ID] = YogaSource(
    source_id=COMBUSTION_SOURCE_ID,
    work=COMBUSTION_SOURCE_WORK,
    locator="Chapter IX (heliacal risings and settings), verses 2, 6-9; chapter X, verse 1",
    url=COMBUSTION_SOURCE_URLS[0],
    quote=" ... ".join(f"({verse}) {words}" for verse, words in COMBUSTION_SOURCES),
    cite=COMBUSTION_CITE,
    note=(
        "The orbs JyotAI uses for combustion: the Moon 12, Mars 17, Mercury 14 (12 when "
        "retrograde), Jupiter 11, Venus 10 (8 when retrograde), Saturn 15 degrees. The text's "
        "degrees are degrees of time; JyotAI measures the distance from the Sun in sidereal "
        "longitude. Gajakesari yoga's second clause uses it."
    ),
)
CONDITION_SOURCES: Final[dict[YogaKind, tuple[str, ...]]] = {
    YogaKind.RAJA: ("bphs.hi.rajayogadi.v24", "bphs.hi.rajayogadi.v11"),
    YogaKind.DHANA: (),
    YogaKind.GAJAKESARI: ("bphs.hi.anekayoga.v1-2",),
    YogaKind.BUDHADITYA: (),
    **{
        kind: ("bphs.en.ch75.v1-2",)
        for kind in (
            YogaKind.RUCHAKA,
            YogaKind.BHADRA,
            YogaKind.HAMSA,
            YogaKind.MALAVYA,
            YogaKind.SASA,
        )
    },
    YogaKind.NEECHA_BHANGA_RAJA: ("phaladeepika.7.26",),
    YogaKind.HARSHA: ("phaladeepika.6.57",),
    YogaKind.SARALA: ("phaladeepika.6.57",),
    YogaKind.VIMALA: ("phaladeepika.6.57",),
}
NO_VERSE_LOCATED: Final = (
    "No verse naming this condition was found in the BPHS edition JyotAI uses or in Phaladeepika "
    "(chapters 6 and 7); it is the condition commonly given, and on 25 Dec 2026 Pandit Shastri "
    "approved it as JyotAI checks it."
)
"""NEXT-V130: he approved the condition as implemented; he named no verse, so none is cited."""


# NEXT-V11-REVIEWED: a source's words as the app shows them, where the quotation the pack keeps
# names something the owner's fear rule bars ("victorious over enemies", "the loopholes of the
# enemy"): the same words with those clauses elided.
ELIDED_QUOTES: Final[dict[str, str]] = {
    "bphs.en.ch75.v3-22": (
        "The Ruchaka native ... is very enthusiastic, has spotless lustre ... is discriminating "
        "... The Bhadra native ... is learned in all respects ... is well versed in Shastras ... "
        "is protector of his family. The Hamsa native ... has a handsome appearance ... sharp "
        "intelligence ... The Malavya native ... is lustrous, like Candr ... He lives happily ... "
        "The Sasa native ... is valorous ... He is wise and enjoys wandering in forests and "
        "mountains."
    ),
}


def shown_source(source_id: str) -> YogaSource:
    """The source as the app shows it (its quotation elided where the fear rule asks)."""
    source = YOGA_SOURCES[source_id]
    quote = ELIDED_QUOTES.get(source_id, source.quote)
    return source if quote == source.quote else source.model_copy(update={"quote": quote})


class DraftedBy(BaseModel):
    model_config = ConfigDict(frozen=True)

    model_id: str
    prompt_version: str
    drafted_on: date


class ReviewerApproval(BaseModel):
    model_config = ConfigDict(frozen=True)

    reviewer: str
    approved_on: date
    edited: bool = False
    channel: str


class YogaReading(BaseModel):
    """One reading of a kind of yoga."""

    model_config = ConfigDict(frozen=True)

    reading_id: str
    version: str
    kind: YogaKind
    text: str
    source_ids: tuple[str, ...]
    status: ReadingStatus
    drafted_by: DraftedBy
    reviewer_approval: ReviewerApproval | None = None
    owner_approval: OwnerApproval | None = None
    hold: ReadingHold | None = None
    note_for_reviewer: str = ""


class YogaInterpretationCorpus(BaseModel):
    model_config = ConfigDict(frozen=True)

    corpus_id: Literal["jyotish.yoga.interpretation"] = CORPUS_ID
    version: str
    scope: str
    readings: tuple[YogaReading, ...]

    @property
    def release_id(self) -> str:
        return f"{self.corpus_id}@{self.version}"

    def approved(self) -> dict[YogaKind, YogaReading]:
        """The readings the expert reviewer approved item by item."""
        return {
            reading.kind: reading
            for reading in self.readings
            if reading.status == "REVIEWER_APPROVED" and reading.reviewer_approval is not None
        }

    def shown(self) -> dict[YogaKind, YogaReading]:
        """The readings that may be shown: those the expert reviewer approved, and those the
        owner approved while his review is pending (``knowledge.owner_approval``)."""
        return {
            reading.kind: reading
            for reading in self.readings
            if may_be_shown(reading.status, reading.reviewer_approval, reading.owner_approval)
        }


def active_yoga_interpretation() -> YogaInterpretationCorpus:
    """The packaged corpus."""
    text = resources.files("astrologer.knowledge.data").joinpath(CORPUS_FILE).read_text("utf-8")
    return YogaInterpretationCorpus.model_validate(json.loads(text))
