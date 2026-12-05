"""The gate runner's budget, replay cache and stratified sample (owner decision, 2026-12-05),
with fake transports: no model is called."""

import json
import sys
from pathlib import Path
from typing import Any

import pytest

sys.path.insert(0, str(Path(__file__).resolve().parent))

import astro_view_gate as gate_module  # noqa: E402

from astrologer.composition.models import (  # noqa: E402
    CompositionProviderRequest,
    CompositionProviderResponse,
)
from astrologer.composition.openai_compatible import LanguageModelTransportError  # noqa: E402

REQUEST = CompositionProviderRequest(
    system_instructions="fixed", user_payload_json='{"INPUT": {"panel": "{fact:lagna_sign}"}}'
)


class Counting:
    def __init__(self, output: str = '{"paragraphs": ["{fact:lagna_sign} rises."]}') -> None:
        self.calls = 0
        self.output = output

    def complete(self, request: CompositionProviderRequest) -> CompositionProviderResponse:
        self.calls += 1
        return CompositionProviderResponse(
            output_json=self.output,
            provider_id="fake",
            model_id="claude-sonnet-5-5",
            input_tokens=5000,  # $0.01 at $2 per million
            output_tokens=1000,  # $0.01 at $10 per million
        )


def test_the_budget_refuses_a_call_before_the_cap_could_be_passed() -> None:
    budget = gate_module.Budget(0.10)
    metered = gate_module._Metered(Counting(), budget, "claude-sonnet-5-5")
    metered.complete(REQUEST)  # held $0.05 (no call seen yet), cost $0.02
    assert budget.spent == pytest.approx(0.02) and budget.in_flight == pytest.approx(0)
    # The next call is held at 1.25 x the costliest so far ($0.025): three more fit, then
    # $0.08 + $0.025 would pass $0.10.
    for _ in range(3):
        metered.complete(REQUEST)
    with pytest.raises(LanguageModelTransportError) as refused:
        metered.complete(REQUEST)
    assert refused.value.category == "budget_reached"
    assert budget.spent == pytest.approx(0.08) and budget.spent <= 0.10
    assert budget.refused == 1 and budget.stopped and not budget.room_for_view()


def test_no_view_starts_without_room_for_a_whole_one() -> None:
    budget = gate_module.Budget(0.10)
    budget.settle_call(budget.reserve_call() or 0.0, 0.02)
    budget.note_view(0.03)
    assert budget.room_for_view()  # 0.02 + max(0.0375, 3 x 0.025) <= 0.10
    budget.settle_call(budget.reserve_call() or 0.0, 0.02)
    assert not budget.room_for_view()  # 0.04 + 0.075 > 0.10
    assert gate_module.Budget(None).room_for_view()


def test_a_failed_call_releases_its_hold() -> None:
    class Failing:
        def complete(self, request: Any) -> Any:
            raise LanguageModelTransportError("provider_http", http_status_code=500)

    budget = gate_module.Budget(1.0)
    with pytest.raises(LanguageModelTransportError):
        gate_module._Metered(Failing(), budget, "claude-sonnet-5-5").complete(REQUEST)
    assert budget.in_flight == 0 and budget.spent == 0 and budget.calls == 0


def test_the_replay_cache_answers_a_repeated_request_without_a_call(tmp_path: Path) -> None:
    gate = gate_module.Gate()
    transport = Counting()
    replay = gate_module._Replay(transport, tmp_path, gate, "claude-sonnet-5-5", {"effort": "low"})
    first = replay.complete(REQUEST)
    second = replay.complete(REQUEST)
    assert transport.calls == 1 and second == first
    assert gate.replayed_calls == 1 and id(second) in gate.replayed
    # Another request, model or setting is another key.
    other = REQUEST.model_copy(update={"user_payload_json": '{"INPUT": {}}'})
    replay.complete(other)
    gate_module._Replay(
        transport, tmp_path, gate, "claude-sonnet-5-5", {"effort": "high"}
    ).complete(REQUEST)
    assert transport.calls == 3
    (stored, *_rest) = sorted(tmp_path.glob("*.json"))
    assert json.loads(stored.read_text())["response"]["output_json"]
    # Nothing but the response is stored (no request text).
    assert all("fixed" not in path.read_text() for path in tmp_path.glob("*.json"))


def test_a_response_holding_a_chart_value_is_not_stored(tmp_path: Path) -> None:
    gate = gate_module.Gate()
    transport = Counting('{"paragraphs": ["Your Lagna is Gemini."]}')
    replay = gate_module._Replay(transport, tmp_path, gate, "claude-sonnet-5-5", {})
    replay.complete(REQUEST)
    replay.complete(REQUEST)
    assert transport.calls == 2 and gate.not_stored == 2 and not list(tmp_path.glob("*.json"))


def test_the_stratified_sample_takes_n_per_domain_and_toggle_for_the_six_domains() -> None:
    gate = gate_module.Gate()
    number = 0
    for domain in (*gate_module.SIX_DOMAINS, "business", "general"):
        for toggle in (False, True):
            for _ in range(7):
                number += 1
                gate.inputs[f"k{number}"] = gate_module.Seen(None, "q", domain, toggle, "d")
    chosen = gate_module.stratified(gate, 5)
    assert len(chosen) == 60 and len(set(chosen)) == 60
    picked = [gate.inputs[key] for key in chosen]
    assert {seen.domain for seen in picked} == set(gate_module.SIX_DOMAINS)
    for domain in gate_module.SIX_DOMAINS:
        for toggle in (False, True):
            assert sum(s.domain == domain and s.include_provisional == toggle for s in picked) == 5
    assert chosen[:5] == ["k1", "k2", "k3", "k4", "k5"]  # benchmark order


def test_after_the_write_step_no_call_is_allowed() -> None:
    budget = gate_module.Budget(None)
    metered = gate_module._Metered(Counting(), budget, "claude-sonnet-5-5")
    metered.complete(REQUEST)
    budget.close()
    with pytest.raises(LanguageModelTransportError):
        metered.complete(REQUEST)
    assert budget.refused == 0 and budget.refused_after_write == 1
