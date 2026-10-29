"""Trava o contrato que o projeto Unreal consome.

Se este teste falhar depois de uma mudança em schemas.py, você alterou o contrato HTTP:
siga .claude/skills/sync-unreal-contract antes de continuar.
"""

import json
from pathlib import Path

from voice_eval.schemas import EvaluationResult

EXAMPLE = Path(__file__).resolve().parent.parent / "docs" / "contract.example.json"


def test_example_validates_against_the_response_model():
    EvaluationResult.model_validate(json.loads(EXAMPLE.read_text(encoding="utf-8")))


def test_example_lists_exactly_the_fields_of_the_model():
    example = json.loads(EXAMPLE.read_text(encoding="utf-8"))
    assert set(example) == set(EvaluationResult.model_fields)


def test_openapi_exposes_versioned_routes(client):
    paths = client.get("/openapi.json").json()["paths"]
    for route in ("/v1/evaluate", "/v1/evaluate/base64", "/v1/evaluate/text", "/v1/scenarios"):
        assert route in paths
    assert "/health" in paths
