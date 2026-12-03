"""NEXT-PLAINWORDS-01: check the deployed API's "In plain words" switches (synthetic birth only).

Without the preview token every answer must carry no ``plain_words`` and ``/health/explainer``
must be 404; with the token (read only from ``--env-file``, key ``EXPLAINER_PREVIEW_TOKEN``,
never printed) one answer per domain must carry the deterministic panel (``model_id`` "none"),
which is printed verbatim.  No language-model call is made: the LLM choice header is never sent.

    cd apps/api && uv run python tests/plain_words_live_check.py --env-file ../../.env \\
        --api https://jyotai-api-2x0m.onrender.com
"""

import argparse
import json
import re
import sys
from pathlib import Path
from typing import Any, Final

import httpx

BIRTH: Final = {
    "birth_date": "1960-04-01",
    "birth_time": "12:00:00",
    "timezone": "UTC",
    "latitude": 0,
    "longitude": 0,
}
QUESTIONS: Final = {
    "Career": "How is my career in 2027?",
    "Marriage": "When will I get married?",
    "Wealth": "What does my chart say about wealth?",
    "Property": "What does my chart say about property?",
    "Children": "When will I have children?",
    "Education": "What does my chart say about education?",
}
RAW_CODE: Final = re.compile(r"\b[A-Z]{2,}(?:_[A-Z]+)+\b|\b(?:MATCH|UNKNOWN|UNSUPPORTED)\b")


def _answers(client: httpx.Client, api: str, question: str, headers: dict[str, str]) -> Any:
    response = client.post(
        f"{api}/api/v1/consultation",
        json={"birth_input": BIRTH, "question": question, "as_of": "2026-12-03T00:00:00+00:00"},
        headers=headers,
    )
    response.raise_for_status()
    return response.json()["analysis"]["answers"]


def main() -> int:
    parser = argparse.ArgumentParser()
    parser.add_argument("--env-file", type=Path, required=True)
    parser.add_argument("--api", default="https://jyotai-api-2x0m.onrender.com")
    args = parser.parse_args()
    from dotenv import dotenv_values

    # Only this one value is read into this process; nothing from the file is printed.
    token = dotenv_values(args.env_file).get("EXPLAINER_PREVIEW_TOKEN")
    problems: list[str] = []
    with httpx.Client(timeout=120) as client:
        commit = client.get(f"{args.api}/health").json().get("commit")
        print(f"API commit: {commit}")
        hidden = client.get(f"{args.api}/health/explainer").status_code
        print(f"/health/explainer without the token: {hidden}")
        if hidden != 404:
            problems.append("health visible without the token")
        for domain, question in QUESTIONS.items():
            for answer in _answers(client, args.api, question, {}):
                if "plain_words" in answer or answer.get("model_id") != "none":
                    problems.append(f"{domain}: panel or model without the token")
        print("without the token: no plain_words, model_id none" if not problems else problems)
        if not token:
            print("no EXPLAINER_PREVIEW_TOKEN in the env file: the preview check was not run")
            return 1 if problems else 2
        headers = {"X-JyotAI-Preview": token}
        health = client.get(f"{args.api}/health/explainer", headers=headers).json()
        print(
            "health with the token:",
            json.dumps(
                {
                    key: health.get(key)
                    for key in (
                        "mode",
                        "panel_enabled",
                        "panel_mode",
                        "panel_template_version",
                        "paraphrase_corpus",
                        "paraphrases_approved",
                        "model_calls",
                    )
                }
            ),
        )
        for domain, question in QUESTIONS.items():
            (answer,) = _answers(client, args.api, question, headers)
            panel = answer.get("plain_words")
            print(f"\n## {domain}: {question}")
            if panel is None or panel.get("model_id") != "none":
                problems.append(f"{domain}: no deterministic panel with the token")
                print("(no deterministic panel)")
                continue
            for paragraph in panel["paragraphs"]:
                print(f"[{paragraph['topic']}] {paragraph['text']}")
                if RAW_CODE.search(paragraph["text"]):
                    problems.append(f"{domain}: raw status code in the panel")
    print("\nPROBLEMS: " + ("; ".join(problems) if problems else "none"))
    return 1 if problems else 0


if __name__ == "__main__":
    sys.exit(main())
