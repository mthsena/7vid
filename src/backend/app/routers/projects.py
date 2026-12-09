"""Projetos: só um nome, para organizar os vídeos do cliente."""

from fastapi import APIRouter, Depends
from sqlalchemy import func, select
from sqlalchemy.exc import IntegrityError
from sqlalchemy.ext.asyncio import AsyncSession

from ..db import get_db
from ..errors import AppError
from ..models import Project, User, Video, VideoStatus
from ..schemas import ProjectIn, ProjectOut
from ..security import current_user

router = APIRouter(prefix="/projects", tags=["projects"])
ACTIVE = (VideoStatus.queued.value, VideoStatus.processing.value)


async def owned_project(db: AsyncSession, user: User, project_id: str) -> Project:
    p = await db.get(Project, project_id)
    if p is None or p.user_id != user.id:
        raise AppError("not_found", 404)
    return p


async def with_count(db: AsyncSession, p: Project) -> ProjectOut:
    n = await db.scalar(select(func.count()).select_from(Video).where(Video.project_id == p.id))
    return ProjectOut.model_validate(p).model_copy(update={"video_count": n or 0})


@router.get("", response_model=list[ProjectOut])
async def list_projects(user: User = Depends(current_user), db: AsyncSession = Depends(get_db)) -> list[ProjectOut]:
    counts = (
        select(Video.project_id, func.count().label("n"))
        .where(Video.user_id == user.id)
        .group_by(Video.project_id)
        .subquery()
    )
    rows = (
        await db.execute(
            select(Project, func.coalesce(counts.c.n, 0))
            .outerjoin(counts, counts.c.project_id == Project.id)
            .where(Project.user_id == user.id)
            .order_by(Project.updated_at.desc())
        )
    ).all()
    return [ProjectOut.model_validate(p).model_copy(update={"video_count": n}) for p, n in rows]


@router.post("", response_model=ProjectOut, status_code=201)
async def create_project(
    body: ProjectIn, user: User = Depends(current_user), db: AsyncSession = Depends(get_db)
) -> ProjectOut:
    p = Project(user_id=user.id, name=body.name)
    db.add(p)
    try:
        await db.commit()
    except IntegrityError as e:
        raise AppError("project_name_taken", 409) from e
    return await with_count(db, p)


@router.patch("/{project_id}", response_model=ProjectOut)
async def rename_project(
    project_id: str, body: ProjectIn, user: User = Depends(current_user), db: AsyncSession = Depends(get_db)
) -> ProjectOut:
    p = await owned_project(db, user, project_id)
    p.name = body.name
    try:
        await db.commit()
    except IntegrityError as e:
        raise AppError("project_name_taken", 409) from e
    return await with_count(db, p)


@router.delete("/{project_id}", status_code=204)
async def delete_project(
    project_id: str, user: User = Depends(current_user), db: AsyncSession = Depends(get_db)
) -> None:
    p = await owned_project(db, user, project_id)
    if await db.scalar(
        select(func.count()).select_from(Video).where(Video.project_id == p.id, Video.status.in_(ACTIVE))
    ):
        raise AppError("project_not_empty", 409)
    await db.delete(p)  # vídeos, jobs e passos saem em cascata pelo banco (ON DELETE CASCADE)
    await db.commit()
