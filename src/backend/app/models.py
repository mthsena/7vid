"""Tabelas do 7Vid Server. O brief do vídeo segue o contrato do motor 7VID (engine/configs/brief.json)."""

import uuid
from datetime import UTC, datetime
from enum import StrEnum

from sqlalchemy import (
    JSON,
    Boolean,
    DateTime,
    ForeignKey,
    Index,
    Integer,
    String,
    Text,
    TypeDecorator,
    UniqueConstraint,
)
from sqlalchemy.orm import Mapped, mapped_column, relationship

from .db import Base


def new_id() -> str:
    return str(uuid.uuid4())


def utcnow() -> datetime:
    return datetime.now(UTC)


class TZDateTime(TypeDecorator):
    """Datas sempre em UTC com fuso; o SQLite dos testes não guarda fuso, então ele é recolocado na leitura."""

    impl = DateTime(timezone=True)
    cache_ok = True

    def process_bind_param(self, value, dialect):
        if value is not None and value.tzinfo is None:
            raise ValueError("Data sem fuso horário")
        return value.astimezone(UTC) if value is not None else None

    def process_result_value(self, value, dialect):
        return value.replace(tzinfo=UTC) if value is not None and value.tzinfo is None else value


class Locale(StrEnum):
    pt_BR = "pt-BR"
    en_US = "en-US"
    es_ES = "es-ES"


class VideoStatus(StrEnum):
    draft = "draft"  # brief salvo, ainda não enviado à produção
    queued = "queued"  # na fila
    processing = "processing"  # o worker está produzindo
    awaiting_approval = "awaiting_approval"  # parado num gate (roteiro e orçamento; storyboard)
    completed = "completed"
    failed = "failed"  # parou num passo; pode ser retomado de onde parou


class ApprovalStage(StrEnum):
    script = "script"  # roteiro + estimativa de créditos, antes de qualquer geração paga
    storyboard = "storyboard"  # imagens aprovadas antes de animar e gerar a capa


class JobStatus(StrEnum):
    queued = "queued"
    running = "running"
    succeeded = "succeeded"  # terminou o trecho (vídeo pronto ou parado num gate)
    failed = "failed"


class StepStatus(StrEnum):
    running = "running"  # iniciado; se o worker cair aqui, a retomada reconcilia antes de repetir
    done = "done"
    failed = "failed"


class CreditKind(StrEnum):
    grant = "grant"  # crédito de cortesia (cadastro, suporte)
    purchase = "purchase"  # pacote comprado no Stripe
    usage = "usage"  # consumo de uma produção (negativo)
    refund = "refund"


class User(Base):
    __tablename__ = "users"
    id: Mapped[str] = mapped_column(String(36), primary_key=True, default=new_id)
    email: Mapped[str] = mapped_column(String(320), unique=True)
    name: Mapped[str] = mapped_column(String(200), default="")
    avatar_url: Mapped[str | None] = mapped_column(String(1000))
    google_sub: Mapped[str | None] = mapped_column(String(255), unique=True)
    locale: Mapped[str] = mapped_column(String(5), default=Locale.pt_BR.value)
    blocked: Mapped[bool] = mapped_column(Boolean, default=False)
    signup_ip: Mapped[str | None] = mapped_column(String(64))
    signup_device: Mapped[str | None] = mapped_column(String(64), index=True)  # hash do identificador do dispositivo
    created_at: Mapped[datetime] = mapped_column(TZDateTime(), default=utcnow)


class Device(Base):
    """Cada dispositivo visto por conta: base do controle de abuso e da lista de sessões."""

    __tablename__ = "devices"
    __table_args__ = (UniqueConstraint("user_id", "device_hash"),)
    id: Mapped[str] = mapped_column(String(36), primary_key=True, default=new_id)
    user_id: Mapped[str] = mapped_column(ForeignKey("users.id", ondelete="CASCADE"), index=True)
    device_hash: Mapped[str] = mapped_column(String(64), index=True)
    last_ip: Mapped[str | None] = mapped_column(String(64))
    user_agent: Mapped[str] = mapped_column(String(500), default="")
    first_seen: Mapped[datetime] = mapped_column(TZDateTime(), default=utcnow)
    last_seen: Mapped[datetime] = mapped_column(TZDateTime(), default=utcnow)


class AuthSession(Base):
    __tablename__ = "sessions"
    id: Mapped[str] = mapped_column(String(36), primary_key=True, default=new_id)
    user_id: Mapped[str] = mapped_column(ForeignKey("users.id", ondelete="CASCADE"), index=True)
    token_hash: Mapped[str] = mapped_column(String(64), unique=True)
    device_id: Mapped[str | None] = mapped_column(ForeignKey("devices.id", ondelete="SET NULL"))
    ip: Mapped[str | None] = mapped_column(String(64))
    created_at: Mapped[datetime] = mapped_column(TZDateTime(), default=utcnow)
    expires_at: Mapped[datetime] = mapped_column(TZDateTime())
    revoked_at: Mapped[datetime | None] = mapped_column(TZDateTime())
    user: Mapped[User] = relationship()


class Project(Base):
    __tablename__ = "projects"
    __table_args__ = (UniqueConstraint("user_id", "name"),)
    id: Mapped[str] = mapped_column(String(36), primary_key=True, default=new_id)
    user_id: Mapped[str] = mapped_column(ForeignKey("users.id", ondelete="CASCADE"), index=True)
    name: Mapped[str] = mapped_column(String(120))
    created_at: Mapped[datetime] = mapped_column(TZDateTime(), default=utcnow)
    updated_at: Mapped[datetime] = mapped_column(TZDateTime(), default=utcnow, onupdate=utcnow)


class Video(Base):
    __tablename__ = "videos"
    __table_args__ = (Index("ix_videos_user_created", "user_id", "created_at"),)
    id: Mapped[str] = mapped_column(String(36), primary_key=True, default=new_id)
    user_id: Mapped[str] = mapped_column(ForeignKey("users.id", ondelete="CASCADE"), index=True)
    project_id: Mapped[str] = mapped_column(ForeignKey("projects.id", ondelete="CASCADE"), index=True)
    title: Mapped[str] = mapped_column(String(200))
    status: Mapped[str] = mapped_column(String(32), default=VideoStatus.draft.value, index=True)
    brief: Mapped[dict] = mapped_column(JSON)  # como o cliente enviou; os padrões são aplicados pelo motor
    pending_approval: Mapped[str | None] = mapped_column(String(32))
    estimate_credits: Mapped[int | None] = mapped_column(Integer)  # estimativa mostrada antes de aprovar
    spent_credits: Mapped[int] = mapped_column(Integer, default=0)  # consumo real reconciliado
    current_step: Mapped[str | None] = mapped_column(String(64))
    error_code: Mapped[str | None] = mapped_column(String(64))
    error_detail: Mapped[str | None] = mapped_column(Text)
    outputs: Mapped[dict] = mapped_column(JSON, default=dict)
    created_at: Mapped[datetime] = mapped_column(TZDateTime(), default=utcnow)
    updated_at: Mapped[datetime] = mapped_column(TZDateTime(), default=utcnow, onupdate=utcnow)
    completed_at: Mapped[datetime | None] = mapped_column(TZDateTime())


class Approval(Base):
    __tablename__ = "approvals"
    __table_args__ = (UniqueConstraint("video_id", "stage"),)
    id: Mapped[str] = mapped_column(String(36), primary_key=True, default=new_id)
    video_id: Mapped[str] = mapped_column(ForeignKey("videos.id", ondelete="CASCADE"), index=True)
    stage: Mapped[str] = mapped_column(String(32))
    estimate_credits: Mapped[int | None] = mapped_column(Integer)  # o que o cliente viu ao aprovar
    approved_at: Mapped[datetime] = mapped_column(TZDateTime(), default=utcnow)


class Job(Base):
    """Uma ida do vídeo à fila: do passo seguinte ao último concluído até o fim ou o próximo gate."""

    __tablename__ = "jobs"
    id: Mapped[str] = mapped_column(String(36), primary_key=True, default=new_id)
    video_id: Mapped[str] = mapped_column(ForeignKey("videos.id", ondelete="CASCADE"), index=True)
    status: Mapped[str] = mapped_column(String(16), default=JobStatus.queued.value, index=True)
    created_at: Mapped[datetime] = mapped_column(TZDateTime(), default=utcnow)
    started_at: Mapped[datetime | None] = mapped_column(TZDateTime())
    heartbeat_at: Mapped[datetime | None] = mapped_column(TZDateTime())
    finished_at: Mapped[datetime | None] = mapped_column(TZDateTime())
    error_code: Mapped[str | None] = mapped_column(String(64))


class JobStep(Base):
    """Ponto de controle por passo do pipeline. Passo concluído nunca roda de novo; passo pago interrompido é
    reconciliado com o fornecedor pela referência externa antes de qualquer nova chamada."""

    __tablename__ = "job_steps"
    __table_args__ = (UniqueConstraint("video_id", "name"),)
    id: Mapped[str] = mapped_column(String(36), primary_key=True, default=new_id)
    video_id: Mapped[str] = mapped_column(ForeignKey("videos.id", ondelete="CASCADE"), index=True)
    name: Mapped[str] = mapped_column(String(64))
    status: Mapped[str] = mapped_column(String(16))
    attempts: Mapped[int] = mapped_column(Integer, default=0)
    idempotency_key: Mapped[str] = mapped_column(String(80))
    external_ref: Mapped[str | None] = mapped_column(String(255))  # ID remoto da geração paga, quando houver
    cost_credits: Mapped[int] = mapped_column(Integer, default=0)
    result: Mapped[dict] = mapped_column(JSON, default=dict)
    error_detail: Mapped[str | None] = mapped_column(Text)
    updated_at: Mapped[datetime] = mapped_column(TZDateTime(), default=utcnow, onupdate=utcnow)


class CreditTransaction(Base):
    """Razão de créditos: saldo = soma. reference única impede lançar duas vezes o mesmo evento (ex.: webhook)."""

    __tablename__ = "credit_transactions"
    id: Mapped[str] = mapped_column(String(36), primary_key=True, default=new_id)
    user_id: Mapped[str] = mapped_column(ForeignKey("users.id", ondelete="CASCADE"), index=True)
    amount: Mapped[int] = mapped_column(Integer)
    kind: Mapped[str] = mapped_column(String(16))
    reference: Mapped[str | None] = mapped_column(String(255), unique=True)
    video_id: Mapped[str | None] = mapped_column(ForeignKey("videos.id", ondelete="SET NULL"))
    description: Mapped[str] = mapped_column(String(300), default="")
    created_at: Mapped[datetime] = mapped_column(TZDateTime(), default=utcnow)


class Notification(Base):
    __tablename__ = "notifications"
    id: Mapped[str] = mapped_column(String(36), primary_key=True, default=new_id)
    user_id: Mapped[str] = mapped_column(ForeignKey("users.id", ondelete="CASCADE"), index=True)
    kind: Mapped[str] = mapped_column(String(32))  # video_completed, video_failed, approval_needed, credits_added
    video_id: Mapped[str | None] = mapped_column(ForeignKey("videos.id", ondelete="CASCADE"))
    payload: Mapped[dict] = mapped_column(JSON, default=dict)
    created_at: Mapped[datetime] = mapped_column(TZDateTime(), default=utcnow)
    read_at: Mapped[datetime | None] = mapped_column(TZDateTime())
