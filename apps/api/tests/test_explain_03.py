"""NEXT-EXPLAIN-03: data minimisation of the explainer's provider payload (packet v3).

The provider receives references with their type (the group they are listed in) and a fixed
role, e.g. ``{period:p2}``: "an Antardasha the answer names, with its dates" or
``{fact:lord10_in}``: "where your tenth lord is placed: its sign and house".  The only texts it
receives (owner decision, 2026-12-02) are the admitted statements of the reviewed and
provisional rules the answer shows and the glossary entries the answer uses.  No date, degree,
longitude, Lagna sign, chart placement or house position leaves the app; the app still renders
every reference from the answer.  The validator is unchanged (v2).  Fake transports
throughout; all births are synthetic.
"""

import json
import re
from collections import Counter
from collections.abc import Callable
from datetime import UTC, datetime

import pytest
from test_explain_01 import (
    CAREER,
    PLAIN_WORDS_CACHE,
    PLAIN_WORDS_COUNTER,
    _answer,
    _by_text,
    _counter,  # noqa: F401 - the autouse fixture resets the counter and the cache
    _Fake,
    _one,
    _service,
    _term_only,
    _validate,
)
from test_explain_02 import MATCH_BIRTH

from astrologer.application.analyze import DeterministicAnalysisRequest
from astrologer.application.domains import DOMAIN_CONFIGS
from astrologer.astrology.chart import Nakshatra
from astrologer.birth.models import BirthInput
from astrologer.composition.models import DetailedComposedAnswer
from astrologer.composition.plain_words import (
    _INSTRUCTIONS,
    PLANETS,
    REFERENCE_RE,
    SIGNS,
    PlainWordsPacket,
    _ParagraphOutput,
    validate_plain_words,
)
from astrologer.knowledge.glossary import active_glossary

QUESTIONS = (
    CAREER,
    "Which is better for my career, 2027 or 2028?",
    "When will I get married?",
    "Will I get married in 2038?",
    "What about my wealth?",
    "Which is better for wealth, 2027 or 2028?",
    "What does my chart say about property?",
    "When will I buy a house?",
    "What does my chart say about children?",
    "When will I have children?",
    "How is my education?",
    "When will I finish my studies?",
    "What does my chart say about travel?",
    "What does my chart say about spirituality?",
)
MATCH_QUESTIONS = ("How is my career in 2027?", "Compare my career in 2027 vs 2028")

_MONTHS = (
    "january february march april may june july august september october november december "
    "jan feb mar apr jun jul aug sep sept oct nov dec"
).split()
_MONTH_RE = re.compile(rf"\b({'|'.join(_MONTHS)})\b", re.I)
_SIGN_RE = re.compile(rf"\b({'|'.join(SIGNS)})\b", re.I)
_PLANET_RE = re.compile(rf"\b({'|'.join(PLANETS)})\b", re.I)
_NAKSHATRA_RE = re.compile(
    rf"\b({'|'.join(sorted({w for n in Nakshatra for w in n.value.split('_') if len(w) > 3}))})\b",
    re.I,
)
_HOUSE_ORDINAL_RE = re.compile(
    r"\b(?:(?:1[0-2]|[1-9])(?:st|nd|rd|th)|first|second|third|fourth|fifth|sixth|seventh|"
    r"eighth|ninth|tenth|eleventh|twelfth)\b",
    re.I,
)


_ANSWERS: list[DetailedComposedAnswer] = []


def _sent(match_birth: bool = False) -> list[tuple[str, PlainWordsPacket, str]]:
    """Every (payload JSON, packet, system instructions) the fake provider received; the
    answers go to ``_ANSWERS``."""
    service, fake = _service(_term_only)
    if match_birth:
        for question in MATCH_QUESTIONS:
            result = service.answer(
                DeterministicAnalysisRequest(
                    birth_input=MATCH_BIRTH,
                    as_of=datetime(2026, 1, 1, tzinfo=UTC),
                    question=question,
                )
            )
            _ANSWERS.extend(result.answers)
    else:
        for question in QUESTIONS:
            for provisional in (False, True):
                _ANSWERS.extend(_answer(service, question, provisional).answers)
    return [
        (request.user_payload_json, packet, request.system_instructions)
        for request, packet in zip(fake.requests, fake.sent, strict=True)
    ]


@pytest.fixture(scope="module")
def sent() -> list[tuple[str, PlainWordsPacket, str]]:
    calls = _sent() + _sent(match_birth=True)
    domains = {packet.domain for _payload, packet, _system in calls}
    assert {"career", "marriage", "wealth", "property", "children", "education"} <= domains
    assert any(packet.include_provisional for _p, packet, _s in calls)
    assert any(packet.timing_match_ids for _p, packet, _s in calls)
    assert any(item.kind == "rule" for _p, packet, _s in calls for item in packet.items)
    assert any(item.kind == "prov" for _p, packet, _s in calls for item in packet.items)
    return calls


def _entries(group: object) -> list[dict[str, object]]:
    """The entries of a payload group (``no_date_paragraph_must_cite`` is a list of refs)."""
    return [entry for entry in group if isinstance(entry, dict)] if isinstance(group, list) else []


_TEXT_GROUPS = {"rules", "provisional_items", "glossary"}


def _outside_texts(payload: str) -> str:
    """The payload without the admitted rule texts and glossary texts (allowed to hold any
    word) and without the reference ids (opaque handles such as {fact:lord10}, {period:p2},
    named by role or position, never by a chart value)."""
    data = json.loads(payload)
    for group in _TEXT_GROUPS:
        for entry in _entries(data.get(group)):
            entry.pop("text", None)
    return REFERENCE_RE.sub(" ", json.dumps(data, ensure_ascii=False))


def test_the_payload_holds_no_digit_month_sign_nakshatra_or_planet(
    sent: list[tuple[str, PlainWordsPacket, str]],
) -> None:
    """Outside the rule and glossary texts and the reference ids, the payload has no digit,
    month name, sign name, nakshatra name, planet name or degree mark."""
    for payload, packet, _system in sent:
        words = _outside_texts(payload)
        assert not re.search(r"\d", words), (packet.domain, re.search(r".{30}\d.{10}", words))
        assert not _MONTH_RE.search(words), _MONTH_RE.search(words)
        assert not _SIGN_RE.search(words), _SIGN_RE.search(words)
        assert not _NAKSHATRA_RE.search(words), _NAKSHATRA_RE.search(words)
        assert not _PLANET_RE.search(words), _PLANET_RE.search(words)
        assert "°" not in words and "′" not in words


def test_no_entry_pairs_a_planet_with_a_house(
    sent: list[tuple[str, PlainWordsPacket, str]],
) -> None:
    """No entry (its reference id and role together, outside the rule and glossary texts)
    names a planet and a house ordinal: a kāraka's id names its planet (fixed per domain) but
    its role names no house."""
    for payload, _packet, _system in sent:
        for group in json.loads(payload).values():
            for entry in _entries(group):
                fields = [str(value) for key, value in entry.items() if key != "text"]
                text = " ".join(fields).replace("_", " ")
                assert not (_PLANET_RE.search(text) and _HOUSE_ORDINAL_RE.search(text)), entry


def test_no_rendered_text_is_sent(sent: list[tuple[str, PlainWordsPacket, str]]) -> None:
    """Each entry is a reference, its role, (glossary) whether the answer uses the term and,
    for rules, provisional items and used glossary entries only, their fixed text; no rendered
    item text (a rule renders the chart's placement before its statement), no timing status
    value, no labels."""
    for payload, packet, _system in sent:
        data = json.loads(payload)
        assert set(data) - {
            "answer_sentences",
            "periods",
            "facts",
            "rules",
            "provisional_items",
        } == {
            "domain",
            "provisional_items_allowed",
            "no_date_paragraph_must_cite",
            "glossary",
        }
        for name, group in data.items():
            for entry in _entries(group):
                assert set(entry) <= {"ref", "role", "answer_uses_term", "text"}, entry
                if "text" in entry:
                    assert name in _TEXT_GROUPS, entry
                if name == "glossary":
                    assert ("text" in entry) is entry["answer_uses_term"], entry
        # Outside the allowed texts (an answer sentence may quote an admitted rule statement).
        outside = _outside_texts(payload)
        for item in packet.items:
            assert item.text not in outside, item.id


def test_rule_texts_are_the_admitted_statements_without_the_placement(
    sent: list[tuple[str, PlainWordsPacket, str]],
) -> None:
    """A rule's text is its statement exactly as admitted (reviewed) or as shown (provisional);
    the placement sentence ("Your D1 tenth-house lord is placed in the sixth house.", "your D1
    2nd house, Libra, whose lord is Venus") never leaves the app.  Glossary texts are the
    entries' own text."""
    admitted = {e.reviewed_statement for a in _ANSWERS for e in a.evidence}
    admitted |= {p.statement for a in _ANSWERS for p in a.provisional_interpretations}
    placements = {e.placement_explanation for a in _ANSWERS for e in a.evidence}
    placements |= {p.placement_explanation for a in _ANSWERS for p in a.provisional_interpretations}
    entries = {f"{{gloss:{entry.id}}}": entry.text for entry in active_glossary().entries}
    checked = 0
    for payload, packet, _system in sent:
        data = json.loads(payload)
        for entry in _entries(data.get("rules")) + _entries(data.get("provisional_items")):
            assert entry["text"] in admitted, entry
            checked += 1
        for entry in _entries(data.get("glossary")):
            if "text" in entry:
                assert entry["text"] == entries[str(entry["ref"])]
        for placement in placements:
            assert placement not in payload, placement
        for item in packet.items:
            if item.kind in {"rule", "prov"}:
                assert item.provider_text is not None
                assert item.text.endswith(" " + item.provider_text), item.id
    assert checked >= 20


def test_reference_ids_name_roles_and_positions_only(
    sent: list[tuple[str, PlainWordsPacket, str]],
) -> None:
    """Fact ids come from a closed set; a planet appears in one only as the domain's fixed
    kāraka (never as a house lord), and the Antardasha order facts are numbered."""
    fact_id = re.compile(
        r"^(lagna|house\d+|ruler\d+|lord\d+|lord\d+_in|moon_nakshatra|nakshatra_lord|"
        r"first_mahadasha|mahadasha_order|antardashas_m\d+|planet_[a-z]+)$"
    )
    glossary_ids = {entry.id for entry in active_glossary().entries}
    for _payload, packet, _system in sent:
        config = {domain.value: c for domain, c in DOMAIN_CONFIGS.items()}.get(packet.domain)
        karakas = set(config.karakas) if config else set()
        for item in packet.items:
            kind, name = item.id.split(":")
            if kind == "fact":
                assert fact_id.match(name), item.id
                if name.startswith("planet_"):
                    assert name.removeprefix("planet_") in karakas, (packet.domain, item.id)
            elif kind == "gloss":
                assert name in glossary_ids
            else:
                assert re.fullmatch(r"[aptlrv]\d+", name), item.id


def test_the_provider_instructions_are_the_same_fixed_text_for_every_chart(
    sent: list[tuple[str, PlainWordsPacket, str]],
) -> None:
    assert {system for _payload, _packet, system in sent} == {_INSTRUCTIONS}
    assert "never echo a role" in _INSTRUCTIONS.lower()


def test_new_interpretation_still_rejects_meaning_the_rule_text_does_not_carry() -> None:
    """With the rule text in hand, a plain-words sentence may use the rule's own words; any
    meaning word the rule text does not carry is still rejected (validator unchanged)."""

    def explain(extra: str) -> Callable[[dict[str, object]], dict[str, object]]:
        def writer(payload: dict[str, object]) -> dict[str, object]:
            (rule,) = _entries(payload["rules"])
            assert "career matters" in str(rule["text"])
            return _one(
                payload,
                f"Here is the reviewed rule the answer quotes: {rule['ref']} "
                f"In plain words, it is context for career matters.{extra}",
                topic="rule",
            )

        return writer

    assert _validate(explain("")).plain_words is not None, PLAIN_WORDS_COUNTER.snapshot()
    for extra, reason in (
        (" It brings fame.", "new_interpretation"),
        (" It promises a promotion.", "new_interpretation"),
        (" It is a good sign.", "evaluative_wording"),
    ):
        PLAIN_WORDS_COUNTER.reset()
        PLAIN_WORDS_CACHE.clear()
        assert _validate(explain(extra)).plain_words is None
        assert PLAIN_WORDS_COUNTER.snapshot() == {"attempted": 1, f"rejected:{reason}": 1}


def test_the_app_still_renders_the_facts_the_provider_never_saw() -> None:
    """The model writes references; the user sees the answer's own signs, houses and dates."""

    def writer(packet: dict[str, object]) -> dict[str, object]:
        period = _by_text(packet, "periods", "the Mercury Mahadasha")["ref"]
        return _one(
            packet, f"First, {{fact:lagna}}. Then, {{fact:lord10_in}}. The answer names {period}."
        )

    service, fake = _service(writer)
    answer = _answer(service).answers[0]
    assert answer.plain_words is not None, PLAIN_WORDS_COUNTER.snapshot()
    (payload,) = [request.user_payload_json for request in fake.requests]
    shown = answer.plain_words.paragraphs[0].text
    for value in ("Virgo", "Aquarius", "6th house", "11 Apr 2024", "11 Apr 2041"):
        assert value in shown and value not in payload
    assert shown == (
        "First, your Lagna is Virgo. Then, your 10th lord is in Aquarius, your 6th house. The "
        "answer names the Mercury Mahadasha (11 Apr 2024 to 11 Apr 2041)."
    )


SYNTHETIC_BIRTHS = tuple(
    BirthInput(
        birth_date=f"19{year}-0{month}-1{day}",
        birth_time="06:30:00",
        timezone="UTC",
        latitude=10 * day,
        longitude=20 * month,
    )
    for year in (55, 70, 85, 92)
    for month in (2, 7)
    for day in (1, 5)
)


def test_different_charts_send_the_same_payload() -> None:
    """The payload depends on the answer's shape, not on the chart: for the Property question
    the synthetic charts give a dozen different packets (which stay in the app; a repeated
    packet is served from the cache), yet nearly all of them send one byte-identical payload."""
    service, fake = _service(_term_only)
    for birth in SYNTHETIC_BIRTHS:
        service.answer(
            DeterministicAnalysisRequest(
                birth_input=birth,
                as_of=datetime(2026, 11, 29, tzinfo=UTC),
                question="What does my chart say about property?",
            )
        )
    distinct_packets = {packet.content_sha256() for packet in fake.sent}
    assert len(distinct_packets) == len(fake.sent) >= 10
    payloads = Counter(request.user_payload_json for request in fake.requests)
    assert max(payloads.values()) >= len(fake.sent) - 2, sorted(payloads.values())


def test_answer_uses_term_is_exactly_what_the_validator_accepts(
    sent: list[tuple[str, PlainWordsPacket, str]],
) -> None:
    glossary = active_glossary()
    for _payload, packet, _system in sent[:6]:
        for entry in glossary.entries:
            paragraph = _ParagraphOutput(
                topic="term", text=f"One word the answer uses: {{gloss:{entry.id}}}"
            )
            rejection = validate_plain_words([paragraph], packet, glossary)
            used = entry.id in packet.terms_in_answer
            assert (rejection is None or rejection.reason != "term_not_in_answer") is used, (
                packet.domain,
                entry.id,
                rejection,
            )


def test_the_no_date_citation_is_the_timing_status_line_whether_or_not_timing_applies(
    sent: list[tuple[str, PlainWordsPacket, str]],
) -> None:
    """Career year answers name the timing status line in both cases, so the payload does not
    say whether a reviewed timing rule matched; every named citation satisfies the validator."""
    glossary = active_glossary()
    year = [
        packet
        for _p, packet, _s in sent
        if packet.domain == "career" and packet.timing_status in {"MATCH", "NO_MATCH"}
    ]
    assert {packet.timing_status for packet in year} == {"MATCH", "NO_MATCH"}
    for packet in year:
        assert packet.no_date_citation() == ("answer:t1",)
    for _payload, packet, _system in sent:
        cite = packet.no_date_citation()
        if packet.timing_match_ids:
            assert len(cite) == 1 and cite[0] in packet.timing_match_ids
        paragraph = _ParagraphOutput(
            topic="no_date_or_ranking",
            text="Notice the answer gives no date: "
            + "".join("{" + c + "} " for c in cite)
            + "{gloss:no_date_or_ranking}",
        )
        rejection = validate_plain_words([paragraph], packet, glossary)
        assert rejection is None or rejection.reason != "timing_match_not_cited", packet.domain


def test_a_karaka_keeps_its_fact_and_a_lord_has_one_placement() -> None:
    """Wealth: the 2nd and 11th lords' placements once each (as lords), Jupiter as kāraka."""
    service, fake = _service(_term_only)
    _answer(service, "What about my wealth?")
    (packet,) = fake.sent
    facts = [item.id for item in packet.items if item.kind == "fact"]
    assert {"fact:lord2_in", "fact:lord11_in", "fact:planet_jupiter"} <= set(facts)
    assert [f for f in facts if f.startswith("fact:planet_")] == ["fact:planet_jupiter"]


def test_a_reference_explanation_passes_from_the_payload_alone() -> None:
    """A writer that sees only the payload (no rendered text) can be accepted."""

    def blind(payload: dict[str, object]) -> dict[str, object]:
        facts = [entry["ref"] for entry in payload["facts"] if "Dasha" not in entry["role"]]  # type: ignore[index, union-attr]
        terms = [e["ref"] for e in payload["glossary"] if e["answer_uses_term"]][:2]  # type: ignore[index, union-attr]
        must = " ".join(payload["no_date_paragraph_must_cite"])  # type: ignore[arg-type]
        return {
            "paragraphs": [
                {"topic": "derivation", "text": " ".join(f"{ref}." for ref in facts[:6])},
                {"topic": "term", "text": "One word the answer uses: " + " ".join(terms)},
                {
                    "topic": "no_date_or_ranking",
                    "text": f"Notice the answer gives no date: {must} {{gloss:no_date_or_ranking}}",
                },
            ]
        }

    class _Blind(_Fake):
        def complete(self, request):  # type: ignore[no-untyped-def]
            self.requests.append(request)
            self.sent.append(self.current)  # type: ignore[arg-type]
            from astrologer.composition.models import CompositionProviderResponse

            output = blind(json.loads(request.user_payload_json))
            return CompositionProviderResponse(
                output_json=json.dumps(output), provider_id="fake", model_id="fake-blind"
            )

    from test_explain_01 import _with

    answer = _answer(_with(_Blind(_term_only))).answers[0]
    assert answer.plain_words is not None, PLAIN_WORDS_COUNTER.snapshot()
    assert _validate(_term_only).plain_words is not None
