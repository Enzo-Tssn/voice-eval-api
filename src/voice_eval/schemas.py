"""Modelos de dados.

Dois grupos:
- Domínio do cenário (carregado de YAML): Scenario, Question, Criterion, CriticalError.
- Contrato HTTP (o que o Unreal envia e recebe): *Request, EvaluationResult, *Public.

MUDANÇAS NO CONTRATO HTTP afetam o projeto Unreal. Só adicione campos (nunca renomeie ou
remova) dentro da mesma API_VERSION. Veja .claude/skills/sync-unreal-contract.
"""

from __future__ import annotations

from typing import Literal

from pydantic import BaseModel, ConfigDict, Field, model_validator

API_VERSION = "1"
ID_PATTERN = r"^[a-z0-9][a-z0-9_-]*$"


# ------------------------------------------------------------------------------------------
# Domínio do cenário
# ------------------------------------------------------------------------------------------
class _Strict(BaseModel):
    """Rejeita campos desconhecidos: pega erros de digitação nos YAML."""

    model_config = ConfigDict(extra="forbid")


class Criterion(_Strict):
    id: str = Field(pattern=ID_PATTERN)
    description: str
    required: bool = True
    weight: float = Field(default=1.0, gt=0)
    # Sinônimos/termos típicos. Usados pelo backend `keyword` e como dica para o LLM.
    keywords: list[str] = Field(default_factory=list)
    # Se true, o critério só vale se alguma keyword aparecer na fala (trava determinística
    # para itens de segurança). Cuidado: derruba paráfrases legítimas; liste bons sinônimos.
    require_keywords: bool = False

    @model_validator(mode="after")
    def _require_needs_keywords(self) -> Criterion:
        if self.require_keywords and not self.keywords:
            raise ValueError(f"critério '{self.id}': require_keywords exige keywords")
        return self


class CriticalError(_Strict):
    id: str = Field(pattern=ID_PATTERN)
    description: str
    # Se qualquer termo aparecer, o erro crítico é marcado sem consultar o LLM.
    # Não entende negação ("não vou dispensar a luva"). Use com parcimônia.
    keywords: list[str] = Field(default_factory=list)


class Question(_Strict):
    id: str = Field(pattern=ID_PATTERN)
    # Vazio = o paciente não fala nesta etapa (o aluno age por iniciativa própria).
    patient_line: str = ""
    ideal_answer: str
    criteria: list[Criterion] = Field(min_length=1)
    critical_errors: list[CriticalError] = Field(default_factory=list)
    pass_threshold: float = Field(default=0.7, ge=0.0, le=1.0)
    hint: str | None = None

    @model_validator(mode="after")
    def _unique_ids(self) -> Question:
        for label, items in (
            ("critérios", self.criteria),
            ("erros críticos", self.critical_errors),
        ):
            ids = [i.id for i in items]
            if len(ids) != len(set(ids)):
                raise ValueError(f"pergunta '{self.id}': ids duplicados em {label}")
        return self


class Scenario(_Strict):
    id: str = Field(pattern=ID_PATTERN)
    title: str
    language: str = "pt-BR"
    # "draft" = criado por desenvolvedores; "validated" = revisado por um professor/especialista.
    status: Literal["draft", "validated"] = "draft"
    description: str = ""
    # Vocabulário técnico que ajuda a transcrição (termos difíceis, nomes de materiais).
    stt_keywords: list[str] = Field(default_factory=list)
    questions: list[Question] = Field(min_length=1)

    @model_validator(mode="after")
    def _unique_question_ids(self) -> Scenario:
        ids = [q.id for q in self.questions]
        if len(ids) != len(set(ids)):
            raise ValueError(f"cenário '{self.id}': ids de perguntas duplicados")
        return self

    def get_question(self, question_id: str) -> Question | None:
        return next((q for q in self.questions if q.id == question_id), None)


# ------------------------------------------------------------------------------------------
# Julgamento (saída estruturada do avaliador; também usada pelo backend de palavras-chave)
# Todos os campos são obrigatórios: o Structured Outputs da OpenAI não aceita defaults.
# ------------------------------------------------------------------------------------------
class CriterionJudgement(BaseModel):
    id: str
    met: bool
    evidence: str


class CriticalErrorJudgement(BaseModel):
    id: str
    evidence: str


class Judgement(BaseModel):
    unintelligible: bool
    criteria: list[CriterionJudgement]
    critical_errors: list[CriticalErrorJudgement]
    feedback: str


# ------------------------------------------------------------------------------------------
# Contrato HTTP v1
# ------------------------------------------------------------------------------------------
class QuestionPublic(BaseModel):
    """O que o cliente pode ver de uma pergunta. Nunca inclui resposta ideal nem critérios."""

    id: str
    patient_line: str
    hint: str | None = None


class ScenarioSummary(BaseModel):
    id: str
    title: str
    language: str
    status: str
    question_count: int


class ScenarioPublic(ScenarioSummary):
    questions: list[QuestionPublic]


class EvaluateTextRequest(BaseModel):
    scenario_id: str
    question_id: str
    transcript: str
    session_id: str | None = None


class EvaluateBase64Request(BaseModel):
    scenario_id: str
    question_id: str
    # Áudio codificado em base64 (útil em Blueprints, onde multipart é trabalhoso).
    audio_base64: str = Field(max_length=35_000_000)
    audio_format: Literal["wav", "mp3", "m4a", "mp4", "mpeg", "mpga", "webm"] = "wav"
    session_id: str | None = None


class CriterionResult(BaseModel):
    id: str
    met: bool
    required: bool
    evidence: str = ""


class CriticalErrorResult(BaseModel):
    id: str
    description: str
    evidence: str = ""


class EvaluationResult(BaseModel):
    api_version: str = API_VERSION
    scenario_id: str
    question_id: str
    # "evaluated": use `passed`. "retry": a fala não pôde ser avaliada; peça para repetir.
    status: Literal["evaluated", "retry"]
    retry_reason: Literal["empty_transcript", "unintelligible"] | None = None
    transcript: str
    score: float = Field(ge=0.0, le=1.0)
    passed: bool
    criteria: list[CriterionResult]
    critical_errors: list[CriticalErrorResult]
    feedback: str
    latency_ms: int = 0
