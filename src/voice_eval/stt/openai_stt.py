"""Transcrição via OpenAI.

O modelo `gpt-transcribe` recebe `languages` (lista) e `keywords` pelo corpo da requisição
(`extra_body`, pois ainda não são parâmetros nomeados do SDK). Os modelos antigos (whisper-1,
gpt-4o-*-transcribe) usam `language` (singular) e só têm o `prompt` para dar vocabulário.
"""

from __future__ import annotations

import openai
from openai import AsyncOpenAI

from voice_eval.errors import SttError
from voice_eval.stt.base import Transcript

MAX_KEYWORDS = 40
LEGACY_PROMPT_CHARS = 500  # whisper-1 aceita ~224 tokens de prompt


def sanitize_keywords(keywords: list[str]) -> list[str]:
    """A API rejeita a requisição inteira se uma keyword tiver <, > ou quebra de linha."""
    seen: set[str] = set()
    clean: list[str] = []
    for kw in keywords:
        item = " ".join(kw.replace("<", " ").replace(">", " ").split())
        if item and item.lower() not in seen:
            seen.add(item.lower())
            clean.append(item)
    return clean[:MAX_KEYWORDS]


class OpenAISTT:
    def __init__(self, client: AsyncOpenAI, model: str) -> None:
        self._client = client
        self._model = model

    async def transcribe(
        self,
        audio: bytes,
        *,
        filename: str,
        content_type: str,
        language: str,
        keywords: list[str],
    ) -> Transcript:
        kws = sanitize_keywords(keywords)
        context = "Conversa em português do Brasil entre um aluno de enfermagem e um paciente."
        file = (filename, audio, content_type)
        try:
            if self._model.startswith("gpt-transcribe"):
                response = await self._client.audio.transcriptions.create(
                    model=self._model,
                    file=file,
                    prompt=context,
                    extra_body={"languages": [language], "keywords": kws},
                )
            else:
                vocab = f" Termos: {', '.join(kws)}." if kws else ""
                response = await self._client.audio.transcriptions.create(
                    model=self._model,
                    file=file,
                    language=language,
                    prompt=(context + vocab)[:LEGACY_PROMPT_CHARS],
                )
        except openai.OpenAIError as exc:
            raise SttError(f"Falha na transcrição: {exc.__class__.__name__}: {exc}") from exc
        return Transcript(text=(response.text or "").strip())
