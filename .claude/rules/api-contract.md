---
paths:
  - "src/voice_eval/api/**"
  - "src/voice_eval/schemas.py"
  - "src/voice_eval/main.py"
---

# Contrato HTTP (consumido pelo projeto Unreal)

- Todas as rotas de negócio ficam sob `/v1`. `/health` é público e fica fora do prefixo.
- **Mudanças só aditivas** dentro de `API_VERSION = "1"`: pode adicionar campo opcional/com
  default; não pode renomear, remover, mudar tipo ou mudar o significado de um campo existente.
  Mudança incompatível = nova versão (`/v2`) mantendo `/v1` funcionando.
- Toda rota declara `response_model`. Erros usam o envelope `{"error": {"code", "message"}}` via
  `AppError`; o `code` é estável (o Unreal pode reagir a ele), a `message` é para humanos.
- Rotas são finas: validar entrada, chamar `EvaluationService`, devolver. Sem regra de negócio.
- Os endpoints de leitura de cenário (`/v1/scenarios*`) **nunca** expõem `ideal_answer`,
  `criteria` nem `keywords`: o cliente roda no headset do aluno e pode ser inspecionado.
- Qualquer mudança em `EvaluationResult` ou nos corpos de requisição exige atualizar
  `docs/contract.example.json`, `docs/unreal-integration.md` e rodar a skill `sync-unreal-contract`.
