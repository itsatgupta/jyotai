"""NEXT-V192 (owner): what a reader sees when the app cannot place a question.

No internal or technical message may reach a user.  A question the router does not recognise, and
a follow-up with nothing to resolve, gets one of these fixed lines, in the reader's language
(``localization.texts_replies``), with whole questions to tap.
"""

from typing import Final

UNRECOGNISED: Final = (
    "That question does not match a part of your chart that this app can answer. You can ask "
    "about career, business, money, marriage, family, children, studies, home and land, travel "
    "and life abroad, friends, spiritual life, the Dasha you are in now, or the year ahead."
)
BEHIND: Final = (
    "The calculated facts and the approved readings behind the answer are listed under it. Open "
    "them there, or ask a new question about any part of life."
)
WHICH_PART: Final = "Which part of the answer do you mean?"
WHICH_YEAR: Final = "Which year do you mean? Please name one year, such as {year}."
NO_MONTH: Final = (
    "No approved timing rule works to the month or the day. Ask which Dasha you are in now to see "
    "your calculated periods."
)
NO_CAREER_TIMING: Final = (
    "For {period}: no approved timing rule for career applies, so the answer gives the calculated "
    "periods only."
)
CAREER_TIMING_UNCHECKED: Final = (
    "For {period}: the approved timing rules for career could not be checked for your chart, so "
    "the answer gives the calculated periods only."
)
ABOUT: Final = "What does my chart say about {area}?"
AREAS: Final = ("career", "marriage", "family")
