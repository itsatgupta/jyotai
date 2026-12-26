"""NEXT-VARGAS-01: the sources and the readings of the divisional charts D2, D4, D7 and D24.

**Sources.** :data:`VARGA_SOURCES` quotes the project's Hindi edition of BPHS (the PDF), read from
the rendered page images on 2026-12-20:

* षोडशवर्गाध्यायः (the sixteen vargas; the colophon after its वर्गभेद section calls it the fifth
  chapter, पञ्चमः), the method of each varga JyotAI calculates: the Hora, vv. 4-5 (PDF p. 45,
  printed 47; its table on PDF p. 46); the Chaturthamsha, v.8 (PDF pp. 46-47; table p. 47); the
  Saptamsha, v.9 (PDF p. 47; table p. 48); the Chaturvimshamsha or Siddhamsha, vv. 21-22 (PDF
  pp. 54-55; table pp. 55-56).
* षोडशवर्गविवेकाध्यायः (what each varga is examined for), vv. 1, 2 and 5 (PDF pp. 67-68, printed
  69-70): the Hora for wealth (सम्पद्), the Chaturthamsha for fortune (भाग्य), the Saptamsha for
  children and grandchildren (पुत्रपौत्रादि), the Chaturvimshamsha for learning (विद्या).

The method verses are shown on the chart page with each divisional chart.  The verses of the
second chapter are cited only by the readings, which nothing shows until Pandit Shastri approves
them; v.2 names the D7's subject with पुत्र, so it is quoted in full only in the review pack.

**Readings.** Four neutral readings, one per divisional chart, each saying what the edition names
that chart for; written by Claude Opus 5.5 in the engineering session (no API call).  Pandit
Shastri reviews each through
``docs/review/varga-review-pack.md``
(``python -m astrologer.knowledge.varga_review_pack --apply SHEET --approved-on YYYY-MM-DD``); since
NEXT-V1-ENABLE-ALL they are shown on the owner's approval of 2026-12-23 with his review pending
(``knowledge.owner_approval``); only his verdict makes one reviewed.
No reading of a planet's placement in a varga is drafted: no verse read gives one, and
JyotAI invents no rule.
"""

import json
from datetime import date
from importlib import resources
from typing import Final, Literal

from pydantic import BaseModel, ConfigDict, Field

from astrologer.astrology.vargas import DivisionalChartType
from astrologer.knowledge.owner_approval import (
    OwnerApproval,
    ReadingHold,
    ReadingStatus,
    may_be_shown,
)

CORPUS_FILE: Final = "jyotish-varga-interpretation.json"
CORPUS_ID: Final = "jyotish.varga.interpretation"
VargaKey = Literal["d2", "d4", "d7", "d24"]

BPHS_HI: Final = (
    "Brihat Parashara Hora Shastra, the Hindi edition JyotAI uses (पराशरहोराशास्त्र, the "
    "project's PDF)"
)


class VargaSource(BaseModel):
    """One cited passage: where it is, and its own words as printed."""

    model_config = ConfigDict(frozen=True)

    source_id: str
    work: str
    locator: str
    quote: str
    url: str | None = None
    cite: str = Field(description="The short citation shown beside a divisional chart.")
    note: str = ""


def _source(source_id: str, locator: str, quote: str, cite: str, note: str = "") -> VargaSource:
    return VargaSource(
        source_id=source_id, work=BPHS_HI, locator=locator, quote=quote, cite=cite, note=note
    )


VARGA_SOURCES: Final[dict[str, VargaSource]] = {
    source.source_id: source
    for source in (
        _source(
            "bphs.hi.shodashavarga.v4-5",
            "षोडशवर्गाध्यायः, गृहहोराकथनम्, verses 4-5; PDF p. 45 (printed p. 47); the table "
            "on PDF p. 46 (printed p. 48)",
            "सूर्येन्दोर्विषमे राशौ समे तद्विपरीतकम्॥४॥ … राशेरर्द्धं भवेद्धोरा ताश्चतुर्विंशतिः "
            "स्मृताः। मेषादि तासां होराणां परिवृत्तिद्वयं भवेत्॥५॥ (Hindi: विषम राशि में पहली होरा "
            "सूर्य की और दूसरी चन्द्रमा की होती है। सम राशि में पहली होरा चन्द्रमा की और दूसरी "
            "सूर्य की होती है।)",
            "BPHS (the Hindi edition JyotAI uses), षोडशवर्गाध्यायः vv. 4-5, PDF p. 45",
            "The verse names the lords of the halves (the Sun and the Moon); the D2 chart draws "
            "the Sun's hora as Leo and the Moon's as Cancer, the signs they rule (a drawing "
            "convention). v.5's last line (two rounds of the signs from Aries) is read by some as "
            "a different, cyclical hora; JyotAI does not use it, and on 25 Dec 2026 Pandit "
            "Shastri approved the method as implemented.",
        ),
        _source(
            "bphs.hi.shodashavarga.v8",
            "षोडशवर्गाध्यायः, अथ चतुर्थांशमाह, verse 8; PDF pp. 46-47 (printed pp. 48-49); the "
            "table on PDF p. 47 (printed p. 49)",
            "स्वर्क्षादि केन्द्रपतयस्तुर्यांशेशाः क्रियादयः। सनकश्च सनन्दश्च कुमारश्च सनातनः॥८॥ "
            "(Hindi: एक राशि में ७ अंश ३० कला के चार चतुर्थांश होते हैं। प्रत्येक राशि में उस राशि "
            "से प्रथम, चतुर्थ, सप्तम और दशम राशियों के स्वामी क्रम से चतुर्थांश के स्वामी होते हैं।)",
            "BPHS (the Hindi edition JyotAI uses), षोडशवर्गाध्यायः v.8, PDF pp. 46-47",
        ),
        _source(
            "bphs.hi.shodashavarga.v9",
            "षोडशवर्गाध्यायः, अथ सप्तमांशमाह, verse 9; PDF p. 47 (printed p. 49); the table on "
            "PDF p. 48 (printed p. 50)",
            "सप्तमांशास्त्वोजगृहे गणनीया निजेशतः। युग्मराशौ तु विज्ञेया सप्तमर्क्षादिनायकम्॥९॥ "
            "(Hindi: विषम राशि में उसी राशि से और सम राशि में उससे सातवीं राशि से ७ सप्तमांश के "
            "स्वामी होते हैं।)",
            "BPHS (the Hindi edition JyotAI uses), षोडशवर्गाध्यायः v.9, PDF p. 47",
            "The edition's printed table has two cells that differ from the verse (Scorpio's 4th "
            "part, Pisces's 7th part), and its worked example gives the 3rd part where the verse's "
            "division gives the 4th; JyotAI follows the verse (the review pack, Part 1).",
        ),
        _source(
            "bphs.hi.shodashavarga.v21-22",
            "षोडशवर्गाध्यायः, सिद्धांशकमाह, verses 21-22; PDF pp. 54-55 (printed pp. 56-57); the "
            "table on PDF pp. 55-56 (printed pp. 57-58)",
            "सिद्धांशकानामधिपाः सिंहादोजभके गृहे। कर्काद्युग्मभके खेटे स्कन्दः पशुधरोऽनलः॥२१॥ … "
            "गोविन्दो मदनो भीमः सिंहादौ विषमे क्रमात्। कर्कादौ समभे भीमाद्विलोमेन विचिन्तयेत्॥२२॥ "
            "(Hindi: एक राशि में १ अंश १५ कला के २४ चतुर्विंशांश होते हैं। विषम राशि लग्न हो तो सिंह "
            "से और सम राशि में कर्क से गणना कर २४ राशियों का चतुर्विंशांश होता है।)",
            "BPHS (the Hindi edition JyotAI uses), षोडशवर्गाध्यायः vv. 21-22, PDF pp. 54-55",
            "The edition's Hindi applies विलोमेन (in reverse) to the order of the deities (from "
            "Bhima backwards), and its table counts the signs forward from Cancer; a reading that "
            "counts the signs backwards in an even sign is a variant; JyotAI does not use "
            "it, and on 25 Dec 2026 Pandit Shastri approved the method as implemented.",
        ),
        _source(
            "bphs.hi.shodashavarga_viveka.v1",
            "षोडशवर्गविवेकाध्यायः, verse 1; PDF p. 67 (printed p. 69)",
            "अथ षोडशवर्गेषु चिन्ता लग्नं वदाम्यहम्। लग्नं देहस्य विज्ञानं होरायां सम्पदादिकम्॥१॥ "
            "(Hindi: … होरा से द्रव्य का॥१॥)",
            "BPHS (the Hindi edition JyotAI uses), षोडशवर्गविवेकाध्यायः v.1, PDF p. 67",
        ),
        _source(
            "bphs.hi.shodashavarga_viveka.v2",
            "षोडशवर्गविवेकाध्यायः, verse 2; PDF p. 68 (printed p. 70)",
            "द्रेष्काणे भ्रातृजं सौख्यं तुर्यांशे भाग्यचिन्तनम्। पुत्रपौत्रादिकानां वै चिन्तनं "
            "सप्तमांशके॥२॥ (Hindi: द्रेष्काण से भाई का, चतुर्थांश से भाग्य का, सप्तमांश से "
            "पुत्र-पौत्रादि का॥२॥)",
            "BPHS (the Hindi edition JyotAI uses), षोडशवर्गविवेकाध्यायः v.2, PDF p. 68",
            'पुत्र is shown in the app only inside the gloss "children (पुत्र; the text says '
            "'son')\"; the verse is quoted in full in the review pack only.",
        ),
        _source(
            "bphs.hi.shodashavarga_viveka.v5",
            "षोडशवर्गविवेकाध्यायः, verse 5; PDF p. 68 (printed p. 70)",
            "विद्याया वेदवाह्वंशे भांशे चैव बलाऽबलम्। … ॥५॥ (Hindi: चतुर्विंशांश से विद्या का …॥५॥)",
            "BPHS (the Hindi edition JyotAI uses), षोडशवर्गविवेकाध्यायः v.5, PDF p. 68",
            "वेदबाहु (4 and 2, read right to left) is the 24th part, the Chaturvimshamsha.",
        ),
    )
}
METHOD_SOURCE_IDS: Final[dict[DivisionalChartType, str]] = {
    DivisionalChartType.D2: "bphs.hi.shodashavarga.v4-5",
    DivisionalChartType.D4: "bphs.hi.shodashavarga.v8",
    DivisionalChartType.D7: "bphs.hi.shodashavarga.v9",
    DivisionalChartType.D24: "bphs.hi.shodashavarga.v21-22",
}
"""The verse each divisional chart is calculated by (shown with the chart)."""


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


class VargaReading(BaseModel):
    """One reading: what the edition names a divisional chart for."""

    model_config = ConfigDict(frozen=True)

    reading_id: str
    version: str
    chart_type: VargaKey
    text: str
    source_ids: tuple[str, ...]
    verse: str
    left_out: str = ""
    status: ReadingStatus
    drafted_by: DraftedBy
    reviewer_approval: ReviewerApproval | None = None
    owner_approval: OwnerApproval | None = None
    hold: ReadingHold | None = None
    note_for_reviewer: str = ""


class VargaInterpretationCorpus(BaseModel):
    model_config = ConfigDict(frozen=True)

    corpus_id: Literal["jyotish.varga.interpretation"] = CORPUS_ID
    version: str
    scope: str
    readings: tuple[VargaReading, ...]

    @property
    def release_id(self) -> str:
        return f"{self.corpus_id}@{self.version}"

    def approved(self) -> dict[str, VargaReading]:
        """The readings the expert reviewer approved item by item."""
        return {
            reading.chart_type: reading
            for reading in self.readings
            if reading.status == "REVIEWER_APPROVED" and reading.reviewer_approval is not None
        }

    def shown(self) -> dict[str, VargaReading]:
        """The readings that may be shown: those the expert reviewer approved, and those the
        owner approved while his review is pending (``knowledge.owner_approval``)."""
        return {
            reading.chart_type: reading
            for reading in self.readings
            if may_be_shown(reading.status, reading.reviewer_approval, reading.owner_approval)
        }


def active_varga_interpretation() -> VargaInterpretationCorpus:
    """The packaged corpus."""
    text = resources.files("astrologer.knowledge.data").joinpath(CORPUS_FILE).read_text("utf-8")
    return VargaInterpretationCorpus.model_validate(json.loads(text))
