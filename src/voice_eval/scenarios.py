"""Carrega e valida cenários de arquivos YAML/JSON."""

from __future__ import annotations

import json
from pathlib import Path

import yaml
from pydantic import ValidationError

from voice_eval.errors import NotFoundError, ScenarioError
from voice_eval.schemas import Question, Scenario

SCENARIO_SUFFIXES = {".yaml", ".yml", ".json"}


def load_scenario_file(path: Path) -> Scenario:
    try:
        text = path.read_text(encoding="utf-8")
        data = json.loads(text) if path.suffix == ".json" else yaml.safe_load(text)
    except (OSError, ValueError, yaml.YAMLError) as exc:
        raise ScenarioError(f"{path}: não foi possível ler o arquivo ({exc})") from exc
    try:
        return Scenario.model_validate(data)
    except ValidationError as exc:
        details = "; ".join(
            f"{'.'.join(str(p) for p in e['loc'])}: {e['msg']}" for e in exc.errors()
        )
        raise ScenarioError(f"{path}: cenário inválido ({details})") from exc


class ScenarioRepository:
    """Mantém os cenários em memória. Falha cedo (na inicialização) se algum YAML estiver errado."""

    def __init__(self, directory: Path) -> None:
        self._directory = directory
        self._scenarios: dict[str, Scenario] = {}
        self.reload()

    def reload(self) -> None:
        if not self._directory.is_dir():
            raise ScenarioError(f"Pasta de cenários não encontrada: {self._directory}")
        loaded: dict[str, Scenario] = {}
        for path in sorted(self._directory.rglob("*")):
            if path.suffix not in SCENARIO_SUFFIXES or not path.is_file():
                continue
            scenario = load_scenario_file(path)
            if scenario.id in loaded:
                raise ScenarioError(f"{path}: id de cenário duplicado '{scenario.id}'")
            loaded[scenario.id] = scenario
        if not loaded:
            raise ScenarioError(f"Nenhum cenário encontrado em {self._directory}")
        self._scenarios = loaded

    def list(self) -> list[Scenario]:
        return list(self._scenarios.values())

    def get(self, scenario_id: str) -> Scenario:
        scenario = self._scenarios.get(scenario_id)
        if scenario is None:
            raise NotFoundError(f"Cenário '{scenario_id}' não encontrado.")
        return scenario

    def get_question(self, scenario_id: str, question_id: str) -> tuple[Scenario, Question]:
        scenario = self.get(scenario_id)
        question = scenario.get_question(question_id)
        if question is None:
            raise NotFoundError(
                f"Pergunta '{question_id}' não encontrada no cenário '{scenario_id}'."
            )
        return scenario, question
