"""Corpos de requisição e resposta da API."""

from datetime import datetime
from typing import Annotated, Any

from pydantic import BaseModel, ConfigDict, Field, StringConstraints

from .models import ApprovalStage, Locale

Name = Annotated[str, StringConstraints(strip_whitespace=True, min_length=1, max_length=120)]
Title = Annotated[str, StringConstraints(strip_whitespace=True, min_length=1, max_length=200)]


class Out(BaseModel):
    model_config = ConfigDict(from_attributes=True)


class GoogleLogin(BaseModel):
    credential: str = Field(min_length=20, description="ID token do Google Identity Services")
    locale: Locale | None = None


class UserOut(Out):
    id: str
    email: str
    name: str
    avatar_url: str | None
    locale: Locale


class MeOut(BaseModel):
    user: UserOut
    credits: int
    credits_enforced: bool


class MeUpdate(BaseModel):
    locale: Locale


class ProjectIn(BaseModel):
    name: Name


class ProjectOut(Out):
    id: str
    name: str
    created_at: datetime
    updated_at: datetime
    video_count: int = 0


class VideoCreate(BaseModel):
    project_id: str
    title: Title | None = None
    brief: dict[str, Any] = Field(description="Brief do 7VID (engine/configs/brief.json); tema, público e finalidade")


class VideoUpdate(BaseModel):
    project_id: str | None = None
    title: Title | None = None
    brief: dict[str, Any] | None = None


class VideoOut(Out):
    id: str
    project_id: str
    title: str
    status: str
    brief: dict[str, Any]
    pending_approval: ApprovalStage | None
    estimate_credits: int | None
    estimate_is_approximate: bool = True  # geração por IA varia: o real pode ficar acima ou abaixo
    spent_credits: int
    current_step: str | None
    error_code: str | None
    outputs: dict[str, Any]
    created_at: datetime
    updated_at: datetime
    completed_at: datetime | None


class VideoDetail(VideoOut):
    effective_brief: dict[str, Any]
    steps: list[dict[str, Any]]


class VideoPage(BaseModel):
    items: list[VideoOut]
    total: int


class ApproveIn(BaseModel):
    stage: ApprovalStage


class CheckoutIn(BaseModel):
    package: int


class CheckoutOut(BaseModel):
    url: str


class NotificationOut(Out):
    id: str
    kind: str
    video_id: str | None
    payload: dict[str, Any]
    created_at: datetime
    read_at: datetime | None
