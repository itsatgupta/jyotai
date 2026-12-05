"""Test isolation: no test reads a model key, a preview token or a feature switch from the
developer's shell (NEXT-ASTRO-VIEW-01).  With ``EXPLAINER_API_KEY`` exported, an app built in a
test would otherwise hold a real Anthropic client and could call it."""

import os
from collections.abc import Iterator

import pytest

_FROM_THE_SHELL = (
    "ANTHROPIC_API_KEY",
    "EXPLAINER_API_KEY",
    "EXPLAINER_PREVIEW_TOKEN",
    "EXPLAINER_PROVIDER",
    "EXPLAINER_MODEL",
    "EXPLAINER_JUDGE_MODEL",
    "EXPLAINER_ENABLED",
    "EXPLAINER_DAILY_CALL_CAP",
    "ASTRO_VIEW_ENABLED",
    "ASTRO_VIEW_TIMEOUT_SECONDS",
    "PLAIN_WORDS_ENABLED",
    "LLM_ENABLED",
    "LLM_API_KEY",
)


@pytest.fixture(autouse=True)
def _no_keys_or_switches_from_the_shell(monkeypatch: pytest.MonkeyPatch) -> Iterator[None]:
    for name in _FROM_THE_SHELL:
        monkeypatch.delenv(name, raising=False)
    yield


def pytest_configure(config: pytest.Config) -> None:
    """Also before any test module is imported (some build an app at import time)."""
    for name in _FROM_THE_SHELL:
        os.environ.pop(name, None)
