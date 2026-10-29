import pytest

from voice_eval.errors import NotFoundError, ScenarioError
from voice_eval.scenarios import ScenarioRepository, load_scenario_file

VALID = """
id: demo
title: Demo
questions:
  - id: q1
    patient_line: "Oi"
    ideal_answer: "Olá"
    criteria:
      - id: c1
        description: Cumprimenta.
        keywords: [ola]
"""


def test_sample_scenario_loads(repo):
    scenario = repo.get("coleta-sangue")
    assert scenario.language == "pt-BR"
    ids = [q.id for q in scenario.questions]
    assert ids[0] == "apresentacao" and "identificacao-paciente" in ids
    # etapas 05 e 06 do quiz ramificam em sim/não
    assert {"experiencia-previa-sim", "experiencia-previa-nao"} <= set(ids)
    assert {"consentimento-sim", "consentimento-nao"} <= set(ids)


def test_lookup_errors(repo):
    with pytest.raises(NotFoundError):
        repo.get("nao-existe")
    with pytest.raises(NotFoundError):
        repo.get_question("coleta-sangue", "nao-existe")


def test_unknown_field_is_rejected(tmp_path):
    path = tmp_path / "s.yaml"
    path.write_text(VALID.replace("title: Demo", "title: Demo\ntitulo_extra: x"), encoding="utf-8")
    with pytest.raises(ScenarioError, match="titulo_extra"):
        load_scenario_file(path)


def test_duplicate_criterion_ids_are_rejected(tmp_path):
    dup = VALID + "      - id: c1\n        description: Outra.\n"
    path = tmp_path / "s.yaml"
    path.write_text(dup, encoding="utf-8")
    with pytest.raises(ScenarioError, match="duplicados"):
        load_scenario_file(path)


def test_require_keywords_needs_keywords(tmp_path):
    bad = VALID.replace("keywords: [ola]", "require_keywords: true")
    path = tmp_path / "s.yaml"
    path.write_text(bad, encoding="utf-8")
    with pytest.raises(ScenarioError, match="require_keywords"):
        load_scenario_file(path)


def test_invalid_id_pattern_is_rejected(tmp_path):
    path = tmp_path / "s.yaml"
    path.write_text(VALID.replace("id: demo", "id: Demo Com Espaço"), encoding="utf-8")
    with pytest.raises(ScenarioError):
        load_scenario_file(path)


def test_repository_rejects_duplicate_scenario_ids(tmp_path):
    (tmp_path / "a.yaml").write_text(VALID, encoding="utf-8")
    (tmp_path / "b.yaml").write_text(VALID, encoding="utf-8")
    with pytest.raises(ScenarioError, match="duplicado"):
        ScenarioRepository(tmp_path)


def test_repository_requires_existing_non_empty_dir(tmp_path):
    with pytest.raises(ScenarioError):
        ScenarioRepository(tmp_path / "missing")
    with pytest.raises(ScenarioError):
        ScenarioRepository(tmp_path)
