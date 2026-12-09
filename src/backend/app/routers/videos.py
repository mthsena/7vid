"""Vídeos: criar (rascunho), enviar à produção, aprovar gates, retomar falhas e acompanhar."""

from fastapi import APIRouter, Depends, Query, Request
from sqlalchemy import func, select
from sqlalchemy.ext.asyncio import AsyncSession

from ..config import settings
from ..db import get_db
from ..engine import normalize_brief
from ..errors import AppError
from ..models import Approval, ApprovalStage, Job, JobStatus, JobStep, StepStatus, User, Video, VideoStatus
from ..pipeline import MAX_STEP_ATTEMPTS, STEPS
from ..queue import JobQueue
from ..schemas import ApproveIn, VideoCreate, VideoDetail, VideoOut, VideoPage, VideoUpdate
from ..security import current_user
from ..services import balance
from .projects import owned_project

router = APIRouter(prefix="/videos", tags=["videos"])


def get_queue(request: Request) -> JobQueue:
    return request.app.state.queue


async def owned_video(db: AsyncSession, user: User, video_id: str) -> Video:
    v = await db.get(Video, video_id)
    if v is None or v.user_id != user.id:
        raise AppError("not_found", 404)
    return v


async def detail(db: AsyncSession, v: Video) -> VideoDetail:
    effective, _ = normalize_brief(v.brief)
    records = {r.name: r for r in (await db.scalars(select(JobStep).where(JobStep.video_id == v.id))).all()}
    steps = [
        {
            "name": s.name,
            "paid": s.paid,
            "gate": s.gate.value if s.gate else None,
            "status": records[s.name].status if s.name in records else "pending",
            "cost_credits": records[s.name].cost_credits if s.name in records else 0,
        }
        for s in STEPS
    ]
    return VideoDetail(**VideoOut.model_validate(v).model_dump(), effective_brief=effective, steps=steps)


async def enqueue(db: AsyncSession, queue: JobQueue, v: Video) -> None:
    """Uma produção ativa por vídeo: cria o job, grava e só então publica (se a publicação falhar, o recuperador
    republica)."""
    busy = await db.scalar(
        select(func.count())
        .select_from(Job)
        .where(Job.video_id == v.id, Job.status.in_((JobStatus.queued.value, JobStatus.running.value)))
    )
    if busy:
        raise AppError("video_busy", 409)
    job = Job(video_id=v.id)
    db.add(job)
    v.status, v.error_code, v.error_detail = VideoStatus.queued.value, None, None
    await db.commit()
    await queue.publish(job.id)


@router.get("", response_model=VideoPage)
async def list_videos(
    project_id: str | None = None,
    status: VideoStatus | None = None,
    q: str | None = Query(None, max_length=100),
    offset: int = Query(0, ge=0),
    limit: int = Query(24, ge=1, le=100),
    user: User = Depends(current_user),
    db: AsyncSession = Depends(get_db),
) -> VideoPage:
    where = [Video.user_id == user.id]
    if project_id:
        where.append(Video.project_id == project_id)
    if status:
        where.append(Video.status == status.value)
    if q:
        where.append(Video.title.ilike(f"%{q}%"))
    total = await db.scalar(select(func.count()).select_from(Video).where(*where)) or 0
    rows = (
        await db.scalars(select(Video).where(*where).order_by(Video.created_at.desc()).offset(offset).limit(limit))
    ).all()
    return VideoPage(items=[VideoOut.model_validate(v) for v in rows], total=total)


@router.post("", response_model=VideoDetail, status_code=201)
async def create_video(
    body: VideoCreate, user: User = Depends(current_user), db: AsyncSession = Depends(get_db)
) -> VideoDetail:
    project = await owned_project(db, user, body.project_id)
    normalize_brief(body.brief)  # recusa brief inválido antes de gravar
    v = Video(
        user_id=user.id,
        project_id=project.id,
        title=body.title or str(body.brief.get("theme", ""))[:200],
        brief=body.brief,
        outputs={},
    )
    db.add(v)
    await db.commit()
    return await detail(db, v)


@router.get("/{video_id}", response_model=VideoDetail)
async def get_video(
    video_id: str, user: User = Depends(current_user), db: AsyncSession = Depends(get_db)
) -> VideoDetail:
    return await detail(db, await owned_video(db, user, video_id))


@router.patch("/{video_id}", response_model=VideoDetail)
async def update_video(
    video_id: str, body: VideoUpdate, user: User = Depends(current_user), db: AsyncSession = Depends(get_db)
) -> VideoDetail:
    v = await owned_video(db, user, video_id)
    if body.project_id:
        v.project_id = (await owned_project(db, user, body.project_id)).id
    if body.title:
        v.title = body.title
    if body.brief is not None:
        if v.status != VideoStatus.draft.value:
            raise AppError("video_not_editable", 409)
        normalize_brief(body.brief)
        v.brief = body.brief
    await db.commit()
    return await detail(db, v)


@router.delete("/{video_id}", status_code=204)
async def delete_video(video_id: str, user: User = Depends(current_user), db: AsyncSession = Depends(get_db)) -> None:
    v = await owned_video(db, user, video_id)
    if v.status in (VideoStatus.queued.value, VideoStatus.processing.value):
        raise AppError("video_busy", 409)
    await db.delete(v)
    await db.commit()


@router.post("/{video_id}/generate", response_model=VideoDetail)
async def generate(
    video_id: str,
    user: User = Depends(current_user),
    db: AsyncSession = Depends(get_db),
    queue: JobQueue = Depends(get_queue),
) -> VideoDetail:
    """Envia o rascunho à produção. Para antes de gastar: o primeiro gate mostra roteiro e estimativa."""
    v = await owned_video(db, user, video_id)
    if v.status != VideoStatus.draft.value:
        raise AppError("video_busy", 409)
    normalize_brief(v.brief)
    await enqueue(db, queue, v)
    return await detail(db, v)


@router.post("/{video_id}/approve", response_model=VideoDetail)
async def approve(
    video_id: str,
    body: ApproveIn,
    user: User = Depends(current_user),
    db: AsyncSession = Depends(get_db),
    queue: JobQueue = Depends(get_queue),
) -> VideoDetail:
    v = await owned_video(db, user, video_id)
    if v.status != VideoStatus.awaiting_approval.value or v.pending_approval != body.stage.value:
        raise AppError("nothing_to_approve", 409)
    if (
        body.stage == ApprovalStage.script
        and settings().credits_enforced
        and await balance(db, user.id) < (v.estimate_credits or 0)
    ):
        raise AppError("insufficient_credits", 402)
    db.add(Approval(video_id=v.id, stage=body.stage.value, estimate_credits=v.estimate_credits))
    v.pending_approval = None
    await enqueue(db, queue, v)
    return await detail(db, v)


@router.post("/{video_id}/retry", response_model=VideoDetail)
async def retry(
    video_id: str,
    user: User = Depends(current_user),
    db: AsyncSession = Depends(get_db),
    queue: JobQueue = Depends(get_queue),
) -> VideoDetail:
    """Retoma do passo que falhou; passos concluídos não são refeitos nem cobrados de novo."""
    v = await owned_video(db, user, video_id)
    if v.status != VideoStatus.failed.value:
        raise AppError("not_retryable", 409)
    exhausted = await db.scalar(
        select(func.count())
        .select_from(JobStep)
        .where(
            JobStep.video_id == v.id, JobStep.status == StepStatus.failed.value, JobStep.attempts >= MAX_STEP_ATTEMPTS
        )
    )
    if exhausted:
        raise AppError("retry_limit", 409)
    await enqueue(db, queue, v)
    return await detail(db, v)
