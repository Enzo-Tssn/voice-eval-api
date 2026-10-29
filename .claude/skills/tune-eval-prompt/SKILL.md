---
name: tune-eval-prompt
description: Itera no prompt do avaliador LLM, nas regras ou na pontuação de forma mensurável (baseline, uma mudança, comparação). Use quando a avaliação estiver errando, ao trocar EVAL_MODEL ou ao mexer em prompt.py, rules.py ou scoring.py.
---

# Ajustar a avaliação com medição

Objetivo: melhorar sem regredir. Uma mudança por vez, sempre comparando com o baseline.

1. **Baseline.** Rode `voice-eval run-evals --backend openai` (precisa de `OPENAI_API_KEY` no
   ambiente; nunca leia o `.env`). Para não poluir o contexto com a saída longa, prefira delegar
   ao subagent `eval-runner` e receber só o resumo. Guarde o resultado (casos que falham).
2. **Diagnostique cada falha** antes de mexer em qualquer coisa:
   - O critério está ambíguo ou composto? Reescreva em `scenarios/` (mais barato e mais seguro).
   - O caso do golden set está errado? Corrija o caso, com justificativa.
   - O prompt induz o erro (ex.: o modelo presume intenção)? Ajuste `evaluation/prompt.py`.
   - Falta uma trava determinística para item de segurança? Considere `require_keywords`.
   - O modelo é fraco para isso? Teste outro `EVAL_MODEL` (confira nomes e preços atuais na
     documentação oficial; não presuma).
3. **Mude uma coisa só** e rode de novo. Compare caso a caso com o baseline.
4. **Regras de ouro:** nunca baixe `pass_threshold` nem remova um caso para fazer passar; nunca
   dê ao LLM a decisão de nota/aprovação; mantenha a defesa contra injeção (casos `*-injecao`
   devem continuar reprovando).
5. **Rode a suíte offline:** `ruff check .`, `pytest -q`, `voice-eval run-evals --backend keyword`.
6. **Relate** em uma tabela curta: casos que mudaram de estado (antes → depois), modelo usado e o
   que foi alterado. Cole o resultado no PR (há campo no template).
