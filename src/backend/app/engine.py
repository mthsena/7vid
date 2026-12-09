"""Ponte com o motor 7VID (engine/scripts/python/core): o 7Vid Server não duplica regras, schemas nem modelos.

O motor continua no lugar, servindo também ao fluxo pelo Claude Code; o backend o importa daqui.
"""

import copy
import sys
from functools import lru_cache
from typing import Any

from .config import settings
from .errors import AppError


@lru_cache
def _core() -> Any:
    path = str(settings().engine_dir)
    if path not in sys.path:
        sys.path.insert(0, path)
    from core import production, validation  # noqa: PLC0415  (import tardio: o caminho vem da configuração)

    return production, validation


def brief_options() -> dict[str, Any]:
    """Tudo o que a tela de criação precisa para montar os controles: schema do brief, tipos comuns e modelos."""
    production, _ = _core()
    return {"brief": production.schema("brief"), "common": production.schema("common"), "presets": production.presets()}


def normalize_brief(raw: dict[str, Any]) -> tuple[dict[str, Any], list[str]]:
    """Valida o brief como o motor e devolve (brief efetivo com padrões e modelos aplicados, campos aplicados)."""
    production, validation = _core()
    try:
        validation.validate("brief", raw)
        effective = copy.deepcopy(raw)
        applied = production.briefdefaults(effective)
    except ValueError as e:
        raise AppError("invalid_brief", 422, detail=str(e)) from e
    return effective, applied
