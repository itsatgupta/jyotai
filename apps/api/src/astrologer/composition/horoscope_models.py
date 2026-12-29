"""NEXT-V150: what "Download my horoscope (PDF)" contains, before it is drawn.

A plain document (headings, tables, charts, readings) in one language: every string of the PDF is
in it, so the guards and the tests read the same strings the reader does.
"""

from collections.abc import Iterator
from typing import Final, Literal

from pydantic import BaseModel, ConfigDict

HOROSCOPE_VERSION: Final = "horoscope-pdf-v1"


class _Block(BaseModel):
    model_config = ConfigDict(frozen=True, extra="forbid")


class TextBlock(_Block):
    kind: Literal["text"] = "text"
    text: str
    small: bool = False


class TableBlock(_Block):
    """Rows under column headings; ``widths`` are relative."""

    kind: Literal["table"] = "table"
    columns: tuple[str, ...]
    widths: tuple[float, ...]
    rows: tuple[tuple[str, ...], ...]


class BirthBlock(_Block):
    """The reader's own details, as entered: ``(name of the detail, value)``.  The values are the
    reader's words, not JyotAI's, so no wording guard applies to them."""

    kind: Literal["birth"] = "birth"
    names: tuple[str, ...]
    values_as_entered: tuple[str, ...]


class ChartHouse(_Block):
    number: int
    sign_number: int
    sign: str
    planets: tuple[str, ...]


class ChartDrawing(_Block):
    """A North Indian chart: twelve houses, the Lagna's sign in the top middle one."""

    title: str
    lagna: str
    houses: tuple[ChartHouse, ...]


class ChartsBlock(_Block):
    kind: Literal["charts"] = "charts"
    charts: tuple[ChartDrawing, ...]


class PeriodRow(_Block):
    lord: str
    start: str
    end: str
    current: bool


class PeriodCard(_Block):
    title: str
    start: str
    end: str
    status: str
    current: bool
    completed: bool
    rows: tuple[PeriodRow, ...]


class DashaBlock(_Block):
    kind: Literal["dasha"] = "dasha"
    cards: tuple[PeriodCard, ...]


class YogaBlock(_Block):
    kind: Literal["yoga"] = "yoga"
    name: str
    met: str
    condition_name: str
    condition: str


class ReadingBlock(_Block):
    """An approved reading with its label (``reading_id`` + ``label``: the localization layer reads
    ``text`` as an expert-held one)."""

    kind: Literal["reading"] = "reading"
    reading_id: str
    heading: str | None = None
    text: str
    label: str
    reviewed_on: str | None = None
    periods: tuple[str, ...] = ()


class SubheadingBlock(_Block):
    kind: Literal["subheading"] = "subheading"
    text: str


Block = (
    TextBlock
    | TableBlock
    | BirthBlock
    | ChartsBlock
    | DashaBlock
    | YogaBlock
    | ReadingBlock
    | SubheadingBlock
)


class Section(_Block):
    heading: str
    new_page: bool = False
    # NEXT-V180: "In short", two to four plain sentences under the heading.
    in_short: tuple[str, ...] = ()
    blocks: tuple[Block, ...]


class Cover(_Block):
    """NEXT-V180: the first page. The birth details are the reader's own words (no guard)."""

    tagline: str
    names: tuple[str, ...]
    values_as_entered: tuple[str, ...]
    name_as_entered: str | None = None


class ContactLink(_Block):
    """A way to reach the consultant; the address is the owner's setting, not a text."""

    name: str
    shown_as_entered: str
    url_as_entered: str


class Consultation(_Block):
    """NEXT-V180: the last page, the human consultation service beside the owner's poster."""

    heading: str
    lines: tuple[str, ...]
    links: tuple[ContactLink, ...] = ()


class HoroscopeDocument(_Block):
    version: Literal["horoscope-pdf-v1"] = HOROSCOPE_VERSION
    language: Literal["en", "hi"]
    title: str
    made_by: str
    # The fixed words of the frame (NEXT-V180): the contents page's title and the summaries' name.
    contents: str = "Contents"
    in_short: str = "In short"
    cover: Cover | None = None
    sections: tuple[Section, ...]
    consultation: Consultation | None = None

    def strings(self) -> Iterator[str]:
        """Every string of JyotAI's own in the document (all but the reader's own details)."""
        yield from _strings(self.model_dump(mode="json"))

    def readings(self) -> list[ReadingBlock]:
        return [
            block
            for section in self.sections
            for block in section.blocks
            if isinstance(block, ReadingBlock)
        ]


_NOT_SHOWN: Final = frozenset(
    {"kind", "version", "language", "reading_id", "values_as_entered", "name_as_entered"}
    | {"shown_as_entered", "url_as_entered"}
)


def _strings(value: object) -> Iterator[str]:
    if isinstance(value, str):
        if value:
            yield value
    elif isinstance(value, dict):
        for key, item in value.items():
            if key not in _NOT_SHOWN:
                yield from _strings(item)
    elif isinstance(value, list):
        for item in value:
            yield from _strings(item)
