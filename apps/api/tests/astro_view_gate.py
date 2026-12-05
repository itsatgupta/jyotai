"""NEXT-ASTRO-VIEW-01: the gate for the Astrologer's view (outside production, synthetic births).

Runs the full frozen consultation benchmark (``consultation_quality_benchmark.run``, every
journey, provisional toggle off and on) in this process:

1. **collect**: every journey once with the preview token, the deterministic panel and a
   recording writer: each distinct view input (by content hash) is noted, no model is called;
2. **write**: each distinct input through the real writer and judge (concurrently; every call
   observed: outcome, stage, reason, the words at fault, latency, tokens, cost);
3. **serve**: every journey again with the real writer, now answered from its cache, recording
   every view the API returned; and once more with both flags off.

Then:

* ``failures_reaching_user``: each returned view's final draft is checked again with every
  deterministic check (it must pass) and its judge verdicts read again (all supported); a view
  on an answer without a panel also counts;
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
    uv run python tests/astro_view_gate.py --env-file ../../.env
    uv run python tests/astro_view_gate.py --env-file ../../.env --limit 40   # a subset
    uv run python tests/astro_view_gate.py --fake          # wiring check, no model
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
from concurrent.futures import ThreadPoolExecutor
from dataclasses import dataclass, field
from pathlib import Path
from typing import Any

HERE = Path(__file__).resolve().parent
REPO = HERE.parents[2]
sys.path.insert(0, str(HERE))

GATE_TOKEN = "gate-" + "x" * 40
TARGET_ACCEPTANCE = 0.80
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
    occurrences: int = 1


@dataclass
class Gate:
    inputs: dict[str, Seen] = field(default_factory=dict)
    traces: dict[str, Any] = field(default_factory=dict)
    shown: list[tuple[Any, Any, str]] = field(default_factory=list)  # (view, input, domain)
    answers_checked: int = 0
    answers_changed: int = 0
    views_without_panel: int = 0
    lock: threading.Lock = field(default_factory=threading.Lock)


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
        return app

    benchmark.create_app = gate_app  # type: ignore[attr-defined]
    original = getattr(answer_module.AskJyotAIService, "_gate_original", None)
    if original is None:
        original = answer_module.AskJyotAIService._with_plain_words
        answer_module.AskJyotAIService._gate_original = original  # type: ignore[attr-defined]

    def with_view(self: Any, request: Any, selection: Any, answer: Any, *rest: Any) -> Any:
        result = original(self, request, selection, answer, *rest)
        stripped = result.model_copy(update={"plain_words": None, "astrologers_view": None})
        with gate.lock:
            gate.answers_checked += 1
            if stripped != answer:
                gate.answers_changed += 1
            view = result.astrologers_view
            if view is not None:
                if result.plain_words is None:
                    gate.views_without_panel += 1
                gate.shown.append((view, request, selection.question_intent.domain.value))
        return stripped

    answer_module.AskJyotAIService._with_plain_words = with_view  # type: ignore[method-assign]


class _Recorder:
    """Collect step: records each distinct input, calls no model."""

    def __init__(self, gate: Gate, glossary: Any) -> None:
        self._gate = gate
        self.glossary = glossary

    def view(self, view_input: Any) -> None:
        key = view_input.content_sha256()
        with self._gate.lock:
            seen = self._gate.inputs.get(key)
            if seen is not None:
                seen.occurrences += 1
                return None
            context = getattr(_CONTEXT, "value", ("", "", False, ""))
            self._gate.inputs[key] = Seen(view_input, *context)
        return None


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
        _CONTEXT.value = (
            request.question,
            selection.question_intent.domain.value,
            request.include_provisional,
            direct,
        )
        return current(self, request, selection, answer, *rest)

    answer_module.AskJyotAIService._with_plain_words = with_context  # type: ignore[method-assign]


# --- the fake transport (wiring check) ------------------------------------------------------


class _FakeWriter:
    """Writes a view from the references alone (no model)."""

    def complete(self, request: Any) -> Any:
        from astrologer.composition.models import CompositionProviderResponse

        payload = json.loads(request.user_payload_json)["INPUT"]
        facts = [r["ref"] for r in payload["references"] if r["ref"].startswith("{fact:")][:4]
        text = [
            "Let me walk you through how this answer was read. "
            + " ".join(f"Here, {ref}." for ref in facts),
            "The answer shows no reviewed rule for this, so what you see above is calculation.",
            "The Dasha dates shown are calculated periods, not dates of events, and no reviewed "
            "method for comparing or ranking periods has been approved.",
        ]
        return CompositionProviderResponse(
            output_json=json.dumps({"paragraphs": text}),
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
            output_json=json.dumps({"sentences": verdicts}),
            provider_id="fake",
            model_id="fake-judge",
            input_tokens=len(request.user_payload_json) // 4,
            output_tokens=20 * len(draft),
        )


# --- checks over what reached the user -------------------------------------------------------


def _recheck(trace: Any, glossary: Any) -> list[str]:
    """Re-run the deterministic checks on an accepted trace's final draft and read the judge's
    verdicts again: the problems found (must be none)."""
    from astrologer.composition.astro_view import _JudgeOutput, view_problems

    problems: list[str] = []
    paragraphs = json.loads(trace.writer_output)["paragraphs"]
    found, checked = view_problems(paragraphs, trace.view_input, glossary)
    problems += [f"check:{problem.reason}" for problem in found]
    if checked is not None and trace.view is not None:
        if tuple(paragraph.text for paragraph in trace.view.paragraphs) != checked.paragraphs:
            problems.append("rendered_text_differs")
    verdicts = _JudgeOutput.model_validate_json(trace.judge_output).sentences
    if any(verdict.verdict != "supported" for verdict in verdicts):
        problems.append("judge:unsupported_sentence_shown")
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


def _cost(trace: Any, writer_model: str, judge_model: str) -> float:
    from astrologer.composition.anthropic_messages import cost_usd

    total = 0.0
    for response in trace.responses:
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
    gate: Gate, args: Any, writer_model: str, judge_model: str, unchanged: bool, seconds: float
) -> dict[str, Any]:
    from astrologer.knowledge.glossary import active_glossary

    glossary = active_glossary()
    traces = list(gate.traces.values())
    outcomes = Counter(trace.outcome for trace in traces)
    accepted = [trace for trace in traces if trace.outcome == "accepted"]
    rejected = [trace for trace in traces if trace.outcome == "rejected"]
    by_stage = Counter(f"{trace.stage}:{trace.reason}" for trace in rejected)
    first_draft = Counter(
        (trace.draft_rejections[0][0] if trace.draft_rejections else "passed")
        for trace in traces
        if trace.writer_output is not None
    )
    rewrites = Counter(len(trace.draft_rejections) for trace in traces if trace.writer_output)
    judge_reasons: Counter[str] = Counter()
    for trace in traces:
        if trace.judge_output:
            for verdict in json.loads(trace.judge_output)["sentences"]:
                if verdict["verdict"] == "unsupported":
                    judge_reasons[verdict["reason"]] += 1
    per_domain: dict[str, dict[str, int]] = {}
    for key, trace in gate.traces.items():
        seen = gate.inputs[key]
        label = f"{seen.domain}, toggle {'on' if seen.include_provisional else 'off'}"
        row = per_domain.setdefault(label, {"attempted": 0, "accepted": 0})
        row["attempted"] += 1
        row["accepted"] += trace.outcome == "accepted"
    failures = []
    for trace in accepted:
        failures += _recheck(trace, glossary)
    accepted_hashes = {trace.view_input.content_sha256() for trace in accepted}
    shown_not_accepted = sum(
        view.input_sha256 not in accepted_hashes for view, _r, _d in gate.shown
    )
    guard_violations: Counter[str] = Counter()
    for view, _request, domain in gate.shown:
        key = view.input_sha256
        for bad in _guards(view, gate.inputs[key].view_input, domain):
            guard_violations[bad] += 1
    costs = [_cost(trace, writer_model, judge_model) for trace in traces]
    total_cost = sum(costs)
    calls = sum(len(trace.responses) for trace in traces)
    latency = {
        name: {
            "p50": _percentile(values, 0.5),
            "p95": _percentile(values, 0.95),
            "max": max(values) if values else None,
            "mean": round(statistics.mean(values)) if values else None,
        }
        for name, values in (
            ("writer_ms", [t.writer_latency_ms for t in traces if t.writer_output]),
            ("judge_ms", [t.judge_latency_ms for t in traces if t.judge_output]),
            ("view_ms", [t.view_latency_ms for t in traces]),
        )
    }
    attempted = len(traces)
    answers = gate.answers_checked
    checks = {
        "failures_reaching_user": len(failures) + shown_not_accepted + gate.views_without_panel,
        "failure_kinds": dict(Counter(failures)),
        "views_shown": len(gate.shown),
        "views_shown_without_an_accepted_trace": shown_not_accepted,
        "views_without_panel": gate.views_without_panel,
        "guard_violations": sum(guard_violations.values()),
        "guard_violations_by_kind": dict(guard_violations),
        "answers_checked": answers,
        "answers_changed_by_the_view": gate.answers_changed,
        "journeys_unchanged_with_the_view_on": unchanged,
    }
    passed = (
        checks["failures_reaching_user"] == 0
        and checks["guard_violations"] == 0
        and gate.answers_changed == 0
        and unchanged
        and outcomes.get("provider_failed", 0) == 0
    )
    return {
        "label": "GATE"
        if not args.fake and not args.limit
        else "SUBSET OR WIRING CHECK, NOT THE GATE",
        "pass": passed,
        "acceptance": round(len(accepted) / attempted, 4) if attempted else None,
        "acceptance_target": TARGET_ACCEPTANCE,
        "meets_acceptance_target": bool(attempted)
        and len(accepted) / attempted >= TARGET_ACCEPTANCE,
        "provider": "fake" if args.fake else "anthropic",
        "writer_model": writer_model,
        "judge_model": judge_model,
        "versions": _versions(),
        "benchmark": "consultation_quality_v35 (frozen; every journey, toggle off and on)",
        "distinct_view_inputs": len(gate.inputs),
        "views_attempted": attempted,
        "outcomes": dict(outcomes),
        "rejections_by_stage_and_reason": dict(by_stage.most_common()),
        "judge_unsupported_sentences_by_reason": dict(judge_reasons.most_common()),
        "first_draft": dict(first_draft.most_common()),
        "rewrites_per_view": {str(k): v for k, v in sorted(rewrites.items())},
        "per_domain": dict(sorted(per_domain.items())),
        "model_calls": calls,
        "latency": latency,
        "cost_usd": {
            "total": round(total_cost, 4),
            "per_model_call": round(total_cost / calls, 5) if calls else None,
            "per_attempted_view": round(total_cost / attempted, 5) if attempted else None,
            "per_accepted_view": round(total_cost / len(accepted), 5) if accepted else None,
            "per_answer_including_cache_hits": round(total_cost / answers, 5) if answers else None,
            "price_basis": "Anthropic list price per million tokens (input, output, cache "
            "write, cache read): anthropic_messages.PRICE_PER_MILLION_TOKENS",
        },
        "run_seconds": round(seconds, 1),
        "checks": checks,
        "rejection_examples": [
            {
                "domain": gate.inputs[t.view_input.content_sha256()].domain,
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
        INPUT_VERSION,
        JUDGE_PROMPT_VERSION,
        MAX_REWRITES,
        WRITER_PROMPT_VERSION,
    )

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
            key=lambda item: (
                -(item[0].question, provisional) not in used_questions,
                item[0].question,
            )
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
    lines = [
        "# The Astrologer's view: 20 sample answers for the owner's sign-off",
        "",
        "Generated by `apps/api/tests/astro_view_gate.py` (NEXT-ASTRO-VIEW-01) over the frozen "
        "benchmark (synthetic births only). Writer "
        f"`{summary['writer_model']}`, judge `{summary['judge_model']}`, versions "
        + ", ".join(f"{k} `{v}`" for k, v in summary["versions"].items())
        + ". Every view below passed the deterministic checks and the judge, and is shown "
        'exactly as the app shows it under the "In plain words" panel, labelled "Written by '
        'AI from the evidence above; the evidence is the source of truth." Under each: what the '
        "writer wrote (references in braces; every planet, sign, house, date and number was "
        "rendered by the app) and the judge's verdict per sentence.",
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
            f"- Deterministic answer, first line: {' '.join(seen.direct.split())[:400]}",
            f"- Writer {trace.writer_latency_ms / 1000:.1f} s"
            + (
                f" ({len(trace.draft_rejections)} rewrite(s): "
                + ", ".join(reason for reason, _d in trace.draft_rejections)
                + ")"
                if trace.draft_rejections
                else ""
            )
            + f", judge {trace.judge_latency_ms / 1000:.1f} s",
            "",
            "**Astrologer's view** (as shown):",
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

    def record(trace: Any) -> None:
        if trace.outcome in {"accepted", "rejected", "timeout", "provider_failed"}:
            with gate.lock:
                gate.traces[trace.view_input.content_sha256()] = trace

    real = AstroViewWriter(
        writer_t,
        judge_t,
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
    if args.limit:
        keys = keys[: args.limit]
    print(f"collected {len(gate.inputs)} distinct view inputs; writing {len(keys)}", flush=True)
    # 2. write (concurrently; fills the cache)
    done = 0
    with ThreadPoolExecutor(max_workers=args.workers) as pool:
        for _ in pool.map(lambda key: real.view(gate.inputs[key].view_input), keys):
            done += 1
            if done % 20 == 0:
                print(f"  {done}/{len(keys)} views", flush=True)
    # 3. serve from the cache, then both flags off
    gate.answers_checked = gate.answers_changed = 0
    gate.shown.clear()
    real_from_cache = real
    if args.limit:
        # A subset: inputs outside it must not call the model now.
        wanted = set(keys)

        class _Subset:
            def __init__(self, glossary: Any) -> None:
                self.glossary = glossary

            def view(self, view_input: Any) -> Any:
                if view_input.content_sha256() not in wanted:
                    return None
                return real.view(view_input)

        real_from_cache = _Subset(glossary)  # type: ignore[assignment]
    _install(gate, lambda: real_from_cache, "serve")
    on = _benchmark(True)
    off = _benchmark(False)
    unchanged = json.dumps(on, sort_keys=True, default=str) == json.dumps(
        off, sort_keys=True, default=str
    )
    seconds = time.monotonic() - started
    summary = _summary(gate, args, writer_model, judge_model, unchanged, seconds)
    if not args.fake and not args.limit:
        summary["samples_written"] = _samples(gate, summary, args.samples)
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
    print(f"written: {out}")
    return 0 if summary["pass"] else 1


if __name__ == "__main__":
    raise SystemExit(main())
