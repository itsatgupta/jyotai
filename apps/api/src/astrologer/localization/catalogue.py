"""NEXT-HINDI-01: every Hindi text the localization layer can show, by area (owner-approved).

Each area module lists ``(English template, Hindi template)`` pairs, or triples whose third item
names the Hindi guards a fixed one-line reply may use (it must name what it declines: the health
line names illness, the child-sex line a child's sex).  The English template is the app's own
fixed sentence with its values as slots (``localization.patterns``).  The owner signed the Hindi
off in Part H (``docs/review/hindi-texts-review.md``): every text as written, 2026-12-23
("owner-approved, not independently certified"); a text added later is DRAFT, in use, until
ticked there.
"""

from typing import Final

from astrologer.composition.hindi_guard import allow_line
from astrologer.localization import (
    texts_answers,
    texts_charts,
    texts_in_short,
    texts_notices,
    texts_panel,
    texts_pdf,
    texts_replies,
    texts_voice,
)
from astrologer.localization.models import CATALOGUE_VERSION
from astrologer.localization.patterns import Entry, compile_entry

__all__ = ["CATALOGUE", "CATALOGUE_VERSION"]


AREAS: Final = (
    ("answers", texts_answers.TEXTS),
    ("replies", texts_replies.TEXTS),
    (
        "panel",
        (*texts_panel.TEXTS, *texts_panel.TEXTS_SAY_TEXTS, *texts_panel.HOUSE_LORD_TEXTS),
    ),
    ("charts", texts_charts.TEXTS),
    ("in_short", texts_in_short.TEXTS),
    ("voice", texts_voice.TEXTS),
    ("pdf", (*texts_pdf.TEXTS, *texts_pdf.V180_TEXTS, *texts_pdf.DISCLAIMER_TEXTS)),
    (
        "notices",
        (
            *texts_notices.TEXTS,
            *texts_notices.REVIEW_NOTE_TEXTS,
            *texts_notices.AUTHOR_TEXTS,
            *texts_notices.GENTLE_TEXTS,
        ),
    ),
)


def _entries() -> tuple[Entry, ...]:
    entries: list[Entry] = []
    for area, texts in AREAS:
        for item in texts:
            en, hi = item[0], item[1]
            if len(item) == 3:
                for sentence in hi.replace("। ", "।\n").splitlines():
                    allow_line(sentence.strip(), *item[2])
            entries.append(compile_entry(area, en, hi))
    return tuple(entries)


CATALOGUE: Final[tuple[Entry, ...]] = _entries()
