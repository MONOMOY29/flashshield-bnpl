from sqlalchemy import text

from app.db.session import Base, engine
from app.models import entities  # noqa: F401 - ensures models are registered on Base.metadata

IMMUTABILITY_TRIGGERS = [
    """
    CREATE TRIGGER IF NOT EXISTS prevent_audit_log_update
    BEFORE UPDATE ON audit_logs
    BEGIN
        SELECT RAISE(ABORT, 'audit_logs is immutable: UPDATE is forbidden');
    END;
    """,
    """
    CREATE TRIGGER IF NOT EXISTS prevent_audit_log_delete
    BEFORE DELETE ON audit_logs
    BEGIN
        SELECT RAISE(ABORT, 'audit_logs is immutable: DELETE is forbidden');
    END;
    """,
]


def init_db() -> None:
    Base.metadata.create_all(bind=engine)
    with engine.begin() as conn:
        for ddl in IMMUTABILITY_TRIGGERS:
            conn.execute(text(ddl))
