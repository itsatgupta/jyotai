"""NEXT-EXPLAIN-01: the fixed plain-words glossary (``jyotish.glossary.plain-words@v2``).

The "In plain words" explainer may explain a term only from this glossary.  Every entry
describes JyotAI's calculation method or a display convention; none interprets a planet,
house or sign.  The whole glossary is PROVISIONAL until the project owner and the reviewer
approve it.  The canonical file is ``docs/glossary/jyotish-glossary.v2.json``; the API ships
an identical copy beside this module (a test fails when they differ).  v2 (NEXT-PLAINWORDS-02,
2026-12-03, owner instruction) rewords the last sentence of ``calculated_fact`` only; v1 stays
unchanged in ``docs/glossary/jyotish-glossary.v1.json``.
"""

import json
from datetime import date
from functools import cache
from importlib import resources
from typing import Final, Literal

from pydantic import BaseModel, ConfigDict, Field, model_validator

GLOSSARY_FILE: Final = "jyotish-glossary.v2.json"
GLOSSARY_CITE_PREFIX: Final = "G:"


class _Frozen(BaseModel):
    model_config = ConfigDict(frozen=True, extra="forbid")


class GlossaryApprovals(_Frozen):
    project_owner: Literal["pending", "approved"]
    reviewer: Literal["pending", "approved"]
    # NEXT-PLAINWORDS-01: the date the owner approved every entry (open item 29); recorded by
    # ``python -m astrologer.knowledge.plain_words_review --apply`` together with
    # ``project_owner: approved``.  The status stays PROVISIONAL until the reviewer approves.
    project_owner_on: date | None = None

    @model_validator(mode="after")
    def _owner_date_with_owner_approval(self) -> "GlossaryApprovals":
        if (self.project_owner == "approved") != (self.project_owner_on is not None):
            raise ValueError("the owner's approval date is recorded with the owner's approval")
        return self


class GlossaryEntry(_Frozen):
    id: str = Field(pattern=r"^[a-z][a-z0-9_]*$", max_length=40)
    term: str = Field(min_length=1, max_length=80)
    aliases: tuple[str, ...] = Field(min_length=1)
    text: str = Field(min_length=1, max_length=900)

    @property
    def cite_id(self) -> str:
        return f"{GLOSSARY_CITE_PREFIX}{self.id}"


class Glossary(_Frozen):
    glossary_id: Literal["jyotish.glossary.plain-words"]
    version: str = Field(pattern=r"^v\d+$")
    status: Literal["PROVISIONAL", "APPROVED"]
    language: Literal["en"]
    drafted_by: str
    approvals: GlossaryApprovals
    note: str
    entries: tuple[GlossaryEntry, ...] = Field(min_length=1)

    @model_validator(mode="after")
    def _approved_only_with_both_approvals(self) -> "Glossary":
        ids = [entry.id for entry in self.entries]
        if len(ids) != len(set(ids)):
            raise ValueError("glossary entry ids must be unique")
        approved = self.approvals.project_owner == self.approvals.reviewer == "approved"
        if (self.status == "APPROVED") != approved:
            raise ValueError("a glossary is APPROVED only with owner and reviewer approval")
        return self

    def entry(self, entry_id: str) -> GlossaryEntry | None:
        return next((entry for entry in self.entries if entry.id == entry_id), None)


@cache
def active_glossary() -> Glossary:
    """The packaged glossary (loaded once)."""
    text = resources.files("astrologer.knowledge.data").joinpath(GLOSSARY_FILE).read_text("utf-8")
    return Glossary.model_validate(json.loads(text))
