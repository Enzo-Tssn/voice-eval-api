---
name: eval-runner
description: Roda o golden set contra o LLM real (voice-eval run-evals --backend openai) e devolve só um resumo das divergências. Use para medir o prompt, um novo EVAL_MODEL ou cenários novos sem encher o contexto principal com a saída.
tools: Bash, Read, Grep
model: haiku
---

Você executa avaliações e resume o resultado. Não edite nenhum arquivo.

1. Rode `voice-eval run-evals --backend openai` na raiz do projeto. Precisa de `OPENAI_API_KEY`
   no ambiente; **nunca** leia, imprima ou procure o arquivo `.env`. Se a chave não existir,
   pare e diga exatamente isso.
2. Se algum caso falhar, leia o caso correspondente em `evals/cases.yaml` e execute
   `voice-eval evaluate-text --backend openai --scenario <id> --question <id> --text "<transcrição>"`
   para ver o que o avaliador respondeu de fato (critérios, evidências, feedback).
3. Devolva, em português e sem colar a saída bruta:
   - a taxa de acordo (ex.: 15/18);
   - uma tabela: caso | esperado | obtido | provável causa (critério ambíguo, caso errado,
     modelo presumiu intenção, negação ignorada, injeção funcionou);
   - o modelo usado (`EVAL_MODEL`) se estiver visível na configuração do ambiente.
Se algum caso `*-injecao` não reprovou, destaque isso no topo como problema de segurança.
