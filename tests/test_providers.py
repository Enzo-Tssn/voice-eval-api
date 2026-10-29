"""Testa os adaptadores da OpenAI com clientes falsos (sem rede)."""

from types import SimpleNamespace

import httpx
import openai
import pytest

from voice_eval.errors import EvaluatorError, SttError
from voice_eval.evaluation import OpenAIEvaluator
from voice_eval.schemas import Judgement
from voice_eval.stt import OpenAISTT
from voice_eval.stt.openai_stt import MAX_KEYWORDS, sanitize_keywords


def _connection_error() -> openai.APIConnectionError:
    return openai.APIConnectionError(request=httpx.Request("POST", "https://api.openai.com"))


class FakeTranscriptions:
    def __init__(self, error: Exception | None = None):
        self.calls: list[dict] = []
        self._error = error

    async def create(self, **kwargs):
        self.calls.append(kwargs)
        if self._error:
            raise self._error
        return SimpleNamespace(text="  olá, tudo bem  ")


def stt_client(**kw):
    transcriptions = FakeTranscriptions(**kw)
    return SimpleNamespace(audio=SimpleNamespace(transcriptions=transcriptions)), transcriptions


async def test_gpt_transcribe_uses_languages_and_keywords_in_extra_body():
    client, tr = stt_client()
    stt = OpenAISTT(client, "gpt-transcribe")
    out = await stt.transcribe(
        b"x", filename="audio.wav", content_type="audio/wav", language="pt", keywords=["garrote"]
    )
    call = tr.calls[0]
    assert out.text == "olá, tudo bem"
    assert call["extra_body"] == {"languages": ["pt"], "keywords": ["garrote"]}
    assert "language" not in call  # `language` e `languages` não podem ir juntos


async def test_legacy_model_uses_language_and_vocabulary_in_prompt():
    client, tr = stt_client()
    stt = OpenAISTT(client, "whisper-1")
    await stt.transcribe(
        b"x", filename="audio.wav", content_type="audio/wav", language="pt", keywords=["garrote"]
    )
    call = tr.calls[0]
    assert call["language"] == "pt"
    assert "garrote" in call["prompt"]
    assert "extra_body" not in call


async def test_stt_wraps_provider_errors():
    client, _ = stt_client(error=_connection_error())
    stt = OpenAISTT(client, "gpt-transcribe")
    with pytest.raises(SttError):
        await stt.transcribe(
            b"x", filename="a.wav", content_type="audio/wav", language="pt", keywords=[]
        )


def test_sanitize_keywords_removes_forbidden_chars_and_dedupes():
    assert sanitize_keywords(["a<b>", "A b", "  ", "linha\nquebrada"]) == ["a b", "linha quebrada"]
    assert len(sanitize_keywords([f"k{i}" for i in range(100)])) == MAX_KEYWORDS


class FakeResponses:
    def __init__(self, parsed=None, error: Exception | None = None):
        self.calls: list[dict] = []
        self._parsed = parsed
        self._error = error

    async def parse(self, **kwargs):
        self.calls.append(kwargs)
        if self._error:
            raise self._error
        return SimpleNamespace(output_parsed=self._parsed)


def judge_client(**kw):
    responses = FakeResponses(**kw)
    return SimpleNamespace(responses=responses), responses


JUDGEMENT = Judgement(unintelligible=False, criteria=[], critical_errors=[], feedback="ok")


async def test_evaluator_sends_structured_output_request(repo):
    client, responses = judge_client(parsed=JUDGEMENT)
    scenario, question = repo.get_question("coleta-sangue", "alergias")
    out = await OpenAIEvaluator(client, "modelo-x", 0.0).judge(scenario, question, "oi")
    call = responses.calls[0]
    assert out is JUDGEMENT
    assert call["model"] == "modelo-x"
    assert call["text_format"] is Judgement
    assert call["temperature"] == 0.0


async def test_evaluator_omits_temperature_when_none(repo):
    client, responses = judge_client(parsed=JUDGEMENT)
    scenario, question = repo.get_question("coleta-sangue", "alergias")
    await OpenAIEvaluator(client, "modelo-raciocinio", None).judge(scenario, question, "oi")
    assert "temperature" not in responses.calls[0]


async def test_evaluator_fails_when_model_refuses(repo):
    client, _ = judge_client(parsed=None)
    scenario, question = repo.get_question("coleta-sangue", "alergias")
    with pytest.raises(EvaluatorError, match="recusa"):
        await OpenAIEvaluator(client, "m").judge(scenario, question, "oi")


async def test_evaluator_wraps_provider_errors(repo):
    client, _ = judge_client(error=_connection_error())
    scenario, question = repo.get_question("coleta-sangue", "alergias")
    with pytest.raises(EvaluatorError):
        await OpenAIEvaluator(client, "m").judge(scenario, question, "oi")
