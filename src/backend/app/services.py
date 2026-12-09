"""Regras de créditos e notificações compartilhadas por rotas e worker."""

from typing import Any

from sqlalchemy import func, select
from sqlalchemy.exc import IntegrityError
from sqlalchemy.ext.asyncio import AsyncSession

from .models import CreditKind, CreditTransaction, Notification


async def balance(db: AsyncSession, user_id: str) -> int:
    total = await db.scalar(
        select(func.coalesce(func.sum(CreditTransaction.amount), 0)).where(CreditTransaction.user_id == user_id)
    )
    return int(total or 0)


async def add_credits(
    db: AsyncSession,
    user_id: str,
    amount: int,
    kind: CreditKind,
    reference: str | None,
    description: str = "",
    video_id: str | None = None,
) -> bool:
    """Lança no razão. Com reference, é idempotente: um evento repetido (webhook reenviado) não lança de novo.
    Devolve False quando o lançamento já existia."""
    if reference and await db.scalar(select(CreditTransaction.id).where(CreditTransaction.reference == reference)):
        return False
    try:
        async with db.begin_nested():
            db.add(
                CreditTransaction(
                    user_id=user_id,
                    amount=amount,
                    kind=kind.value,
                    reference=reference,
                    description=description,
                    video_id=video_id,
                )
            )
    except IntegrityError:  # corrida entre duas entregas do mesmo evento: a outra já lançou
        return False
    return True


def notify(db: AsyncSession, user_id: str, kind: str, video_id: str | None = None, **payload: Any) -> None:
    db.add(Notification(user_id=user_id, kind=kind, video_id=video_id, payload=payload))
