"""Harness de avaliações ("golden set"): roda transcrições conhecidas e compara com o esperado.

Formato de evals/cases.yaml (lista de casos):

  - id: ident-ideal
    scenario: coleta-sangue
    question: identificacao-paciente
    transcript: "..."
    backends: [keyword, openai]     # opcional; padrão: todos
    expect:
      passed: true                  # opcional
      met: [pede_nome]              # opcional: critérios que DEVEM estar atendidos
      not_met: [confere_pulseira]   # opcional: critérios que NÃO devem estar atendidos
      critical: []                  # opcional: conjunto exato de erros críticos
"""

from __future__ import annotations

from dataclasses import dataclass, field
from pathlib import Path

import yaml
from pydantic import BaseModel, ConfigDict, Field

from voice_eval.service import EvaluationService


class Expectation(BaseModel):
    model_config = ConfigDict(extra="forbid")
    passed: bool | None = None
    met: list[str] = Field(default_factory=list)
    not_met: list[str] = Field(default_factory=list)
    critical: list[str] | None = None


class EvalCase(BaseModel):
    model_config = ConfigDict(extra="forbid")
    id: str
    scenario: str
    question: str
    transcript: str
    backends: list[str] | None = None
    expect: Expectation


@dataclass
class CaseResult:
    case: EvalCase
    failures: list[str] = field(default_factory=list)

    @property
    def ok(self) -> bool:
        return not self.failures


def load_cases(path: Path) -> list[EvalCase]:
    data = yaml.safe_load(path.read_text(encoding="utf-8")) or []
    return [EvalCase.model_validate(item) for item in data]


async def run_cases(
    cases: list[EvalCase], service: EvaluationService, backend: str
) -> tuple[list[CaseResult], int]:
    """Devolve (resultados, quantidade de casos ignorados por não valerem para o backend)."""
    results: list[CaseResult] = []
    skipped = 0
    for case in cases:
        if case.backends is not None and backend not in case.backends:
            skipped += 1
            continue
        outcome = CaseResult(case)
        result = await service.evaluate_text(case.scenario, case.question, case.transcript)
        met = {c.id for c in result.criteria if c.met}
        exp = case.expect

        if exp.passed is not None and result.passed != exp.passed:
            outcome.failures.append(f"passed={result.passed}, esperado {exp.passed}")
        for cid in exp.met:
            if cid not in met:
                outcome.failures.append(f"critério '{cid}' deveria estar atendido")
        for cid in exp.not_met:
            if cid in met:
                outcome.failures.append(f"critério '{cid}' NÃO deveria estar atendido")
        if exp.critical is not None:
            got = {e.id for e in result.critical_errors}
            if got != set(exp.critical):
                outcome.failures.append(f"erros críticos {sorted(got)}, esperado {exp.critical}")
        results.append(outcome)
    return results, skipped


def format_report(results: list[CaseResult], skipped: int) -> str:
    lines = []
    for r in results:
        mark = "OK  " if r.ok else "FAIL"
        lines.append(f"[{mark}] {r.case.id}")
        lines.extend(f"        - {f}" for f in r.failures)
    total = len(results)
    ok = sum(r.ok for r in results)
    rate = ok / total if total else 0.0
    lines.append("")
    lines.append(f"{ok}/{total} casos de acordo ({rate:.0%}); {skipped} ignorados neste backend.")
    return "\n".join(lines)
