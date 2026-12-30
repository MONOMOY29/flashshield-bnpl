# Mandate Intelligence + Recovery — System Architecture (Showdownn 2027, PS 3)

```mermaid
flowchart LR
    subgraph Client["Frontend (Sanchayan — frontend/)"]
        UI["Consumer Dashboard, Mandate Timeline, Alert Cards & Approval Queue"]
    end

    subgraph API["Backend & Guardrails (Priyam — backend/)"]
        GW["FastAPI Risk API (POST /analyze, GET /health)"]
        CONSENT["Consent Gate (trace / share / link)"]
        AUTH["Server-Side Auth, Approval Tokens & Audit Log"]
        DB[(SQLite / PostgreSQL)]
    end

    subgraph ML["Detection & Graph (Samir — data_ml/)"]
        SYN["Synthetic Mandate & Debit Registry"]
        BASE["Behavioral Baseline & Policy Rules"]
        ISO["Isolation Forest + Counter-Evidence"]
        GRAPH["Entity Graph (NetworkX)"]
    end

    subgraph REC["Recovery Ring Bridge (samirkshaw/recovery-ring)"]
        AGENT["AI Triage Agent (MCP Tools — Human Approved)"]
        TRACE["UTR Verification, FIFO Trace & Complaint Packet"]
    end

    UI -->|"Mandate Event + Consent"| GW
    GW --> CONSENT
    CONSENT --> BASE
    BASE --> ISO
    ISO --> GRAPH
    SYN -.->|"Offline Calibration"| BASE
    GRAPH -->|"risk_score, reasons, counter-evidence"| GW
    GW --> AUTH
    AUTH <--> DB
    GW -->|"200 OK Review Prompt"| UI
    UI -->|"Explicit Human Approval"| AGENT
    AGENT --> TRACE
    TRACE --> DB
```

## Core Guardrails
- **Review, Not Auto-Block:** Alerts surface evidence, uncertainty, and benign counter-evidence; no automatic debit cancellation, bank freeze, or guaranteed fund recovery is claimed[cite: 8, 11, 12, 14, 21].
- **Consent-Scoped Escalation:** Recovery Ring case creation only carries the minimum mandate/incident context authorized by the user's consent flags[cite: 13, 14].
- **Server-Side Accountability:** Approval tokens and audit entries are persisted in `backend/` rather than trusted from client hints[cite: 17, 21].