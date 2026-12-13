"""NEXT-ASTRO-VIEW-01: the gate for the Astrologer's view (outside production, synthetic births).

Runs the full frozen consultation benchmark (``consultation_quality_benchmark.run``, every
journey, provisional toggle off and on) in this process:

1. **collect**: every journey once with the preview token, the deterministic panel and a
   recording writer: each distinct view input (by the hash of what the models read: the panel's
   reference form, so two charts with the same model input count once) is noted, no model is
   called;
2. **write**: each distinct input through the real writer and judge (concurrently; every call
   observed: outcome, stage, reason, the words at fault, latency, tokens, cost; every request
   scanned for a chart value);
3. **serve**: every journey again with the real writer, now answered from its cache (each
   answer's ticket exchanged for its view, rendered with that answer's own values), recording
   every view the API returned; and once more with both flags off.

Then:

* ``failures_reaching_user``: each returned view's final draft is checked again with every
  deterministic check against that answer's own input (it must pass and render exactly the view
  shown) and its judge verdicts read again (all supported); a view on an answer without a panel
  also counts;
* ``requests_with_a_chart_value``: every writer, rewrite and judge request scanned for a sign or
  nakshatra name, a month, year or date, a period named after its lord, a placement, a house
  position or a planet in its role (owner decision, 2026-12-05: must be 0);
* ``guard_violations``: each returned view's text re-checked with the wording guards
  (children, ranking and match tallies, evaluative, certainty, banned terms, each domain guard);
* ``deterministic_unchanged``: the answer under each view equals the answer without it, and the
  benchmark's results with the view on equal those with both flags off (``journeys_unchanged``);
* acceptance (target 80%), check and judge rejection reasons, first-draft pass rate and
  rewrites, p50/p95 latency (writer, judge, view), cost per call, per attempted view, per
  accepted view and per answer (cache hits cost nothing).

Writes ``docs/review/astro-view-gate-results.json`` and ``docs/review/astro-view-samples.md``
(20 accepted views, the six domains, toggle off and on, each with the writer's references
resolved and the judge's verdict per sentence, and the owner's check: any defect the judge
missed).  Never run it on Render; it refuses to.

    # the key: EXPLAINER_API_KEY, or with --env-file only that key from a git-ignored file
    # (python-dotenv, inside this process); it is never printed
    uv run python tests/astro_view_gate.py --env-file ../../.env --stratified 5 --max-cost-usd 2.50
    uv run python tests/astro_view_gate.py --env-file ../../.env            # every input
    uv run python tests/astro_view_gate.py --env-file ../../.env --limit 40   # a subset
    uv run python tests/astro_view_gate.py --fake          # wiring check, no model

Budget and reruns (owner decision, 2026-12-05, after real runs cost more than planned):

* ``--max-cost-usd``: every real call is priced as it returns; a call is refused before it is
  sent when the spend so far, the calls in flight and this call (estimated at 1.25 times the
  costliest call so far, $0.05 before the first) could pass the cap, and no new view is started
  without room for a whole one.  A refused call drops its view ("provider_failed",
  ``budget_reached``); the run then finishes from what was written and is labelled "STOPPED AT
  BUDGET".  Each finished view is appended to a progress file as it ends
  (``.gate-cache/progress-<UTC time>.jsonl``), so a kill or a sleep loses nothing.
* The replay cache (``.gate-cache/responses/``, git-ignored): each model response by the hash of
  the exact request (model, settings, instructions, input, schema).  A rerun replays a stored
  response at no cost and pays only for requests that changed.  Only responses with no chart
  value in them are stored (they are in reference form); ``--no-replay`` ignores it.
* ``--stratified N``: N distinct model inputs per domain and toggle for the six domains (Career,
  Marriage, Wealth, Property, Children, Education; toggle off and on), in benchmark order: 60 for
  N = 5.  Every benchmark answer that uses one of them is still served and checked.
"""

from __future__ import annotations

import argparse
import json
import os
import signal
import statistics
import sys
import threading
import time
from collections import Counter
from concurrent.futures import ThreadPoolExecutor
from dataclasses import dataclass, field
from pathlib import Path
from typing import Any

HERE = Path(__file__).resolve().parent
REPO = HERE.parents[2]
sys.path.insert(0, str(HERE))

GATE_TOKEN = "gate-" + "x" * 40
TARGET_ACCEPTANCE = 0.80
CACHE_DIR = HERE.parent / ".gate-cache"
SIX_DOMAINS = ("career", "marriage", "wealth", "property", "children", "education")
SAMPLE_PLAN: tuple[tuple[str, bool, int], ...] = (
    # (domain, include_provisional, how many)
    ("career", False, 3),
    ("career", True, 1),
    ("marriage", False, 2),
    ("marriage", True, 1),
    ("wealth", False, 2),
    ("wealth", True, 2),
    ("property", False, 2),
    ("property", True, 1),
    ("children", False, 2),
    ("children", True, 1),
    ("education", False, 2),
    ("education", True, 1),
)


@dataclass
class Seen:
    """One distinct view input and where it occurred."""

    view_input: Any
    question: str
    domain: str
    include_provisional: bool
    direct: str
    answer: str = ""
    occurrences: int = 1


@dataclass
class Gate:
    inputs: dict[str, Seen] = field(default_factory=dict)
    traces: dict[str, Any] = field(default_factory=dict)
    shown: list[tuple[Any, Any, str]] = field(default_factory=list)  # (view, input, domain)
    answers_checked: int = 0
    answers_changed: int = 0
    views_without_panel: int = 0
    tickets_issued: int = 0
    requests_scanned: int = 0
    requests_with_a_chart_value: Counter[str] = field(default_factory=Counter)
    requests_with_rule_text_naming_a_value: Counter[str] = field(default_factory=Counter)
    replayed: set[int] = field(default_factory=set)  # id() of replayed responses (cost 0)
    replayed_calls: int = 0
    not_stored: int = 0
    lock: threading.Lock = field(default_factory=threading.Lock)


# NEXT-COMMENTARY-01: with ``--fake --fake-approved-commentaries`` every draft commentary is marked
# approved in memory (a fake approval, never written), so the stand-in exercises input v8.
_COMMENTARY_LIBRARY: Any = None


def fake_approved_library() -> Any:
    """The commentary library with every draft marked approved by the reviewer, in memory only:
    for the stand-in wiring check, never for a real run."""
    from datetime import date

    from astrologer.knowledge.commentary import (
        CommentaryCorpus,
        CommentaryLibrary,
        CommentaryReviewerApproval,
        active_commentary_corpus,
    )

    corpus = active_commentary_corpus()
    approval = CommentaryReviewerApproval(
        approved_on=date(2026, 12, 6), channel="stand-in wiring check: a fake approval"
    )
    return CommentaryLibrary(
        corpus=CommentaryCorpus.model_validate(
            {
                **corpus.model_dump(),
                "records": [
                    {
                        **record.model_dump(),
                        "status": "REVIEWER_APPROVED",
                        "reviewer_approval": approval,
                    }
                    for record in corpus.records
                ],
            }
        )
    )


def _install(gate: Gate, writer_factory: Any, mode: str) -> None:
    """Route the benchmark's app through the gate: ``mode`` "collect" records inputs only,
    "serve" uses the real (cached) writer.  The deterministic answer is checked unchanged and
    returned without the panel and the view, so the benchmark's own comparisons see the
    flags-off answer."""
    import consultation_quality_benchmark as benchmark

    from astrologer.application import answer as answer_module
    from astrologer.main import create_app

    def gate_app(settings: Any) -> Any:
        app = create_app(settings)
        app.state.astro_view = writer_factory()
        if _COMMENTARY_LIBRARY is not None:
            app.state.commentary_library = _COMMENTARY_LIBRARY
        return app

    benchmark.create_app = gate_app  # type: ignore[attr-defined]
    original = getattr(answer_module.AskJyotAIService, "_gate_original", None)
    if original is None:
        original = answer_module.AskJyotAIService._with_plain_words
        answer_module.AskJyotAIService._gate_original = original  # type: ignore[attr-defined]

    def with_view(self: Any, request: Any, selection: Any, answer: Any, *rest: Any) -> Any:
        result = original(self, request, selection, answer, *rest)
        stripped = result.model_copy(update={"plain_words": None, "astro_view_ticket": None})
        # The ticket is exchanged for the view as the web does after the answer is shown.
        view = view_input = None
        if result.astro_view_ticket is not None and self._astro_view is not None:
            pending = self._astro_view.take(result.astro_view_ticket)
            view = pending.result() if pending is not None else None
            view_input = getattr(self._astro_view, "inputs", {}).get(result.astro_view_ticket)
        with gate.lock:
            gate.answers_checked += 1
            gate.tickets_issued += result.astro_view_ticket is not None
            if stripped != answer:
                gate.answers_changed += 1
            if view is not None:
                if result.plain_words is None:
                    gate.views_without_panel += 1
                gate.shown.append((view, view_input, selection.question_intent.domain.value))
        return stripped

    answer_module.AskJyotAIService._with_plain_words = with_view  # type: ignore[method-assign]


class _Recorder:
    """Collect step: records each distinct input (by what the models read), calls no model and
    issues no ticket."""

    def __init__(self, gate: Gate, glossary: Any) -> None:
        self._gate = gate
        self.glossary = glossary

    def start(self, view_input: Any) -> None:
        key = view_input.payload_sha256()
        with self._gate.lock:
            seen = self._gate.inputs.get(key)
            if seen is not None:
                seen.occurrences += 1
                return None
            context = getattr(_CONTEXT, "value", ("", "", False, "", ""))
            self._gate.inputs[key] = Seen(view_input, *context)
        return None

    def take(self, ticket: str) -> None:
        return None


class _Serving:
    """Serve step: the real writer (from its cache), remembering each ticket's input so a shown
    view is checked against the answer it was rendered for."""

    def __init__(self, real: Any, wanted: set[str] | None = None) -> None:
        self._real = real
        self._wanted = wanted
        self.glossary = real.glossary
        self.inputs: dict[str, Any] = {}
        self._lock = threading.Lock()

    def start(self, view_input: Any) -> str | None:
        if self._wanted is not None and view_input.payload_sha256() not in self._wanted:
            return None  # a subset: inputs outside it never call the model
        ticket: str | None = self._real.start(view_input)
        if ticket is not None:
            with self._lock:
                self.inputs[ticket] = view_input
        return ticket

    def take(self, ticket: str) -> Any:
        return self._real.take(ticket)


_CONTEXT = threading.local()


def _benchmark(enabled: bool) -> dict[str, Any]:
    import consultation_quality_benchmark as benchmark
    from fastapi.testclient import TestClient

    headers = {"X-JyotAI-Preview": GATE_TOKEN} if enabled else {}

    class _GateClient(TestClient):
        def __init__(self, app: Any) -> None:
            super().__init__(app, headers=headers)

    benchmark.TestClient = _GateClient  # type: ignore[misc]
    try:
        return benchmark.run(plain_words_pass=False)
    finally:
        benchmark.TestClient = TestClient  # type: ignore[misc]


def _context_wrapper() -> None:
    """Note the question and domain of each answer for the collect step (gate only)."""
    from astrologer.application import answer as answer_module

    current = answer_module.AskJyotAIService._with_plain_words

    def with_context(self: Any, request: Any, selection: Any, answer: Any, *rest: Any) -> Any:
        direct = (
            answer.consultation_sections[0].text if answer.consultation_sections else answer.answer
        )
        # The answer as the app shows it, section by section (for the samples).
        shown = "\n".join(
            f"- **{section.kind}**: {' '.join(section.text.split())}"
            for section in answer.consultation_sections
            if section.text.strip()
        ) or "- " + " ".join(answer.answer.split())
        _CONTEXT.value = (
            request.question,
            selection.question_intent.domain.value,
            request.include_provisional,
            direct,
            shown,
        )
        return current(self, request, selection, answer, *rest)

    answer_module.AskJyotAIService._with_plain_words = with_context  # type: ignore[method-assign]


# --- the fake transport (wiring check) ------------------------------------------------------


def fake_draft(payload: dict[str, Any]) -> list[str]:
    """A view written from the references alone (no model), in the writer's four paragraphs
    (prompt v4): what we look at and why (references of the chart factors and, when the input
    lists them, of the D9 factors), each rule through its reference after its lead, the period
    sentences after their lead, and a close; padded with fixed sentences to about 150 words of
    its own and the rules' plain words (the wiring check's writer, the "stand-in writer").
    NEXT-PANEL-FIX-2 (input v8): a reading under general approval (an entry with a "label") gets
    the lead that gives its label word for word, never "not yet checked by the expert reviewer"."""
    from astrologer.composition.astro_view import GENERAL_APPROVAL_LEAD, RULE_LEADS

    def lead_for(rule: dict[str, Any]) -> str:
        if rule.get("label"):
            return GENERAL_APPROVAL_LEAD
        return RULE_LEADS[rule["kind"]]

    refs = {r["ref"]: r for r in payload["references"]}
    sections = {s["section"]: s["refs"] for s in payload.get("sections_to_cover", [])}

    def noun_facts(ids: list[str], limit: int) -> list[str]:
        found = [
            "{" + ref + "}"
            for ref in ids
            if ref.startswith("fact:") and refs["{" + ref + "}"]["reads_as"] == "noun phrase"
        ]
        return found[:limit]

    chart = (
        noun_facts(sections.get("chart_factors", []), 3)
        or [
            ref
            for ref, item in refs.items()
            if ref.startswith("{fact:")
            and not ref.startswith("{fact:periods_")
            and item["reads_as"] == "noun phrase"
        ][:3]
    )
    opening = "Let me walk you through how this answer was read from your chart."
    if "{fact:area_houses}" in refs:
        opening += " We start where the method starts, because {fact:area_houses}."
    opening += " " + " ".join(f"Here is {ref}." for ref in chart)
    d9 = noun_facts(sections.get("d9_factors", []), 2)
    if d9:
        opening += (
            " We also look at your D9 (Navamsa) chart, which JyotAI shows as calculated facts "
            "only. " + " ".join(f"Here is {ref}." for ref in d9)
        )
    # NEXT-COMMENTARY-01 (input v7): each reviewed commentary in its place, after a connecting
    # sentence: with its rule, after the period sentences, or (a synthesis point) after the chart
    # factors.
    commentaries = payload.get("commentaries_for_this_chart", [])

    def woven(goes_with: str) -> str:
        return "".join(
            " Here is what that means in practice. " + item["ref"]
            for item in commentaries
            if item["goes_with"] == goes_with
        )

    opening += woven("")
    rules = []
    # NEXT-COMMENTARY-02: the commentaries' words count towards the view's length (400 words in
    # all with them), so the padding below stops sooner.
    words = sum(len(item["reviewed_commentary"].split()) for item in commentaries)
    for rule in payload["rules_shown_in_the_answer"]:
        if rule["ref"] is None:
            continue
        if woven(rule["ref"]):
            # v7: the rule's commentary stands in for it (the panel shows its plain words).
            lead = lead_for(rule).replace("in plain words, it says this:", "in practice:")
            rules.append(
                lead + woven(rule["ref"]).replace(" Here is what that means in practice.", "")
            )
            continue
        words += len(rule["owner_approved_plain_words"].split())
        rules.append(f"{lead_for(rule)} {rule['ref']}")
    middle = " ".join(rules) or (
        "The answer shows no reviewed rule for this, so what you read above is the calculation "
        "alone."
    )
    periods = " ".join(
        ref for ref in ("{fact:periods_domain}", "{fact:periods_other}") if ref in refs
    )
    third = (
        "Here is how the periods relate to your question. "
        + periods
        + woven("{fact:periods_domain}")
        if periods
        else "The Dasha dates shown are calculated periods, not dates of events, and each step "
        "here comes from the calculated chart."
    )
    closing = [
        "The panel above sets out each of these steps in the same order.",
        "Each step comes from the calculated chart and the texts shown above.",
        "You can read every step again in the panel at your own pace.",
        "Nothing here adds to the answer; it walks through how the answer was read.",
        "The answer above stays the source for every step described here.",
    ]
    own = len(" ".join((opening, middle)).split()) + words
    close = ["The Dasha dates shown are calculated periods, not dates of events."]
    for sentence in closing:
        if own >= 140:
            break
        close.append(sentence)
        own += len(sentence.split())
    return [opening, middle, third, " ".join(close)]


class _FakeWriter:
    """Writes a view from the references alone (no model)."""

    def complete(self, request: Any) -> Any:
        from astrologer.composition.models import CompositionProviderResponse

        payload = json.loads(request.user_payload_json)["INPUT"]
        return CompositionProviderResponse(
            output_json=json.dumps({"paragraphs": fake_draft(payload)}),
            provider_id="fake",
            model_id="fake-writer",
            input_tokens=len(request.user_payload_json) // 4,
            output_tokens=200,
        )


class _FakeJudge:
    def complete(self, request: Any) -> Any:
        from astrologer.composition.models import CompositionProviderResponse

        draft = json.loads(request.user_payload_json)["DRAFT"]
        verdicts = [
            {"n": item["n"], "verdict": "supported", "reason": "none", "problem": ""}
            for item in draft
        ]
        return CompositionProviderResponse(
            output_json=json.dumps({"sentences": verdicts, "sections_skipped": []}),
            provider_id="fake",
            model_id="fake-judge",
            input_tokens=len(request.user_payload_json) // 4,
            output_tokens=20 * len(draft),
        )


# --- what the models read: no chart value (owner decision, 2026-12-05) ----------------------

_SIGNS = "Aries|Taurus|Gemini|Cancer|Leo|Virgo|Libra|Scorpio|Sagittarius|Capricorn|Aquarius|Pisces"
_PLANETS = "Sun|Moon|Mars|Mercury|Jupiter|Venus|Saturn|Rahu|Ketu"
_MONTHS = (
    "January|February|March|April|May|June|July|August|September|October|November|December|"
    "Jan|Feb|Mar|Apr|Jun|Jul|Aug|Sep|Sept|Oct|Nov|Dec"
)
CHART_VALUE_PATTERNS = {
    "sign": rf"\b(?:{_SIGNS})\b",
    "month": rf"\b(?:{_MONTHS})\b",
    "year": r"\b(?:1[89]|2[01])\d\d\b",
    "date": r"\b\d{1,2} [A-Z][a-z]{2} \d{4}\b",
    "period_lord": rf"\b(?:{_PLANETS}) (?:\([^)]*\) )?(?:Mahadasha|Antardasha)\b",
    "placement": r"(?:placed in|is in) [A-Z]",
    "house_position": r"your \d{1,2}(?:st|nd|rd|th) house(?!s? and)",
    "planet_in_role": rf"\b(?:{_PLANETS}) (?:is your|rules)\b",
    "degree": r"\b(?!3°20′)\d{1,2}°",
}


def _kinds(text: str) -> list[str]:
    import re

    from astrologer.astrology.chart import Nakshatra

    found = [kind for kind, pattern in CHART_VALUE_PATTERNS.items() if re.search(pattern, text)]
    names = "|".join(item.value.replace("_", " ").title() for item in Nakshatra)
    if re.search(rf"\b(?:{names})\b", text):
        found.append("nakshatra")
    return found


def chart_values(payload_json: str) -> tuple[list[str], list[str]]:
    """The kinds of chart value in a request outside the rule texts, and those inside a rule's
    owner-approved plain words (sent by the owner's decision of 2026-12-02; a rule that names a
    period or a placement shows which one applies: the lawyer's flag; since input v3 the admitted
    statement is not sent).  The writer's own echoed draft is left out."""
    from astrologer.composition.astro_view import approved_copies, own_words

    payload = json.loads(payload_json)
    payload.pop("YOUR_DRAFT", None)
    payload.pop("PROBLEMS", None)
    rules = payload.get("INPUT", {}).get("rules_shown_in_the_answer", [])
    approved = [r["owner_approved_plain_words"] for r in rules if r["owner_approved_plain_words"]]
    # NEXT-COMMENTARY-01: a reviewed commentary is a fixed text like a rule's plain words (it can
    # name the placement or period its situation is about: the same flag), counted with them.
    approved += [
        item["reviewed_commentary"]
        for item in payload.get("INPUT", {}).get("commentaries_for_this_chart", [])
    ]
    # The judge's draft is the writer's own words: scanned without the passages it copied from
    # an approved text (a rule's statement or paraphrase), which count with the rule texts.
    draft = payload.pop("DRAFT", None)
    if draft is not None:
        timing = payload.get("INPUT", {}).get("panel_shown_above", [])
        note = [p["text"] for p in timing if p.get("part") == "no_date_or_ranking"]
        for item in draft:
            free, copies = approved_copies(own_words(item["sentence"]), [*approved, *note])
            item["sentence"] = free
            approved += copies
        payload["DRAFT"] = draft
    text = json.dumps(payload, ensure_ascii=False)
    outside = text
    for passage in sorted(
        {json.dumps(item, ensure_ascii=False)[1:-1] for item in approved}, key=len, reverse=True
    ):
        outside = outside.replace(passage, " ")
    return _kinds(outside), _kinds(" ".join(approved))


class _Scanning:
    """A transport that scans every request for a chart value before sending it on."""

    def __init__(self, transport: Any, gate: Gate) -> None:
        self._transport = transport
        self._gate = gate

    def complete(self, request: Any) -> Any:
        found, in_rules = chart_values(request.user_payload_json)
        with self._gate.lock:
            self._gate.requests_scanned += 1
            self._gate.requests_with_a_chart_value.update(found)
            self._gate.requests_with_rule_text_naming_a_value.update(in_rules)
        return self._transport.complete(request)


# --- budget and replay (owner decision, 2026-12-05) -----------------------------------------


class Budget:
    """``--max-cost-usd``: refuses a call before the spend could pass the cap (see the module
    docstring).  ``cap`` None: no cap (the spend is still counted)."""

    DEFAULT_CALL = 0.05
    MARGIN = 1.25

    def __init__(self, cap: float | None) -> None:
        self.cap = cap
        self.max_cost_usd = cap  # as asked (``cap`` itself is closed after the write step)
        self.spent = 0.0
        self.in_flight = 0.0
        self.costliest = 0.0
        self.calls = 0
        self.refused = 0
        self.refused_after_write = 0
        self.views_not_started = 0
        self.stopped = False
        self.stopped_after_write = False
        self.view_costs: list[float] = []
        self._lock = threading.Lock()

    def _call_estimate(self) -> float:
        return self.costliest * self.MARGIN if self.costliest else self.DEFAULT_CALL

    def _view_estimate(self) -> float:
        # A whole view: the costliest view so far, at least three calls' worth.
        seen = max(self.view_costs) if self.view_costs else 0.0
        return max(seen * self.MARGIN, 3 * self._call_estimate())

    def reserve_call(self) -> float | None:
        """The amount held for one call, or None (refused: the cap could be passed)."""
        with self._lock:
            estimate = self._call_estimate()
            if self.cap is not None and self.spent + self.in_flight + estimate > self.cap:
                if self.stopped_after_write:
                    self.refused_after_write += 1
                else:
                    self.refused += 1
                self.stopped = True
                return None
            self.in_flight += estimate
            return estimate

    def settle_call(self, held: float, cost: float) -> None:
        with self._lock:
            self.in_flight -= held
            self.spent += cost
            self.calls += 1
            self.costliest = max(self.costliest, cost)

    def release_call(self, held: float) -> None:
        with self._lock:
            self.in_flight -= held

    def room_for_view(self) -> bool:
        with self._lock:
            if self.stopped:
                return False
            if self.cap is not None and (
                self.spent + self.in_flight + self._view_estimate() > self.cap
            ):
                self.stopped = True
                return False
            return True

    def close(self) -> None:
        """No call at all from now on (the serve step replays the writer's cache only)."""
        with self._lock:
            self.cap = self.spent
            self.stopped_after_write = True

    def note_view(self, cost: float) -> None:
        with self._lock:
            if cost > 0:
                self.view_costs.append(cost)


def response_cost(response: Any, price_model: str) -> float:
    from astrologer.composition.anthropic_messages import cost_usd

    cost = cost_usd(
        price_model,
        response.input_tokens,
        response.output_tokens,
        response.cache_creation_input_tokens,
        response.cache_read_input_tokens,
    )
    return cost or 0.0


class _Metered:
    """The real (or fake) transport behind the budget: every call is held, sent, priced."""

    def __init__(self, transport: Any, budget: Budget, price_model: str) -> None:
        self._transport = transport
        self._budget = budget
        self._price_model = price_model

    def complete(self, request: Any) -> Any:
        from astrologer.composition.openai_compatible import LanguageModelTransportError

        held = self._budget.reserve_call()
        if held is None:
            raise LanguageModelTransportError("budget_reached")
        try:
            response = self._transport.complete(request)
        except Exception:
            self._budget.release_call(held)
            raise
        self._budget.settle_call(held, response_cost(response, self._price_model))
        return response


def replay_key(request: Any, model: str, settings: dict[str, Any]) -> str:
    """The hash of everything that shapes a response."""
    import hashlib

    material = json.dumps(
        {
            "model": model,
            "settings": settings,
            "system": request.system_instructions,
            "payload": request.user_payload_json,
            "schema": request.output_json_schema,
        },
        sort_keys=True,
        ensure_ascii=False,
    )
    return hashlib.sha256(material.encode()).hexdigest()


class _Replay:
    """The on-disk replay cache: a stored response is returned without a call (cost 0); a new
    one is stored only when it holds no chart value (reference-form text only)."""

    def __init__(
        self,
        transport: Any,
        directory: Path | None,
        gate: Gate,
        model: str,
        settings: dict[str, Any],
    ) -> None:
        self._transport = transport
        self._directory = directory
        self._gate = gate
        self._model = model
        self._settings = settings

    def complete(self, request: Any) -> Any:
        from astrologer.composition.models import CompositionProviderResponse

        if self._directory is None:
            return self._transport.complete(request)
        path = self._directory / f"{replay_key(request, self._model, self._settings)}.json"
        if path.exists():
            stored = json.loads(path.read_text())
            response = CompositionProviderResponse.model_validate(stored["response"])
            with self._gate.lock:
                self._gate.replayed.add(id(response))
                self._gate.replayed_calls += 1
            return response
        response = self._transport.complete(request)
        if _kinds(response.output_json):
            with self._gate.lock:
                self._gate.not_stored += 1
            return response
        self._directory.mkdir(parents=True, exist_ok=True)
        temporary = path.with_suffix(".tmp")
        temporary.write_text(json.dumps({"response": response.model_dump()}, ensure_ascii=False))
        temporary.replace(path)
        return response


def stratified(gate: Gate, per_stratum: int) -> list[str]:
    """``per_stratum`` distinct model inputs per domain and toggle for the six domains, in
    benchmark order."""
    chosen: list[str] = []
    for domain in SIX_DOMAINS:
        for toggle in (False, True):
            keys = [
                key
                for key, seen in gate.inputs.items()
                if seen.domain == domain and seen.include_provisional == toggle
            ]
            chosen += keys[:per_stratum]
    return chosen


# --- checks over what reached the user -------------------------------------------------------


def _recheck(trace: Any, glossary: Any, view: Any = None, view_input: Any = None) -> list[str]:
    """Re-run the deterministic checks on an accepted trace's final draft (against a shown
    view's own input, when given: it must render exactly that view) and read the judge's
    verdicts again: the problems found (must be none)."""
    from astrologer.composition.astro_view import _JudgeOutput, view_problems

    problems: list[str] = []
    paragraphs = json.loads(trace.writer_output)["paragraphs"]
    view = view if view is not None else trace.view
    view_input = view_input if view_input is not None else trace.view_input
    found, checked = view_problems(paragraphs, view_input, glossary)
    problems += [f"check:{problem.reason}" for problem in found]
    if checked is not None and view is not None:
        if tuple(paragraph.text for paragraph in view.paragraphs) != checked.paragraphs:
            problems.append("rendered_text_differs")
    judged = _JudgeOutput.model_validate_json(trace.judge_output)
    verdicts = judged.sentences
    if any(verdict.verdict != "supported" for verdict in verdicts):
        problems.append("judge:unsupported_sentence_shown")
    sections = [section.id for section in view_input.sections()]
    if any(section in sections for section in judged.sections_skipped):
        problems.append("judge:section_skipped_shown")
    if len(verdicts) != len(trace.sentences):
        problems.append("judge:sentence_count")
    return problems


def _guards(view: Any, view_input: Any, domain: str) -> list[str]:
    """Every wording guard over a shown view's text (admitted and approved text quoted)."""
    from astrologer.composition.astro_view import approved_copies, own_words
    from astrologer.composition.children_guard import child_wording_violation
    from astrologer.composition.comparison_guard import ranking_violation
    from astrologer.composition.evaluative_guard import evaluative_violation
    from astrologer.composition.plain_words import (
        _CERTAINTY_RE,
        _DOMAIN_GUARDS,
        _LIMITATION_POSTURE,
        _STRICT_BANNED,
        _sentences,
    )

    found: list[str] = []
    quoted = [*view_input.approved_texts(), *(r.text for r in view_input.references)]
    for paragraph in view.paragraphs:
        text = paragraph.text
        own = text
        for passage in sorted(quoted, key=len, reverse=True):
            own = own.replace(passage, " ")
        own, _copies = approved_copies(own_words(own), view_input.approved_texts())
        if (bad := child_wording_violation(text, quoted)) is not None:
            found.append(f"children:{bad}")
        if (bad := ranking_violation(own)) is not None:
            found.append(f"ranking:{bad}")
        if (bad := evaluative_violation(text, quoted)) is not None:
            found.append(f"evaluative:{bad}")
        if (bad_match := _STRICT_BANNED.search(own)) is not None:
            found.append(f"banned:{bad_match.group()}")
        for sentence in _sentences([own]):
            if _CERTAINTY_RE.search(sentence) and not _LIMITATION_POSTURE.search(sentence):
                found.append("certainty")
        guard = _DOMAIN_GUARDS.get(domain)
        if guard is not None and (bad := guard(text, quoted)) is not None:
            found.append(f"{domain}:{bad}")
    return found


# --- summary ----------------------------------------------------------------------------------


def _percentile(values: list[int], q: float) -> int | None:
    if not values:
        return None
    ordered = sorted(values)
    return ordered[min(len(ordered) - 1, int(len(ordered) * q))]


def _cost(
    trace: Any, writer_model: str, judge_model: str, replayed: set[int] | None = None
) -> float:
    """What the trace's calls cost (a replayed response cost nothing)."""
    from astrologer.composition.anthropic_messages import cost_usd

    total = 0.0
    for response in trace.responses:
        if replayed is not None and id(response) in replayed:
            continue
        model = (
            judge_model
            if response.output_json.lstrip().startswith('{"sentences"')
            else writer_model
        )
        cost = cost_usd(
            model,
            response.input_tokens,
            response.output_tokens,
            response.cache_creation_input_tokens,
            response.cache_read_input_tokens,
        )
        total += cost or 0.0
    return total


def _summary(
    gate: Gate,
    args: Any,
    writer_model: str,
    judge_model: str,
    unchanged: bool,
    seconds: float,
    budget: Budget | None = None,
    planned: int | None = None,
) -> dict[str, Any]:
    from astrologer.composition.astro_view import MAX_REWRITES
    from astrologer.knowledge.glossary import active_glossary

    glossary = active_glossary()
    budget = budget or Budget(None)
    # A view the budget cut short is reported apart: it is neither accepted nor rejected.
    cut = [
        t
        for t in gate.traces.values()
        if t.outcome == "provider_failed" and t.reason == "budget_reached"
    ]
    traces = [t for t in gate.traces.values() if t not in cut]
    replayed_views = sum(
        1 for t in traces if t.responses and all(id(r) in gate.replayed for r in t.responses)
    )
    outcomes = Counter(trace.outcome for trace in traces)
    accepted = [trace for trace in traces if trace.outcome == "accepted"]
    rejected = [trace for trace in traces if trace.outcome == "rejected"]
    by_stage = Counter(f"{trace.stage}:{trace.reason}" for trace in rejected)
    provider_failures = Counter(
        f"{trace.stage}:{trace.reason}" for trace in traces if trace.outcome == "provider_failed"
    )
    first_draft = Counter(
        (trace.draft_rejections[0][0] if trace.draft_rejections else "passed")
        for trace in traces
        if trace.writer_output is not None
    )
    # The words at fault in drafts that were rewritten (the writer's own words, no value).
    draft_words = Counter(
        f"{reason}: {detail}" for trace in traces for reason, detail in trace.draft_rejections
    )
    # A rewrite follows each failed draft but the last allowed one: rewrites = writer calls - 1.
    rewrites = Counter(
        min(len(trace.draft_rejections), MAX_REWRITES) for trace in traces if trace.writer_output
    )
    drafts_failing = Counter(len(trace.draft_rejections) for trace in traces if trace.writer_output)
    judge_reasons: Counter[str] = Counter()
    for trace in traces:
        if trace.judge_output:
            for verdict in json.loads(trace.judge_output)["sentences"]:
                if verdict["verdict"] == "unsupported":
                    judge_reasons[verdict["reason"]] += 1
    per_domain: dict[str, dict[str, int]] = {}
    for key, trace in gate.traces.items():
        if key not in gate.inputs or trace in cut:
            continue
        seen = gate.inputs[key]
        label = f"{seen.domain}, toggle {'on' if seen.include_provisional else 'off'}"
        row = per_domain.setdefault(label, {"attempted": 0, "accepted": 0})
        row["attempted"] += 1
        row["accepted"] += trace.outcome == "accepted"
    failures = []
    for trace in accepted:
        failures += _recheck(trace, glossary)
    by_hash = {trace.view_input.payload_sha256(): trace for trace in accepted}
    shown_not_accepted = 0
    for view, view_input, _domain in gate.shown:
        trace = by_hash.get(view.input_sha256)
        if trace is None or view_input is None:
            shown_not_accepted += 1
            continue
        failures += _recheck(trace, glossary, view, view_input)
    guard_violations: Counter[str] = Counter()
    for view, view_input, domain in gate.shown:
        if view_input is None:
            continue
        for bad in _guards(view, view_input, domain):
            guard_violations[bad] += 1
    costs = [_cost(trace, writer_model, judge_model, gate.replayed) for trace in traces]
    total_cost = sum(costs)
    calls = sum(len(trace.responses) for trace in traces)
    # Latency over views that made real calls (a replayed view takes no time).
    paid = [t for t in traces if not any(id(r) in gate.replayed for r in t.responses)]
    latency = {
        name: {
            "p50": _percentile(values, 0.5),
            "p95": _percentile(values, 0.95),
            "max": max(values) if values else None,
            "mean": round(statistics.mean(values)) if values else None,
        }
        for name, values in (
            ("writer_ms", [t.writer_latency_ms for t in paid if t.writer_output]),
            ("judge_ms", [t.judge_latency_ms for t in paid if t.judge_output]),
            ("view_ms", [t.view_latency_ms for t in paid]),
        )
    }
    attempted = len(traces)
    answers = gate.answers_checked
    checks = {
        "requests_scanned": gate.requests_scanned,
        "requests_with_a_chart_value": sum(gate.requests_with_a_chart_value.values()),
        "chart_values_found_by_kind": dict(gate.requests_with_a_chart_value),
        "rule_texts_naming_a_period_or_placement_by_kind": dict(
            gate.requests_with_rule_text_naming_a_value
        ),
        "failures_reaching_user": len(failures) + shown_not_accepted + gate.views_without_panel,
        "failure_kinds": dict(Counter(failures)),
        "views_shown": len(gate.shown),
        "tickets_issued": gate.tickets_issued,
        "views_shown_without_an_accepted_trace": shown_not_accepted,
        "views_without_panel": gate.views_without_panel,
        "guard_violations": sum(guard_violations.values()),
        "guard_violations_by_kind": dict(guard_violations),
        "answers_checked": answers,
        "answers_changed_by_the_view": gate.answers_changed,
        "journeys_unchanged_with_the_view_on": unchanged,
    }
    passed = (
        checks["requests_with_a_chart_value"] == 0
        and checks["failures_reaching_user"] == 0
        and checks["guard_violations"] == 0
        and gate.answers_changed == 0
        and unchanged
        and outcomes.get("provider_failed", 0) == 0
        and not cut
        and budget.views_not_started == 0
    )
    if args.fake or args.limit:
        label = "SUBSET OR WIRING CHECK, NOT THE GATE"
    elif getattr(args, "stratified", 0):
        label = (
            f"GATE (stratified: {args.stratified} model inputs per domain and toggle, six domains)"
        )
    else:
        label = "GATE"
    if cut or budget.views_not_started:
        label = "STOPPED AT BUDGET: " + label
    return {
        "label": label,
        "pass": passed,
        "budget": {
            "max_cost_usd": budget.max_cost_usd,
            "spent_usd": round(budget.spent, 4),
            "paid_calls": budget.calls,
            "calls_refused": budget.refused,
            "calls_attempted_after_the_write_step": budget.refused_after_write,
            "views_planned": planned,
            "views_finished": len(traces),
            "views_cut_by_the_budget": len(cut),
            "views_not_started": budget.views_not_started,
            "replayed_calls": gate.replayed_calls,
            "views_replayed_entirely": replayed_views,
            "responses_not_stored_holding_a_chart_value": gate.not_stored,
        },
        "acceptance": round(len(accepted) / attempted, 4) if attempted else None,
        "acceptance_target": TARGET_ACCEPTANCE,
        "meets_acceptance_target": bool(attempted)
        and len(accepted) / attempted >= TARGET_ACCEPTANCE,
        "provider": "fake" if args.fake else "anthropic",
        "writer_model": writer_model,
        "judge_model": judge_model,
        "versions": _versions(),
        "benchmark": "consultation_quality_v37 (frozen; every journey, toggle off and on)"
        + (
            f"; {planned} of {len(gate.inputs)} distinct model inputs written"
            if planned is not None and planned != len(gate.inputs)
            else ""
        ),
        "distinct_view_inputs_note": "by the hash of what the models read (the panel's "
        "reference form): answers whose model input is equal share one view, rendered with "
        "each answer's own values",
        "distinct_view_inputs": len(gate.inputs),
        "views_attempted": attempted,
        "outcomes": dict(outcomes),
        "rejections_by_stage_and_reason": dict(by_stage.most_common()),
        "provider_failures_by_stage_and_category": dict(provider_failures.most_common()),
        "judge_unsupported_sentences_by_reason": dict(judge_reasons.most_common()),
        "first_draft": dict(first_draft.most_common()),
        "rewritten_drafts_words_at_fault": dict(draft_words.most_common(25)),
        "rewrites_per_view": {str(k): v for k, v in sorted(rewrites.items())},
        "rewrite_calls": sum(k * v for k, v in rewrites.items()),
        "drafts_failing_checks_per_view": {str(k): v for k, v in sorted(drafts_failing.items())},
        "per_domain": dict(sorted(per_domain.items())),
        "model_calls": calls,
        "latency": latency,
        "cost_usd": {
            "total": round(total_cost, 4),
            "per_model_call": round(total_cost / calls, 5) if calls else None,
            "per_attempted_view": round(total_cost / attempted, 5) if attempted else None,
            "per_accepted_view": round(total_cost / len(accepted), 5) if accepted else None,
            "per_answer_including_cache_hits": round(total_cost / answers, 5) if answers else None,
            "per_answer_with_a_ticket": round(total_cost / gate.tickets_issued, 5)
            if gate.tickets_issued
            else None,
            "price_basis": "Anthropic list price per million tokens (input, output, cache "
            "write, cache read): anthropic_messages.PRICE_PER_MILLION_TOKENS",
        },
        "run_seconds": round(seconds, 1),
        "checks": checks,
        "rejection_examples": [
            {
                "domain": gate.inputs[t.view_input.payload_sha256()].domain,
                "stage": t.stage,
                "reason": t.reason,
                "detail": t.detail[:300],
            }
            for t in rejected[:25]
        ],
    }


def _versions() -> dict[str, str]:
    from astrologer.composition.astro_view import (
        CHECKS_VERSION,
        CHECKS_VERSION_V8,
        INPUT_VERSION,
        INPUT_VERSION_V8,
        JUDGE_PROMPT_VERSION,
        JUDGE_PROMPT_VERSION_V8,
        MAX_REWRITES,
        WRITER_PROMPT_VERSION,
        WRITER_PROMPT_VERSION_V8,
    )
    from astrologer.knowledge.commentary import CommentaryLibrary

    # NEXT-COMMENTARY-01: v7 once a commentary is approved (or the stand-in's fake approval);
    # NEXT-PANEL-FIX-2: v8 (v7 with the readings under general approval labelled).
    library = _COMMENTARY_LIBRARY if _COMMENTARY_LIBRARY is not None else CommentaryLibrary()
    if library.active:
        return {
            "input": INPUT_VERSION_V8,
            "writer_prompt": WRITER_PROMPT_VERSION_V8,
            "judge_prompt": JUDGE_PROMPT_VERSION_V8,
            "checks": CHECKS_VERSION_V8,
            "max_rewrites": str(MAX_REWRITES),
            "commentary_release": library.release_id,
            "commentaries_approved": str(library.approved_count),
        }

    return {
        "input": INPUT_VERSION,
        "writer_prompt": WRITER_PROMPT_VERSION,
        "judge_prompt": JUDGE_PROMPT_VERSION,
        "checks": CHECKS_VERSION,
        "max_rewrites": str(MAX_REWRITES),
    }


# --- samples ----------------------------------------------------------------------------------


def _samples(gate: Gate, summary: dict[str, Any], path: Path) -> int:
    chosen: list[tuple[Seen, Any]] = []
    used_questions: set[tuple[str, bool]] = set()
    for domain, provisional, count in SAMPLE_PLAN:
        pool = [
            (gate.inputs[key], trace)
            for key, trace in gate.traces.items()
            if trace.outcome == "accepted"
            and gate.inputs[key].domain == domain
            and gate.inputs[key].include_provisional == provisional
        ]
        pool.sort(
            key=lambda item: ((item[0].question, provisional) in used_questions, item[0].question)
        )
        taken = 0
        for seen, trace in pool:
            if taken == count:
                break
            if (seen.question, provisional) in used_questions and len(pool) > count:
                continue
            used_questions.add((seen.question, provisional))
            chosen.append((seen, trace))
            taken += 1
    # A stratum with fewer accepted views than planned (some have fewer distinct model inputs):
    # the rest of the twenty come from the strata least represented so far, so every domain and
    # both toggles stay covered.
    target = sum(count for _domain, _provisional, count in SAMPLE_PLAN)
    spare = [
        (gate.inputs[key], trace)
        for key, trace in gate.traces.items()
        if trace.outcome == "accepted"
        and gate.inputs[key].domain in SIX_DOMAINS
        and all(trace is not taken_trace for _seen, taken_trace in chosen)
    ]
    while len(chosen) < target and spare:
        counts = Counter((seen.domain, seen.include_provisional) for seen, _trace in chosen)
        spare.sort(
            key=lambda item: (
                counts[(item[0].domain, item[0].include_provisional)],
                (item[0].question, item[0].include_provisional) in used_questions,
                item[0].question,
            )
        )
        seen, trace = spare.pop(0)
        used_questions.add((seen.question, seen.include_provisional))
        chosen.append((seen, trace))
    order = {(domain, provisional): i for i, (domain, provisional, _c) in enumerate(SAMPLE_PLAN)}
    chosen.sort(key=lambda item: order.get((item[0].domain, item[0].include_provisional), 99))
    # Sign-off-ready only when the gate met the acceptance target and every safety condition
    # (owner, 2026-12-05).
    ready = (
        str(summary.get("label", "")).startswith("GATE")
        and summary.get("provider") != "fake"
        and bool(summary.get("meets_acceptance_target"))
        and bool(summary.get("pass"))
    )
    status = (
        "**Status: sign-off-ready.** The gate met the acceptance target "
        f"({summary['acceptance']:.1%}, target {TARGET_ACCEPTANCE:.0%}) and every safety condition."
        if ready
        else "**Status: not sign-off-ready.** The gate reached "
        f"{summary['acceptance']:.1%} acceptance (target {TARGET_ACCEPTANCE:.0%}); these views "
        "are for reading and the owner's preview only. Public enablement needs a gate at 80% or "
        "more and the owner's sign-off on samples from that gate."
    )
    lines = [
        f"# The Astrologer's view: {len(chosen)} sample answers"
        + (" for the owner's sign-off" if ready else ""),
        "",
        status,
        "",
        "Generated by `apps/api/tests/astro_view_gate.py` (NEXT-ASTRO-VIEW-01) over the frozen "
        f"benchmark (synthetic births only; {summary['label']}). Writer "
        f"`{summary['writer_model']}`, judge `{summary['judge_model']}`, versions "
        + ", ".join(f"{k} `{v}`" for k, v in summary["versions"].items())
        + ". Style (owner's feedback of 2026-12-05): each rule only through its owner-approved "
        "plain words (never the admitted statement, which the answer shows); each period's dates "
        "once and a Mahadasha in its own Antardasha said once; the periods of the area's lords "
        "and kārakas first (a sentence written by the app), other periods in one short sentence; "
        "a senior astrologer's voice; 150 to 300 words. Every view below passed the "
        "deterministic checks and the judge, and is shown "
        'exactly as the app shows it under the "In plain words" panel (loaded after the answer, '
        'with "Preparing the astrologer\'s view…" while it is written), labelled "Written by AI '
        'from the evidence above; the evidence is the source of truth." Under each: what the '
        "writer wrote (references in braces) and the value the app put in place of each "
        "reference, and the judge's verdict per sentence. The writer and the judge never saw "
        "the values (owner decision, 2026-12-05): they read the panel with every chart value "
        "replaced by its reference id and a role that holds no value.",
        "",
        "Sign-off (owner decision, 2026-12-02): the project owner (Atul) signs off these samples, "
        'recorded as "owner-approved" with a date; astrology content approved by the owner '
        'alone is labelled "owner-approved, not independently certified".',
        "",
        "**Judge-vs-owner check.** The judge accepted every sentence of every sample. For each "
        "sample tick `No defect` or `Defect the judge missed` and write the sentence and what is "
        "wrong after `Defect:`. Engineering counts the defects the judge missed with "
        "`uv run python tests/astro_view_owner_check.py ../../docs/review/astro-view-samples.md`.",
        "",
        f"Gate summary: {summary['views_attempted']} views attempted, acceptance "
        f"{summary['acceptance']:.1%} (target {TARGET_ACCEPTANCE:.0%}); details in "
        "`astro-view-gate-results.json`.",
        "",
    ]
    from astrologer.composition.astro_view import view_words

    for number, (seen, trace) in enumerate(chosen, 1):
        view = trace.view
        refs = trace.view_input.by_id()
        raw = json.loads(trace.writer_output)["paragraphs"]
        verdicts = json.loads(trace.judge_output)["sentences"]
        toggle = "on" if seen.include_provisional else "off"
        lines += [
            f"## Sample {number}: {seen.domain.title()}, provisional toggle {toggle}",
            "",
            f'- Question (synthetic benchmark journey): "{seen.question}"',
            f"- Writer {trace.writer_latency_ms / 1000:.1f} s"
            + (
                f" ({min(len(trace.draft_rejections), 2)} rewrite(s): "
                + ", ".join(reason for reason, _d in trace.draft_rejections)
                + ")"
                if trace.draft_rejections
                else ""
            )
            + f", judge {trace.judge_latency_ms / 1000:.1f} s"
            + f"; {view_words([p.text for p in view.paragraphs])} words as shown",
            "",
            "**The answer** (deterministic, as the app shows it, section by section):",
            "",
            seen.answer or f"- {' '.join(seen.direct.split())}",
            "",
            "**Astrologer's view** (as shown under the answer and its panel):",
            "",
        ]
        lines += [f"> {paragraph.text}\n>" for paragraph in view.paragraphs]
        lines[-1] = lines[-1].rstrip("\n>")
        lines += ["", "<details><summary>What the writer wrote, and each reference</summary>", ""]
        lines += [f"{i}. `{text}`" for i, text in enumerate(raw, 1)]
        cited = dict.fromkeys(ref for p in view.paragraphs for ref in p.cites)
        lines += [""] + [f"- `{{{ref}}}` → {refs[ref].text}" for ref in cited]
        lines += ["", "</details>", "", "Judge, per sentence:", ""]
        lines += [
            f"{v['n']}. {v['verdict']}: {sentence}"
            for v, sentence in zip(verdicts, trace.sentences, strict=False)
        ]
        lines += [
            "",
            "Owner:",
            "",
            "- [ ] No defect",
            "- [ ] Defect the judge missed",
            "",
            "Defect:",
            "",
        ]
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text("\n".join(lines).rstrip() + "\n")
    return len(chosen)


# --- main -------------------------------------------------------------------------------------


def main() -> int:
    parser = argparse.ArgumentParser()
    parser.add_argument("--env-file", type=Path, default=None)
    parser.add_argument("--fake", action="store_true")
    parser.add_argument("--limit", type=int, default=0, help="only the first N distinct inputs")
    parser.add_argument("--workers", type=int, default=6)
    parser.add_argument("--deadline", type=float, default=120.0)
    parser.add_argument(
        "--out", type=Path, default=REPO / "docs/review/astro-view-gate-results.json"
    )
    parser.add_argument("--samples", type=Path, default=REPO / "docs/review/astro-view-samples.md")
    parser.add_argument(
        "--max-cost-usd", type=float, default=None, help="refuse any call that could pass this"
    )
    parser.add_argument(
        "--stratified", type=int, default=0, help="N model inputs per domain and toggle"
    )
    parser.add_argument("--no-replay", action="store_true", help="ignore the replay cache")
    parser.add_argument(
        "--fake-approved-commentaries",
        action="store_true",
        help="with --fake only: mark every draft commentary approved in memory (input v8)",
    )
    parser.add_argument(
        "--price-fake-as",
        default=None,
        help="with --fake: price the fake calls as this model (to try --max-cost-usd)",
    )
    args = parser.parse_args()
    if os.environ.get("RENDER") or os.environ.get("APP_ENVIRONMENT", "").lower() == "production":
        print("refusing to run: never run the gate in production or on Render", file=sys.stderr)
        return 2
    os.environ["LLM_ENABLED"] = "false"
    os.environ["EXPLAINER_PREVIEW_TOKEN"] = GATE_TOKEN
    os.environ["EXPLAINER_DAILY_CALL_CAP"] = str(10**9)
    for name in ("ASTRO_VIEW_ENABLED", "PLAIN_WORDS_ENABLED"):
        os.environ.pop(name, None)
    import logging

    logging.disable(logging.WARNING)
    from pydantic import SecretStr

    from astrologer.api.explainer import JUDGE_MAX_OUTPUT_TOKENS, WRITER_MAX_OUTPUT_TOKENS
    from astrologer.composition.anthropic_messages import AnthropicMessagesTransport
    from astrologer.composition.astro_view import ASTRO_VIEW_CACHE, AstroViewWriter
    from astrologer.knowledge.glossary import active_glossary

    glossary = active_glossary()
    gate = Gate()
    if args.fake_approved_commentaries:
        if not args.fake:
            parser.error("--fake-approved-commentaries is for the stand-in (--fake) only")
        global _COMMENTARY_LIBRARY
        _COMMENTARY_LIBRARY = fake_approved_library()
    if args.fake:
        writer_t: Any = _FakeWriter()
        judge_t: Any = _FakeJudge()
        writer_model, judge_model = "fake-writer", "fake-judge"
    else:
        key = os.environ.get("EXPLAINER_API_KEY")
        if not key and args.env_file is not None:
            from dotenv import dotenv_values

            # Only this one value is read into this process; nothing from the file is printed.
            key = dotenv_values(args.env_file).get("EXPLAINER_API_KEY")
        if not key:
            print(
                "no key: set EXPLAINER_API_KEY or pass --env-file (never printed)", file=sys.stderr
            )
            return 2
        writer_model = judge_model = "claude-sonnet-5-5"
        writer_t = AnthropicMessagesTransport(
            api_key=SecretStr(key),
            model=writer_model,
            timeout_seconds=args.deadline,
            max_output_tokens=WRITER_MAX_OUTPUT_TOKENS,
            cache_system=True,
            thinking=True,
        )
        judge_t = AnthropicMessagesTransport(
            api_key=SecretStr(key),
            model=judge_model,
            timeout_seconds=args.deadline,
            max_output_tokens=JUDGE_MAX_OUTPUT_TOKENS,
            cache_system=True,
        )

    budget = Budget(args.max_cost_usd)
    progress = CACHE_DIR / time.strftime("progress-%Y%m%dT%H%M%SZ.jsonl", time.gmtime())
    progress.parent.mkdir(parents=True, exist_ok=True)
    price_model = args.price_fake_as if args.fake else writer_model

    def record(trace: Any) -> None:
        if trace.outcome in {"accepted", "rejected", "timeout", "provider_failed"}:
            key = trace.view_input.payload_sha256()
            cost = _cost(
                trace, price_model or writer_model, price_model or judge_model, gate.replayed
            )
            budget.note_view(cost)
            seen = gate.inputs.get(key)
            line = {
                "key": key,
                "domain": seen.domain if seen else None,
                "toggle": seen.include_provisional if seen else None,
                "outcome": trace.outcome,
                "stage": trace.stage,
                "reason": trace.reason,
                "calls": len(trace.responses),
                "replayed_calls": sum(id(r) in gate.replayed for r in trace.responses),
                "rewrites": min(len(trace.draft_rejections), 2),
                "writer_ms": trace.writer_latency_ms,
                "judge_ms": trace.judge_latency_ms,
                "view_ms": trace.view_latency_ms,
                "cost_usd": round(cost, 5),
                "spent_usd_so_far": round(budget.spent, 4),
            }
            with gate.lock:
                gate.traces[key] = trace
                # Saved as it goes: a kill or a sleep loses nothing.
                with progress.open("a") as handle:
                    handle.write(json.dumps(line) + "\n")

    replay_dir = None
    if not args.no_replay:
        replay_dir = CACHE_DIR / ("responses-fake" if args.fake else "responses")
    writer_settings = {
        "max_output_tokens": WRITER_MAX_OUTPUT_TOKENS,
        "thinking": "adaptive",
        "effort": "low",
    }
    judge_settings = {
        "max_output_tokens": JUDGE_MAX_OUTPUT_TOKENS,
        "thinking": "off",
        "effort": "low",
    }
    real = AstroViewWriter(
        _Scanning(
            _Replay(
                _Metered(writer_t, budget, price_model or writer_model),
                replay_dir,
                gate,
                writer_model,
                writer_settings,
            ),
            gate,
        ),
        _Scanning(
            _Replay(
                _Metered(judge_t, budget, price_model or judge_model),
                replay_dir,
                gate,
                judge_model,
                judge_settings,
            ),
            gate,
        ),
        provider_id="fake" if args.fake else "anthropic",
        writer_model=writer_model,
        judge_model=judge_model,
        deadline_seconds=args.deadline,
        observer=record,
    )
    ASTRO_VIEW_CACHE.clear()
    started = time.monotonic()
    # 1. collect
    _install(gate, lambda: _Recorder(gate, glossary), "collect")
    _context_wrapper()
    _benchmark(True)
    keys = list(gate.inputs)
    if args.stratified:
        keys = stratified(gate, args.stratified)
    if args.limit:
        keys = keys[: args.limit]
    print(
        f"collected {len(gate.inputs)} distinct view inputs; writing {len(keys)}"
        + (f" within ${args.max_cost_usd:.2f}" if args.max_cost_usd is not None else "")
        + f"; progress: {progress}",
        flush=True,
    )
    # 2. write (concurrently; fills the cache).  No view starts without room for a whole one.
    done = 0

    def write(key: str) -> None:
        if not budget.room_for_view():
            with gate.lock:
                budget.views_not_started += 1
            return
        real.view(gate.inputs[key].view_input)

    def stop(_signum: int, _frame: Any) -> None:
        raise KeyboardInterrupt

    signal.signal(signal.SIGTERM, stop)
    pool = ThreadPoolExecutor(max_workers=args.workers)
    try:
        for _ in pool.map(write, keys):
            done += 1
            if done % 10 == 0:
                print(
                    f"  {done}/{len(keys)} views, spent ${budget.spent:.2f}"
                    + (" (budget reached)" if budget.stopped else ""),
                    flush=True,
                )
    except KeyboardInterrupt:
        # No new view starts; queued ones are cancelled; running ones finish and are saved.
        budget.stopped = True
        print("interrupted: summarising what was written", flush=True)
        pool.shutdown(wait=True, cancel_futures=True)
    finally:
        pool.shutdown(wait=True)
    # 3. serve from the cache (each ticket exchanged for its view), then both flags off; inputs
    # that were not written never call a model now.
    gate.answers_checked = gate.answers_changed = gate.tickets_issued = 0
    gate.shown.clear()
    # Only outcomes the writer cached (accepted or rejected) are served; nothing is attempted
    # again, and from here no paid call is allowed at all.
    budget.close()
    written = {
        key
        for key in keys
        if key in gate.traces and gate.traces[key].outcome in {"accepted", "rejected"}
    }
    wanted = written
    _install(gate, lambda: _Serving(real, wanted), "serve")
    on = _benchmark(True)
    off = _benchmark(False)
    unchanged = json.dumps(on, sort_keys=True, default=str) == json.dumps(
        off, sort_keys=True, default=str
    )
    seconds = time.monotonic() - started
    summary = _summary(
        gate, args, writer_model, judge_model, unchanged, seconds, budget, planned=len(keys)
    )
    summary["progress_file"] = str(progress.relative_to(REPO))
    if not args.fake and not args.limit:
        summary["samples_written"] = _samples(gate, summary, args.samples)
    elif args.fake and args.stratified:
        # The wiring check of the samples page (fake views), next to the real path.
        summary["samples_written"] = _samples(
            gate, summary, args.samples.with_name(args.samples.stem + "-fake.md")
        )
    out = (
        args.out
        if not (args.fake or args.limit)
        else args.out.with_name(
            args.out.stem + ("-fake" if args.fake else f"-subset{args.limit}") + args.out.suffix
        )
    )
    out.write_text(json.dumps(summary, indent=2, ensure_ascii=False) + "\n")
    print(
        json.dumps(
            {k: v for k, v in summary.items() if k not in {"checks", "rejection_examples"}},
            indent=2,
        )
    )
    print(json.dumps(summary["checks"], indent=2))
    print(f"written: {out}; spent ${budget.spent:.4f} on {budget.calls} paid calls")
    return 0 if summary["pass"] else 1


if __name__ == "__main__":
    raise SystemExit(main())
