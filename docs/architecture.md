# Mandate Intelligence + Recovery — System Architecture (Showdownn 2027, PS 3)

```mermaid
flowchart TB
    subgraph Top["1. Prevention & Detection (data_ml/)"]
        SYN["Synthetic Mandate & Debit Registry"] -.-> BASE["Baseline & Policy Rules"]
        BASE --> ISO["Isolation Forest + Counter-Evidence"] --> GRAPH["Entity Graph (NetworkX)"]
    end
    subgraph Mid["2. API & Guardrails (backend/)"]
        UI["Frontend (frontend/)"] -->|"Event + Consent"| GW["FastAPI (POST /analyze)"]
        GW --> CONSENT["Consent Gate (trace/share/link)"]
        GW --> AUTH["Auth, Approval Tokens & Audit Log"] <--> DB[(SQLite / Postgres)]
    end
    subgraph Bot["3. Recovery Ring Bridge (recovery-ring)"]
        UI -->|"Human Approval"| AGENT["MCP Triage Agent"] --> TRACE["UTR Check, FIFO Trace & Packet"] --> DB
    end
```

## Core Guardrails
- **Review, Not Auto-Block:** Alerts surface evidence, uncertainty, and benign counter-evidence; no automatic debit cancellation, bank freeze, or guaranteed fund recovery is claimed.
- **Consent-Scoped Escalation:** Recovery Ring case creation only carries the minimum mandate/incident context authorized by the user's consent flags.
- **Server-Side Accountability:** Approval tokens and audit entries are persisted in `backend/` rather than trusted from client hints.