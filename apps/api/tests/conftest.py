"""Test isolation: no test reads a model key, a preview token or a feature switch from the
developer's shell (NEXT-ASTRO-VIEW-01).  With ``EXPLAINER_API_KEY`` exported, an app built in a
test would otherwise hold a real Anthropic client and could call it."""

import os
import sys
from collections.abc import Iterator

import pytest
from before_v11 import (
    commentary_v2,
    general_approvals_v3,
    general_approvals_v4,
    hindi_v2,
    hindi_v4,
    hindi_v5,
    hindi_v8,
)
from before_v125 import restore as restore_v124_wording
from before_v126 import restore as restore_v125_evidence
from before_v130 import restore as restore_v126_methods
from before_v170 import clear as clear_v170_caches
from before_v170 import restore as restore_v160_release
from before_v184 import restore as restore_v183_hindi
from before_v192 import restore as restore_v190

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


# NEXT-V180: these modules (and the benchmark's replays) compare replies with the approved records
# word for word; the records keep the app's former name, so they read the replies as recorded.
# ``test_v180_brand.py`` proves that a reader gets the same reply with only the name changed.
_READ_AS_RECORDED = frozenset(
    {
        "test_analyze_api",
        "test_astro_view_01",
        "test_children_guard_01",
        "test_commentary_01",
        "test_consultation_quality_benchmark",
        "test_general_approval",
        "test_hindi_01",
        "test_hindi_02",
        "test_launch_01",
        "test_marriage",
        "test_matching_01",
        "test_next_matching_step0",
        "test_next_yogas_step0",
        "test_plain_words_01",
        "test_timing_fix",
        "test_transits_01",
        "test_v123",
        "test_v126",
        "test_v140",
        "test_v150_texts_say",
        "test_vargas_01",
    }
)


@pytest.fixture(autouse=True)
def _replies_as_recorded(request: pytest.FixtureRequest, monkeypatch: pytest.MonkeyPatch) -> None:
    if request.module.__name__.rpartition(".")[2] in _READ_AS_RECORDED:
        from astrologer.common import brand

        monkeypatch.setattr(brand, "shown", lambda text, *, hindi=None: text)


@pytest.fixture
def no_general_approval(monkeypatch: pytest.MonkeyPatch, before_v140: None) -> None:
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
def before_v192(monkeypatch: pytest.MonkeyPatch) -> Iterator[None]:
    """NEXT-V192: release 1.9.0's questions, plain lines and Hindi evidence (``before_v192.py``),
    and the approved Hindi with the brackets NEXT-ADFIXES removed."""
    from astrologer.knowledge import hindi_expert_texts

    hindi = hindi_v8()
    monkeypatch.setattr(hindi_expert_texts, "load_corpus", lambda path=None: hindi)
    restore_v190(monkeypatch)
    clear_v170_caches()
    yield
    monkeypatch.undo()
    clear_v170_caches()


@pytest.fixture
def before_v190(monkeypatch: pytest.MonkeyPatch, before_v192: None) -> None:
    """NEXT-VOICE: the app of release 1.8.5, whose answers have no voice; the v63 baseline
    reproduces byte for byte."""
    from astrologer.application.answer import AskJyotAIService

    monkeypatch.setattr(
        AskJyotAIService, "_with_voice", lambda self, request, analysis, answers: answers
    )


@pytest.fixture
def before_v184(monkeypatch: pytest.MonkeyPatch, before_v190: None) -> Iterator[None]:
    """NEXT-V184: the Hindi replies of release 1.8.3; the v62 baseline reproduces byte for byte."""
    restore_v183_hindi(monkeypatch)
    clear_v170_caches()
    yield
    monkeypatch.undo()
    clear_v170_caches()


@pytest.fixture
def before_v180(monkeypatch: pytest.MonkeyPatch, before_v184: None) -> None:
    """NEXT-V180: the app of release 1.7.0: no "In short", and the horoscope PDF without its cover,
    contents and last page; the v60 baseline reproduces byte for byte."""
    from astrologer.api import horoscope as api
    from astrologer.application import horoscope, in_short
    from astrologer.composition import horoscope_models

    def none(section: str, sentences: object) -> tuple[str, ...]:
        return ()

    monkeypatch.setattr(in_short, "finished", none)
    monkeypatch.setattr(horoscope, "fixed_in_short", none)
    monkeypatch.setattr(horoscope, "_cover", lambda *_: None)
    monkeypatch.setattr(api, "consultation_page", lambda *_: None)
    frame = horoscope_models._NOT_SHOWN | {"contents", "in_short"}
    monkeypatch.setattr(horoscope_models, "_NOT_SHOWN", frame)


@pytest.fixture
def before_v170(monkeypatch: pytest.MonkeyPatch, before_v180: None) -> Iterator[None]:
    """NEXT-V170: the app of release 1.6.0: the 10th lord in the 7th house paused (natal release
    v12); the v59 baseline reproduces byte for byte."""
    restore_v160_release(monkeypatch)
    clear_v170_caches()
    yield
    monkeypatch.undo()
    clear_v170_caches()


@pytest.fixture
def before_v160(monkeypatch: pytest.MonkeyPatch, before_v170: None) -> Iterator[None]:
    """NEXT-V160: the app of release 1.5.0: no house-lord readings on an answer, and the natal
    section repeats a dignity line the chart factors say; the v58 baseline reproduces byte for
    byte (but for the PDF, whose new section stays)."""
    from astrologer.application import domain_pipeline, texts_say
    from astrologer.knowledge import hindi_expert_texts
    from astrologer.localization import localize

    caches = (
        hindi_expert_texts.approved_hindi,
        hindi_expert_texts.approved_sentences,
        localize.translate_text,
        localize._translate_whole,
    )

    def clear() -> None:
        for cached in caches:
            cached.cache_clear()

    monkeypatch.setattr(texts_say, "_house_lord_items", lambda *_: iter(()))
    monkeypatch.setattr(domain_pipeline, "_already_said", lambda sentence, factors: False)
    monkeypatch.setattr(hindi_expert_texts, "_house_lord_hindi", dict)
    clear()
    yield
    monkeypatch.undo()
    clear()


@pytest.fixture
def before_v150(monkeypatch: pytest.MonkeyPatch, before_v160: None) -> None:
    """NEXT-V150: the app of release 1.4.2, without "What the texts say for your chart" on an
    answer; the v57 baseline reproduces byte for byte."""
    from astrologer.application.answer import AskJyotAIService

    monkeypatch.setattr(
        AskJyotAIService,
        "_with_texts_say",
        lambda self, request, selection, answer, context, **_: answer,
    )


@pytest.fixture
def before_v140(monkeypatch: pytest.MonkeyPatch, before_v150: None) -> Iterator[None]:
    """NEXT-GENTLE-LIVE: the app of release 1.3.0: no gentler wording, so every held reading is
    shown nowhere; the v55 baseline reproduces byte for byte."""
    from astrologer.knowledge import gentle_wordings, hindi_expert_texts
    from astrologer.localization import localize

    # The cached functions themselves: a later fixture may put a plain one in their place.
    caches = (
        hindi_expert_texts.approved_hindi,
        hindi_expert_texts.approved_sentences,
        localize.translate_text,
        localize._translate_whole,
    )

    def clear() -> None:
        for cached in caches:
            cached.cache_clear()

    monkeypatch.setattr(
        gentle_wordings, "active_gentle_wordings", lambda: gentle_wordings.NO_GENTLE_WORDINGS
    )
    clear()
    yield
    monkeypatch.undo()
    clear()


@pytest.fixture
def before_v142(monkeypatch: pytest.MonkeyPatch, before_v150: None) -> Iterator[None]:
    """NEXT-V142: the app of release 1.4.0: the 27 gentler wordings awaiting Pandit Shastri's
    review (record v2) under their earlier label; the v56 baseline reproduces byte for byte."""
    from astrologer.knowledge import gentle_wordings, hindi_expert_texts
    from astrologer.knowledge.owner_approval import OWNER_APPROVED, OWNER_FINAL
    from astrologer.localization import localize

    caches = (
        hindi_expert_texts.approved_hindi,
        hindi_expert_texts.approved_sentences,
        localize.translate_text,
        localize._translate_whole,
    )

    def clear() -> None:
        for cached in caches:
            cached.cache_clear()

    records = tuple(
        record.model_copy(update={"status": OWNER_APPROVED})
        if record.status == OWNER_FINAL
        else record
        for record in gentle_wordings.active_gentle_wordings().records
    )
    earlier = gentle_wordings.GentleCorpus(version="v2", records=records)
    monkeypatch.setattr(gentle_wordings, "active_gentle_wordings", lambda: earlier)
    clear()
    yield
    monkeypatch.undo()
    clear()


@pytest.fixture
def before_v130(monkeypatch: pytest.MonkeyPatch, before_v140: None) -> Iterator[None]:
    """NEXT-V130: the app of release 1.2.6: the questions of method open in the evidence, the yogas
    and the divisional charts, and the Hindi of the readings awaiting Pandit Shastri; the v54
    baseline reproduces byte for byte."""
    from astrologer.localization import localize

    def clear() -> None:
        localize.translate_text.cache_clear()
        localize._translate_whole.cache_clear()

    restore_v126_methods(monkeypatch)
    clear()
    yield
    monkeypatch.undo()
    clear()


@pytest.fixture
def before_v126(monkeypatch: pytest.MonkeyPatch, before_v130: None) -> Iterator[None]:
    """NEXT-V126: the app of release 1.2.5: evidence wording that was no longer true (the owner's
    adoption "(pending)" on a reading he approved; nīca-bhaṅga "not calculated"; a reviewed reading
    a commentary cites called provisional); the v53 baseline reproduces byte for byte."""
    from astrologer.localization import localize

    def clear() -> None:
        localize.translate_text.cache_clear()
        localize._translate_whole.cache_clear()

    restore_v125_evidence(monkeypatch)
    clear()
    yield
    monkeypatch.undo()
    clear()


@pytest.fixture
def before_v125(monkeypatch: pytest.MonkeyPatch, before_v126: None) -> Iterator[None]:
    """NEXT-V125: the app of release 1.2.4: wording that no longer matched the review status (the
    evidence notes, the lines that say no reviewed interpretation exists or that a reading is with
    the reviewer); the v52 baseline reproduces byte for byte."""
    from astrologer.localization import localize

    def clear() -> None:
        localize.translate_text.cache_clear()
        localize._translate_whole.cache_clear()

    restore_v124_wording(monkeypatch)
    clear()
    yield
    monkeypatch.undo()
    clear()


@pytest.fixture
def before_v124(monkeypatch: pytest.MonkeyPatch, before_v125: None) -> Iterator[None]:
    """NEXT-V124: the app of release 1.2.3: P1 and P6 under the general approval, and the Hindi of
    their plain words owner-approved; the v51 baseline reproduces byte for byte."""
    from astrologer.application import answer
    from astrologer.knowledge import general_approval, hindi_expert_texts
    from astrologer.localization import localize

    def clear() -> None:
        localize.translate_text.cache_clear()
        localize._translate_whole.cache_clear()

    v4 = general_approvals_v4()
    shipped = general_approval.active_general_approvals

    def register() -> general_approval.GeneralApprovalRegister:
        return v4

    for module in (answer, general_approval):
        # ``no_general_approval``, set up before this fixture, stays in force.
        if module.active_general_approvals is shipped:
            monkeypatch.setattr(module, "active_general_approvals", register)
    hindi = hindi_v5()
    approved = hindi_expert_texts.approved_from(hindi)
    said = hindi_expert_texts.sentence_map(approved)
    monkeypatch.setattr(hindi_expert_texts, "load_corpus", lambda path=None: hindi)
    for module in (hindi_expert_texts, localize):
        monkeypatch.setattr(module, "approved_hindi", lambda: approved)
        monkeypatch.setattr(module, "approved_sentences", lambda: said)
    clear()
    yield
    monkeypatch.undo()
    clear()


@pytest.fixture
def before_v123(monkeypatch: pytest.MonkeyPatch, before_v124: None) -> None:
    """NEXT-V123: the app of release 1.2.2: the notices in a reading's evidence stay in English in a
    Hindi answer; the v50 baseline reproduces byte for byte."""
    from astrologer.localization import localize

    monkeypatch.setattr(localize, "EVIDENCE_NOTICES", {})


@pytest.fixture
def before_v122(monkeypatch: pytest.MonkeyPatch, before_v123: None) -> None:
    """NEXT-V122: the app of release 1.2.1: a source verse, or a note that quotes one, with a word
    of misfortune in Devanagari is shown; the v49 baseline reproduces byte for byte."""
    from astrologer.composition import fear_guard

    monkeypatch.setattr(fear_guard, "SOURCE_FEAR", {})


@pytest.fixture
def before_v11_reviewed(monkeypatch: pytest.MonkeyPatch, before_v122: None) -> Iterator[None]:
    """NEXT-V11-REVIEWED: the app as it was before Pandit Shastri's approval of the packs as a
    whole and the owner's fear sweep: nothing held by the sweep, the readings of the four packs
    owner-approved with his review pending (corpora v2), the readings of Sitting 2 and the
    commentaries under his general approval, and no Hindi of the readings; earlier baselines
    reproduce byte for byte."""
    from astrologer import main
    from astrologer.application import answer, matching, transits, vargas, yogas
    from astrologer.application.plain_words_panel import PlainWordsPanel
    from astrologer.composition import fear_guard, hindi_guard, transit_guard
    from astrologer.knowledge import (
        commentary,
        fear_sweep,
        general_approval,
        hindi_expert_texts,
        plain_words_paraphrases,
        yoga_interpretation,
    )
    from astrologer.knowledge.owner_approval import before_whole_approval
    from astrologer.localization import expert_texts, localize

    def clear() -> None:
        localize.translate_text.cache_clear()
        localize._translate_whole.cache_clear()
        expert_texts.admitted_texts.cache_clear()
        plain_words_paraphrases.rule_catalogue.cache_clear()
        commentary.situation_catalogue.cache_clear()
        commentary.held_or_paused_placements.cache_clear()

    tables: tuple[dict[str, object], ...] = (
        fear_sweep.HOLDS,
        fear_guard.FEAR_SWEEP,
        yoga_interpretation.ELIDED_QUOTES,
    )
    saved = [dict(table) for table in tables]
    for table in tables:
        table.clear()
    monkeypatch.delitem(hindi_guard.HINDI_GUARDS, "fear_sweep")
    monkeypatch.setattr(transit_guard, "transit_children_violation", lambda text: None)
    for module, name in (
        (matching, "active_matching_interpretation"),
        (transits, "active_transit_interpretation"),
        (vargas, "active_varga_interpretation"),
        (yogas, "active_yoga_interpretation"),
    ):
        v2 = before_whole_approval(getattr(module, name)())
        monkeypatch.setattr(module, name, lambda v2=v2: v2)
        home = sys.modules[type(v2).__module__]
        monkeypatch.setattr(home, name, lambda v2=v2: v2)
    v3 = general_approvals_v3()
    shipped_register = general_approval.active_general_approvals
    for module in (answer, general_approval):
        # ``no_general_approval``, set up before this fixture, stays in force.
        if module.active_general_approvals is shipped_register:
            monkeypatch.setattr(module, "active_general_approvals", lambda: v3)
    commentaries = commentary_v2()
    monkeypatch.setattr(commentary, "active_commentary_corpus", lambda: commentaries)
    hindi = hindi_v2()
    approved = hindi_expert_texts.approved_from(hindi)
    said = hindi_expert_texts.sentence_map(approved)
    monkeypatch.setattr(hindi_expert_texts, "load_corpus", lambda path=None: hindi)
    for module in (hindi_expert_texts, localize):
        monkeypatch.setattr(module, "approved_hindi", lambda: approved)
        monkeypatch.setattr(module, "approved_sentences", lambda: said)
    clear()
    # The app built at import holds a commentary library of its own.
    state = main.app.state
    built = state.commentary_library, state.plain_words_panel
    state.commentary_library = commentary.CommentaryLibrary()
    state.plain_words_panel = PlainWordsPanel(commentary=state.commentary_library)
    yield
    state.commentary_library, state.plain_words_panel = built
    monkeypatch.undo()
    for table, content in zip(tables, saved, strict=True):
        table.update(content)
    clear()


@pytest.fixture
def before_v121(monkeypatch: pytest.MonkeyPatch, before_v122: None) -> Iterator[None]:
    """NEXT-V121: the app of release 1.2: the five readings the owner's calibration released held
    again, with their Hindi, and evidence notes that name death or a fall from royal position
    shown; the v48 baseline reproduces byte for byte."""
    from astrologer import main
    from astrologer.application.plain_words_panel import PlainWordsPanel
    from astrologer.composition import fear_guard
    from astrologer.knowledge import (
        commentary,
        fear_sweep,
        hindi_expert_texts,
        plain_words_paraphrases,
    )
    from astrologer.localization import expert_texts, localize

    def clear() -> None:
        localize.translate_text.cache_clear()
        localize._translate_whole.cache_clear()
        expert_texts.admitted_texts.cache_clear()
        plain_words_paraphrases.rule_catalogue.cache_clear()
        commentary.situation_catalogue.cache_clear()
        commentary.held_or_paused_placements.cache_clear()

    for item_id, release in fear_sweep.RELEASED.items():
        monkeypatch.setitem(fear_sweep.HOLDS, item_id, release.hold)
    for kind in ("death", "royal_fall"):
        monkeypatch.delitem(fear_guard.FEAR_SWEEP, kind)
    hindi = hindi_v4()
    approved = hindi_expert_texts.approved_from(hindi)
    said = hindi_expert_texts.sentence_map(approved)
    monkeypatch.setattr(hindi_expert_texts, "load_corpus", lambda path=None: hindi)
    for module in (hindi_expert_texts, localize):
        monkeypatch.setattr(module, "approved_hindi", lambda: approved)
        monkeypatch.setattr(module, "approved_sentences", lambda: said)
    clear()
    state = main.app.state
    built = state.commentary_library, state.plain_words_panel
    state.commentary_library = commentary.CommentaryLibrary()
    state.plain_words_panel = PlainWordsPanel(commentary=state.commentary_library)
    yield
    state.commentary_library, state.plain_words_panel = built
    monkeypatch.undo()
    clear()


@pytest.fixture
def before_enable_all(monkeypatch: pytest.MonkeyPatch, before_v11_reviewed: None) -> Iterator[None]:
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
