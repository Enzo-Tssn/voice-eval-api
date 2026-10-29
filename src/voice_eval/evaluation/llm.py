"""Avaliador baseado em LLM (OpenAI Responses API com Structured Outputs)."""

from __future__ import annotations

import openai
from openai import AsyncOpenAI

from voice_eval.errors import EvaluatorError
from voice_eval.evaluation.prompt import build_messages
from voice_eval.schemas import Judgement, Question, Scenario


class OpenAIEvaluator:
    def __init__(self, client: AsyncOpenAI, model: str, temperature: float | None = 0.0) -> None:
        self._client = client
        self._model = model
        self._temperature = temperature

    async def judge(self, scenario: Scenario, question: Question, transcript: str) -> Judgement:
        kwargs: dict = {}
        if self._temperature is not None:
            kwargs["temperature"] = self._temperature
        try:
            response = await self._client.responses.parse(
                model=self._model,
                input=build_messages(scenario, question, transcript),
                text_format=Judgement,
                **kwargs,
            )
        except openai.OpenAIError as exc:
            raise EvaluatorError(f"Falha na avaliação: {exc.__class__.__name__}: {exc}") from exc

        parsed = response.output_parsed
        if parsed is None:
            raise EvaluatorError("O modelo não devolveu um julgamento válido (possível recusa).")
        return parsed
