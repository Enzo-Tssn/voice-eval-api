"""Montagem da aplicação.

Execute com:  uvicorn voice_eval.main:create_app --factory --host 0.0.0.0 --port 8000
ou:           voice-eval serve
"""

from __future__ import annotations

import logging

from fastapi import FastAPI, Request
from fastapi.responses import JSONResponse
from openai import AsyncOpenAI

from voice_eval import __version__
from voice_eval.api.routes import public_router, router
from voice_eval.config import Settings, get_settings
from voice_eval.errors import AppError, ConfigError
from voice_eval.evaluation import Evaluator, KeywordEvaluator, OpenAIEvaluator
from voice_eval.scenarios import ScenarioRepository
from voice_eval.service import EvaluationService
from voice_eval.stt import MockSTT, OpenAISTT, SpeechToText

logger = logging.getLogger(__name__)


def _warn_risky_settings(settings: Settings) -> None:
    """Defaults that are fine for development but risky once the server is on the network."""
    if not settings.api_key_list:
        logger.warning(
            "API_KEYS vazio: a API está sem autenticação. Use só em desenvolvimento; "
            "defina uma chave longa e aleatória antes de expor o servidor na rede."
        )
    if settings.eval_log_path is not None:
        logger.warning(
            "EVAL_LOG_PATH=%s: as transcrições dos alunos serão gravadas em disco (dados "
            "pessoais, LGPD). Restrinja o acesso ao arquivo e apague-o quando não for mais "
            "necessário.",
            settings.eval_log_path,
        )


def _openai_client(settings: Settings) -> AsyncOpenAI:
    if not settings.openai_api_key:
        raise ConfigError(
            "OPENAI_API_KEY não definida. Configure o .env, ou use STT_BACKEND=mock e "
            "EVALUATOR_BACKEND=keyword para rodar offline."
        )
    return AsyncOpenAI(
        api_key=settings.openai_api_key,
        timeout=settings.openai_timeout_s,
        max_retries=settings.openai_max_retries,
    )


def build_service(settings: Settings) -> EvaluationService:
    repository = ScenarioRepository(settings.scenarios_dir)

    client: AsyncOpenAI | None = None
    needs_openai = settings.stt_backend == "openai" or settings.evaluator_backend == "openai"
    if needs_openai:
        client = _openai_client(settings)

    stt: SpeechToText
    if settings.stt_backend == "openai":
        assert client is not None
        stt = OpenAISTT(client, settings.stt_model)
    else:
        stt = MockSTT(settings.mock_transcript)

    evaluator: Evaluator
    if settings.evaluator_backend == "openai":
        assert client is not None
        evaluator = OpenAIEvaluator(client, settings.eval_model, settings.eval_temperature)
    else:
        evaluator = KeywordEvaluator()

    return EvaluationService(
        repository,
        stt,
        evaluator,
        max_audio_bytes=settings.max_audio_bytes,
        min_transcript_chars=settings.min_transcript_chars,
        log_path=settings.eval_log_path,
    )


def create_app(
    settings: Settings | None = None, *, service: EvaluationService | None = None
) -> FastAPI:
    settings = settings or get_settings()
    _warn_risky_settings(settings)
    app = FastAPI(
        title="voice-eval-api",
        version=__version__,
        description="Transcreve a fala do aluno e avalia a resposta contra critérios do cenário.",
    )
    app.state.settings = settings
    app.state.service = service or build_service(settings)

    @app.exception_handler(AppError)
    async def _handle_app_error(_: Request, exc: AppError) -> JSONResponse:
        return JSONResponse(
            status_code=exc.status_code,
            content={"error": {"code": exc.code, "message": exc.message}},
        )

    app.include_router(public_router)
    app.include_router(router)
    return app
