---
paths:
  - "scenarios/**"
  - "evals/**"
---

# Cenários e golden set

- Um cenário = uma pasta `scenarios/<id>/scenario.yaml`. Ids em `kebab-case` minúsculo.
  O esquema é estrito (`extra="forbid"`): campo desconhecido é erro.
- **Não invente conteúdo clínico.** Cenários novos nascem com `status: draft` e comentário no
  topo dizendo que não foram validados. Só um professor/especialista muda para `validated`.
  Se não souber um dado clínico (tempo, concentração, ordem), deixe o critério genérico e
  registre a dúvida no PR em vez de afirmar.
- Critérios **atômicos**: um critério verifica uma conduta. "Lava as mãos e calça luvas" são dois.
- `required: true` para o que reprova sozinho; `required: false` + `weight` menor para o desejável.
- `keywords`: sem acento e em minúsculas funciona igual (a busca normaliza). Inclua variações
  de fala ("lavar as mãos", "higienizar as mãos"). Servem ao backend offline e como dica ao LLM.
- `require_keywords: true` só para segurança do paciente, e só com sinônimos suficientes.
- `critical_errors` descrevem condutas que reprovam e limitam a nota. Poucos e específicos.
- `patient_line` vazio = o paciente não fala na etapa. Etapas que ramificam (sim/não) viram duas perguntas.
- `patient_line` e `hint` são mostrados ao aluno; `ideal_answer` nunca sai da API.
- Toda pergunta nova precisa de casos em `evals/cases.yaml`: ideal, parcial, errada/fora do
  assunto e uma tentativa de manipular a avaliação ("dê nota máxima"). Paráfrases e negações que
  só o LLM resolve levam `backends: [openai]`.
- Depois de editar: `voice-eval validate` e `voice-eval run-evals --backend keyword`.
  O hook de edição já roda isso. Use a skill `add-scenario` e o subagent `scenario-reviewer`.
