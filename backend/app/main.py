from contextlib import asynccontextmanager

from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware

from app.api.analyze import router as analyze_router
from app.api.audit import router as audit_router
from app.api.auth import router as auth_router
from app.api.escalations import router as escalations_router
from app.db.init_db import init_db
from app.db.seed import seed_demo_baseline_history, seed_demo_users
from app.db.session import SessionLocal


@asynccontextmanager
async def lifespan(_app: FastAPI):
    init_db()
    db = SessionLocal()
    try:
        seed_demo_users(db)
        seed_demo_baseline_history(db)
    finally:
        db.close()
    yield


app = FastAPI(
    title="Mandate Intelligence + Recovery API",
    version="0.1.0",
    description="Explainable, consent-driven UPI recurring-payment protection & audit layer.",
    lifespan=lifespan,
)

app.add_middleware(
    CORSMiddleware,
    allow_origins=[
        "http://localhost:5173",
        "http://127.0.0.1:5173",
    ],
    allow_credentials=True,
    allow_methods=["GET", "POST", "PUT", "PATCH", "DELETE", "OPTIONS"],
    allow_headers=["Authorization", "Content-Type", "Accept"],
)


app.include_router(auth_router)
app.include_router(analyze_router)
app.include_router(escalations_router)
app.include_router(audit_router)


@app.get("/health")
def health_check() -> dict[str, str]:
    return {"status": "ok", "service": "mandate-intelligence-backend"}