# Mandate Intelligence + Recovery — AI-Assisted UPI Financial Protection

**Showdownn 2027 (Mukti 2027, NIT Durgapur) — Track 1: FinTech (PS 3: Recurring-Mandate & Subscription-Trap Firewall)**[cite: 1, 7]

## Overview
While NPCI's MyUPI and UPI Help provide baseline mandate visibility and lifecycle actions, users still miss stealth amount jumps, cadence shifts, and linked fraud rings[cite: 8, 9]. **Mandate Intelligence + Recovery** adds an explainable behavioral risk layer on top of synthetic/imported recurring-payment records and bridges confirmed incidents into a consent-aware **Recovery Ring** investigation workflow (`samirkshaw/recovery-ring`)[cite: 9, 13, 23]:
1. **Prevent:** Profile normal mandate cadence/amounts and detect suspicious deviations with uncertainty and benign counter-evidence[cite: 7, 11, 12].
2. **Investigate:** Correlate shared merchant/payee identifiers, verify UTRs, and trace synthetic fund flows[cite: 7, 12, 13].
3. **Respond:** Assemble structured complaint evidence packets and ranked next steps behind explicit human approval[cite: 7, 15, 22].

## Project Structure
- `data_ml/` — Synthetic mandate/debit generator, behavioral baseline, rules + Isolation Forest scorer, entity graph, and Recovery Ring bridge (`Samir`)[cite: 12, 13, 17, 18]
- `backend/` — FastAPI risk API, persistence, consent enforcement, server-side approval tokens, and audit trail (`Priyam`)[cite: 17, 18, 21]
- `frontend/` — Consumer protection dashboard, alert explanations, human-approval queue, and 5 live demo scenarios (`Sanchayan`)[cite: 16, 17, 18]
- `docs/` — Architecture diagrams, Round 1 Unstop PPT, and stage pitch (`Monomoy`)[cite: 1, 17, 18]

## Guardrails & Non-Goals
Demonstrated strictly with synthetic and user-imported records—no live bank/NPCI APIs, automatic payment cancellation, live fund freezing, or guaranteed fund recovery are claimed[cite: 14, 21].

## Team
- **Monomoy Dikshit** — Team Lead, System Architecture, Round 1 PPT & Stage Pitch[cite: 18]
- **Samir Kumar Shaw** — AI/ML Mandate Detection, Entity Graph & Recovery Ring Integration[cite: 6, 18]
- **Priyam** — Backend FastAPI Service, Consent Enforcement & Audit Persistence[cite: 18]
- **Sanchayan Saha** — Frontend Protection Dashboard & Live Demo Scenarios[cite: 18]