"""NEXT-PANEL-FIX-2: owner decisions of 2026-12-12 (Atul).

1. No approved text changes.  When the panel shows two or more paraphrases that end with the same
   closing sentence ("This is what the text says."), that sentence is rendered only after the
   last of them (panel template v5).  The no-repeat test covers every panel with no exception
   (``test_panel_fix.test_no_panel_repeats_a_sentence``).
2. Where Venus, the kāraka, is also the 7th lord in a placement whose own natal rule is held or
   paused, the Venus running-period (Dasha) and Venus dignity commentaries are held out too, in
   the panel and the view.
3. The Astrologer's view (input, prompts and checks v8) describes a reading under the reviewer's
   general approval with its label ("Approved by Pandit Shastri (general approval); itemised
   review after launch"), never as "not yet checked by the expert reviewer".  Stand-in writer
   only: no model is called and no gate is run.
4. Plain words for P1, P3, P4 and P6 (A44-A47), written in the session, pass every wording guard
   and are stored as DRAFT: nothing of them is shown until the owner approves them.

Every birth here is synthetic (0°, 0°, UTC); no model is called.
"""

import hashlib
import json
import sys
from collections import Counter
from collections.abc import Mapping
from pathlib import Path
from typing import Any

import pytest

from astrologer.application import plain_words_panel as panel_module
from astrologer.application.plain_words_panel import (
    PlainWordsPanel,
    closing_sentence,
    shared_closings,
)
from astrologer.composition.astro_view import (
    GENERAL_APPROVAL_LABEL_REF,
    GENERAL_APPROVAL_LEAD,
    INPUT_VERSION_V8,
    RULE_LEADS,
    AstroViewInput,
    AstroViewTrace,
    judge_instructions,
    judge_instructions_v7,
    judge_instructions_v8,
    view_problems,
    writer_instructions,
    writer_instructions_v7,
    writer_instructions_v8,
)
from astrologer.composition.models import GENERAL_APPROVAL_LABEL, PlainWordsParagraph
from astrologer.knowledge import commentary as commentary_module
from astrologer.knowledge.commentary import (
    CommentaryContext,
    CommentaryLibrary,
    held_or_paused_placements,
    situation_catalogue,
)
from astrologer.knowledge.glossary import active_glossary
from astrologer.knowledge.plain_words_paraphrases import (
    OWNER_APPROVED_LABEL,
    ParaphraseCorpus,
    _sentences,
    active_paraphrase_corpus,
    approved_paraphrases,
    paraphrase_violation,
    rule_catalogue,
)
from astrologer.knowledge.wording_checks import strict_statement_violation

sys.path.insert(0, str(Path(__file__).resolve().parent))

from astro_view_gate import fake_draft  # noqa: E402
from test_astro_view_01 import (  # noqa: E402
    QUESTIONS,
    FakeJudge,
    FakeWriter,
    answers,
    client,
    fetch,
    view_writer,
)
from test_panel_fix import (  # noqa: E402
    SHARED_CLOSING,
    SHARED_CLOSING_BIRTHS,
    V56_BIRTH,
    _birth,
    _spied,
)
from test_panel_fix import _sentences as _panel_sentences  # noqa: E402
from test_timing_fix import _commentaries, _public  # noqa: E402

REPO = Path(__file__).resolve().parents[3]
GLOSSARY = active_glossary()
SITUATIONS = {situation.situation_id: situation for situation in situation_catalogue()}
APPROVED = {
    record.rule_id: record for record in approved_paraphrases(active_paraphrase_corpus()).values()
}
WEALTH = QUESTIONS["wealth"]


# --- 1. a closing sentence two paraphrases share is said once, after the last ---------------------


def _paraphrase_paragraphs(panel: Mapping[str, Any]) -> list[tuple[dict[str, Any], str]]:
    """Each paraphrase paragraph of a panel with the rule id it explains."""
    return [
        (paragraph, cite.removeprefix("paraphrase:"))
        for paragraph in panel["paragraphs"]
        for cite in paragraph["cites"]
        if cite.startswith("paraphrase:")
    ]


@pytest.mark.usefixtures("before_v11_reviewed")
@pytest.mark.parametrize("provisional", [False, True])
def test_a_shared_closing_sentence_is_said_once_after_the_last_paraphrase(
    provisional: bool,
) -> None:
    test_client = _public()
    for birth in SHARED_CLOSING_BIRTHS:
        (answer,) = answers(test_client, WEALTH, birth=birth, provisional=provisional, token=False)
        panel = answer["plain_words"]
        assert panel["template_version"] == "plain-words-template-v6"
        sharing = [
            (paragraph, rule_id)
            for paragraph, rule_id in _paraphrase_paragraphs(panel)
            if closing_sentence(APPROVED[rule_id].text) == SHARED_CLOSING
        ]
        assert len(sharing) >= 2, birth["birth_date"]
        *earlier, (last, last_id) = sharing
        # The approved texts are unchanged; the last paraphrase is shown whole, after its lead.
        assert last["text"].endswith(APPROVED[last_id].text)
        for paragraph, rule_id in earlier:
            whole = APPROVED[rule_id].text
            assert whole.endswith(" " + SHARED_CLOSING)
            shortened = whole.removesuffix(SHARED_CLOSING).rstrip()
            assert paragraph["text"].endswith(shortened)
            assert not paragraph["text"].endswith(SHARED_CLOSING)
        text = " ".join(p["text"] for p in panel["paragraphs"])
        assert text.count(SHARED_CLOSING) == 1
        assert max(Counter(_panel_sentences(panel)).values()) == 1


def test_shared_closings_moves_only_a_closing_two_paraphrases_share() -> None:
    sharing = [r for r in APPROVED.values() if closing_sentence(r.text) == SHARED_CLOSING][:3]
    other = next(r for r in APPROVED.values() if closing_sentence(r.text) != SHARED_CLOSING)

    def paragraph(record: Any) -> PlainWordsParagraph:
        return PlainWordsParagraph(
            topic="provisional",
            text=f"In plain words, the reading above means ({record.label}): {record.text}",
            cites=(f"paraphrase:{record.rule_id}",),
        )

    note = PlainWordsParagraph(
        topic="no_date_or_ranking", text=SHARED_CLOSING, cites=("template:timing_note",)
    )
    paragraphs = [paragraph(sharing[0]), note, paragraph(other), *map(paragraph, sharing[1:])]
    result = shared_closings(paragraphs, APPROVED.values())
    # The earlier two lose the closing; the last keeps it; the others are untouched.
    assert [p.text.endswith(SHARED_CLOSING) for p in result] == [False, True, False, False, True]
    assert result[1] == note and result[2] == paragraphs[2] and result[-1] == paragraphs[-1]
    assert result[0].text == paragraphs[0].text.removesuffix(" " + SHARED_CLOSING)
    assert {p.cites for p in result} == {p.cites for p in paragraphs}
    # Nothing shared, nothing moved.
    assert shared_closings(paragraphs[:3], APPROVED.values()) == paragraphs[:3]


@pytest.mark.usefixtures("before_v11_reviewed")
def test_the_views_reference_form_keeps_each_paraphrase_whole() -> None:
    """The reader's panel says the shared closing once; the Astrologer's view reads the panel's
    reference form, which keeps each paraphrase whole (the view renders a rule's plain words in
    full by its reference), so every view request is as before."""
    traces: list[AstroViewTrace] = []
    test_client = client(
        view_writer(FakeWriter(), FakeJudge(), traces=traces), commentary=CommentaryLibrary()
    )
    birth = SHARED_CLOSING_BIRTHS[0]
    (answer,) = answers(test_client, WEALTH, birth=birth, provisional=True)
    assert fetch(test_client, answer) is not None
    view_input = traces[-1].view_input
    form = " ".join(p.text for p in view_input.panel if p.topic == "provisional")
    assert form.count(SHARED_CLOSING) >= 2
    assert (
        " ".join(p["text"] for p in answer["plain_words"]["paragraphs"]).count(SHARED_CLOSING) == 1
    )


# --- 2. the Venus kāraka's commentaries where Venus is the 7th lord in a held placement -----------

VENUS = (
    "marriage.dasha.mahadasha_of_venus",
    "marriage.dasha.antardasha_of_venus",
    "marriage.synthesis.venus_own_sign",
    "marriage.synthesis.venus_exaltation_sign",
    "marriage.synthesis.venus_debilitation_sign",
)
# Synthetic births where Venus is the 7th lord in a held placement and the Venus commentary's own
# condition holds on the answer's date (2026-12-05): each showed it before this task.  Venus in
# its exaltation sign is never the 7th lord in a held placement (Pisces is the 5th house from a
# Scorpio Lagna and the 12th from an Aries one), so that point has no such chart.
VENUS_HELD_BIRTHS: Mapping[str, tuple[dict[str, Any], int]] = {
    "marriage.synthesis.venus_own_sign": (_birth("1978-05-01", "19:00:00"), 7),
    "marriage.synthesis.venus_debilitation_sign": (_birth("1958-10-16", "18:00:00"), 6),
    "marriage.dasha.mahadasha_of_venus": (_birth("1984-12-02", "05:00:00"), 2),
    "marriage.dasha.antardasha_of_venus": (_birth("1984-01-17", "12:00:00"), 8),
}


def test_the_venus_commentaries_name_the_house_venus_may_also_rule() -> None:
    assert {s.situation_id for s in situation_catalogue() if s.karaka_lord_of} == set(VENUS)
    for situation_id in VENUS:
        situation = SITUATIONS[situation_id]
        assert situation.karaka_lord_of == 7 and situation.planets == ("venus",)
        assert situation.lord_of is None
        assert situation.exclusion() == (
            "Venus as the 7th lord in the 1st, 2nd, 4th, 6th, 7th, 8th, 9th or 10th house (that "
            "placement's own natal rule is held or paused)"
        )
    # The review sheets say so.
    for sheet in ("docs/review/commentary-review.md", "docs/review/sitting-2-pack.md"):
        assert (REPO / sheet).read_text().count("Venus as the 7th lord in the 1st") == len(VENUS)


def _venus_context(*, seventh_lord: str | None, placed: int | None) -> CommentaryContext:
    facts: dict[str, object] = {
        f"jyotish.d1.planet.venus.{dignity}": True
        for dignity in ("own_sign", "exaltation_sign", "debilitation_sign")
    }
    if seventh_lord is not None:
        facts["jyotish.d1.house.7.lord"] = seventh_lord
    if placed is not None:
        facts["jyotish.d1.house_lord.7.placement_house"] = placed
    return CommentaryContext(
        domain="marriage", facts=facts, running_md_lord="venus", running_ad_lord="venus"
    )


@pytest.mark.parametrize("placed", range(1, 13))
def test_a_venus_commentary_is_held_out_only_where_venus_is_the_7th_lord_in_a_held_placement(
    placed: int,
) -> None:
    held = placed in held_or_paused_placements()[7]
    for situation_id in VENUS:
        situation = SITUATIONS[situation_id]
        as_lord = _venus_context(seventh_lord="venus", placed=placed)
        assert situation.condition.holds(as_lord)
        assert situation.held_out(as_lord) is held, (situation_id, placed)
        assert situation.holds(as_lord) is not held
        # Another planet as the 7th lord: Venus's own commentaries are unchanged.
        other = _venus_context(seventh_lord="mars", placed=placed)
        assert not situation.held_out(other) and situation.holds(other)
    # The 7th lord not known: held out where its placement is held (it may be Venus); the
    # placement not known: held out, as an unknown placement always is.
    for situation_id in VENUS:
        situation = SITUATIONS[situation_id]
        assert situation.held_out(_venus_context(seventh_lord=None, placed=placed)) is held
        assert situation.held_out(_venus_context(seventh_lord="venus", placed=None))


@pytest.mark.parametrize("situation_id", list(VENUS_HELD_BIRTHS))
def test_no_venus_commentary_where_venus_is_the_7th_lord_in_a_held_placement(
    situation_id: str, monkeypatch: pytest.MonkeyPatch
) -> None:
    """On a synthetic chart where the Venus commentary's condition holds and Venus is the 7th lord
    in a held placement, neither the panel nor the view shows it (toggle off and on); with no
    placement held (only here) the panel would."""
    birth, placement = VENUS_HELD_BIRTHS[situation_id]
    situation = SITUATIONS[situation_id]
    assert placement in held_or_paused_placements()[7]
    for provisional in (False, True):
        bare, context = _spied(provisional=provisional, birth=birth, domain="marriage")
        assert context.facts["jyotish.d1.house.7.lord"] == "venus"
        assert context.facts["jyotish.d1.house_lord.7.placement_house"] == placement
        assert situation.condition.holds(context) and situation.held_out(context)
        assert situation_id not in {p["commentary"]["commentary_id"] for p in _commentaries(bare)}
    traces: list[AstroViewTrace] = []
    test_client = client(
        view_writer(FakeWriter(), FakeJudge(), traces=traces), commentary=CommentaryLibrary()
    )
    for provisional in (False, True):
        (answer,) = answers(
            test_client, QUESTIONS["marriage"], birth=birth, provisional=provisional
        )
        fetched = fetch(test_client, answer)
        assert fetched is not None
        (view_input,) = {
            t.view_input.payload_sha256(): t.view_input
            for t in traces
            if t.view_input.payload_sha256() == fetched["input_sha256"]
        }.values()
        panel = [p["commentary"]["commentary_id"] for p in _commentaries(answer)]
        assert panel == [c.commentary_id for c in view_input.commentaries]
        assert situation_id not in panel
    # The control: had the placement no held rule, the commentary would hold here (and be
    # selected; whether it is placed then depends on the two-commentary limit).
    monkeypatch.setattr(commentary_module, "held_or_paused_placements", lambda: {})
    _, context = _spied(provisional=False, birth=birth, domain="marriage")
    assert situation.holds(context)
    selected = CommentaryLibrary().select(context, limit=None)
    assert situation_id in {item.record.commentary_id for item in selected}


# --- 3. the view describes a reading under general approval with its label -----------------------

# The v5 and v7 instructions as main had them before this task (SHA-256): unchanged.
FROZEN_INSTRUCTIONS = {
    "writer_instructions": "f0b53a57cb9709ff8ed21a4b3fe198483806b765590cec1dbd5bcabb18df61f1",
    "judge_instructions": "a087e7e7bdd0dbb39bb897eefda39c7840b1404848142be00ffd3f1ce613d075",
    "writer_instructions_v7": "a2af205a3817f7a50707c51298a3f9368c2dabae731e804c58be7f4321ce18b5",
    "judge_instructions_v7": "813c804dd848b81a1bd96d79d5040a1178d9fa5c2842e36b0017627901637604",
}
NOT_YET_CHECKED = "not yet checked by the expert reviewer"


def test_v5_and_v7_instructions_are_unchanged_and_v8_names_the_label() -> None:
    built = {
        "writer_instructions": writer_instructions(GLOSSARY),
        "judge_instructions": judge_instructions(GLOSSARY),
        "writer_instructions_v7": writer_instructions_v7(GLOSSARY),
        "judge_instructions_v7": judge_instructions_v7(GLOSSARY),
    }
    assert {k: hashlib.sha256(v.encode()).hexdigest() for k, v in built.items()} == (
        FROZEN_INSTRUCTIONS
    )
    writer, judge = writer_instructions_v8(GLOSSARY), judge_instructions_v8(GLOSSARY)
    reference = "{" + GENERAL_APPROVAL_LABEL_REF + "}"
    assert GENERAL_APPROVAL_LEAD in writer and GENERAL_APPROVAL_LEAD in judge
    assert reference in GENERAL_APPROVAL_LEAD
    assert (
        'Never call a reading under general approval "not yet checked by the expert reviewer"'
        in writer
    )
    assert 'calling it "not yet checked by the expert reviewer" is not' in judge
    # The draft's description stays for a provisional item without a label.
    assert 'a provisional item without a "label", not yet checked by the expert reviewer' in writer
    # The models never read the label itself (nor the reviewer's name) in their instructions.
    for text in (writer, judge):
        assert GENERAL_APPROVAL_LABEL not in text and "Shastri" not in text


def _v8_input(birth: dict[str, Any], domain: str, provisional: bool = False) -> AstroViewInput:
    traces: list[AstroViewTrace] = []
    test_client = client(
        view_writer(FakeWriter(), FakeJudge(), traces=traces), commentary=CommentaryLibrary()
    )
    (answer,) = answers(test_client, QUESTIONS[domain], birth=birth, provisional=provisional)
    assert fetch(test_client, answer) is not None
    return traces[-1].view_input


@pytest.mark.usefixtures("before_v11_reviewed")
def test_the_label_reaches_the_reader_never_the_models() -> None:
    """On charts with a reading under general approval (Marriage on the v.56 chart, Children and
    Wealth on others): the input is v8, the reading carries the label's reference, the requests
    hold neither the label nor the reviewer's name, and the view the reader gets says the label
    word for word in the reading's lead, never "not yet checked"."""
    seen = 0
    for birth, domain in (
        (V56_BIRTH, "marriage"),
        (V56_BIRTH, "wealth"),
        (SHARED_CLOSING_BIRTHS[0], "wealth"),
        (_birth("1960-04-01", "12:00:00"), "children"),
    ):
        writer = FakeWriter()
        test_client = client(view_writer(writer, FakeJudge()), commentary=CommentaryLibrary())
        (answer,) = answers(test_client, QUESTIONS[domain], birth=birth)
        view = fetch(test_client, answer)
        assert view is not None and view["input_version"] == INPUT_VERSION_V8
        payload = json.loads(writer.requests[0].user_payload_json)["INPUT"]
        general = [r for r in payload["rules_shown_in_the_answer"] if "label" in r]
        if not general:
            continue
        seen += 1
        assert all(r["label"] == "{" + GENERAL_APPROVAL_LABEL_REF + "}" for r in general)
        assert payload["provisional_items_included"] is False
        for request in writer.requests:
            assert GENERAL_APPROVAL_LABEL not in request.user_payload_json
            assert "Shastri" not in request.user_payload_json
        text = " ".join(p["text"] for p in view["paragraphs"])
        assert f'reading under general approval, marked "{GENERAL_APPROVAL_LABEL}"' in text
        assert NOT_YET_CHECKED not in text
        # Shown by default: the web keeps a view that mentions a draft item for the toggle only.
        assert view["mentions_provisional"] is False
    assert seen >= 3


def _reasons(paragraphs: list[str], view_input: AstroViewInput) -> list[str]:
    problems, _ = view_problems(paragraphs, view_input, GLOSSARY)
    return [problem.reason for problem in problems]


@pytest.mark.usefixtures("before_v11_reviewed")
def test_v8_checks_require_the_label_and_reject_not_yet_checked() -> None:
    view_input = _v8_input(V56_BIRTH, "marriage")
    assert view_input.v8 and any(rule.general_approval for rule in view_input.rules)
    good = fake_draft(view_input.payload())
    assert _reasons(good, view_input) == []
    lead = GENERAL_APPROVAL_LEAD.replace("in plain words, it says this:", "in practice:")
    assert any(lead in paragraph for paragraph in good)
    # The draft's lead for a reading under general approval: no label, and "not yet checked".
    draft_lead = RULE_LEADS["provisional item"].replace(
        "in plain words, it says this:", "in practice:"
    )
    as_draft = [paragraph.replace(lead, draft_lead) for paragraph in good]
    reasons = _reasons(as_draft, view_input)
    assert "general_approval_not_labelled" in reasons
    assert "general_approval_mislabelled" in reasons
    # The label, then "not yet checked" in the writer's own words: still rejected.
    mislabelled = [
        paragraph.replace(
            lead, lead.replace("; in practice:", f", {NOT_YET_CHECKED}; in practice:")
        )
        for paragraph in good
    ]
    assert "general_approval_mislabelled" in _reasons(mislabelled, view_input)


@pytest.mark.usefixtures("before_v11_reviewed")
def test_a_draft_item_keeps_its_own_lead(no_general_approval: None) -> None:
    """With no general approval, a provisional rule is a DRAFT (toggle on only): the view calls it
    provisional, not yet checked by the expert reviewer, as before, and counts as mentioning a
    provisional item."""
    view_input = _v8_input(V56_BIRTH, "marriage", provisional=True)
    drafts = [rule for rule in view_input.rules if rule.kind == "provisional item"]
    assert drafts and not any(rule.general_approval for rule in drafts)
    assert view_input.include_provisional is True
    sections = [section.id for section in view_input.sections()]
    assert "provisional" in sections and "general_approval" not in sections
    assert GENERAL_APPROVAL_LABEL_REF not in view_input.by_id()
    good = fake_draft(view_input.payload())
    assert _reasons(good, view_input) == []
    assert NOT_YET_CHECKED in " ".join(good)


# --- 4. plain words for P1, P3, P4 and P6: drafts, shown nowhere ----------------------------------

NEW_DRAFTS = {
    "P1": "provisional.bphs.timing.career.10th_lord.dasha.v1",
    "P3": "provisional.bphs.timing.career.9th_lord.in_10.md.v1",
    "P4": "provisional.bphs.timing.career.5th_lord.in_10.md.v1",
    "P6": "provisional.bphs.timing.career.5th_lord.joined_10th_lord.md.v1",
}
# Synthetic births whose 2027 Career answer shows the reading (``test_general_approval``).
READING_BIRTHS = {
    "P1": _birth("1970-03-24", "10:00:00"),
    "P3": _birth("1960-07-04", "12:00:00"),
    "P4": _birth("1960-01-31", "12:00:00"),
    "P6": _birth("1960-01-01", "16:00:00"),
}
P5 = (
    "provisional.bphs.timing.career.exchange_4_10.4th_lord.md.v1",
    "provisional.bphs.timing.career.exchange_4_10.10th_lord.md.v1",
)


def test_the_four_plain_words_passed_every_wording_guard_and_the_owner_approved_them() -> None:
    """Drafted here (NEXT-PANEL-FIX-2); NEXT-MATCHING-01: the owner approved all four as written on
    2026-12-12 (paraphrase corpus v6, recorded with ``--apply``)."""
    corpus = active_paraphrase_corpus()
    assert corpus.release_id == "jyotish.plain-words.paraphrases@v6"
    rules = {rule.rule_id: rule for rule in rule_catalogue()}
    records = {record.rule_id: record for record in corpus.records}
    sheet = (REPO / "docs/review/plain-words-review.md").read_text()
    for number, (code, rule_id) in enumerate(NEW_DRAFTS.items(), 44):
        record = records[rule_id]
        rule = rules[rule_id]
        assert record.status == "OWNER_APPROVED" and record.owner_approval is not None
        assert record.owner_approval.approved_on.isoformat() == "2026-12-12"
        assert record.owner_approval.edited is False
        assert record.kind == "timing_reading" and record.statement_sha256 == rule.statement_sha256
        assert record.drafted_by.model_id == "claude-opus-5-5"
        assert record.drafted_by.drafted_on.isoformat() == "2026-12-12"
        assert paraphrase_violation(record.text, rule) is None, code
        assert strict_statement_violation(record.text) is None, code
        assert f"### A{number}. Career" in sheet and record.text in sheet
        assert rule_id in {
            r.rule_id for r in approved_paraphrases(active_paraphrase_corpus()).values()
        }
    # Every record is approved now (40 before, P2 and P5 with these four on 2026-12-12).
    assert sum(r.status == "OWNER_APPROVED" for r in corpus.records) == 47
    assert sum(r.status == "DRAFT" for r in corpus.records) == 0


def test_no_new_draft_shares_a_sentence_with_another_reading_but_its_closing() -> None:
    """A panel can show two readings (the 40-year horizon); a shared closing is said once there,
    any other shared sentence would be said twice.  The new drafts share none.  The P5 drafts
    (NEXT-TIMING-FIX) share their two middle sentences: flagged on the owner's sheet."""
    readings = [r for r in active_paraphrase_corpus().records if r.kind == "timing_reading"]
    shared: set[tuple[str, str]] = set()
    for index, first in enumerate(readings):
        for second in readings[index + 1 :]:
            if set(_sentences(first.text)[:-1]) & set(_sentences(second.text)[:-1]):
                shared.add((first.rule_id, second.rule_id))
    assert shared == {P5}
    assert (
        "the same as the other P5 reading's"
        in (REPO / "docs/review/plain-words-review.md").read_text()
    )


def _drafted(rule_ids: tuple[str, ...]) -> ParaphraseCorpus:
    """The shipped corpus with ``rule_ids`` back to DRAFT (in memory only)."""
    corpus = active_paraphrase_corpus()
    return ParaphraseCorpus.model_validate(
        {
            **corpus.model_dump(),
            "records": [
                {**record.model_dump(), "status": "DRAFT", "owner_approval": None}
                if record.rule_id in rule_ids
                else record.model_dump()
                for record in corpus.records
            ],
        }
    )


@pytest.mark.usefixtures("before_v11_reviewed")
@pytest.mark.parametrize("code", list(NEW_DRAFTS))
def test_each_new_reading_shows_its_approved_plain_words_and_a_draft_would_not(code: str) -> None:
    rule_id = NEW_DRAFTS[code]
    record = next(r for r in active_paraphrase_corpus().records if r.rule_id == rule_id)
    for provisional in (False, True):
        test_client = _public()
        (answer,) = answers(
            test_client,
            QUESTIONS["career"],
            birth=READING_BIRTHS[code],
            provisional=provisional,
            token=False,
        )
        assert rule_id in {item["rule_id"] for item in answer["provisional_interpretations"]}
        # As shipped (owner-approved, 2026-12-12): under the reading, with its label.
        (paragraph,) = [
            p for p in answer["plain_words"]["paragraphs"] if f"paraphrase:{rule_id}" in p["cites"]
        ]
        assert paragraph["topic"] == "provisional" and paragraph["general_approval"] is True
        assert paragraph["badge"] == GENERAL_APPROVAL_LABEL
        assert paragraph["text"] == panel_module.GENERAL_APPROVAL_LEAD.format(
            label=OWNER_APPROVED_LABEL, text=record.text
        )
        # Were it a draft again (in memory only), nothing of it would be shown.
        test_client.app.state.plain_words_panel = PlainWordsPanel(  # type: ignore[attr-defined]
            paraphrases=_drafted((rule_id,)), commentary=CommentaryLibrary()
        )
        (before,) = answers(
            test_client,
            QUESTIONS["career"],
            birth=READING_BIRTHS[code],
            provisional=provisional,
            token=False,
        )
        assert record.text not in json.dumps(before, ensure_ascii=False)
        assert f"paraphrase:{rule_id}" not in json.dumps(before["plain_words"])
        # Everything else is the panel as before.
        rest = [
            p
            for p in answer["plain_words"]["paragraphs"]
            if f"paraphrase:{rule_id}" not in p["cites"]
        ]
        assert rest == before["plain_words"]["paragraphs"]


@pytest.mark.usefixtures("before_v11_reviewed")
def test_with_all_seven_approved_the_p5_middle_sentences_are_said_once() -> None:
    """NEXT-MATCHING-01 (owner decision, 2026-12-12): on the chart whose Career answer shows both
    P5 readings, every sentence is said once: the two middle sentences the P5 plain words share
    under the first reading only, their shared closing after the second; the records unchanged."""
    birth = _birth("1967-03-20", "14:00:00")
    (answer,) = answers(_public(), "When will my career grow?", birth=birth, token=False)
    shown = {item["rule_id"] for item in answer["provisional_interpretations"]}
    assert set(P5) <= shown
    paragraphs = answer["plain_words"]["paragraphs"]
    counts = Counter(_panel_sentences(answer["plain_words"]))
    assert {sentence for sentence, n in counts.items() if n > 1} == set()
    middle = (
        "That word is about the quality of the period.",
        "The text names no result for work or status, so read it as context only.",
    )
    closing = closing_sentence(APPROVED_P5_TEXT)
    assert closing is not None and counts[closing] == 1
    assert all(counts[sentence] == 1 for sentence in middle)
    records = {r.rule_id: r for r in active_paraphrase_corpus().records}
    first, second = (
        next(p for p in paragraphs if f"paraphrase:{rule_id}" in p["cites"])
        for rule_id in sorted(
            P5,
            key=lambda r: next(
                i for i, p in enumerate(paragraphs) if f"paraphrase:{r}" in p["cites"]
            ),
        )
    )
    first_id = first["cites"][0].removeprefix("paraphrase:")
    second_id = second["cites"][0].removeprefix("paraphrase:")
    lead = panel_module.GENERAL_APPROVAL_LEAD.format(label=OWNER_APPROVED_LABEL, text="")
    # The first: whole but for the closing (said after the last); the second: whole but for the
    # two middle sentences (said under the first).
    assert first["text"] == lead + records[first_id].text.removesuffix(" " + closing)
    expected = records[second_id].text
    for sentence in middle:
        expected = expected.replace(" " + sentence, "")
    assert second["text"] == lead + expected
    assert all(sentence in records[second_id].text for sentence in middle)


APPROVED_P5_TEXT = next(r.text for r in active_paraphrase_corpus().records if r.rule_id == P5[0])
