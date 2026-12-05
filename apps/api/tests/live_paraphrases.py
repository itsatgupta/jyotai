"""Live check of the owner-approved paraphrases on the deployed API (synthetic births only).

NEXT-PLAINWORDS-02 wrote this as a one-off; NEXT-ASTRO-VIEW-01 keeps it here.  With the preview
token, nine synthetic charts (toggle on) must show each paraphrase exactly as its owner-approved
record, under the paraphrase line of panel template v2 ("In plain words, the reviewed rule above
means (owner-approved, not independently certified): …"); without the token, the panel only when
``/health/explainer`` says ``panel_mode`` is ``on`` (NEXT-ASTRO-VIEW-01: read, not assumed off).

The token is read only from ``--env-file`` (key ``EXPLAINER_PREVIEW_TOKEN``) and is never
printed; nothing else from the file is read into this process.  No language-model call is made.

    cd apps/api && uv run python tests/live_paraphrases.py --env-file ../../.env
"""

import argparse
import re
import sys
from pathlib import Path
from typing import Any, Final

import httpx

from astrologer.knowledge.plain_words_paraphrases import (
    OWNER_APPROVED_LABEL,
    active_paraphrase_corpus,
)

REVIEW_SHEET: Final = Path(__file__).resolve().parents[3] / "docs/review/plain-words-review.md"
# The six recorded in round 2 (NEXT-PLAINWORDS-02), marked with "*" in the output.
ROUND2: Final = frozenset({"4", "13", "14", "21", "28", "31"})
CHARTS: Final = (
    ("Career", "1955-11-25", "How is my career in 2027?"),
    ("Marriage", "1957-09-11", "When will I get married?"),
    ("Wealth", "1956-07-28", "What does my chart say about wealth?"),
    ("Property", "1956-07-28", "What does my chart say about property?"),
    ("Children", "1955-05-04", "When will I have children?"),
    ("Education", "1957-09-11", "What does my chart say about my education?"),
    ("Career (A21)", "1955-03-24", "How is my career in 2027?"),
    ("Wealth (A28)", "1955-03-24", "What does my chart say about wealth?"),
    ("Children (A14)", "1956-10-18", "When will I have children?"),
)
LEADS: Final = (
    "In plain words, the reviewed rule above means",
    "In plain words, the reviewed timing rule above means",
    "In plain words, the provisional item above means",
)


def _numbers() -> dict[str, str]:
    """Rule id -> its number in the review sheet's Part A ("A4" -> "4")."""
    numbers: dict[str, str] = {}
    for line in REVIEW_SHEET.read_text().splitlines():
        match = re.match(r"^### A(\d+)\. .*?`([^`]+)`", line)
        if match:
            numbers[match.group(2)] = match.group(1)
    return numbers


def _answers(
    client: httpx.Client, api: str, day: str, question: str, headers: dict[str, str]
) -> list[dict[str, Any]]:
    body = {
        "birth_input": {
            "birth_date": day,
            "birth_time": "12:00:00",
            "timezone": "UTC",
            "latitude": 0,
            "longitude": 0,
        },
        "question": question,
        "as_of": "2026-12-04T00:00:00+00:00",
        "include_provisional": True,
    }
    response = client.post(f"{api}/api/v1/consultation", json=body, headers=headers)
    response.raise_for_status()
    answers: list[dict[str, Any]] = response.json()["analysis"]["answers"]
    return answers


def main() -> int:
    parser = argparse.ArgumentParser()
    parser.add_argument("--env-file", type=Path, required=True)
    parser.add_argument("--api", default="https://jyotai-api-2x0m.onrender.com")
    args = parser.parse_args()
    from dotenv import dotenv_values

    token = dotenv_values(args.env_file).get("EXPLAINER_PREVIEW_TOKEN")
    if not token:
        print("no EXPLAINER_PREVIEW_TOKEN in the env file: nothing checked")
        return 2
    records = {record.rule_id: record for record in active_paraphrase_corpus().records}
    numbers = _numbers()
    problems: list[str] = []
    round2_seen: set[str] = set()
    preview = {"X-JyotAI-Preview": token}
    with httpx.Client(timeout=120) as client:
        health = client.get(f"{args.api}/health/explainer", headers=preview).json()
        keys = ("panel_mode", "panel_template_version", "paraphrase_corpus", "paraphrases_approved")
        print("health:", {key: health.get(key) for key in keys})
        panel_on = health.get("panel_mode") == "on"
        for domain, day, question in CHARTS:
            for answer in _answers(client, args.api, day, question, {}):
                if ("plain_words" in answer) != panel_on:
                    problems.append(f"{domain}: panel without the token differs from panel_mode")
            seen: list[str] = []
            for answer in _answers(client, args.api, day, question, preview):
                panel = answer.get("plain_words")
                if not panel or panel.get("model_id") != "none":
                    problems.append(f"{domain}: no deterministic panel")
                    continue
                for paragraph in panel["paragraphs"]:
                    for cite in paragraph["cites"]:
                        if not cite.startswith("paraphrase:"):
                            continue
                        rule_id = cite.removeprefix("paraphrase:")
                        record, number = records[rule_id], numbers[rule_id]
                        label = f"({OWNER_APPROVED_LABEL}): {record.text}"
                        expected = {f"{lead} {label}" for lead in LEADS}
                        if record.status != "OWNER_APPROVED" or paragraph["text"] not in expected:
                            problems.append(f"{domain}: A{number} differs from its record")
                        seen.append(f"A{number}{'*' if number in ROUND2 else ''}")
                        if number in ROUND2:
                            round2_seen.add(number)
            print(f"{domain:15} {day}  paraphrases shown: {', '.join(seen) or '(none)'}")
    print("round-2 paraphrases seen live:", sorted(round2_seen, key=int))
    print("PROBLEMS:", "; ".join(problems) or "none")
    return 1 if problems else 0


if __name__ == "__main__":
    sys.exit(main())
