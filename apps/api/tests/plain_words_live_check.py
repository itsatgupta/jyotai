"""Check the deployed API's "In plain words" panel and Astrologer's view (synthetic birth only).

NEXT-PLAINWORDS-01 wrote it for the panel; NEXT-ASTRO-VIEW-01 adds the view and reads the panel's
mode instead of assuming it is off.  Since the owner's decision of 2026-12-05 the answer never
waits for the view: it carries ``astro_view_ticket`` and the view is fetched afterwards from
``POST /api/v1/astro-view`` (this script does what the web does and times both).  Without the
preview token: no ticket ever and the view endpoint 404 (the view stays off for everyone unless
``ASTRO_VIEW_ENABLED`` is on), the panel only when
``/health/explainer`` says ``panel_mode`` is ``on`` (it is read with the token), ``model_id``
"none", and ``/health/explainer`` 404.  With the token (read only from ``--env-file``, key
``EXPLAINER_PREVIEW_TOKEN``, never printed): one answer per domain carries the deterministic panel
and, when the view can run, the Astrologer's view, printed verbatim.  ``--no-view`` skips the
view (no model call is then made: the token's requests still call the model, so this is the way
to check the panel alone while the provider is unavailable).  ``--max-cost-usd`` caps what the
token's views may cost: before each domain's answer (the view starts with it) the API's own
estimate (``/health/explainer`` ``estimated_cost_usd``, read with the token) is read, and the
domain is skipped when the spend so far plus the next view (1.25 times the costliest so far, $0.05
before the first) could pass the cap.  A restart of the API (its count starts again) is
counted from zero.

    cd apps/api && uv run python tests/plain_words_live_check.py --env-file ../../.env \\
        --api https://jyotai-api-2x0m.onrender.com --max-cost-usd 0.20
"""

import argparse
import json
import re
import sys
import time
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
HEALTH_KEYS: Final = (
    "mode",
    "astro_view_enabled",
    "provider",
    "writer_model",
    "judge_model",
    "writer_prompt_version",
    "judge_prompt_version",
    "checks_version",
    "views_attempted",
    "views_accepted",
    "views_rejected",
    "acceptance_rate",
    "rejection_reasons",
    "latency_ms",
    "estimated_cost_usd",
    "panel_enabled",
    "panel_mode",
    "panel_template_version",
    "paraphrase_corpus",
    "paraphrases_approved",
)


WORD: Final = re.compile(r"[\w'’-]+")


class _Spend:
    """The token's view spend, from the API's own estimate (``/health/explainer``)."""

    def __init__(
        self, client: httpx.Client, api: str, headers: dict[str, str], cap: float | None
    ) -> None:
        self._client, self._api, self._headers, self._cap = client, api, headers, cap
        self.spent = 0.0
        self._last = self._read()
        self._costliest = 0.0

    def _read(self) -> float:
        health = self._client.get(f"{self._api}/health/explainer", headers=self._headers)
        return float(health.json().get("estimated_cost_usd") or 0.0)

    def settle(self) -> None:
        """Count what the API spent since the last reading (a restart counts from zero).  The
        view's writer and judge finish before its ticket returns, so the reading after a fetch
        holds that view's calls."""
        now = self._read()
        delta = now - self._last if now >= self._last else now
        self._costliest = max(self._costliest, delta)
        self.spent += delta
        self._last = now

    def room(self) -> bool:
        if self._cap is None:
            return True
        self.settle()
        estimate = self._costliest * 1.25 if self._costliest else 0.05
        return self.spent + estimate <= self._cap


def _answers(client: httpx.Client, api: str, question: str, headers: dict[str, str]) -> Any:
    response = client.post(
        f"{api}/api/v1/consultation",
        json={"birth_input": BIRTH, "question": question, "as_of": "2026-12-05T00:00:00+00:00"},
        headers=headers,
    )
    response.raise_for_status()
    return response.json()["analysis"]["answers"]


def main() -> int:
    parser = argparse.ArgumentParser()
    parser.add_argument("--env-file", type=Path, required=True)
    parser.add_argument("--api", default="https://jyotai-api-2x0m.onrender.com")
    parser.add_argument("--no-view", action="store_true", help="do not ask for the view")
    parser.add_argument(
        "--max-cost-usd", type=float, default=None, help="skip a view that could pass this"
    )
    args = parser.parse_args()
    from dotenv import dotenv_values

    # Only this one value is read into this process; nothing from the file is printed.
    token = dotenv_values(args.env_file).get("EXPLAINER_PREVIEW_TOKEN")
    problems: list[str] = []
    with httpx.Client(timeout=180) as client:
        commit = client.get(f"{args.api}/health").json().get("commit")
        print(f"API commit: {commit}")
        hidden = client.get(f"{args.api}/health/explainer").status_code
        print(f"/health/explainer without the token: {hidden}")
        if hidden != 404:
            problems.append("health visible without the token")
        view_hidden = client.post(
            f"{args.api}/api/v1/astro-view", json={"ticket": "t" * 32}
        ).status_code
        if not token:
            print("no EXPLAINER_PREVIEW_TOKEN in the env file: the preview check was not run")
            return 2
        headers = {"X-JyotAI-Preview": token}
        health = client.get(f"{args.api}/health/explainer", headers=headers).json()
        print("health with the token:", json.dumps({k: health.get(k) for k in HEALTH_KEYS}))
        panel_on = health.get("panel_mode") == "on"
        view_on = bool(health.get("astro_view_enabled"))
        print(f"/api/v1/astro-view without the token: {view_hidden}")
        if not view_on and view_hidden != 404:
            problems.append("view endpoint open without the token")
        for domain, question in QUESTIONS.items():
            for answer in _answers(client, args.api, question, {}):
                if answer.get("model_id") != "none":
                    problems.append(f"{domain}: a model answered without the token")
                if ("plain_words" in answer) != panel_on:
                    problems.append(f"{domain}: panel without the token differs from panel_mode")
                if "astro_view_ticket" in answer and not view_on:
                    problems.append(f"{domain}: Astrologer's view without the token")
        print(
            f"without the token: model_id none, panel {'on' if panel_on else 'off'} as configured, "
            f"view {'on' if view_on else 'off'}"
            if not problems
            else problems
        )
        if args.no_view:
            print("--no-view: the token's answers were not requested (they would call the model)")
            print("\nPROBLEMS: " + ("; ".join(problems) if problems else "none"))
            return 1 if problems else 0
        views = 0
        spend = _Spend(client, args.api, headers, args.max_cost_usd)
        for domain, question in QUESTIONS.items():
            if not spend.room():
                print(f"\n## {domain}: skipped (the next view could pass ${args.max_cost_usd:.2f})")
                problems.append(f"{domain}: not checked (budget)")
                continue
            started = time.monotonic()
            (answer,) = _answers(client, args.api, question, headers)
            answered = time.monotonic()
            panel = answer.get("plain_words")
            print(f"\n## {domain}: {question}")
            if panel is None or panel.get("model_id") != "none":
                problems.append(f"{domain}: no deterministic panel with the token")
                print("(no deterministic panel)")
                continue
            for paragraph in panel["paragraphs"]:
                if RAW_CODE.search(paragraph["text"]):
                    problems.append(f"{domain}: raw status code in the panel")
            if "astrologers_view" in answer:
                problems.append(f"{domain}: the answer waited for the view")
            ticket = answer.get("astro_view_ticket")
            print(f"answer with its panel in {answered - started:.1f} s; ticket: {bool(ticket)}")
            if not ticket:
                print("(no ticket: a cached rejection, the daily cap, or no provider)")
                continue
            fetched = client.post(
                f"{args.api}/api/v1/astro-view", json={"ticket": ticket}, headers=headers
            )
            fetched.raise_for_status()
            after = time.monotonic() - answered
            body = fetched.json()
            if body.get("status") != "ready":
                print(f"(no Astrologer's view after {after:.1f} s: rejected, failed or timed out)")
                continue
            view = body["view"]
            views += 1
            print(
                f"Astrologer's view {after:.1f} s after the answer ({view['writer_model']} / "
                f"{view['judge_model']}, writer {view['writer_latency_ms']} ms, judge "
                f"{view['judge_latency_ms']} ms{', cached' if view.get('cached') else ''}):"
            )
            for paragraph in view["paragraphs"]:
                print(f"  {paragraph['text']}")
                if "{" in paragraph["text"]:
                    problems.append(f"{domain}: an unrendered reference in the view")
            words = sum(len(WORD.findall(p["text"])) for p in view["paragraphs"])
            print(f"({words} words; versions {view['input_version']}, {view['checks_version']})")
            spend.settle()
        spend.settle()
        print(f"\nviews shown with the token: {views} of {len(QUESTIONS)}")
        print(f"estimated spend on the token's views: ${spend.spent:.4f}")
    print("\nPROBLEMS: " + ("; ".join(problems) if problems else "none"))
    return 1 if problems else 0


if __name__ == "__main__":
    sys.exit(main())
