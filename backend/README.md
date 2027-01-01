# Mandate Intelligence + Recovery — Backend (`backend/`)

Owner: **Priyam Patra** (FastAPI, Auth/RBAC, Consent Gates, Approval Tokens & Immutable Audit Trail)

## Run Locally
```powershell
cd backend
uv sync
uv run uvicorn app.main:app --reload --port 8000
```

## ML Engine Integration (`app/services/ml_adapter.py`)
- By default, `run_detection(event)` locates the sibling `data_ml/adapter.py` at repository root and invokes `data_ml.adapter.analyze_event(event_dict)` (`engine="data_ml_rules_graph_v1"`).
- If `data_ml` or `data_ml.adapter` cannot be imported, it safely falls back to `_fallback_rules_engine` (`engine="backend_fallback_rules_v1"`). Genuine runtime exceptions inside `data_ml.adapter` propagate rather than being masked.
- Authentication (`Bearer` JWT), `ConsentFlags` (`trace`/`share`/`link`), single-use `ApprovalToken` checks, hash-chained `AuditLog`, and local advisory `recovery_bridge` boundaries remain enforced server-side.

## Run Tests
```powershell
cd backend
uv run pytest -v tests
```
