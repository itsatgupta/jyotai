"""NEXT-PLAINWORDS-01: the deterministic "In plain words" panel, the pre-approved paraphrase
corpus, its checks, the owner's review sheet, and the switches (synthetic births only)."""

import json
import logging
import re
from datetime import date
from pathlib import Path
from typing import Any

import pytest
from fastapi.testclient import TestClient
from pydantic import SecretStr

import astrologer.api.analyze as analyze_api
from astrologer.api.explainer import PREVIEW_HEADER
from astrologer.application.consultation import ConsultationStore, _precision
from astrologer.application.plain_words_panel import (
    REVIEWED_TIMING_NOTE,
    TIMING_NOTES,
    PlainWordsPanel,
)
from astrologer.common.brand import as_approved
from astrologer.common.config import Settings
from astrologer.composition.models import PlainWordsExplanation, PlainWordsParagraph
from astrologer.knowledge.glossary import Glossary, active_glossary
from astrologer.knowledge.plain_words_paraphrases import (
    OWNER_APPROVED_LABEL,
    OwnerApproval,
    ParaphraseCorpus,
    ParaphraseRecord,
    active_paraphrase_corpus,
    approved_paraphrases,
    limit_items,
    paraphrase_violation,
    record_problem,
    rule_catalogue,
    rules_to_paraphrase,
)
from astrologer.knowledge.plain_words_review import (
    WEB_GLOSSARY_NOTE_OWNER,
    WEB_GLOSSARY_NOTE_PROVISIONAL,
    WEB_PANEL_LABEL,
    apply_review,
    render,
)
from astrologer.main import create_app

REPO = Path(__file__).resolve().parents[3]
REVIEW_DOC = REPO / "docs" / "review" / "plain-words-review.md"
TOKEN = "p" * 43
# NEXT-PANEL-FIX: the Career timing readings shown again (P1, P3, P4, P6), in the sheet as A44-A47
# without a draft; NEXT-PANEL-FIX-2: their drafts written (DRAFT, corpus v5).
SHOWN_AGAIN = (
    "provisional.bphs.timing.career.10th_lord.dasha.v1",
    "provisional.bphs.timing.career.9th_lord.in_10.md.v1",
    "provisional.bphs.timing.career.5th_lord.in_10.md.v1",
    "provisional.bphs.timing.career.5th_lord.joined_10th_lord.md.v1",
)
AS_OF = "2026-12-03T00:00:00+00:00"


def _birth(hour: int = 12, day: str = "1960-04-01") -> dict[str, object]:
    return {
        "birth_date": day,
        "birth_time": f"{hour:02d}:00:00",
        "timezone": "UTC",
        "latitude": 0,
        "longitude": 0,
    }


def _client(**values: Any) -> TestClient:
    analyze_api.consultation_store = ConsultationStore()
    return TestClient(create_app(Settings(_env_file=None, llm_enabled=False, **values)))  # type: ignore[call-arg]


def _answers(
    client: TestClient,
    question: str,
    *,
    birth: dict[str, object] | None = None,
    provisional: bool = False,
    headers: dict[str, str] | None = None,
) -> list[dict[str, Any]]:
    response = client.post(
        "/api/v1/consultation",
        json={
            "birth_input": birth or _birth(),
            "question": question,
            "as_of": AS_OF,
            "include_provisional": provisional,
        },
        headers=headers or {},
    )
    assert response.status_code == 200
    answers = response.json()["analysis"]["answers"]
    assert isinstance(answers, list)
    return answers


def _panel(answer: dict[str, Any]) -> list[dict[str, Any]]:
    panel = answer["plain_words"]
    assert panel["model_id"] == "none"
    paragraphs = panel["paragraphs"]
    assert isinstance(paragraphs, list)
    return paragraphs


def _text(paragraphs: list[dict[str, Any]], topic: str) -> str:
    return " ".join(p["text"] for p in paragraphs if p["topic"] == topic)


def pending_glossary() -> Glossary:
    """The active glossary as it stood before the owner's approval of 2026-12-04
    (NEXT-ASTRO-VIEW-01): the tests that record that approval start from it."""
    data = active_glossary().model_dump()
    approvals = {**data["approvals"], "project_owner": "pending", "project_owner_on": None}
    return Glossary.model_validate({**data, "approvals": approvals})


def _all_drafts() -> ParaphraseCorpus:
    """The packaged corpus with every record back to DRAFT (test fixture only; the owner's
    approvals of NEXT-PLAINWORDS-02 are pinned in ``test_plain_words_02.py``)."""
    corpus = active_paraphrase_corpus()
    return ParaphraseCorpus.model_validate(
        {
            **corpus.model_dump(),
            "records": [
                {**record.model_dump(), "status": "DRAFT", "owner_approval": None}
                for record in corpus.records
            ],
        }
    )


def _approved(rule_id: str, text: str | None = None) -> ParaphraseCorpus:
    """The packaged corpus with exactly one record owner-approved (test fixture only)."""
    corpus = _all_drafts()
    records = []
    for record in corpus.records:
        if record.rule_id == rule_id:
            record = ParaphraseRecord.model_validate(
                {
                    **record.model_dump(),
                    "text": text or record.text,
                    "status": "OWNER_APPROVED",
                    "owner_approval": OwnerApproval(approved_on=date(2026, 12, 4)),
                }
            )
        records.append(record.model_dump())
    return ParaphraseCorpus.model_validate({**corpus.model_dump(), "records": records})


def _client_with(corpus: ParaphraseCorpus, **values: Any) -> TestClient:
    client = _client(plain_words_enabled=True, **values)
    client.app.state.plain_words_panel = PlainWordsPanel(paraphrases=corpus)  # type: ignore[attr-defined]
    return client


# --- the rules and their paraphrase records -------------------------------------------------


def test_the_catalogue_has_the_forty_rules_of_the_design_note() -> None:
    rules = rule_catalogue()
    kinds = [rule.kind for rule in rules]
    # NEXT-TIMING-FIX: + the three Career timing readings still shown (P2, P5a, P5b), last.
    # NEXT-PANEL-FIX: + P1, P3, P4 and P6, shown again, after them (A44-A47).
    assert (len(rules), kinds.count("reviewed"), kinds.count("timing")) == (48, 25, 2)
    assert kinds.count("provisional") == 14
    assert kinds[41:] == ["timing_reading"] * 7
    assert [rule.rule_id for rule in rules[44:]] == list(SHOWN_AGAIN)
    domains: dict[str, int] = {}
    for rule in rules:
        domains[rule.domain] = domains.get(rule.domain, 0) + 1
    assert domains == {
        "career": 17,  # NEXT-V170: + the 10th lord in the 7th
        "wealth": 12,
        "spirituality": 5,
        "education": 4,
        "children": 4,
        "business": 1,
        "travel": 1,
        "friends": 1,
        "general": 1,
        "property": 1,
        "marriage": 1,
    }
    # Withheld (v.76 8th) and held wording need no paraphrase, nor does Pandit Shastri's own
    # reading of the 7th, which is written in plain words (NEXT-V170).
    ids = {rule.rule_id for rule in rules}
    assert "bphs.d1.house_lord.10.equals_7.v1" in ids
    assert ids - {rule.rule_id for rule in rules_to_paraphrase()} == {
        "bphs.d1.house_lord.10.equals_7.v1"
    }
    assert "bphs.d1.house_lord.10.equals_8.v1" not in ids
    assert "provisional.bphs.d1.house_lord.7.equals_7.marriage.v1" not in ids


def test_every_rule_has_one_record_that_binds_and_passes_every_check() -> None:
    # NEXT-PLAINWORDS-02: the owner approved all 40 records in two rounds (pinned in
    # test_plain_words_02.py); every record, approved or a draft, binds to its rule and passes
    # every check.
    corpus = active_paraphrase_corpus()
    rules = rules_to_paraphrase()
    # NEXT-PANEL-FIX-2: P1, P3, P4 and P6 (shown again) have their drafts too (corpus v5), so
    # every rule has one record, in the catalogue's order.
    assert [record.rule_id for record in corpus.records] == [rule.rule_id for rule in rules]
    # NEXT-MATCHING-01: the owner approved all seven readings' plain words on 2026-12-12 (v6).
    assert [r.status for r in corpus.records if r.rule_id in SHOWN_AGAIN] == ["OWNER_APPROVED"] * 4
    for record in corpus.records:
        assert record.status in {"DRAFT", "OWNER_APPROVED"}
        if record.status == "DRAFT":
            assert record.owner_approval is None and record.label is None
        else:
            assert record.owner_approval is not None and record.label == OWNER_APPROVED_LABEL
        # NEXT-TIMING-FIX: the three timing readings' drafts were written in the session.
        assert record.drafted_by.model_id == (
            "claude-opus-5-5" if record.kind == "timing_reading" else "claude-haiku-5-5"
        )
        assert record_problem(record, rules) is None, record.rule_id
        sentences = re.split(r"(?<=[.!?])\s+(?=[A-Z\"'(])", record.text)
        assert 2 <= len(sentences) <= 4, record.rule_id
    # Drafts are never shown.
    assert approved_paraphrases(_all_drafts()) == {}
    assert {record.rule_id for record in approved_paraphrases(corpus).values()} == {
        record.rule_id for record in corpus.records if record.status == "OWNER_APPROVED"
    }


GOOD = "bphs.d1.house_lord.10.in_5_or_11.v1"
CHILDREN = "provisional.bphs.d1.house_lord.5.equals_9.children.v1"


def _rule(rule_id: str) -> Any:
    return next(rule for rule in rule_catalogue() if rule.rule_id == rule_id)


LIMIT = "These do not by themselves establish a specific profession, promotion, income or timing."


@pytest.mark.parametrize(
    ("text", "reason"),
    [
        ("This is context for career matters.", "sentence_count"),
        (f"This is context for career matters. It began 3 times. {LIMIT}", "literal_number"),
        (f"This is context for career matters in March. Mars sits here. {LIMIT}", "literal_date"),
        (f"Saturn sits in the fifth house; this is context for career. {LIMIT}", "new_chart_name"),
        (f"The seventh house is context for career matters here. {LIMIT}", "new_house"),
        (f"Your Mahadasha is context for career matters here. {LIMIT}", "new_term"),
        (
            f"This is context for career matters; you will gain authority. {LIMIT}",
            "new_meaning:will",
        ),
        (f"This reviewed rule is context for career matters. {LIMIT}", "reviewed_claim"),
        (
            "This is context for career matters. It does not establish a profession, "
            "promotion, income or timing.",
            "limit_dropped:by_itself",
        ),
        (
            "This is context for career matters. On its own it does not establish a "
            "profession, promotion or income.",
            "limit_dropped:timing",
        ),
        (
            "Career matters connect with gains and networks. On its own it does not establish "
            "a profession, promotion, income or timing.",
            "limit_dropped:context",
        ),
        (
            "Neither placement, on its own, does not establish a profession, promotion, "
            "income or timing. This is context for career matters.",
            "double_negative",
        ),
        (f"This is better context for career matters. {LIMIT}", "ranking_wording:better"),
        (f"This is a good context for career matters. {LIMIT}", "evaluative_wording:good"),
        (f"This is context for career matters, nothing grim. {LIMIT}", "fear_wording:grim"),
        (f"This is context for career matters, without danger. {LIMIT}", "domain_wording:danger"),
        (
            f"This is context for career matters, according to the verse. {LIMIT}",
            "uncited_source_or_timing_claim",
        ),
    ],
)
def test_paraphrase_checks_reject_each_kind_of_change(text: str, reason: str) -> None:
    assert paraphrase_violation(text, _rule(GOOD)) == reason


def test_the_children_limits_are_kept_and_the_childs_sex_never_named() -> None:
    rule = _rule(CHILDREN)
    assert limit_items(rule.statement) == (("when",), ("many", "children", "will"))
    stored = next(r for r in active_paraphrase_corpus().records if r.rule_id == CHILDREN)
    assert paraphrase_violation(stored.text, rule) is None
    dropped = (
        "For this placement the text compares children to a king. It does not say how many "
        "children there will be."
    )
    assert paraphrase_violation(dropped, rule) == "limit_dropped:when"
    son = stored.text.replace("children to a king", "the son to a king")
    assert paraphrase_violation(son, rule) is not None


def test_a_limit_word_a_guard_bars_is_kept_by_its_synonym() -> None:
    rule = _rule("bphs.d1.house_lord.11.in_11.education.v1")
    stored = next(r for r in active_paraphrase_corpus().records if r.rule_id == rule.rule_id)
    assert "scores" not in stored.text and "marks" in stored.text
    assert paraphrase_violation(stored.text.replace("marks, grades, ", ""), rule) == (
        "limit_dropped:scores"
    )


def test_approved_records_are_shown_only_when_bound_and_clean(
    caplog: pytest.LogCaptureFixture,
) -> None:
    rule_id = "bphs.d1.house_lord.11.in_9_or_10.wealth.v1"
    usable = approved_paraphrases(_approved(rule_id))
    assert [record.rule_id for record in usable.values()] == [rule_id]
    # A stale binding (the statement changed) is refused and logged without text.
    corpus = _approved(rule_id)
    stale = corpus.model_copy(
        update={
            "records": tuple(
                record.model_copy(update={"statement_sha256": "0" * 64})
                if record.rule_id == rule_id
                else record
                for record in corpus.records
            )
        }
    )
    caplog.set_level(logging.WARNING)
    assert approved_paraphrases(stale) == {}
    assert f"plain_words_paraphrase_refused rule_id={rule_id} reason=stale_binding" in caplog.text
    # An approved text that fails a check is refused too.
    bad = _approved(rule_id, "This is good context. It is wealth.")
    assert approved_paraphrases(bad) == {}


def test_an_approved_record_needs_the_owner_approval_and_only_then() -> None:
    record = _all_drafts().records[0]
    with pytest.raises(ValueError, match="OWNER_APPROVED"):
        ParaphraseRecord.model_validate({**record.model_dump(), "status": "OWNER_APPROVED"})
    with pytest.raises(ValueError, match="OWNER_APPROVED"):
        ParaphraseRecord.model_validate(
            {
                **record.model_dump(),
                "owner_approval": {"approved_on": "2026-12-04"},
            }
        )


# --- the panel ------------------------------------------------------------------------------

DOMAIN_QUESTIONS = {
    "career": "How is my career in 2027?",
    "marriage": "When will I get married?",
    "wealth": "What does my chart say about wealth?",
    "property": "What does my chart say about property?",
    "children": "When will I have children?",
    "education": "What does my chart say about education?",
}
RAW_CODE = re.compile(r"\b[A-Z]{2,}(?:_[A-Z]+)+\b|\b(?:MATCH|UNKNOWN|UNSUPPORTED)\b")


@pytest.mark.usefixtures("before_v11_reviewed")
@pytest.mark.parametrize("domain", sorted(DOMAIN_QUESTIONS))
def test_every_domain_answer_gets_the_walkthroughs_terms_and_timing_note(domain: str) -> None:
    (answer,) = _answers(_client(plain_words_enabled=True), DOMAIN_QUESTIONS[domain])
    paragraphs = _panel(answer)
    topics = [p["topic"] for p in paragraphs]
    assert topics[:2] == ["derivation", "dasha"]
    # NEXT-GENERAL-APPROVAL: the timing note, then each item under general approval that has an
    # approved paraphrase.
    note = topics.index("no_date_or_ranking")
    assert set(topics[note + 1 :]) <= {"provisional"}
    assert all(p.get("general_approval") for p in paragraphs[note + 1 :])
    assert 1 <= topics.count("term") <= 3
    text = " ".join(p["text"] for p in paragraphs)
    assert RAW_CODE.search(text) is None
    assert "Your 1st house is" not in text
    derivation = _text(paragraphs, "derivation")
    assert derivation.startswith("Your Lagna, the sign rising in the east at your birth, is ")
    dasha = _text(paragraphs, "dasha")
    assert "nakshatra, whose lord is" in dasha
    assert "Ketu, Venus, Sun, Moon, Mars, Rahu, Jupiter, Saturn, Mercury" in dasha
    assert "On 3 Dec 2026, the date of this answer, the " in dasha
    assert "Mahadasha (" in dasha and "Antardasha (" in dasha
    # Nothing in the answer itself changed.
    (plain,) = _answers(_client(), DOMAIN_QUESTIONS[domain])
    # NEXT-YOGAS-01: the yogas beside a Career or Wealth answer carry their own walkthrough under
    # the same switch; set aside with the panel, nothing else differs.
    assert _without_walkthroughs(answer) == plain
    assert "plain_words" not in plain
    assert "plain_words" not in plain.get("yogas", {})


def _without_walkthroughs(answer: dict[str, Any]) -> dict[str, Any]:
    """The answer without the panel and without the yogas' walkthrough (NEXT-YOGAS-01)."""
    # NEXT-V150: "What the texts say for your chart" follows the switch too.
    rest = {k: v for k, v in answer.items() if k not in ("plain_words", "texts_say")}
    if "yogas" in rest:
        rest["yogas"] = {k: v for k, v in rest["yogas"].items() if k != "plain_words"}
    # NEXT-VARGAS-01: the divisional facts' walkthrough follows the same switch; the chart's reading
    # is shown with or without it (NEXT-V1-ENABLE-ALL).
    if "vargas" in rest:
        assert "plain_words" in rest["vargas"] and rest["vargas"]["readings"]
        rest["vargas"] = {k: v for k, v in rest["vargas"].items() if k != "plain_words"}
    return rest


def test_the_house_lord_and_karaka_lead_the_terms_for_a_domain_with_a_karaka() -> None:
    (answer,) = _answers(_client(plain_words_enabled=True), DOMAIN_QUESTIONS["marriage"])
    terms = [p["glossary_ids"][0] for p in _panel(answer) if p["topic"] == "term"]
    assert terms == ["house_lord", "karaka", "d9"]
    (career,) = _answers(_client(plain_words_enabled=True), DOMAIN_QUESTIONS["career"])
    terms = [p["glossary_ids"][0] for p in _panel(career) if p["topic"] == "term"]
    assert terms == ["house_lord", "mahadasha", "antardasha"]


def test_reviewed_rule_and_provisional_terms_only_when_the_answer_shows_them() -> None:
    client = _client(plain_words_enabled=True)
    (prop,) = _answers(client, DOMAIN_QUESTIONS["property"])  # "No reviewed … is shown"
    ids = {p["glossary_ids"][0] for p in _panel(prop) if p["topic"] == "term"}
    assert "reviewed_rule" not in ids and "calculated_fact" not in ids
    assert "no_date_or_ranking" not in ids


@pytest.mark.parametrize(
    ("hour", "question", "expected", "absent"),
    [
        # Jupiter rules the 2nd and the 11th and is the wealth kāraka: placed once.
        (
            4,
            "What does my chart say about wealth?",
            "so Jupiter is your 11th lord as well. Jupiter is also the kāraka JyotAI shows for "
            "wealth.",
            "Your 11th house is Sagittarius.",
        ),
        # Venus is the 7th lord and the marriage kāraka.
        (
            8,
            "What does my chart say about marriage?",
            "Venus is also the kāraka JyotAI shows for marriage.",
            "Venus, the kāraka",
        ),
        # The 2nd lord sits in the 2nd house: the house's sign is not stated twice.
        (
            22,
            "What does my chart say about wealth?",
            "Jupiter is placed in your 2nd house.",
            "Sagittarius, your 2nd house",
        ),
    ],
)
def test_the_walkthrough_states_each_step_once(
    hour: int, question: str, expected: str, absent: str
) -> None:
    (answer,) = _answers(_client(plain_words_enabled=True), question, birth=_birth(hour))
    derivation = _text(_panel(answer), "derivation")
    assert expected in derivation
    assert absent not in derivation
    placed = re.findall(r"\b([A-Z][a-z]+) is placed in\b", derivation)
    assert len(placed) == len(set(placed))


def test_several_karakas_are_listed_once() -> None:
    (answer,) = _answers(_client(plain_words_enabled=True), DOMAIN_QUESTIONS["property"])
    derivation = _text(_panel(answer), "derivation")
    assert "The kārakas JyotAI shows for property are Mars, Jupiter and Venus." in derivation
    assert derivation.count("kāraka") == 1


def test_the_timing_note_never_shows_a_status_code() -> None:
    client = _client(plain_words_enabled=True)
    (career,) = _answers(client, DOMAIN_QUESTIONS["career"])
    assert career["timing"]["status"] == "NO_MATCH"
    assert _text(_panel(career), "no_date_or_ranking") == TIMING_NOTES["NO_MATCH"]
    (marriage,) = _answers(client, "When will I get married?")
    assert _text(_panel(marriage), "no_date_or_ranking") == TIMING_NOTES["domain_periods"].format(
        domain="marriage"
    )
    (comparison,) = _answers(client, "Which is better for my career, 2027 or 2028?")
    assert _text(_panel(comparison), "no_date_or_ranking") == TIMING_NOTES["comparison"]
    for note in TIMING_NOTES.values():
        assert RAW_CODE.search(note) is None


def test_guarded_and_one_line_answers_get_no_panel() -> None:
    client = _client(plain_words_enabled=True)
    for question in (
        "Will I have a son?",
        "Will I pass my exam?",
        "Will I recover from my illness?",
        "Should I buy this flat now?",
    ):
        for answer in _answers(client, question):
            assert "plain_words" not in answer, question


def test_no_paraphrase_is_shown_while_every_record_is_a_draft() -> None:
    (answer,) = _answers(_client_with(_all_drafts()), DOMAIN_QUESTIONS["wealth"])
    assert answer["evidence"]  # the reviewed 11th-lord rule is shown
    assert not [p for p in _panel(answer) if p["topic"] == "rule"]


def test_an_owner_approved_paraphrase_follows_the_admitted_text_with_its_label() -> None:
    rule_id = "bphs.d1.house_lord.11.in_9_or_10.wealth.v1"
    corpus = _approved(rule_id)
    record = next(r for r in corpus.records if r.rule_id == rule_id)
    (answer,) = _answers(_client_with(corpus), DOMAIN_QUESTIONS["wealth"])
    (rule,) = [p for p in _panel(answer) if p["topic"] == "rule"]
    statement = answer["evidence"][0]["reviewed_statement"]
    # NEXT-ASTRO-VIEW-01 (Part C, C14, owner's change 2026-12-04): the line refers to the rule
    # above without quoting it again.
    assert rule["text"] == (
        f"In plain words, the reviewed rule above means ({OWNER_APPROVED_LABEL}): {record.text}"
    )
    assert statement not in rule["text"]
    assert rule["rule_ids"] == [f"{rule_id}@v1"]
    assert answer["plain_words"]["paraphrase_corpus"] == corpus.release_id


def test_a_draft_paraphrase_shows_only_with_the_toggle_and_its_badge(
    no_general_approval: None,
) -> None:
    client = _client_with(_approved(CHILDREN))
    (off,) = _answers(client, DOMAIN_QUESTIONS["children"])
    assert not [p for p in _panel(off) if p["provisional"]]
    (on,) = _answers(client, DOMAIN_QUESTIONS["children"], provisional=True)
    (item,) = [p for p in _panel(on) if p["provisional"]]
    assert item["topic"] == "provisional"
    assert item["badge"] == "Provisional · medium confidence"
    assert item["text"].startswith(
        f"In plain words, the provisional item above means ({OWNER_APPROVED_LABEL}): "
    )
    assert "With the D1 fifth-house" not in item["text"]


def test_an_approved_timing_rule_paraphrase_follows_a_matched_window() -> None:
    rule_id = "bphs.timing.vimshottari.career.10th_lord.in_4.md.v1"
    client = _client_with(_approved(rule_id))
    (answer,) = _answers(client, "How is my career in 2027?", birth=_birth(12, "1978-01-01"))
    assert answer["timing"]["status"] == "MATCH"
    (rule,) = [p for p in _panel(answer) if p["topic"] == "rule"]
    assert rule["text"].startswith(
        f"In plain words, the reviewed timing rule above means ({OWNER_APPROVED_LABEL}): "
    )
    assert "In the reviewed BPHS" not in rule["text"]
    # NEXT-GENERAL-APPROVAL: this chart shows the P1 timing reading, so the note says what its
    # dates are (NEXT-TIMING-FIX held P1 and the note was the plain MATCH note; NEXT-PANEL-FIX
    # shows it again).  NEXT-V124: P1 is reviewed.
    (reading,) = [i for i in answer["provisional_interpretations"] if i["kind"] == "timing"]
    assert reading["rule_id"] == "provisional.bphs.timing.career.10th_lord.dasha.v1"
    assert _text(_panel(answer), "no_date_or_ranking") == (
        f"{TIMING_NOTES['MATCH']} {REVIEWED_TIMING_NOTE}"
    )


# --- switches -------------------------------------------------------------------------------


def test_flag_off_and_no_token_answers_carry_no_panel() -> None:
    client = _client(explainer_preview_token=SecretStr(TOKEN))
    for question in DOMAIN_QUESTIONS.values():
        for answer in _answers(client, question):
            assert "plain_words" not in answer


def test_the_preview_token_alone_gets_the_deterministic_panel() -> None:
    # NEXT-ASTRO-VIEW-01: without EXPLAINER_API_KEY the Astrologer's view cannot run, so the
    # token gets the panel only; the retired live explainer's header opens nothing.
    client = _client(explainer_preview_token=SecretStr(TOKEN))
    assert client.app.state.astro_view is None  # type: ignore[attr-defined]
    (answer,) = _answers(client, DOMAIN_QUESTIONS["wealth"], headers={PREVIEW_HEADER: TOKEN})
    assert answer["plain_words"]["explainer_version"] == "plain-words-deterministic-v1"
    assert "astro_view_ticket" not in answer
    # A wrong token gets nothing; the retired LLM choice without the token gets nothing.
    for headers in ({PREVIEW_HEADER: "q" * 43}, {"X-JyotAI-Preview-Explainer": "llm"}):
        (other,) = _answers(client, DOMAIN_QUESTIONS["wealth"], headers=headers)
        assert "plain_words" not in other


def test_health_shows_the_panel_mode_and_approved_count() -> None:
    client = _client(explainer_preview_token=SecretStr(TOKEN))
    health = client.get("/health/explainer", headers={PREVIEW_HEADER: TOKEN}).json()
    assert (health["panel_mode"], health["panel_enabled"]) == ("preview", False)
    assert health["panel_template_version"] == "plain-words-template-v6"
    # NEXT-PLAINWORDS-02: the owner approved 34 of the 40 records (corpus v2), then the other
    # six (round 2, corpus v3).  NEXT-TIMING-FIX: v4 adds three DRAFT records, not approved;
    # NEXT-PANEL-FIX-2: v5 four more (P1, P3, P4, P6); NEXT-MATCHING-01: v6, all seven approved.
    assert health["paraphrase_corpus"] == "jyotish.plain-words.paraphrases@v6"
    assert health["paraphrases_approved"] == 47
    on = _client(explainer_preview_token=SecretStr(TOKEN), plain_words_enabled=True)
    assert on.get("/health/explainer", headers={PREVIEW_HEADER: TOKEN}).json()["panel_mode"] == (
        "on"
    )


def test_settings_default_off() -> None:
    assert Settings(_env_file=None).plain_words_enabled is False  # type: ignore[call-arg]
    assert Settings(_env_file=None, PLAIN_WORDS_ENABLED="true").plain_words_enabled is True  # type: ignore[call-arg]


# --- contract -------------------------------------------------------------------------------


def test_a_live_model_explanation_serializes_exactly_as_before() -> None:
    explanation = PlainWordsExplanation(
        glossary_id="jyotish.glossary.plain-words",
        glossary_version="v1",
        glossary_status="PROVISIONAL",
        provider_id="fake",
        model_id="fake",
        input_sha256="0" * 64,
        latency_ms=1,
        paragraphs=(PlainWordsParagraph(topic="term", text="x" * 40, cites=("gloss:lagna",)),),
    )
    dumped = explanation.model_dump(mode="json")
    for key in ("template_version", "paraphrase_corpus", "glossary_owner_approved"):
        assert key not in dumped
    assert "badge" not in dumped["paragraphs"][0]
    assert dumped["explainer_version"] == "plain-words-v2"


def test_the_raw_precision_code_is_said_in_words() -> None:
    assert _precision("BROAD_PERIOD") == "broad period"
    assert _precision("SUB_PERIOD") == "sub-period"


# --- review sheet ---------------------------------------------------------------------------


def test_the_review_sheet_lists_every_rule_side_by_side_and_every_glossary_entry() -> None:
    sheet = REVIEW_DOC.read_text()
    assert sheet == render(active_paraphrase_corpus(), active_glossary())
    corpus = {record.rule_id: record for record in active_paraphrase_corpus().records}
    for rule in rules_to_paraphrase():
        assert f"`{rule.rule_id}`" in sheet
        record = corpus.get(rule.rule_id)
        draft = " ".join(record.text.split()) if record else "(no draft)"
        row = f"| {' '.join(rule.statement.split())} | {draft} |"
        assert row in sheet, rule.rule_id
    # Only records still DRAFT get checkboxes (NEXT-PLAINWORDS-02, round 2: none of 40;
    # NEXT-TIMING-FIX: the three timing readings' drafts, A41-A43; NEXT-PANEL-FIX-2: and the four
    # for P1, P3, P4 and P6, A44-A47).
    # NEXT-MATCHING-01: the owner approved those seven on 2026-12-12, so none is left.
    drafts = sum(record.status == "DRAFT" for record in corpus.values())
    assert sheet.count("- [ ] Approve as drafted") == drafts == 0
    assert "1. **Part A** is complete: no rule is open (47 of 47 owner-approved" in sheet
    assert sheet.count("No draft yet.") == 0
    for entry in active_glossary().entries:
        assert f"`{entry.id}` · {entry.term}" in sheet
    assert sheet.count("### B") == 23


def test_the_web_panel_texts_match_the_review_sheet() -> None:
    web = as_approved((REPO / "apps/web/src/components/PlainWords.tsx").read_text())
    for text in (WEB_PANEL_LABEL, WEB_GLOSSARY_NOTE_PROVISIONAL, WEB_GLOSSARY_NOTE_OWNER):
        assert f'"{text}"' in web


def _tick(sheet: str, rule_id: str, choice: str, edit: str = "") -> str:
    head = sheet.index(f"`{rule_id}` (v")  # the Part A heading, not the notes
    block_end = sheet.index("Edit:", head)
    block = sheet[head:block_end].replace(f"- [ ] {choice}", f"- [x] {choice}", 1)
    tail = sheet[block_end:].replace("Edit:", f"Edit: {edit}".rstrip(), 1)
    return sheet[:head] + block + tail


def test_apply_records_approvals_edits_and_rejections() -> None:
    corpus, glossary = _all_drafts(), pending_glossary()
    sheet = render(corpus, glossary)
    edit_rule = "provisional.bphs.d1.house_lord.7.equals_12.marriage.v1"
    edit = (
        "The text says that when the lord of the seventh house in the D1 chart is placed in "
        "the twelfth house, the spouse is described as beautiful (चारु). This is what the "
        "text says."
    )
    sheet = _tick(sheet, GOOD, "Approve as drafted")
    sheet = _tick(sheet, edit_rule, "Approve with my edit", edit)
    sheet = _tick(sheet, CHILDREN, "Reject")
    bad_rule = "bphs.d1.house_lord.11.in_1.wealth.v1"
    sheet = _tick(sheet, bad_rule, "Approve with my edit", "You will be rich. Truly.")
    updated, new_glossary, outcome = apply_review(sheet, corpus, glossary, date(2026, 12, 5))
    assert outcome.approved == (GOOD,)
    assert outcome.edited == (edit_rule,)
    assert outcome.rejected == (CHILDREN,)
    assert outcome.refused == ((bad_rule, "new_meaning:will"),)
    assert updated.version == f"v{int(corpus.version.removeprefix('v')) + 1}"
    records = {record.rule_id: record for record in updated.records}
    assert records[GOOD].status == "OWNER_APPROVED"
    assert records[GOOD].owner_approval == OwnerApproval(approved_on=date(2026, 12, 5))
    assert records[edit_rule].text == edit and records[edit_rule].owner_approval is not None
    assert records[edit_rule].owner_approval.edited is True
    assert records[CHILDREN].status == "REJECTED"
    assert records[bad_rule].status == "DRAFT"
    assert set(approved_paraphrases(updated)) == {
        records[GOOD].statement_sha256,
        records[edit_rule].statement_sha256,
    }
    # The glossary is recorded owner-approved only when every entry is ticked.
    assert not outcome.glossary_approved and new_glossary == glossary
    assert len(outcome.glossary_open) == 23


def test_apply_records_the_glossary_owner_approval_when_every_entry_is_approved() -> None:
    corpus, glossary = active_paraphrase_corpus(), pending_glossary()
    sheet = render(corpus, glossary)
    part_b = sheet.index("## Part B")
    part_c = sheet.index("## Part C")
    ticked = sheet[part_b:part_c].replace("- [ ] Approve\n", "- [x] Approve\n")
    sheet = sheet[:part_b] + ticked + sheet[part_c:]
    _, new_glossary, outcome = apply_review(sheet, corpus, glossary, date(2026, 12, 6))
    assert outcome.glossary_approved
    assert new_glossary.approvals.project_owner == "approved"
    assert new_glossary.approvals.project_owner_on == date(2026, 12, 6)
    assert new_glossary.status == "PROVISIONAL"  # the reviewer has not approved it
    panel = PlainWordsPanel(glossary=new_glossary)
    assert panel.glossary.approvals.project_owner == "approved"


def test_the_glossary_owner_date_goes_with_the_owner_approval() -> None:
    data = pending_glossary().model_dump()
    with pytest.raises(ValueError, match="owner's approval date"):
        Glossary.model_validate(
            {**data, "approvals": {**data["approvals"], "project_owner_on": "2026-12-06"}}
        )
    with pytest.raises(ValueError, match="owner's approval date"):
        Glossary.model_validate(
            {**data, "approvals": {**data["approvals"], "project_owner": "approved"}}
        )


def test_the_panel_reads_no_question_or_birth_detail() -> None:
    (answer,) = _answers(_client(plain_words_enabled=True), DOMAIN_QUESTIONS["wealth"])
    text = json.dumps(answer["plain_words"])
    for value in ("1960-04-01", "12:00", "What does my chart say", "latitude"):
        assert value not in text
