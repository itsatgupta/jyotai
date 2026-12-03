"""NEXT-EXPLAIN-PREVIEW: the explainer's daily usage, its call cap and its daily log line.

Counts real model calls per UTC day (a call is counted when it is sent to the provider,
whatever its outcome; cache hits are counted apart and never against the cap).  At the cap
(``EXPLAINER_DAILY_CALL_CAP``) the explainer sends nothing more until the next UTC day: the
answer is returned without an explanation, exactly as with the explainer off.  An explanation
already in the answer-hash cache is still shown (it costs nothing).

One log line per day, ``explainer_daily``: the day's model calls, cache hits, accepted and
rejected explanations, tokens and the estimated cost at list price.  It is written when the
first explainer activity of a new UTC day arrives (for the day before) and when the process
shuts down (for the day so far, ``reason=shutdown``).  It holds no user data: no question,
birth detail, answer text or token.  A day with no explainer activity writes no line.

The counts are process-local, like the answer cache: a restart (deploy, Render spin-down)
starts them again at zero, so the cap bounds calls per process and day.
"""

import logging
from collections import Counter
from collections.abc import Callable
from concurrent.futures import Future
from dataclasses import asdict, dataclass, field
from datetime import UTC, date, datetime
from threading import Lock
from typing import Final

from astrologer.composition.anthropic_messages import cost_usd
from astrologer.composition.models import CompositionProviderResponse

_LOGGER = logging.getLogger(__name__)
DEFAULT_DAILY_CALL_CAP: Final = 500
_MAX_LATENCIES: Final = 20_000


def _distribution(values: list[int]) -> dict[str, int] | None:
    """n, p50, p95 and max of the day's model-call latencies (nearest rank)."""
    if not values:
        return None
    ordered = sorted(values)
    return {
        "n": len(ordered),
        "p50": ordered[len(ordered) // 2],
        "p95": ordered[min(len(ordered) - 1, int(len(ordered) * 0.95))],
        "max": ordered[-1],
    }


def utc_now() -> datetime:
    return datetime.now(UTC)


@dataclass
class DailyUsage:
    """One UTC day's counts (no user data)."""

    date_utc: date
    counted_since_utc: datetime
    model_calls: int = 0
    cache_hits: int = 0
    accepted: int = 0
    rejected: int = 0
    timeouts: int = 0
    provider_failures: int = 0
    skipped_at_cap: int = 0
    input_tokens: int = 0
    output_tokens: int = 0
    estimated_cost_usd: float = 0.0
    unpriced_calls: int = 0
    # NEXT-EXPLAIN-PREVIEW-02: rejection reason codes and model-call latencies (no user data).
    rejection_reasons: Counter[str] = field(default_factory=Counter)
    _latencies_ms: list[int] = field(default_factory=list, repr=False)
    _cap_logged: bool = field(default=False, repr=False)

    def active(self) -> bool:
        return bool(self.model_calls or self.cache_hits or self.skipped_at_cap)


class ExplainerUsage:
    """Thread-safe daily counters and the daily call cap for one API process."""

    def __init__(
        self,
        *,
        daily_call_cap: int = DEFAULT_DAILY_CALL_CAP,
        price_model: str = "",
        clock: Callable[[], datetime] = utc_now,
    ) -> None:
        if daily_call_cap < 0:
            raise ValueError("daily_call_cap must be zero or more")
        self._cap = daily_call_cap
        self._price_model = price_model
        self._clock = clock
        self._lock = Lock()
        now = clock()
        self._today = DailyUsage(now.date(), now)

    @property
    def daily_call_cap(self) -> int:
        return self._cap

    def try_start_call(self) -> bool:
        """Reserve one model call for today; False (nothing to send) at the cap."""
        with self._lock:
            day = self._roll()
            if day.model_calls >= self._cap:
                day.skipped_at_cap += 1
                if not day._cap_logged:
                    day._cap_logged = True
                    _LOGGER.warning(
                        "explainer_daily_cap_reached date=%s cap=%d", day.date_utc, self._cap
                    )
                return False
            day.model_calls += 1
            return True

    def record_cache_hit(self) -> None:
        with self._lock:
            self._roll().cache_hits += 1

    def record_outcome(
        self, outcome: str, *, reason: str | None = None, latency_ms: int | None = None
    ) -> None:
        """A model call's outcome: accepted, rejected or invalid_schema (both rejected),
        timeout, provider_failed; with the rejection reason code and the call's latency."""
        with self._lock:
            day = self._roll()
            if reason is not None and outcome in {"rejected", "invalid_schema"}:
                day.rejection_reasons[reason] += 1
            if latency_ms is not None and len(day._latencies_ms) < _MAX_LATENCIES:
                day._latencies_ms.append(latency_ms)
            if outcome == "accepted":
                day.accepted += 1
            elif outcome in {"rejected", "invalid_schema"}:
                day.rejected += 1
            elif outcome == "timeout":
                day.timeouts += 1
            elif outcome == "provider_failed":
                day.provider_failures += 1

    def record_completion(self, future: "Future[CompositionProviderResponse]") -> None:
        """Done-callback of a provider call: the provider's own token usage, also for a call
        that finished after the explainer's deadline (the provider bills it)."""
        if future.cancelled() or future.exception() is not None:
            return
        response = future.result()
        with self._lock:
            day = self._roll()
            if response.input_tokens is None or response.output_tokens is None:
                day.unpriced_calls += 1
                return
            day.input_tokens += response.input_tokens
            day.output_tokens += response.output_tokens
            cost = cost_usd(self._price_model, response.input_tokens, response.output_tokens)
            if cost is None:
                day.unpriced_calls += 1
            else:
                day.estimated_cost_usd += cost

    def capped(self) -> bool:
        with self._lock:
            return self._roll().model_calls >= self._cap

    def snapshot(self) -> dict[str, object]:
        """Today's counts (no user data), for ``GET /health/explainer``."""
        with self._lock:
            day = self._roll()
            values = {key: value for key, value in asdict(day).items() if not key.startswith("_")}
            values["rejection_reasons"] = dict(day.rejection_reasons.most_common())
            values["model_latency_ms"] = _distribution(day._latencies_ms)
        values["date_utc"] = day.date_utc.isoformat()
        values["counted_since_utc"] = day.counted_since_utc.isoformat(timespec="seconds")
        values["estimated_cost_usd"] = round(day.estimated_cost_usd, 6)
        values["daily_call_cap"] = self._cap
        values["price_model"] = self._price_model
        return values

    def flush(self, reason: str = "shutdown") -> None:
        """Write today's line now (at shutdown); the counts carry on."""
        with self._lock:
            day = self._roll()
            if day.active():
                self._log(day, reason)

    def _roll(self) -> DailyUsage:
        """Today's counts; on the first activity of a new UTC day, the previous day's line is
        written and the counts start again.  Call with the lock held."""
        now = self._clock()
        if now.date() != self._today.date_utc:
            if self._today.active():
                self._log(self._today, "day_end")
            self._today = DailyUsage(now.date(), now)
        return self._today

    def _log(self, day: DailyUsage, reason: str) -> None:
        _LOGGER.info(
            "explainer_daily date=%s model_calls=%d cache_hits=%d accepted=%d rejected=%d "
            "timeouts=%d provider_failures=%d skipped_at_cap=%d input_tokens=%d "
            "output_tokens=%d estimated_cost_usd=%.6f price_model=%s cap=%d reason=%s",
            day.date_utc.isoformat(),
            day.model_calls,
            day.cache_hits,
            day.accepted,
            day.rejected,
            day.timeouts,
            day.provider_failures,
            day.skipped_at_cap,
            day.input_tokens,
            day.output_tokens,
            day.estimated_cost_usd,
            self._price_model or "unknown",
            self._cap,
            reason,
        )
