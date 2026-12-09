"""Testes sem rede nem custo: SQLite temporário, fila em memória e login Google simulado."""

import os
import uuid
from pathlib import Path

import pytest

os.environ.update(
    SEVENVID_COOKIE_SECURE="false",
    SEVENVID_ENVIRONMENT="test",
    SEVENVID_STRIPE_WEBHOOK_SECRET="whsec_test",
    SEVENVID_MAX_ACCOUNTS_PER_DEVICE="2",
    SEVENVID_MAX_ACCOUNTS_PER_IP="0",
)

import httpx  # noqa: E402

from app import db as database  # noqa: E402
from app.config import settings  # noqa: E402
from app.db import Base  # noqa: E402
from app.main import create_app  # noqa: E402
from app.queue import MemoryQueue  # noqa: E402
from app.routers import auth as auth_router  # noqa: E402


@pytest.fixture
async def sessions(tmp_path: Path):
    settings.cache_clear()
    factory = database.configure(f"sqlite+aiosqlite:///{tmp_path / 'server.db'}")
    async with database.engine().begin() as conn:
        await conn.run_sync(Base.metadata.create_all)
    yield factory
    await database.engine().dispose()


@pytest.fixture
def queue() -> MemoryQueue:
    return MemoryQueue()


@pytest.fixture
async def client(sessions, queue, monkeypatch):
    async def fake_verify(credential: str) -> dict:
        email = credential.removeprefix("google-token-")
        return {"sub": "sub-" + email, "email": email, "email_verified": True, "name": email.split("@")[0]}

    monkeypatch.setattr(auth_router, "verify_google_token", fake_verify)
    app = create_app(queue)
    app.state.queue = queue
    transport = httpx.ASGITransport(app=app)
    async with httpx.AsyncClient(transport=transport, base_url="http://test") as c:
        yield c


async def login(client: httpx.AsyncClient, email: str = "ana@example.com", device: str | None = None) -> dict:
    r = await client.post(
        "/api/auth/google",
        json={"credential": "google-token-" + email},
        headers={"X-Device-Id": device or "device-" + uuid.uuid4().hex},
    )
    assert r.status_code == 200, r.text
    return r.json()


BRIEF = {"theme": "Café especial", "audience": "Iniciantes", "purpose": "Reels"}
