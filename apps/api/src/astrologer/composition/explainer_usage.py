"""The Astrologer's view's daily usage, its call cap and its daily log line.

NEXT-EXPLAIN-PREVIEW built this for the live explainer; NEXT-ASTRO-VIEW-01 counts the
Astrologer's view: each view attempt is one writer call and, when the writer's draft passes the
deterministic checks, one judge call.  Both count against ``EXPLAINER_DAILY_CALL_CAP`` (real
model calls per UTC day); a view is started only with room for both, so at the cap no call is
sent until the next UTC day and answers come with the panel only.  A view served from the cache
costs nothing and never counts.

One log line per day, ``astro_view_daily``: the day's views (attempted, accepted, rejected,
timeouts, provider failures, skipped at the cap, cache hits), writer and judge calls, tokens and
the estimated cost at list price.  Written when the first activity of a new UTC day arrives
(for the day before) and at shutdown (``reason=shutdown``).  It holds no user data: no question,
birth detail, answer or view text, no token.  A day without activity writes no line.

The counts are process-local, like the cache: a restart (deploy, Render spin-down) starts them
again at zero, so the cap bounds calls per process and day.
"""

import logging
from collections import Counter
from collections.abc import Callable
from dataclasses import dataclass, field
from datetime import UTC, date, datetime
from threading import Lock
from typing import Final, Literal

from astrologer.composition.anthropic_messages import cost_usd
from astrologer.composition.models import CompositionProviderResponse

_LOGGER = logging.getLogger(__name__)
DEFAULT_DAILY_CALL_CAP: Final = 500
# A writer call, at most two rewrites (a draft that fails a check is rewritten) and a judge call.
CALLS_PER_VIEW: Final = 4
_MAX_LATENCIES: Final = 20_000

ViewOutcome = Literal["accepted", "rejected", "timeout", "provider_failed"]
CallRole = Literal["writer", "judge"]


def _distribution(values: list[int]) -> dict[str, int] | None:
    """n, p50, p95 and max (nearest rank)."""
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
    views_attempted: int = 0
    views_accepted: int = 0
    views_rejected: int = 0
    timeouts: int = 0
    provider_failures: int = 0
    skipped_at_cap: int = 0
    cache_hits: int = 0
    writer_calls: int = 0
    rewrite_calls: int = 0
    judge_calls: int = 0
    input_tokens: int = 0
    output_tokens: int = 0
    cache_creation_input_tokens: int = 0
    cache_read_input_tokens: int = 0
    estimated_cost_usd: float = 0.0
    unpriced_calls: int = 0
    # Reason codes ("checks:literal_number", "judge:claim_not_in_input"), never text.
    rejection_reasons: Counter[str] = field(default_factory=Counter)
    _writer_ms: list[int] = field(default_factory=list, repr=False)
    _judge_ms: list[int] = field(default_factory=list, repr=False)
    _view_ms: list[int] = field(default_factory=list, repr=False)
    _cap_logged: bool = field(default=False, repr=False)

    @property
    def model_calls(self) -> int:
        return self.writer_calls + self.rewrite_calls + self.judge_calls

    def active(self) -> bool:
        return bool(self.views_attempted or self.cache_hits or self.skipped_at_cap)


def _append(values: list[int], value: int | None) -> None:
    if value is not None and len(values) < _MAX_LATENCIES:
        values.append(value)


class ExplainerUsage:
    """Thread-safe daily counters and the daily call cap for one API process."""

    def __init__(
        self,
        *,
        daily_call_cap: int = DEFAULT_DAILY_CALL_CAP,
        clock: Callable[[], datetime] = utc_now,
    ) -> None:
        if daily_call_cap < 0:
            raise ValueError("daily_call_cap must be zero or more")
        self._cap = daily_call_cap
        self._clock = clock
        self._lock = Lock()
        now = clock()
        self._today = DailyUsage(now.date(), now)

    @property
    def daily_call_cap(self) -> int:
        return self._cap

    def try_start_view(self) -> bool:
        """Reserve today's room for one view (a writer call, at most two rewrites and a judge
        call) and count the writer call; False (nothing is sent) when the cap leaves no room."""
        with self._lock:
            day = self._roll()
            if day.model_calls + CALLS_PER_VIEW > self._cap:
                day.skipped_at_cap += 1
                if not day._cap_logged:
                    day._cap_logged = True
                    _LOGGER.warning(
                        "astro_view_daily_cap_reached date=%s cap=%d", day.date_utc, self._cap
                    )
                return False
            day.views_attempted += 1
            day.writer_calls += 1
            return True

    def record_rewrite_start(self) -> None:
        with self._lock:
            self._roll().rewrite_calls += 1

    def record_judge_start(self) -> None:
        with self._lock:
            self._roll().judge_calls += 1

    def record_cache_hit(self) -> None:
        with self._lock:
            self._roll().cache_hits += 1

    def record_call(
        self, role: CallRole, model: str, response: CompositionProviderResponse, latency_ms: int
    ) -> None:
        """A completed writer or judge call: the provider's own token usage, priced at the
        call's model, and its latency."""
        with self._lock:
            day = self._roll()
            _append(day._writer_ms if role == "writer" else day._judge_ms, latency_ms)
            if response.input_tokens is None or response.output_tokens is None:
                day.unpriced_calls += 1
                return
            day.input_tokens += response.input_tokens
            day.output_tokens += response.output_tokens
            day.cache_creation_input_tokens += response.cache_creation_input_tokens or 0
            day.cache_read_input_tokens += response.cache_read_input_tokens or 0
            cost = cost_usd(
                model,
                response.input_tokens,
                response.output_tokens,
                response.cache_creation_input_tokens,
                response.cache_read_input_tokens,
            )
            if cost is None:
                day.unpriced_calls += 1
            else:
                day.estimated_cost_usd += cost

    def record_view(
        self, outcome: ViewOutcome, *, reason: str | None = None, latency_ms: int | None = None
    ) -> None:
        """A view attempt's outcome, its rejection reason code and its whole latency."""
        with self._lock:
            day = self._roll()
            _append(day._view_ms, latency_ms)
            if outcome == "accepted":
                day.views_accepted += 1
            elif outcome == "rejected":
                day.views_rejected += 1
                if reason is not None:
                    day.rejection_reasons[reason] += 1
            elif outcome == "timeout":
                day.timeouts += 1
            elif outcome == "provider_failed":
                day.provider_failures += 1

    def capped(self) -> bool:
        with self._lock:
            return self._roll().model_calls + CALLS_PER_VIEW > self._cap

    def snapshot(self) -> dict[str, object]:
        """Today's counts (no user data), for ``GET /health/explainer``."""
        with self._lock:
            day = self._roll()
            decided = day.views_accepted + day.views_rejected
            values: dict[str, object] = {
                "date_utc": day.date_utc.isoformat(),
                "counted_since_utc": day.counted_since_utc.isoformat(timespec="seconds"),
                "daily_call_cap": self._cap,
                "views_attempted": day.views_attempted,
                "views_accepted": day.views_accepted,
                "views_rejected": day.views_rejected,
                "acceptance_rate": round(day.views_accepted / decided, 4) if decided else None,
                "timeouts": day.timeouts,
                "provider_failures": day.provider_failures,
                "skipped_at_cap": day.skipped_at_cap,
                "cache_hits": day.cache_hits,
                "writer_calls": day.writer_calls,
                "rewrite_calls": day.rewrite_calls,
                "judge_calls": day.judge_calls,
                "model_calls": day.model_calls,
                "input_tokens": day.input_tokens,
                "output_tokens": day.output_tokens,
                "cache_creation_input_tokens": day.cache_creation_input_tokens,
                "cache_read_input_tokens": day.cache_read_input_tokens,
                "estimated_cost_usd": round(day.estimated_cost_usd, 6),
                "cost_per_attempted_view_usd": (
                    round(day.estimated_cost_usd / day.views_attempted, 6)
                    if day.views_attempted
                    else None
                ),
                "unpriced_calls": day.unpriced_calls,
                "rejection_reasons": dict(day.rejection_reasons.most_common()),
                "latency_ms": {
                    "writer": _distribution(day._writer_ms),
                    "judge": _distribution(day._judge_ms),
                    "view": _distribution(day._view_ms),
                },
            }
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
            "astro_view_daily date=%s views_attempted=%d accepted=%d rejected=%d timeouts=%d "
            "provider_failures=%d skipped_at_cap=%d cache_hits=%d writer_calls=%d rewrite_calls=%d "
            "judge_calls=%d "
            "input_tokens=%d output_tokens=%d estimated_cost_usd=%.6f cap=%d reason=%s",
            day.date_utc.isoformat(),
            day.views_attempted,
            day.views_accepted,
            day.views_rejected,
            day.timeouts,
            day.provider_failures,
            day.skipped_at_cap,
            day.cache_hits,
            day.writer_calls,
            day.rewrite_calls,
            day.judge_calls,
            day.input_tokens,
            day.output_tokens,
            day.estimated_cost_usd,
            self._cap,
            reason,
        )
