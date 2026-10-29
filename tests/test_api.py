import base64

from tests.conftest import make_wav

IDEAL = "Pode me dizer seu nome completo e a data de nascimento? Vou conferir com a pulseira."
Q = {"scenario_id": "coleta-sangue", "question_id": "identificacao-paciente"}


def test_health_is_public_even_with_api_keys(make_client):
    client = make_client(api_keys="segredo")
    body = client.get("/health").json()
    assert body["status"] == "ok" and body["scenarios"] >= 1


def test_api_key_is_enforced_when_configured(make_client):
    client = make_client(api_keys="k1,k2")
    assert client.get("/v1/scenarios").status_code == 401
    assert client.get("/v1/scenarios", headers={"X-API-Key": "errada"}).status_code == 401
    assert client.get("/v1/scenarios", headers={"X-API-Key": "k2"}).status_code == 200


def test_scenario_endpoints_never_leak_answers_or_criteria(client):
    listing = client.get("/v1/scenarios").json()
    assert listing[0]["id"] == "coleta-sangue" and listing[0]["question_count"] == 9
    detail = client.get("/v1/scenarios/coleta-sangue")
    assert detail.status_code == 200
    raw = detail.text
    assert "ideal_answer" not in raw and "criteria" not in raw and "keywords" not in raw
    assert any(q["patient_line"] for q in detail.json()["questions"])


def test_evaluate_text_passing(client):
    r = client.post("/v1/evaluate/text", json={**Q, "transcript": IDEAL})
    body = r.json()
    assert r.status_code == 200
    assert body["status"] == "evaluated" and body["passed"] is True
    assert {c["id"]: c["met"] for c in body["criteria"]}["pede_nome"] is True
    assert body["api_version"] == "1"


def test_evaluate_text_failing_gives_feedback(client):
    body = client.post(
        "/v1/evaluate/text", json={**Q, "transcript": "qual seu nome completo?"}
    ).json()
    assert body["passed"] is False
    assert body["feedback"]


def test_empty_transcript_asks_for_retry_without_judging(client):
    body = client.post("/v1/evaluate/text", json={**Q, "transcript": "  "}).json()
    assert body["status"] == "retry" and body["retry_reason"] == "empty_transcript"
    assert body["passed"] is False and body["criteria"] == []


def test_unknown_ids_return_404_with_error_envelope(client):
    r = client.post("/v1/evaluate/text", json={**Q, "question_id": "nope", "transcript": "x"})
    assert r.status_code == 404
    assert r.json()["error"]["code"] == "not_found"


def test_multipart_audio_flow_uses_stt_then_evaluates(make_client):
    client = make_client(transcript=IDEAL)
    r = client.post(
        "/v1/evaluate",
        data={**Q, "session_id": "s1"},
        files={"audio": ("resposta.wav", make_wav(), "audio/wav")},
    )
    body = r.json()
    assert r.status_code == 200
    assert body["transcript"] == IDEAL and body["passed"] is True


def test_multipart_rejects_headerless_pcm(make_client):
    client = make_client(transcript=IDEAL)
    r = client.post(
        "/v1/evaluate", data=Q, files={"audio": ("a.wav", b"\x01\x02" * 500, "audio/wav")}
    )
    assert r.status_code == 422 and r.json()["error"]["code"] == "invalid_audio"


def test_silent_audio_with_empty_stt_result_asks_retry(make_client):
    client = make_client(transcript="")
    r = client.post("/v1/evaluate", data=Q, files={"audio": ("a.wav", make_wav(), "audio/wav")})
    assert r.json()["status"] == "retry"


def test_base64_flow(make_client):
    client = make_client(transcript=IDEAL)
    payload = {**Q, "audio_base64": base64.b64encode(make_wav()).decode(), "audio_format": "wav"}
    assert client.post("/v1/evaluate/base64", json=payload).json()["passed"] is True


def test_base64_invalid_payload(client):
    payload = {**Q, "audio_base64": "isso não é base64!!", "audio_format": "wav"}
    r = client.post("/v1/evaluate/base64", json=payload)
    assert r.status_code == 422 and r.json()["error"]["code"] == "invalid_audio"


def test_unintelligible_judgement_asks_retry(repo):
    import asyncio

    from voice_eval.schemas import CriterionJudgement, Judgement
    from voice_eval.service import EvaluationService
    from voice_eval.stt import MockSTT

    class Garbled:
        async def judge(self, scenario, question, transcript):
            return Judgement(
                unintelligible=True,
                criteria=[
                    CriterionJudgement(id=c.id, met=False, evidence="") for c in question.criteria
                ],
                critical_errors=[],
                feedback="",
            )

    svc = EvaluationService(repo, MockSTT(), Garbled())
    result = asyncio.run(svc.evaluate_text("coleta-sangue", "identificacao-paciente", "xkcd blorp"))
    assert result.status == "retry" and result.retry_reason == "unintelligible"


def test_evaluation_log_is_written_when_configured(repo, tmp_path):
    import asyncio
    import json

    from voice_eval.evaluation import KeywordEvaluator
    from voice_eval.service import EvaluationService
    from voice_eval.stt import MockSTT

    log = tmp_path / "logs" / "eval.jsonl"
    svc = EvaluationService(repo, MockSTT(), KeywordEvaluator(), log_path=log)
    asyncio.run(svc.evaluate_text("coleta-sangue", "identificacao-paciente", IDEAL, "sessao-9"))
    record = json.loads(log.read_text(encoding="utf-8").splitlines()[0])
    assert record["session_id"] == "sessao-9" and record["passed"] is True


def test_startup_warns_about_open_api_and_transcript_log(make_service, tmp_path, caplog):
    from voice_eval.config import Settings
    from voice_eval.main import create_app

    log_path = tmp_path / "evals.jsonl"
    settings = Settings(_env_file=None, api_keys="", eval_log_path=log_path)
    with caplog.at_level("WARNING", logger="voice_eval.main"):
        create_app(settings, service=make_service())
    text = caplog.text
    assert "API_KEYS vazio" in text and "EVAL_LOG_PATH" in text


def test_startup_is_quiet_with_api_key_and_no_log(make_service, caplog):
    from voice_eval.config import Settings
    from voice_eval.main import create_app

    settings = Settings(_env_file=None, api_keys="segredo")
    with caplog.at_level("WARNING", logger="voice_eval.main"):
        create_app(settings, service=make_service())
    assert caplog.text == ""


def test_empty_env_values_mean_unset(monkeypatch):
    """.env.example ships `EVAL_LOG_PATH=` and `EVAL_TEMPERATURE=` may be left empty."""
    from voice_eval.config import Settings

    monkeypatch.setenv("EVAL_LOG_PATH", "")
    monkeypatch.setenv("EVAL_TEMPERATURE", "")
    settings = Settings(_env_file=None)
    assert settings.eval_log_path is None and settings.eval_temperature is None
