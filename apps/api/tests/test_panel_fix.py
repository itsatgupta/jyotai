"""NEXT-PANEL-FIX: owner decisions of 2026-12-12 (Atul).

1. P1, P3, P4 and P6 are shown again under the reviewer's general approval, as before
   NEXT-TIMING-FIX (``test_general_approval``; the review pack still asks about them first:
   ``test_commentary_02``).
2. The commentary on the 7th lord in the 12th (v.56) shows by default, in the panel and the view,
   since its rule now does: a commentary on a provisional rule holds wherever the reader sees the
   rule (by default under the general approval, a draft one only with the toggle).
3. A running-period (Dasha) commentary about the 10th or the 7th lord is held out wherever that
   lord sits in a placement whose own natal rule is held or paused, as a synthesis point already is.
4. The Marriage panel was checked for a repeated "Rahu and Ketu rule no sign here" line: it states
   it once (the house-lord glossary entry, chosen at most once).  No panel repeats a sentence of
   its own; the one repeat found came from two owner-approved Wealth paraphrases ending "This is
   what the text says."  NEXT-PANEL-FIX-2 (owner decision, 2026-12-12): such a shared closing
   sentence is rendered only after the last of them, so no panel repeats a sentence at all.

Every birth here is synthetic (0°, 0°, UTC unless the shared fixtures say otherwise); no model is
called (the view runs with the stand-in writer).
"""

import re
import sys
from collections import Counter
from collections.abc import Mapping
from pathlib import Path
from typing import Any

import pytest

from astrologer.application.plain_words_panel import PlainWordsPanel
from astrologer.composition.astro_view import AstroViewTrace
from astrologer.composition.models import GENERAL_APPROVAL_LABEL
from astrologer.knowledge import commentary as commentary_module
from astrologer.knowledge.commentary import (
    CommentaryContext,
    CommentaryLibrary,
    held_or_paused_placements,
    situation_catalogue,
)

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
from test_timing_fix import BIRTHS, _commentaries, _public, _Spy  # noqa: E402

SITUATIONS = {situation.situation_id: situation for situation in situation_catalogue()}
LORD7_IN_12 = "marriage.natal.lord7_in_12"


def _birth(birth_date: str, birth_time: str) -> dict[str, Any]:
    return {
        "birth_date": birth_date,
        "birth_time": birth_time,
        "timezone": "UTC",
        "latitude": 0,
        "longitude": 0,
    }


# The 7th lord in the 12th (v.56, a provisional rule under the general approval).
V56_BIRTH = _birth("1970-03-24", "10:00:00")
# The Mahadasha or Antardasha running on the answer's date (2026-12-05) belongs to the 10th or the
# 7th lord, which sits where its own natal rule is held or paused.
DASHA_HELD_BIRTHS: Mapping[str, tuple[dict[str, Any], int]] = {
    "career.dasha.mahadasha_of_lord10": (_birth("1957-11-07", "17:00:00"), 8),
    "career.dasha.antardasha_of_lord10": (_birth("1968-04-09", "15:00:00"), 8),
    "marriage.dasha.mahadasha_of_lord7": (_birth("1977-07-03", "07:00:00"), 1),
    "marriage.dasha.antardasha_of_lord7": (_birth("1966-08-27", "22:00:00"), 4),
}
NEW_BIRTHS = (V56_BIRTH, *(birth for birth, _ in DASHA_HELD_BIRTHS.values()))


def _spied(*, provisional: bool, birth: dict[str, Any], domain: str) -> tuple[Any, Any]:
    """The answer and what its commentary conditions read."""
    spy = _Spy()
    test_client = _public()
    test_client.app.state.plain_words_panel = PlainWordsPanel(commentary=spy)  # type: ignore[attr-defined]
    (answer,) = answers(
        test_client, QUESTIONS[domain], birth=birth, provisional=provisional, token=False
    )
    return answer, spy.contexts[-1]


# --- 2. the commentary on the 7th lord in the 12th shows by default ------------------------------


@pytest.mark.usefixtures("before_v11_reviewed")
@pytest.mark.parametrize("provisional", [False, True])
def test_the_v56_commentary_shows_by_default_where_its_rule_does(provisional: bool) -> None:
    answer, context = _spied(provisional=provisional, birth=V56_BIRTH, domain="marriage")
    assert context.facts["jyotish.d1.house_lord.7.placement_house"] == 12
    (rule,) = [i for i in answer["provisional_interpretations"] if i["kind"] == "rule"]
    assert rule["rule_id"] == SITUATIONS[LORD7_IN_12].rule_id
    assert rule["approval"] == "REVIEWER_GENERAL_APPROVAL"
    assert rule["rule_id"] in context.provisional_rule_ids
    (paragraph,) = [
        p for p in _commentaries(answer) if p["commentary"]["commentary_id"] == LORD7_IN_12
    ]
    # Labelled like every item under the general approval, so the web shows it by default.
    assert paragraph["general_approval"] is True and paragraph["provisional"] is True
    assert paragraph["badge"] == paragraph["commentary"]["label"] == GENERAL_APPROVAL_LABEL
    assert paragraph["rule_ids"] == [f"{rule['rule_id']}@{rule['rule_version']}"]


@pytest.mark.usefixtures("before_v11_reviewed")
def test_a_draft_rule_still_needs_the_toggle_for_its_commentary(no_general_approval: None) -> None:
    """With no general approval the rule is a DRAFT: its commentary only with the toggle, and not
    labelled as shown by default (the web hides it while the toggle is off)."""
    off, context = _spied(provisional=False, birth=V56_BIRTH, domain="marriage")
    assert not context.provisional_rule_ids
    assert LORD7_IN_12 not in {p["commentary"]["commentary_id"] for p in _commentaries(off)}
    on, context = _spied(provisional=True, birth=V56_BIRTH, domain="marriage")
    assert SITUATIONS[LORD7_IN_12].rule_id in context.provisional_rule_ids
    (paragraph,) = [p for p in _commentaries(on) if p["commentary"]["commentary_id"] == LORD7_IN_12]
    # Not labelled as shown by default (the API leaves the flag out when it is false).
    assert paragraph["provisional"] is True and not paragraph.get("general_approval", False)


@pytest.mark.usefixtures("before_v11_reviewed")
def test_the_view_carries_the_panels_commentaries_on_the_new_charts() -> None:
    """As ``test_timing_fix`` does for its charts: on each chart of this task, both areas, toggle
    off and on, the view's commentaries are the panel's (stand-in writer, no model call); the v.56
    commentary is in the view with the toggle off, bound to the provisional item it goes with."""
    traces: list[AstroViewTrace] = []
    test_client = client(
        view_writer(FakeWriter(), FakeJudge(), traces=traces), commentary=CommentaryLibrary()
    )
    v56_in_view_by_default = False
    for birth in NEW_BIRTHS:
        for domain in ("career", "marriage"):
            for provisional in (False, True):
                (answer,) = answers(
                    test_client, QUESTIONS[domain], birth=birth, provisional=provisional
                )
                fetched = fetch(test_client, answer)
                assert fetched is not None
                (view_input,) = {
                    trace.view_input.payload_sha256(): trace.view_input
                    for trace in traces
                    if trace.view_input.payload_sha256() == fetched["input_sha256"]
                }.values()
                view = [c.commentary_id for c in view_input.commentaries]
                panel = [p["commentary"]["commentary_id"] for p in _commentaries(answer)]
                assert panel == view, (birth["birth_date"], domain, provisional)
                for item in view_input.commentaries:
                    if item.commentary_id == LORD7_IN_12 and not provisional:
                        v56_in_view_by_default = True
                        assert item.goes_with is not None and item.goes_with.startswith("prov:")
                        # NEXT-PANEL-FIX-2: its rule as a reading under general approval (input
                        # v8, labelled), not as a draft the toggle adds.
                        (rule,) = [r for r in view_input.rules if r.ref == item.goes_with]
                        assert rule.general_approval and view_input.v8
                        assert view_input.include_provisional is False
    assert v56_in_view_by_default


# --- 3. no Dasha commentary where the lord's own placement rule is held --------------------------


@pytest.mark.usefixtures("before_v11_reviewed")
def test_running_period_commentaries_about_a_house_lord_carry_their_house() -> None:
    dasha = [s for s in situation_catalogue() if s.type == "dasha_role"]
    assert {s.situation_id: s.lord_of for s in dasha} == {
        "career.dasha.mahadasha_of_lord10": 10,
        "career.dasha.antardasha_of_lord10": 10,
        "marriage.dasha.mahadasha_of_lord7": 7,
        "marriage.dasha.antardasha_of_lord7": 7,
        # The kāraka has no house, like the Venus dignity points (NEXT-PANEL-FIX-2: held out
        # where Venus is also the 7th lord in a held placement, ``karaka_lord_of``).
        "marriage.dasha.mahadasha_of_venus": None,
        "marriage.dasha.antardasha_of_venus": None,
    }
    for situation in dasha:
        exclusion = situation.exclusion()
        if situation.lord_of == 10:
            assert exclusion == (
                "the 10th lord in the 7th or 8th house (that placement's own natal rule is held "
                "or paused)"  # the earlier app (the fixture); since NEXT-V170 only the 8th
            )
        elif situation.lord_of == 7:
            assert exclusion is not None and exclusion.startswith(
                "the 7th lord in the 1st, 2nd, 4th, 6th, 7th, 8th, 9th or 10th house"
            )
        else:
            assert situation.karaka_lord_of == 7
            assert exclusion is not None and exclusion.startswith(
                "Venus as the 7th lord in the 1st, 2nd, 4th, 6th, 7th, 8th, 9th or 10th house"
            )


def _context(*, md: str, placed: int) -> CommentaryContext:
    return CommentaryContext(
        domain="career",
        facts={
            "jyotish.d1.house.10.lord": "saturn",
            "jyotish.d1.house_lord.10.placement_house": placed,
        },
        running_md_lord=md,
        running_ad_lord="moon",
    )


@pytest.mark.parametrize(("placed", "held"), [(7, False), (8, True), (9, False), (4, False)])
def test_a_running_period_of_the_10th_lord_is_held_out_in_the_8th(placed: int, held: bool) -> None:
    situation = SITUATIONS["career.dasha.mahadasha_of_lord10"]
    context = _context(md="saturn", placed=placed)
    assert situation.condition.holds(context)
    assert situation.held_out(context) is held
    assert situation.holds(context) is not held
    # The condition that does not hold is not held out into holding.
    assert not situation.holds(_context(md="mars", placed=placed))


@pytest.mark.parametrize("situation_id", list(DASHA_HELD_BIRTHS))
def test_no_dasha_commentary_where_the_lords_own_placement_rule_is_held(
    situation_id: str, monkeypatch: pytest.MonkeyPatch
) -> None:
    """On a synthetic chart where the period runs and the lord sits in a held placement, the
    panel never shows the commentary; with no placement held (only here) it would."""
    birth, placement = DASHA_HELD_BIRTHS[situation_id]
    situation = SITUATIONS[situation_id]
    assert situation.lord_of is not None
    assert placement in held_or_paused_placements()[situation.lord_of]
    for provisional in (False, True):
        answer, context = _spied(provisional=provisional, birth=birth, domain=situation.domain)
        assert context.facts[f"jyotish.d1.house_lord.{situation.lord_of}.placement_house"] == (
            placement
        )
        assert situation.condition.holds(context) and situation.held_out(context)
        assert situation_id not in {p["commentary"]["commentary_id"] for p in _commentaries(answer)}
    # The control: had the placement no held rule, the commentary would have its place here.
    monkeypatch.setattr(commentary_module, "held_or_paused_placements", lambda: {})
    answer, _ = _spied(provisional=False, birth=birth, domain=situation.domain)
    assert situation_id in {p["commentary"]["commentary_id"] for p in _commentaries(answer)}


# --- 4. the Marriage panel's Rahu and Ketu line, and repeated sentences --------------------------

# The end of the house-lord glossary entry's last sentence ("JyotAI uses the classical rulership
# of the seven visible planets; Rahu and Ketu rule no sign here.").
RAHU_KETU = "Rahu and Ketu rule no sign here."
_SENTENCE = re.compile(r"(?<=[.!?])\s+(?=[A-Z\"'(])")
# The one repeat NEXT-PANEL-FIX found: two owner-approved Wealth paraphrases (the 2nd lord in the
# 5th and the 7th lord in the 5th, say) both close with this sentence.  NEXT-PANEL-FIX-2 (owner
# decision, 2026-12-12): a panel that shows both says it once, after the last of them.
SHARED_CLOSING = "This is what the text says."
# Synthetic births whose Wealth panel shows two paraphrases ending with it (found on random
# synthetic births, 0°, 0°, UTC; ``test_panel_fix_2`` checks each).
SHARED_CLOSING_BIRTHS = tuple(
    _birth(birth_date, birth_time)
    for birth_date, birth_time in (
        ("1990-09-20", "20:00:00"),
        ("1986-05-01", "13:00:00"),
        ("1951-08-24", "22:00:00"),
        ("2003-10-13", "07:00:00"),
    )
)
MARRIAGE = ("When will I get married?", "What does my chart say about marriage?")


def _sentences(panel: dict[str, Any]) -> list[str]:
    return [
        sentence.strip()
        for paragraph in panel["paragraphs"]
        for sentence in _SENTENCE.split(paragraph["text"])
        if sentence.strip()
    ]


def test_every_marriage_panel_states_the_rahu_and_ketu_line_once() -> None:
    test_client = _public()
    panels = 0
    for birth in (*BIRTHS, *NEW_BIRTHS):
        for question in MARRIAGE:
            for provisional in (False, True):
                (answer,) = answers(
                    test_client, question, birth=birth, provisional=provisional, token=False
                )
                panel = answer["plain_words"]
                text = " ".join(p["text"] for p in panel["paragraphs"])
                assert text.count(RAHU_KETU) == 1, birth["birth_date"]
                (term,) = [p for p in panel["paragraphs"] if p["cites"] == ["gloss:house_lord"]]
                assert term["text"].endswith(RAHU_KETU)
                panels += 1
    assert panels == 2 * 2 * len((*BIRTHS, *NEW_BIRTHS))


def test_no_panel_repeats_a_sentence() -> None:
    """NEXT-PANEL-FIX-2 (owner decision, 2026-12-12): every panel, every area, toggle off and on,
    with no exception: no sentence twice, the charts whose Wealth panel shows two paraphrases
    ending with the same sentence included."""
    test_client = _public()
    panels = shared = 0
    for birth in (*BIRTHS, *NEW_BIRTHS, *SHARED_CLOSING_BIRTHS):
        for domain, question in QUESTIONS.items():
            for provisional in (False, True):
                for answer in answers(
                    test_client, question, birth=birth, provisional=provisional, token=False
                ):
                    panel = answer.get("plain_words")
                    if panel is None:
                        continue
                    panels += 1
                    repeated = [s for s, n in Counter(_sentences(panel)).items() if n > 1]
                    assert repeated == [], (birth["birth_date"], domain, provisional, repeated)
                    text = " ".join(p["text"] for p in panel["paragraphs"])
                    shared += text.count(SHARED_CLOSING)
    assert panels > 0
    # The shared closing is still said where it was said (once per panel).
    assert shared >= 2 * len(SHARED_CLOSING_BIRTHS)
