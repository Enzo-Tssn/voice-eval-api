"""Configuração via variáveis de ambiente (ou arquivo .env). Ver .env.example."""

from __future__ import annotations

from functools import lru_cache
from pathlib import Path
from typing import Literal

from pydantic import field_validator
from pydantic_settings import BaseSettings, SettingsConfigDict


class Settings(BaseSettings):
    model_config = SettingsConfigDict(env_file=".env", env_file_encoding="utf-8", extra="ignore")

    # --- OpenAI -----------------------------------------------------------------------------
    openai_api_key: str | None = None
    # `gpt-transcribe` é o modelo recomendado pela OpenAI (out/2026). whisper-1 e os
    # gpt-4o-*-transcribe serão desligados em 26/02/2027. Confira a documentação antes de trocar.
    stt_model: str = "gpt-transcribe"
    # Modelo que julga a resposta. Precisa suportar Structured Outputs.
    eval_model: str = "gpt-4.1-mini"
    # None omite o parâmetro (necessário para modelos de raciocínio, que não aceitam temperature).
    eval_temperature: float | None = 0.0
    openai_timeout_s: float = 30.0
    openai_max_retries: int = 2

    # --- Backends ---------------------------------------------------------------------------
    # "mock" e "keyword" funcionam offline: úteis para o time do Unreal e para o CI.
    stt_backend: Literal["openai", "mock"] = "openai"
    evaluator_backend: Literal["openai", "keyword"] = "openai"
    mock_transcript: str = ""

    # --- Aplicação --------------------------------------------------------------------------
    scenarios_dir: Path = Path("scenarios")
    # Chaves aceitas no header X-API-Key, separadas por vírgula. Vazio = sem autenticação (dev).
    api_keys: str = ""
    max_audio_mb: int = 25
    min_transcript_chars: int = 2
    # Se definido, grava uma linha JSON por avaliação (inclui a transcrição: atenção à LGPD).
    eval_log_path: Path | None = None

    @field_validator("eval_temperature", "eval_log_path", mode="before")
    @classmethod
    def _empty_is_none(cls, value: object) -> object:
        # .env.example ships `EVAL_LOG_PATH=` and documents an empty EVAL_TEMPERATURE as "omit".
        # Without this, "" becomes Path(".") or fails float parsing.
        if isinstance(value, str) and not value.strip():
            return None
        return value

    @property
    def api_key_list(self) -> list[str]:
        return [k.strip() for k in self.api_keys.split(",") if k.strip()]

    @property
    def max_audio_bytes(self) -> int:
        return self.max_audio_mb * 1024 * 1024


@lru_cache
def get_settings() -> Settings:
    return Settings()
