# System Architecture — FinTech PS 2

**Showdownn 2027 (Mukti 2027, NIT Durgapur)**  
**Track 1: FinTech — Problem Statement 2: Real-Time Recurring-Mandate & Subscription-Trap Firewall**  
*(Authorization-Time UPI AutoPay & Virtual-Card Guard Against Silent Renewals and Price Hikes)*

## End-to-End Authorization-Time Pipeline

```mermaid
flowchart LR
    A[Incoming Mandate / Recurring Debit Request\nUPI AutoPay or Virtual Card - Simulated] --> B[React + Vite Dashboard\nPort 5173 · 8 Screens · Login & Consent UI]
    B -->|Bearer JWT + Flat JSON\nPOST /analyze| C[FastAPI Backend\nPort 8000 · Auth & Consent Gate]
    C -->|Strip unconsented trace/link\nBEFORE scoring| D[Explainable Rules + Graph Engine\ndata_ml/detect.py]
    D -->|Trial jump · 3 AM post-salary retry\nEntity links · Counter-evidence| E{Critical-Bill Restraint\nelectricity · broadband · sip · emi}
    E -->|Protected variable bill| F[allow / hold_for_approval\nNever auto-recommend decline on variance]
    E -->|Subscription trap / retry exploit| G[recommend_decline / hold_for_approval\nReason Codes + Confidence]
    F --> H[SQLite Analysis Store\n+ Hash-Chained Audit Log]
    G --> H
    G -->|consent.share = true\n+ Single-Use Approval Token| I[Human-Approved Recovery Ring\nEvidence Packet & Linked-Case Trace]
```

## Layer Breakdown

1. **Pre-Debit Authorization Simulator & Dashboard (`frontend/`, Port `5173`):**
   - Authenticates users via `POST /auth/login` (Bearer JWT) and renders 8 screens: Overview, Mandate Intelligence, Risk Investigation, Transaction Timeline, Recovery Ring, Approval Centre, Analytics, and Settings.
   - Simulates incoming recurring debit authorization requests across 5 core scenarios: steady mandate, silent ₹99 → ₹1,999 post-trial jump, 3 AM post-salary retry loop, linked Recovery Ring incident, and a higher variable electricity bill.
   - Falls back to clearly labeled synthetic demo data when offline.

2. **Auth, Consent Gate & Audit API (`backend/`, Port `8000`):**
   - Exposes flat `POST /analyze` (`200 OK`), `GET /health`, `POST /auth/login`, `/escalations/*`, and `/audit/*` with explicit CORS for `localhost:5173` and `127.0.0.1:5173`.
   - **Pre-Detection Consent Scoping:** Enforces `consent.trace` and `consent.link` server-side *before* detection runs (stripping unconsented UTR/history or cross-entity links) and rejects client bypass hints (`422`).
   - **Single-Use Human Approval:** Recovery Ring escalation requires `consent.share == true` and a bound, single-use approval token (`403` without consent, `409` on replay).
   - **Immutable Audit Trail:** Logs every analysis, consent decision, and escalation in a hash-chained SQLite audit table protected against `UPDATE`/`DELETE`.

3. **Explainable Detection & Restraint Engine (`data_ml/`):**
   - `score_mandate_event(event, history)` evaluates `trial_amount_inr`, `agreed_amount_inr`, historical mandate baselines, `retry_attempt` bursts around `last_salary_credit_at` (e.g., 3 AM post-salary harvesting), and cross-merchant entity links.
   - **Critical-Bill Hard Guardrail:** Essential variable bills (`electricity`, `broadband`, `sip`, `emi`) can never receive `decision = "recommend_decline"` solely from amount variance—surfacing counter-evidence and routing to `allow` or `hold_for_approval` instead.
   - Outputs deterministic `decision` (`allow | hold_for_approval | recommend_decline`), `alert_level`, `risk_score`, `confidence`, `reason_codes`, and `counter_evidence`.

## Security & Prototype Guardrails

- **Synthetic & Demo Scope:** Operates strictly on simulated authorization requests and synthetic mandate datasets; makes **no live NPCI, bank, UPI PSP, or card-network calls**.
- **Human-in-the-Loop Only:** `requires_human_approval` is always `true`; no automatic bank freezes, unilateral debit blocks, or guaranteed fund recovery are claimed.
- **Zero Secrets in Git:** JWT secrets and demo passwords are stored strictly in local ignored `backend/.env` files.