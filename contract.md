# Team API & Integration Contract — FinTech PS 2

**Showdownn 2027 (Mukti 2027, NIT Durgapur)**  
**Track 1: FinTech — Problem Statement 2: Real-Time Recurring-Mandate & Subscription-Trap Firewall**  
*(Authorization-Time UPI AutoPay & Virtual-Card Guard Against Silent Renewals and Price Hikes)*

> Do not change required field names or response shapes without syncing all four teammates. New fields must remain additive/optional so existing tests keep passing.

---

## 1. End-to-End Flow (Authorization-Time Guard + Recovery)

1. **Incoming Mandate / Recurring Debit Request (Pre-Debit Authorization Check):** An incoming UPI AutoPay or virtual-card recurring debit request is submitted to `POST /analyze` with explicit user consent flags.
2. **Auth & Consent Scoping (Server-Side):** FastAPI enforces Bearer JWT authentication (`POST /auth/login`) and strips unconsented `trace` / `link` fields **before** invoking detection.
3. **Explainable Scoring (`data_ml/`):** Evaluates amount jumps (including silent post-trial jumps like ₹99 → ₹1,999), cadence bursts, 3 AM post-salary retry loops, entity-graph links, and benign counter-evidence—while protecting critical variable bills (`electricity`, `broadband`, `sip`, `emi`) from false-positive auto-declines.
4. **Human-in-the-Loop Decision & Recovery Ring:** Returns `decision` (`allow | hold_for_approval | recommend_decline`) plus `alert_level`, reason codes, and counter-evidence. Escalation to Recovery Ring requires `consent.share == true` and an explicit single-use human approval token.

---

## 2. Folder Ownership

| Owner | Scope | Folder |
| :--- | :--- | :--- |
| **Monomoy** | Repo maintainer, contract, architecture, deck, README | `contract.md`, `README.md`, `docs/` |
| **Priyam** | FastAPI backend, JWT auth, consent gate, audit logs, SQLite | `backend/` |
| **Samir** | Synthetic dataset, feature/rule/graph detector, evaluation benchmarks | `data_ml/` |
| **Sanchayan** | React + Vite dashboard, login, pre-debit simulator, demo scenarios | `frontend/` |

---

## 3. Authentication & Secrets (Option A — Strict Bearer JWT)

* **Login endpoint:** `POST [http://127.0.0.1:8000/auth/login](http://127.0.0.1:8000/auth/login)`
  * Request: `{"username": "<demo_user>", "password": "<from_local_env>"}`
  * Response (`200 OK`): `{"access_token": "<jwt>", "token_type": "bearer", "role": "...", "username": "..."}`
* **Protected routes:** Pass `Authorization: Bearer <access_token>` on `POST /analyze`, `GET /analyze*`, `/escalations/*`, and `/audit/*`. Unauthenticated requests must return `401` without invoking detection.
* **Zero secrets in Git:** Copy `backend/.env.example` → `backend/.env` locally (never commit `.env` or real passwords).

---

## 4. Core API Contract (`backend/`, Port `8000`)

CORS must allow `http://localhost:5173` and `[http://127.0.0.1:5173](http://127.0.0.1:5173)`.

### `GET /health`
Returns `200 OK`: `{"status": "ok"}`.

### `POST /analyze` (`200 OK`, Flat JSON Schema)

#### Request Body
Core required fields + optional enrichment & PS 2 authorization-time fields:

```json
{
  "user_id": "u_101",
  "mandate_id": "m_502",
  "merchant_id": "merch_quickfit",
  "amount_inr": 1999.0,
  "timestamp": "2027-01-02T03:15:00+05:30",
  "consent": {
    "trace": true,
    "share": true,
    "link": false
  },

  "trial_amount_inr": 99.0,
  "agreed_amount_inr": 99.0,
  "bill_category": "saas",
  "retry_attempt": 4,
  "last_salary_credit_at": "2027-01-02T00:10:00+05:30",

  "merchant_name": "QuickFit Pro Trial",
  "merchant_vpa": "quickfitpro@ybl",
  "merchant_category": "fitness_saas",
  "scenario_tag": "trial_jump",
  "baseline_amount": 99.0,
  "cadence": "monthly",
  "debits_last_24h": 4,
  "retry_count": 3,
  "payee_metadata_changed": true,
  "merchant_verified_benign": false,
  "prior_user_notice": false,
  "utr_number": "UTR202701020799",
  "shared_payees": [],
  "linked_urls": [],
  "related_mandates": []
}
```

#### PS 2 Optional Request Fields
| Field | Type | Default | Purpose |
| :--- | :--- | :--- | :--- |
| `trial_amount_inr` | `float \| null` | `null` | Original introductory/trial mandate price (e.g., `99.0`) |
| `agreed_amount_inr` | `float \| null` | `null` | Last explicitly user-agreed recurring amount |
| `bill_category` | `ott \| saas \| gym \| electricity \| broadband \| sip \| emi \| other` | `"other"` | Bill class used for critical-bill restraint |
| `retry_attempt` | `int` (`>= 1`) | `1` | Current merchant retry attempt number for this debit cycle |
| `last_salary_credit_at` | `ISO-8601 string \| null` | `null` | Most recent salary-credit timestamp (detects 3 AM post-salary retry harvesting) |

#### Response Body (`200 OK`, Flat JSON Schema)
```json
{
  "alert_level": "high_review",
  "decision": "recommend_decline",
  "risk_score": 0.91,
  "confidence": 0.93,
  "reason_codes": [
    "Silent post-trial price jump: INR 1999 vs INR 99 trial price (+1919%)",
    "Off-peak retry loop: attempt #4 at 03:15 IST shortly after salary credit"
  ],
  "counter_evidence": [
    "No shared downstream fraud-ring identifiers detected"
  ],
  "suggested_action": "Hold/decline authorization pending explicit user confirmation",
  "requires_human_approval": true,
  "recovery_ring_eligible": true,

  "analysis_id": "anl_...",
  "engine": "data_ml_rules_graph_v1",
  "created_at": "2027-01-02T03:15:01Z"
}
```

#### Allowed Enums & Mandatory Decision Guardrails
* `alert_level`: `"normal" | "review" | "high_review"`
* `decision`: `"allow" | "hold_for_approval" | "recommend_decline"`
* **Critical-Bill Protection Rule (Hard Guardrail):** When `bill_category` is one of `{"electricity", "broadband", "sip", "emi"}`, the engine **MUST NEVER** return `decision = "recommend_decline"` solely due to amount variance. Return `"allow"` (within expected range) or `"hold_for_approval"` (with counter-evidence requesting quick human review) to prevent service cutoffs, late fees, or credit-score penalties.
* **Consent Scoping Rule:**
  * `consent.link == false` → strip `shared_payees`, `linked_urls`, `related_mandates` before detection.
  * `consent.trace == false` → strip `utr_number` and trace history details before detection.
  * `consent.share == false` → `POST /escalations` must return `403 Forbidden` with zero Recovery Ring dispatch.
  * Client bypass hints (e.g., `bypass_consent`, `auto_approve`) must be rejected with `422`.

---

## 5. ML / Rules Engine Hook (`data_ml/` ↔ `backend/`)

* **Primary entry point:** `data_ml/detect.py` exposes:
  ```python
  score_mandate_event(event: dict, history: list[dict] | None = None) -> dict
  ```
* `backend/app/services/ml_adapter.py` passes the consent-scoped flat `event` dict and SQLite mandate `history` list, and maps the detector output into the flat `AnalyzeResponse` fields (`alert_level`, `decision`, `risk_score`, `confidence`, `reason_codes`, `counter_evidence`, `suggested_action`, `requires_human_approval`, `recovery_ring_eligible`).
* If `data_ml` is unavailable, `ml_adapter.py` falls back cleanly to `backend_fallback_rules_v1`; genuine runtime bugs inside `data_ml` must propagate rather than silently failing open.

---

## 6. Required Demo Scenarios

| Scenario | Pattern | Expected `decision` / `alert_level` |
| :--- | :--- | :--- |
| **A. Normal Mandate** | Steady ₹199/mo OTT debit matching baseline | `allow` / `normal` |
| **B. Trial-to-Paid Price Jump** | Silent ₹99 → ₹1,999 post-trial hike (`saas`/`ott`) | `recommend_decline` / `high_review` |
| **C. 3 AM Post-Salary Retry Loop** | `retry_attempt >= 3` at ~03:00 IST shortly after `last_salary_credit_at` | `recommend_decline` or `hold_for_approval` / `high_review` |
| **D. Linked Incident (Recovery Ring)** | Shared payee/URL across mandates (`consent.link=true, share=true`) | `recommend_decline` / `high_review` (`recovery_ring_eligible: true`) |
| **E. Critical Variable Bill (False-Positive Guard)** | Higher summer `electricity` bill (e.g., ₹1,400 → ₹3,100) or verified benign merchant | `hold_for_approval` / `review` (**never** `recommend_decline`) |

---

## 7. Non-Goals & Safety Guardrails

* **Prototype / Demo Scope Only:** Uses synthetic/demo records and simulated authorization requests; **no live NPCI, bank, UPI PSP, or card-network API calls**.
* **Human-in-the-Loop Only:** `requires_human_approval` is always `true`; no automatic bank freezes, debit blocks, or guaranteed fund recovery are claimed.
* **Honest Metrics Only:** Every accuracy, FPR, or latency number in `README.md` and `docs/` must come directly from `data_ml/` evaluation outputs.