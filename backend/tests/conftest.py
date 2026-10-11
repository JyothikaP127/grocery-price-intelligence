"""Pytest fixtures.

Tests run against a REAL PostgreSQL database (not SQLite) so that native
enum types, numeric precision, and constraint behavior are actually
exercised — not just ORM-level logic. Point TEST_DATABASE_URL (in
backend/.env) at a database used ONLY for tests; this fixture runs real
Alembic migrations against it and wipes/reseeds it every session.
"""
import os
import uuid
from pathlib import Path

from dotenv import dotenv_values

BACKEND_DIR = Path(__file__).resolve().parent.parent
_env_values = dotenv_values(BACKEND_DIR / ".env") if (BACKEND_DIR / ".env").exists() else {}

TEST_DATABASE_URL = os.environ.get("TEST_DATABASE_URL") or _env_values.get("TEST_DATABASE_URL")
if not TEST_DATABASE_URL:
    raise RuntimeError(
        "TEST_DATABASE_URL is not set. Copy backend/.env.example to backend/.env and set "
        "TEST_DATABASE_URL to a Postgres database used ONLY for tests (never your dev/prod DB)."
    )
# Must happen before any `app.*` import: app.db.session builds its engine
# from get_settings().database_url at import time.
os.environ["DATABASE_URL"] = TEST_DATABASE_URL

import pytest  # noqa: E402
from alembic import command  # noqa: E402
from alembic.config import Config  # noqa: E402
from fastapi.testclient import TestClient  # noqa: E402
from sqlalchemy.orm import Session  # noqa: E402

from app.core.config import get_settings  # noqa: E402
from app.db.session import SessionLocal  # noqa: E402
from app.main import app  # noqa: E402
from app.seed.seed import run as seed_run  # noqa: E402

get_settings.cache_clear()


def _alembic_config() -> Config:
    cfg = Config(str(BACKEND_DIR / "alembic.ini"))
    cfg.set_main_option("script_location", str(BACKEND_DIR / "alembic"))
    return cfg


@pytest.fixture(scope="session", autouse=True)
def _migrated_and_seeded_database():
    cfg = _alembic_config()
    command.upgrade(cfg, "head")
    seed_run(reset=True)
    yield
    command.downgrade(cfg, "base")


@pytest.fixture
def db() -> Session:
    session = SessionLocal()
    try:
        yield session
    finally:
        session.close()


@pytest.fixture
def client() -> TestClient:
    return TestClient(app)


@pytest.fixture
def make_user(client: TestClient):
    """Returns a callable that registers+logs in a fresh, unique user and
    returns {"headers": {...Authorization...}, "email": ...}. Used by
    favorites/shopping-list/basket tests that need one or more real,
    independent authenticated users (e.g. to test cross-user isolation)."""
    def _make(password: str = "correct-horse-1") -> dict:
        email = f"test-user-{uuid.uuid4().hex}@example.com"
        register_resp = client.post("/auth/register", json={"email": email, "password": password})
        assert register_resp.status_code == 201, register_resp.text
        login_resp = client.post("/auth/login", json={"email": email, "password": password})
        assert login_resp.status_code == 200, login_resp.text
        token = login_resp.json()["access_token"]
        return {"headers": {"Authorization": f"Bearer {token}"}, "email": email}

    return _make
