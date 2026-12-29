"""NEXT-V180 (owner's brief, 2026-12-29): the horoscope PDF's last page, the personal consultation.

A human service, kept apart from the calculated answers.  The wording is the web's own section
(``apps/web/src/lib/site.ts``); the contacts are the owner's settings, checked as the web checks
them, and a missing or malformed one is left out."""

import re
from typing import Final

from astrologer.composition.horoscope_models import Consultation, ContactLink

HEADING: Final = "Personal consultation"
OFFER: Final = (
    "An astro consultant speaks with you directly and answers your questions. This is a human "
    "service."
)
APART: Final = (
    "It is separate from the answers in this app. Those are calculated from your birth details and "
    "approved texts, and they keep their limits."
)
NO_CONTACT: Final = "Contact details are not available here yet."
NOTE: Final = "Personal consultations are arranged directly and are not part of the app."
_EMAIL: Final = re.compile(r"[^\s@<>?&\"',;:]+@[^\s@<>?&\"',;:]+\.[^\s@<>?&\"',;:]+")


def consultation_page(whatsapp: str, email: str) -> Consultation:
    links: list[ContactLink] = []
    digits = re.sub(r"[\s()-]", "", whatsapp.strip().removeprefix("+"))
    if re.fullmatch(r"[1-9]\d{9,14}", digits):
        links.append(
            ContactLink(
                name="WhatsApp",
                shown_as_entered=f"+{digits}",
                url_as_entered=f"https://wa.me/{digits}",
            )
        )
    if _EMAIL.fullmatch(address := email.strip()):
        links.append(
            ContactLink(name="Email", shown_as_entered=address, url_as_entered=f"mailto:{address}")
        )
    lines = (OFFER, APART, *(() if links else (NO_CONTACT,)), NOTE)
    return Consultation(heading=HEADING, lines=lines, links=tuple(links))
