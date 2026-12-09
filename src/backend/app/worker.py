"""Worker da fila: `uv run python -m app.worker`. Um job por vez (prefetch 1); a mensagem só é confirmada depois que o
estado foi gravado, então uma queda do worker devolve o job à fila e a retomada continua do último ponto de controle."""

import asyncio
import json
import logging

from .config import settings
from .db import sessions
from .pipeline import requeue_stale, run_job
from .queue import RabbitQueue

log = logging.getLogger("server.worker")


async def reaper(every: int = 60) -> None:
    """Republica jobs cujo worker caiu (lease vencido)."""
    queue = RabbitQueue()
    while True:
        for job_id in await requeue_stale(sessions()):
            log.warning("job %s sem sinal de vida: de volta à fila", job_id)
            await queue.publish(job_id)
        await asyncio.sleep(every)


async def main() -> None:
    import aio_pika  # noqa: PLC0415

    cfg = settings()
    reaping = asyncio.create_task(reaper())  # noqa: F841  (vive enquanto o worker vive)
    conn = await aio_pika.connect_robust(cfg.rabbitmq_url)
    async with conn:
        channel = await conn.channel()
        await channel.set_qos(prefetch_count=1)
        queue = await channel.declare_queue(cfg.queue_name, durable=True)
        log.info("worker ouvindo %s", cfg.queue_name)
        async with queue.iterator() as messages:
            async for msg in messages:
                async with msg.process(requeue=True):
                    job_id = json.loads(msg.body)["job_id"]
                    status = await run_job(job_id, sessions())
                    log.info("job %s → %s", job_id, status or "ignorado (já assumido)")


if __name__ == "__main__":
    logging.basicConfig(level=logging.INFO)
    asyncio.run(main())
