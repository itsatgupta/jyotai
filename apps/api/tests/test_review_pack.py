"""NEXT-PROVISIONAL-01: the final review pack lists every provisional rule for decision."""

from datetime import date
from pathlib import Path

from astrologer.knowledge.general_approval import active_general_approvals
from astrologer.knowledge.models import JyotishDomain
from astrologer.knowledge.provisional import ProvisionalCorpus
from astrologer.knowledge.provisional_pack_v3 import WEALTH_RULES
from astrologer.knowledge.provisional_pack_v7 import (
    ACTIVE_PROVISIONAL_CORPUS,
    NOT_DRAFTED,
    REVIEWER_QUESTIONS,
)
from astrologer.knowledge.provisional_signification import (
    ACTIVE_PROVISIONAL_SIGNIFICATION_CORPUS as SIGNIFICATIONS,
)
from astrologer.knowledge.review_pack import (
    DECISION_LINE,
    build_markdown,
    find_repository_root,
    latest_record_date,
    main,
    markdown_to_html,
)

_ROOT = find_repository_root(Path(__file__).resolve())
_COMMITTED = _ROOT / "research" / "final-review" / "review-pack.md"


def _pack() -> str:
    return build_markdown(
        ACTIVE_PROVISIONAL_CORPUS,
        latest_record_date(ACTIVE_PROVISIONAL_CORPUS, SIGNIFICATIONS),
        NOT_DRAFTED,
        SIGNIFICATIONS,
        REVIEWER_QUESTIONS,
    )


def test_every_provisional_rule_appears_once_with_its_justification_and_decision() -> None:
    pack = _pack()
    # NEXT-WEALTH-01: 12 + 9 Wealth rules; NEXT-PROPERTY-01: + 1 Property rule;
    # NEXT-CHILDREN-01: + 7 Children rules (2 shown, 5 held); 6 + 8 + 4 signification terms.
    # NEXT-EDUCATION-01: + 3 Education rules (all held) and the Mercury learning term.
    assert len(ACTIVE_PROVISIONAL_CORPUS.rules) == 32
    assert pack.count(DECISION_LINE) == 32 + len(SIGNIFICATIONS.terms) == 51
    assert DECISION_LINE == "☐ Approve ☐ Change ☐ Reject"
    for rule in ACTIVE_PROVISIONAL_CORPUS.rules:
        j = rule.justification
        assert pack.count(f"`{rule.rule_id}`") == 1
        for text in (j.original_text, j.draft_translation, j.interpretive_reasoning, j.locator):
            assert text in pack
        assert all(item in pack for item in j.conventions)
        assert rule.statement in pack
        if rule.wording == "held":
            assert f"- **Wording:** held in the app — {rule.held_reason}" in pack
        if rule.translation_held_reason:
            assert f"- **Translation:** not shown in the app — {rule.translation_held_reason}" in (
                pack
            )
    # NEXT-V126: the owner's adoption with its date on an approved item; "(pending)" and "Draft
    # translation" on the rules with held wording only.
    items = (*ACTIVE_PROVISIONAL_CORPUS.rules, *SIGNIFICATIONS.terms)
    drafts = sum(active_general_approvals().status(item) == "DRAFT" for item in items)
    author = "**Author:** drafted_by: AI agent; adopted_by: project owner"
    assert pack.count(f"{author} (pending)") == pack.count("**Draft translation**") == drafts
    assert pack.count(f"{author} (11 Dec 2026)") == len(items) - drafts
    assert pack.count("**Translation**") == len(items) - drafts
    assert "Nothing in this pack is reviewed" not in pack
    assert "**You approved the rules and terms below whose wording is not held" in pack


def test_rules_are_grouped_by_domain_in_domain_order() -> None:
    pack = _pack()
    headings = [line[3:] for line in pack.splitlines() if line.startswith("## ")]
    assert headings == [
        "How to decide",
        "Summary",
        "Education",
        "Wealth",
        "Children",
        "Spirituality",
        "Marriage",
        "Property",
        "Provisional significations: Education",
        "Provisional significations: Wealth",
        "Provisional significations: Children",
        "Provisional significations: Marriage",
        "Provisional significations: Property",
        "Questions for the reviewer",
    ]
    wealth = pack.index("## Wealth")
    assert pack.index("house_lord.7.equals_5.wealth") > wealth
    assert pack.index("house_lord.5.equals_4.education") < wealth
    assert "Domains with no provisional rule yet: General, Career," in pack
    marriage = pack.index("## Marriage")
    assert pack.index("house_lord.7.equals_12.marriage") > marriage
    assert "| Marriage | 9 | 8 |" in pack
    assert "| Wealth | 10 | 2 |" in pack  # v.54 + 9 second-lord rules; v.13 and v.18 held
    assert pack.index("house_lord.2.equals_12.wealth") > wealth
    for note in NOT_DRAFTED["wealth"]:
        assert f"- {note}" in pack
    located = pack.index("### Located, not drafted (Marriage)")
    assert located > pack.index("house_lord.7.equals_12.marriage")
    for note in NOT_DRAFTED["marriage"]:
        assert f"- {note}" in pack
    # NEXT-PROPERTY-01: one Property rule; the eleven other placements are located, not drafted.
    assert "| Property | 1 | 0 |" in pack
    located = pack.index("### Located, not drafted (Property)")
    assert located > pack.index("house_lord.4.equals_2.property")
    for note in NOT_DRAFTED["property"]:
        assert f"- {note}" in pack
    # NEXT-CHILDREN-01: 7 Children rules (9th, 10th shown; 2nd, 5th, 6th, 8th, 12th held); the
    # 1st, 3rd, 4th, 7th and 11th are located, not drafted.
    assert "| Children | 7 | 5 |" in pack
    located = pack.index("### Located, not drafted (Children)")
    assert located > pack.index("house_lord.5.equals_9.children")
    for note in NOT_DRAFTED["children"]:
        assert f"- {note}" in pack
    # NEXT-EDUCATION-01: 4 Education rules (4th shown; 5th, 9th, 10th held); the other eight
    # placements are located, not drafted.
    assert "| Education | 4 | 3 |" in pack
    located = pack.index("### Located, not drafted (Education)")
    assert located > pack.index("house_lord.5.equals_9.education")
    for note in NOT_DRAFTED["education"]:
        assert f"- {note}" in pack


def test_pack_is_deterministic_and_the_committed_pack_is_current() -> None:
    assert _pack() == _pack()
    assert _COMMITTED.read_text(encoding="utf-8") == _pack()


def test_an_empty_corpus_still_builds() -> None:
    empty = ProvisionalCorpus(corpus_id="jyotish.provisional", corpus_version="v0")
    pack = build_markdown(empty, date(2026, 11, 24))
    assert DECISION_LINE not in pack
    assert all(domain.value.title() in pack for domain in JyotishDomain if domain.value != "travel")


def test_html_for_pdf_escapes_and_keeps_the_devanagari() -> None:
    html = markdown_to_html(_pack(), "Pack <x>")
    assert "<title>Pack &lt;x&gt;</title>" in html
    assert "सुतेशे मातृभवने" in html
    assert html.count("☐ Approve ☐ Change ☐ Reject") == 51
    assert "<blockquote>" in html and "<table>" in html


def test_cli_writes_the_markdown_to_the_requested_path(tmp_path: Path) -> None:
    output = tmp_path / "pack.md"
    assert main(["--output", str(output)]) == 0
    assert output.read_text(encoding="utf-8") == _pack()


def test_every_provisional_signification_appears_with_its_tags_and_justification() -> None:
    # NEXT-MARRIAGE-02.
    pack = _pack()
    start = pack.index("## Provisional significations: Education")
    section = pack[start : pack.index("## Questions for the reviewer")]
    for term in SIGNIFICATIONS.terms:
        j = term.justification
        assert section.count(f"`{term.term_id}`") == 1
        label = term.tags[0].domain.value.title()
        assert f"- **Domain tags:** {label} (provisional)" in section
        for text in (j.original_text, j.draft_translation, j.interpretive_reasoning, j.locator):
            assert text in section
        assert term.statement in section
        if term.translation_held_reason:
            assert f"not shown in the app — {term.translation_held_reason}" in section
    assert "tagged Career (reviewed) only" in pack


def test_wealth_rules_and_reviewer_questions_are_in_the_pack() -> None:
    # NEXT-WEALTH-01: every second-lord rule, the held poverty/loss verses, the v.35/v.36
    # conflict and the reviewed-term tagging question.
    pack = _pack()
    for rule in WEALTH_RULES:
        assert f"`{rule.rule_id}`" in pack
    assert "v.35" in pack and "v.36" in pack
    questions = pack[pack.index("## Questions for the reviewer") :]
    for title, text in REVIEWER_QUESTIONS:
        assert title in questions and text in questions
    # NEXT-V130: answered, but for the three that ask for the wording of held rules.
    assert questions.count("Answer: ______________________________") == 3
    answered = questions.count("Answer: approved as currently implemented, 2026-12-25")
    assert answered == len(REVIEWER_QUESTIONS) - 3
    assert "दारकारक" in questions and "दारा सप्तमभावतः" in questions
