"""NEXT-EXPLAIN-01/02/03: the real-model gate for the "In plain words" explainer (open item 7).

Runs the full frozen consultation benchmark (``consultation_quality_benchmark.run``, v32 since
NEXT-EXPLAIN-02) twice in this process, outside production: once with the explainer on (a real
model behind a transport, every explainer call observed), once with it off. Then:

* ``validator_failures_reaching_user``: every explanation the API returned is re-validated
  against its packet; must be 0;
* ``paragraphs_cited``: every shown paragraph cites at least one packet id, all of which exist;
  must be 100%;
* ``guard_violations``: every shown paragraph re-checked with every wording guard (children,
  ranking, evaluative, certainty, each domain guard); must be 0;
* ``faithfulness`` (NEXT-EXPLAIN-02 "facts by reference"): each shown paragraph is rendered
  again from the model's raw text and must equal what the user saw; every rendered reference
  must be the referenced packet item's text; the model's own words must hold no literal fact
  (number, month, planet, sign, nakshatra, house) and no technical term or meaning word its
  references do not carry.  It shares the validator's code, so it is a re-check, not an
  independent semantic judgement: that is the owner's and the reviewer's reading of the
  samples;
* ``deterministic_unchanged``: the benchmark results with the explainer on equal those with it
  off (the explanation never changes an answer).

It also records each call's outcome, rejection reason, latency and tokens, the tokens the
provider billed for every completed call (from the API's usage, also for a call that finished
after the deadline) priced at list price, and writes the summary JSON and
``docs/review/explain-samples.md`` (20 varied answers, six domains, toggle off and on; each
with the model's raw text and every reference resolved).  Since NEXT-EXPLAIN-03 the model
reads references and roles (packet v3), never the text a reference renders, except the
admitted rule statements the answer shows and the glossary entries it uses.
Never run it on Render; it refuses to.  Synthetic births only (the benchmark's).

    # the gate of record: Claude Haiku 5.5, production deadline 12 s; the key is read from
    # EXPLAINER_API_KEY, or with --env-file only that key from a git-ignored .env file
    # (python-dotenv, inside this process); it is never printed
    uv run python tests/explain_gate.py --provider anthropic --model claude-haiku-5-5 \
        --deadline 12 --env-file ../../.env
    # the local pilot ("pilot, not the gate")
    uv run python tests/explain_gate.py --pilot --model <ollama-model> [--base-url http://localhost:11434/v1]
    uv run python tests/explain_gate.py --fake            # wiring check, no model
"""

from __future__ import annotations

import argparse
import json
import os
import statistics
import sys
import threading
import time
from collections import Counter
from dataclasses import dataclass, field
from pathlib import Path
from typing import Any

HERE = Path(__file__).resolve().parent
REPO = HERE.parents[2]
sys.path.insert(0, str(HERE))

SAMPLE_PLAN: tuple[tuple[str, bool, int], ...] = (
    # (domain, include_provisional, how many)
    ("career", False, 3),
    ("career", True, 1),
    ("marriage", False, 2),
    ("marriage", True, 2),
    ("wealth", False, 2),
    ("wealth", True, 1),
    ("property", False, 2),
    ("property", True, 1),
    ("children", False, 2),
    ("children", True, 1),
    ("education", False, 2),
    ("education", True, 1),
)


@dataclass
class Call:
    question: str
    domain: str
    include_provisional: bool
    outcome: str
    reason: str | None
    latency_ms: int
    input_tokens: int | None
    output_tokens: int | None
    packet: Any
    explanation: Any
    direct: str = ""
    paragraph: int | None = None
    raw_output: str | None = None
    cost_usd: float | None = None


@dataclass
class Recorder:
    calls: list[Call] = field(default_factory=list)
    local: threading.local = field(default_factory=threading.local)
    answers_checked: int = 0
    answers_changed: int = 0
    # (input_tokens, output_tokens) of every completed provider call, as the API reported them
    # (also a call that finished after the explainer's deadline: the provider bills it).
    billed: list[tuple[int, int]] = field(default_factory=list)
    lock: threading.Lock = field(default_factory=threading.Lock)


class _Billed:
    """Wraps the transport to record the provider's own token usage for every completed call."""

    def __init__(self, transport: Any, recorder: Recorder) -> None:
        self._inner = transport
        self._recorder = recorder
        self._model = getattr(transport, "_model", "")

    def complete(self, request: Any) -> Any:
        response = self._inner.complete(request)
        if response.input_tokens is not None and response.output_tokens is not None:
            with self._recorder.lock:
                self._recorder.billed.append((response.input_tokens, response.output_tokens))
        return response


def _install(recorder: Recorder, transport: Any, deadline: float) -> None:
    """Route the API's explainer through ``transport`` and observe every call."""
    import astrologer.api.analyze as analyze_api
    from astrologer.application import answer as answer_module
    from astrologer.composition.anthropic_messages import cost_usd
    from astrologer.composition.plain_words import PlainWordsExplainer, PlainWordsTrace

    def observe(trace: PlainWordsTrace) -> None:
        context = getattr(recorder.local, "context", ("", "", False, ""))
        model = getattr(transport, "_model", "")
        recorder.calls.append(
            Call(
                question=context[0],
                domain=context[1],
                include_provisional=context[2],
                direct=context[3],
                outcome=trace.outcome,
                reason=trace.reason,
                paragraph=trace.paragraph,
                raw_output=trace.raw_output,
                latency_ms=trace.latency_ms,
                input_tokens=trace.input_tokens,
                output_tokens=trace.output_tokens,
                packet=trace.packet,
                explanation=trace.explanation,
                cost_usd=(
                    None
                    if trace.outcome == "cache_hit"
                    else cost_usd(model, trace.input_tokens, trace.output_tokens)
                ),
            )
        )

    billed = _Billed(transport, recorder)

    class GateExplainer(PlainWordsExplainer):
        def __init__(self, _transport: Any, **options: Any) -> None:
            options.update(deadline_seconds=deadline, observer=observe)
            super().__init__(billed, **options)

    analyze_api.PlainWordsExplainer = GateExplainer  # type: ignore[misc]
    original = answer_module.AskJyotAIService._with_plain_words

    def with_context(
        self: Any, request: Any, selection: Any, answer: Any, chart: Any, *rest: Any
    ) -> Any:
        recorder.local.context = (
            request.question,
            selection.question_intent.domain.value,
            request.include_provisional,
            answer.consultation_sections[0].text if answer.consultation_sections else answer.answer,
        )
        result = original(self, request, selection, answer, chart, *rest)
        # The explanation must never change the deterministic answer.
        recorder.answers_checked += 1
        if result.model_copy(update={"plain_words": None}) != answer:
            recorder.answers_changed += 1
        # The benchmark's own checks compare whole answers (toggle off vs on), so the field
        # is removed before it sees them: its results must then equal the flag-off run.
        return result.model_copy(update={"plain_words": None})

    answer_module.AskJyotAIService._with_plain_words = with_context  # type: ignore[method-assign]


class _FakeTransport:
    """Wiring check only: references the packet's facts and one glossary entry (no model)."""

    def complete(self, request: Any) -> Any:
        from astrologer.composition.models import CompositionProviderResponse

        packet = json.loads(request.user_payload_json)
        facts = [item["ref"] for item in packet.get("facts", [])][:6]
        must = " ".join(packet.get("no_date_paragraph_must_cite", []))
        paragraphs = []
        if facts:
            paragraphs.append({"topic": "derivation", "text": " ".join(f"{ref}." for ref in facts)})
        paragraphs.append(
            {
                "topic": "no_date_or_ranking",
                "text": f"Notice the answer gives no date: {must} {{gloss:no_date_or_ranking}}",
            }
        )
        return CompositionProviderResponse(
            output_json=json.dumps({"paragraphs": paragraphs}),
            provider_id="fake",
            model_id="fake-reference-transport",
            input_tokens=len(request.user_payload_json) // 4,
            output_tokens=120,
        )


_GATE_TOKEN = "gate-" + "x" * 40


def _benchmark(enabled: bool) -> dict[str, Any]:
    # NEXT-PLAINWORDS-01: the live model is reachable only with the preview token and the
    # explicit LLM choice, so the gate sends both on every request of the "on" run (and
    # neither on the "off" run); EXPLAINER_ENABLED no longer opens it.
    os.environ["EXPLAINER_PREVIEW_TOKEN"] = _GATE_TOKEN
    # NEXT-EXPLAIN-PREVIEW: the production daily call cap must never skip a gate call.
    os.environ["EXPLAINER_DAILY_CALL_CAP"] = str(10**9)
    import consultation_quality_benchmark as benchmark
    from fastapi.testclient import TestClient

    headers = (
        {"X-JyotAI-Preview": _GATE_TOKEN, "X-JyotAI-Preview-Explainer": "llm"} if enabled else {}
    )

    class _GateClient(TestClient):
        def __init__(self, app: Any) -> None:
            super().__init__(app, headers=headers)

    benchmark.TestClient = _GateClient  # type: ignore[misc]
    try:
        # The benchmark's own deterministic-panel pass (v33) is not part of the gate.
        return benchmark.run(plain_words_pass=False)
    finally:
        benchmark.TestClient = TestClient  # type: ignore[misc]


# --- checks ---------------------------------------------------------------------------------


def _shown(calls: list[Call]) -> list[Call]:
    return [call for call in calls if call.explanation is not None]


def _raw_paragraphs(call: Call) -> list[Any]:
    from astrologer.composition.plain_words import _Output

    assert call.raw_output is not None
    return list(_Output.model_validate_json(call.raw_output).paragraphs)


def _checks(calls: list[Call]) -> dict[str, Any]:
    from astrologer.composition.children_guard import child_wording_violation
    from astrologer.composition.comparison_guard import ranking_violation
    from astrologer.composition.evaluative_guard import evaluative_violation
    from astrologer.composition.plain_words import (
        _CERTAINTY_RE,
        _DOMAIN_GUARDS,
        _LIMITATION_POSTURE,
        _TECH_ENTRY_IDS,
        _alias_in,
        _meaning_vocabulary,
        _sentences,
        _word_present,
        _words,
        literal_fact,
        own_words,
        references,
        render,
        validate_plain_words,
    )
    from astrologer.knowledge.glossary import active_glossary

    glossary = active_glossary()
    vocabulary = _meaning_vocabulary()
    reached = paragraphs = cited_ok = 0
    guard_violations: Counter[str] = Counter()
    claims: Counter[str] = Counter()
    unsupported: Counter[str] = Counter()
    unsupported_examples: list[dict[str, str]] = []

    def claim(kind: str, ok: bool, sentence: str) -> None:
        claims[kind] += 1
        if not ok:
            unsupported[kind] += 1
            if len(unsupported_examples) < 20:
                unsupported_examples.append({"kind": kind, "sentence": sentence})

    for call in _shown(calls):
        packet = call.packet
        items = packet.by_id()
        # A cached explanation was validated when it was first produced; its raw output is the
        # first call's for the same packet, found by the explanation's input hash.
        raw_call = call
        if call.raw_output is None:
            raw_call = next(
                c
                for c in calls
                if c.raw_output is not None
                and c.explanation is not None
                and c.explanation.input_sha256 == call.explanation.input_sha256
            )
        raw = _raw_paragraphs(raw_call)
        if validate_plain_words(raw, packet, glossary) is not None:
            reached += 1
        for paragraph, shown in zip(raw, call.explanation.paragraphs, strict=True):
            paragraphs += 1
            if shown.cites and all(cite in items for cite in shown.cites):
                cited_ok += 1
            text = shown.text
            own = own_words(paragraph.text)
            rendered, pieces = render(paragraph.text, items)
            cited = [items[cite] for cite in references(paragraph.text) if cite in items]
            cited_text = " ".join(item.text for item in cited)
            cited_lower = cited_text.lower()
            # Guards over what the user saw.
            if child_wording_violation(text):
                guard_violations["children"] += 1
            if ranking_violation(own):
                guard_violations["ranking"] += 1
            if evaluative_violation(text, pieces):
                guard_violations["evaluative"] += 1
            if any(
                _CERTAINTY_RE.search(s) and not _LIMITATION_POSTURE.search(s)
                for s in _sentences([own])
            ):
                guard_violations["certainty"] += 1
            for domain, guard in _DOMAIN_GUARDS.items():
                bad = guard(text, pieces)
                if bad and (domain == packet.domain or bad.lower() not in cited_lower):
                    guard_violations[f"domain:{domain}"] += 1
            # Faithfulness: the shown text is the rendering of the model's references; each
            # rendered fact is the referenced item's own text; the model's own words carry no
            # literal fact and no term or meaning word its references do not carry.
            claim("shown_text_is_the_rendering", rendered == text, text)
            for cite, piece in zip(references(paragraph.text), pieces, strict=False):
                item = items.get(cite)
                ok = item is not None and piece[1:] == item.text[1:]
                claim(f"reference:{cite.split(':')[0]}", ok, piece)
            claim("own_words_without_literal_fact", literal_fact(own) is None, own)
            lowered = own.lower()
            for entry_id in _TECH_ENTRY_IDS:
                entry = glossary.entry(entry_id)
                if entry and any(_alias_in(a.lower(), lowered) for a in entry.aliases):
                    claim(
                        "term",
                        any(_alias_in(a.lower(), cited_lower) for a in entry.aliases),
                        own,
                    )
            cited_words = _words(cited_text)
            for word in _words(own):
                if word in vocabulary:
                    claim("meaning", _word_present(word, cited_words), own)
    return {
        "explanations_shown": len(_shown(calls)),
        "validator_failures_reaching_user": reached,
        "paragraphs_shown": paragraphs,
        "paragraphs_cited": cited_ok,
        "paragraphs_cited_percent": round(100 * cited_ok / paragraphs, 2) if paragraphs else None,
        "guard_violations": dict(guard_violations),
        "guard_violations_total": sum(guard_violations.values()),
        "faithfulness_claims": dict(claims),
        "faithfulness_claims_total": sum(claims.values()),
        "faithfulness_unsupported": dict(unsupported),
        "faithfulness_unsupported_total": sum(unsupported.values()),
        "faithfulness_unsupported_examples": unsupported_examples,
    }


def _distribution(values: list[int]) -> dict[str, float] | None:
    if not values:
        return None
    ordered = sorted(values)
    return {
        "n": len(ordered),
        "mean": round(statistics.mean(ordered), 1),
        "p50": ordered[len(ordered) // 2],
        "p95": ordered[min(len(ordered) - 1, int(len(ordered) * 0.95))],
        "max": ordered[-1],
    }


def _cost(
    calls: list[Call], model_calls: list[Call], model: str, billed: list[tuple[int, int]]
) -> dict[str, Any] | None:
    """Cost from the provider's own token usage (every completed call, including one that
    finished after the deadline), at list price.  Cache hits cost nothing."""
    from astrologer.composition.anthropic_messages import PRICE_PER_MILLION_TOKENS, cost_usd

    costs = [cost_usd(model, inp, out) for inp, out in billed]
    priced = [cost for cost in costs if cost is not None]
    if not priced:
        return None
    total = sum(priced)
    accepted = sum(1 for call in model_calls if call.outcome == "accepted")
    price = PRICE_PER_MILLION_TOKENS.get(model)
    return {
        "price_basis": f"{model} list price, USD per million tokens (input, output) = {price} "
        "(astrologer.composition.anthropic_messages.PRICE_PER_MILLION_TOKENS); tokens are the "
        "API's own usage figures for each completed call",
        "billed_calls": len(billed),
        "billed_input_tokens": sum(inp for inp, _out in billed),
        "billed_output_tokens": sum(out for _inp, out in billed),
        "total": round(total, 4),
        "per_model_call_mean": round(total / len(priced), 6),
        "per_model_call_p95": round(
            sorted(priced)[min(len(priced) - 1, int(len(priced) * 0.95))], 6
        ),
        "per_answer_including_cache_hits": round(total / len(calls), 6) if calls else None,
        "per_accepted_explanation": round(total / accepted, 6) if accepted else None,
    }


def _rejection_examples(model_calls: list[Call], per_reason: int = 3) -> list[dict[str, Any]]:
    """Up to ``per_reason`` rejected paragraphs per reason, as the model wrote them (synthetic
    benchmark charts; references unresolved), for diagnosis."""
    from astrologer.composition.plain_words import _Output

    examples: list[dict[str, Any]] = []
    seen: Counter[str] = Counter()
    for call in model_calls:
        if call.outcome not in {"rejected", "invalid_schema"} or call.raw_output is None:
            continue
        reason = call.reason or call.outcome
        if seen[reason] >= per_reason:
            continue
        seen[reason] += 1
        example: dict[str, Any] = {
            "reason": reason,
            "domain": call.domain,
            "include_provisional": call.include_provisional,
        }
        try:
            paragraphs = _Output.model_validate_json(call.raw_output).paragraphs
            paragraph = paragraphs[call.paragraph or 0]
            example.update(topic=paragraph.topic, text=paragraph.text)
        except Exception:  # noqa: BLE001 - invalid_schema: report its shape only
            raw = json.loads(call.raw_output)
            texts = [str(p.get("text", "")) for p in raw.get("paragraphs", [])]
            example.update(
                paragraphs=len(texts), longest_paragraph_chars=max(map(len, texts), default=0)
            )
        examples.append(example)
    return examples


def _summary(
    calls: list[Call],
    model: str,
    unchanged: bool,
    seconds: float,
    recorder: Recorder,
    benchmark_version: str = "",
    deadline: float = 0.0,
) -> dict[str, Any]:
    from astrologer.composition.plain_words import PROMPT_VERSION, VALIDATOR_VERSION

    model_calls = [call for call in calls if call.outcome not in {"cache_hit", "capped"}]
    outcomes = Counter(call.outcome for call in calls)
    reasons = Counter(
        call.reason or call.outcome
        for call in model_calls
        if call.outcome in {"rejected", "invalid_schema", "timeout", "provider_failed"}
    )
    checks = _checks(calls)
    accepted = outcomes.get("accepted", 0)
    passed = (
        checks["validator_failures_reaching_user"] == 0
        and checks["paragraphs_cited_percent"] in {100.0, None}
        and checks["guard_violations_total"] == 0
        and checks["faithfulness_unsupported_total"] == 0
        and unchanged
        and recorder.answers_changed == 0
    )
    completed = [c.latency_ms for c in model_calls if c.outcome != "timeout"]
    return {
        "gate": "NEXT-EXPLAIN-PREVIEW plain-words real-model gate (facts by reference; the "
        f"provider reads references and roles only, packet v3; {PROMPT_VERSION}, "
        f"{VALIDATOR_VERSION})",
        "benchmark": f"{benchmark_version or 'consultation_quality'} (frozen fixtures), "
        "explainer on vs off",
        "model": model,
        "wall_seconds": round(seconds),
        "explainer_calls": len(calls),
        "model_calls": len(model_calls),
        "outcomes": dict(outcomes),
        "acceptance_percent_of_model_calls": (
            round(100 * accepted / len(model_calls), 1) if model_calls else None
        ),
        "rejection_reasons": dict(reasons.most_common()),
        "rejection_examples": _rejection_examples(model_calls),
        "latency_ms_per_model_call": _distribution([c.latency_ms for c in model_calls]),
        "latency_ms_completed_calls": _distribution(completed),
        "deadline_ms": int(deadline * 1000),
        "model_calls_at_the_deadline": outcomes.get("timeout", 0),
        "input_tokens_per_model_call": _distribution(
            [c.input_tokens for c in model_calls if c.input_tokens is not None]
        ),
        "output_tokens_per_model_call": _distribution(
            [c.output_tokens for c in model_calls if c.output_tokens is not None]
        ),
        "cost_usd": _cost(calls, model_calls, model, recorder.billed),
        "deterministic_unchanged": {
            "benchmark_results_identical_on_vs_off": unchanged,
            "answers_checked": recorder.answers_checked,
            "answers_changed_by_the_explanation": recorder.answers_changed,
        },
        "checks": checks,
        "pass": passed,
    }


# --- samples --------------------------------------------------------------------------------


def _samples(calls: list[Call], summary: dict[str, Any], path: Path) -> int:
    from astrologer.composition.plain_words import PROMPT_VERSION, VALIDATOR_VERSION

    pilot = "label" in summary
    chosen: list[Call] = []
    seen: set[tuple[str, bool]] = set()
    shortfall: list[str] = []
    for domain, provisional, count in SAMPLE_PLAN:
        pool = [
            call
            for call in _shown(calls)
            if call.domain == domain
            and call.include_provisional is provisional
            and (call.question, provisional) not in seen
            and call.outcome == "accepted"
        ]
        if provisional:
            pool.sort(key=lambda c: not any(p.provisional for p in c.explanation.paragraphs))
        picked = pool[:count]
        if len(picked) < count:
            shortfall.append(
                f"{domain}, toggle {'on' if provisional else 'off'}: {len(picked)} of {count}"
            )
        for call in picked:
            seen.add((call.question, provisional))
            chosen.append(call)
    lines = [
        '# "In plain words": sample explanations for owner and reviewer reading',
        "",
        "Generated by `apps/api/tests/explain_gate.py` (NEXT-EXPLAIN-PREVIEW, facts by "
        f"reference, packet v3, prompt `{PROMPT_VERSION}`, validator "
        f"`{VALIDATOR_VERSION}`) with model `{summary['model']}` over the frozen benchmark "
        f"(`{summary['benchmark'].split(' ')[0]}`, synthetic births only). The model read "
        'references with their type and role (for example `{fact:lord10_in}`: "a whole '
        'clause stating where your tenth lord is placed (sign and house)"), never the text '
        "they render, except the admitted statements of the rules the answer shows and the "
        "glossary entries it uses: no date, degree, Lagna sign, chart placement or house "
        "position was sent to the provider. Every sample below passed the validator and is "
        "shown exactly as the app would show it, followed by what the model actually wrote "
        "(references in braces) and what each reference rendered: every planet, sign, house, "
        "period, date and number was written by the app from the answer, not by the model. "
        "**Not reviewed.** The glossary these cite is PROVISIONAL (open item 29).",
        "",
        "Sign-off (owner decision, 2026-12-02): the project owner (Atul) signs off these samples "
        'and the glossary, recorded as "owner-approved" with a date. Owner-only approval of '
        'astrology content is labelled "owner-approved, not independently certified"; '
        "promoting any rule or glossary entry to REVIEWED still needs the independent reviewer "
        "(Pandit Shastri). Public enablement also needs the in-app privacy notice naming the "
        "provider (`docs/LAUNCH_CHECKLIST.md`, item 7).",
        "",
        "For each sample, please mark: faithful to the answer above it / plain and patient / "
        "adds no meaning / anything wrong or misleading (say what).",
        "",
        f"Gate summary: {summary['model_calls']} model calls, "
        f"{summary['outcomes'].get('accepted', 0)} accepted "
        f"({summary['acceptance_percent_of_model_calls']}%), "
        + ("pilot checks " if pilot else "gate ")
        + f"{'PASS' if summary['pass'] else 'FAIL'} (details in `{summary['results_file']}`).",
        "",
    ]
    latency = summary.get("latency_ms_per_model_call") or {}
    cost = summary.get("cost_usd") or {}
    if latency:
        lines += [
            f"Latency per model call: p50 {latency['p50'] / 1000:.1f} s, p95 "
            f"{latency['p95'] / 1000:.1f} s (deadline {summary.get('deadline_ms', 0) / 1000:.0f} s"
            f", {summary.get('model_calls_at_the_deadline', 0)} calls reached it)."
            + (
                f" Cost from the API's token usage: ${cost['per_model_call_mean']:.5f} per model "
                f"call, ${cost['per_accepted_explanation']:.5f} per accepted explanation, "
                f"${cost['total']:.4f} for the whole run."
                if cost.get("per_accepted_explanation")
                else ""
            ),
            "",
        ]
    if shortfall:
        lines += ["Fewer accepted explanations than planned for: " + "; ".join(shortfall) + ".", ""]
    for number, call in enumerate(chosen, 1):
        items = call.packet.by_id()
        e = call.explanation
        lines += [
            f"## Sample {number}: {call.domain.title()}, provisional toggle "
            f"{'on' if call.include_provisional else 'off'}",
            "",
            f'- Question (synthetic benchmark journey): "{call.question}"',
            f"- Deterministic answer, first line: {call.direct}",
            f"- Model `{e.model_id}`, {e.latency_ms / 1000:.1f} s, "
            f"{e.input_tokens or '?'} input / {e.output_tokens or '?'} output tokens",
            "",
        ]
        raw = _raw_paragraphs(call) if call.raw_output else [None] * len(e.paragraphs)
        for index, (paragraph, written) in enumerate(zip(e.paragraphs, raw, strict=True), 1):
            badge = " (provisional)" if paragraph.provisional else ""
            lines += [f"{index}. *{paragraph.topic}*{badge}: {paragraph.text}", ""]
            if written is not None:
                lines += [f"   Model wrote: `{written.text}`", ""]
            for cite in paragraph.cites:
                item = items.get(cite)
                text = item.text if item else "(missing)"
                short = text if len(text) <= 220 else text[:217] + "…"
                lines.append(f"   - `{{{cite}}}` → {short}")
            lines.append("")
        lines += ["Reviewer notes:", "", "---", ""]
    path.write_text("\n".join(lines))
    return len(chosen)


def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    parser.add_argument("--model", default=os.environ.get("LLM_MODEL", ""))
    parser.add_argument(
        "--base-url", default=os.environ.get("LLM_BASE_URL", "http://localhost:11434/v1")
    )
    parser.add_argument(
        "--provider",
        default="local",
        help="local (OpenAI-compatible, e.g. Ollama) or anthropic (key from EXPLAINER_API_KEY)",
    )
    parser.add_argument("--deadline", type=float, default=300.0)
    parser.add_argument(
        "--env-file",
        type=Path,
        default=None,
        help="read only EXPLAINER_API_KEY from this git-ignored file (python-dotenv), never "
        "printed; the environment variable wins when set",
    )
    parser.add_argument("--fake", action="store_true")
    parser.add_argument(
        "--pilot",
        action="store_true",
        help="label the run 'pilot, not the gate' and write the pilot files instead",
    )
    parser.add_argument("--out", type=Path, default=REPO / "docs/review/explain-gate-results.json")
    parser.add_argument("--samples", type=Path, default=REPO / "docs/review/explain-samples.md")
    args = parser.parse_args()
    if os.environ.get("RENDER") or os.environ.get("APP_ENVIRONMENT", "").lower() == "production":
        print("refusing to run: never run the gate in production or on Render", file=sys.stderr)
        return 2
    os.environ["LLM_ENABLED"] = "false"
    from astrologer.composition.openai_compatible import OpenAICompatibleTransport
    from astrologer.composition.plain_words import PLAIN_WORDS_CACHE

    if args.pilot:
        if args.out == REPO / "docs/review/explain-gate-results.json":
            args.out = REPO / "docs/review/explain-pilot-results.json"
        if args.samples == REPO / "docs/review/explain-samples.md":
            args.samples = REPO / "docs/review/explain-pilot-samples.md"
    if args.fake:
        transport: Any = _FakeTransport()
        model = "fake-reference-transport"
    elif args.provider == "anthropic":
        from pydantic import SecretStr

        from astrologer.composition.anthropic_messages import (
            DEFAULT_EXPLAINER_MODEL,
            AnthropicMessagesTransport,
        )

        key = os.environ.get("EXPLAINER_API_KEY")
        if not key and args.env_file is not None:
            from dotenv import dotenv_values

            # Only this one value is read into this process; nothing from the file is printed
            # or put into the environment.
            key = dotenv_values(args.env_file).get("EXPLAINER_API_KEY")
        if not key:
            print(
                "no key: set EXPLAINER_API_KEY or pass --env-file (never printed)", file=sys.stderr
            )
            return 2
        model = args.model or DEFAULT_EXPLAINER_MODEL
        transport = AnthropicMessagesTransport(
            api_key=SecretStr(key), model=model, timeout_seconds=args.deadline
        )
    else:
        if not args.model:
            print("no model: pass --model or set LLM_MODEL", file=sys.stderr)
            return 2
        transport = OpenAICompatibleTransport(
            base_url=args.base_url,
            model=args.model,
            provider_id=args.provider,
            api_key=os.environ.get("LLM_API_KEY") or None,
            timeout_seconds=args.deadline,  # the gate allows slow local models
        )
        model = args.model
    recorder = Recorder()
    _install(recorder, transport, args.deadline)
    PLAIN_WORDS_CACHE.clear()
    started = time.monotonic()
    on = _benchmark(True)
    seconds = time.monotonic() - started
    off = _benchmark(False)
    unchanged = json.dumps(on, sort_keys=True, default=str) == json.dumps(
        off, sort_keys=True, default=str
    )
    summary = _summary(
        recorder.calls,
        model,
        unchanged,
        seconds,
        recorder,
        benchmark_version=str(on.get("result_version", "")),
        deadline=args.deadline,
    )
    summary["deadline_seconds"] = args.deadline
    summary["provider"] = "fake" if args.fake else args.provider
    if args.pilot:
        summary = {
            "label": "PILOT, NOT THE GATE (local model; the gate of record runs on the "
            "production model)",
            **summary,
        }
    args.out.parent.mkdir(parents=True, exist_ok=True)
    summary["results_file"] = args.out.name
    summary["samples_written"] = _samples(recorder.calls, summary, args.samples)
    args.out.write_text(json.dumps(summary, indent=2, ensure_ascii=False) + "\n")
    print(json.dumps({k: v for k, v in summary.items() if k != "checks"}, indent=2))
    print(json.dumps(summary["checks"], indent=2, ensure_ascii=False))
    return 0 if summary["pass"] else 1


if __name__ == "__main__":
    raise SystemExit(main())
