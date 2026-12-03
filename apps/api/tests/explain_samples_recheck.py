"""NEXT-EXPLAIN-PREVIEW: re-check the gate's 20 stored samples with the current validator.

``docs/review/explain-gate-run2-samples.md`` (gate run 2, prompt v4; it was
``explain-samples.md`` until NEXT-EXPLAIN-PREVIEW) keeps, for each sample, what the model
wrote (references in braces) and what the user would have seen.  This script rebuilds each
sample's packet from the frozen benchmark (synthetic births only; the explainer behind a fake
transport, so no model is called and nothing leaves this process), checks that rendering the
stored model text with the rebuilt packet gives exactly the stored paragraph (so the packet is
the one the model read), then runs the current validator on every paragraph on its own.  A
paragraph rejected now but accepted at gate time shows what a new validator rule changes.

    uv run python tests/explain_samples_recheck.py            # writes the report below
    uv run python tests/explain_samples_recheck.py --check    # exit 1 unless every sample was
                                                              # matched to its packet

The report: ``docs/review/explain-samples-recheck.md``.
"""

from __future__ import annotations

import argparse
import re
import sys
from collections import Counter
from dataclasses import dataclass
from pathlib import Path
from typing import Any

HERE = Path(__file__).resolve().parent
REPO = HERE.parents[2]
sys.path.insert(0, str(HERE))

SAMPLES = REPO / "docs/review/explain-gate-run2-samples.md"
REPORT = REPO / "docs/review/explain-samples-recheck.md"

_HEADING = re.compile(r"^## Sample (\d+): (\w+), provisional toggle (on|off)$")
_QUESTION = re.compile(r'^- Question \(synthetic benchmark journey\): "(.*)"$')
_DIRECT = re.compile(r"^- Deterministic answer, first line: (.*)$")
_PARAGRAPH = re.compile(r"^\d+\. \*(\w+)\*(?: \(provisional\))?: (.*)$")
_WROTE = re.compile(r"^   Model wrote: `(.*)`$")


@dataclass
class StoredParagraph:
    topic: str
    shown: str
    wrote: str


@dataclass
class StoredSample:
    number: int
    domain: str
    include_provisional: bool
    question: str
    direct: str
    paragraphs: list[StoredParagraph]


def parse_samples(text: str) -> list[StoredSample]:
    """Every sample in the gate's samples file, with each paragraph's stored model text."""
    samples: list[StoredSample] = []
    pending: tuple[str, str] | None = None
    for line in text.splitlines():
        if heading := _HEADING.match(line):
            samples.append(
                StoredSample(
                    int(heading.group(1)),
                    heading.group(2).lower(),
                    heading.group(3) == "on",
                    "",
                    "",
                    [],
                )
            )
        elif not samples:
            continue
        elif question := _QUESTION.match(line):
            samples[-1].question = question.group(1)
        elif direct := _DIRECT.match(line):
            samples[-1].direct = direct.group(1)
        elif paragraph := _PARAGRAPH.match(line):
            pending = (paragraph.group(1), paragraph.group(2))
        elif (wrote := _WROTE.match(line)) and pending is not None:
            samples[-1].paragraphs.append(StoredParagraph(pending[0], pending[1], wrote.group(1)))
            pending = None
    return samples


def _packets() -> list[Any]:
    """Every explainer call of one benchmark run (explainer on, fake transport), with its
    packet and context."""
    import explain_gate

    recorder = explain_gate.Recorder()
    explain_gate._install(recorder, explain_gate._FakeTransport(), 300.0)
    from astrologer.composition.plain_words import PLAIN_WORDS_CACHE

    PLAIN_WORDS_CACHE.clear()
    explain_gate._benchmark(True)
    return recorder.calls


@dataclass
class Recheck:
    sample: StoredSample
    matched: bool
    reasons: list[str | None]  # per paragraph: the current validator's rejection, or None


def recheck(samples: list[StoredSample], calls: list[Any]) -> list[Recheck]:
    from astrologer.composition.plain_words import _ParagraphOutput, render, validate_plain_words
    from astrologer.knowledge.glossary import active_glossary

    glossary = active_glossary()
    results: list[Recheck] = []
    for sample in samples:
        candidates = [
            call
            for call in calls
            if call.question == sample.question
            and call.include_provisional is sample.include_provisional
            and call.direct == sample.direct
        ]
        packet = next(
            (call.packet for call in candidates if _renders_as_stored(sample, call.packet, render)),
            None,
        )
        if packet is None:
            results.append(Recheck(sample, False, []))
            continue
        reasons: list[str | None] = []
        for stored in sample.paragraphs:
            paragraph = _ParagraphOutput(topic=stored.topic, text=stored.wrote)  # type: ignore[arg-type]
            rejection = validate_plain_words([paragraph], packet, glossary)
            reasons.append(rejection.reason if rejection else None)
        results.append(Recheck(sample, True, reasons))
    return results


def _renders_as_stored(sample: StoredSample, packet: Any, render: Any) -> bool:
    items = packet.by_id()
    for stored in sample.paragraphs:
        try:
            shown, _pieces = render(stored.wrote, items)
        except KeyError:
            return False
        if shown != stored.shown:
            return False
    return True


def generated_with(text: str) -> str:
    """The prompt and validator a samples file was generated with (its header names them since
    NEXT-EXPLAIN-PREVIEW; gate run 2's file predates that: prompt v4, validator v2)."""
    found = re.search(
        r"prompt `(plain-words-prompt-v\d+)`, validator `(plain-words-validator-v\d+)`", text
    )
    prompt, validator = (
        found.groups() if found else ("plain-words-prompt-v4", "plain-words-validator-v2")
    )
    return f"prompt `{prompt}`, validator `{validator}`"


def report(results: list[Recheck], source: Path, origin: str) -> str:
    from astrologer.composition.plain_words import PROMPT_VERSION, VALIDATOR_VERSION

    rejected = [r for r in results if r.matched and any(r.reasons)]
    first = Counter(next(reason for reason in r.reasons if reason) for r in rejected)
    reasons = Counter(reason for r in results for reason in r.reasons if reason)
    by_first = ", ".join(f"{k} {v}" for k, v in first.most_common()) or "none"
    by_paragraph = ", ".join(f"{k} {v}" for k, v in reasons.most_common()) or "none"
    lines = [
        f'# "In plain words": `{source.name}` re-checked with the current validator',
        "",
        "Generated by `apps/api/tests/explain_samples_recheck.py` (NEXT-EXPLAIN-PREVIEW, "
        f"NEXT-EXPLAIN-PREVIEW-02). The {len(results)} samples of `{source.name}` ({origin}; "
        "every one accepted when it was generated) are re-validated, paragraph by "
        f"paragraph, with the current validator `{VALIDATOR_VERSION}` (the app's prompt is now "
        f"`{PROMPT_VERSION}`; the stored model text is unchanged, no model was called). Each "
        "sample's packet was rebuilt from the frozen benchmark and accepted only if rendering the "
        "stored model text with it gives exactly the stored paragraph.",
        "",
        f"Samples matched to their packet: {sum(r.matched for r in results)} of {len(results)}. "
        f"Rejected now: {len(rejected)} of {len(results)} samples (by the first rejected "
        f"paragraph: {by_first}; rejected paragraphs: {by_paragraph}); "
        f"still accepted: {sum(r.matched and not any(r.reasons) for r in results)}.",
        "",
        "| Sample | Domain, toggle | Paragraphs (topic: result) | Now |",
        "| --- | --- | --- | --- |",
    ]
    for r in results:
        s = r.sample
        if not r.matched:
            lines.append(
                f"| {s.number} | {s.domain.title()}, {'on' if s.include_provisional else 'off'} "
                "| packet not found | not checked |"
            )
            continue
        cells = [
            f"{p.topic}: {reason or 'pass'}"
            for p, reason in zip(s.paragraphs, r.reasons, strict=True)
        ]
        verdict = next((f"**rejected** ({reason})" for reason in r.reasons if reason), "accepted")
        lines.append(
            f"| {s.number} | {s.domain.title()}, {'on' if s.include_provisional else 'off'} | "
            f"{'; '.join(cells)} | {verdict} |"
        )
    lines += [""]
    rule_lines = [
        f"- Sample {r.sample.number}: `{p.wrote}`"
        for r in rejected
        for p, reason in zip(r.sample.paragraphs, r.reasons, strict=True)
        if reason
    ]
    if rule_lines:
        lines += ["The rejected paragraphs, as the model wrote them:", "", *rule_lines, ""]
    return "\n".join(lines)


def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    parser.add_argument("--samples", type=Path, default=SAMPLES)
    parser.add_argument("--out", type=Path, default=REPORT)
    parser.add_argument("--check", action="store_true", help="do not write the report")
    args = parser.parse_args()
    source = args.samples.read_text()
    samples = parse_samples(source)
    results = recheck(samples, _packets())
    text = report(results, args.samples, generated_with(source))
    if not args.check:
        args.out.write_text(text)
    print(text)
    return 0 if all(r.matched for r in results) else 1


if __name__ == "__main__":
    raise SystemExit(main())
