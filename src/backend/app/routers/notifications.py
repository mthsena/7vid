"""Avisos: vídeo pronto, falha, aprovação pendente, créditos adicionados. O frontend consulta /notifications."""

from fastapi import APIRouter, Depends, Query
from sqlalchemy import select, update
from sqlalchemy.ext.asyncio import AsyncSession

from ..db import get_db
from ..errors import AppError
from ..models import Notification, User, utcnow
from ..schemas import NotificationOut
from ..security import current_user

router = APIRouter(prefix="/notifications", tags=["notifications"])


@router.get("", response_model=list[NotificationOut])
async def list_notifications(
    unread: bool = False,
    limit: int = Query(30, ge=1, le=100),
    user: User = Depends(current_user),
    db: AsyncSession = Depends(get_db),
):
    q = select(Notification).where(Notification.user_id == user.id)
    if unread:
        q = q.where(Notification.read_at.is_(None))
    return (await db.scalars(q.order_by(Notification.created_at.desc()).limit(limit))).all()


@router.post("/{notification_id}/read", status_code=204)
async def mark_read(
    notification_id: str, user: User = Depends(current_user), db: AsyncSession = Depends(get_db)
) -> None:
    n = await db.get(Notification, notification_id)
    if n is None or n.user_id != user.id:
        raise AppError("not_found", 404)
    n.read_at = n.read_at or utcnow()
    await db.commit()


@router.post("/read-all", status_code=204)
async def mark_all_read(user: User = Depends(current_user), db: AsyncSession = Depends(get_db)) -> None:
    await db.execute(
        update(Notification)
        .where(Notification.user_id == user.id, Notification.read_at.is_(None))
        .values(read_at=utcnow())
    )
    await db.commit()
