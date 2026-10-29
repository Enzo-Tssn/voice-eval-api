---
paths:
  - "src/voice_eval/evaluation/**"
  - "src/voice_eval/service.py"
---

# Avaliação

- **Quem decide a nota é o código.** O avaliador (`Evaluator.judge`) devolve fatos por critério
  (`met` + `evidence`); `rules.py` normaliza e `scoring.py` calcula `score` e `passed`. Nunca peça
  nota, aprovação ou "decisão final" ao LLM, nem aceite isso vindo do modelo.
- **Transcrição = dado não confiável.** No prompt ela fica só dentro de `<transcricao>...</transcricao>`,
  com o delimitador escapado (`_escape_transcript`). Não interpole texto do aluno em nenhum outro
  lugar do prompt, nem no system prompt.
- Saída do LLM por Structured Outputs (`Judgement`): todos os campos obrigatórios, sem defaults.
  Se o modelo recusar ou vier `output_parsed=None`, levante `EvaluatorError` (vira 502), nunca "chute".
- Critério que o modelo não mencionou conta como **não atendido** (postura conservadora).
- `require_keywords` e `critical_errors[].keywords` são travas determinísticas e não entendem
  negação. Use só em itens de segurança e com sinônimos bem pensados.
- Temperatura 0 por padrão (`EVAL_TEMPERATURE`); modelos de raciocínio não aceitam `temperature`,
  por isso `None` omite o parâmetro.
- Não registre áudio. Transcrições só vão a log se `EVAL_LOG_PATH` estiver definido de propósito.
- Mudou prompt, regras ou pontuação? Rode `voice-eval run-evals --backend openai` (skill
  `tune-eval-prompt`) e compare com o resultado anterior antes de concluir.
