# FlashShield BNPL — Shared System Contract (Showdownn 2027)

## 1. Repository Ownership & Folder Boundaries
Each teammate only edits files inside their assigned directory (except `README.md` updates by Monomoy):
- `data_ml/` — **Samir:** Synthetic Indian borrower/transaction datasets, feature engineering, LightGBM default scorer, SHAP explainer, and counter-offer threshold optimizer.
- `backend/` — **Priyam:** FastAPI underwriting service, atomic anti-stacking concurrency locks, policy gates, RBI Key Fact Statement (KFS) generator, database persistence, and burst load tests.
- `frontend/` — **Sanchayan:** React/Vite dual-mode dashboard (Live Flash-Sale Checkout Simulator + Surge & Portfolio Risk Command Center).
- `docs/` — **Monomoy (Lead):** System architecture diagrams, Round 1 Unstop PPT (`due 05 Jan 2027, 05:00 PM IST`), and final stage pitch script.

## 2. Shared API Contract (`backend/` <-> `frontend/`)
- **Base URL (Local):** `http://localhost:8000`
- **Health Check:** `GET /health` → `{"status": "ok"}`

### Primary Underwriting Endpoint: `POST /check`
**Request JSON:**
```json
{
  "user_id": "u_101",
  "cart_amount": 18000,
  "tenure_months": 3,
  "merchant_category": "electronics",
  "timestamp": "2027-01-03T23:45:00Z",
  "idempotency_key": "550e8400-e29b-41d4-a716-446655440000"
}
```

**Response JSON (`200 OK`):**
```json
{
  "decision": "counter_offer",
  "risk_score": 0.64,
  "max_bnpl_amount": 10000,
  "co_pay_upi_amount": 8000,
  "cool_off_hours": 0,
  "reasons": [
    "Active BNPL utilization exceeds 45% of verified monthly inflow",
    "Late-night high-ticket electronics impulse signal detected",
    "Co-pay split preserves safe Debt-to-Income cap (<30%)"
  ],
  "kfs_summary": {
    "principal_inr": 10000,
    "apr_percent": 14.0,
    "tenure_months": 3,
    "total_payable_inr": 10234,
    "look_up_window_hours": 72
  },
  "latency_ms": 18.4
}
```
- **Valid `decision` values:** `"approve"` | `"counter_offer"` | `"cool_off"` | `"decline"`
- **Fail-Closed Rule:** If scoring, locking, or DB lookup fails, return HTTP `503` (never silently default to `"approve"`).

## 3. ML Interface Contract (`data_ml/` -> `backend/`)
`data_ml/predict.py` must expose:
```python
def score_application(features: dict) -> dict:
    # Returns: {"risk_score": float (0.0-1.0), "top_reasons": list[str]}
```
- **Label convention:** `0` = safe / low default risk, `1` = high default risk / BNPL stacking.

## 4. Two-Way Sync Rules
- Never push directly to another teammate's folder without an explicit PR review or `@mention` in the group chat.
- Whenever a schema, port, or threshold changes, post a `SYNC UPDATE` in the team chat tagging the affected owner immediately.