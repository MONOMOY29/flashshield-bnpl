# Mandate Intelligence + Recovery — Shared System Contract (Showdownn 2027, PS 3)

## 1. Repository Ownership & Folder Boundaries
Each teammate only edits files inside their assigned directory (except root docs maintained by Monomoy):
- `frontend/` — **Sanchayan Saha (Team Leader):** React/Vite consumer protection dashboard (`http://localhost:5173`), mandate timeline, explainable alert cards (evidence + uncertainty + counter-evidence), human-approval queue, and live demo scenarios A–E.
- `data_ml/` — **Samir Kumar Shaw:** Synthetic mandate/transaction streams, baseline behavior profiler, rules + Isolation Forest anomaly scorer, entity graph (`NetworkX`), and bridge to `samirkshaw/recovery-ring` MCP tools.
- `backend/` — **Priyam:** FastAPI risk API (`POST /analyze`, `GET /health` on `http://localhost:8000`), CORS enabled for `http://localhost:5173`, SQLite/PostgreSQL persistence, consent switches (`trace` / `share` / `link`), server-side auth/approval tokens, and audit trail.
- `docs/` — **Monomoy Dikshit:** System architecture diagrams, Round 1 Unstop PPT (`due 05 Jan 2027, 05:00 PM IST`), and final 1-minute stage pitch.

## 2. Shared API Contract (`backend/` <-> `frontend/`)
- **Backend Base URL (Local):** `http://localhost:8000`
- **Frontend Dev Origin (CORS):** `http://localhost:5173`
- **Health Check:** `GET /health` → `{"status": "ok"}`

### Primary Mandate & Debit Risk Endpoint: `POST /analyze`
**Request JSON:**
```json
{
  "user_id": "u_101",
  "mandate_id": "m_501",
  "merchant_id": "merch_streamx",
  "amount_inr": 799,
  "timestamp": "2027-01-03T18:30:00Z",
  "consent": {
    "trace": true,
    "share": false,
    "link": true
  }
}
```

**Response JSON (`200 OK`):**
```json
{
  "alert_level": "high_review",
  "risk_score": 0.82,
  "confidence": 0.88,
  "reason_codes": [
    "Amount jump: ₹799 debit vs ₹199 historical mandate baseline (+301%)",
    "Shared downstream payee identifier linked to 3 synthetic complaints"
  ],
  "counter_evidence": [
    "Merchant active for >180 days with 42 unrelated small-value payers"
  ],
  "suggested_action": "Review mandate and prepare human-approved Recovery Ring evidence packet",
  "requires_human_approval": true,
  "recovery_ring_eligible": true
}
```
- **Valid `alert_level` values:** `"normal"` | `"review"` | `"high_review"`
- **Guardrail Rule:** Never claim automatic bank debit blocking, live fund freezes, or guaranteed recovery; irreversible escalations always require explicit human approval (`requires_human_approval: true`).

## 3. ML & Recovery Interface Contract (`data_ml/` -> `backend/`)
`data_ml/detect.py` must expose:
```python
def score_mandate_event(event: dict, history: list[dict]) -> dict:
    # Returns: {"alert_level": str, "risk_score": float, "confidence": float, "reason_codes": list[str], "counter_evidence": list[str]}
```

## 4. Two-Way Sync Rules
- Never push directly to another teammate's folder without an explicit PR review or `@mention` in the group chat.
- Whenever a schema, port, or threshold changes, post a `SYNC UPDATE` in the team chat tagging the affected owner immediately.