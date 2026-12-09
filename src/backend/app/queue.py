"""Fila de produção. A mensagem só carrega o ID do job; o estado de verdade fica no banco, então reentregas e
mensagens duplicadas são inofensivas (o worker só assume job em 'queued' ou com lease vencido)."""

import json
from typing import Protocol

from .config import settings


class JobQueue(Protocol):
    async def publish(self, job_id: str) -> None: ...


class RabbitQueue:
    """Fila durável com mensagens persistentes e confirmação do broker: o job não se perde se o RabbitMQ reiniciar."""

    def __init__(self, url: str | None = None, name: str | None = None) -> None:
        self.url, self.name = url or settings().rabbitmq_url, name or settings().queue_name
        self._conn = None
        self._channel = None

    async def _ready(self):
        import aio_pika  # noqa: PLC0415

        if self._conn is None or self._conn.is_closed:
            self._conn = await aio_pika.connect_robust(self.url)
            self._channel = await self._conn.channel(publisher_confirms=True)
            await self._channel.declare_queue(self.name, durable=True)
        return self._channel

    async def publish(self, job_id: str) -> None:
        import aio_pika  # noqa: PLC0415

        channel = await self._ready()
        await channel.default_exchange.publish(
            aio_pika.Message(
                json.dumps({"job_id": job_id}).encode(),
                delivery_mode=aio_pika.DeliveryMode.PERSISTENT,
                content_type="application/json",
            ),
            routing_key=self.name,
        )

    async def close(self) -> None:
        if self._conn is not None:
            await self._conn.close()


class MemoryQueue:
    """Fila em memória para testes e desenvolvimento sem broker."""

    def __init__(self) -> None:
        self.items: list[str] = []

    async def publish(self, job_id: str) -> None:
        self.items.append(job_id)
