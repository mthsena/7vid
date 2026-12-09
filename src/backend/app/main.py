"""7Vid Server (API do 7VID): `uv run uvicorn app.main:app --reload`."""

from collections.abc import AsyncIterator
from contextlib import asynccontextmanager

from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware

from .config import settings
from .errors import AppError, app_error_handler
from .queue import JobQueue, RabbitQueue
from .routers import auth, billing, catalog, dashboard, notifications, projects, videos


def create_app(queue: JobQueue | None = None) -> FastAPI:
    @asynccontextmanager
    async def lifespan(app: FastAPI) -> AsyncIterator[None]:
        app.state.queue = queue or RabbitQueue()
        yield
        close = getattr(app.state.queue, "close", None)
        if close:
            await close()

    cfg = settings()
    app = FastAPI(
        title="7Vid Server API",
        version="0.1.0",
        lifespan=lifespan,
        docs_url="/docs" if cfg.environment != "production" else None,
        redoc_url=None,
    )
    app.add_middleware(
        CORSMiddleware,
        allow_origins=cfg.cors_origins,
        allow_credentials=True,
        allow_methods=["*"],
        allow_headers=["*"],
        expose_headers=["X-Session-Token"],
    )
    app.add_exception_handler(AppError, app_error_handler)
    for r in (auth, projects, videos, catalog, billing, dashboard, notifications):
        app.include_router(r.router, prefix="/api")

    @app.get("/api/health", tags=["health"])
    async def health() -> dict[str, str]:
        return {"status": "ok"}

    return app


app = create_app()
