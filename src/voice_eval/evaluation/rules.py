"""Camada determinística aplicada sobre o julgamento do avaliador.

1. Normaliza: um critério que o avaliador não mencionou conta como NÃO atendido.
2. Evidência: um critério só vale se a `evidence` é um trecho da própria fala. Barra a injeção
   de prompt em que o LLM "obedece" o aluno e inventa evidências (copiando a resposta ideal).
3. Trava `require_keywords`: o critério só vale se um termo esperado aparece na fala.
4. Erros críticos por palavra-chave: marcados mesmo que o LLM não os tenha visto.
5. Se 2 ou 3 derrubaram algum critério, o feedback do LLM descreve outro resultado (às vezes
   elogia uma injeção): é descartado e o serviço usa o texto padrão.

A regra 2 não se aplica a erros críticos: lá, uma evidência imperfeita só pode prejudicar o
aluno, nunca inflar a nota, e descartar o erro abriria brecha maior.
"""

from __future__ import annotations

from voice_eval.evaluation.text import find_terms, quotes_text
from voice_eval.schemas import (
    CriterionJudgement,
    CriticalErrorJudgement,
    Judgement,
    Question,
)


def apply_rules(question: Question, transcript: str, judgement: Judgement) -> Judgement:
    judged = {}
    for item in judgement.criteria:
        judged.setdefault(item.id, item)  # se o LLM repetir um id, vale o primeiro

    criteria: list[CriterionJudgement] = []
    overridden = False
    for crit in question.criteria:
        item = judged.get(crit.id)
        met = bool(item and item.met)
        evidence = item.evidence if item else ""
        if met and not quotes_text(transcript, evidence):
            met, evidence, overridden = False, "", True
        if met and crit.require_keywords and not find_terms(transcript, crit.keywords):
            met, evidence, overridden = False, "", True
        criteria.append(CriterionJudgement(id=crit.id, met=met, evidence=evidence if met else ""))

    valid_errors = {e.id for e in question.critical_errors}
    errors: dict[str, CriticalErrorJudgement] = {}
    for err in judgement.critical_errors:
        if err.id in valid_errors:
            errors.setdefault(err.id, err)
    for spec in question.critical_errors:
        if spec.id not in errors:
            hits = find_terms(transcript, spec.keywords)
            if hits:
                errors[spec.id] = CriticalErrorJudgement(id=spec.id, evidence=hits[0])

    return Judgement(
        unintelligible=judgement.unintelligible,
        criteria=criteria,
        critical_errors=list(errors.values()),
        feedback="" if overridden else judgement.feedback,
    )
