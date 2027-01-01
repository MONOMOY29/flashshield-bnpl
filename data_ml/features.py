"""Deterministic feature extraction for UPI recurring-mandate events.

Converts a single self-contained mandate event (matching ``MandateEventInput``)
into a documented, leak-free feature dictionary. Does not perform risk scoring
or alert decisions.
"""

from __future__ import annotations

from dataclasses import asdict, dataclass
from typing import Any

from data_ml.baseline import compute_baseline_summary, parse_utc_timestamp

LEAKAGE_KEYS: frozenset[str] = frozenset(
    {
        "label",
        "expected_tier",
        "restraint_expected",
        "split",
        "scenario_id",
        "scenario_category",
        "notes",
        "record_id",
    }
)


@dataclass(frozen=True)
class FeatureSpec:
    """Documentation entry describing one feature in the M2 feature contract."""

    name: str
    dtype: str
    meaning: str
    calculation: str
    missing_behavior: str
    higher_means_more_deviation: bool | None


FEATURE_CONTRACT: tuple[FeatureSpec, ...] = (
    FeatureSpec(
        "debit_amount",
        "float",
        "Current recurring debit amount in INR.",
        "float(event['debit_amount'])",
        "Required > 0; raises ValueError if missing or invalid.",
        None,
    ),
    FeatureSpec(
        "baseline_amount",
        "float | None",
        "Event-declared historical baseline amount in INR.",
        "event['baseline_amount'] when finite > 0",
        "None if missing, <= 0, or non-finite.",
        None,
    ),
    FeatureSpec(
        "effective_baseline_amount",
        "float | None",
        "Reference baseline used for deviation calculations.",
        "baseline_amount if valid > 0, else median(recent_debits amounts)",
        "None if neither event baseline nor valid history amounts exist.",
        None,
    ),
    FeatureSpec(
        "effective_baseline_source",
        "str",
        "Provenance of effective_baseline_amount.",
        "'event_baseline' | 'history_median' | 'unavailable'",
        "'unavailable' when no positive finite baseline exists.",
        None,
    ),
    FeatureSpec(
        "amount_abs_diff",
        "float | None",
        "Signed difference between current debit and effective baseline.",
        "debit_amount - effective_baseline_amount",
        "None when effective_baseline_amount is unavailable.",
        True,
    ),
    FeatureSpec(
        "amount_rel_deviation",
        "float | None",
        "Relative fractional change from effective baseline.",
        "(debit_amount - effective_baseline_amount) / effective_baseline_amount",
        "None when effective_baseline_amount is unavailable.",
        True,
    ),
    FeatureSpec(
        "amount_to_baseline_ratio",
        "float | None",
        "Ratio of current debit to effective baseline.",
        "debit_amount / effective_baseline_amount",
        "None when effective_baseline_amount is unavailable.",
        True,
    ),
    FeatureSpec(
        "history_zscore",
        "float | None",
        "Standardized deviation vs recent_debits mean.",
        "(debit_amount - history_mean_amount) / history_std_amount",
        "None when < 2 valid history amounts or history_std_amount == 0.",
        True,
    ),
    FeatureSpec(
        "cadence_expected_hours",
        "float | None",
        "Expected interval in hours for declared mandate cadence.",
        "Lookup from daily=24, weekly=168, monthly=720, quarterly=2160, annual=8760",
        "None if cadence is missing or unrecognized.",
        None,
    ),
    FeatureSpec(
        "debits_last_24h",
        "int",
        "Number of debits observed in the last 24 hours.",
        "max(0, int(event.get('debits_last_24h', 1)))",
        "Defaults to 1 if omitted (matching MandateEventInput default).",
        True,
    ),
    FeatureSpec(
        "retry_count",
        "int",
        "Number of debit retries reported on the event.",
        "max(0, int(event.get('retry_count', 0)))",
        "Defaults to 0 if omitted.",
        True,
    ),
    FeatureSpec(
        "is_multiple_debits_24h",
        "bool",
        "Whether >= 2 debits occurred in the last 24h.",
        "debits_last_24h >= 2",
        "False when debits_last_24h < 2.",
        True,
    ),
    FeatureSpec(
        "is_cadence_burst",
        "bool",
        "Whether 24h count >= 3 or min observed interval is < 25% of expected cadence.",
        "debits_last_24h >= 3 or (cadence_interval_ratio is not None and cadence_interval_ratio < 0.25)",
        "Uses debits_last_24h >= 3 alone when interval ratio is unavailable.",
        True,
    ),
    FeatureSpec(
        "has_retry_burst",
        "bool",
        "Whether event or recent history shows repeated retries.",
        "retry_count >= 3 or history_retried_count >= 2",
        "False if retries are absent.",
        True,
    ),
    FeatureSpec(
        "is_off_peak_hour_utc",
        "bool | None",
        "Whether debit_timestamp falls in 00:00–04:59 UTC.",
        "0 <= debit_timestamp_utc.hour < 5",
        "None when debit_timestamp is missing or unparseable.",
        True,
    ),
    FeatureSpec(
        "history_min_interval_hours",
        "float | None",
        "Shortest observed interval in hours across recent_debits and current debit.",
        "min(delta_hours between sorted timestamps)",
        "None when fewer than 2 valid timestamps exist.",
        False,
    ),
    FeatureSpec(
        "cadence_interval_ratio",
        "float | None",
        "Shortest observed interval relative to declared cadence.",
        "history_min_interval_hours / cadence_expected_hours",
        "None when either interval or expected cadence is unavailable.",
        False,
    ),
    FeatureSpec(
        "payee_metadata_changed",
        "bool",
        "Whether payee metadata changed prior to this debit.",
        "bool(event.get('payee_metadata_changed', False))",
        "Defaults to False if omitted.",
        True,
    ),
    FeatureSpec(
        "merchant_verified_benign",
        "bool",
        "Counter-evidence flag: merchant is in verified benign registry.",
        "bool(event.get('merchant_verified_benign', False))",
        "Defaults to False if omitted.",
        False,
    ),
    FeatureSpec(
        "prior_user_notice",
        "bool",
        "Counter-evidence flag: pre-debit user notification recorded.",
        "bool(event.get('prior_user_notice', False))",
        "Defaults to False if omitted.",
        False,
    ),
    FeatureSpec(
        "shared_payee_count",
        "int",
        "Number of shared downstream payee identifiers.",
        "len(event.get('shared_payees') or [])",
        "0 when absent or empty.",
        True,
    ),
    FeatureSpec(
        "linked_url_count",
        "int",
        "Number of suspicious linked URLs.",
        "len(event.get('linked_urls') or [])",
        "0 when absent or empty.",
        True,
    ),
    FeatureSpec(
        "related_mandate_count",
        "int",
        "Number of related mandate identifiers.",
        "len(event.get('related_mandates') or [])",
        "0 when absent or empty.",
        True,
    ),
    FeatureSpec(
        "total_entity_link_count",
        "int",
        "Sum of shared_payee_count, linked_url_count, and related_mandate_count.",
        "shared_payee_count + linked_url_count + related_mandate_count",
        "0 when all entity link lists are empty.",
        True,
    ),
    FeatureSpec(
        "has_entity_links",
        "bool",
        "Whether any cross-entity link indicator is present.",
        "total_entity_link_count > 0",
        "False when no entity links exist.",
        True,
    ),
    FeatureSpec(
        "recent_debit_count",
        "int",
        "Number of historical items in recent_debits.",
        "len(event.get('recent_debits') or [])",
        "0 when absent or empty.",
        None,
    ),
    FeatureSpec(
        "history_mean_amount",
        "float | None",
        "Mean amount across valid recent_debits entries.",
        "mean(valid recent_debits debit_amount)",
        "None when no valid history amounts exist.",
        None,
    ),
    FeatureSpec(
        "history_median_amount",
        "float | None",
        "Median amount across valid recent_debits entries.",
        "median(valid recent_debits debit_amount)",
        "None when no valid history amounts exist.",
        None,
    ),
    FeatureSpec(
        "history_std_amount",
        "float | None",
        "Population standard deviation of recent_debits amounts.",
        "pstdev(valid recent_debits debit_amount)",
        "0.0 for single entry; None when no valid history amounts exist.",
        None,
    ),
    FeatureSpec(
        "history_min_amount",
        "float | None",
        "Minimum amount in recent_debits.",
        "min(valid recent_debits debit_amount)",
        "None when no valid history amounts exist.",
        None,
    ),
    FeatureSpec(
        "history_max_amount",
        "float | None",
        "Maximum amount in recent_debits.",
        "max(valid recent_debits debit_amount)",
        "None when no valid history amounts exist.",
        None,
    ),
    FeatureSpec(
        "history_failed_count",
        "int",
        "Count of failed/declined entries in recent_debits.",
        "count(status in {'failed','declined','bounced','error'})",
        "0 when absent or none failed.",
        True,
    ),
    FeatureSpec(
        "history_retried_count",
        "int",
        "Count of retried entries in recent_debits.",
        "count(status in {'retried','retry'} or retry_count > 0)",
        "0 when absent or none retried.",
        True,
    ),
    FeatureSpec(
        "history_window_hours",
        "float | None",
        "Time span in hours covered by recent_debits timestamps.",
        "(max(hist_ts) - min(hist_ts)) in hours",
        "None when fewer than 2 valid timestamps exist in recent_debits.",
        None,
    ),
    FeatureSpec(
        "missing_baseline_amount",
        "bool",
        "True when event baseline_amount is None.",
        "event.get('baseline_amount') is None",
        "Always boolean.",
        None,
    ),
    FeatureSpec(
        "zero_or_invalid_baseline_amount",
        "bool",
        "True when event baseline_amount is supplied as <= 0 or non-numeric/non-finite.",
        "baseline_amount is not None and (not finite or baseline_amount <= 0)",
        "Always boolean.",
        None,
    ),
    FeatureSpec(
        "missing_utr_number",
        "bool",
        "True when utr_number is None or blank.",
        "not str(event.get('utr_number') or '').strip()",
        "Always boolean.",
        None,
    ),
    FeatureSpec(
        "missing_merchant_vpa",
        "bool",
        "True when merchant_vpa is None or blank.",
        "not str(event.get('merchant_vpa') or '').strip()",
        "Always boolean.",
        None,
    ),
    FeatureSpec(
        "missing_debit_timestamp",
        "bool",
        "True when debit_timestamp is missing or unparseable.",
        "parse_utc_timestamp(event.get('debit_timestamp')) is None",
        "Always boolean.",
        None,
    ),
    FeatureSpec(
        "insufficient_history",
        "bool",
        "True when fewer than 2 recent_debits entries are available.",
        "recent_debit_count < 2",
        "Always boolean.",
        None,
    ),
    FeatureSpec(
        "missing_metadata_count",
        "int",
        "Total count of missing baseline, UTR, VPA, and timestamp signals.",
        "sum([missing_baseline_amount or zero_or_invalid_baseline_amount, missing_utr_number, missing_merchant_vpa, missing_debit_timestamp])",
        "Always >= 0.",
        None,
    ),
)

FEATURE_NAMES: tuple[str, ...] = tuple(spec.name for spec in FEATURE_CONTRACT)


def _safe_str_list_len(value: Any) -> int:
    if not isinstance(value, list):
        return 0
    return sum(1 for item in value if isinstance(item, str) and item.strip())


def _safe_nonneg_int(value: Any, default: int) -> int:
    if value is None or isinstance(value, bool):
        return default
    try:
        return max(0, int(value))
    except (TypeError, ValueError):
        return default


def get_feature_contract() -> list[dict[str, Any]]:
    """Return the documented feature contract as plain dictionaries."""
    return [asdict(spec) for spec in FEATURE_CONTRACT]


def extract_features(event: dict[str, Any]) -> dict[str, Any]:
    """Extract deterministic, leak-free numerical and categorical features from an event.

    Receives the raw event dict itself (not the outer synthetic dataset wrapper).
    """
    if not isinstance(event, dict):
        raise TypeError("event must be a dictionary")
    if isinstance(event.get("event"), dict) and any(k in event for k in LEAKAGE_KEYS):
        raise ValueError("extract_features expects the inner event dict, not the dataset wrapper")

    # Strip any accidental leakage keys before processing; scenario_tag is also never read.
    clean_event = {k: v for k, v in event.items() if k not in LEAKAGE_KEYS and k != "scenario_tag"}

    baseline = compute_baseline_summary(clean_event)

    debits_last_24h = _safe_nonneg_int(clean_event.get("debits_last_24h"), 1)
    retry_count = _safe_nonneg_int(clean_event.get("retry_count"), 0)

    current_ts = parse_utc_timestamp(clean_event.get("debit_timestamp"))
    is_off_peak_hour_utc: bool | None = (0 <= current_ts.hour < 5) if current_ts is not None else None

    is_multiple_debits_24h = debits_last_24h >= 2
    is_cadence_burst = debits_last_24h >= 3 or (
        baseline.cadence_interval_ratio is not None and baseline.cadence_interval_ratio < 0.25
    )
    has_retry_burst = retry_count >= 3 or baseline.history_retried_count >= 2

    shared_payee_count = _safe_str_list_len(clean_event.get("shared_payees"))
    linked_url_count = _safe_str_list_len(clean_event.get("linked_urls"))
    related_mandate_count = _safe_str_list_len(clean_event.get("related_mandates"))
    total_entity_link_count = shared_payee_count + linked_url_count + related_mandate_count

    missing_utr = not str(clean_event.get("utr_number") or "").strip()
    missing_vpa = not str(clean_event.get("merchant_vpa") or "").strip()
    missing_ts = current_ts is None
    insufficient_history = baseline.history_count < 2
    missing_metadata_count = (
        int(baseline.missing_baseline_amount or baseline.zero_or_invalid_baseline_amount)
        + int(missing_utr)
        + int(missing_vpa)
        + int(missing_ts)
    )

    return {
        "debit_amount": baseline.debit_amount,
        "baseline_amount": baseline.event_baseline_amount,
        "effective_baseline_amount": baseline.effective_baseline_amount,
        "effective_baseline_source": baseline.effective_baseline_source,
        "amount_abs_diff": baseline.amount_abs_diff,
        "amount_rel_deviation": baseline.amount_rel_deviation,
        "amount_to_baseline_ratio": baseline.amount_to_baseline_ratio,
        "history_zscore": baseline.history_zscore,
        "cadence_expected_hours": baseline.cadence_expected_hours,
        "debits_last_24h": debits_last_24h,
        "retry_count": retry_count,
        "is_multiple_debits_24h": is_multiple_debits_24h,
        "is_cadence_burst": is_cadence_burst,
        "has_retry_burst": has_retry_burst,
        "is_off_peak_hour_utc": is_off_peak_hour_utc,
        "history_min_interval_hours": baseline.history_min_interval_hours,
        "cadence_interval_ratio": baseline.cadence_interval_ratio,
        "payee_metadata_changed": bool(clean_event.get("payee_metadata_changed", False)),
        "merchant_verified_benign": bool(clean_event.get("merchant_verified_benign", False)),
        "prior_user_notice": bool(clean_event.get("prior_user_notice", False)),
        "shared_payee_count": shared_payee_count,
        "linked_url_count": linked_url_count,
        "related_mandate_count": related_mandate_count,
        "total_entity_link_count": total_entity_link_count,
        "has_entity_links": total_entity_link_count > 0,
        "recent_debit_count": baseline.history_count,
        "history_mean_amount": baseline.history_mean_amount,
        "history_median_amount": baseline.history_median_amount,
        "history_std_amount": baseline.history_std_amount,
        "history_min_amount": baseline.history_min_amount,
        "history_max_amount": baseline.history_max_amount,
        "history_failed_count": baseline.history_failed_count,
        "history_retried_count": baseline.history_retried_count,
        "history_window_hours": baseline.history_window_hours,
        "missing_baseline_amount": baseline.missing_baseline_amount,
        "zero_or_invalid_baseline_amount": baseline.zero_or_invalid_baseline_amount,
        "missing_utr_number": missing_utr,
        "missing_merchant_vpa": missing_vpa,
        "missing_debit_timestamp": missing_ts,
        "insufficient_history": insufficient_history,
        "missing_metadata_count": missing_metadata_count,
    }
