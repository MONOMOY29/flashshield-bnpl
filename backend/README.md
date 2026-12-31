# Mandate Intelligence + Recovery — Backend (`backend/`)

Owner: **Priyam Patra** (FastAPI, Auth/RBAC, Consent Gates, Approval Tokens & Immutable Audit Trail)

## Run Locally
```powershell
cd backend
uv sync
uv run uvicorn app.main:app --reload --port 8000
