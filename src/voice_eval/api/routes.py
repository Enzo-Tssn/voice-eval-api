"""Rotas HTTP (contrato v1). Sem regra de negócio aqui: delegue ao EvaluationService."""

from __future__ import annotations

import base64
import binascii
from typing import Annotated

from fastapi import APIRouter, Depends, Form, UploadFile

from voice_eval import __version__
from voice_eval.api.deps import get_service, require_api_key
from voice_eval.errors import InvalidAudioError
from voice_eval.schemas import (
    EvaluateBase64Request,
    EvaluateTextRequest,
    EvaluationResult,
    QuestionPublic,
    ScenarioPublic,
    ScenarioSummary,
)
from voice_eval.service import EvaluationService

Service = Annotated[EvaluationService, Depends(get_service)]

public_router = APIRouter()
router = APIRouter(prefix="/v1", dependencies=[Depends(require_api_key)])


@public_router.get("/health")
async def health(service: Service) -> dict:
    return {
        "status": "ok",
        "version": __version__,
        "scenarios": len(service.repository.list()),
    }


@router.get("/scenarios", response_model=list[ScenarioSummary])
async def list_scenarios(service: Service) -> list[ScenarioSummary]:
    return [
        ScenarioSummary(
            id=s.id,
            title=s.title,
            language=s.language,
            status=s.status,
            question_count=len(s.questions),
        )
        for s in service.repository.list()
    ]


@router.get("/scenarios/{scenario_id}", response_model=ScenarioPublic)
async def get_scenario(scenario_id: str, service: Service) -> ScenarioPublic:
    s = service.repository.get(scenario_id)
    return ScenarioPublic(
        id=s.id,
        title=s.title,
        language=s.language,
        status=s.status,
        question_count=len(s.questions),
        questions=[
            QuestionPublic(id=q.id, patient_line=q.patient_line, hint=q.hint) for q in s.questions
        ],
    )


@router.post("/evaluate", response_model=EvaluationResult)
async def evaluate_audio(
    scenario_id: Annotated[str, Form()],
    question_id: Annotated[str, Form()],
    audio: UploadFile,
    service: Service,
    session_id: Annotated[str | None, Form()] = None,
) -> EvaluationResult:
    """Multipart: áudio da resposta do aluno + ids do cenário e da pergunta."""
    data = await audio.read()
    return await service.evaluate_audio(
        scenario_id,
        question_id,
        data,
        filename=audio.filename,
        content_type=audio.content_type,
        session_id=session_id,
    )


@router.post("/evaluate/base64", response_model=EvaluationResult)
async def evaluate_base64(body: EvaluateBase64Request, service: Service) -> EvaluationResult:
    """Igual a /evaluate, com o áudio em base64 num JSON (mais fácil no Blueprint)."""
    try:
        data = base64.b64decode(body.audio_base64, validate=True)
    except (binascii.Error, ValueError) as exc:
        raise InvalidAudioError("audio_base64 não é um base64 válido.") from exc
    return await service.evaluate_audio(
        body.scenario_id,
        body.question_id,
        data,
        filename=f"audio.{body.audio_format}",
        content_type=None,
        session_id=body.session_id,
    )


@router.post("/evaluate/text", response_model=EvaluationResult)
async def evaluate_text(body: EvaluateTextRequest, service: Service) -> EvaluationResult:
    """Avalia uma transcrição que você já tem. Útil para testes e ajuste do prompt."""
    return await service.evaluate_text(
        body.scenario_id, body.question_id, body.transcript, body.session_id
    )
