from __future__ import annotations

from pathlib import Path

import pytest
from fastapi.testclient import TestClient

from voice_eval.config import Settings
from voice_eval.evaluation import KeywordEvaluator
from voice_eval.main import create_app
from voice_eval.scenarios import ScenarioRepository
from voice_eval.service import EvaluationService
from voice_eval.stt import MockSTT

ROOT = Path(__file__).resolve().parent.parent
SCENARIOS_DIR = ROOT / "scenarios"


def make_wav(size: int = 400) -> bytes:
    """WAV mínimo (cabeçalho RIFF/WAVE + silêncio). O conteúdo não importa: a STT é mock."""
    return b"RIFF" + (36 + size).to_bytes(4, "little") + b"WAVE" + b"fmt " + b"\x00" * (size + 20)


@pytest.fixture
def repo() -> ScenarioRepository:
    return ScenarioRepository(SCENARIOS_DIR)


@pytest.fixture
def make_service(repo):
    def _make(transcript: str = "", **kwargs) -> EvaluationService:
        return EvaluationService(repo, MockSTT(transcript), KeywordEvaluator(), **kwargs)

    return _make


@pytest.fixture
def service(make_service) -> EvaluationService:
    return make_service()


@pytest.fixture
def make_client(make_service):
    def _make(transcript: str = "", api_keys: str = "") -> TestClient:
        settings = Settings(_env_file=None, scenarios_dir=SCENARIOS_DIR, api_keys=api_keys)
        return TestClient(create_app(settings, service=make_service(transcript)))

    return _make


@pytest.fixture
def client(make_client) -> TestClient:
    return make_client()
