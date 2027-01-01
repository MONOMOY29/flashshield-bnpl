# 3-Minute Pitch Script — FinTech PS 2

**Project:** Mandate Intelligence + Recovery — Authorization-Time UPI AutoPay & Subscription-Trap Firewall  
**Event:** Showdownn 2027 (Mukti 2027, NIT Durgapur) — Track 1: FinTech, Problem Statement 2

---

## 1. Hook & Problem (0:00 – 0:40)
"Most consumers today have a dozen active UPI AutoPay mandates and card-on-file subscriptions—OTT apps, SaaS trials, gym passes, alongside essential bills like electricity, broadband, SIPs, and loan EMIs.

Two failures hit them every month:
1. **Silent billing traps:** A ₹99 trial quietly jumps to ₹1,999, or a merchant fires automated retries at 3 AM right after salary credit until a debit slips through. By the time a bank SMS arrives, the money is already gone.
2. **Blunt autopay blocking:** Turning off all autopay breaks essential variable bills—causing power cutoffs, late fees, and credit-score hits.

We built an **authorization-time recurring-mandate firewall** that inspects incoming debit requests *before* payment, stops subscription traps with explainable evidence, and never auto-declines critical bills."

---

## 2. How It Works — Authorization-Time Architecture (0:40 – 1:25)
"When an incoming recurring debit request arrives at our FastAPI backend (`POST /analyze`):
1. **Auth & Consent First:** Every request requires a Bearer JWT (`POST /auth/login`). Server-side consent scoping strips unconsented `trace` or `link` telemetry *before* scoring even starts.
2. **Explainable Rules & Graph Scoring (`data_ml/`):** Our engine checks the debit against original `trial_amount_inr`, `agreed_amount_inr`, historical SQLite baselines, off-peak retry loops after `last_salary_credit_at`, and shared downstream payee/URL links.
3. **Critical-Bill Restraint:** If `bill_category` is `electricity`, `broadband`, `sip`, or `emi`, a hard guardrail ensures amount variance *never* triggers `recommend_decline`—it surfaces counter-evidence and routes to `allow` or `hold_for_approval`.
4. **Human-Approved Recovery Ring:** For linked scam mandates, escalation requires explicit `share` consent and a single-use approval token, recorded in an immutable hash-chained audit log."

---

## 3. Live Prototype Walkthrough (1:25 – 2:25)
"In our React dashboard (8 screens wired to FastAPI on port 8000), we demonstrate five authorization-time scenarios:
- **A. Steady OTT Mandate (₹199):** Matches baseline → `allow` / `normal`.
- **B. Silent Trial-to-Paid Jump (₹99 → ₹1,999):** Flags the post-trial hike with exact ratio and reason codes → `recommend_decline` / `high_review`.
- **C. 3 AM Post-Salary Retry Loop:** Catches repeated off-peak retry attempts shortly after salary credit → `recommend_decline` / `high_review`.
- **D. Linked Fraud-Ring Mandate:** With `link` and `share` consent enabled, prepares a human-approved Recovery Ring evidence packet.
- **E. Higher Summer Electricity Bill:** Even when the bill doubles, our critical-bill guardrail applies restraint and surfaces counter-evidence → `hold_for_approval` instead of a damaging auto-decline."

---

## 4. Guardrails, Metrics & Close (2:25 – 3:00)
"We designed this honestly as a working prototype: all authorization requests and benchmarks run on synthetic data with **no live NPCI or bank claims**, **zero secrets in Git**, and **human approval always required**.

*(Insert final measured synthetic recall, false-positive rate on critical bills, and latency from `data_ml/` evaluation once locked.)*

With pre-debit inspection, explainable counter-evidence, and hard critical-bill protection, users stay protected from silent subscription traps without ever missing an essential bill. Thank you."