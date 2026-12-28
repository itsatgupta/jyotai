"""NEXT-TIMING-FIX: commentaries in the "In plain words" panel, and plain words for the timing
readings still shown.

Owner decisions (Atul, 2026-12-11):

* the panel shows up to two of the astrologer's commentaries per answer, without AI, each with its
  label, after the walkthrough, chosen by the Astrologer's view's own selection (timing rule,
  natal rule, Dasha, synthesis; never a synthesis point where the house lord's own rule is held);
* plain words for P2 and P5 are drafts for the owner: not shown until approved.

P1, P3, P4 and P6 were held here (corpus v2) and are shown again since NEXT-PANEL-FIX
(``test_general_approval``, ``test_panel_fix``).  Every birth here is synthetic; no model is called
(the view runs with the stand-in writer).
"""

import json
import sys
from collections import Counter
from pathlib import Path
from typing import Any

import pytest
from fastapi.testclient import TestClient

from astrologer.application.plain_words_panel import GENERAL_APPROVAL_LEAD, PlainWordsPanel
from astrologer.common.config import Settings
from astrologer.composition.astro_view import AstroViewTrace
from astrologer.composition.models import GENERAL_APPROVAL_LABEL
from astrologer.knowledge.commentary import (
    MAX_COMMENTARIES_PER_VIEW,
    SELECTION_PRIORITY,
    CommentaryContext,
    CommentaryLibrary,
    active_commentary_corpus,
    commentary_violation,
    held_or_paused_placements,
    situation_catalogue,
)
from astrologer.knowledge.plain_words_paraphrases import (
    OWNER_APPROVED_LABEL,
    ParaphraseCorpus,
    active_paraphrase_corpus,
    paraphrase_violation,
    rule_catalogue,
)
from astrologer.knowledge.wording_checks import strict_statement_violation
from astrologer.main import create_app

sys.path.insert(0, str(Path(__file__).resolve().parent))

from test_astro_view_01 import (  # noqa: E402
    QUESTIONS,
    FakeJudge,
    FakeWriter,
    answers,
    client,
    fetch,
    view_writer,
)
from test_commentary_01 import BASELINE_BIRTHS, RICH  # noqa: E402
from test_commentary_02 import HELD_OUT_BIRTHS  # noqa: E402

RECORDS = {record.commentary_id: record for record in active_commentary_corpus().records}
SITUATIONS = {situation.situation_id: situation for situation in situation_catalogue()}
BIRTHS = (*BASELINE_BIRTHS, RICH, *HELD_OUT_BIRTHS)
READING_IDS = (
    "provisional.bphs.timing.career.11th_lord.dasha.v1",
    "provisional.bphs.timing.career.exchange_4_10.4th_lord.md.v1",
    "provisional.bphs.timing.career.exchange_4_10.10th_lord.md.v1",
)


def _public(**values: Any) -> TestClient:
    """The app as the public gets it: the panel on, no preview token, no view."""
    return TestClient(
        create_app(Settings(_env_file=None, llm_enabled=False, plain_words_enabled=True, **values))  # type: ignore[call-arg]
    )


def _commentaries(answer: dict[str, Any]) -> list[dict[str, Any]]:
    return [p for p in answer["plain_words"]["paragraphs"] if p["topic"] == "commentary"]


# --- the panel's commentaries -------------------------------------------------------------------


def test_the_panel_shows_the_commentaries_the_view_would_carry_chart_by_chart() -> None:
    """The same selection: for every chart, area and toggle, the panel's commentaries are the
    view's, in the same order (the view runs with the stand-in writer, no model call)."""
    traces: list[AstroViewTrace] = []
    test_client = client(
        view_writer(FakeWriter(), FakeJudge(), traces=traces), commentary=CommentaryLibrary()
    )
    compared = shown = 0
    for birth in BIRTHS:
        for domain in ("career", "marriage"):
            for provisional in (False, True):
                (answer,) = answers(
                    test_client, QUESTIONS[domain], birth=birth, provisional=provisional
                )
                fetched = fetch(test_client, answer)
                assert fetched is not None
                # The view's input (an identical input is served from the cache, no new trace).
                (view_input,) = {
                    trace.view_input.payload_sha256(): trace.view_input
                    for trace in traces
                    if trace.view_input.payload_sha256() == fetched["input_sha256"]
                }.values()
                view = [c.commentary_id for c in view_input.commentaries]
                panel = [p["commentary"]["commentary_id"] for p in _commentaries(answer)]
                assert panel == view, (birth["birth_date"], domain, provisional)
                compared += 1
                shown += len(panel)
    assert compared == 2 * 2 * len(BIRTHS) and shown >= 12


@pytest.mark.usefixtures("before_v11_reviewed")
@pytest.mark.parametrize("provisional", [False, True])
def test_each_commentary_is_verbatim_labelled_and_after_the_walkthrough(provisional: bool) -> None:
    test_client = _public()
    rank = {kind: index for index, kind in enumerate(SELECTION_PRIORITY)}
    seen = 0
    for birth in BIRTHS:
        for domain in ("career", "marriage"):
            (answer,) = answers(
                test_client, QUESTIONS[domain], birth=birth, provisional=provisional, token=False
            )
            panel = answer["plain_words"]
            assert panel["model_id"] == "none" and "astro_view_ticket" not in answer
            topics = [p["topic"] for p in panel["paragraphs"]]
            found = _commentaries(answer)
            assert len(found) <= MAX_COMMENTARIES_PER_VIEW == 2
            # After the walkthrough (the Lagna and houses, then the Dasha), before the rest.
            walk = [t for t in topics if t in {"derivation", "dasha"}]
            assert topics[: len(walk) + len(found)] == [*walk, *["commentary"] * len(found)]
            kinds = [SITUATIONS[p["commentary"]["commentary_id"]].type for p in found]
            assert [rank[k] for k in kinds] == sorted(rank[k] for k in kinds)
            if found:
                assert panel["commentary_release"] == "jyotish.commentary@v2"
            else:
                assert "commentary_release" not in panel
            for paragraph in found:
                shown = paragraph["commentary"]
                record = RECORDS[shown["commentary_id"]]
                assert paragraph["text"] == record.text
                assert paragraph["badge"] == shown["label"] == GENERAL_APPROVAL_LABEL
                assert shown["reviewer"] == "Pandit Shastri"
                assert shown["sources"] == list(record.sources)
                assert paragraph["cites"] == [f"commentary:{record.commentary_id}"]
                assert commentary_violation(record.text, SITUATIONS[record.commentary_id]) is None
                # Shown by default under the general approval, like every item it covers (a web
                # app older than this field shows the badge too).  NEXT-PANEL-FIX: so is the one
                # on the provisional 7th lord in the 12th, whose rule is under it too.
                assert paragraph["provisional"] is True
                assert paragraph["general_approval"] is True
                seen += 1
    assert seen >= 6


class _Spy(CommentaryLibrary):
    """The shipped library, recording what each answer's conditions read."""

    def __init__(self) -> None:
        super().__init__()
        self.contexts: list[CommentaryContext] = []

    def select(self, context: CommentaryContext, limit: int | None = 2) -> Any:
        self.contexts.append(context)
        return super().select(context, limit)


@pytest.mark.usefixtures("before_v11_reviewed")
def test_never_a_synthesis_point_where_the_house_lords_own_rule_is_held() -> None:
    """On synthetic charts where a synthesis condition holds but the lord sits where that house's
    own natal rule is held or paused, the panel never shows that point (the view's rule)."""
    spy = _Spy()
    test_client = _public()
    test_client.app.state.plain_words_panel = PlainWordsPanel(commentary=spy)  # type: ignore[attr-defined]
    held_out: Counter[str] = Counter()
    for birth in BIRTHS:
        for domain in ("career", "marriage"):
            for provisional in (False, True):
                before = len(spy.contexts)
                (answer,) = answers(
                    test_client,
                    QUESTIONS[domain],
                    birth=birth,
                    provisional=provisional,
                    token=False,
                )
                assert len(spy.contexts) == before + 1
                context = spy.contexts[-1]
                shown = {p["commentary"]["commentary_id"] for p in _commentaries(answer)}
                for situation in situation_catalogue():
                    if situation.type != "synthesis" or situation.domain != domain:
                        continue
                    if situation.condition.holds(context) and situation.held_out(context):
                        held_out[situation.situation_id] += 1
                        assert situation.situation_id not in shown
    assert held_out["career.synthesis.lord10_in_kendra"] > 0
    assert held_out["marriage.synthesis.lord7_in_kendra"] > 0
    assert held_out["marriage.synthesis.lord7_debilitation_sign"] > 0
    assert held_or_paused_placements()[10] == {7, 8}  # the earlier app (NEXT-V170: the 8th)


@pytest.mark.parametrize("domain", ["wealth", "property", "children", "education"])
def test_no_commentary_outside_career_and_marriage(domain: str) -> None:
    (answer,) = answers(_public(), QUESTIONS[domain], birth=RICH, token=False)
    assert answer["plain_words"] and not _commentaries(answer)


@pytest.mark.parametrize(
    "question",
    ["Will I have a son?", "Will I fall ill in 2027?", "Is there mangal dosh in my chart?"],
)
def test_no_panel_and_so_no_commentary_on_a_guarded_reply(question: str) -> None:
    for answer in answers(_public(), question, birth=RICH, token=False):
        assert "plain_words" not in answer


def test_without_a_library_the_panel_is_the_one_before() -> None:
    """The panel with no commentary library is exactly the panel without its commentaries."""
    test_client = _public()
    (answer,) = answers(test_client, QUESTIONS["career"], birth=RICH, token=False)
    assert len(_commentaries(answer)) == 2
    test_client.app.state.plain_words_panel = PlainWordsPanel()  # type: ignore[attr-defined]
    (bare,) = answers(test_client, QUESTIONS["career"], birth=RICH, token=False)
    assert bare["plain_words"]["paragraphs"] == [
        p for p in answer["plain_words"]["paragraphs"] if p["topic"] != "commentary"
    ]
    assert "commentary_release" not in bare["plain_words"]


# --- plain words for the timing readings still shown (drafts) -----------------------------------


def test_the_three_plain_words_passed_every_wording_guard_and_the_owner_approved_them() -> None:
    corpus = active_paraphrase_corpus()
    # v5 (NEXT-PANEL-FIX-2) added the drafts for P1, P3, P4 and P6 (``test_panel_fix_2``); v6
    # (NEXT-MATCHING-01) records the owner's approval of all seven as written, 2026-12-12.
    assert corpus.release_id == "jyotish.plain-words.paraphrases@v6"
    rules = {rule.rule_id: rule for rule in rule_catalogue()}
    readings = [record for record in corpus.records if record.rule_id in READING_IDS]
    assert [record.rule_id for record in readings] == list(READING_IDS)
    for record in readings:
        assert record.status == "OWNER_APPROVED" and record.owner_approval is not None
        assert record.owner_approval.approved_on.isoformat() == "2026-12-12"
        assert not record.owner_approval.edited
        assert record.drafted_by.model_id == "claude-opus-5-5"
        assert paraphrase_violation(record.text, rules[record.rule_id]) is None
        assert strict_statement_violation(record.text) is None
    sheet = (Path(__file__).resolve().parents[3] / "docs/review/plain-words-review.md").read_text()
    for record in readings:
        assert record.text in sheet


def _draft_readings() -> ParaphraseCorpus:
    """The shipped corpus with the three readings' plain words back to DRAFT (in memory only)."""
    corpus = active_paraphrase_corpus()
    return ParaphraseCorpus.model_validate(
        {
            **corpus.model_dump(),
            "records": [
                {**record.model_dump(), "status": "DRAFT", "owner_approval": None}
                if record.rule_id in READING_IDS
                else record.model_dump()
                for record in corpus.records
            ],
        }
    )


# Synthetic births whose 2027 Career answer shows a timing reading (``test_general_approval``).
READING_BIRTHS = {
    "provisional.bphs.timing.career.11th_lord.dasha.v1": ("1970-03-24", "10:00:00"),
    "provisional.bphs.timing.career.exchange_4_10.4th_lord.md.v1": ("1967-03-20", "14:00:00"),
    "provisional.bphs.timing.career.exchange_4_10.10th_lord.md.v1": ("1967-03-30", "14:00:00"),
}


@pytest.mark.usefixtures("before_v11_reviewed")
@pytest.mark.parametrize("reading_id", READING_IDS)
def test_a_reading_shows_its_approved_plain_words_and_a_draft_would_not(
    reading_id: str,
) -> None:
    birth_date, birth_time = READING_BIRTHS[reading_id]
    birth = {
        "birth_date": birth_date,
        "birth_time": birth_time,
        "timezone": "UTC",
        "latitude": 0,
        "longitude": 0,
    }
    test_client = _public()
    (answer,) = answers(test_client, QUESTIONS["career"], birth=birth, token=False)
    assert reading_id in {item["rule_id"] for item in answer["provisional_interpretations"]}
    record = next(r for r in active_paraphrase_corpus().records if r.rule_id == reading_id)
    # As shipped (owner-approved, NEXT-MATCHING-01): under the reading, with its label; a sentence
    # an earlier reading's plain words already said is left out (the P5 pair, say).
    (paragraph,) = [
        p for p in answer["plain_words"]["paragraphs"] if f"paraphrase:{reading_id}" in p["cites"]
    ]
    assert paragraph["topic"] == "provisional" and paragraph["general_approval"] is True
    assert paragraph["badge"] == GENERAL_APPROVAL_LABEL
    lead = GENERAL_APPROVAL_LEAD.format(label=OWNER_APPROVED_LABEL, text="")
    assert paragraph["text"].startswith(lead)
    shown = paragraph["text"].removeprefix(lead).split(". ")
    assert all(part.rstrip(".") in record.text for part in shown)
    # Were the three drafts again (in memory only), nothing of them would be shown.
    test_client.app.state.plain_words_panel = PlainWordsPanel(  # type: ignore[attr-defined]
        paraphrases=_draft_readings(), commentary=CommentaryLibrary()
    )
    (before,) = answers(test_client, QUESTIONS["career"], birth=birth, token=False)
    assert record.text not in json.dumps(before["plain_words"], ensure_ascii=False)
    # Everything else is the panel as before.  P1 and P2 may show on the P5 charts too, and the
    # plain words of every reading shown share a closing sentence, said after the last.
    readings = {
        f"paraphrase:{rule.rule_id}" for rule in rule_catalogue() if rule.kind == "timing_reading"
    }

    def rest(panel: dict[str, Any]) -> list[dict[str, Any]]:
        return [p for p in panel["paragraphs"] if not readings & set(p["cites"])]

    assert rest(answer["plain_words"]) == rest(before["plain_words"])
