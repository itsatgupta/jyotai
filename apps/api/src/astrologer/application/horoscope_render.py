"""NEXT-V150: draws a ``HoroscopeDocument`` as a PDF, in memory (A4, nothing written to disk).

Text is shaped (``uharfbuzz``), so Devanagari conjuncts and vowel signs come out right; the fonts
are Noto Sans and Noto Sans Devanagari (SIL Open Font License, ``assets/fonts/OFL.txt``).  The
file's own metadata names no one.  fpdf2 logs the characters a font lacks, which could repeat a
letter of the reader's name, so its logger is silenced below errors.
"""

import logging
from functools import lru_cache
from pathlib import Path
from typing import Final

from fontTools.ttLib import TTFont
from fpdf import FPDF
from fpdf.enums import XPos, YPos
from fpdf.fonts import FontFace

from astrologer.common.brand import APP_NAME
from astrologer.composition.horoscope_models import (
    BirthBlock,
    Block,
    ChartDrawing,
    ChartsBlock,
    DashaBlock,
    HoroscopeDocument,
    PeriodCard,
    ReadingBlock,
    SubheadingBlock,
    TableBlock,
    TextBlock,
    YogaBlock,
)

logging.getLogger("fpdf").setLevel(logging.ERROR)
logging.getLogger("fontTools").setLevel(logging.ERROR)

_FONTS: Final = Path(__file__).parent.parent / "assets" / "fonts"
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
_BOTTOM: Final = 18.0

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
        self.set_margins(_MARGIN, 16, _MARGIN)
        self.set_auto_page_break(True, _BOTTOM)
        self.set_title(document.title)
        self.set_author(APP_NAME)
        self.set_lang(document.language)
        self.leading = 1.75 if hindi else 1.5
        # Each word's width in points of size 1, for this PDF only (nothing outlives the request).
        self._widths: dict[tuple[str, str], float] = {}

    def footer(self) -> None:
        self.set_y(-12)
        self.ink(8, colour=_MUTED)
        self.cell(_WIDTH / 2, 5, self.document.made_by)
        self.cell(_WIDTH / 2, 5, str(self.page_no()), align="R")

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


def _heading(pdf: _Pdf, text: str) -> None:
    pdf.room_for(34)
    pdf.ln(3)
    pdf.write_text(text, 15, bold=True, colour=_ACCENT)
    pdf.set_draw_color(*_LINE)
    pdf.line(_MARGIN, pdf.get_y() + 0.6, _MARGIN + _WIDTH, pdf.get_y() + 0.6)
    pdf.ln(3)


def _table(pdf: _Pdf, block: TableBlock) -> None:
    pdf.ink(9)
    pdf.set_draw_color(*_LINE)
    with pdf.table(
        width=_WIDTH,
        col_widths=block.widths,
        line_height=pdf.line_height(9),
        text_align="LEFT",
        padding=(0.25, 1.4),
        headings_style=FontFace(emphasis="BOLD", color=_INK, fill_color=_SOFT),
    ) as table:
        for cells in (block.columns, *block.rows):
            row = table.row()
            for cell in cells:
                row.cell(cell)
    pdf.ln(2.5)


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
    unit = side / 400
    size = side / 8.8 if side > 70 else side / 8.2
    pdf.set_draw_color(*_ACCENT)
    pdf.set_line_width(0.25)
    pdf.set_fill_color(*_SOFT)
    pdf.rect(left, top, side, side, style="DF")
    for (x1, y1), (x2, y2) in _LINES:
        pdf.line(left + x1 * unit, top + y1 * unit, left + x2 * unit, top + y2 * unit)
    pdf.set_line_width(0.2)

    def centred(text: str, x: float, y: float) -> None:
        height = pdf.font_size * 1.1
        pdf.set_xy(left + x * unit - 12, top + y * unit - height / 2)
        pdf.cell(24, height, text, align="C")

    for house in chart.houses:
        x, y = _SIGN_AT[house.number]
        pdf.ink(size * 0.85, colour=_MUTED)
        centred(str(house.sign_number), x, y)
        if house.number == 1:
            pdf.ink(size * 0.75, bold=True, colour=_ACCENT)
            centred(chart.lagna, 200, 40)
        count = len(house.planets)
        pdf.ink(size * (1 if count < 4 else 0.85), bold=True)
        for planet, place in zip(house.planets, _places(house.number, count), strict=True):
            centred(planet, *place)


def _charts(pdf: _Pdf, block: ChartsBlock) -> None:
    per_row = 1 if len(block.charts) == 1 else 3
    side = 72.0 if per_row == 1 else (_WIDTH - 10) / 3
    title = pdf.line_height(10) if block.charts[0].title else 0.0
    for first in range(0, len(block.charts), per_row):
        pdf.room_for(side + title + 6)
        top = pdf.get_y()
        for index, chart in enumerate(block.charts[first : first + per_row]):
            left = _MARGIN + index * (side + 5) if per_row > 1 else (210 - side) / 2
            pdf.ink(10, bold=True)
            pdf.set_xy(left, top)
            if chart.title:
                pdf.cell(side, title, chart.title, align="C")
            _draw_chart(pdf, chart, left, top + title + 1, side)
        pdf.set_xy(_MARGIN, top + title + side + 5)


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


def _reading(pdf: _Pdf, block: ReadingBlock) -> None:
    label = f"{block.label} · {block.reviewed_on}" if block.reviewed_on else block.label
    inner = _WIDTH - 8
    height = 4 + pdf.text_height(block.text, 10, inner) + pdf.text_height(label, 8, inner)
    if block.heading:
        height += pdf.text_height(block.heading, 10, inner, bold=True)
    height += sum(pdf.text_height(period, 9, inner) for period in block.periods)
    pdf.room_for(min(height, 200))
    page, top = pdf.page, pdf.get_y()
    pdf.ln(1)
    if block.heading:
        pdf.write_text(block.heading, 10, bold=True, indent=4)
    pdf.write_text(block.text, 10, indent=4)
    for period in block.periods:
        pdf.write_text(period, 9, indent=4)
    pdf.write_text(label, 8, bold=True, colour=_ACCENT, indent=4)
    if pdf.page == page:
        pdf.set_draw_color(*_ACCENT)
        pdf.set_line_width(0.7)
        pdf.line(_MARGIN + 1, top + 1, _MARGIN + 1, pdf.get_y())
        pdf.set_line_width(0.2)
    pdf.ln(3)


def _draw(pdf: _Pdf, block: Block) -> None:
    match block:
        case TextBlock():
            pdf.write_text(
                block.text, 8.5 if block.small else 10, colour=_MUTED if block.small else _INK
            )
            pdf.ln(1.5)
        case SubheadingBlock():
            pdf.room_for(26)
            pdf.ln(1)
            pdf.write_text(block.text, 12, bold=True)
            pdf.ln(1)
        case TableBlock():
            _table(pdf, block)
        case BirthBlock():
            _birth(pdf, block)
        case ChartsBlock():
            _charts(pdf, block)
        case DashaBlock():
            _dasha(pdf, block)
        case YogaBlock():
            _yoga(pdf, block)
        case ReadingBlock():
            _reading(pdf, block)


def render_horoscope(document: HoroscopeDocument) -> bytes:
    """The PDF's bytes."""
    pdf = _Pdf(document)
    pdf.add_page()
    pdf.write_text(document.title, 22, bold=True, colour=_ACCENT)
    pdf.write_text(document.made_by, 10, colour=_MUTED)
    for section in document.sections:
        if section.new_page:
            pdf.add_page()
        _heading(pdf, section.heading)
        for block in section.blocks:
            _draw(pdf, block)
    return bytes(pdf.output())
