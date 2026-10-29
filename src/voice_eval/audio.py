"""Validação básica do áudio recebido, antes de gastar uma chamada paga de transcrição."""

from __future__ import annotations

from dataclasses import dataclass

from voice_eval.errors import AudioTooLargeError, InvalidAudioError, UnsupportedAudioError

# Formatos aceitos pelo endpoint de transcrição da OpenAI (limite de 25 MB por arquivo).
EXTENSION_TO_CONTENT_TYPE = {
    "wav": "audio/wav",
    "mp3": "audio/mpeg",
    "mpeg": "audio/mpeg",
    "mpga": "audio/mpeg",
    "m4a": "audio/mp4",
    "mp4": "audio/mp4",
    "webm": "audio/webm",
}

CONTENT_TYPE_TO_EXTENSION = {
    "audio/wav": "wav",
    "audio/x-wav": "wav",
    "audio/wave": "wav",
    "audio/vnd.wave": "wav",
    "audio/mpeg": "mp3",
    "audio/mp3": "mp3",
    "audio/mp4": "m4a",
    "audio/m4a": "m4a",
    "audio/x-m4a": "m4a",
    "audio/webm": "webm",
    "video/webm": "webm",
    "video/mp4": "mp4",
}

MIN_AUDIO_BYTES = 100


@dataclass(frozen=True)
class AudioInfo:
    filename: str
    content_type: str
    extension: str


def _extension_from(filename: str | None, content_type: str | None) -> str | None:
    if filename and "." in filename:
        ext = filename.rsplit(".", 1)[-1].lower()
        if ext in EXTENSION_TO_CONTENT_TYPE:
            return ext
    if content_type:
        return CONTENT_TYPE_TO_EXTENSION.get(content_type.split(";")[0].strip().lower())
    return None


def validate_audio(
    data: bytes, *, filename: str | None, content_type: str | None, max_bytes: int
) -> AudioInfo:
    if len(data) < MIN_AUDIO_BYTES:
        raise InvalidAudioError("Áudio vazio ou curto demais.")
    if len(data) > max_bytes:
        raise AudioTooLargeError(f"Áudio maior que o limite de {max_bytes // (1024 * 1024)} MB.")

    ext = _extension_from(filename, content_type)
    if ext is None:
        supported = ", ".join(sorted(EXTENSION_TO_CONTENT_TYPE))
        raise UnsupportedAudioError(f"Formato de áudio não reconhecido. Aceitos: {supported}.")

    if ext == "wav" and not (data[:4] == b"RIFF" and data[8:12] == b"WAVE"):
        # Erro comum no Unreal: enviar PCM cru, sem o cabeçalho WAV de 44 bytes.
        raise InvalidAudioError(
            "WAV inválido: faltou o cabeçalho RIFF/WAVE. Se você enviou PCM cru, "
            "monte o cabeçalho WAV antes de enviar (veja docs/unreal-integration.md)."
        )

    return AudioInfo(
        filename=f"audio.{ext}",
        content_type=EXTENSION_TO_CONTENT_TYPE[ext],
        extension=ext,
    )
