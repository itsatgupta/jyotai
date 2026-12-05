"""NEXT-PLAINWORDS-01: draft the plain-English paraphrases offline (never at runtime).

For every rule the app can show (``rule_catalogue()``: reviewed natal rules, reviewed timing
rules, provisional rules whose wording is shown), ask a language model for a two-to-four
sentence paraphrase of the statement **as admitted** (no chart, no birth data, no user
question: the statement is the only input), check it with ``paraphrase_violation`` and, when
it fails, ask again with the failed check named (at most ``--attempts`` calls per rule).  A
passing draft is stored in the rule's record as status ``DRAFT``; the panel never shows a
draft.  The owner reviews every draft in ``docs/review/plain-words-review.md``.

Run (repo-root ``.env`` holds the key; only ``EXPLAINER_API_KEY`` is read from it, never
printed; this shell may export its own copy, hence ``env -u``)::

    cd apps/api && env -u EXPLAINER_API_KEY uv run python tests/plain_words_draft.py \\
        --env-file ../../.env

``--rules`` limits the run to some rule ids; existing approved records are never touched, and
an existing draft for the same statement is kept unless ``--redraft``.
"""

import argparse
import json
import os
import sys
from datetime import UTC, datetime
from pathlib import Path
from typing import Any, Final

from pydantic import SecretStr

from astrologer.composition.anthropic_messages import (
    AnthropicMessagesTransport,
    cost_usd,
)
from astrologer.composition.models import CompositionProviderRequest
from astrologer.knowledge.plain_words_paraphrases import (
    CORPUS_FILE,
    CatalogueRule,
    DraftProvenance,
    ParaphraseCorpus,
    ParaphraseRecord,
    limit_items,
    paraphrase_violation,
    rule_catalogue,
)

CORPUS_PATH: Final = (
    Path(__file__).resolve().parents[1] / "src/astrologer/knowledge/data" / CORPUS_FILE
)
PROMPT_VERSION: Final = "plain-words-paraphrase-prompt-v2"
OUTPUT_SCHEMA: Final[dict[str, object]] = {
    "type": "object",
    "properties": {"paraphrase": {"type": "string"}},
    "required": ["paraphrase"],
    "additionalProperties": False,
}
INSTRUCTIONS: Final = "\n".join(
    (
        "You write plain-English paraphrases of astrology rule texts for JyotAI, a Vedic "
        "astrology app. A reader who has never studied astrology sees the rule's exact text "
        "and, right under it, your paraphrase. Say the same thing in simpler, everyday words, "
        "and nothing more.",
        "Hard rules. A paraphrase that breaks any of them is rejected:",
        "1. Two to four short sentences, under 600 characters in all.",
        "2. Add no meaning. No new outcome, quality, life area, prediction or advice; no "
        "number, date, planet, sign, nakshatra, house or technical term the rule text does "
        "not have. You may leave detail out; you may never add any. Never write 'will', "
        "'suggests', 'indicates', 'means you' or any promise unless the rule text uses that "
        "word.",
        "3. Keep every limit the rule text states, with its exact sense (if the text says "
        "something is not by itself an adverse indication, keep that sense). If it says 'by "
        "itself' or 'by themselves', say 'by itself' or 'on its own'. If it says it does not "
        "establish, guarantee or say something, say so with 'does not' and name every item it "
        "lists. If it calls itself "
        "context or contextual evidence, use the word 'context'. If it attributes the reading "
        "to the text or the passage, say 'the text' or 'the passage'. The packet lists these "
        "limits under limits_to_keep.",
        "4. Describe, never judge: no 'good', 'bad', 'strong', 'weak', 'favourable', 'lucky', "
        "'positive', 'negative', 'great', 'ideal', 'powerful', and no comparison or ranking "
        "words such as 'more', 'less', 'better', 'best', 'most', 'higher', 'top'.",
        "5. No certainty words ('certain', 'sure', 'definitely', 'destined', 'fated', "
        "'inevitable') and no fear-based or alarming words ('danger', 'misfortune', 'curse', "
        "'suffering', 'doom', 'delay', 'obstacle', 'loss', 'poverty').",
        "6. Never write 'reviewed', 'reviewer', 'verse', 'BPHS', 'Parashara', 'Shastra' or "
        "'according to' unless the rule text has that exact word.",
        "7. Never name a child's sex (son, daughter, boy, girl); if the text has a gloss such "
        "as \"children (पुत्र; the text says 'son')\", either leave it out or copy it exactly.",
        "8. Sanskrit words only if the rule text has them, copied exactly.",
        "9. You may address the reader ('your chart'), but never predict their life.",
        "10. Avoid contest and scoring words too: win, beat, top, leading, higher, lower, "
        "points, advantage, edge, prefer, recommend.",
        "When the rule text is a single short sentence, the second sentence may say in plain "
        "words which planet 'the lord' of the named house is (the planet that rules the sign "
        "of that house), or repeat the attribution to the text; it must not add a reading.",
        "If the packet has rejected_draft, your earlier draft failed the named check: fix that "
        "problem and keep every other rule.",
        'Return JSON only: {"paraphrase": "..."}.',
    )
)
HINTS: Final[dict[str, str]] = {
    "sentence_count": "Write two to four sentences.",
    "double_negative": "Do not combine 'neither' with 'not': write 'does not ...' once.",
    "too_long": "Keep it under 600 characters.",
    "literal_number": "Write no number or number word the rule text lacks.",
    "literal_date": "Write no month or date.",
    "new_chart_name": "Name no planet, sign or nakshatra the rule text does not name.",
    "new_house": "Name no house or house lord the rule text does not name.",
    "new_term": "Use no technical term (Lagna, Dasha, kāraka, D9 ...) the rule text lacks.",
    "new_sanskrit": "Use no Sanskrit word the rule text lacks.",
    "reviewed_claim": "Do not say 'reviewed' or 'review'.",
    "banned_term": "Remove the banned word (remedies, doshas, health, death and the like).",
    "uncited_source_or_timing_claim": (
        "Do not write 'verse', 'BPHS', 'according to', 'soon', 'this year' or a reviewer's "
        "name unless the rule text has it."
    ),
    "ranking_wording": "Remove comparison or ranking words (more, less, better, best, most).",
    "evaluative_wording": "Remove judging words (good, bad, strong, weak, favourable ...).",
    "certainty_wording": "Remove certainty words (certain, sure, guaranteed, destined).",
    "children_wording": "Do not name a child's sex and do not mention loss of children.",
    "fear_wording": "Remove fear-based or alarming words.",
}


def _item_hint(item: str) -> str:
    from astrologer.knowledge.plain_words_paraphrases import LIMIT_SYNONYMS

    synonyms = LIMIT_SYNONYMS.get(item)
    if synonyms:
        return (
            f"Keep the limit item '{item}' in the 'does not' sentence, as "
            + " or ".join(f"'{word}'" for word in synonyms)
            + f" ('{item}' itself is a barred word)."
        )
    return f"Keep the limit item '{item}' in the 'does not' sentence."


def _hint(reason: str) -> str:
    if reason.startswith("new_meaning:"):
        word = reason.split(":", 1)[1]
        return f"The word '{word}' adds meaning the rule text lacks; do not use it."
    if reason.startswith("limit_dropped:"):
        limit = reason.split(":", 1)[1]
        return {
            "by_itself": "Keep the limit 'by itself' (or 'on its own').",
            "does_not_establish": "Keep the 'does not establish / guarantee' limit.",
            "context": "Say that this is context (use the word 'context').",
            "attribution": "Say that it is what 'the text' or 'the passage' says.",
        }.get(limit, _item_hint(limit))
    for prefix, kind in (
        ("ranking_wording:", "a ranking, contest or scoring word"),
        ("evaluative_wording:", "a judging word"),
        ("certainty_wording:", "a certainty word"),
        ("fear_wording:", "a fear-based word"),
    ):
        if reason.startswith(prefix):
            return f"Remove '{reason.removeprefix(prefix)}': it is {kind}."
    if reason.startswith("domain_wording:"):
        return f"Remove '{reason.split(':', 1)[1]}': it is fear-based or advisory wording."
    return HINTS.get(reason, reason)


def _limits(rule: CatalogueRule) -> list[str]:
    from astrologer.knowledge.plain_words_paraphrases import (
        _ATTRIBUTION,
        _BY_ITSELF,
        _CONTEXT,
        _NEGATED_LIMIT,
    )

    limits = []
    if _BY_ITSELF.search(rule.statement):
        limits.append("not by itself / on its own")
    for match in _NEGATED_LIMIT.finditer(rule.statement):
        limits.append(f"does not {match.group('verb')}{match.group('rest')}".strip())
    if _CONTEXT.search(rule.statement):
        limits.append("it is context (contextual evidence) only")
    if _ATTRIBUTION.search(rule.statement):
        limits.append("it is what the text / the passage says")
    if limit_items(rule.statement):
        limits.append("name each of: " + ", ".join(item[0] for item in limit_items(rule.statement)))
    return limits


def _draft(
    transport: AnthropicMessagesTransport, rule: CatalogueRule, attempts: int
) -> tuple[str | None, int, str | None, list[dict[str, Any]]]:
    rejected: dict[str, str] | None = None
    usage: list[dict[str, Any]] = []
    reason: str | None = None
    for attempt in range(1, attempts + 1):
        payload = {
            "rule_text": rule.statement,
            "kind": rule.kind,
            "domain": rule.domain,
            "limits_to_keep": _limits(rule),
            "rejected_draft": rejected,
        }
        response = transport.complete(
            CompositionProviderRequest(
                system_instructions=INSTRUCTIONS,
                user_payload_json=json.dumps(payload, ensure_ascii=False),
                output_json_schema=OUTPUT_SCHEMA,
            )
        )
        usage.append(
            {
                "model_id": response.model_id,
                "input_tokens": response.input_tokens,
                "output_tokens": response.output_tokens,
            }
        )
        text = " ".join(str(json.loads(response.output_json).get("paraphrase", "")).split())
        reason = paraphrase_violation(text, rule)
        if reason is None:
            return text, attempt, None, usage
        rejected = {"draft": text, "problem": _hint(reason)}
    return None, attempts, reason, usage


def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__.split("\n\n")[0])
    parser.add_argument("--env-file", type=Path, default=None)
    # The paraphrases were drafted with Claude Haiku 5.5 (NEXT-PLAINWORDS-01); the app's default
    # model changed to Claude Sonnet 5.5 for the Astrologer's view (NEXT-ASTRO-VIEW-01).
    parser.add_argument("--model", default="claude-haiku-5-5")
    parser.add_argument("--effort", choices=("low", "medium", "high"), default="medium")
    parser.add_argument("--attempts", type=int, default=4)
    parser.add_argument("--rules", nargs="*", default=None, help="only these rule ids")
    parser.add_argument("--redraft", action="store_true", help="replace existing drafts")
    parser.add_argument("--corpus", type=Path, default=CORPUS_PATH)
    args = parser.parse_args()

    key = os.environ.get("EXPLAINER_API_KEY")
    if not key and args.env_file is not None:
        from dotenv import dotenv_values

        # Only this one value is read into this process; nothing from the file is printed or
        # put into the environment.
        key = dotenv_values(args.env_file).get("EXPLAINER_API_KEY")
    if not key:
        print("no key: set EXPLAINER_API_KEY or pass --env-file (never printed)", file=sys.stderr)
        return 2
    transport = AnthropicMessagesTransport(
        api_key=SecretStr(key),
        model=args.model,
        timeout_seconds=60.0,
        max_output_tokens=800,
        effort=args.effort,
    )
    corpus = ParaphraseCorpus.model_validate(json.loads(args.corpus.read_text()))
    records = {record.rule_id: record for record in corpus.records}
    today = datetime.now(UTC).date()
    failures: dict[str, str | None] = {}
    calls: list[dict[str, Any]] = []
    for rule in rule_catalogue():
        if args.rules and rule.rule_id not in args.rules:
            continue
        existing = records.get(rule.rule_id)
        if existing is not None and (
            existing.status == "OWNER_APPROVED"
            or (not args.redraft and existing.statement_sha256 == rule.statement_sha256)
        ):
            continue
        text, attempts, reason, usage = _draft(transport, rule, args.attempts)
        calls += usage
        if text is None:
            failures[rule.rule_id] = reason
            print(f"FAILED {rule.rule_id} after {attempts} attempts: {reason}", file=sys.stderr)
            continue
        records[rule.rule_id] = ParaphraseRecord(
            rule_id=rule.rule_id,
            rule_version=rule.rule_version,
            kind=rule.kind,
            domain=rule.domain,
            statement_sha256=rule.statement_sha256,
            text=text,
            status="DRAFT",
            drafted_by=DraftProvenance(
                model_id=usage[-1]["model_id"],
                prompt_version=PROMPT_VERSION,
                drafted_on=today,
                attempts=attempts,
            ),
        )
        print(f"drafted {rule.rule_id} in {attempts} attempt(s)")
    order = {rule.rule_id: index for index, rule in enumerate(rule_catalogue())}
    updated = corpus.model_copy(
        update={
            "records": tuple(
                sorted(records.values(), key=lambda record: order.get(record.rule_id, 10**6))
            )
        }
    )
    ParaphraseCorpus.model_validate(updated.model_dump())
    args.corpus.write_text(
        json.dumps(updated.model_dump(mode="json"), indent=2, ensure_ascii=False) + "\n"
    )
    cost = sum(
        cost_usd(args.model, call["input_tokens"], call["output_tokens"]) or 0.0 for call in calls
    )
    print(
        json.dumps(
            {
                "model_calls": len(calls),
                "input_tokens": sum(call["input_tokens"] or 0 for call in calls),
                "output_tokens": sum(call["output_tokens"] or 0 for call in calls),
                "estimated_cost_usd": round(cost, 6),
                "drafted": sum(record.status == "DRAFT" for record in records.values()),
                "failed": failures,
            },
            indent=2,
        )
    )
    return 1 if failures else 0


if __name__ == "__main__":
    sys.exit(main())
