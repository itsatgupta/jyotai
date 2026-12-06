"""NEXT-COMMENTARY-01: the astrologer's commentary library, its review pack and the view's v6
integration, with the stand-in writer only (no model; no API call).

Owner's brief: commentaries are written in advance and shown only once the expert reviewer
(Pandit Shastri) approved them, labelled "Reviewed commentary"; the owner's approval alone does
not unlock one; the view integration is built but off until approvals exist, so with the shipped
corpus (every record DRAFT) the preview's requests are byte-identical to v5
(``test_with_no_approval_every_request_and_view_is_v5_byte_for_byte``)."""

import hashlib
import json
import re
import sys
from collections import Counter
from datetime import date
from pathlib import Path
from typing import Any

import pytest
from pydantic import ValidationError

from astrologer.composition.astro_view import (
    CHECKS_VERSION_V6,
    COMMENTARY_CONNECTORS,
    EXAMPLE_LEADS_V6,
    GLOSSARY_PHRASES,
    INPUT_VERSION_V6,
    JUDGE_PROMPT_VERSION_V6,
    RULE_LEADS,
    WRITER_PROMPT_VERSION_V6,
    AstroViewInput,
    AstroViewTrace,
    judge_instructions,
    judge_instructions_v6,
    view_problems,
    writer_instructions,
    writer_instructions_v6,
)
from astrologer.knowledge.commentary import (
    MAX_COMMENTARIES_PER_VIEW,
    REVIEWED_COMMENTARY_LABEL,
    SOURCE_DIGNITY,
    SOURCE_X18,
    TENTH_LORD_WITHOUT_RULE,
    CommentaryContext,
    CommentaryCorpus,
    CommentaryLibrary,
    CommentaryRecord,
    CommentaryReviewerApproval,
    CommentarySituation,
    PlacementClass,
    RunningPeriodLord,
    SameLord,
    SignDignity,
    Vargottama,
    active_commentary_corpus,
    commentary_violation,
    record_problem,
    situation_catalogue,
)
from astrologer.knowledge.commentary_review import apply_review, render
from astrologer.knowledge.glossary import active_glossary
from astrologer.knowledge.plain_words_paraphrases import rule_catalogue
from astrologer.main import create_app

sys.path.insert(0, str(Path(__file__).resolve().parent))

from test_astro_view_01 import (  # noqa: E402
    BIRTH,
    QUESTIONS,
    FakeJudge,
    FakeWriter,
    answers,
    client,
    fetch,
    view_writer,
)

REPO = Path(__file__).resolve().parents[3]
PACK = REPO / "docs/review/commentary-review.md"
BASELINE = Path(__file__).resolve().parent / "fixtures/astro_view_v5_requests_baseline.json"
GLOSSARY = active_glossary()
# Synthetic births only.  RICH: Career 2027, the 10th lord in the 4th, its Mahadasha running and
# timing rule v.87 matched (a natal rule, a timing rule and a running period all fire).
RICH = {
    "birth_date": "1980-12-10",
    "birth_time": "14:00:00",
    "timezone": "UTC",
    "latitude": 28.6,
    "longitude": 77.2,
}
BASELINE_BIRTHS = [
    BIRTH,
    {
        "birth_date": "1985-07-14",
        "birth_time": "06:30:00",
        "timezone": "UTC",
        "latitude": 28.6,
        "longitude": 77.2,
    },
    {
        "birth_date": "1972-11-02",
        "birth_time": "21:15:00",
        "timezone": "UTC",
        "latitude": 19.1,
        "longitude": 72.9,
    },
]


def approved_corpus(
    corpus: CommentaryCorpus | None = None, *, ids: set[str] | None = None
) -> CommentaryCorpus:
    """A test-only copy of the corpus with records marked approved by the reviewer (a fake
    approval: never shipped)."""
    corpus = corpus or active_commentary_corpus()
    approval = CommentaryReviewerApproval(
        approved_on=date(2026, 12, 6), channel="test fixture: a fake approval, never shipped"
    )
    return CommentaryCorpus.model_validate(
        {
            **corpus.model_dump(),
            "records": [
                {
                    **record.model_dump(),
                    "status": "REVIEWER_APPROVED",
                    "reviewer_approval": approval,
                }
                if ids is None or record.commentary_id in ids
                else record.model_dump()
                for record in corpus.records
            ],
        }
    )


def situation(situation_id: str) -> CommentarySituation:
    return next(s for s in situation_catalogue() if s.situation_id == situation_id)


def view_client(
    writer: Any = None,
    judge: Any = None,
    library: CommentaryLibrary | None = None,
    traces: list[AstroViewTrace] | None = None,
) -> Any:
    test_client = client(view_writer(writer, judge, traces=traces))
    if library is not None:
        test_client.app.state.commentary_library = library  # type: ignore[attr-defined]
    return test_client


# --- the catalogue -------------------------------------------------------------------------------


def test_one_situation_per_case_the_app_can_show_career_and_marriage_first() -> None:
    catalogue = situation_catalogue()
    counts = Counter((s.domain, s.type) for s in catalogue)
    assert counts == {
        ("career", "natal_rule"): 10,
        ("career", "timing_rule"): 2,
        ("career", "dasha_role"): 2,
        ("career", "synthesis"): 6,
        ("marriage", "natal_rule"): 1,
        ("marriage", "dasha_role"): 4,
        ("marriage", "synthesis"): 10,
    }
    assert len({s.situation_id for s in catalogue}) == len(catalogue) == 35
    # (a) The 10th lord in every house the app shows a reviewed rule for; none for the paused 7th
    # and the withheld 8th.
    houses = {
        s.condition.placement_house
        for s in catalogue
        if s.domain == "career" and s.type == "natal_rule"
    }
    assert houses == set(range(1, 13)) - set(TENTH_LORD_WITHOUT_RULE)
    rules = {rule.rule_id: rule for rule in rule_catalogue()}
    for item in catalogue:
        assert item.sources and item.condition.describe()
        if item.type in {"natal_rule", "timing_rule"}:
            rule = rules[item.rule_id or ""]
            assert (item.rule_version, item.statement_sha256) == (
                rule.rule_version,
                rule.statement_sha256,
            )
            assert (rule.kind == "provisional") == item.provisional
    # Every timing rule the app can show has a commentary situation; the Marriage rules shown
    # (the provisional 7th lord in the 12th) too.
    timing = {r.rule_id for r in rule_catalogue() if r.kind == "timing"}
    assert {s.rule_id for s in catalogue if s.type == "timing_rule"} == timing
    marriage_rules = {
        r.rule_id for r in rule_catalogue() if r.domain == "marriage" and r.kind != "timing"
    }
    assert {s.rule_id for s in catalogue if s.domain == "marriage" and s.rule_id} == (
        marriage_rules
    )


def test_conditions_are_exact_over_the_calculated_facts() -> None:
    facts: dict[str, object] = {
        "jyotish.d1.house.1.lord": "jupiter",
        "jyotish.d1.house.10.lord": "jupiter",
        "jyotish.d1.house.7.lord": "mercury",
        "jyotish.d1.house_lord.10.placement_house": 4,
        "jyotish.d1.house_lord.7.placement_house": 7,
        "jyotish.d1.house.4.kendra": True,
        "jyotish.d1.house.4.trikona": False,
        "jyotish.d1.house.7.kendra": True,
        "jyotish.d1.house.7.sign": "virgo",
        "jyotish.d1.planet.jupiter.own_sign": False,
        "jyotish.d1.planet.mercury.own_sign": True,
        "jyotish.d9.planet.mercury.sign": "virgo",
    }
    context = CommentaryContext(
        domain="career", facts=facts, running_md_lord="jupiter", running_ad_lord="venus"
    )
    assert SameLord(house=10, other_house=1).holds(context)
    assert PlacementClass(house=10, classification="kendra").holds(context)
    assert not PlacementClass(house=10, classification="trikona").holds(context)
    assert not SignDignity(dignity="own_sign", house=10).holds(context)
    assert SignDignity(dignity="own_sign", house=7).holds(context)
    assert RunningPeriodLord(level="mahadasha", house=10).holds(context)
    assert not RunningPeriodLord(level="antardasha", house=10).holds(context)
    assert RunningPeriodLord(level="antardasha", planet="venus").holds(context)
    assert Vargottama(house=7).holds(context)
    # A missing fact is never a match (UNKNOWN is not TRUE).
    assert not Vargottama(house=7).holds(CommentaryContext(domain="marriage", facts={}))
    with pytest.raises(ValidationError):
        RunningPeriodLord(level="mahadasha", house=10, planet="venus")
    # A situation fires only for its own area.
    kendra = situation("career.synthesis.lord10_in_kendra")
    assert kendra.holds(context)
    assert not kendra.holds(CommentaryContext(domain="marriage", facts=facts))
    natal = situation("career.natal.lord10_in_4")
    assert not natal.holds(context)  # the rule is not shown in this answer
    shown = CommentaryContext(
        domain="career",
        facts=facts,
        shown_rule_ids=frozenset({"bphs.d1.house_lord.10.equals_4.v1"}),
    )
    assert natal.holds(shown)
    provisional = situation("marriage.natal.lord7_in_12")
    assert provisional.provisional and provisional.condition.provisional  # type: ignore[union-attr]


# --- the drafts ----------------------------------------------------------------------------------


def test_the_shipped_corpus_holds_a_draft_for_every_situation_and_unlocks_nothing() -> None:
    corpus = active_commentary_corpus()
    catalogue = situation_catalogue()
    assert corpus.release_id == "jyotish.commentary@v1"
    assert [r.commentary_id for r in corpus.records] == [s.situation_id for s in catalogue]
    for record in corpus.records:
        assert record.status == "DRAFT" and record.reviewer_approval is None
        assert record.drafted_by.model_id == "claude-opus-5-5"
        assert "no API call" in record.drafted_by.drafted_by
        # Bound to its situation, citing listed sources, passing every check.
        assert record_problem(record, catalogue) is None, record.commentary_id
        sentences = re.split(r"(?<=[.!?])\s+(?=[A-Z\"'(])", record.text)
        assert 3 <= len(sentences) <= 5
    library = CommentaryLibrary()
    assert not library.active and library.approved_count == 0
    app = create_app()
    assert app.state.commentary_library.active is False


def test_drafts_cite_a_verse_where_the_repo_has_one_and_never_guess_one() -> None:
    corpus = {r.commentary_id: r for r in active_commentary_corpus().records}
    assert "verse 73" in corpus["career.natal.lord10_in_4"].sources[0]
    assert "verse 87" in corpus["career.timing.v87_lord10_in_4_md"].sources[0]
    assert "verse 140" in corpus["career.timing.v140_moon_md_venus_ad"].sources[0]
    assert "verse 56" in corpus["marriage.natal.lord7_in_12"].sources[0]
    assert corpus["career.dasha.mahadasha_of_lord10"].sources == (SOURCE_X18,)
    for record in corpus.values():
        for source in record.sources:
            if "principle" in source.lower() and "X18" not in source:
                assert "no verse of the selected edition located" in source
                assert not re.search(r"\bverse \d", source)
    assert SOURCE_DIGNITY in corpus["marriage.synthesis.venus_own_sign"].sources


@pytest.mark.parametrize(
    ("text", "reason"),
    [
        ("Short. Too short.", "sentence_count"),
        ("A. B. C. D. E. F.", "sentence_count"),
        ("Your 10th lord in your 4th house is read so. It lasts 3 terms. That is all.", "literal"),
        ("Your 10th lord sits here. It lasts many years. That is all.", "timing_wording"),
        ("Your 10th lord sits in Leo here. It is read so. That is all.", "new_chart_name"),
        ("Your 10th lord is Saturn here. It is read so. That is all.", "new_planet:saturn"),
        ("Your 10th lord sits in your seventh house. It is read so. That is all.", "new_house"),
        ("Your 10th lord sits here. Work will rise. That is all.", "prediction_wording:will"),
        ("Your 10th lord sits here. It is reviewed wording. That is all.", "review_claim"),
        ("Your 10th lord sits here. It does not guarantee work. That is all.", "domain_wording"),
        ("Your 10th lord sits here. It is better placed. That is all.", "ranking_wording:better"),
        ("Your 10th lord sits here. It is strong. That is all.", "evaluative_wording:strong"),
        ("Your 10th lord sits here. Wear a gemstone. That is all.", "banned_term:gemstone"),
        ("Your 10th lord sits here. The verse says so. That is all.", "uncited_source"),
        ("Your 10th lord sits here. The outlook is grim. That is all.", "fear_wording"),
        ("Your 10th lord sits here. Work may see delay. That is all.", "domain_wording:marriage"),
        ("Your 10th lord sits here. It is कर्म. That is all.", "sanskrit_script"),
        ("Your 10th lord sits here. It is definitely so. That is all.", "certainty_wording"),
    ],
)
def test_every_wording_guard_applies_to_a_commentary(text: str, reason: str) -> None:
    problem = commentary_violation(text, situation("career.natal.lord10_in_4"))
    assert problem is not None and problem.startswith(reason), problem


# --- approvals -----------------------------------------------------------------------------------


def test_only_the_reviewers_approval_unlocks_a_commentary() -> None:
    corpus = active_commentary_corpus()
    owner = CommentaryCorpus.model_validate(
        {
            **corpus.model_dump(),
            "records": [
                {
                    **r.model_dump(),
                    "status": "OWNER_APPROVED",
                    "owner_approval": {"approved_on": "2026-12-06"},
                }
                for r in corpus.records
            ],
        }
    )
    assert not CommentaryLibrary(corpus=owner).active
    reviewed = CommentaryLibrary(corpus=approved_corpus(ids={"career.natal.lord10_in_4"}))
    assert reviewed.active and reviewed.approved_count == 1
    # The review record may not name or cite an AI agent or a pre-review.
    with pytest.raises(ValidationError):
        CommentaryReviewerApproval(approved_on=date(2026, 12, 6), channel="relayed by Claude")
    with pytest.raises(ValidationError):
        CommentaryReviewerApproval(approved_on=date(2026, 12, 6), channel="x", notes="pre-review")
    with pytest.raises(ValidationError):  # REVIEWER_APPROVED needs the reviewer's record
        CommentaryRecord.model_validate(
            {**corpus.records[0].model_dump(), "status": "REVIEWER_APPROVED"}
        )


def test_an_approved_record_that_no_longer_fits_is_refused(
    caplog: pytest.LogCaptureFixture,
) -> None:
    corpus = approved_corpus(ids={"career.natal.lord10_in_4", "career.natal.lord10_in_5"})
    records = []
    for record in corpus.records:
        data = record.model_dump()
        if record.commentary_id == "career.natal.lord10_in_4":
            data["binding_sha256"] = "0" * 64  # the rule or the condition changed
        if record.commentary_id == "career.natal.lord10_in_5":
            data["sources"] = ("a source the situation does not list",)
        records.append(data)
    broken = CommentaryCorpus.model_validate({**corpus.model_dump(), "records": records})
    catalogue = situation_catalogue()
    problems = {r.commentary_id: record_problem(r, catalogue) for r in broken.records}
    assert problems["career.natal.lord10_in_4"] == "stale_binding"
    assert problems["career.natal.lord10_in_5"] == "source_not_listed"
    assert not CommentaryLibrary(corpus=broken).active
    assert "commentary_refused commentary_id=career.natal.lord10_in_4" in caplog.text


def test_selection_is_in_catalogue_order_and_capped() -> None:
    library = CommentaryLibrary(corpus=approved_corpus())
    facts: dict[str, object] = {
        "jyotish.d1.house.1.lord": "jupiter",
        "jyotish.d1.house.10.lord": "jupiter",
        "jyotish.d1.house_lord.10.placement_house": 4,
        "jyotish.d1.house.4.kendra": True,
        "jyotish.d1.planet.jupiter.own_sign": True,
    }
    context = CommentaryContext(
        domain="career",
        facts=facts,
        shown_rule_ids=frozenset({"bphs.d1.house_lord.10.equals_4.v1"}),
        running_md_lord="jupiter",
        running_ad_lord="jupiter",
    )
    chosen = [item.situation.situation_id for item in library.select(context)]
    assert len(chosen) == MAX_COMMENTARIES_PER_VIEW
    assert chosen == [
        "career.natal.lord10_in_4",
        "career.dasha.mahadasha_of_lord10",
        "career.dasha.antardasha_of_lord10",
    ]
    everything = library.select(context, limit=10)
    assert [i.situation.situation_id for i in everything][3:] == [
        "career.synthesis.lord10_rules_lagna",
        "career.synthesis.lord10_own_sign",
        "career.synthesis.lord10_in_kendra",
    ]


# --- the review pack -----------------------------------------------------------------------------


def test_the_review_pack_is_current_and_lists_every_commentary() -> None:
    corpus = active_commentary_corpus()
    pack = render(corpus)
    assert PACK.read_text() == pack, "re-render: python -m astrologer.knowledge.commentary_review"
    assert "**Status: DRAFT.**" in pack
    assert "Only your approval (Pandit Shastri) lets the app show a commentary" in pack
    assert "does not unlock one" in pack
    assert f'"{REVIEWED_COMMENTARY_LABEL}"' in pack
    for item in situation_catalogue():
        assert f"`{item.situation_id}`" in pack
        assert item.condition.describe() in pack
    for record in corpus.records:
        assert f"> {record.text}" in pack
        assert " · ".join(record.sources) in pack
    assert pack.count("- [ ] Approve\n- [ ] Edit\n- [ ] Reject") == 35
    assert "without an API call" in pack


def _tick(pack: str, commentary_id: str, choice: str, edit: str = "", notes: str = "") -> str:
    start = pack.index(f"`{commentary_id}`")
    end = pack.find("\n#### ", start)
    end = len(pack) if end < 0 else end
    block = pack[start:end].replace(f"- [ ] {choice}", f"- [x] {choice}", 1)
    block = block.replace("Edit:\n", f"Edit: {edit}\n", 1).replace("Notes:\n", f"Notes: {notes}\n")
    return pack[:start] + block + pack[end:]


def test_applying_the_reviewers_ticks_records_approve_edit_and_reject() -> None:
    corpus = active_commentary_corpus()
    pack = render(corpus)
    edited = (
        "When the lord of your 10th house sits in your 5th house, work and intelligence meet. "
        "In practice it is read as work that draws on judgment and ideas. It names no title."
    )
    pack = _tick(pack, "career.natal.lord10_in_4", "Approve", notes="verse 73 fits")
    pack = _tick(pack, "career.natal.lord10_in_5", "Edit", edit=edited)
    pack = _tick(pack, "career.natal.lord10_in_6", "Edit", edit="Work will rise. Soon. Surely.")
    pack = _tick(pack, "career.natal.lord10_in_9", "Reject")
    updated, outcome = apply_review(
        pack,
        corpus,
        approved_by="reviewer",
        approved_on=date(2026, 12, 20),
        channel="written verdicts relayed by the project owner",
    )
    assert outcome.approved == ("career.natal.lord10_in_4",)
    assert outcome.edited == ("career.natal.lord10_in_5",)
    assert outcome.rejected == ("career.natal.lord10_in_9",)
    assert outcome.refused and outcome.refused[0][0] == "career.natal.lord10_in_6"
    assert updated.version == "v2"
    records = {r.commentary_id: r for r in updated.records}
    approved = records["career.natal.lord10_in_4"]
    assert approved.unlocked and approved.reviewer_approval is not None
    assert approved.reviewer_approval.reviewer == "Pandit Shastri"
    assert approved.reviewer_approval.notes == "verse 73 fits"
    assert records["career.natal.lord10_in_5"].text == edited
    assert records["career.natal.lord10_in_6"].status == "DRAFT"
    assert records["career.natal.lord10_in_9"].status == "REJECTED"
    assert CommentaryLibrary(corpus=updated).approved_count == 2


def test_the_owners_ticks_are_recorded_but_unlock_nothing() -> None:
    corpus = active_commentary_corpus()
    pack = _tick(render(corpus), "career.natal.lord10_in_4", "Approve")
    pack = _tick(pack, "career.natal.lord10_in_5", "Reject")
    updated, outcome = apply_review(
        pack, corpus, approved_by="owner", approved_on=date(2026, 12, 7)
    )
    records = {r.commentary_id: r for r in updated.records}
    assert records["career.natal.lord10_in_4"].status == "OWNER_APPROVED"
    assert records["career.natal.lord10_in_5"].status == "DRAFT"  # only the reviewer rejects
    assert "career.natal.lord10_in_5" in outcome.unticked
    assert not CommentaryLibrary(corpus=updated).active
    # The reviewer can still approve an owner-approved commentary.
    again, outcome = apply_review(
        _tick(render(updated), "career.natal.lord10_in_4", "Approve"),
        updated,
        approved_by="reviewer",
        approved_on=date(2026, 12, 20),
        channel="written verdicts relayed by the project owner",
    )
    assert outcome.approved == ("career.natal.lord10_in_4",)
    assert CommentaryLibrary(corpus=again).active


# --- the view: off until approvals exist ---------------------------------------------------------


def test_with_no_approval_every_request_and_view_is_v5_byte_for_byte() -> None:
    """The preview is unchanged: the writer's and judge's requests (instructions and payload)
    and the accepted views for three synthetic births, six domains, toggle off and on, hash to
    the values recorded before NEXT-COMMENTARY-01 changed any code."""
    baseline = json.loads(BASELINE.read_text())
    seen: dict[str, list[object]] = {}
    for index, birth in enumerate(BASELINE_BIRTHS):
        for domain, question in QUESTIONS.items():
            for provisional in (False, True):
                writer, judge = FakeWriter(), FakeJudge()
                test_client = view_client(writer, judge)
                (answer,) = answers(test_client, question, birth=birth, provisional=provisional)
                view = fetch(test_client, answer)
                digest = hashlib.sha256()
                for request in (*writer.requests, *judge.requests):
                    digest.update(request.system_instructions.encode())
                    digest.update(b"\0")
                    digest.update(request.user_payload_json.encode())
                    digest.update(b"\1")
                kept = (
                    "paragraphs",
                    "input_version",
                    "writer_prompt_version",
                    "judge_prompt_version",
                    "checks_version",
                    "input_sha256",
                )
                text = json.dumps({k: view[k] for k in kept}, sort_keys=True) if view else ""
                seen[f"{index}:{domain}:{int(provisional)}"] = [
                    digest.hexdigest(),
                    hashlib.sha256(text.encode()).hexdigest(),
                    len(writer.requests) + len(judge.requests),
                ]
    assert seen == baseline


def test_owner_approved_commentaries_leave_the_view_v5() -> None:
    corpus = active_commentary_corpus()
    owner = CommentaryCorpus.model_validate(
        {
            **corpus.model_dump(),
            "records": [
                {
                    **r.model_dump(),
                    "status": "OWNER_APPROVED",
                    "owner_approval": {"approved_on": "2026-12-06"},
                }
                for r in corpus.records
            ],
        }
    )
    writer = FakeWriter()
    test_client = view_client(writer, FakeJudge(), CommentaryLibrary(corpus=owner))
    (answer,) = answers(test_client, QUESTIONS["career"], birth=RICH)
    view = fetch(test_client, answer)
    assert view is not None and view["input_version"] == "astro-view-input-v5"
    payload = json.loads(writer.requests[0].user_payload_json)["INPUT"]
    assert "commentaries_for_this_chart" not in payload
    assert "commentaries" not in view and "segments" not in json.dumps(view)


# --- the view with approved commentaries (stand-in writer) ---------------------------------------

# The kind of view the real writer is meant to write (owner's brief: "showing the intended
# richness"): the reviewed commentaries carry the meaning, the writer's own words connect them.
RICH_DRAFT = [
    "We start with {name:house10} and its lord, because {fact:area_houses}. Your Lagna is "
    "{fact:lagna_sign}, and your houses are counted from it. {name:house10} falls in "
    "{fact:house10_sign}, so {fact:lord10_planet} is {name:lord10}, and it is placed in "
    "{fact:lord10_place}.",
    "Your chart meets the condition of the reviewed rule about where {name:lord10} sits, and a "
    "senior astrologer reads it like this: {comm:c1} The answer also shows a reviewed timing rule "
    "for the period it names, read in practice like this: {comm:c2}",
    "Here is how the periods relate to your question. {fact:periods_domain} {fact:periods_other} "
    "About the period you are in, the commentary adds this. {comm:c3}",
    "A reviewed timing rule matches your chart for the period shown above. Its dates are those of "
    "the calculated Dasha period the rule applies to, not the date of an event.",
]


def rich_view() -> tuple[dict[str, Any], dict[str, Any], FakeWriter, FakeJudge]:
    writer, judge = FakeWriter(lambda payload: RICH_DRAFT), FakeJudge()
    library = CommentaryLibrary(corpus=approved_corpus())
    test_client = view_client(writer, judge, library)
    (answer,) = answers(test_client, QUESTIONS["career"], birth=RICH)
    view = fetch(test_client, answer)
    assert view is not None
    payload = json.loads(writer.requests[0].user_payload_json)["INPUT"]
    return view, payload, writer, judge


def test_the_rich_stand_in_view_weaves_three_reviewed_commentaries() -> None:
    view, payload, writer, judge = rich_view()
    assert (view["input_version"], view["writer_prompt_version"]) == (
        INPUT_VERSION_V6,
        WRITER_PROMPT_VERSION_V6,
    )
    assert (view["judge_prompt_version"], view["checks_version"]) == (
        JUDGE_PROMPT_VERSION_V6,
        CHECKS_VERSION_V6,
    )
    assert view["commentary_release"] == "jyotish.commentary@v1"
    corpus = {r.commentary_id: r for r in active_commentary_corpus().records}
    expected = [
        "career.natal.lord10_in_4",
        "career.timing.v87_lord10_in_4_md",
        "career.dasha.mahadasha_of_lord10",
    ]
    assert [c["commentary_id"] for c in view["commentaries"]] == expected
    for shown in view["commentaries"]:
        assert shown["label"] == REVIEWED_COMMENTARY_LABEL
        assert shown["reviewer"] == "Pandit Shastri"
        assert tuple(shown["sources"]) == corpus[shown["commentary_id"]].sources
    # Each commentary is shown verbatim, as its own segment, where the writer placed it.
    segments = [s for p in view["paragraphs"] for s in p.get("segments", [])]
    marked = [(s["commentary"], s["text"]) for s in segments if "commentary" in s]
    assert marked == [(cid, corpus[cid].text) for cid in expected]
    for paragraph in view["paragraphs"]:
        if paragraph.get("segments"):
            assert " ".join(s["text"] for s in paragraph["segments"]) == paragraph["text"]
    text = " ".join(p["text"] for p in view["paragraphs"])
    assert "{" not in text and "rājya-pradāyinī" in text
    # The models read the commentaries in full, bound to what they go with; no chart value.
    items = payload["commentaries_for_this_chart"]
    assert [(i["ref"], i["goes_with"]) for i in items] == [
        ("{comm:c1}", "{rule:r1}"),
        ("{comm:c2}", "{rule:t1}"),
        ("{comm:c3}", "{fact:periods_domain}"),
    ]
    assert len(writer.requests) == len(judge.requests) == 1


def test_no_chart_value_reaches_a_model_with_commentaries() -> None:
    traces: list[AstroViewTrace] = []
    library = CommentaryLibrary(corpus=approved_corpus())
    writer, judge = FakeWriter(), FakeJudge()
    test_client = view_client(writer, judge, library, traces)
    for birth in (*BASELINE_BIRTHS, RICH):
        for domain in ("career", "marriage"):
            for provisional in (False, True):
                (answer,) = answers(
                    test_client, QUESTIONS[domain], birth=birth, provisional=provisional
                )
                fetch(test_client, answer)
    checked = 0
    bodies = [r.user_payload_json for r in (*writer.requests, *judge.requests)]
    for trace in traces:
        payload = json.dumps(trace.view_input.payload(), ensure_ascii=False)
        for body in bodies:
            if payload in body:
                assert trace.view_input.values_in(body) == ()
                checked += "commentaries_for_this_chart" in body and bool(
                    trace.view_input.commentaries
                )
    assert checked > 0
    assert all(t.reason != "payload_holds_a_chart_value" for t in traces)


def test_every_career_and_marriage_view_passes_with_the_stand_in_writer() -> None:
    traces: list[AstroViewTrace] = []
    library = CommentaryLibrary(corpus=approved_corpus())
    test_client = view_client(FakeWriter(), FakeJudge(), library, traces)
    views = []
    for birth in (*BASELINE_BIRTHS, RICH):
        for domain in ("career", "marriage"):
            for provisional in (False, True):
                (answer,) = answers(
                    test_client, QUESTIONS[domain], birth=birth, provisional=provisional
                )
                views.append(fetch(test_client, answer))
    assert all(view is not None for view in views), [t.reason for t in traces]
    assert all(view["input_version"] == INPUT_VERSION_V6 for view in views if view)
    assert sum(len(view.get("commentaries", ())) for view in views if view) >= 8
    # Other areas have no commentary yet: v6 input, no commentary.
    (answer,) = answers(test_client, QUESTIONS["wealth"], birth=RICH)
    wealth = fetch(test_client, answer)
    assert wealth is not None and "commentaries" not in wealth


# --- the v6 checks -------------------------------------------------------------------------------


def _rich_input() -> AstroViewInput:
    traces: list[AstroViewTrace] = []
    test_client = view_client(
        FakeWriter(lambda payload: RICH_DRAFT),
        FakeJudge(),
        CommentaryLibrary(corpus=approved_corpus()),
        traces,
    )
    (answer,) = answers(test_client, QUESTIONS["career"], birth=RICH)
    fetch(test_client, answer)
    return traces[-1].view_input


def _reasons(draft: list[str], view_input: AstroViewInput) -> list[str]:
    problems, _checked = view_problems(draft, view_input, GLOSSARY)
    return [problem.reason for problem in problems]


def test_v6_checks_free_leads_placement_and_length() -> None:
    view_input = _rich_input()
    assert view_input.v6 and len(view_input.commentaries) == 3
    assert _reasons(RICH_DRAFT, view_input) == []
    # A free lead must name the rule it introduces.
    unnamed = [
        RICH_DRAFT[0],
        RICH_DRAFT[1].replace("the reviewed rule about where", "the text about where"),
        *RICH_DRAFT[2:],
    ]
    assert "rule_not_introduced" in _reasons(unnamed, view_input)
    # The rule's own reference with a free lead, then its commentary: accepted (length allowing).
    with_rule = [
        RICH_DRAFT[0],
        f"{EXAMPLE_LEADS_V6[3]} {{rule:r1}} {COMMENTARY_CONNECTORS[0]} {{comm:c1}} The answer "
        "also shows a reviewed timing rule for the period it names, read in practice like "
        "this: {comm:c2}",
        *RICH_DRAFT[2:],
    ]
    reasons = _reasons(with_rule, view_input)
    assert "rule_not_introduced" not in reasons and "commentary_misplaced" not in reasons
    # A running period's commentary belongs with the period sentence, not in the first paragraph.
    misplaced = [
        RICH_DRAFT[0] + " About the period you are in, the commentary adds this. {comm:c3}",
        RICH_DRAFT[1],
        RICH_DRAFT[2].replace(
            " About the period you are in, the commentary adds this. {comm:c3}", ""
        ),
        RICH_DRAFT[3],
    ]
    assert "commentary_misplaced" in _reasons(misplaced, view_input)
    # Every commentary is used, once.
    dropped = [RICH_DRAFT[0], RICH_DRAFT[1], RICH_DRAFT[2].split(" About")[0], RICH_DRAFT[3]]
    assert "missing_reference" in _reasons(dropped, view_input)
    twice = [*RICH_DRAFT[:3], RICH_DRAFT[3] + " Again: {comm:c1}"]
    assert "reference_repeated" in _reasons(twice, view_input)
    # Rewording a commentary in the writer's own words is caught where it adds a judging word.
    judged = [RICH_DRAFT[0] + " This is a strong placement.", *RICH_DRAFT[1:]]
    assert "evaluative_wording" in _reasons(judged, view_input)


def test_v6_instructions_give_the_judge_the_leads_and_glossary_phrases_word_for_word() -> None:
    glossary_text = " ".join(entry.text for entry in GLOSSARY.entries).lower()
    for phrase in GLOSSARY_PHRASES:
        assert phrase.lower() in glossary_text, phrase
    judge = judge_instructions_v6(GLOSSARY)
    writer = writer_instructions_v6(GLOSSARY)
    assert RULE_LEADS["provisional item"] in judge
    for lead in EXAMPLE_LEADS_V6:
        assert f'"{lead}"' in judge
    for phrase in GLOSSARY_PHRASES:
        assert f'"{phrase}"' in judge
    assert "only that the answer shows such a rule above is supported" in judge
    assert "commentaries_for_this_chart" in writer and "commentaries_for_this_chart" in judge
    assert "say nothing about it, or at most that the answer shows it above" in writer
    # The v5 instructions are untouched (the preview's).
    assert "commentaries_for_this_chart" not in writer_instructions(GLOSSARY)
    assert "commentaries_for_this_chart" not in judge_instructions(GLOSSARY)
    assert "A rule without a ref: say only that the answer shows it above" not in writer
    assert "Never:" in writer and "- predict or time an event" in writer


def test_the_web_marks_each_commentary_with_the_same_label() -> None:
    web = (REPO / "apps/web/src/components/AstrologersView.tsx").read_text()
    assert f'"{REVIEWED_COMMENTARY_LABEL}"' in web


def test_the_gate_counts_commentary_texts_with_the_rule_texts() -> None:
    """The gate's scan: a reviewed commentary is a fixed text like a rule's plain words; a
    placement it names counts with the rule texts (the lawyer's flag), not as a chart value."""
    from astro_view_gate import chart_values

    text = active_commentary_corpus().records[3].text  # the 10th lord in the 4th house
    payload = {
        "INPUT": {
            "rules_shown_in_the_answer": [],
            "commentaries_for_this_chart": [
                {"ref": "{comm:c1}", "about": "x", "goes_with": "", "reviewed_commentary": text}
            ],
        }
    }
    found, in_texts = chart_values(json.dumps(payload, ensure_ascii=False))
    assert found == [] and "house_position" in in_texts
    without = {"INPUT": {"rules_shown_in_the_answer": [], "panel_shown_above": [{"text": text}]}}
    assert "house_position" in chart_values(json.dumps(without, ensure_ascii=False))[0]
