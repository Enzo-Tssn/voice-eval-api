---
paths:
  - "tests/**"
---

# Testes

- Nenhum teste faz chamada de rede nem exige `OPENAI_API_KEY`. Use `MockSTT`, `KeywordEvaluator`
  ou clientes falsos como em `tests/test_providers.py`.
- Teste comportamento, não implementação: cubra o caminho feliz, o erro esperado e o caso de
  borda (áudio vazio, WAV sem cabeçalho, critério ausente na resposta do LLM, injeção de prompt).
- `tests/test_evals.py` e `tests/test_contract.py` são travas de regressão. Se falharem, o
  produto mudou de comportamento ou de contrato: corrija o código ou siga as skills
  `tune-eval-prompt` / `sync-unreal-contract`. Nunca "afrouxe" um teste só para passar.
- Fixtures de áudio são geradas em código (`make_wav`). Não versione áudio real de ninguém.
