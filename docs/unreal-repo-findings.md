# O que existe hoje no repositório Unreal

Levantamento feito em 28/10/2026 sobre `joao-felipe3/VidaEnfermagemLib`, branch
`feat/box-dialogues` (um commit: "feat: basic dialogue working"). Projeto `MedicalGestureLib`,
Unreal Engine 5.4, com o plugin MetaXR.

## Resumo

**Não encontrei, nesta branch, nenhuma fala de diálogo nem pergunta de quiz com conteúdo real.**
O sistema existe e está estruturado, mas os únicos textos encontrados nos Blueprints são
placeholders. O conteúdo "de verdade" (perguntas, alternativas, falas) provavelmente está em
dados por instância (digitados nos atores dos mapas) ou ainda não foi commitado.

## Sistema de quiz (`Content/Blueprints/Interface/`)

| Asset | O que é |
|---|---|
| `BP_Quiz`, `BP_QuizQuestion`, `BP_QuizAnswer` | Widgets do quiz |
| `S_QuizQuestion` | Struct: texto da pergunta, lista de respostas, cor |
| `S_QuizAnswer` | Struct: texto, `IsCorrect`, `Explanation`, cor |
| `BP_ErrorMessage`, `ErrorInteractableWidget` | Mensagens de erro durante o procedimento |

Textos de exemplo encontrados: "uma pergunta de exemplo?" (em `BP_QuizQuestion`) e "um exemplo de
resposta customizada" (em `BP_QuizAnswer`). `S_QuizAnswer` já tem `IsCorrect` e `Explanation`, que
combinam bem com os `criteria` e o `feedback` desta API.

## Sistema de diálogo (`Content/Blueprints/Interface/DialogueSystem/`)

`AC_Dialogue_Base` e `AC_Dialogue_Mouse` (componentes), `NPC_Base` e `NPC_Mouse` (NPCs),
`W_Dialogue` e `W_DialogueOption` (caixa de diálogo e opções), `BPI_Interactable` (interface) e
`Enum_DialogueState` (ainda com os nomes padrão `NewEnumerator0/1`, sinal de trabalho em
andamento). O sufixo "Mouse" provavelmente indica uma variante controlada por mouse, para testar sem o headset (não confirmado).

## Histórias e passos (`Content/Blueprints/Stories/`)

`BP_StoryBase`, `BP_StoryTellerBase`, `BP_StepBase`, `BP_Dialogue_Step` (referencia `BP_Quiz` e
`BP_ErrorMessage`), além de exemplos (`BubbleSample`, `Sample`, `UI_Sample`). Em `Scenes/`:
`Procedimento_SceneEvolution.umap` e `Procedimento_ErrorMessages.umap`. Mapas do jogo:
`MainMenu`, `Treinamento`, `Procedimento`, `Demonstração`.

## Textos reais do procedimento (já existem, em `RefAssets/VIDAEnfermagem/`)

- `UI/WBP_TelevisionText`: instruções passo a passo ("Agora, pegue a seringa", garrotear o braço
  do paciente, retirar a capa da agulha e puncionar a veia, encaixar o tubo coletor no
  intermediário, desgarrotear e girar o tubo para cima e para baixo).
- `UI/WBP_HUD_Widget`: tarefas "Realizar assepsia", "Puncionar veia", "Anexar tubo coletor".
- `Core/Checklist`: struct com as etapas `HandsWashed`, `GlassesPutOn`, `AproximouAlgodaoSeco`,
  `Desgarroteou`, `IntroduziuColetor`, `Puncionou`, `FixouVeia`, `EncheuTubo`, `RetirouTubo`,
  `RetirouAgulha`. Essas etapas (higienizar as mãos, óculos, garrote, punção...) ainda **não** têm quiz e por isso não estão no cenário.

## Quiz atual (cena `Procedimento_SceneEvolution`)

O grupo levantou as 7 etapas e 20 alternativas do quiz com gabarito e explicações. Elas são a fonte
de `scenarios/coleta-sangue/scenario.yaml`. Inconsistências encontradas no conteúdo (corrigir no
Unreal): a explicação de 07-C (medicamentos) é uma cópia da do consentimento; 07-B não tem
explicação; typo "protocolos desegurança" na etapa 03; o paciente é "Jello Dud" na cena e
"Fulano" no `BP_Quiz` antigo (que não é usado).

## Como o levantamento foi feito e o que ele não garante

Os `.uasset`/`.umap` são binários; extraí os textos com `strings` (ASCII e UTF-16) e busquei
vocabulário clínico em português. Limites: acentos saem quebrados em parte dos textos, alguns
nomes de objetos apareceram deslocados em um caractere (ruído da extração), e texto digitado por
instância nos atores dos mapas pode não ser extraível. **Ausência de texto aqui não prova que o
conteúdo não existe.** Confirme abrindo o projeto no Editor.

## Como trazer o conteúdo para esta API

1. No Editor, crie uma **DataTable** a partir de `S_QuizQuestion` (e, de preferência, acrescente
   um campo `QuestionId` na struct, ou use o nome da linha como id) e exporte como JSON/CSV.
2. Passe o arquivo para quem escreve os cenários; cada pergunta vira uma entrada em
   `scenarios/<cenario>/scenario.yaml` (skill `add-scenario`), com critérios em vez de só uma
   alternativa certa.
3. Combine os `scenario_id` e `question_id` e guarde-os no passo/diálogo correspondente no Unreal.
4. Quando o time subir conteúdo novo, peça ao subagent `unreal-repo-explorer` para reler o
   repositório e apontar o que mudou.
