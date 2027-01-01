# Mandate Intelligence + Recovery — AI-Assisted UPI Financial Protection

**Showdownn 2027 (Mukti 2027, NIT Durgapur) — Track 1: FinTech (PS 3: Recurring-Mandate & Subscription-Trap Firewall)**

## Overview
While NPCI's MyUPI and UPI Help provide baseline mandate visibility and lifecycle actions, users still miss stealth amount jumps, cadence shifts, and linked fraud rings. **Mandate Intelligence + Recovery** adds an explainable behavioral risk layer on top of synthetic and user-imported recurring-payment records, and bridges confirmed incidents into a consent-aware **Recovery Ring** workflow:
1. **Prevent:** Profile recurring mandate baselines and detect suspicious deviations with uncertainty, counter-evidence, and false-positive restraint.
2. **Investigate:** Correlate shared merchant/payee identifiers, verify UTR formats, and trace synthetic fund flows.
3. **Respond:** Assemble structured complaint evidence packets behind explicit consent (`trace`/`share`/`link`) and single-use human approval tokens.

## Project Structure
- `data_ml/` — Synthetic mandate/debit generator (`synthetic.py`), behavioral baseline (`baseline.py`), 41-feature extractor (`features.py`), rules detector (`detect.py`), event-local entity graph (`graph.py`), benchmark (`evaluate.py`), and backend adapter (`adapter.py`) (`Samir Kumar Shaw`)
- `backend/` — FastAPI risk API, SQLite/SQLAlchemy persistence, JWT + Argon2 auth, server-side consent enforcement, single-use approval tokens, hash-chained audit trail, and simulated Recovery Ring bridge (`Priyam`)
- `frontend/` — React 19 + Vite + TypeScript consumer protection dashboard, live API integration with offline demo fallback, explainable evidence cards, and human-approval escalation flow (`Sanchayan Saha`)
- `docs/` — Architecture diagrams, Round 1 Unstop PPT, and stage pitch (`Monomoy Dikshit`)

## Clean-Start Setup & Run Locally

### 1. Backend API (Port `8000`)
Requires **Python 3.12+** and **uv**:
```powershell
cd backend
uv sync --frozen
uv run uvicorn app.main:app --reload --port 8000
```
- Health check: `GET http://127.0.0.1:8000/health` -> `{"status": "ok", "service": "mandate-intelligence-backend"}`
- Swagger docs: `http://127.0.0.1:8000/docs` (CORS enabled).
- On startup, SQLite (`mandate_intel.db`) initializes automatically and seeds demo accounts (`demo_user`, `demo_analyst`, `demo_admin` — see `backend/app/db/seed.py`).

### 2. Frontend Dashboard (Port `5173`)
Requires **Node.js (v18+)** in a second terminal:
```powershell
cd frontend
npm ci
npm run dev
```
Type-check and production build:
```powershell
cd frontend
npm run build
```

## Authentication & Demo Walkthrough
1. Start the backend (`port 8000`) and frontend (`port 5173`).
2. Open `http://localhost:5173`, click **Sign in (Live API)** in the top-right profile menu, and sign in via `POST /auth/login` (e.g. `demo_user`).
3. On **Overview (`Demo Scenarios A–E`)** and **Risk Investigation**, toggle between Scenarios **A–E**:
   - **A (Normal):** Steady ₹199 debit -> `normal`, no escalation.
   - **B (Amount Change):** ₹199 -> ₹799 + metadata change -> `high_priority_review`, `escalation_recommended=true`.
   - **C (Frequency Shift):** 4 debits in 24h + 4 retries -> `high_priority_review`.
   - **D (Linked Incident):** Shared payee, linked URL, and related mandates -> `entity_graph_signals` + unconfirmed `linked_case_candidates` (gated by `consent.link`).
   - **E (Benign Restraint):** Amount increase with `merchant_verified_benign` + `prior_user_notice` -> `review`, `restraint_applied=true`, `escalation_recommended=false`.
4. **Human Approval & Simulated Recovery Ring Handoff (Scenario D):**
   - Ensure `trace`, `share`, and `link` are enabled in **Settings** (`share=false` is blocked with HTTP `403` by `POST /escalations`).
   - On **Risk Investigation**, click **1. Request Single-Use Approval Token** (`POST /escalations/request-approval/{analysis_id}`), then **2. Confirm Human Approval & Escalate** (`POST /escalations`) to generate a simulated `RR-*` case with UTR format check, FIFO trace, and guardrail notice.

## API Contract & Consent Boundaries
- `POST /auth/login` -> Bearer JWT (`access_token`).
- `POST /analyze` (Bearer JWT required) -> `{ event: MandateEventInput, consent: { trace, share, link } }` -> `AnalyzeResponse`. `trace=false` strips `utr_number` and `recent_debits` before detection; `link=false` strips `shared_payees`, `linked_urls`, and `related_mandates` before detection.
- `POST /escalations` (Bearer JWT + `consent.share=true` + single-use `approval_token` required) -> `EscalationResponse`.

## Guardrails & Limitations
- **Synthetic Data Only:** All 210 M1 synthetic records and dashboard demo data are synthetic; benchmark metrics do not represent real-world UPI fraud rates.
- **No Live Financial Actions:** No live bank/NPCI APIs, no automatic debit blocking, no live fund freezes, and no guaranteed fund recovery.
- **Simulated Recovery Ring:** `recovery_bridge.py` runs deterministically in `local_recovery_ring_bridge_v1` mode unless `RECOVERY_RING_URL` is configured.

## Running Tests
```powershell
pytest -v data_ml/tests
cd backend && uv run pytest -v tests
cd frontend && npm run build
```
