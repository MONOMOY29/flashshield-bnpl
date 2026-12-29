# FlashShield BNPL — System Architecture (Showdownn 2027)

```mermaid
flowchart LR
    subgraph Client["Frontend (Sanchayan — frontend/)"]
        UI["React Simulator & Risk Command Center"]
    end

    subgraph API["Backend API (Priyam — backend/)"]
        GW["FastAPI Gateway (POST /check, GET /health)"]
        LOCK["Idempotency & Anti-Stacking Lock"]
        POLICY["Hard Policy Gate (DTI, Max Loans, Overdue)"]
        COUNTER["Smart Counter-Offer Engine (Co-Pay / 24h Cool-Off)"]
        KFS["RBI Key Fact Statement (KFS) Generator"]
        DB[(SQLite / Postgres)]
    end

    subgraph ML["AI & Scoring (Samir — data_ml/)"]
        SYN["Synthetic Indian Borrower Data"]
        LGBM["LightGBM Default Scorer + SHAP"]
    end

    UI -->|"JSON + Idempotency Key"| GW
    GW --> LOCK
    LOCK <--> DB
    GW --> POLICY
    POLICY --> LGBM
    SYN -.->|"Offline Training"| LGBM
    LGBM -->|"risk_score + reasons"| COUNTER
    COUNTER --> KFS
    KFS --> DB
    COUNTER -->|"200 OK Decision"| UI
    GW -.->|"Failure / Timeout"| ERR["503 Fail-Closed"]
```

## Fail-Closed & Data-Flow Rules
- Every checkout request carries an `idempotency_key` so parallel tabs cannot stack BNPL limits.
- Deterministic policy and velocity checks run before ML scoring; any lock, DB, or scoring error returns HTTP `503` (never silently approves).
- Counter-offers convert borderline/over-leveraged carts into **UPI + BNPL co-pay splits** or a **24-hour price-lock cool-off**, paired with a KFS summary.