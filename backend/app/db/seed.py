from sqlalchemy import select
from sqlalchemy.orm import Session

from app.core.config import settings
from app.core.security import hash_password
from app.models.entities import User


def seed_demo_users(db: Session) -> None:
    configured_users = [
        ("demo_user", settings.demo_user_password, "user"),
        ("demo_analyst", settings.demo_analyst_password, "analyst"),
        ("demo_admin", settings.demo_admin_password, "admin"),
    ]

    created_any = False
    for username, password, role in configured_users:
        if not password:
            continue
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
