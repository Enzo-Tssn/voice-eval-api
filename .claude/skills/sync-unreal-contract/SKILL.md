---
name: sync-unreal-contract
description: Procedimento ao mudar o contrato HTTP (schemas.py, rotas, campos da resposta, códigos de erro) que o projeto Unreal consome. Use sempre que EvaluationResult, os corpos de requisição ou os error codes forem alterados.
---

# Mudança de contrato com o projeto Unreal

O Unreal roda no Quest e é mantido por outras pessoas: eles não veem seu PR. Quebrar o contrato
sem avisar quebra o treinamento.

1. **Classifique a mudança.**
   - *Aditiva* (campo novo opcional/com default, rota nova): permitida em `/v1`.
   - *Incompatível* (renomear, remover, mudar tipo ou significado): proibida em `/v1`.
     Pare e proponha `/v2` mantendo `/v1` funcionando; confirme com a pessoa antes de seguir.
2. **Atualize o código** em `schemas.py` / `api/`. Campos novos de resposta devem ter default.
3. **Atualize `docs/contract.example.json`** para refletir exatamente os campos do modelo
   (`tests/test_contract.py` compara as chaves).
4. **Atualize `docs/unreal-integration.md`:** tabela de campos, exemplos e o fluxo de decisão
   (`status`, `passed`, `retry_reason`, códigos de erro).
5. Rode `pytest -q`. Se `test_contract` falhar, o exemplo e o modelo divergiram: corrija um dos dois.
6. **Escreva o aviso para o time do Unreal** no PR, em linguagem de quem usa Blueprint: o que
   mudou, se é obrigatório mexer no lado deles e um exemplo da resposta nova.
