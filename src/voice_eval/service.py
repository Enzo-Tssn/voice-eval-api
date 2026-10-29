"""Orquestra o fluxo: áudio -> transcrição -> julgamento -> regras -> nota -> resposta."""

from __future__ import annotations

import asyncio
import json
import time
from pathlib import Path

from voice_eval.audio import validate_audio
from voice_eval.evaluation.base import Evaluator
from voice_eval.evaluation.rules import apply_rules
from voice_eval.evaluation.scoring import score_question
from voice_eval.scenarios import ScenarioRepository
from voice_eval.schemas import API_VERSION, EvaluationResult, Question, Scenario
from voice_eval.stt.base import SpeechToText

RETRY_FEEDBACK = "Não consegui entender sua resposta. Pode repetir, por favor?"


def _iso_language(language: str) -> str:
    """'pt-BR' -> 'pt' (o provedor de transcrição espera ISO 639-1)."""
    return language.split("-")[0].lower()


class EvaluationService:
    def __init__(
        self,
        repository: ScenarioRepository,
        stt: SpeechToText,
        evaluator: Evaluator,
        *,
        max_audio_bytes: int = 25 * 1024 * 1024,
        min_transcript_chars: int = 2,
        log_path: Path | None = None,
    ) -> None:
        self.repository = repository
        self._stt = stt
        self._evaluator = evaluator
        self._max_audio_bytes = max_audio_bytes
        self._min_chars = min_transcript_chars
        self._log_path = log_path

    async def evaluate_audio(
        self,
        scenario_id: str,
        question_id: str,
        audio: bytes,
        *,
        filename: str | None,
        content_type: str | None,
        session_id: str | None = None,
    ) -> EvaluationResult:
        started = time.perf_counter()
        scenario, question = self.repository.get_question(scenario_id, question_id)
        info = validate_audio(
            audio, filename=filename, content_type=content_type, max_bytes=self._max_audio_bytes
        )
        transcript = await self._stt.transcribe(
            audio,
            filename=info.filename,
            content_type=info.content_type,
            language=_iso_language(scenario.language),
            keywords=scenario.stt_keywords,
        )
        return await self._evaluate(scenario, question, transcript.text, session_id, started)

    async def evaluate_text(
        self, scenario_id: str, question_id: str, transcript: str, session_id: str | None = None
    ) -> EvaluationResult:
        started = time.perf_counter()
        scenario, question = self.repository.get_question(scenario_id, question_id)
        return await self._evaluate(scenario, question, transcript, session_id, started)

    async def _evaluate(
        self,
        scenario: Scenario,
        question: Question,
        transcript: str,
        session_id: str | None,
        started: float,
    ) -> EvaluationResult:
        text = transcript.strip()

        if len(text) < self._min_chars:
            return await self._finish(
                self._retry(scenario, question, text, "empty_transcript"), session_id, started
            )

        raw = await self._evaluator.judge(scenario, question, text)
        judgement = apply_rules(question, text, raw)

        if judgement.unintelligible and not any(c.met for c in judgement.criteria):
            return await self._finish(
                self._retry(scenario, question, text, "unintelligible"), session_id, started
            )

        outcome = score_question(question, judgement)
        feedback = judgement.feedback.strip() or (
            "Muito bem!" if outcome.passed else "Revise os pontos da pergunta e tente novamente."
        )
        result = EvaluationResult(
            scenario_id=scenario.id,
            question_id=question.id,
            status="evaluated",
            transcript=text,
            score=outcome.score,
            passed=outcome.passed,
            criteria=outcome.criteria,
            critical_errors=outcome.critical_errors,
            feedback=feedback,
        )
        return await self._finish(result, session_id, started)

    @staticmethod
    def _retry(scenario: Scenario, question: Question, text: str, reason: str) -> EvaluationResult:
        return EvaluationResult(
            scenario_id=scenario.id,
            question_id=question.id,
            status="retry",
            retry_reason=reason,  # type: ignore[arg-type]
            transcript=text,
            score=0.0,
            passed=False,
            criteria=[],
            critical_errors=[],
            feedback=RETRY_FEEDBACK,
        )

    async def _finish(
        self, result: EvaluationResult, session_id: str | None, started: float
    ) -> EvaluationResult:
        result.latency_ms = int((time.perf_counter() - started) * 1000)
        if self._log_path is not None:
            await asyncio.to_thread(self._append_log, result, session_id)
        return result

    def _append_log(self, result: EvaluationResult, session_id: str | None) -> None:
        assert self._log_path is not None
        record = {"session_id": session_id, "api_version": API_VERSION, **result.model_dump()}
        self._log_path.parent.mkdir(parents=True, exist_ok=True)
        with self._log_path.open("a", encoding="utf-8") as fh:
            fh.write(json.dumps(record, ensure_ascii=False) + "\n")
