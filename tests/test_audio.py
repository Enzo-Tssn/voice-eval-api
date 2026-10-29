import pytest

from tests.conftest import make_wav
from voice_eval.audio import validate_audio
from voice_eval.errors import AudioTooLargeError, InvalidAudioError, UnsupportedAudioError

MB = 1024 * 1024


def test_valid_wav_by_extension():
    info = validate_audio(make_wav(), filename="x.WAV", content_type=None, max_bytes=MB)
    assert (info.filename, info.content_type) == ("audio.wav", "audio/wav")


def test_extension_inferred_from_content_type():
    info = validate_audio(b"\x00" * 500, filename="blob", content_type="audio/webm", max_bytes=MB)
    assert info.extension == "webm"


def test_rejects_tiny_oversized_and_unknown_formats():
    with pytest.raises(InvalidAudioError):
        validate_audio(b"abc", filename="a.wav", content_type=None, max_bytes=MB)
    with pytest.raises(AudioTooLargeError):
        validate_audio(make_wav(2000), filename="a.wav", content_type=None, max_bytes=1000)
    with pytest.raises(UnsupportedAudioError):
        validate_audio(
            b"\x00" * 500, filename="a.xyz", content_type="application/pdf", max_bytes=MB
        )


def test_raw_pcm_without_riff_header_gets_a_helpful_error():
    with pytest.raises(InvalidAudioError, match="RIFF"):
        validate_audio(b"\x01\x02" * 500, filename="a.wav", content_type=None, max_bytes=MB)
