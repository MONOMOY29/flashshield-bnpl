"""Deterministic behavioral baseline calculations for UPI recurring-mandate events.

This module computes numerical baseline summaries, safe amount deviations, and
historical debit/cadence statistics from a single self-contained event dict.
It never accesses dataset ground-truth labels and never performs risk scoring
or alert decisions.
"""

from __future__ import annotations

import math
import statistics
from dataclasses import asdict, dataclass
from datetime import UTC, datetime
from typing import Any

CADENCE_EXPECTED_HOURS: dict[str, float] = {
    "daily": 24.0,
    "weekly": 168.0,
    "monthly": 720.0,
    "quarterly": 2160.0,
    "annual": 8760.0,
}

FAILED_STATUSES = frozenset({"failed", "declined", "bounced", "error"})
RETRIED_STATUSES = frozenset({"retried", "retry"})


def _finite_float(value: Any) -> float | None:
    """Return a finite float if valid, otherwise None."""
    if value is None or isinstance(value, bool):
        return None
    try:
        num = float(value)
    except (TypeError, ValueError):
        return None
    return num if math.isfinite(num) else None


def _non_negative_int(value: Any, default: int = 0) -> int:
    """Coerce value to a non-negative int safely."""
    if value is None or isinstance(value, bool):
        return default
    try:
        num = int(value)
    except (TypeError, ValueError):
        return default
    return max(0, num)


def parse_utc_timestamp(raw: Any) -> datetime | None:
    """Parse an ISO-8601 timestamp string into a UTC-aware datetime."""
    if not isinstance(raw, str) or not raw.strip():
        return None
    text = raw.strip()
    if text.endswith("Z"):
        text = text[:-1] + "+00:00"
    try:
        dt = datetime.fromisoformat(text)
    except ValueError:
        return None
    if dt.tzinfo is None:
        return dt.replace(tzinfo=UTC)
    return dt.astimezone(UTC)


@dataclass(frozen=True)
class BaselineSummary:
    """Explainable numerical baseline summary derived from an event and its history."""

    debit_amount: float
    event_baseline_amount: float | None
    effective_baseline_amount: float | None
    effective_baseline_source: str
    missing_baseline_amount: bool
    zero_or_invalid_baseline_amount: bool
    amount_abs_diff: float | None
    amount_rel_deviation: float | None
    amount_to_baseline_ratio: float | None
    history_count: int
    history_mean_amount: float | None
    history_median_amount: float | None
    history_std_amount: float | None
    history_min_amount: float | None
    history_max_amount: float | None
    history_zscore: float | None
    history_failed_count: int
    history_retried_count: int
    history_window_hours: float | None
    history_min_interval_hours: float | None
    cadence_expected_hours: float | None
    cadence_interval_ratio: float | None

    def to_dict(self) -> dict[str, Any]:
        return asdict(self)


def compute_baseline_summary(event: dict[str, Any]) -> BaselineSummary:
    """Compute safe, deterministic baseline statistics for a mandate event."""
    if not isinstance(event, dict):
        raise TypeError("event must be a dictionary")

    debit_amount = _finite_float(event.get("debit_amount"))
    if debit_amount is None or debit_amount <= 0.0:
        raise ValueError("event['debit_amount'] must be a finite number > 0")

    raw_baseline = event.get("baseline_amount")
    parsed_baseline = _finite_float(raw_baseline)
    missing_baseline = raw_baseline is None
    zero_or_invalid_baseline = (not missing_baseline) and (
        parsed_baseline is None or parsed_baseline <= 0.0
    )
    event_baseline = (
        round(parsed_baseline, 6)
        if parsed_baseline is not None and parsed_baseline > 0.0
        else None
    )

    recent_debits = event.get("recent_debits")
    if not isinstance(recent_debits, list):
        recent_debits = []

    hist_amounts: list[float] = []
    hist_timestamps: list[datetime] = []
    failed_count = 0
    retried_count = 0

    for item in recent_debits:
        if not isinstance(item, dict):
            continue
        amt = _finite_float(item.get("debit_amount"))
        if amt is not None and amt > 0.0:
            hist_amounts.append(amt)

        ts = parse_utc_timestamp(item.get("debit_timestamp"))
        if ts is not None:
            hist_timestamps.append(ts)

        status = str(item.get("status", "")).strip().lower()
        if status in FAILED_STATUSES:
            failed_count += 1
        if status in RETRIED_STATUSES or _non_negative_int(item.get("retry_count"), 0) > 0:
            retried_count += 1

    history_count = len(recent_debits)
    history_mean: float | None = None
    history_median: float | None = None
    history_std: float | None = None
    history_min: float | None = None
    history_max: float | None = None
    history_zscore: float | None = None

    if hist_amounts:
        history_mean = round(statistics.fmean(hist_amounts), 6)
        history_median = round(statistics.median(hist_amounts), 6)
        history_min = round(min(hist_amounts), 6)
        history_max = round(max(hist_amounts), 6)
        if len(hist_amounts) >= 2:
            std_val = statistics.pstdev(hist_amounts)
            history_std = round(std_val, 6) if math.isfinite(std_val) else None
            if history_std is not None and history_std > 0.0 and history_mean is not None:
                z = (debit_amount - history_mean) / history_std
                if math.isfinite(z):
                    history_zscore = round(z, 6)
        else:
            history_std = 0.0

    # Determine effective baseline without conflating missing/zero with normal behavior
    if event_baseline is not None:
        effective_baseline = event_baseline
        effective_source = "event_baseline"
    elif history_median is not None and history_median > 0.0:
        effective_baseline = history_median
        effective_source = "history_median"
    else:
        effective_baseline = None
        effective_source = "unavailable"

    if effective_baseline is not None and effective_baseline > 0.0:
        abs_diff = round(debit_amount - effective_baseline, 6)
        rel_dev = round(abs_diff / effective_baseline, 6)
        ratio = round(debit_amount / effective_baseline, 6)
    else:
        abs_diff = None
        rel_dev = None
        ratio = None

    # Timestamp window & minimum interval (include current debit_timestamp when available)
    current_ts = parse_utc_timestamp(event.get("debit_timestamp"))
    all_ts = list(hist_timestamps)
    if current_ts is not None:
        all_ts.append(current_ts)
    all_ts.sort()

    history_window_hours: float | None = None
    history_min_interval_hours: float | None = None
    if len(hist_timestamps) >= 2:
        hist_sorted = sorted(hist_timestamps)
        span = (hist_sorted[-1] - hist_sorted[0]).total_seconds() / 3600.0
        history_window_hours = round(max(0.0, span), 6)

    if len(all_ts) >= 2:
        intervals = [
            (all_ts[idx] - all_ts[idx - 1]).total_seconds() / 3600.0
            for idx in range(1, len(all_ts))
        ]
        if intervals:
            history_min_interval_hours = round(max(0.0, min(intervals)), 6)

    cadence_key = str(event.get("cadence", "")).strip().lower()
    cadence_expected = CADENCE_EXPECTED_HOURS.get(cadence_key)
    cadence_interval_ratio: float | None = None
    if (
        cadence_expected is not None
        and cadence_expected > 0.0
        and history_min_interval_hours is not None
    ):
        cadence_interval_ratio = round(history_min_interval_hours / cadence_expected, 6)

    return BaselineSummary(
        debit_amount=round(debit_amount, 6),
        event_baseline_amount=event_baseline,
        effective_baseline_amount=effective_baseline,
        effective_baseline_source=effective_source,
        missing_baseline_amount=missing_baseline,
        zero_or_invalid_baseline_amount=zero_or_invalid_baseline,
        amount_abs_diff=abs_diff,
        amount_rel_deviation=rel_dev,
        amount_to_baseline_ratio=ratio,
        history_count=history_count,
        history_mean_amount=history_mean,
        history_median_amount=history_median,
        history_std_amount=history_std,
        history_min_amount=history_min,
        history_max_amount=history_max,
        history_zscore=history_zscore,
        history_failed_count=failed_count,
        history_retried_count=retried_count,
        history_window_hours=history_window_hours,
        history_min_interval_hours=history_min_interval_hours,
        cadence_expected_hours=cadence_expected,
        cadence_interval_ratio=cadence_interval_ratio,
    )
