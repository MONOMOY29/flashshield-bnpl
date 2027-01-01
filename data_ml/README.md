# FlashShield `data_ml/` — Synthetic Data, Features, Rules, Graph, Eval & Adapter (M1–M6)

## Purpose
1. **M1 (`data_ml/synthetic.py`)**: Deterministic synthetic UPI recurring-mandate debit generator compatible with `MandateEventInput`.
2. **M2 (`data_ml/baseline.py`, `data_ml/features.py`)**: Safe behavioral baseline summaries and 41 leak-free features.
3. **M3 (`data_ml/detect.py`)**: Explainable rules-based detector (`score_mandate_event(event)`).
4. **M4 (`data_ml/graph.py`)**: Dependency-free, event-local entity-relationship analysis integrated into `score_mandate_event(event)`.
5. **M5 (`data_ml/evaluate.py`)**: Reproducible evaluation & candidate Isolation Forest benchmark on the held-out M1 test split.
6. **M6 (`data_ml/adapter.py`)**: Backend compatibility layer exposing `analyze_event(event_dict)` for `backend/app/services/ml_adapter.py`.

> **Prototype Disclaimer:** Synthetic benchmark metrics do not represent real-world UPI fraud rates. Detection never executes live banking, NPCI, or UPI actions; escalations always require explicit consent (`share=True`) and single-use human approval in `backend/`.

---

## M1–M5 Summary
- **M1:** `python -m data_ml.synthetic --seed 42 --samples-per-category 30` -> `data_ml/datasets/synthetic_mandates_v1.jsonl` (210 records; 154 train / 56 test).
- **M2:** `compute_baseline_summary(event)` and `extract_features(event)` (41 leak-free features).
- **M3+M4:** `analyze_entity_relationships(event)` + `score_mandate_event(event)` (`data_ml_rules_graph_v1`).
- **M5:** `python -m data_ml.evaluate --split test --seed 42` -> `data_ml/reports/benchmark_m5_v1.{json,md}`.

---

## M6 — Backend Adapter & Integration (`data_ml/adapter.py`)

### Adapter Interface
```python
from data_ml.adapter import analyze_event
result_dict = analyze_event(event_dict)  # -> DetectionOutput-compatible dict
```
`analyze_event` delegates directly to `score_mandate_event(event_dict)` without duplicating rules and returns all 12 `DetectionOutput` fields (`engine`, `risk_score`, `confidence_score`, `decision`, `restraint_applied`, `escalation_recommended`, `signals`, `counter_evidence`, `missing_data_flags`, `entity_graph_signals`, `linked_case_candidates`, `explanation`).

- **Backend Integration Flow:** `POST /analyze` -> JWT auth (`get_current_user`) -> `AnalyzeRequest` (`extra="forbid"`) -> `ml_adapter.run_detection` -> `data_ml.adapter.analyze_event` (or `backend_fallback_rules_v1` only when `data_ml`/`data_ml.adapter` is absent) -> `AnalysisRecord` + `AuditLog` (`ANALYSIS_CREATED`) -> `consent_gate.build_scoped_context` -> `AnalyzeResponse`.
- **Risk vs. Confidence:** `risk_score` (`0.02–0.99`) captures suspicious behavioral + entity-graph evidence; `confidence_score` (`0.25–0.98`) captures evidence sufficiency (reduced by missing baseline, UTR, VPA, timestamp, or history).
- **Decision vs. Escalation:** `decision` (`normal | review | high_priority_review`) is distinct from `restraint_applied` and `escalation_recommended`. A restrained `review` remains visible as `review` with `escalation_recommended=False`; `auto_action_taken` is always `False`.
- **Consent & Recovery Ring Handoff:** `POST /escalations` enforces `consent.share=True` (`403` + `CONSENT_DENIED` otherwise) and consumes a single-use user-bound `approval_token` before `recovery_bridge.dispatch_to_recovery_ring` generates an advisory `evidence_packet` (preserving `utr_number`, `fifo_trace`, `detection_summary`, and `consent.link`-gated `link_context`).
- **Known Limitations:** `DetectionOutput` encodes signal/candidate lists as `list[str]` rather than nested JSON objects, so structured rule metadata is serialized in pipe-delimited strings; Recovery Ring runs in deterministic local simulation unless `RECOVERY_RING_URL` is configured.

---

## Running Tests
```bash
pytest -v data_ml/tests
cd backend && uv run pytest -v tests
```
