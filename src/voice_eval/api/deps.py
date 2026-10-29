from __future__ import annotations

import secrets
from typing import Annotated

from fastapi import Depends, Header, Request

from voice_eval.config import Settings
from voice_eval.errors import UnauthorizedError
from voice_eval.service import EvaluationService


def get_settings_dep(request: Request) -> Settings:
    return request.app.state.settings


def get_service(request: Request) -> EvaluationService:
    return request.app.state.service


def require_api_key(
    settings: Annotated[Settings, Depends(get_settings_dep)],
    x_api_key: Annotated[str | None, Header()] = None,
) -> None:
    """Sem chaves configuradas, a API fica aberta (modo desenvolvimento)."""
    allowed = settings.api_key_list
    if not allowed:
        return
    if x_api_key is None or not any(secrets.compare_digest(x_api_key, k) for k in allowed):
        raise UnauthorizedError("Chave de API ausente ou inválida (header X-API-Key).")
