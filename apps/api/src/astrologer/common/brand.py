"""NEXT-V180 (owner decision, Atul, 2026-12-29): the app is called AstroAtul (astroatul.com).

The approved and reviewed texts were written, signed off and bound by SHA-256 under the app's
former name.  The owner decided that the name may be replaced inside them as a **name-only** change,
no other word touched.  So the records stay byte for byte as they were approved, and the name is
replaced here, once, as a text leaves the server: in every JSON response (:class:`BrandMiddleware`)
and in the PDF's document (``application.horoscope``).  ``docs/review/brand-rename.md`` lists every
such text; ``tests/test_v180_brand.py`` proves that only the name differs.

A text in Devanagari gets the Hindi spelling, any other the Latin one.  What the reader typed
(their question, a name, a place) is theirs and is never changed.  Identifiers (``jyotai-…``, the
preview header, the repository's name) keep the former name on purpose.
"""

import json
import re
from typing import Any, Final

from starlette.datastructures import MutableHeaders
from starlette.types import ASGIApp, Message, Receive, Scope, Send

APP_NAME: Final = "AstroAtul"
APP_NAME_HINDI: Final = "एस्ट्रोअतुल"
WEBSITE: Final = "astroatul.com"
WEBSITE_URL: Final = f"https://{WEBSITE}"
FORMER_NAME: Final = "JyotAI"

# The reader's own words in a response.
READERS_WORDS: Final[frozenset[str]] = frozenset(
    {
        "question",
        "display_name",
        "place_name",
        "values_as_entered",
        "name_as_entered",
        "shown_as_entered",
        "url_as_entered",
    }
)
_DEVANAGARI: Final = re.compile("[\u0900-\u097f]")


def is_hindi(text: str) -> bool:
    return _DEVANAGARI.search(text) is not None


def shown(text: str, *, hindi: bool | None = None) -> str:
    """``text`` with the app's name as readers see it; nothing else changes.

    ``hindi``: the language of the response, when known: an English sentence that quotes a word in
    Devanagari keeps the Latin name.  In a Hindi response each text decides for itself (one with no
    Hindi yet stays in English)."""
    if FORMER_NAME not in text:
        return text
    use_hindi = is_hindi(text) if hindi is None or hindi else False
    return text.replace(FORMER_NAME, APP_NAME_HINDI if use_hindi else APP_NAME)


def as_approved(text: str) -> str:
    """The text as its approval was recorded, under the former name."""
    return text.replace(APP_NAME_HINDI, FORMER_NAME).replace(APP_NAME, FORMER_NAME)


def shown_payload(value: Any, *, hindi: bool) -> Any:
    """A JSON value with every text's name replaced, but for the reader's own words."""
    if isinstance(value, str):
        return shown(value, hindi=hindi)
    if isinstance(value, dict):
        return {
            key: item if key in READERS_WORDS else shown_payload(item, hindi=hindi)
            for key, item in value.items()
        }
    if isinstance(value, list):
        return [shown_payload(item, hindi=hindi) for item in value]
    return value


def shown_response(payload: Any) -> Any:
    """A whole JSON response; a Hindi one carries its ``localization`` block."""
    hindi = isinstance(payload, dict) and payload.get("localization") is not None
    return shown_payload(payload, hindi=hindi)


class BrandMiddleware:
    """Replaces the app's former name in every JSON response, errors included."""

    def __init__(self, app: ASGIApp) -> None:
        self.app = app

    async def __call__(self, scope: Scope, receive: Receive, send: Send) -> None:
        if scope["type"] != "http":
            await self.app(scope, receive, send)
            return
        start: Message | None = None
        chunks: list[bytes] = []

        async def renamed_send(message: Message) -> None:
            nonlocal start
            if message["type"] == "http.response.start":
                headers = MutableHeaders(raw=message["headers"])
                if headers.get("content-type", "").startswith("application/json"):
                    start = message
                    return
            elif message["type"] == "http.response.body" and start is not None:
                chunks.append(message.get("body", b""))
                if message.get("more_body", False):
                    return
                body = b"".join(chunks)
                if FORMER_NAME.encode() in body:
                    payload = shown_response(json.loads(body))
                    body = json.dumps(
                        payload, ensure_ascii=False, allow_nan=False, separators=(",", ":")
                    ).encode()
                MutableHeaders(raw=start["headers"])["content-length"] = str(len(body))
                await send(start)
                await send({"type": "http.response.body", "body": body})
                return
            await send(message)

        await self.app(scope, receive, renamed_send)
