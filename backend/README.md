# Mandate Intelligence + Recovery — Backend (`backend/`)

Owner: **Priyam Patra** (FastAPI, Auth/RBAC, Consent Gates, Approval Tokens & Immutable Audit Trail)

## Run Locally
1. Copy `.env.example` to `.env` inside `backend/` and fill in local demo passwords (shared privately with teammates; never commit `.env`).
2. Start the server (PowerShell / Bash):
```powershell
cd backend
uv sync
uv run uvicorn app.main:app --reload --port 8000
