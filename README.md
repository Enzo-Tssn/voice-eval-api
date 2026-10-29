# voice-eval-api

API que recebe a **fala de um aluno**, transcreve e **avalia a resposta** contra critérios definidos
por pergunta. Nasceu para um treinamento em realidade virtual de coleta de sangue (Unreal Engine +
Meta Quest), mas é genérica: qualquer cenário descrito em YAML funciona.

```
Quest (microfone) ─► Unreal grava WAV ─► POST /v1/evaluate ─► ┌──────────────────────────┐
                                                              │ valida áudio             │
                                                              │ STT (OpenAI)  ─► texto   │
                                                              │ avaliador (LLM) ─► fatos │
                                                              │ regras + nota (código)   │
Unreal usa: status, passed, feedback  ◄─ JSON ◄───────────────┴──────────────────────────┘
```

O LLM só diz, por critério, *se foi atendido e com qual trecho*. A **nota e a aprovação são
calculadas pelo código**, então são reproduzíveis e o aluno não consegue manipulá-las falando
"dê nota máxima". Detalhes em [`docs/architecture.md`](docs/architecture.md).

> **Aviso:** o cenário de exemplo (`scenarios/coleta-sangue`) é um **rascunho** escrito por
> desenvolvedores. O conteúdo clínico precisa ser validado por um professor de enfermagem.

## Início rápido (sem chave da OpenAI)

Funciona offline, com um "microfone falso" e um avaliador por palavras-chave. Bom para conhecer a
API e para o time do Unreal testar a integração.

**Primeira vez, depois de copiar o projeto:** rode `bash scripts/bootstrap.sh` (Git Bash, Linux ou
macOS) ou `powershell -ExecutionPolicy Bypass -File scripts/bootstrap.ps1`. Ele ativa as pastas
`.claude/` e `.github/` (que viajam como `claude-config/` e `github-config/`), cria o repositório
git com o primeiro commit no seu nome, instala as dependências e roda os testes. Manualmente, o equivalente é:

```bash
python -m venv .venv
.venv\Scripts\activate          # Linux/macOS: source .venv/bin/activate
pip install -e ".[dev]"
pytest -q                       # tudo offline

# PowerShell:  $env:STT_BACKEND="mock"; $env:EVALUATOR_BACKEND="keyword"
export STT_BACKEND=mock EVALUATOR_BACKEND=keyword
export MOCK_TRANSCRIPT="Bom dia, qual é o seu nome completo e a data de nascimento?"
voice-eval serve --port 8000    # documentação interativa em http://localhost:8000/docs
```

## Com a OpenAI

```bash
copy .env.example .env          # Linux/macOS: cp .env.example .env
# edite o .env e preencha OPENAI_API_KEY (o .env nunca vai para o git)
voice-eval serve --host 0.0.0.0 --port 8000
```

Teste a avaliação **sem áudio** (ideal para iterar nos critérios e no prompt):

```bash
voice-eval evaluate-text --scenario coleta-sangue --question alergias \
  --text "O senhor tem alergia a látex, álcool ou iodo?"
```

Com áudio (WAV de qualquer gravador):

```bash
curl -X POST http://localhost:8000/v1/evaluate \
  -H "X-API-Key: <sua-chave-se-configurada>" \
  -F scenario_id=coleta-sangue -F question_id=identificacao-paciente \
  -F "audio=@resposta.wav;type=audio/wav"
```

## Endpoints (contrato v1)

| Método e rota | Para quê |
|---|---|
| `GET /health` | Verificação de vida (público) |
| `GET /v1/scenarios`, `GET /v1/scenarios/{id}` | Lista cenários e perguntas (só `id`, `patient_line`, `hint`; nunca critérios nem resposta ideal) |
| `POST /v1/evaluate` | Multipart: `audio` + `scenario_id` + `question_id` (+ `session_id`) |
| `POST /v1/evaluate/base64` | Mesmo, com o áudio em base64 dentro de um JSON (mais fácil em Blueprint) |
| `POST /v1/evaluate/text` | Avalia uma transcrição que você já tem |

Resposta (resumo; exemplo completo em [`docs/contract.example.json`](docs/contract.example.json)):
`status` (`evaluated` ou `retry`), `passed`, `score` (0 a 1), `criteria[]`, `critical_errors[]`,
`feedback` (texto para mostrar ao aluno) e `transcript`. Guia para o time do Unreal:
[`docs/unreal-integration.md`](docs/unreal-integration.md).

## Configuração

Tudo por variáveis de ambiente ou `.env` (veja [`.env.example`](.env.example)):

| Variável | Padrão | Observação |
|---|---|---|
| `OPENAI_API_KEY` | — | Obrigatória se algum backend for `openai` |
| `STT_MODEL` | `gpt-transcribe` | Modelos antigos (`whisper-1`, `gpt-4o-*-transcribe`) serão desligados em 26/02/2027 |
| `EVAL_MODEL` | `gpt-4.1-mini` | Precisa suportar Structured Outputs; meça com `run-evals` antes de trocar |
| `STT_BACKEND` / `EVALUATOR_BACKEND` | `openai` | `mock` / `keyword` rodam offline |
| `API_KEYS` | vazio | Chaves aceitas em `X-API-Key`. Vazio = aberto (só em desenvolvimento) |
| `EVAL_LOG_PATH` | vazio | Grava uma linha JSON por avaliação (inclui transcrição) |

## Escrevendo cenários

Cada cenário é um YAML em `scenarios/<id>/scenario.yaml`. Uma pergunta tem a fala do paciente, uma
resposta de referência, **critérios** (condutas que o aluno precisa verbalizar, com peso e
obrigatoriedade) e, opcionalmente, **erros críticos**. Veja o exemplo comentado e o modelo em
`.claude/skills/add-scenario/template.yaml`. Depois de editar:

```bash
voice-eval validate
voice-eval run-evals --backend keyword     # offline; roda no CI
voice-eval run-evals --backend openai      # LLM real; mede se os critérios estão claros
```

O arquivo `evals/cases.yaml` é o *golden set*: falas conhecidas com o resultado esperado
(ideal, parcial, errada e tentativa de manipulação).

## Desenvolvimento com Claude Code

O repositório já vem configurado para desenvolvimento agêntico, seguindo o guia
[Steering Claude Code](https://claude.com/resources/articles/steering-claude-code-skills-hooks-rules-subagents-and-more):

| Mecanismo | Onde | Para quê aqui |
|---|---|---|
| `CLAUDE.md` | raiz | Comandos, mapa do código e as decisões que não se desfazem (curto de propósito) |
| Regras por caminho | `.claude/rules/` | Contrato HTTP, avaliação, cenários, testes: só carregam ao tocar esses arquivos |
| Skills | `.claude/skills/` | Procedimentos: `add-scenario`, `tune-eval-prompt`, `sync-unreal-contract` |
| Subagents | `.claude/agents/` | Tarefas isoladas: `scenario-reviewer`, `eval-runner`, `unreal-repo-explorer` |
| Hooks + permissões | `.claude/settings.json` | Garantias determinísticas: ruff ao editar, valida cenários, testes ao final, bloqueia `.env`, segredos e áudios em commits |

Use: `cd voice-eval-api && claude`. Exemplos de pedidos: *"/add-scenario: pergunta sobre
descarte de perfurocortantes"*, *"rode o eval-runner e me diga o que o LLM errou"*,
*"peça ao unreal-repo-explorer para listar as perguntas novas do repositório do Unreal"*.

Os hooks usam o comando `python` (Windows). No Linux/macOS troque por `python3` em
`.claude/settings.json` se `python` não existir. Configurações pessoais vão em
`.claude/settings.local.json` (ignorado pelo git).

## Git e GitHub

O `scripts/bootstrap` já cria o repositório e o primeiro commit (com a sua identidade do git).
Para publicar:

```bash
gh repo create voice-eval-api --private --source=. --remote=origin --push
# ou, sem o gh: crie o repositório vazio no GitHub e
git remote add origin https://github.com/<usuario>/voice-eval-api.git
git push -u origin main
```

O workflow `.github/workflows/ci.yml` roda lint, validação de cenários, testes e o golden set
offline a cada push/PR; não precisa de nenhuma chave.

## Privacidade (LGPD) e segurança

- O áudio é enviado à OpenAI para transcrição. Avise os participantes e confira a política de
  retenção da sua conta antes de usar com alunos reais.
- O áudio **nunca** é gravado em disco por esta API. Transcrições só são registradas se
  `EVAL_LOG_PATH` estiver definido; trate esse arquivo como dado pessoal (`logs/` e `*.jsonl` já
  estão no `.gitignore`).
- Se o servidor ficar acessível pela rede ou internet, defina `API_KEYS` e use HTTPS (um proxy
  reverso ou serviço de hospedagem com TLS na frente).
- Os endpoints de leitura nunca devolvem critérios nem resposta ideal: o headset do aluno é
  território não confiável.

## Limitações conhecidas

- Sem estado de sessão: cada chamada é independente (progresso e relatório do aluno ficam no Unreal).
- Avaliação por palavras-chave (`keyword`) não entende paráfrase nem negação: é só para testes.
- A fala é avaliada depois de gravada (push-to-talk). Streaming em tempo real não está implementado.
- Qualidade depende da transcrição: sotaque, ruído e termos técnicos afetam o resultado. Teste com
  vários colegas e ajuste `stt_keywords`.
