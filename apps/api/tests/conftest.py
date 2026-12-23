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


@pytest.fixture
def no_general_approval(monkeypatch: pytest.MonkeyPatch) -> None:
    """NEXT-GENERAL-APPROVAL: answers built as if the reviewer had approved none of the review
    packs: every provisional item is a DRAFT, shown only with the beta toggle."""
    from astrologer.application import answer
    from astrologer.knowledge.general_approval import NO_GENERAL_APPROVAL

    monkeypatch.setattr(answer, "active_general_approvals", lambda: NO_GENERAL_APPROVAL)


@pytest.fixture
def before_next_matching(monkeypatch: pytest.MonkeyPatch) -> None:
    """NEXT-MATCHING-01: the panel and the view as they were before the owner approved the plain
    words of the seven Career timing readings (A41-A47, paraphrase corpus v5, all seven DRAFT) and
    before a sentence was said once in the view: earlier baselines reproduce byte for byte."""
    from astrologer.application import plain_words_panel
    from astrologer.composition import astro_view
    from astrologer.knowledge.plain_words_paraphrases import (
        ParaphraseCorpus,
        active_paraphrase_corpus,
    )

    corpus = active_paraphrase_corpus()
    v5 = ParaphraseCorpus.model_validate(
        {
            **corpus.model_dump(),
            "version": "v5",
            "records": [
                {**record.model_dump(), "status": "DRAFT", "owner_approval": None}
                if record.kind == "timing_reading"
                else record.model_dump()
                for record in corpus.records
            ],
        }
    )
    monkeypatch.setattr(plain_words_panel, "active_paraphrase_corpus", lambda: v5)

    def every_sentence(
        paragraphs: list[str], texts: dict[str, str], *, with_segments: bool
    ) -> tuple[list[str], list[object]]:
        segments = [astro_view._segments(p, texts) if with_segments else () for p in paragraphs]
        return list(paragraphs), segments

    monkeypatch.setattr(astro_view, "said_once_in_view", every_sentence)


@pytest.fixture
def before_next_yogas(monkeypatch: pytest.MonkeyPatch) -> None:
    """NEXT-YOGAS-01: answers as they were before the yogas and step 0: no yogas beside a Career
    or Wealth answer, and the guna milan and Mangal lines as they read in NEXT-MATCHING-01 (they
    pointed nowhere); earlier baselines reproduce byte for byte."""
    import dataclasses

    from astrologer.application import answer, domains, marriage

    monkeypatch.setattr(answer, "answer_yogas", lambda *args, **kwargs: None)
    old = {
        marriage.MarriageScope.COMPATIBILITY: (
            "Compatibility and guna milan need both partners' charts, and JyotAI reads one chart "
            "only, so it can't assess a match."
        ),
        marriage.MarriageScope.MANGAL: (
            "JyotAI doesn't offer Mangal (Mars) checks for marriage; no reviewed method for them "
            "is in the app."
        ),
    }
    for scope, line in old.items():
        monkeypatch.setitem(marriage.OUT_OF_SCOPE_REPLIES, scope, line)
    # The domain's configuration holds the replies it was built with: rebuild it with these.
    config = dataclasses.replace(
        marriage.MARRIAGE_DOMAIN,
        out_of_scope=tuple(
            (scope, pattern, old.get(marriage.MarriageScope(scope), reply))
            for scope, pattern, reply in marriage.MARRIAGE_DOMAIN.out_of_scope
        ),
    )
    monkeypatch.setattr(marriage, "MARRIAGE_DOMAIN", config)
    monkeypatch.setitem(domains.DOMAIN_CONFIGS, config.domain, config)


@pytest.fixture
def before_next_vargas(monkeypatch: pytest.MonkeyPatch, before_enable_all: None) -> None:
    """NEXT-VARGAS-01: answers as they were before the divisional facts: no ``varga_factors``
    section in a Wealth, Property, Children or Education answer and no walkthrough beside it;
    earlier baselines reproduce byte for byte."""
    import dataclasses

    from astrologer.application import answer, domains

    monkeypatch.setattr(answer, "answer_vargas", lambda *args, **kwargs: None)
    for domain, config in list(domains.DOMAIN_CONFIGS.items()):
        if config.varga_factors is not None:
            monkeypatch.setitem(
                domains.DOMAIN_CONFIGS, domain, dataclasses.replace(config, varga_factors=None)
            )


@pytest.fixture
def before_enable_all(monkeypatch: pytest.MonkeyPatch) -> Iterator[None]:
    """NEXT-V1-ENABLE-ALL: the app as it was before the owner approved the drafts awaiting Pandit
    Shastri: the readings of the four packs (corpora v1) and the Hindi of the expert-held texts
    are DRAFT and shown nowhere; earlier baselines reproduce byte for byte."""
    from astrologer.application import matching, transits, vargas, yogas
    from astrologer.knowledge import hindi_expert_texts
    from astrologer.knowledge.owner_approval import before_owner_approval
    from astrologer.localization import localize

    def clear() -> None:
        localize.translate_text.cache_clear()
        localize._translate_whole.cache_clear()

    for module, name in (
        (matching, "active_matching_interpretation"),
        (transits, "active_transit_interpretation"),
        (vargas, "active_varga_interpretation"),
        (yogas, "active_yoga_interpretation"),
    ):
        v1 = before_owner_approval(getattr(module, name)()).model_copy(update={"version": "v1"})
        monkeypatch.setattr(module, name, lambda v1=v1: v1)
    for module in (hindi_expert_texts, localize):
        monkeypatch.setattr(module, "approved_hindi", dict)
        monkeypatch.setattr(module, "approved_sentences", dict)
    clear()
    yield
    monkeypatch.undo()
    clear()


def pytest_configure(config: pytest.Config) -> None:
    """Also before any test module is imported (some build an app at import time)."""
    for name in _FROM_THE_SHELL:
        os.environ.pop(name, None)
