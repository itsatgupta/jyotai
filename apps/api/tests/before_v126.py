"""NEXT-V126: the evidence wording of release 1.2.5 that was no longer true, for the replays of the
earlier baselines (the ``before_v126`` fixture): the owner's adoption "(pending)" on every reading,
a commentary that says JyotAI does not calculate nīca-bhaṅga, and a reviewed reading a commentary
cites called provisional."""

import pytest


def restore(monkeypatch: pytest.MonkeyPatch) -> None:
    """The app with the evidence wording of release 1.2.5."""
    from astrologer.knowledge import commentary, review_status
    from astrologer.localization import localize

    monkeypatch.setattr(review_status, "author_line", lambda register, item: _author(item))
    monkeypatch.setattr(commentary, "_as_now", lambda record: record)
    monkeypatch.setattr(localize, "_author_hindi", lambda text: None)


def _author(item: object) -> str:
    return str(item.justification.author)  # type: ignore[attr-defined]
