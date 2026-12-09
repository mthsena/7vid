"""Pipeline de produção executado pelo worker, com as etapas e gates do 7VID (.claude/CLAUDE.md).

Garantias contra gasto à toa:
- passo concluído nunca roda de novo: a retomada continua do primeiro passo não concluído;
- passo pago registra o ID remoto (set_external_ref) antes de esperar o resultado; se o worker cair no meio, a
  retomada entrega esse ID ao passo, que consulta o fornecedor em vez de gerar de novo;
- nenhum passo pago roda antes da aprovação do roteiro e da estimativa; clipes e capa só depois do storyboard;
- cada passo tem limite de tentativas: estourou, o vídeo para e pede revisão humana em vez de insistir.
"""

from collections.abc import Awaitable, Callable
from dataclasses import dataclass, field
from datetime import timedelta
from typing import Any

from sqlalchemy import and_, or_, select, update
from sqlalchemy.ext.asyncio import AsyncSession, async_sessionmaker

from .config import settings
from .engine import normalize_brief
from .models import (
    Approval,
    ApprovalStage,
    CreditKind,
    Job,
    JobStatus,
    JobStep,
    StepStatus,
    Video,
    VideoStatus,
    utcnow,
)
from .services import add_credits, notify

MAX_STEP_ATTEMPTS = 3


@dataclass(frozen=True)
class Step:
    name: str
    paid: bool = False  # chama geração paga no fornecedor
    gate: ApprovalStage | None = None  # aprovação exigida depois deste passo


STEPS: tuple[Step, ...] = (
    Step("strategy"),  # pesquisa, objetivo, narrativa, estilo
    Step("script"),  # roteiro (usa brief.narration_text quando houver), bíblia visual, prompts
    Step("estimate", gate=ApprovalStage.script),  # operações pagas e créditos estimados → aprovação
    Step("voice", paid=True),  # narração primeiro: a duração real ajusta as cenas
    Step("images", paid=True),
    Step("storyboard", gate=ApprovalStage.storyboard),
    Step("animation", paid=True),
    Step("thumbnail", paid=True),
    Step("audio", paid=True),  # música e efeitos quando o plano pedir
    Step("captions"),
    Step("render"),
    Step("quality"),
    Step("delivery"),
)


class StepError(Exception):
    def __init__(self, code: str, detail: str = "") -> None:
        super().__init__(detail or code)
        self.code, self.detail = code, detail


@dataclass
class StepResult:
    cost_credits: int = 0  # consumo real reconciliado no fornecedor
    result: dict[str, Any] = field(default_factory=dict)
    estimate_credits: int | None = None  # passo estimate
    outputs: dict[str, Any] | None = None  # passo delivery: arquivos finais


@dataclass
class StepContext:
    video_id: str
    user_id: str
    brief: dict[str, Any]  # brief efetivo (padrões e modelos do motor aplicados)
    step: Step
    attempt: int
    idempotency_key: str
    external_ref: str | None  # preenchido quando um passo pago anterior foi interrompido
    previous: dict[str, dict[str, Any]]  # resultados dos passos concluídos
    _save_ref: Callable[[str], Awaitable[None]]
    _heartbeat: Callable[[], Awaitable[None]]

    @property
    def resuming(self) -> bool:
        return self.attempt > 1

    async def set_external_ref(self, ref: str) -> None:
        """Grave o ID remoto logo que o fornecedor o devolver, antes de esperar a geração terminar."""
        self.external_ref = ref
        await self._save_ref(ref)

    async def heartbeat(self) -> None:
        await self._heartbeat()


Handler = Callable[[StepContext], Awaitable[StepResult]]


async def not_implemented(ctx: StepContext) -> StepResult:
    raise StepError("orchestration_unavailable", f"Passo {ctx.step.name} ainda não implementado no 7Vid Server")


DEFAULT_HANDLERS: dict[str, Handler] = {s.name: not_implemented for s in STEPS}


async def run_job(
    job_id: str, sessions: async_sessionmaker[AsyncSession], handlers: dict[str, Handler] | None = None
) -> str | None:
    """Executa um job até o fim, o próximo gate ou a primeira falha. Devolve o status final do job, ou None se outro
    worker já o assumiu (mensagem duplicada)."""
    handlers = handlers or DEFAULT_HANDLERS
    now = utcnow()
    stale = now - timedelta(seconds=settings().job_lease_seconds)
    async with sessions() as db:
        claimed = await db.execute(
            update(Job)
            .where(
                Job.id == job_id,
                or_(
                    Job.status == JobStatus.queued.value,
                    and_(Job.status == JobStatus.running.value, Job.heartbeat_at < stale),
                ),
            )
            .values(status=JobStatus.running.value, started_at=now, heartbeat_at=now)
        )
        await db.commit()
        if claimed.rowcount == 0:
            return None
        job = await db.get(Job, job_id)
        assert job is not None
        video = await db.get(Video, job.video_id)
        if video is None:
            return await _finish(db, job, JobStatus.failed, "video_deleted")
        brief, _ = normalize_brief(video.brief)
        approved = set((await db.scalars(select(Approval.stage).where(Approval.video_id == video.id))).all())
        records = {r.name: r for r in (await db.scalars(select(JobStep).where(JobStep.video_id == video.id))).all()}
        video.status, video.error_code, video.error_detail = VideoStatus.processing.value, None, None
        await db.commit()

        for step in STEPS:
            rec = records.get(step.name)
            if rec is None or rec.status != StepStatus.done.value:
                failure = await _run_step(db, job, video, step, rec, brief, records, handlers[step.name])
                if failure:
                    return failure
            if step.gate and step.gate.value not in approved:
                video.status, video.pending_approval, video.current_step = (
                    VideoStatus.awaiting_approval.value,
                    step.gate.value,
                    step.name,
                )
                notify(
                    db,
                    video.user_id,
                    "approval_needed",
                    video.id,
                    stage=step.gate.value,
                    estimate_credits=video.estimate_credits,
                )
                return await _finish(db, job, JobStatus.succeeded)

        video.status, video.pending_approval, video.current_step = VideoStatus.completed.value, None, None
        video.completed_at = utcnow()
        notify(db, video.user_id, "video_completed", video.id, title=video.title)
        return await _finish(db, job, JobStatus.succeeded)


async def requeue_stale(sessions: async_sessionmaker[AsyncSession]) -> list[str]:
    """Jobs em execução sem sinal de vida além do lease (worker caiu) e jobs na fila há mais que o lease (publicação
    perdida) voltam para a fila; a retomada continua do último ponto de controle. Devolve os IDs a publicar de novo.
    Mensagem duplicada é inofensiva: só um worker assume o job."""
    stale = utcnow() - timedelta(seconds=settings().job_lease_seconds)
    async with sessions() as db:
        ids = list(
            (
                await db.scalars(
                    select(Job.id).where(
                        or_(
                            and_(Job.status == JobStatus.running.value, Job.heartbeat_at < stale),
                            and_(Job.status == JobStatus.queued.value, Job.created_at < stale),  # publicação perdida
                        )
                    )
                )
            ).all()
        )
        if ids:
            await db.execute(
                update(Job).where(Job.id.in_(ids)).values(status=JobStatus.queued.value, created_at=utcnow())
            )
            await db.commit()
        return ids


async def _run_step(
    db: AsyncSession,
    job: Job,
    video: Video,
    step: Step,
    rec: JobStep | None,
    brief: dict[str, Any],
    records: dict[str, JobStep],
    handler: Handler,
) -> str | None:
    if rec is None:
        rec = JobStep(video_id=video.id, name=step.name, idempotency_key=f"{video.id}:{step.name}", attempts=0)
        db.add(rec)
        records[step.name] = rec
    if rec.attempts >= MAX_STEP_ATTEMPTS:
        return await _fail(
            db,
            job,
            video,
            rec,
            "step_attempts_exceeded",
            f"Passo {step.name} falhou {rec.attempts} vezes; precisa de revisão antes de nova tentativa",
        )
    rec.status, rec.attempts, rec.error_detail = StepStatus.running.value, rec.attempts + 1, None
    video.current_step, job.heartbeat_at = step.name, utcnow()
    await db.commit()

    async def save_ref(ref: str) -> None:
        rec.external_ref = ref
        await db.commit()

    async def heartbeat() -> None:
        job.heartbeat_at = utcnow()
        await db.commit()

    ctx = StepContext(
        video.id,
        video.user_id,
        brief,
        step,
        rec.attempts,
        rec.idempotency_key,
        rec.external_ref,
        {n: r.result for n, r in records.items() if r.status == StepStatus.done.value},
        save_ref,
        heartbeat,
    )
    try:
        out = await handler(ctx)
    except StepError as e:
        return await _fail(db, job, video, rec, e.code, e.detail)
    except Exception as e:  # erro inesperado: registra e para; a retomada reconcilia pelo external_ref
        return await _fail(db, job, video, rec, "step_crashed", f"{type(e).__name__}: {e}")

    rec.status, rec.cost_credits, rec.result = StepStatus.done.value, out.cost_credits, out.result
    video.spent_credits += out.cost_credits
    if out.estimate_credits is not None:
        video.estimate_credits = out.estimate_credits
    if out.outputs is not None:
        video.outputs = out.outputs
    if out.cost_credits and settings().credits_enforced:
        await add_credits(
            db,
            video.user_id,
            -out.cost_credits,
            CreditKind.usage,
            f"usage:{rec.idempotency_key}",
            f"{video.title}: {step.name}",
            video.id,
        )
    await db.commit()
    return None


async def _fail(db: AsyncSession, job: Job, video: Video, rec: JobStep, code: str, detail: str) -> str:
    rec.status, rec.error_detail = StepStatus.failed.value, detail
    video.status, video.error_code, video.error_detail = VideoStatus.failed.value, code, detail
    notify(db, video.user_id, "video_failed", video.id, title=video.title, step=rec.name, code=code)
    return await _finish(db, job, JobStatus.failed, code)


async def _finish(db: AsyncSession, job: Job, status: JobStatus, error: str | None = None) -> str:
    job.status, job.finished_at, job.error_code = status.value, utcnow(), error
    await db.commit()
    return status.value
