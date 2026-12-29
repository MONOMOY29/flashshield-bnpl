# FlashShield BNPL — Real-Time Flash-Sale Lending & Responsible Underwriting

**Showdownn 2027 (Mukti 2027, NIT Durgapur) — Track 1: FinTech**

## Overview
FlashShield BNPL is a real-time credit underwriting and anti-debt-trap engine built for high-concurrency e-commerce flash sales. It prevents multi-tab BNPL loan stacking in sub-100ms, scores thin-file borrowers with explainable ML, converts risky over-borrowing into safe **UPI + BNPL Co-Pay Splits** or **24-Hour Price-Lock Cool-Offs**, and generates RBI-compliant **Key Fact Statements (KFS)**.

## Project Structure
- `data_ml/` — Synthetic dataset generator, LightGBM default model, SHAP explainer (`Samir`)
- `backend/` — FastAPI underwriting service, atomic anti-stacking locks, KFS generator (`Priyam`)
- `frontend/` — React live checkout simulator & flash-sale risk command center (`Sanchayan`)
- `docs/` — System architecture diagrams, Round 1 PPT, and pitch deck (`Monomoy`)

## Quick Start (Local Development)
1. **Clone the repository:**
   ```bash
   git clone https://github.com/MONOMOY29/flashshield-bnpl.git
   cd flashshield-bnpl
   ```
2. **Backend (`backend/`):**
   ```bash
   python -m venv .venv
   .\.venv\Scripts\Activate.ps1
   pip install -r backend/requirements.txt
   python -m uvicorn backend.main:app --reload --port 8000
   ```
3. **Frontend (`frontend/`):**
   ```bash
   cd frontend
   npm install
   npm run dev
   ```

## Team
- **Sanchayan** — Team Lead,Frontend & Live Interactive Dashboard UI
- **Monomoy Dikshit** —  System Architecture, Round 1 PPT & Stage Pitch
- **Samir** — AI/ML Underwriting Model, SHAP Explainability & Synthetic Data
- **Priyam** — Backend APIs, Anti-Stacking Concurrency Locks & Database
