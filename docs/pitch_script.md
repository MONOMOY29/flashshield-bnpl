# Mandate Intelligence + Recovery — Pitch, Live Demo & Judge Q&A Guide

**Event:** Showdownn 2027 (Mukti 2027, NIT Durgapur) — Track 1: FinTech (PS 3)
**Team:** Sanchayan Saha (Team Leader, Frontend) • Samir Kumar Shaw (ML & Recovery Ring) • Priyam (Backend & Guardrails) • Monomoy Dikshit (Architecture, Docs & Pitch)

---

## 1. The 1-Minute Stage Pitch (~140 words — 55 seconds)

> "Most UPI tools—including NPCI's own MyUPI and UPI Help—already let users list or cancel recurring mandates. The real gap isn't visibility; it's recognizing when recurring-payment behavior turns suspicious, and knowing what evidence-backed action to take.
>
> We built **Mandate Intelligence + Recovery**, an explainable financial protection layer demonstrated on synthetic and user-imported records. It works in three stages:
>
> First, **Prevent**: we learn each mandate's normal amount and cadence using policy rules, statistical baselines, Isolation Forest, and a NetworkX entity graph.
>
> Second, **Restraint**: an anomaly is never treated as automatic proof of fraud—every alert shows confidence, reason codes, and benign counter-evidence.
>
> Third, **Investigate and Respond**: only after explicit human approval and granular consent (`trace`, `share`, `link`), our AI triage agent bridges into **Recovery Ring** to verify UTRs, trace synthetic fund flows, and assemble a structured complaint packet.
>
> No fake bank-freeze claims—just explainable detection, user consent, and accountable action."

---

## 2. The 3-Minute Live Demo Script (Scenarios A to E)

*(Driver: Sanchayan on `http://localhost:5173` | Narrator: Monomoy | Backup Q&A: Samir on ML/Recovery Ring, Priyam on FastAPI/Auth)*

### [0:00 – 0:30] Dashboard Overview & Guardrails
* **Show:** Overview screen (`20 Mandates Monitored`, Risk Distribution chart, Dark/Light mode toggle).
* **Say:** "This is our Consumer Protection Dashboard running on synthetic recurring-mandate records. Notice we never claim direct bank access or automatic payment blocking—every flagged event enters a human review queue."

### [0:30 – 1:10] Scenario A (Normal) → Scenario B (Amount Change)
* **Click:** **Scenario A — Normal** (`₹199/month`, steady merchant/cadence) → point out `Safe / No Alert`.
* **Click:** **Scenario B — Amount Change** (`StreamX Media`, `₹199 → ₹799`, `+301%` jump).
* **Point out:** Risk Score (`0.82`), Confidence (`88%`), **Reason Codes**, and the **Counter-Evidence** card right beside it.
* **Say:** "Unlike a black-box score, the user immediately sees *why* it fired, how confident the model is, and any benign counter-signals before deciding."

### [1:10 – 1:50] Scenario C (Frequency Shift) → Scenario E (False-Positive Restraint)
* **Click:** **Scenario C — Frequency Shift** → show burst debit velocity flagged for cadence review.
* **Click:** **Scenario E — False Positive** (legitimate merchant with many unrelated small-value payers).
* **Say:** "Scenario E proves restraint: naive volume rules accuse legitimate merchants. Our engine surfaces counter-evidence and avoids a false accusation."

### [1:50 – 2:45] Scenario D (Linked Incident) → Human-Approved Recovery Ring Bridge
* **Click:** **Scenario D — Linked Incident** (multiple synthetic victims linked to a shared downstream payee/URL).
* **Show:** Consent switches (`trace`, `share`, `link`) and **Review in Approval Centre** / **Open Risk Investigation**.
* **Say:** "Only when the user explicitly approves—verified by server-side approval tokens and written to an immutable audit log—does our MCP triage agent open a scoped **Recovery Ring** case to verify UTRs, run FIFO fund tracing, and prepare the complaint evidence packet."

### [2:45 – 3:00] Close
* **Say:** "Prevent, investigate, respond—built on a clean four-module contract and measurable synthetic benchmarks. Happy to take questions."

---

## 3. Judge Q&A Cheat Sheet (Top 6 Tough Questions)

### Q1: "Doesn't NPCI MyUPI / UPI Help already solve recurring mandates?"
* **Answer:** "MyUPI and UPI Help solve mandate visibility, lifecycle actions, and basic grievance support. We intentionally did *not* rebuild a mandate manager. Our layer sits above mandate history to model normal user behavior, detect cross-case entity links, explain counter-evidence, and package forensic evidence when an incident is confirmed."

### Q2: "Can your system actually block a debit or freeze a scammer's bank account?"
* **Answer:** "No—and we list that explicitly as a non-goal. No hackathon app has live NPCI/bank freeze authority. Instead, we generate explainable review prompts and human-approved evidence packets that help consumers and bank fraud-ops act much faster with verified facts."

### Q3: "Why not auto-block whenever Isolation Forest flags an anomaly?"
* **Answer:** "Because an anomaly is not proof of fraud—a user might upgrade a subscription tier or buy from a busy legitimate merchant. Auto-blocking destroys trust through false positives. Showing uncertainty and benign counter-evidence keeps false alarms low while preserving user control."

### Q4: "How do you protect user privacy when correlating linked incidents across victims?"
* **Answer:** "Through explicit, granular consent gates enforced on the backend—`trace`, `share`, and `link`. A Recovery Ring case only receives the minimum mandate and merchant context authorized for that incident, and cross-case linking only runs when consent is enabled."

### Q5: "What stops your AI agent from hallucinating account balances or triggering actions on its own?"
* **Answer:** "Strict separation of responsibilities: deterministic Python/Node services own all risk calculations, UTR checks, and FIFO fund tracing. The AI agent only orchestrates permitted MCP tools, cannot invent financial facts, and every sensitive action is blocked behind a server-verified human approval token—never a client-side hint."

### Q6: "How do you evaluate accuracy if you are using synthetic data?"
* **Answer:** "We evaluate on a labelled synthetic test suite containing deliberately planted anomalies (amount jumps, burst debits, linked rings) alongside benign look-alike merchants. We measure precision, recall, benign false-positive rate, detection latency, UTR/FIFO trace consistency, and consent-enforcement tests—and publish only measured results, never invented numbers."