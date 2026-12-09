"""Fila e pipeline: gates de aprovação, retomada de onde parou sem repetir gasto, duplicatas e limite de tentativas."""

import collections
from datetime import timedelta

import httpx
from sqlalchemy import update

from app.models import Job, utcnow
from app.pipeline import STEPS, StepContext, StepError, StepResult, requeue_stale, run_job
from conftest import BRIEF, login


class FakeProvider:
    """Passos simulados: contam chamadas reais ao 'fornecedor' para provar que nada pago se repete."""

    def __init__(self) -> None:
        self.calls: collections.Counter[str] = collections.Counter()
        self.fail_once: set[str] = set()
        self.always_fail: set[str] = set()

    def handlers(self):
        async def handle(ctx: StepContext) -> StepResult:
            name = ctx.step.name
            if ctx.step.paid and ctx.external_ref:  # retomada: consulta o resultado, não gera de novo
                return StepResult(cost_credits=10, result={"reconciled": ctx.external_ref})
            self.calls[name] += 1
            if ctx.step.paid:
                await ctx.set_external_ref(f"gen-{name}")
            if name in self.always_fail or name in self.fail_once:
                self.fail_once.discard(name)
                raise StepError("provider_timeout", f"{name} sem resposta")
            if name == "estimate":
                return StepResult(estimate_credits=120)
            if name == "delivery":
                return StepResult(outputs={"video": "outputs/video.mp4"})
            return StepResult(cost_credits=10 if ctx.step.paid else 0)

        return {s.name: handle for s in STEPS}


async def start(client: httpx.AsyncClient) -> str:
    await login(client)
    p = (await client.post("/api/projects", json={"name": "P"})).json()
    v = (await client.post("/api/videos", json={"project_id": p["id"], "brief": BRIEF})).json()
    r = await client.post(f"/api/videos/{v['id']}/generate")
    assert r.status_code == 200 and r.json()["status"] == "queued"
    assert (await client.post(f"/api/videos/{v['id']}/generate")).status_code == 409  # já na fila
    return v["id"]


async def test_gates_resume_and_no_double_spend(client, sessions, queue):
    provider = FakeProvider()
    vid = await start(client)
    assert await run_job(queue.items[-1], sessions, provider.handlers()) == "succeeded"
    v = (await client.get(f"/api/videos/{vid}")).json()
    assert (v["status"], v["pending_approval"], v["estimate_credits"]) == ("awaiting_approval", "script", 120)
    assert v["estimate_is_approximate"] is True and provider.calls["voice"] == 0  # nada pago antes de aprovar
    kinds = [n["kind"] for n in (await client.get("/api/notifications")).json()]
    assert kinds == ["approval_needed"]
    assert (await client.post(f"/api/videos/{vid}/approve", json={"stage": "storyboard"})).status_code == 409

    await client.post(f"/api/videos/{vid}/approve", json={"stage": "script"})
    await run_job(queue.items[-1], sessions, provider.handlers())
    v = (await client.get(f"/api/videos/{vid}")).json()
    assert (v["status"], v["pending_approval"]) == ("awaiting_approval", "storyboard")
    assert provider.calls["animation"] == 0  # clipes só depois do storyboard

    provider.fail_once.add("animation")
    await client.post(f"/api/videos/{vid}/approve", json={"stage": "storyboard"})
    assert await run_job(queue.items[-1], sessions, provider.handlers()) == "failed"
    v = (await client.get(f"/api/videos/{vid}")).json()
    assert (v["status"], v["error_code"], v["current_step"]) == ("failed", "provider_timeout", "animation")

    await client.post(f"/api/videos/{vid}/retry")
    assert await run_job(queue.items[-1], sessions, provider.handlers()) == "succeeded"
    v = (await client.get(f"/api/videos/{vid}")).json()
    assert v["status"] == "completed" and v["outputs"] == {"video": "outputs/video.mp4"}
    # cada passo chamou o fornecedor uma vez; a animação interrompida foi reconciliada pelo ID, sem nova geração
    assert all(n == 1 for n in provider.calls.values()) and provider.calls["animation"] == 1
    steps = {s["name"]: s for s in v["steps"]}
    assert steps["animation"]["cost_credits"] == 10 and all(s["status"] == "done" for s in v["steps"])
    assert v["spent_credits"] == 10 * sum(s.paid for s in STEPS)
    kinds = [n["kind"] for n in (await client.get("/api/notifications")).json()]
    assert kinds[0] == "video_completed" and "video_failed" in kinds


async def test_duplicate_message_runs_once(client, sessions, queue):
    vid = await start(client)
    job = queue.items[-1]
    provider = FakeProvider()
    assert await run_job(job, sessions, provider.handlers()) == "succeeded"
    assert await run_job(job, sessions, provider.handlers()) is None  # reentrega: ignorada
    assert provider.calls["strategy"] == 1 and vid


async def test_attempt_limit_stops_retries(client, sessions, queue):
    provider = FakeProvider()
    provider.always_fail.add("strategy")
    vid = await start(client)
    for _ in range(3):
        assert await run_job(queue.items[-1], sessions, provider.handlers()) == "failed"
        r = await client.post(f"/api/videos/{vid}/retry")
    assert r.status_code == 409 and r.json()["error"]["code"] == "retry_limit"
    assert provider.calls["strategy"] == 3


async def test_stale_jobs_are_requeued(client, sessions, queue):
    await start(client)
    job = queue.items[-1]
    async with sessions() as db:
        await db.execute(
            update(Job).where(Job.id == job).values(status="running", heartbeat_at=utcnow() - timedelta(hours=2))
        )
        await db.commit()
    assert await requeue_stale(sessions) == [job]
    assert await run_job(job, sessions, FakeProvider().handlers()) == "succeeded"


async def test_default_handlers_fail_clearly(client, sessions, queue):
    vid = await start(client)
    assert await run_job(queue.items[-1], sessions) == "failed"
    v = (await client.get(f"/api/videos/{vid}")).json()
    assert v["error_code"] == "orchestration_unavailable"
