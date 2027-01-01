# Mandate Intelligence + Recovery — Authorization-Time UPI & Subscription-Trap Firewall

**Showdownn 2027 (Mukti 2027, NIT Durgapur) — Track 1: FinTech (Problem Statement 2: Real-Time Recurring-Mandate & Subscription-Trap Firewall)**  
*Authorization-Time UPI AutoPay & Virtual-Card Guard Against Silent Renewals and Price Hikes*

## Overview

Consumers accumulate recurring UPI AutoPay mandates and card-on-file subscriptions across OTT apps, SaaS trials, cloud tools, and gym memberships. Static post-debit bank alerts arrive only after money has already left the account, while blunt "block all autopay" toggles break essential recurring bills.

This prototype demonstrates an **authorization-time recurring-mandate firewall** with explainable scoring, critical-bill protection, strict server-side consent scoping, and human-approved **Recovery Ring** escalation:

- **Silent Billing Drain & Retry Exploits:** Inspects incoming recurring debit authorization requests against original trial terms, agreed amounts, historical baselines, and merchant retry patterns—catching silent post-trial price jumps (e.g., ₹99 → ₹1,999) and 3 AM post-salary retry loops before funds leave.
- **Zero False-Positive Auto-Declines on Critical Bills:** Enforces a hard restraint guardrail so variable essential bills (`electricity`, `broadband`, `sip`, `emi`) are never auto-recommended for decline solely due to amount variance—surfacing counter-evidence and requesting quick human review instead.
- **Human-in-the-Loop Recovery Ring:** When a user explicitly consents (`trace`, `share`, `link`) and approves via a single-use approval token, prepares a structured evidence packet for linked-incident investigation.

## Architecture & Flow

1. **Incoming Authorization Request (`POST /analyze`):** Flat JSON payload containing core mandate fields, consent flags, and optional PS 2 telemetry (`trial_amount_inr`, `agreed_amount_inr`, `bill_category`, `retry_attempt`, `last_salary_credit_at`).
2. **Auth & Server-Side Consent Gate (`backend/`):** Enforces Bearer JWT authentication (`POST /auth/login`) and strips unconsented `trace` and `link` fields *before* detection runs.
3. **Explainable Rules & Entity-Graph Engine (`data_ml/`):** Scores amount jumps, cadence bursts, off-peak post-salary retries, cross-entity links, and benign counter-evidence, returning `decision` (`allow | hold_for_approval | recommend_decline`), `alert_level`, reason codes, and confidence.
4. **Human Approval & Audit Trail (`frontend/` + `backend/`):** React dashboard displays decisions, counter-evidence, and consent toggles; escalations require `consent.share = true` plus a single-use approval token and are logged in an immutable hash-chained SQLite audit log.

See `contract.md` for the full API schema and `docs/architecture.md` for the system diagram.

## Repository Structure

| Folder / File | Owner | Scope |
| :--- | :--- | :--- |
| `contract.md`, `README.md`, `docs/` | **Monomoy Dikshit** | Repo maintenance, API contract, architecture, pitch script, submission deck |
| `backend/` | **Priyam Patra** | FastAPI API (port `8000`), Bearer JWT auth, consent gate, SQLite & audit logs |
| `data_ml/` | **Samir Kumar Shaw** | Synthetic datasets, feature extraction, explainable rules + graph detector, benchmarks |
| `frontend/` | **Sanchayan Saha** | React + Vite dashboard (port `5173`), 8 screens, login, pre-debit demo simulator |

## Run Locally

### 1. Backend API (Port `8000`)
Requires **Python 3.11+** and **uv**:

```powershell
git clone https://github.com/MONOMOY29/flashshield-bnpl.git
cd flashshield-bnpl/backend
Copy-Item .env.example .env
# Populate local JWT_SECRET_KEY and demo user passwords inside backend/.env (never commit .env)
uv sync
uv run uvicorn app.main:app --reload --port 8000
```

- Swagger UI: `[http://127.0.0.1:8000/docs](http://127.0.0.1:8000/docs)`
- Health check: `[http://127.0.0.1:8000/health](http://127.0.0.1:8000/health)`
- Auth flow: Call `POST /auth/login` and pass `Authorization: Bearer <access_token>` to `POST /analyze`, `/escalations/*`, and `/audit/*`.
- CORS enabled for `http://localhost:5173` and `[http://127.0.0.1:5173](http://127.0.0.1:5173)`.

### 2. Frontend Dashboard (Port `5173`)
Requires **Node.js** (v18+) in a second terminal:

```powershell
cd flashshield-bnpl/frontend
npm install
npm run dev
```

Open `http://localhost:5173` to explore all 8 screens and the PS 2 demo scenarios (steady mandate, ₹99 → ₹1,999 trial jump, 3 AM post-salary retry loop, linked Recovery Ring case, and higher critical electricity bill protection).

## Guardrails & Non-Goals

- **Prototype & Synthetic Demo Only:** Uses synthetic/demo records and simulated authorization requests; **no live NPCI, bank, UPI PSP, or card-network API calls**.
- **Human-in-the-Loop Only:** `requires_human_approval` is always `true`; no automatic bank freezes, unilateral debit blocks, or guaranteed fund recovery are claimed.
- **Zero Secrets in Git:** Local credentials live strictly in ignored `backend/.env` files.
- **Measured Metrics Only:** All evaluation scores in documentation come directly from `data_ml/` benchmark outputs.