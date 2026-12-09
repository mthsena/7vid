"""Sessões, dispositivos e verificação do login Google.

Sessão: token aleatório entregue em cookie httpOnly (web) ou como Bearer (app); o banco guarda só o SHA-256, então um
vazamento do banco não entrega sessões. Sair revoga a sessão no servidor.
Dispositivo: o cliente envia X-Device-Id (identificador estável gerado e guardado no aparelho); o servidor guarda só o
hash. Navegadores não expõem IMEI; no app iOS, use o identifierForVendor + App Attest/DeviceCheck no mesmo cabeçalho.
"""

import hashlib
import secrets
from datetime import timedelta
from typing import Any

from fastapi import Depends, Request
from fastapi.concurrency import run_in_threadpool
from sqlalchemy import func, select
from sqlalchemy.ext.asyncio import AsyncSession

from .config import settings
from .db import get_db
from .errors import AppError
from .models import AuthSession, Device, User, utcnow


def sha256(value: str) -> str:
    return hashlib.sha256(value.encode()).hexdigest()


def client_ip(request: Request) -> str | None:
    # Atrás de proxy reverso, configure o uvicorn com --proxy-headers e --forwarded-allow-ips do proxy.
    return request.client.host if request.client else None


def device_hash(request: Request) -> str:
    raw = (request.headers.get("x-device-id") or "").strip()
    if not 16 <= len(raw) <= 200:
        raise AppError("device_required", 400)
    return sha256(raw)


async def verify_google_token(credential: str) -> dict[str, Any]:
    """Confere assinatura, emissor, validade e audiência do ID token do Google Identity Services."""
    from google.auth.transport import requests as google_requests  # noqa: PLC0415
    from google.oauth2 import id_token  # noqa: PLC0415

    audiences = settings().google_client_ids
    if not audiences:
        raise AppError("invalid_google_token", 401)
    try:
        info = await run_in_threadpool(id_token.verify_oauth2_token, credential, google_requests.Request(), None)
    except ValueError as e:
        raise AppError("invalid_google_token", 401) from e
    if info.get("aud") not in audiences or not info.get("email_verified"):
        raise AppError("invalid_google_token", 401)
    return info


async def check_signup_allowed(db: AsyncSession, device: str, ip: str | None) -> None:
    """Antiabuso: limita contas novas por dispositivo e por IP na janela configurada (0 desliga cada limite)."""
    cfg = settings()
    since = utcnow() - timedelta(days=cfg.abuse_window_days)
    if cfg.max_accounts_per_device:
        n = await db.scalar(
            select(func.count()).select_from(User).where(User.signup_device == device, User.created_at >= since)
        )
        if (n or 0) >= cfg.max_accounts_per_device:
            raise AppError("device_limit", 429)
    if cfg.max_accounts_per_ip and ip:
        n = await db.scalar(
            select(func.count()).select_from(User).where(User.signup_ip == ip, User.created_at >= since)
        )
        if (n or 0) >= cfg.max_accounts_per_ip:
            raise AppError("device_limit", 429)


async def touch_device(db: AsyncSession, user: User, device: str, ip: str | None, user_agent: str) -> Device:
    row = await db.scalar(select(Device).where(Device.user_id == user.id, Device.device_hash == device))
    if row is None:
        row = Device(user_id=user.id, device_hash=device)
        db.add(row)
    row.last_ip, row.user_agent, row.last_seen = ip, user_agent[:500], utcnow()
    await db.flush()
    return row


async def open_session(db: AsyncSession, user: User, device: Device, ip: str | None) -> str:
    token = secrets.token_urlsafe(32)
    db.add(
        AuthSession(
            user_id=user.id,
            token_hash=sha256(token),
            device_id=device.id,
            ip=ip,
            expires_at=utcnow() + timedelta(days=settings().session_days),
        )
    )
    return token


def session_token(request: Request) -> str | None:
    auth = request.headers.get("authorization", "")
    if auth.lower().startswith("bearer "):
        return auth[7:].strip() or None
    return request.cookies.get(settings().session_cookie)


async def current_session(request: Request, db: AsyncSession = Depends(get_db)) -> AuthSession:
    token = session_token(request)
    if not token:
        raise AppError("unauthenticated", 401)
    s = await db.scalar(select(AuthSession).where(AuthSession.token_hash == sha256(token)))
    if s is None or s.revoked_at is not None or s.expires_at <= utcnow():
        raise AppError("unauthenticated", 401)
    user = await db.get(User, s.user_id)
    if user is None or user.blocked:
        raise AppError("account_blocked" if user else "unauthenticated", 403 if user else 401)
    return s


async def current_user(s: AuthSession = Depends(current_session), db: AsyncSession = Depends(get_db)) -> User:
    user = await db.get(User, s.user_id)
    assert user is not None
    return user
