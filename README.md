# Mandate Intelligence + Recovery — AI-Assisted UPI Financial Protection

**Showdownn 2027 (Mukti 2027, NIT Durgapur) — Track 1: FinTech (PS 3: Recurring-Mandate & Subscription-Trap Firewall)**

## Overview
While NPCI's MyUPI and UPI Help provide baseline mandate visibility and lifecycle actions, users still miss stealth amount jumps, cadence shifts, and linked fraud rings. **Mandate Intelligence + Recovery** adds an explainable behavioral risk layer on top of synthetic and user-imported recurring-payment records, and bridges confirmed incidents into a consent-aware **Recovery Ring** investigation workflow (`samirkshaw/recovery-ring`):
1. **Prevent:** Profile normal mandate cadence/amounts and detect suspicious deviations with uncertainty and benign counter-evidence.
2. **Investigate:** Correlate shared merchant/payee identifiers, verify UTRs, and trace synthetic fund flows.
3. **Respond:** Assemble structured complaint evidence packets and ranked next steps behind explicit human approval.

## Project Structure
- `data_ml/` — Synthetic mandate/debit generator, behavioral baseline, rules + Isolation Forest scorer, entity graph, and Recovery Ring bridge (`Samir Kumar Shaw`)
- `backend/` — FastAPI risk API, persistence, consent enforcement, server-side approval tokens, and audit trail (`Priyam`)
- `frontend/` — Consumer protection dashboard, alert explanations, human-approval queue, and 5 live demo scenarios (`Sanchayan Saha`)
- `docs/` — Architecture diagrams, Round 1 Unstop PPT, and stage pitch (`Monomoy Dikshit`)

## Run Locally

### 1. Backend API (Port `8000`)
Requires **Python** & **uv**:
```powershell
cd backend
uv sync
uv run uvicorn app.main:app --reload --port 8000
```
Swagger docs: `[http://127.0.0.1:8000/docs](http://127.0.0.1:8000/docs)` (CORS enabled for `http://localhost:5173` and `[http://127.0.0.1:5173](http://127.0.0.1:5173)`).

### 2. Frontend Dashboard (Port `5173`)
Requires **Node.js** (v18+) in a second terminal:
```powershell
cd frontend
npm install
npm run dev
```
Open `http://localhost:5173` to test all 8 screens and Demo Scenarios A–E.

## Guardrails & Non-Goals
Demonstrated strictly with synthetic and user-imported records—no live bank/NPCI APIs, automatic payment cancellation, live fund freezing, or guaranteed fund recovery are claimed.

## Team
- **Sanchayan Saha (Team Leader)** — Frontend Protection Dashboard & Live Demo Scenarios
- **Samir Kumar Shaw** — AI/ML Mandate Detection, Entity Graph & Recovery Ring Integration
- **Priyam** — Backend FastAPI Service, Consent Enforcement & Audit Persistence
- **Monomoy Dikshit** — System Architecture, Repo Docs, Round 1 PPT & Stage Pitch