from __future__ import annotations

from typing import Protocol

from voice_eval.schemas import Judgement, Question, Scenario


class Evaluator(Protocol):
    async def judge(self, scenario: Scenario, question: Question, transcript: str) -> Judgement:
        """Julga cada critério da pergunta contra a transcrição.

        Só devolve fatos (critério atendido ou não, evidência, erros críticos). A nota e a
        aprovação são calculadas pelo código (scoring.py), nunca pelo avaliador.
        Deve levantar EvaluatorError em qualquer falha do provedor.
        """
        ...
