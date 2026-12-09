"""Opções da tela de criação, lidas do motor: o frontend não mantém lista paralela de valores."""

from typing import Any

from fastapi import APIRouter

from ..engine import brief_options, normalize_brief

router = APIRouter(prefix="/catalog", tags=["catalog"])


@router.get("/brief")
async def brief_catalog() -> dict[str, Any]:
    """Schema do brief (campos, opções, padrões e descrições), tipos comuns e modelos de legenda e capa."""
    return brief_options()


@router.post("/brief/preview")
async def brief_preview(brief: dict[str, Any]) -> dict[str, Any]:
    """Brief efetivo, como a produção vai usá-lo: padrões e modelos aplicados. Erro 422 explica o campo inválido."""
    effective, applied = normalize_brief(brief)
    return {"brief": effective, "applied": applied}
