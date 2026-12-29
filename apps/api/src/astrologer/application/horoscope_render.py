"""NEXT-V150: draws a ``HoroscopeDocument`` as a PDF, in memory (A4, nothing written to disk).

Text is shaped (``uharfbuzz``), so Devanagari conjuncts and vowel signs come out right; the fonts
are Noto Sans and Noto Sans Devanagari (SIL Open Font License, ``assets/fonts/OFL.txt``).  The
file's own metadata names no one.  fpdf2 logs the characters a font lacks, which could repeat a
letter of the reader's name, so its logger is silenced below errors.
"""

import logging
from collections.abc import Sequence
from functools import lru_cache
from itertools import zip_longest
from pathlib import Path
from typing import Final

from fontTools.ttLib import TTFont
from fpdf import FPDF
from fpdf.enums import XPos, YPos
from fpdf.image_datastructures import ImageCache, RasterImageInfo
from fpdf.image_parsing import preload_image
from fpdf.outline import OutlineSection

from astrologer.common.brand import APP_NAME, WEBSITE, WEBSITE_URL
from astrologer.composition.horoscope_models import (
    BirthBlock,
    Block,
    ChartDrawing,
    ChartsBlock,
    Consultation,
    Cover,
    DashaBlock,
    HoroscopeDocument,
    PeriodCard,
    ReadingBlock,
    Section,
    SubheadingBlock,
    TableBlock,
    TextBlock,
    YogaBlock,
)

logging.getLogger("fpdf").setLevel(logging.ERROR)
logging.getLogger("fontTools").setLevel(logging.ERROR)

_FONTS: Final = Path(__file__).parent.parent / "assets" / "fonts"
# The owner's poster, sized for the page (NEXT-V180; apps/web/public/brand has it whole), and the
# wordmark for a dark and a light ground (NEXT-V181; made by apps/web/scripts/brand/wordmark.mjs).
_BRAND: Final = Path(__file__).parent.parent / "assets" / "brand"
_WORDMARK_ON_DARK: Final = _BRAND / "wordmark-on-dark.png"
_WORDMARK_ON_LIGHT: Final = _BRAND / "wordmark-on-light.png"
_COVER_ART: Final = _BRAND / "cover-art.jpg"
_POSTER: Final = _BRAND / "consultation-poster.jpg"
_POSTER_RATIO: Final = 825 / 720
_LATIN: Final = "latin"
_DEVANAGARI: Final = "devanagari"
_FILES: Final = {_LATIN: "NotoSans", _DEVANAGARI: "NotoSansDevanagari"}

Colour = tuple[int, int, int]
_INK: Final[Colour] = (33, 28, 52)
_MUTED: Final[Colour] = (84, 78, 100)
_ACCENT: Final[Colour] = (140, 62, 10)
_LINE: Final[Colour] = (205, 196, 180)
_SOFT: Final[Colour] = (250, 245, 234)
_NOW: Final[Colour] = (253, 232, 196)
_MARGIN: Final = 14.0
_WIDTH: Final = 210 - 2 * _MARGIN
# The wordmark's width on the cover, in mm: about 13 mm letters across most of the page.
_COVER_WORDMARK: Final = 150.0
_TOP: Final = 24.0
_BOTTOM: Final = 17.0
_STRIPE: Final[Colour] = (253, 250, 244)
_GOLD: Final[Colour] = (201, 143, 43)
_CREAM: Final[Colour] = (255, 246, 224)

# The North Indian chart in a 400-unit box, as the web draws it: where each house's sign and
# planets go (house 1 the top middle diamond, then anticlockwise).
_LINES: Final = (
    ((0, 0), (400, 400)),
    ((400, 0), (0, 400)),
    ((0, 200), (200, 0)),
    ((200, 0), (400, 200)),
    ((400, 200), (200, 400)),
    ((200, 400), (0, 200)),
)
# Each house's sign number stands near its inner corner; its planets fill the middle.
_SIGN_AT: Final = {
    1: (200, 172),
    2: (100, 80),
    3: (80, 100),
    4: (172, 200),
    5: (80, 300),
    6: (100, 320),
    7: (200, 228),
    8: (300, 320),
    9: (320, 300),
    10: (228, 200),
    11: (320, 100),
    12: (300, 80),
}
_CENTRES: Final = {
    1: (200, 100),
    3: (33, 100),
    4: (92, 200),
    5: (33, 300),
    7: (200, 300),
    9: (367, 300),
    10: (308, 200),
    11: (367, 100),
}


def _places(house: int, count: int) -> list[tuple[float, float]]:
    """Where ``count`` planets of ``house`` go, inside its diamond or triangle."""
    if house in (2, 6, 8, 12):
        # A triangle on the top or bottom edge: rows shorten towards its corner.
        x = 100.0 if house in (2, 6) else 300.0
        rows = [(3, 52), (3, 45), (2, 40), (1, 0)] if count > 2 else [(2, 60)]
        places: list[tuple[float, float]] = []
        for index, (size, gap) in enumerate(rows):
            here = min(size, count - len(places))
            depth = 16 + index * 21 if count > 2 else 30
            y = depth if house in (2, 12) else 400 - depth
            places += [(x + (k - (here - 1) / 2) * gap, y) for k in range(here)]
        return places
    x, y = _CENTRES[house]
    side = house in (3, 5, 9, 11)
    columns = 2 if count > (5 if side else 3) else 1
    lines = -(-count // columns)
    gap = 30 if side else 52
    return [
        (
            x + (index % columns - (columns - 1) / 2) * gap,
            y + (index // columns - (lines - 1) / 2) * 23,
        )
        for index in range(count)
    ]


@lru_cache(maxsize=1)
def _letters() -> frozenset[int]:
    found: set[int] = set()
    for name in _FILES.values():
        found.update(TTFont(_FONTS / f"{name}-Regular.ttf").getBestCmap())
    return frozenset(found)


def can_show(text: str) -> bool:
    """Whether the PDF's fonts hold every letter of ``text`` (a name in another script)."""
    return all(ord(letter) in _letters() for letter in text)


@lru_cache(maxsize=2)
def _wordmark(path: Path) -> RasterImageInfo:
    """The wordmark, unpacked once for the life of the process: a transparent picture takes
    longer to unpack than the rest of the cover to draw.  It holds nothing of the reader's."""
    _, _, info = preload_image(ImageCache(), path)
    assert isinstance(info, RasterImageInfo)
    return info


class _Pdf(FPDF):
    def __init__(self, document: HoroscopeDocument) -> None:
        super().__init__(format="A4", unit="mm")
        self.document = document
        for family, name in _FILES.items():
            self.add_font(family, "", _FONTS / f"{name}-Regular.ttf")
            self.add_font(family, "B", _FONTS / f"{name}-Bold.ttf")
        hindi = document.language == "hi"
        self.family = _DEVANAGARI if hindi else _LATIN
        self.set_fallback_fonts([_LATIN if hindi else _DEVANAGARI], exact_match=False)
        self.set_text_shaping(True)
        self.set_margins(_MARGIN, _TOP, _MARGIN)
        # The cover carries neither the running header nor the footer.
        self.cover_pages = 1 if document.cover is not None else 0
        self.set_auto_page_break(True, _BOTTOM)
        self.set_title(document.title)
        self.set_author(APP_NAME)
        self.set_lang(document.language)
        self.leading = 1.66 if hindi else 1.42
        # The space above and below a table row's text (Devanagari's own lines are taller).
        self.above = 0.3 if hindi else 0.8
        for path in (_WORDMARK_ON_DARK,) * self.cover_pages + (_WORDMARK_ON_LIGHT,):
            info = RasterImageInfo(_wordmark(path))
            info.update(i=len(self.image_cache.images) + 1, usages=0)
            self.image_cache.images[str(path)] = info
        # Each word's width in points of size 1, for this PDF only (nothing outlives the request).
        self._widths: dict[tuple[str, str], float] = {}
        # A text's lines, asked for once to find its height and again to draw it.
        self._lines: dict[tuple[str, float, float, str], list[str]] = {}

    def header(self) -> None:
        if self.page_no() <= self.cover_pages:
            return
        self.image(_WORDMARK_ON_LIGHT, x=_MARGIN, y=7, w=62)
        self.ink(9, colour=_MUTED)
        self.set_xy(_MARGIN, 8.5)
        self.cell(_WIDTH, 5, self.document.title, align="R")
        self.set_draw_color(*_GOLD)
        self.line(_MARGIN, 18.5, _MARGIN + _WIDTH, 18.5)
        self.set_xy(_MARGIN, _TOP)

    def footer(self) -> None:
        if self.page_no() <= self.cover_pages:
            return
        self.set_draw_color(*_LINE)
        self.line(_MARGIN, self.h - 14, _MARGIN + _WIDTH, self.h - 14)
        self.set_y(-12)
        self.ink(8, colour=_MUTED)
        self.cell(_WIDTH / 2, 5, self.document.made_by)
        # NEXT-DOMAIN: the site's address, a link, beside the page number.
        self.cell(_WIDTH / 2 - 12, 5, WEBSITE, align="R", link=WEBSITE_URL)
        self.cell(12, 5, str(self.page_no()), align="R")

    def ink(self, size: float, *, bold: bool = False, colour: Colour = _INK) -> None:
        self.set_font(self.family, "B" if bold else "", size)
        self.set_text_color(*colour)

    def line_height(self, size: float) -> float:
        return size * 0.3528 * self.leading

    def write_text(
        self,
        text: str,
        size: float = 10,
        *,
        bold: bool = False,
        colour: Colour = _INK,
        indent: float = 0,
    ) -> None:
        self.ink(size, bold=bold, colour=colour)
        height = self.line_height(size)
        for line in self.lines(text, _WIDTH - 2 * indent):
            self.set_x(_MARGIN + indent)
            self.cell(_WIDTH - 2 * indent, height, line, new_x=XPos.LMARGIN, new_y=YPos.NEXT)

    def word_width(self, word: str) -> float:
        """The width of ``word`` in the current font and size."""
        key = (self.font_style, word)
        if key not in self._widths:
            self._widths[key] = self.get_string_width(word) / self.font_size
        return self._widths[key] * self.font_size

    def lines(self, text: str, width: float) -> list[str]:
        """``text`` in lines that fit a cell ``width`` wide (see ``_break``)."""
        key = (self.font_style, self.font_size, width, text)
        if key not in self._lines:
            self._lines[key] = self._break(text, width)
        return self._lines[key]

    def _break(self, text: str, width: float) -> list[str]:
        """``text`` in lines that fit a cell ``width`` wide, broken at its spaces.  fpdf2's own
        ``multi_cell`` shapes a line again for each of its letters, which took most of the time
        a PDF needs; here each word is shaped once.  A word too long for a line is broken where
        it fits."""
        room = width - 2 * self.c_margin
        space = self.word_width(" ")
        lines: list[str] = []
        for paragraph in text.split("\n"):
            line, used = "", 0.0
            for word in paragraph.split():
                size = self.word_width(word)
                if line and used + space + size > room:
                    lines.append(line)
                    line, used = "", 0.0
                while size > room:
                    fits = len(word) - 1
                    while fits > 1 and self.get_string_width(word[:fits]) > room:
                        fits -= 1
                    if fits < 1:
                        break
                    lines.append(word[:fits])
                    word = word[fits:]
                    size = self.word_width(word)
                line, used = (f"{line} {word}", used + space + size) if line else (word, size)
            lines.append(line)
        return lines

    def text_height(self, text: str, size: float, width: float, *, bold: bool = False) -> float:
        self.ink(size, bold=bold)
        return len(self.lines(text, width)) * self.line_height(size)

    def room_for(self, height: float) -> None:
        if self.get_y() + height > self.h - _BOTTOM:
            self.add_page()


def _heading(pdf: _Pdf, text: str, room: float = 50) -> None:
    """A section's title, on a page with ``room`` mm left for what must stand with it."""
    pdf.room_for(room)
    if pdf.get_y() > _TOP + 1:
        pdf.ln(6)
    pdf.start_section(text)
    pdf.write_text(text, 18, bold=True, colour=_ACCENT)
    pdf.set_draw_color(*_GOLD)
    pdf.set_line_width(0.6)
    pdf.line(_MARGIN, pdf.get_y() + 0.8, _MARGIN + 26, pdf.get_y() + 0.8)
    pdf.set_line_width(0.2)
    pdf.ln(4)


def _in_short_height(pdf: _Pdf, sentences: tuple[str, ...]) -> float:
    return 6 + pdf.line_height(10) + pdf.text_height(" ".join(sentences), 10.5, _WIDTH - 12)


def _in_short(pdf: _Pdf, name: str, sentences: tuple[str, ...]) -> None:
    """The section's "In short", on a soft ground with a gold edge."""
    if not sentences:
        return
    text, height = " ".join(sentences), _in_short_height(pdf, sentences)
    pdf.room_for(height)
    top = pdf.get_y()
    pdf.set_fill_color(*_SOFT)
    pdf.rect(_MARGIN, top, _WIDTH, height, style="F")
    pdf.set_fill_color(*_GOLD)
    pdf.rect(_MARGIN, top, 1.2, height, style="F")
    pdf.set_y(top + 3)
    pdf.write_text(name, 10, bold=True, colour=_ACCENT, indent=6)
    pdf.write_text(text, 10.5, indent=6)
    pdf.set_y(top + height + 4)


_TABLE_SIZE: Final = 9.2


_TABLE_SIDE: Final = 1.6
_HALVES_GAP: Final = 6.0


def _halves(block: TableBlock) -> bool:
    """A long table of few columns stands in two halves, side by side (NEXT-V181)."""
    return len(block.columns) <= 4 and len(block.rows) >= 12


def _column_widths(block: TableBlock, width: float) -> list[float]:
    return [width * part / sum(block.widths) for part in block.widths]


def _table_height(pdf: _Pdf, block: TableBlock) -> float:
    """The height of ``block``, with every row but the headings on one line."""
    halves = _halves(block)
    widths = _column_widths(block, (_WIDTH - _HALVES_GAP) / 2 if halves else _WIDTH)
    pdf.ink(_TABLE_SIZE, bold=True)
    head = max(
        len(pdf.lines(name, width - 2 * _TABLE_SIDE))
        for name, width in zip(block.columns, widths, strict=True)
    )
    rows = (len(block.rows) + 1) // 2 if halves else len(block.rows)
    return (head + rows) * pdf.line_height(_TABLE_SIZE) + (rows + 1) * 2 * pdf.above + 3


def _table(pdf: _Pdf, block: TableBlock) -> None:
    if not _halves(block):
        _rows(pdf, block, block.rows, _MARGIN, _WIDTH)
        pdf.ln(3)
        return
    pdf.room_for(_table_height(pdf, block))
    top, width, middle = pdf.get_y(), (_WIDTH - _HALVES_GAP) / 2, (len(block.rows) + 1) // 2
    _rows(pdf, block, block.rows[:middle], _MARGIN, width)
    bottom = pdf.get_y()
    pdf.set_y(top)
    _rows(pdf, block, block.rows[middle:], _MARGIN + width + _HALVES_GAP, width)
    pdf.set_y(max(bottom, pdf.get_y()) + 3)


def _rows(
    pdf: _Pdf, block: TableBlock, rows: Sequence[tuple[str, ...]], start: float, wide: float
) -> None:
    """Drawn here: fpdf2's own table shapes each cell again and again (see ``lines``)."""
    size, side, above = _TABLE_SIZE, _TABLE_SIDE, pdf.above
    pdf.ink(size)
    height = pdf.line_height(size)
    widths = _column_widths(block, wide)

    def row(cells: tuple[str, ...], *, head: bool = False, striped: bool = False) -> None:
        pdf.ink(size, bold=head, colour=_ACCENT if head else _INK)
        lines = [
            pdf.lines(cell, width - 2 * side) for cell, width in zip(cells, widths, strict=True)
        ]
        tall = max(len(cell) for cell in lines) * height + 2 * above
        if pdf.get_y() + tall > pdf.h - _BOTTOM:
            pdf.add_page()
            if not head:
                row(block.columns, head=True)
                pdf.ink(size)
        top, left = pdf.get_y(), start
        if head or striped:
            pdf.set_fill_color(*(_SOFT if head else _STRIPE))
            pdf.rect(start, top, wide, tall, style="F")
        for cell, width in zip(lines, widths, strict=True):
            for index, line in enumerate(cell):
                pdf.set_xy(left + side, top + above + index * height)
                pdf.cell(width - 2 * side, height, line)
            left += width
        pdf.set_draw_color(*(_GOLD if head else _LINE))
        pdf.line(start, top + tall, start + wide, top + tall)
        pdf.set_xy(_MARGIN, top + tall)

    row(block.columns, head=True)
    for index, cells in enumerate(rows):
        row(cells, striped=index % 2 == 1)


_CONTENTS_ROW: Final = 9.5


def _contents_height(entries: int) -> float:
    return 16 + entries * _CONTENTS_ROW + 6


def _height(pdf: _Pdf, block: Block) -> float:
    """About the height of ``block``, for the ones a section can open with."""
    match block:
        case TextBlock():
            return pdf.text_height(block.text, 8.5 if block.small else 10, _WIDTH) + 1.5
        case TableBlock():
            return _table_height(pdf, block)
        case SubheadingBlock():
            return 2 + pdf.text_height(block.text, 12, _WIDTH, bold=True)
        case ReadingBlock():
            return _reading_height(pdf, block)
        case BirthBlock():
            values = (pdf.text_height(v, 10, _WIDTH - 52) for v in block.values_as_entered)
            return sum(values) + 2
        case _:
            return 24.0


def _opening(pdf: _Pdf, section: Section) -> float:
    """NEXT-V181: a section follows the one before it on the same page, but its title, its
    summary and its first table (or first other content) are not parted."""
    height = 24.0 + (_in_short_height(pdf, section.in_short) + 4 if section.in_short else 0)
    for block in section.blocks:
        height += _height(pdf, block)
        if not isinstance(block, TextBlock | SubheadingBlock):
            break
    return height


def _section(pdf: _Pdf, section: Section) -> None:
    whole_page = pdf.h - _TOP - _BOTTOM
    _heading(pdf, section.heading, min(_opening(pdf, section), whole_page))
    _in_short(pdf, pdf.document.in_short, section.in_short)
    for block, after in zip_longest(section.blocks, section.blocks[1:]):
        if isinstance(block, SubheadingBlock) and after is not None:
            pdf.room_for(_height(pdf, block) + _height(pdf, after))  # A title stays with its text.
        below = 0.0
        if isinstance(block, ChartsBlock):
            below = sum(_height(pdf, other) for other in section.blocks if other is not block)
        _draw(pdf, block, below)


def _birth(pdf: _Pdf, block: BirthBlock) -> None:
    for name, value in zip(block.names, block.values_as_entered, strict=True):
        top = pdf.get_y()
        pdf.ink(10, bold=True, colour=_MUTED)
        pdf.cell(52, pdf.line_height(10), name)
        pdf.ink(10)
        pdf.set_xy(_MARGIN + 52, top)
        for line in pdf.lines(value, _WIDTH - 52):
            pdf.set_x(_MARGIN + 52)
            pdf.cell(_WIDTH - 52, pdf.line_height(10), line, new_x=XPos.LMARGIN, new_y=YPos.NEXT)
    pdf.ln(2)


def _draw_chart(pdf: _Pdf, chart: ChartDrawing, left: float, top: float, side: float) -> None:
    unit, half = side / 400, max(12.0, side / 8)
    size = side / 9.4 if side > 70 else side / 7.6
    pdf.set_draw_color(*_ACCENT)
    pdf.set_line_width(0.25)
    pdf.set_fill_color(*_SOFT)
    pdf.rect(left, top, side, side, style="DF")
    for (x1, y1), (x2, y2) in _LINES:
        pdf.line(left + x1 * unit, top + y1 * unit, left + x2 * unit, top + y2 * unit)
    pdf.set_line_width(0.2)

    def centred(text: str, x: float, y: float) -> None:
        height = pdf.font_size * 1.1
        pdf.set_xy(left + x * unit - half, top + y * unit - height / 2)
        pdf.cell(2 * half, height, text, align="C")

    for house in chart.houses:
        x, y = _SIGN_AT[house.number]
        pdf.ink(size * 0.85, colour=_MUTED)
        centred(str(house.sign_number), x, y)
        if house.number == 1:
            pdf.ink(size * 0.75, bold=True, colour=_ACCENT)
            centred(chart.lagna, 200, 40)
        count = len(house.planets)
        pdf.ink(size * (1 if count < 4 else 0.85 if side > 70 else 0.8), bold=True)
        for planet, place in zip(house.planets, _places(house.number, count), strict=True):
            centred(planet, *place)


def _charts(pdf: _Pdf, block: ChartsBlock, below: float) -> None:
    """One chart, or rows of three.  The rows share a page with what stands under them (``below``
    mm): the charts take the size that leaves room for it (NEXT-V181)."""
    per_row = 1 if len(block.charts) == 1 else 3
    title = pdf.line_height(10) if block.charts[0].title else 0.0
    rows = -(-len(block.charts) // per_row)
    space = (pdf.h - _BOTTOM - pdf.get_y() - below) / rows - title - 4
    side = 102.0 if per_row == 1 else max(44.0, min(54.0, space))
    gap = (_WIDTH - per_row * side) / 2
    for first in range(0, len(block.charts), per_row):
        pdf.room_for(side + title + 6)
        top = pdf.get_y()
        for index, chart in enumerate(block.charts[first : first + per_row]):
            left = _MARGIN + index * (side + gap) if per_row > 1 else (210 - side) / 2
            pdf.ink(10, bold=True)
            pdf.set_xy(left, top)
            if chart.title:
                pdf.cell(side, title, chart.title, align="C")
            _draw_chart(pdf, chart, left, top + title + 1, side)
        pdf.set_xy(_MARGIN, top + title + side + 3)


def _card(pdf: _Pdf, card: PeriodCard, left: float, top: float, width: float, row: float) -> None:
    height = row * 9 + 13.5
    pdf.set_draw_color(*(_ACCENT if card.current else _LINE))
    pdf.set_line_width(0.6 if card.current else 0.2)
    pdf.set_fill_color(*(_NOW if card.current else _SOFT))
    pdf.rect(left, top, width, 11, style="F")
    pdf.rect(left, top, width, height)
    pdf.set_line_width(0.2)
    pdf.ink(9.5, bold=True, colour=_MUTED if card.completed else _INK)
    pdf.set_xy(left + 1, top + 0.6)
    pdf.cell(width - 20, 5.4, card.title)
    pdf.ink(8, bold=card.current, colour=_ACCENT if card.current else _MUTED)
    pdf.set_xy(left + width - 21, top + 0.6)
    pdf.cell(20, 5.4, card.status, align="R")
    pdf.ink(8, colour=_MUTED)
    pdf.set_xy(left + 1, top + 5.6)
    pdf.cell(width - 2, 4.6, f"{card.start} – {card.end}")
    for index, minor in enumerate(card.rows):
        y = top + 12 + index * row
        if minor.current:
            pdf.set_fill_color(*_NOW)
            pdf.rect(left + 0.6, y, width - 1.2, row, style="F")
        pdf.ink(7.6, bold=minor.current)
        pdf.set_xy(left + 1, y)
        pdf.cell(17, row, minor.lord)
        pdf.set_xy(left + 17, y)
        dates = f"{minor.start} – {minor.end}" if minor.end else minor.start
        pdf.cell(width - 18, row, dates, align="R")


def _dasha(pdf: _Pdf, block: DashaBlock) -> None:
    gap, row = 4.0, 5.0
    width = (_WIDTH - 2 * gap) / 3
    height = row * 9 + 13.5
    for first in range(0, len(block.cards), 3):
        pdf.room_for(height)
        top = pdf.get_y()
        for index, card in enumerate(block.cards[first : first + 3]):
            _card(pdf, card, _MARGIN + index * (width + gap), top, width, row)
        pdf.set_xy(_MARGIN, top + height + gap)


def _yoga(pdf: _Pdf, block: YogaBlock) -> None:
    pdf.room_for(24)
    pdf.write_text(block.name, 11, bold=True)
    pdf.write_text(block.met, 10)
    pdf.write_text(f"{block.condition_name} {block.condition}", 8.5, colour=_MUTED)
    pdf.ln(2.5)


def _label(block: ReadingBlock) -> str:
    return f"{block.label} · {block.reviewed_on}" if block.reviewed_on else block.label


def _label_beside(pdf: _Pdf, block: ReadingBlock) -> bool:
    """Whether the label fits on the title's own line, at its right (NEXT-V181)."""
    if not block.heading:
        return False
    pdf.ink(8, bold=True)
    label = _words_width(pdf, _label(block))
    pdf.ink(10, bold=True)
    return label + _words_width(pdf, block.heading) + 8 <= _WIDTH - 8


def _words_width(pdf: _Pdf, text: str) -> float:
    words = text.split()
    return sum(map(pdf.word_width, words)) + (len(words) - 1) * pdf.word_width(" ")


def _reading_height(pdf: _Pdf, block: ReadingBlock) -> float:
    inner = _WIDTH - 8
    height = 1 + pdf.text_height(block.text, 10, inner)
    if not _label_beside(pdf, block):
        height += pdf.text_height(_label(block), 8, inner, bold=True)
    if block.heading:
        height += pdf.text_height(block.heading, 10, inner, bold=True)
    height += sum(pdf.text_height(period, 9, inner) for period in block.periods)
    return min(height, 200)


def _reading(pdf: _Pdf, block: ReadingBlock) -> None:
    label = _label(block)
    beside = _label_beside(pdf, block)
    pdf.room_for(_reading_height(pdf, block))
    page, top = pdf.page, pdf.get_y()
    pdf.ln(1)
    if beside:
        pdf.ink(8, bold=True, colour=_ACCENT)
        pdf.set_x(_MARGIN + 4)
        pdf.cell(_WIDTH - 8, pdf.line_height(10), label, align="R")
    if block.heading:
        pdf.write_text(block.heading, 10, bold=True, indent=4)
    pdf.write_text(block.text, 10, indent=4)
    for period in block.periods:
        pdf.write_text(period, 9, indent=4)
    if not beside:
        pdf.write_text(label, 8, bold=True, colour=_ACCENT, indent=4)
    if pdf.page == page:
        pdf.set_draw_color(*_ACCENT)
        pdf.set_line_width(0.7)
        pdf.line(_MARGIN + 1, top + 1, _MARGIN + 1, pdf.get_y())
        pdf.set_line_width(0.2)
    pdf.ln(2.4)


def _draw(pdf: _Pdf, block: Block, below: float) -> None:
    match block:
        case TextBlock():
            pdf.room_for(pdf.text_height(block.text, 8.5 if block.small else 10, _WIDTH))
            pdf.write_text(
                block.text, 8.5 if block.small else 10, colour=_MUTED if block.small else _INK
            )
            pdf.ln(1.5)
        case SubheadingBlock():
            pdf.ln(1)
            pdf.write_text(block.text, 12, bold=True)
            pdf.ln(1)
        case TableBlock():
            _table(pdf, block)
        case BirthBlock():
            _birth(pdf, block)
        case ChartsBlock():
            _charts(pdf, block, below)
        case DashaBlock():
            _dasha(pdf, block)
        case YogaBlock():
            _yoga(pdf, block)
        case ReadingBlock():
            _reading(pdf, block)


def _cover(pdf: _Pdf, cover: Cover) -> None:
    """The poster's artwork without its lettering, the wordmark, the name and the birth details."""
    pdf.add_page()
    pdf.set_auto_page_break(False)
    pdf.image(_COVER_ART, x=0, y=0, w=210, h=297)

    def centred(text: str, size: float, *, bold: bool = False, width: float = 100) -> None:
        pdf.ink(size, bold=bold, colour=_CREAM)
        for line in pdf.lines(text, width):
            pdf.set_x((210 - width) / 2)
            pdf.cell(
                width, pdf.line_height(size), line, align="C", new_x=XPos.LMARGIN, new_y=YPos.NEXT
            )

    pdf.image(_WORDMARK_ON_DARK, x=(210 - _COVER_WORDMARK) / 2, y=112, w=_COVER_WORDMARK)
    pdf.set_y(138)
    centred(pdf.document.title, 26, bold=True)
    if cover.name_as_entered:
        pdf.ln(2)
        centred(cover.name_as_entered, 18)
    pdf.ln(3)
    centred(cover.tagline, 11, width=130)
    pdf.set_y(203)
    for name, value in zip(cover.names, cover.values_as_entered, strict=True):
        top = pdf.get_y()
        height = pdf.line_height(11)
        pdf.ink(11, bold=True, colour=_CREAM)
        pdf.set_xy(30, top)
        pdf.cell(73, height, name, align="R")
        pdf.ink(11, colour=_CREAM)
        pdf.set_y(top)
        for line in pdf.lines(value, 76):
            pdf.set_x(107)
            pdf.cell(76, height, line, new_x=XPos.LMARGIN, new_y=YPos.NEXT)
    pdf.set_y(276)
    centred(pdf.document.made_by, 9, width=150)
    pdf.set_auto_page_break(True, _BOTTOM)


def _contents(pdf: FPDF, outline: list[OutlineSection]) -> None:
    """The contents page: each section with its page, both of them links."""
    assert isinstance(pdf, _Pdf)
    pdf.write_text(pdf.document.contents, 18, bold=True, colour=_ACCENT)
    pdf.ln(3)
    pdf.set_draw_color(*_LINE)
    for entry in outline:
        link = pdf.add_link(page=entry.page_number)
        pdf.ink(12)
        pdf.set_x(_MARGIN)
        pdf.cell(_WIDTH - 20, _CONTENTS_ROW, entry.name, link=link)
        pdf.ink(12, bold=True, colour=_ACCENT)
        pdf.cell(
            20,
            _CONTENTS_ROW,
            str(entry.page_number),
            align="R",
            link=link,
            new_x=XPos.LMARGIN,
            new_y=YPos.NEXT,
        )
        pdf.line(_MARGIN, pdf.get_y(), _MARGIN + _WIDTH, pdf.get_y())


def _consultation(pdf: _Pdf, offer: Consultation) -> None:
    """The last page: the human service, with the poster that belongs to it alone."""
    pdf.add_page()
    _heading(pdf, offer.heading)
    width = 122.0
    pdf.image(_POSTER, x=(210 - width) / 2, y=pdf.get_y() + 1, w=width)
    pdf.set_y(pdf.get_y() + width * _POSTER_RATIO + 7)
    first, *rest = offer.lines
    pdf.write_text(first, 11, bold=True)
    for link in offer.links:
        pdf.ink(11, bold=True, colour=_ACCENT)
        text = f"{link.name}: {link.shown_as_entered}"
        pdf.cell(_WIDTH, 8, text, link=link.url_as_entered, new_x=XPos.LMARGIN, new_y=YPos.NEXT)
    pdf.ln(1)
    for line in rest:
        pdf.write_text(line, 10)


# Room for the lines after the birth details: the method, and a name the fonts cannot show.
_TRAILING: Final = 18.0


def render_horoscope(document: HoroscopeDocument) -> bytes:
    """The PDF's bytes: the cover, the contents, the sections and the consultation page."""
    pdf = _Pdf(document)
    if document.cover is not None:
        _cover(pdf, document.cover)
    pdf.add_page()
    first, *rest = document.sections
    # NEXT-V181: the birth details stand under the contents.  The contents are written last, when
    # the pages are known, in the space left for them; details too long for the page follow it.
    space = _contents_height(len(document.sections) + (document.consultation is not None))
    start = pdf.get_y()
    together = start + space + _opening(pdf, first) + _TRAILING <= pdf.h - _BOTTOM
    if together:
        pdf.set_y(start + space)
        _section(pdf, first)
        pdf.set_y(start)
    pdf.insert_toc_placeholder(_contents, pages=1)
    for section in rest if together else document.sections:
        if section.new_page and pdf.get_y() > _TOP + 1:
            pdf.add_page()
        _section(pdf, section)
    if document.consultation is not None:
        _consultation(pdf, document.consultation)
    return bytes(pdf.output())
