# Integração com o Unreal (guia para quem mexe no projeto do Quest)

Você não precisa saber Python. Este guia diz o que enviar, o que receber e como reagir.
O contrato é versionado (`/v1`) e só cresce: campos nunca somem nem mudam de nome.

## O fluxo no jogo

```
fala do paciente (áudio pré-gravado/TTS)
   └─► aluno aperta o botão e fala ─► solta o botão
         └─► Unreal monta um WAV ─► POST /v1/evaluate
               └─► resposta JSON ─► decide o que acontece
```

Use **push-to-talk** (botão do controle) no começo: é mais simples e confiável que detectar o fim
da fala automaticamente.

## Lógica de decisão (o que fazer com a resposta)

```
se HTTP != 200            → mostre erro/fallback (veja a tabela de erros em architecture.md)
senão se status == "retry"→ peça para o aluno repetir (feedback já vem pronto); não conta tentativa
senão se passed == true   → avance a história
senão                     → mostre `feedback`; deixe tentar de novo ou avance conforme a regra pedagógica
```

## Campos da resposta

| Campo | Tipo | Uso |
|---|---|---|
| `status` | `"evaluated"` \| `"retry"` | `retry` = a fala não pôde ser avaliada |
| `retry_reason` | `"empty_transcript"` \| `"unintelligible"` \| `null` | Só com `retry` |
| `passed` | bool | Aprovado? (falso quando `retry`) |
| `score` | número 0 a 1 | Nota para relatório; não use para decidir, use `passed` |
| `feedback` | texto | Pode ser mostrado direto ao aluno |
| `transcript` | texto | O que foi entendido (útil para depurar) |
| `criteria[]` | `{id, met, required, evidence}` | Detalhe por critério |
| `critical_errors[]` | `{id, description, evidence}` | Condutas graves detectadas |
| `latency_ms` | inteiro | Tempo gasto no servidor |
| `api_version` | texto | `"1"` |

Exemplo completo: [`contract.example.json`](contract.example.json).

## Os ids precisam bater

`scenario_id` e `question_id` identificam a pergunta no servidor (`scenarios/<id>/scenario.yaml`).
Combine com quem escreve os cenários e guarde o `question_id` junto de cada passo/diálogo no
Unreal (por exemplo, como o nome da linha em uma DataTable). `GET /v1/scenarios/<id>` lista as
perguntas e as falas do paciente para você conferir. Veja também
[`unreal-repo-findings.md`](unreal-repo-findings.md).

### Mapa etapa do quiz → `question_id` (cenário `coleta-sangue`)

Baseado no gabarito do quiz da cena `Procedimento_SceneEvolution` (7 etapas). **Rascunho:** os
ids podem mudar até o grupo fechar; confira com `GET /v1/scenarios/coleta-sangue`.

| Etapa | `question_id` | Observação |
|---|---|---|
| 01 | `apresentacao` | Fala de transição; o paciente não fala (`patient_line` vazio) |
| 02 | `transicao-inicio` | Fala de transição; paciente: "Estou bem, obrigado." |
| 03 | `identificacao-paciente` | Paciente não fala |
| 04 | `alergias` | Paciente não fala |
| 05 | `experiencia-previa-sim` ou `experiencia-previa-nao` | **O Unreal decide a variante**: ela depende do que o paciente respondeu |
| 06 | `consentimento-sim` ou `consentimento-nao` | Idem. No "não" o aluno precisa interromper e investigar |
| 07 | `condicoes-pre-analiticas` | Basta o aluno fazer **uma** das 3 perguntas (refeição, repouso, medicamentos) |

`patient_line` pode vir **vazio** (`""`): significa que o paciente não fala naquela etapa. Não
toque áudio nesse caso. As etapas 01 e 02 são só transição: você pode nem avaliá-las.

## Duas formas de enviar o áudio

**1) Multipart** (`POST /v1/evaluate`): campos `scenario_id`, `question_id`, `session_id` (opcional)
e o arquivo em `audio`. É o formato mais eficiente, mas em Blueprint costuma exigir montar o corpo
na mão ou usar um plugin de HTTP que suporte multipart.

**2) JSON com base64** (`POST /v1/evaluate/base64`): mais fácil em Blueprint.

```json
{
  "scenario_id": "coleta-sangue",
  "question_id": "identificacao-paciente",
  "audio_base64": "<WAV em base64>",
  "audio_format": "wav",
  "session_id": "aluno-anonimo-123"
}
```

Em C++, `FBase64::Encode(const TArray<uint8>&)` faz a codificação. Se enviar `X-API-Key`, ponha
no header da requisição. Não use dados que identifiquem o aluno em `session_id`.

## O áudio precisa ser um WAV de verdade

O captador de microfone do Unreal entrega PCM cru. Sem o cabeçalho de 44 bytes o servidor
responde `422 invalid_audio` ("faltou o cabeçalho RIFF"). Qualquer taxa de amostragem funciona
(o Quest costuma capturar em 48 kHz); informe a taxa real. Mono e 16 bits bastam.

Exemplo em C++ (não foi compilado dentro do projeto, ajuste conforme sua versão da engine):

```cpp
TArray<uint8> BuildWavFromPcm16(const TArray<int16>& Pcm, int32 SampleRate, int16 Channels = 1)
{
    const int32 DataSize = Pcm.Num() * sizeof(int16);
    TArray<uint8> Wav;
    Wav.Reserve(44 + DataSize);

    auto W32 = [&Wav](uint32 V) { Wav.Append(reinterpret_cast<const uint8*>(&V), 4); };
    auto W16 = [&Wav](uint16 V) { Wav.Append(reinterpret_cast<const uint8*>(&V), 2); };
    auto Tag = [&Wav](const char* T) { Wav.Append(reinterpret_cast<const uint8*>(T), 4); };

    Tag("RIFF"); W32(36 + DataSize); Tag("WAVE");
    Tag("fmt "); W32(16); W16(1 /*PCM*/); W16(Channels); W32(SampleRate);
    W32(SampleRate * Channels * 2); W16(Channels * 2); W16(16);
    Tag("data"); W32(DataSize);
    Wav.Append(reinterpret_cast<const uint8*>(Pcm.GetData()), DataSize);
    return Wav;
}
```

Se o captador entregar `float`, converta para `int16` (`FMath::Clamp(x, -1.f, 1.f) * 32767`).

## Rede e permissões no Quest (confira na sua versão da engine)

- Durante o desenvolvimento, o headset e o servidor precisam estar na **mesma rede Wi-Fi**; use o
  IP do computador (não `localhost`) e libere a porta no firewall.
- O Android bloqueia HTTP sem TLS por padrão em versões recentes. Para testes em rede local,
  procure nas configurações Android do projeto a opção de permitir tráfego sem TLS, ou use HTTPS
  (hospedagem com certificado ou um túnel). Confirme na documentação da sua versão.
- O app precisa da permissão de microfone (`RECORD_AUDIO`) e de pedir autorização em tempo de
  execução no Quest.
- Na apresentação, teste a rede com antecedência e tenha o fallback (quiz de texto) pronto.

## Testando sem a OpenAI

Peça a quem roda o servidor para subir em modo falso:
`STT_BACKEND=mock EVALUATOR_BACKEND=keyword MOCK_TRANSCRIPT="<o que o aluno diria>"`.
A resposta usa o contrato real, com palavras-chave em vez de LLM. Dá para construir todo o fluxo
do jogo contra isso e trocar para o servidor real depois, sem mudar nada no Unreal.
