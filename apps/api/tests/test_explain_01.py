"""NEXT-EXPLAIN-01 tests that still apply after NEXT-ASTRO-VIEW-01 retired the live explainer:
the glossary (now read by the deterministic panel and the Astrologer's view), the
OpenAI-compatible transport's usage, and the answer endpoints in the threadpool.  The view's own
tests are ``test_astro_view_01.py``."""

import json
from pathlib import Path

import astrologer.api.analyze as analyze_api
from astrologer.composition.comparison_guard import ranking_violation
from astrologer.composition.evaluative_guard import evaluative_violation
from astrologer.composition.models import CompositionProviderRequest
from astrologer.knowledge.glossary import active_glossary

REPO = Path(__file__).resolve().parents[3]


def test_glossary_is_provisional_and_identical_to_the_docs_file() -> None:
    docs = (REPO / "docs/glossary/jyotish-glossary.v2.json").read_bytes()
    packaged = (
        REPO / "apps/api/src/astrologer/knowledge/data/jyotish-glossary.v2.json"
    ).read_bytes()
    assert docs == packaged
    glossary = active_glossary()
    assert glossary.status == "PROVISIONAL"
    # NEXT-ASTRO-VIEW-01: owner-approved on 2026-12-04 (open item 29); the reviewer is pending.
    assert glossary.approvals.project_owner == "approved"
    assert str(glossary.approvals.project_owner_on) == "2026-12-04"
    assert glossary.approvals.reviewer == "pending"
    required = {
        "mahadasha",
        "antardasha",
        "house_lord",
        "karaka",
        "d9",
        "vargottama",
        "dignity",
        "lagna",
        "no_date_or_ranking",
        "provisional",
    }
    assert required <= {entry.id for entry in glossary.entries}


def test_glossary_entries_pass_every_guard_and_state_no_placement() -> None:
    from astrologer.composition.children_guard import child_wording_violation
    from astrologer.composition.plain_words import _entities

    for entry in active_glossary().entries:
        assert child_wording_violation(entry.text) is None, entry.id
        assert ranking_violation(entry.text) is None, entry.id
        assert evaluative_violation(entry.text) is None, entry.id
        # A definition names no sign, and never a planet together with a house (chart content).
        kinds = {kind for kind, _value in _entities(entry.text)}
        assert "S" not in kinds, entry.id
        assert not ("P" in kinds and kinds & {"H", "L"}), entry.id


def test_glossary_vimshottari_matches_the_engine() -> None:
    from astrologer.astrology.dasha import _MAHADASHA_YEARS, DashaLord

    text = next(e.text for e in active_glossary().entries if e.id == "vimshottari")
    order = ", ".join(lord.value.title() for lord in DashaLord)
    assert order in text
    assert ", ".join(str(_MAHADASHA_YEARS[lord]) for lord in list(DashaLord)[:-1]) in text
    assert "365.25 days" in text and "120 years" in text


def test_the_openai_compatible_transport_reports_usage() -> None:
    from io import BytesIO
    from unittest.mock import patch

    from astrologer.composition.openai_compatible import OpenAICompatibleTransport

    body = {
        "choices": [{"message": {"content": "{}"}}],
        "usage": {"prompt_tokens": 1200, "completion_tokens": 300},
    }

    class _Response(BytesIO):
        def __enter__(self) -> "_Response":
            return self

        def __exit__(self, *args: object) -> None:
            return None

    transport = OpenAICompatibleTransport(
        base_url="http://127.0.0.1:9/v1",
        model="m",
        provider_id="local",
        api_key=None,
        timeout_seconds=1,
    )
    request = CompositionProviderRequest(system_instructions="s", user_payload_json="{}")
    with patch(
        "astrologer.composition.openai_compatible.urlopen",
        return_value=_Response(json.dumps(body).encode()),
    ):
        response = transport.complete(request)
    assert (response.input_tokens, response.output_tokens) == (1200, 300)
    body.pop("usage")
    with patch(
        "astrologer.composition.openai_compatible.urlopen",
        return_value=_Response(json.dumps(body).encode()),
    ):
        response = transport.complete(request)
    assert (response.input_tokens, response.output_tokens) == (None, None)


def test_answer_endpoints_run_in_the_threadpool() -> None:
    """A slow model call must never block the event loop (and every other request)."""
    import inspect

    assert not inspect.iscoroutinefunction(analyze_api.analyze)
    assert not inspect.iscoroutinefunction(analyze_api.consultation)
