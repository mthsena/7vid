"""Painel: números e séries para os gráficos das criações do cliente."""

from datetime import timedelta
from typing import Any

from fastapi import APIRouter, Depends, Query
from sqlalchemy import func, select
from sqlalchemy.ext.asyncio import AsyncSession

from ..config import settings
from ..db import get_db
from ..models import Project, User, Video, VideoStatus, utcnow
from ..security import current_user
from ..services import balance

router = APIRouter(prefix="/dashboard", tags=["dashboard"])


@router.get("")
async def dashboard(
    days: int = Query(30, ge=7, le=365), user: User = Depends(current_user), db: AsyncSession = Depends(get_db)
) -> dict[str, Any]:
    since = utcnow() - timedelta(days=days)
    by_status = dict(
        (
            await db.execute(select(Video.status, func.count()).where(Video.user_id == user.id).group_by(Video.status))
        ).all()
    )
    recent = (
        await db.execute(
            select(Video.created_at, Video.status, Video.spent_credits).where(
                Video.user_id == user.id, Video.created_at >= since
            )
        )
    ).all()
    series: dict[str, dict[str, int]] = {}
    for created, status, spent in recent:  # agregação por dia em Python: igual em PostgreSQL e SQLite
        day = series.setdefault(created.date().isoformat(), {"created": 0, "completed": 0, "credits": 0})
        day["created"] += 1
        day["completed"] += status == VideoStatus.completed.value
        day["credits"] += spent
    by_project = (
        await db.execute(
            select(Project.name, func.count(Video.id))
            .join(Video, Video.project_id == Project.id)
            .where(Project.user_id == user.id)
            .group_by(Project.name)
            .order_by(func.count(Video.id).desc())
            .limit(8)
        )
    ).all()
    return {
        "credits": await balance(db, user.id),
        "credits_enforced": settings().credits_enforced,
        "totals": {
            "videos": sum(by_status.values()),
            "projects": await db.scalar(select(func.count()).select_from(Project).where(Project.user_id == user.id)),
            "credits_spent": await db.scalar(
                select(func.coalesce(func.sum(Video.spent_credits), 0)).where(Video.user_id == user.id)
            ),
        },
        "by_status": {s.value: by_status.get(s.value, 0) for s in VideoStatus},
        "daily": [{"date": d, **v} for d, v in sorted(series.items())],
        "by_project": [{"project": n, "videos": c} for n, c in by_project],
    }
