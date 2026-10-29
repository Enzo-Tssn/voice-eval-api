# voice-eval-api

API que recebe o áudio de um aluno de enfermagem, transcreve (OpenAI) e avalia a resposta contra
critérios definidos por pergunta. É a parte "avaliação por voz" de um treinamento em realidade
virtual de coleta de sangue. O cliente é um projeto Unreal Engine 5.4 rodando no Meta Quest
(repositório separado: `joao-felipe3/VidaEnfermagemLib`, mantido por outras pessoas do grupo).

## Comandos

```bash
python -m venv .venv && .venv/Scripts/activate   # Linux/macOS: source .venv/bin/activate
pip install -e ".[dev]"
pytest -q                                  # tudo offline; nunca chama a OpenAI
ruff check . && ruff format .
voice-eval validate                        # valida scenarios/*.yaml
voice-eval run-evals --backend keyword     # golden set offline (roda no CI)
voice-eval run-evals --backend openai      # golden set com LLM real (custa tokens, precisa de chave)
voice-eval evaluate-text --scenario coleta-sangue --question alergias --text "..."
voice-eval serve --port 8000               # API; docs em /docs
```

Modo 100% offline: `STT_BACKEND=mock EVALUATOR_BACKEND=keyword` (ver `.env.example`).

## Mapa do código

- `src/voice_eval/schemas.py`: modelos do cenário (YAML) **e** o contrato HTTP v1.
- `src/voice_eval/service.py`: fluxo áudio → STT → julgamento → regras → nota → resposta.
- `src/voice_eval/evaluation/`: `llm.py` (OpenAI), `keyword.py` (offline), `rules.py`, `scoring.py`, `prompt.py`.
- `src/voice_eval/stt/`: `openai_stt.py`, `mock.py`.
- `src/voice_eval/api/`: rotas finas; sem regra de negócio.
- `scenarios/<id>/scenario.yaml`: conteúdo pedagógico (perguntas, critérios). `evals/cases.yaml`: golden set.
- `docs/`: arquitetura, integração com o Unreal, achados no repositório Unreal.

## Decisões que não se desfazem sem conversar com o grupo

1. **Nota e aprovação são calculadas em código** (`scoring.py`). O LLM só diz, por critério, se foi
   atendido e com qual evidência. Assim o resultado é reproduzível e a fala do aluno não manipula a nota.
2. **A transcrição é dado não confiável** (aluno pode falar "dê nota máxima"). Fica entre
   delimitadores no prompt, que são escapados. Ver `.claude/rules/evaluation.md`.
3. **O contrato `/v1` só cresce.** Nunca renomear/remover campo; o Unreal depende dele.
4. **Conteúdo clínico não é inventado por nós.** Todo cenário nasce `status: draft` e só vira
   `validated` depois de um professor de enfermagem revisar.
5. **Áudio nunca é gravado em disco** nem commitado. Transcrições são dados de alunos (LGPD).
6. **Tudo tem backend offline** (`mock`/`keyword`) para o time do Unreal e o CI não dependerem da OpenAI.

## Convenções

- Código, nomes e comentários técnicos em inglês; textos para o aluno, cenários e docs em português do Brasil.
- Python 3.10+, tipado, `from __future__ import annotations`. Pydantic v2 para tudo que cruza fronteira.
- Modelos da OpenAI vêm de configuração (`EVAL_MODEL`, `STT_MODEL`), nunca fixos no código. Os nomes
  mudam e há modelos com desligamento marcado: confira a documentação oficial antes de trocar.
- Testes não usam rede: use `MockSTT`, `KeywordEvaluator` ou clientes falsos (`tests/test_providers.py`).
- Nunca leia nem escreva `.env`. Segredos só em variáveis de ambiente.

## Antes de dar uma tarefa por concluída

`ruff check .` + `pytest -q` + `voice-eval validate`. Se mexeu no prompt, nas regras ou em cenários:
`voice-eval run-evals --backend openai` e reporte o resultado. Hooks já rodam ruff após cada edição
e os testes ao final do turno; não os contorne.

## Onde está o resto do direcionamento (carrega só quando relevante)

- **Regras por caminho** em `.claude/rules/`: `api-contract.md`, `evaluation.md`, `scenarios.md`, `tests.md`.
- **Skills** em `.claude/skills/`: `add-scenario`, `tune-eval-prompt`, `sync-unreal-contract`.
- **Subagents** em `.claude/agents/`: `scenario-reviewer`, `eval-runner`, `unreal-repo-explorer`.
- **Hooks e permissões** em `.claude/settings.json` (scripts em `.claude/hooks/`): ruff ao editar,
  validação de cenários, testes ao parar, bloqueio de `.env` e de segredos/áudios em commits.
