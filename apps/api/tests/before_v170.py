"""NEXT-V170: the app of release 1.6.0, for the replays of the v59 and earlier baselines: natal
release v12, with the 10th lord in the 7th house paused (``knowledge.admit02_pack_v1``)."""

import sys
from types import ModuleType

import pytest

from astrologer.evidence.interpretation import InterpretationEvidenceBuilder
from astrologer.knowledge import admit02_pack_v1 as v12
from astrologer.knowledge import (
    commentary,
    hindi_expert_texts,
    house_lords,
    plain_words_paraphrases,
)
from astrologer.knowledge import tenth_lord_in_7_pack_v1 as v13
from astrologer.knowledge.tenth_lord_in_7_pack_v1 import RULE_IN_7
from astrologer.localization import expert_texts, localize


def clear() -> None:
    """Every cache that holds a text or a rule of the active release."""
    for cached in (
        localize.translate_text,
        localize._translate_whole,
        expert_texts.admitted_texts,
        plain_words_paraphrases.rule_catalogue,
        commentary.situation_catalogue,
        commentary.held_or_paused_placements,
        hindi_expert_texts.approved_hindi,
        hindi_expert_texts.approved_sentences,
    ):
        cached.cache_clear()


def house_lords_v1() -> house_lords.HouseLordCorpus:
    """The house-lord record of release 1.6.0: the placement held, its verse quoted."""
    corpus = house_lords.active_house_lords()
    records = list(corpus.records)
    index = 9 * 12 + 6
    beside = records[index]
    assert (beside.lord, beside.house, beside.reuses) == (10, 7, (RULE_IN_7,))
    records[index] = beside.model_copy(
        update={"status": "HELD", "reuses": (), "why_held": "The reviewer paused this placement."}
    )
    return corpus.model_copy(update={"version": "v1", "records": tuple(records)})


def hindi_v7() -> hindi_expert_texts.HindiExpertCorpus:
    """The Hindi record without the reading of the 10th lord in the 7th house."""
    corpus = hindi_expert_texts.load_corpus()
    records = tuple(
        r for r in corpus.records if r.source_id != v13.INTERPRETATION_IN_7.interpretation_id
    )
    assert len(records) == len(corpus.records) - 1
    return corpus.model_copy(update={"version": "v7", "records": records})


def _modules() -> list[ModuleType]:
    """The app's modules, and the benchmark, which reads the active release itself."""
    return [
        module
        for name, module in list(sys.modules.items())
        if name.startswith(("astrologer", "consultation_quality_benchmark", "release_190_"))
    ]


def restore(monkeypatch: pytest.MonkeyPatch) -> None:
    earlier = {
        "ACTIVE_PRODUCTION_RELEASE": (v13.ACTIVE_PRODUCTION_RELEASE, v12.ACTIVE_PRODUCTION_RELEASE),
        "WITHHELD_WORDING_RULE_IDS": (v13.WITHHELD_WORDING_RULE_IDS, v12.WITHHELD_WORDING_RULE_IDS),
        "WITHHELD_WORDING_CLAUSES": (v13.WITHHELD_WORDING_CLAUSES, v12.WITHHELD_WORDING_CLAUSES),
    }
    # Every module that imported a name of v13 gets v12's instead.
    for module in _modules():
        for name, (now, then) in earlier.items():
            if getattr(module, name, None) is now:
                monkeypatch.setattr(module, name, then)
    monkeypatch.setattr(
        InterpretationEvidenceBuilder.__init__,
        "__defaults__",
        (v12.ACTIVE_PRODUCTION_RELEASE.manifest,),
    )
    lords = house_lords_v1()
    others = []
    for module in _modules():
        if getattr(module, "active_house_lords", None) is house_lords.active_house_lords:
            others.append(module)
    for module in others:
        monkeypatch.setattr(module, "active_house_lords", lambda: lords)
    hindi = hindi_v7()
    monkeypatch.setattr(hindi_expert_texts, "load_corpus", lambda path=None: hindi)
