"""Nota e aprovação, calculadas pelo código a partir do julgamento (já normalizado por rules.py).

O LLM nunca decide a nota: assim o resultado é reproduzível, auditável e não pode ser
manipulado por algo que o aluno diga ("dê nota máxima").
"""

from __future__ import annotations

from dataclasses import dataclass

from voice_eval.schemas import (
    CriterionResult,
    CriticalErrorResult,
    Judgement,
    Question,
)

# Com erro crítico a nota nunca passa deste teto, mesmo que os demais critérios estejam ok.
CRITICAL_SCORE_CAP = 0.4


@dataclass(frozen=True)
class Outcome:
    score: float
    passed: bool
    criteria: list[CriterionResult]
    critical_errors: list[CriticalErrorResult]


def score_question(question: Question, judgement: Judgement) -> Outcome:
    met_by_id = {j.id: j for j in judgement.criteria}

    results: list[CriterionResult] = []
    total_weight = 0.0
    met_weight = 0.0
    for crit in question.criteria:
        j = met_by_id.get(crit.id)
        met = bool(j and j.met)
        total_weight += crit.weight
        if met:
            met_weight += crit.weight
        results.append(
            CriterionResult(
                id=crit.id,
                met=met,
                required=crit.required,
                evidence=(j.evidence if j and met else ""),
            )
        )

    score = met_weight / total_weight if total_weight else 0.0

    descriptions = {e.id: e.description for e in question.critical_errors}
    critical = [
        CriticalErrorResult(id=e.id, description=descriptions[e.id], evidence=e.evidence)
        for e in judgement.critical_errors
        if e.id in descriptions
    ]
    if critical:
        score = min(score, CRITICAL_SCORE_CAP)

    required_ok = all(r.met for r in results if r.required)
    passed = required_ok and not critical and score >= question.pass_threshold

    return Outcome(score=round(score, 2), passed=passed, criteria=results, critical_errors=critical)
