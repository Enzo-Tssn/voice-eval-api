"""Erros da aplicação. Cada AppError vira uma resposta HTTP padronizada (ver main.py)."""

from __future__ import annotations


class AppError(Exception):
    """Erro com status HTTP e código estável (o cliente Unreal pode reagir ao `code`)."""

    status_code: int = 500
    code: str = "internal_error"

    def __init__(self, message: str) -> None:
        super().__init__(message)
        self.message = message


class NotFoundError(AppError):
    status_code = 404
    code = "not_found"


class UnauthorizedError(AppError):
    status_code = 401
    code = "unauthorized"


class InvalidAudioError(AppError):
    status_code = 422
    code = "invalid_audio"


class AudioTooLargeError(InvalidAudioError):
    status_code = 413
    code = "audio_too_large"


class UnsupportedAudioError(InvalidAudioError):
    status_code = 415
    code = "unsupported_audio_format"


class UpstreamError(AppError):
    """Falha em um serviço externo (OpenAI)."""

    status_code = 502
    code = "upstream_error"


class SttError(UpstreamError):
    code = "stt_failed"


class EvaluatorError(UpstreamError):
    code = "evaluator_failed"


class ScenarioError(Exception):
    """Cenário inválido ou ilegível. Erro de configuração: não é uma resposta HTTP."""


class ConfigError(Exception):
    """Configuração inválida na inicialização (ex.: chave da OpenAI ausente)."""
