"""Login com Google, sessão atual e saída."""

from fastapi import APIRouter, Depends, Request, Response
from sqlalchemy import select, update
from sqlalchemy.ext.asyncio import AsyncSession

from ..config import settings
from ..db import get_db
from ..errors import AppError
from ..models import AuthSession, CreditKind, User, utcnow
from ..schemas import GoogleLogin, MeOut, MeUpdate, UserOut
from ..security import (
    check_signup_allowed,
    client_ip,
    current_session,
    current_user,
    device_hash,
    open_session,
    touch_device,
    verify_google_token,
)
from ..services import add_credits, balance

router = APIRouter(prefix="/auth", tags=["auth"])


def set_cookie(response: Response, token: str) -> None:
    cfg = settings()
    response.set_cookie(
        cfg.session_cookie,
        token,
        max_age=cfg.session_days * 86400,
        httponly=True,
        secure=cfg.cookie_secure,
        samesite="lax",
        path="/",
    )


async def me_payload(db: AsyncSession, user: User) -> MeOut:
    return MeOut(
        user=UserOut.model_validate(user),
        credits=await balance(db, user.id),
        credits_enforced=settings().credits_enforced,
    )


@router.post("/google", response_model=MeOut)
async def google_login(
    body: GoogleLogin, request: Request, response: Response, db: AsyncSession = Depends(get_db)
) -> MeOut:
    device = device_hash(request)
    info = await verify_google_token(body.credential)
    ip = client_ip(request)
    user = await db.scalar(select(User).where(User.google_sub == info["sub"]))
    if user is None:
        user = await db.scalar(select(User).where(User.email == info["email"].lower()))
        if user is not None:
            user.google_sub = info["sub"]  # mesma conta de e-mail verificado: vincula o Google
    if user is None:
        await check_signup_allowed(db, device, ip)
        user = User(
            email=info["email"].lower(),
            name=info.get("name", ""),
            avatar_url=info.get("picture"),
            google_sub=info["sub"],
            locale=(body.locale.value if body.locale else "pt-BR"),
            signup_ip=ip,
            signup_device=device,
        )
        db.add(user)
        await db.flush()
        if settings().signup_credits:
            await add_credits(
                db, user.id, settings().signup_credits, CreditKind.grant, f"signup:{user.id}", "Créditos de boas-vindas"
            )
    if user.blocked:
        raise AppError("account_blocked", 403)
    dev = await touch_device(db, user, device, ip, request.headers.get("user-agent", ""))
    token = await open_session(db, user, dev, ip)
    await db.commit()
    set_cookie(response, token)
    response.headers["X-Session-Token"] = token  # para o app iOS/Android, que usa Bearer em vez de cookie
    return await me_payload(db, user)


@router.post("/signout", status_code=204)
async def signout(
    response: Response, s: AuthSession = Depends(current_session), db: AsyncSession = Depends(get_db)
) -> None:
    s = await db.merge(s)
    s.revoked_at = utcnow()
    await db.commit()
    response.delete_cookie(settings().session_cookie, path="/")


@router.post("/signout-all", status_code=204)
async def signout_all(
    response: Response, user: User = Depends(current_user), db: AsyncSession = Depends(get_db)
) -> None:
    """Encerra a sessão em todos os dispositivos."""
    await db.execute(
        update(AuthSession)
        .where(AuthSession.user_id == user.id, AuthSession.revoked_at.is_(None))
        .values(revoked_at=utcnow())
    )
    await db.commit()
    response.delete_cookie(settings().session_cookie, path="/")


@router.get("/me", response_model=MeOut)
async def me(user: User = Depends(current_user), db: AsyncSession = Depends(get_db)) -> MeOut:
    return await me_payload(db, user)


@router.patch("/me", response_model=MeOut)
async def update_me(body: MeUpdate, user: User = Depends(current_user), db: AsyncSession = Depends(get_db)) -> MeOut:
    user = await db.merge(user)
    user.locale = body.locale.value
    await db.commit()
    return await me_payload(db, user)
