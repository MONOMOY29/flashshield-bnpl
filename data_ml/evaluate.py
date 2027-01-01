"""Reproducible evaluation and candidate model benchmark for FlashShield (M5).

Evaluates the M3/M4 rules+graph detector on a held-out split of the M1 synthetic
dataset and compares it against an independent candidate anomaly detector
(Isolation Forest fit exclusively on the training split, with missing-value
imputation, scaling, and classification threshold derived solely from training data).

Strict isolation guarantees:
- The rules detector and candidate feature extractor receive only ``record["event"]``.
- Ground-truth labels, ``expected_tier``, ``scenario_id``, ``scenario_category``,
  and ``split`` are never exposed to the detectors or used as features.
- Held-out test labels are never used for model fitting or threshold selection.
"""

from __future__ import annotations

import argparse
import hashlib
import json
import math
import statistics
import time
from collections import Counter
from pathlib import Path
from typing import Any

from data_ml.detect import score_mandate_event
from data_ml.features import FEATURE_NAMES, extract_features
from data_ml.synthetic import DEFAULT_OUTPUT_PATH, SCENARIO_CATEGORIES

DEFAULT_REPORT_DIR = Path(__file__).resolve().parent / "reports"
DEFAULT_JSON_REPORT_PATH = DEFAULT_REPORT_DIR / "benchmark_m5_v1.json"
DEFAULT_MD_REPORT_PATH = DEFAULT_REPORT_DIR / "benchmark_m5_v1.md"

DECISION_TIERS: tuple[str, ...] = ("normal", "review", "high_priority_review")

# Explicitly selected numeric & boolean features from M2 FEATURE_CONTRACT.
# Excludes string/categorical fields (effective_baseline_source) and any merchant/mandate IDs.
CANDIDATE_NUMERIC_FEATURES: tuple[str, ...] = (
    "debit_amount",
    "baseline_amount",
    "effective_baseline_amount",
    "amount_abs_diff",
    "amount_rel_deviation",
    "amount_to_baseline_ratio",
    "history_zscore",
    "cadence_expected_hours",
    "debits_last_24h",
    "retry_count",
    "is_multiple_debits_24h",
    "is_cadence_burst",
    "has_retry_burst",
    "is_off_peak_hour_utc",
    "history_min_interval_hours",
    "cadence_interval_ratio",
    "payee_metadata_changed",
    "merchant_verified_benign",
    "prior_user_notice",
    "shared_payee_count",
    "linked_url_count",
    "related_mandate_count",
    "total_entity_link_count",
    "has_entity_links",
    "recent_debit_count",
    "history_mean_amount",
    "history_median_amount",
    "history_std_amount",
    "history_min_amount",
    "history_max_amount",
    "history_failed_count",
    "history_retried_count",
    "history_window_hours",
    "missing_baseline_amount",
    "zero_or_invalid_baseline_amount",
    "missing_utr_number",
    "missing_merchant_vpa",
    "missing_debit_timestamp",
    "insufficient_history",
    "missing_metadata_count",
)


def _round_finite(value: float | None, digits: int = 4) -> float | None:
    if value is None:
        return None
    if not math.isfinite(value):
        raise ValueError(f"Non-finite metric value encountered: {value}")
    return round(float(value), digits)


def load_and_validate_dataset(dataset_path: Path = DEFAULT_OUTPUT_PATH) -> tuple[list[dict[str, Any]], dict[str, Any]]:
    """Load JSONL dataset, validate required fields, and compute integrity stats."""
    path = Path(dataset_path)
    if not path.exists():
        raise FileNotFoundError(f"Dataset not found: {path}")

    raw_bytes = path.read_bytes()
    if not raw_bytes.strip():
        raise ValueError(f"Dataset file is empty: {path}")

    checksum = hashlib.sha256(raw_bytes).hexdigest()
    records: list[dict[str, Any]] = []
    required_outer = {"record_id", "scenario_category", "label", "expected_tier", "split", "event"}

    for line_no, line in enumerate(raw_bytes.decode("utf-8").splitlines(), start=1):
        stripped = line.strip()
        if not stripped:
            continue
        try:
            rec = json.loads(stripped)
        except json.JSONDecodeError as exc:
            raise ValueError(f"Malformed JSON on line {line_no} of {path}: {exc}") from exc
        if not isinstance(rec, dict) or not required_outer.issubset(rec.keys()):
            missing = sorted(required_outer - (set(rec.keys()) if isinstance(rec, dict) else set()))
            raise ValueError(f"Record on line {line_no} missing required keys: {missing}")
        if rec["label"] not in {"benign", "suspicious"}:
            raise ValueError(f"Invalid label on line {line_no}: {rec['label']}")
        if rec["split"] not in {"train", "test"}:
            raise ValueError(f"Invalid split on line {line_no}: {rec['split']}")
        if not isinstance(rec["event"], dict):
            raise ValueError(f"Record event on line {line_no} must be a dict")
        records.append(rec)

    if not records:
        raise ValueError(f"No records parsed from {path}")

    record_ids = [r["record_id"] for r in records]
    mandate_ids = [r["event"].get("mandate_id") for r in records]

    split_summary: dict[str, Any] = {}
    for sp in ("train", "test"):
        sub = [r for r in records if r["split"] == sp]
        split_summary[sp] = {
            "count": len(sub),
            "labels": dict(sorted(Counter(r["label"] for r in sub).items())),
            "categories": dict(sorted(Counter(r["scenario_category"] for r in sub).items())),
            "expected_tiers": dict(sorted(Counter(r["expected_tier"] for r in sub).items())),
        }

    def _event_signature(ev: dict[str, Any]) -> tuple[Any, ...]:
        return (
            ev.get("merchant_id"),
            ev.get("debit_amount"),
            ev.get("baseline_amount"),
            ev.get("cadence"),
            ev.get("debits_last_24h"),
            ev.get("retry_count"),
            tuple(ev.get("shared_payees") or []),
            tuple(ev.get("linked_urls") or []),
        )

    train_sigs = {_event_signature(r["event"]) for r in records if r["split"] == "train"}
    test_sigs = {_event_signature(r["event"]) for r in records if r["split"] == "test"}

    integrity = {
        "dataset_path": str(path),
        "dataset_version": path.stem,
        "sha256": checksum,
        "total_records": len(records),
        "unique_record_ids": len(set(record_ids)) == len(records),
        "unique_mandate_ids": len(set(mandate_ids)) == len(records),
        "train_test_signature_overlap": len(train_sigs & test_sigs),
        "splits": split_summary,
    }
    return records, integrity


def compute_confusion_and_metrics(
    y_true: list[int],
    y_pred: list[int],
) -> dict[str, Any]:
    """Compute binary confusion matrix and classification metrics with zero-denominator safety."""
    if len(y_true) != len(y_pred):
        raise ValueError("y_true and y_pred must have equal length")

    tp = sum(1 for yt, yp in zip(y_true, y_pred) if yt == 1 and yp == 1)
    fp = sum(1 for yt, yp in zip(y_true, y_pred) if yt == 0 and yp == 1)
    tn = sum(1 for yt, yp in zip(y_true, y_pred) if yt == 0 and yp == 0)
    fn = sum(1 for yt, yp in zip(y_true, y_pred) if yt == 1 and yp == 0)
    total = len(y_true)

    undefined: list[str] = []

    def _safe_div(num: float, den: float, name: str) -> float:
        if den == 0:
            undefined.append(name)
            return 0.0
        return num / den

    precision = _safe_div(tp, tp + fp, "precision")
    recall = _safe_div(tp, tp + fn, "recall")
    f1 = _safe_div(2.0 * precision * recall, precision + recall, "f1")
    specificity = _safe_div(tn, tn + fp, "specificity")
    fpr = _safe_div(fp, fp + tn, "fpr")
    accuracy = _safe_div(tp + tn, total, "accuracy")
    balanced_accuracy = 0.5 * (recall + specificity)

    return {
        "total": total,
        "positive_count": tp + fn,
        "negative_count": tn + fp,
        "confusion_matrix": {"tp": tp, "fp": fp, "tn": tn, "fn": fn},
        "precision": _round_finite(precision),
        "recall": _round_finite(recall),
        "f1": _round_finite(f1),
        "specificity": _round_finite(specificity),
        "false_positive_rate": _round_finite(fpr),
        "accuracy": _round_finite(accuracy),
        "balanced_accuracy": _round_finite(balanced_accuracy),
        "undefined_metrics": sorted(set(undefined)),
    }


def compute_roc_auc(y_true: list[int], y_scores: list[float]) -> float | None:
    """Compute tie-aware ROC-AUC using average ranks (Mann-Whitney U statistic).

    Positive class is 1 ('suspicious'). Returns None if either class has zero samples.
    """
    if len(y_true) != len(y_scores):
        raise ValueError("y_true and y_scores must have equal length")
    n_pos = sum(1 for y in y_true if y == 1)
    n_neg = sum(1 for y in y_true if y == 0)
    if n_pos == 0 or n_neg == 0:
        return None

    # Sort ascending by score, assign average 1-based ranks for ties
    indexed = sorted(enumerate(y_scores), key=lambda pair: pair[1])
    ranks = [0.0] * len(y_scores)
    i = 0
    while i < len(indexed):
        j = i + 1
        while j < len(indexed) and indexed[j][1] == indexed[i][1]:
            j += 1
        avg_rank = (i + 1 + j) / 2.0
        for k in range(i, j):
            ranks[indexed[k][0]] = avg_rank
        i = j

    pos_rank_sum = sum(ranks[idx] for idx, y in enumerate(y_true) if y == 1)
    u_stat = pos_rank_sum - (n_pos * (n_pos + 1)) / 2.0
    return _round_finite(u_stat / (n_pos * n_neg))


def compute_average_precision(y_true: list[int], y_scores: list[float]) -> float | None:
    """Compute exact step-function Average Precision (AP) grouped by distinct scores.

    Positive class is 1 ('suspicious'). Groups tied scores into a single threshold step:
    AP = sum_k (R_k - R_{k-1}) * P_k where thresholds k are sorted descending.
    Returns None if positive count is zero.
    """
    if len(y_true) != len(y_scores):
        raise ValueError("y_true and y_scores must have equal length")
    n_pos = sum(1 for y in y_true if y == 1)
    if n_pos == 0:
        return None

    paired = sorted(zip(y_scores, y_true), key=lambda pair: pair[0], reverse=True)
    tp_cum = 0
    fp_cum = 0
    prev_recall = 0.0
    ap = 0.0

    i = 0
    while i < len(paired):
        score = paired[i][0]
        while i < len(paired) and paired[i][0] == score:
            if paired[i][1] == 1:
                tp_cum += 1
            else:
                fp_cum += 1
            i += 1
        recall = tp_cum / n_pos
        precision = tp_cum / (tp_cum + fp_cum)
        ap += (recall - prev_recall) * precision
        prev_recall = recall

    return _round_finite(ap)


def _latency_summary(latencies_ms: list[float], total_ms: float) -> dict[str, Any]:
    if not latencies_ms:
        return {"count": 0, "mean_ms": 0.0, "median_ms": 0.0, "p95_ms": 0.0, "total_ms": 0.0}
    sorted_vals = sorted(latencies_ms)
    p95_idx = min(len(sorted_vals) - 1, int(math.ceil(0.95 * len(sorted_vals))) - 1)
    return {
        "count": len(sorted_vals),
        "mean_ms": _round_finite(statistics.fmean(sorted_vals), 4),
        "median_ms": _round_finite(statistics.median(sorted_vals), 4),
        "p95_ms": _round_finite(sorted_vals[p95_idx], 4),
        "total_ms": _round_finite(total_ms, 4),
    }


def _vectorize_events(
    events: list[dict[str, Any]],
    train_medians: list[float] | None = None,
) -> tuple[list[list[float]], list[float]]:
    """Extract fixed numeric feature matrix using M2 extract_features only.

    When ``train_medians`` is None (fitting on training split), computes per-column
    medians from non-None finite values in ``events`` (fallback 0.0).
    """
    raw_rows: list[list[float | None]] = []
    for ev in events:
        feat = extract_features(ev)
        # Ensure we verify feature contract cleanly without reading leakage keys
        row: list[float | None] = []
        for fname in CANDIDATE_NUMERIC_FEATURES:
            val = feat.get(fname)
            if val is None:
                row.append(None)
            elif isinstance(val, bool):
                row.append(1.0 if val else 0.0)
            else:
                num = float(val)
                row.append(num if math.isfinite(num) else None)
        raw_rows.append(row)

    n_cols = len(CANDIDATE_NUMERIC_FEATURES)
    if train_medians is None:
        medians: list[float] = []
        for col_idx in range(n_cols):
            col_vals = [r[col_idx] for r in raw_rows if r[col_idx] is not None]
            medians.append(float(statistics.median(col_vals)) if col_vals else 0.0)
    else:
        medians = list(train_medians)

    matrix: list[list[float]] = [
        [medians[c] if r[c] is None else float(r[c]) for c in range(n_cols)]
        for r in raw_rows
    ]
    return matrix, medians


def _select_train_threshold(y_train: list[int], train_scores: list[float]) -> tuple[float, dict[str, Any]]:
    """Select binary threshold strictly on training split by maximizing F1."""
    unique_scores = sorted(set(train_scores))
    if not unique_scores:
        return 0.0, {"strategy": "train_f1_max", "train_f1": 0.0}

    best_thr = unique_scores[0]
    best_f1 = -1.0
    for thr in unique_scores:
        preds = [1 if s >= thr else 0 for s in train_scores]
        m = compute_confusion_and_metrics(y_train, preds)
        f1 = float(m["f1"] or 0.0)
        if f1 > best_f1:
            best_f1 = f1
            best_thr = float(thr)

    return float(best_thr), {
        "strategy": "train_max_f1_over_unsupervised_anomaly_scores",
        "selected_threshold": _round_finite(best_thr, 6),
        "train_f1_at_threshold": _round_finite(best_f1, 4),
    }


def _run_candidate_isolation_forest(
    train_records: list[dict[str, Any]],
    eval_records: list[dict[str, Any]],
    *,
    random_state: int = 42,
) -> dict[str, Any]:
    """Fit IsolationForest exclusively on train_records and evaluate on eval_records."""
    from sklearn.ensemble import IsolationForest
    from sklearn.preprocessing import StandardScaler

    train_events = [dict(r["event"]) for r in train_records]
    eval_events = [dict(r["event"]) for r in eval_records]

    X_train_raw, train_medians = _vectorize_events(train_events, train_medians=None)
    X_eval_raw, _ = _vectorize_events(eval_events, train_medians=train_medians)

    scaler = StandardScaler()
    X_train = scaler.fit_transform(X_train_raw)
    X_eval = scaler.transform(X_eval_raw)

    model = IsolationForest(
        n_estimators=200,
        contamination="auto",
        random_state=random_state,
    )
    # Unsupervised fit on training features only (no labels passed)
    model.fit(X_train)

    # Higher score => more anomalous (-decision_function)
    train_scores = [float(-s) for s in model.decision_function(X_train)]
    y_train = [1 if r["label"] == "suspicious" else 0 for r in train_records]
    threshold, threshold_meta = _select_train_threshold(y_train, train_scores)

    eval_scores: list[float] = []
    latencies_ms: list[float] = []
    total_t0 = time.perf_counter_ns()
    for vec in X_eval:
        t0 = time.perf_counter_ns()
        score = float(-model.decision_function([vec])[0])
        t1 = time.perf_counter_ns()
        eval_scores.append(score)
        latencies_ms.append((t1 - t0) / 1_000_000.0)
    total_ms = (time.perf_counter_ns() - total_t0) / 1_000_000.0

    y_eval = [1 if r["label"] == "suspicious" else 0 for r in eval_records]
    y_pred = [1 if s >= threshold else 0 for s in eval_scores]

    cls_metrics = compute_confusion_and_metrics(y_eval, y_pred)
    roc_auc = compute_roc_auc(y_eval, eval_scores)
    avg_precision = compute_average_precision(y_eval, eval_scores)

    return {
        "model_name": "sklearn.ensemble.IsolationForest",
        "parameters": {
            "n_estimators": 200,
            "contamination": "auto",
            "random_state": random_state,
            "num_features": len(CANDIDATE_NUMERIC_FEATURES),
            "feature_names": list(CANDIDATE_NUMERIC_FEATURES),
            "missing_value_strategy": "train_split_median_imputation_with_M2_missingness_flags_and_StandardScaler",
        },
        "threshold_selection": threshold_meta,
        "classification": cls_metrics,
        "ranking": {
            "positive_class": "suspicious",
            "roc_auc": roc_auc,
            "average_precision": avg_precision,
        },
        "latency": _latency_summary(latencies_ms, total_ms),
        "per_record_scores": [
            {
                "record_id": r["record_id"],
                "scenario_category": r["scenario_category"],
                "label": r["label"],
                "anomaly_score": _round_finite(sc, 6),
                "predicted_suspicious": bool(yp),
            }
            for r, sc, yp in zip(eval_records, eval_scores, y_pred)
        ],
    }


def evaluate_detector(
    dataset_path: Path = DEFAULT_OUTPUT_PATH,
    *,
    split: str = "test",
    random_state: int = 42,
) -> dict[str, Any]:
    """Evaluate M3/M4 rules detector and candidate Isolation Forest on ``split``."""
    if split not in {"train", "test", "all"}:
        raise ValueError(f"Unsupported split: {split}")

    records, integrity = load_and_validate_dataset(dataset_path)
    train_records = [r for r in records if r["split"] == "train"]
    eval_records = records if split == "all" else [r for r in records if r["split"] == split]

    if not eval_records:
        raise ValueError(f"No records found for split='{split}'")

    # Rules engine evaluation (never receives outer metadata)
    per_record_eval: list[dict[str, Any]] = []
    latencies_ms: list[float] = []

    total_t0 = time.perf_counter_ns()
    for rec in eval_records:
        clean_event = dict(rec["event"])
        t0 = time.perf_counter_ns()
        det = score_mandate_event(clean_event)
        t1 = time.perf_counter_ns()
        latencies_ms.append((t1 - t0) / 1_000_000.0)
        per_record_eval.append(
            {
                "record_id": rec["record_id"],
                "scenario_category": rec["scenario_category"],
                "label": rec["label"],
                "expected_tier": rec["expected_tier"],
                "restraint_expected": rec["restraint_expected"],
                "decision": det["decision"],
                "risk_score": float(det["risk_score"]),
                "confidence_score": float(det["confidence_score"]),
                "restraint_applied": bool(det["restraint_applied"]),
                "escalation_recommended": bool(det["escalation_recommended"]),
                "y_true": 1 if rec["label"] == "suspicious" else 0,
                "y_pred": 0 if det["decision"] == "normal" else 1,
            }
        )
    total_ms = (time.perf_counter_ns() - total_t0) / 1_000_000.0

    y_true = [r["y_true"] for r in per_record_eval]
    y_pred = [r["y_pred"] for r in per_record_eval]
    y_scores = [r["risk_score"] for r in per_record_eval]

    rules_cls = compute_confusion_and_metrics(y_true, y_pred)
    rules_roc_auc = compute_roc_auc(y_true, y_scores)
    rules_ap = compute_average_precision(y_true, y_scores)

    # Decision tier distribution and diagnostic expected_tier matrix
    tier_dist = {t: sum(1 for r in per_record_eval if r["decision"] == t) for t in DECISION_TIERS}
    tier_matrix: dict[str, dict[str, int]] = {
        exp: {pred: 0 for pred in DECISION_TIERS} for exp in DECISION_TIERS
    }
    for r in per_record_eval:
        tier_matrix[r["expected_tier"]][r["decision"]] += 1

    # Per-scenario metrics
    categories_present = sorted({r["scenario_category"] for r in per_record_eval})
    ordered_categories = [c for c in SCENARIO_CATEGORIES if c in categories_present] + [
        c for c in categories_present if c not in SCENARIO_CATEGORIES
    ]
    per_scenario: dict[str, Any] = {}
    for cat in ordered_categories:
        sub = [r for r in per_record_eval if r["scenario_category"] == cat]
        sub_true = [r["y_true"] for r in sub]
        sub_pred = [r["y_pred"] for r in sub]
        m = compute_confusion_and_metrics(sub_true, sub_pred)
        correct = sum(1 for yt, yp in zip(sub_true, sub_pred) if yt == yp)
        per_scenario[cat] = {
            "count": len(sub),
            "labels": dict(sorted(Counter(r["label"] for r in sub).items())),
            "predictions": dict(sorted(Counter(r["decision"] for r in sub).items())),
            "correct": correct,
            "confusion_matrix": m["confusion_matrix"],
            "precision": None if "precision" in m["undefined_metrics"] else m["precision"],
            "recall": None if "recall" in m["undefined_metrics"] else m["recall"],
            "restraint_applied_count": sum(1 for r in sub if r["restraint_applied"]),
            "escalation_recommended_count": sum(1 for r in sub if r["escalation_recommended"]),
        }

    # Candidate model comparison (train on train_records only, evaluate on eval_records)
    candidate_report = _run_candidate_isolation_forest(
        train_records,
        eval_records,
        random_state=random_state,
    )

    diagnostics = {
        "benign_restraint_false_positives": per_scenario.get("benign_restraint", {})
        .get("confusion_matrix", {})
        .get("fp", 0),
        "incomplete_baseline_false_positives": per_scenario.get("incomplete_baseline", {})
        .get("confusion_matrix", {})
        .get("fp", 0),
        "incomplete_baseline_false_negatives": per_scenario.get("incomplete_baseline", {})
        .get("confusion_matrix", {})
        .get("fn", 0),
        "linked_incident_ring_recall": per_scenario.get("linked_incident_ring", {}).get("recall"),
    }

    return {
        "evaluation_split": split,
        "dataset_integrity": integrity,
        "binary_mapping": {
            "ground_truth_positive": "suspicious",
            "ground_truth_negative": "benign",
            "predicted_positive": ["review", "high_priority_review"],
            "predicted_negative": ["normal"],
        },
        "rules_engine": {
            "engine": "data_ml_rules_graph_v1",
            "classification": rules_cls,
            "ranking": {
                "positive_class": "suspicious",
                "roc_auc": rules_roc_auc,
                "average_precision": rules_ap,
                "ap_formula": "step-function sum((R_k - R_{k-1}) * P_k) grouped over distinct scores",
            },
            "decision_tier_distribution": tier_dist,
            "expected_tier_diagnostic_matrix": tier_matrix,
            "latency": _latency_summary(latencies_ms, total_ms),
        },
        "per_scenario": per_scenario,
        "diagnostics": diagnostics,
        "candidate_model": candidate_report,
        "methodology_and_limitations": [
            "Rules engine thresholds were kept unchanged from M3/M4 during primary evaluation.",
            "Binary mapping treats both 'review' and 'high_priority_review' as predicted positive.",
            "In benign_restraint and incomplete_baseline, benign samples intentionally flagged as 'review' with restraint_applied=True count as binary false positives under normal-vs-review mapping.",
            "Expected-tier diagnostic matrix is separate from fraud ground truth.",
            "M1 synthetic merchants correlate with category buckets; neither M3/M4 rules nor candidate features consume merchant_id/name/VPA strings.",
            "Isolation Forest was fit unsupervised on the train split only, with F1 threshold selected solely on train scores.",
            "Synthetic benchmark metrics and local CPU latencies do not represent real-world UPI fraud rates or production SLA.",
        ],
    }


def render_markdown_report(report: dict[str, Any]) -> str:
    """Render a concise Markdown benchmark summary from ``evaluate_detector`` output."""
    ds = report["dataset_integrity"]
    rules = report["rules_engine"]
    r_cls = rules["classification"]
    r_cm = r_cls["confusion_matrix"]
    cand = report["candidate_model"]
    c_cls = cand["classification"]
    c_cm = c_cls["confusion_matrix"]

    lines = [
        "# FlashShield — M5 Benchmark Report",
        "",
        f"- **Dataset:** `{ds['dataset_version']}` (SHA-256: `{ds['sha256']}`)",
        f"- **Evaluation split:** `{report['evaluation_split']}` ({r_cls['total']} records: {r_cls['positive_count']} suspicious, {r_cls['negative_count']} benign)",
        f"- **Train split:** {ds['splits']['train']['count']} records | **Test split:** {ds['splits']['test']['count']} records | **Signature overlap:** {ds['train_test_signature_overlap']}",
        "",
        "## Rules Engine vs. Candidate Isolation Forest (Same Held-Out Split)",
        "",
        "| Metric | Rules + Graph (`data_ml_rules_graph_v1`) | Candidate (`IsolationForest`) |",
        "| --- | ---: | ---: |",
        f"| TP / FP / TN / FN | {r_cm['tp']} / {r_cm['fp']} / {r_cm['tn']} / {r_cm['fn']} | {c_cm['tp']} / {c_cm['fp']} / {c_cm['tn']} / {c_cm['fn']} |",
        f"| Precision | {r_cls['precision']} | {c_cls['precision']} |",
        f"| Recall | {r_cls['recall']} | {c_cls['recall']} |",
        f"| F1 | {r_cls['f1']} | {c_cls['f1']} |",
        f"| Specificity | {r_cls['specificity']} | {c_cls['specificity']} |",
        f"| False-Positive Rate | {r_cls['false_positive_rate']} | {c_cls['false_positive_rate']} |",
        f"| Accuracy | {r_cls['accuracy']} | {c_cls['accuracy']} |",
        f"| Balanced Accuracy | {r_cls['balanced_accuracy']} | {c_cls['balanced_accuracy']} |",
        f"| ROC-AUC | {rules['ranking']['roc_auc']} | {cand['ranking']['roc_auc']} |",
        f"| Average Precision (PR-AUC) | {rules['ranking']['average_precision']} | {cand['ranking']['average_precision']} |",
        f"| Median / P95 Latency (ms) | {rules['latency']['median_ms']} / {rules['latency']['p95_ms']} | {cand['latency']['median_ms']} / {cand['latency']['p95_ms']} |",
        "",
        "## Per-Scenario Results (Rules + Graph)",
        "",
        "| Category | N | Labels (B/S) | Pred (N/R/H) | TP/FP/TN/FN | Precision | Recall |",
        "| --- | ---: | --- | --- | --- | ---: | ---: |",
    ]

    for cat, stats in report["per_scenario"].items():
        cm = stats["confusion_matrix"]
        b_cnt = stats["labels"].get("benign", 0)
        s_cnt = stats["labels"].get("suspicious", 0)
        n_cnt = stats["predictions"].get("normal", 0)
        r_cnt = stats["predictions"].get("review", 0)
        h_cnt = stats["predictions"].get("high_priority_review", 0)
        prec = "-" if stats["precision"] is None else str(stats["precision"])
        rec = "-" if stats["recall"] is None else str(stats["recall"])
        lines.append(
            f"| `{cat}` | {stats['count']} | {b_cnt}/{s_cnt} | {n_cnt}/{r_cnt}/{h_cnt} | "
            f"{cm['tp']}/{cm['fp']}/{cm['tn']}/{cm['fn']} | {prec} | {rec} |"
        )

    lines.extend(["", "## Limitations", ""])
    for item in report["methodology_and_limitations"]:
        lines.append(f"- {item}")

    return "\n".join(lines) + "\n"


def write_benchmark_reports(
    report: dict[str, Any],
    *,
    json_path: Path = DEFAULT_JSON_REPORT_PATH,
    md_path: Path = DEFAULT_MD_REPORT_PATH,
) -> tuple[Path, Path]:
    """Write JSON and Markdown benchmark reports to disk."""
    json_path = Path(json_path)
    md_path = Path(md_path)
    json_path.parent.mkdir(parents=True, exist_ok=True)
    md_path.parent.mkdir(parents=True, exist_ok=True)
    json_path.write_text(json.dumps(report, indent=2, sort_keys=True) + "\n", encoding="utf-8")
    md_path.write_text(render_markdown_report(report), encoding="utf-8")
    return json_path, md_path


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description="Run FlashShield M5 evaluation benchmark.")
    parser.add_argument("--dataset", type=Path, default=DEFAULT_OUTPUT_PATH)
    parser.add_argument("--split", choices=("train", "test", "all"), default="test")
    parser.add_argument("--seed", type=int, default=42)
    parser.add_argument("--json-out", type=Path, default=DEFAULT_JSON_REPORT_PATH)
    parser.add_argument("--md-out", type=Path, default=DEFAULT_MD_REPORT_PATH)
    args = parser.parse_args(argv)

    report = evaluate_detector(args.dataset, split=args.split, random_state=args.seed)
    j_path, m_path = write_benchmark_reports(report, json_path=args.json_out, md_path=args.md_out)
    print(f"Benchmark complete ({args.split}) -> {j_path} & {m_path}")
    print(json.dumps(report["rules_engine"]["classification"]))
    print(json.dumps(report["candidate_model"]["classification"]))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
