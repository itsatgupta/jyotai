"""NEXT-VOICE: the response models of an answer in the astrologer's voice.

Kept apart from ``application.voice`` (which builds them) so a domain answer
(``composition.models.DetailedComposedAnswer``) can carry them without an import cycle.
"""

from typing import Final, Literal

from pydantic import BaseModel, ConfigDict, Field

VOICE_VERSION: Final = "voice-v1"
VoiceRole = Literal["direct", "chart", "day", "timing", "step", "offer", "reply"]


class VoiceParagraph(BaseModel):
    """One paragraph and what it is for (``reply``: a fixed reply, in its own words)."""

    model_config = ConfigDict(frozen=True, extra="forbid")

    kind: VoiceRole
    text: str = Field(min_length=1)


class VoiceFollowUp(BaseModel):
    """A question of the app's own set the reader can tap.  It stays in English in a Hindi reply:
    the web shows its Hindi and sends this one, so that routing never depends on the language."""

    model_config = ConfigDict(frozen=True, extra="forbid")

    question: str = Field(min_length=1)


class Voice(BaseModel):
    model_config = ConfigDict(frozen=True, extra="forbid")

    response_version: Literal["voice-v1"] = VOICE_VERSION
    paragraphs: tuple[VoiceParagraph, ...] = Field(min_length=1)
    # How the text was made and who approved its wording; absent under a fixed reply.
    note: str | None = Field(default=None, exclude_if=lambda value: value is None)
    # The approved readings the text restates, by id: each is listed in full, with its label, in
    # "What the texts say for your chart".
    reading_ids: tuple[str, ...] = ()
    follow_ups: tuple[VoiceFollowUp, ...] = Field(default=(), max_length=3)
