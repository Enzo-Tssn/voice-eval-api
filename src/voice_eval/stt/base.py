from __future__ import annotations

from dataclasses import dataclass
from typing import Protocol


@dataclass(frozen=True)
class Transcript:
    text: str


class SpeechToText(Protocol):
    async def transcribe(
        self,
        audio: bytes,
        *,
        filename: str,
        content_type: str,
        language: str,
        keywords: list[str],
    ) -> Transcript:
        """Transcreve o áudio. `language` é um código ISO 639-1 (ex.: "pt").

        Deve levantar SttError em qualquer falha do provedor.
        """
        ...
