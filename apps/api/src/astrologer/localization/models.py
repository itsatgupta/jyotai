"""NEXT-HINDI-01: the ``localization`` block a Hindi response carries (never an English one)."""

from typing import Any, Final, Literal

from pydantic import BaseModel, ConfigDict, Field

Language = Literal["en", "hi"]
CATALOGUE_VERSION: Final = "hindi-texts-v1"


class Localization(BaseModel):
    """What a Hindi response carries beside its texts: the expert-held English texts it kept
    (shown with one Hindi note that their Hindi versions await expert review), any sentence it
    could not translate, and whether it fell back to English (a Hindi text failed its guard)."""

    model_config = ConfigDict(frozen=True, extra="forbid")

    language: Literal["hi"] = "hi"
    texts_version: str = CATALOGUE_VERSION
    english_pending_review: tuple[str, ...] = ()
    pending_note: str | None = None
    # NEXT-V1-ENABLE-ALL: the Hindi of a rule text, its plain words or a commentary is shown on the
    # owner's approval, Pandit Shastri's review pending: one note says so.
    owner_approved_note: str | None = Field(default=None, exclude_if=lambda value: value is None)
    # NEXT-V130: a reading's Hindi is shown, which Pandit Shastri confirmed: his label, its date.
    hindi_reviewed_note: str | None = Field(default=None, exclude_if=lambda value: value is None)
    untranslated: tuple[str, ...] = ()
    fallback: Literal["english"] | None = None


def localization_field() -> Any:
    """The optional ``localization`` field: serialized only on a Hindi response."""
    return Field(default=None, exclude_if=lambda value: value is None)


def language_field() -> Any:
    """The request's ``language``: "en" (default; every response as before) or "hi"."""
    return Field(default="en")
