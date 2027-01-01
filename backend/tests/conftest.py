import os
import tempfile
import uuid
from collections.abc import Generator
from pathlib import Path

import pytest
from fastapi.testclient import TestClient

_TEST_DB_PATH = Path(tempfile.gettempdir()) / f"mandate_intel_test_{uuid.uuid4().hex}.db"
os.environ["DATABASE_URL"] = f"sqlite:///{_TEST_DB_PATH.as_posix()}"
os.environ["JWT_SECRET_KEY"] = "pytest-ephemeral-secret-key-32-bytes-minimum"
os.environ["DEMO_USER_PASSWORD"] = "TestUserPass123!"
os.environ["DEMO_ANALYST_PASSWORD"] = "TestAnalystPass123!"
os.environ["DEMO_ADMIN_PASSWORD"] = "TestAdminPass123!"

from app.db.session import engine
from app.main import app


@pytest.fixture(scope="session")
def client() -> Generator[TestClient, None, None]:
    with TestClient(app) as test_client:
        yield test_client
    engine.dispose()
    for suffix in ("", "-wal", "-shm"):
        candidate = Path(f"{_TEST_DB_PATH}{suffix}")
        if candidate.exists():
            candidate.unlink(missing_ok=True)


def login_headers(client: TestClient, username: str, password: str) -> dict[str, str]:
    resp = client.post(
        "/auth/login",
        json={"username": username, "password": password},
    )
    assert resp.status_code == 200, resp.text
    token = resp.json()["access_token"]
    return {"Authorization": f"Bearer {token}"}


@pytest.fixture(scope="session")
def user_headers(client: TestClient) -> dict[str, str]:
    return login_headers(client, "demo_user", os.environ["DEMO_USER_PASSWORD"])


@pytest.fixture(scope="session")
def analyst_headers(client: TestClient) -> dict[str, str]:
    return login_headers(client, "demo_analyst", os.environ["DEMO_ANALYST_PASSWORD"])
