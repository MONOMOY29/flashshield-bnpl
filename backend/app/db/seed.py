from sqlalchemy import select
from sqlalchemy.orm import Session

from app.core.security import hash_password
from app.models.entities import User

DEMO_USERS = [
    ("demo_user", "UserPass123!", "user"),
    ("demo_analyst", "AnalystPass123!", "analyst"),
    ("demo_admin", "AdminPass123!", "admin"),
]


def seed_demo_users(db: Session) -> None:
    created_any = False
    for username, password, role in DEMO_USERS:
        exists = db.execute(
            select(User).where(User.username == username)
        ).scalar_one_or_none()
        if exists is None:
            db.add(
                User(
                    username=username,
                    hashed_password=hash_password(password),
                    role=role,
                )
            )
            created_any = True
    if created_any:
        db.commit()
