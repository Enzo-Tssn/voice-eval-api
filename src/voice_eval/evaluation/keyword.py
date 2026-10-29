"""Avaliador offline baseado em palavras-chave.

Serve para: desenvolver sem chave da OpenAI, rodar o CI sem rede e dar ao time do Unreal um
servidor de teste. NÃO entende paráfrases nem negações: não use em produção.
"""

from __future__ import annotations

from voice_eval.evaluation.text import find_terms
from voice_eval.schemas import (
    CriterionJudgement,
    CriticalErrorJudgement,
    Judgement,
    Question,
    Scenario,
)


class KeywordEvaluator:
    async def judge(self, scenario: Scenario, question: Question, transcript: str) -> Judgement:
        criteria: list[CriterionJudgement] = []
        missing: list[str] = []
        for crit in question.criteria:
            hits = find_terms(transcript, crit.keywords)
            criteria.append(
                CriterionJudgement(id=crit.id, met=bool(hits), evidence=hits[0] if hits else "")
            )
            if not hits:
                missing.append(crit.description.rstrip("."))

        errors = [
            CriticalErrorJudgement(id=e.id, evidence=hits[0])
            for e in question.critical_errors
            if (hits := find_terms(transcript, e.keywords))
        ]

        feedback = "Muito bem!" if not missing else "Faltou: " + "; ".join(missing) + "."
        return Judgement(
            unintelligible=False, criteria=criteria, critical_errors=errors, feedback=feedback
        )
