from __future__ import annotations

from voice_eval.stt.base import Transcript


class MockSTT:
    """Devolve sempre o mesmo texto: o time do Unreal testa o fluxo sem chave da OpenAI."""

    def __init__(self, text: str = "") -> None:
        self._text = text

    async def transcribe(
        self,
        audio: bytes,
        *,
        filename: str,
        content_type: str,
        language: str,
        keywords: list[str],
    ) -> Transcript:
        return Transcript(text=self._text)
