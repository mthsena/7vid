"""Engine e sessões assíncronas do SQLAlchemy (PostgreSQL em produção; SQLite nos testes)."""

from collections.abc import AsyncIterator

from sqlalchemy import event
from sqlalchemy.ext.asyncio import AsyncEngine, AsyncSession, async_sessionmaker, create_async_engine
from sqlalchemy.orm import DeclarativeBase

from .config import settings


class Base(DeclarativeBase):
    pass


_engine: AsyncEngine | None = None
_sessions: async_sessionmaker[AsyncSession] | None = None


def configure(url: str | None = None) -> async_sessionmaker[AsyncSession]:
    global _engine, _sessions
    _engine = create_async_engine(url or settings().database_url, pool_pre_ping=True)
    if _engine.dialect.name == "sqlite":  # testes: o SQLite só respeita ON DELETE CASCADE com a pragma ligada

        @event.listens_for(_engine.sync_engine, "connect")
        def _fk(conn, _record):  # type: ignore[no-untyped-def]
            cur = conn.cursor()
            cur.execute("PRAGMA foreign_keys=ON")
            cur.close()

    _sessions = async_sessionmaker(_engine, expire_on_commit=False)
    return _sessions


def engine() -> AsyncEngine:
    if _engine is None:
        configure()
    assert _engine is not None
    return _engine


def sessions() -> async_sessionmaker[AsyncSession]:
    if _sessions is None:
        configure()
    assert _sessions is not None
    return _sessions


async def get_db() -> AsyncIterator[AsyncSession]:
    async with sessions()() as db:
        yield db
