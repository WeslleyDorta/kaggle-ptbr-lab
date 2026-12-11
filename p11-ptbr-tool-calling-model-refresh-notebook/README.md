# P11 — Atualização de modelos: os achados transferem para a geração atual?

**Pergunta:** os resultados da série kaggle-ptbr-lab, medidos com modelos
pequenos de 2024, continuam valendo na geração atual de modelos pequenos —
ou o gargalo já mudou de lugar?

O P11 roda o **mesmo protocolo do P10** (100 cenários PT-BR de tool calling
para desenvolvimento, 65 com ferramenta de ouro e 35 de abstenção esperada,
catálogo de 5–8 ferramentas com distratores, estilos `schema_system` e
`few_shot`, mesmas métricas) com **4 modelos**: as âncoras legadas da série
e a geração atual pequena. Mesmo dataset do P10, sem duplicar:
`wdservercentral/ptbr-tool-calling-100`.

## Critério de escolha dos modelos

Estratégia decidida em 2026-12-11: o ativo da série é o dataset e o
protocolo em PT-BR; modelo é variável que gira a cada trimestre. Âncora
legada mantém a comparabilidade com P1–P10; a geração atual é o par
principal. Critérios: caber numa T4 gratuita em float16, licença aberta,
download público sem gate, instruct com JSON e português razoável, e ser o
modelo que a comunidade realmente usaria hoje num produto pequeno.

## Verificação dos modelos (Hugging Face, 2026-12-11)

Conferido na API do Hub (`/api/models/<id>?blobs=true`) e nos model cards,
não em snippet de busca:

| Modelo | Repo HF | Licença | Gated | Arquitetura | Tamanho safetensors |
|---|---|---|---|---|---:|
| Qwen 2.5 1.5B (legado) | `Qwen/Qwen2.5-1.5B-Instruct` | Apache-2.0 | não | `Qwen2ForCausalLM` | ~3,1 GB |
| Gemma 2 2B (legado) | `google/gemma-2-2b-it` | Gemma | manual | `Gemma2ForCausalLM` | ~5,3 GB |
| Qwen3.5 2B (atual) | `Qwen/Qwen3.5-2B` | Apache-2.0 | não | `Qwen3_5ForConditionalGeneration` | ~4,6 GB |
| Gemma 4 E2B (atual) | `google/gemma-4-E2B-it` | Apache-2.0 | não | `Gemma4ForConditionalGeneration` | ~10,3 GB |

Notas honestas:

- Os dois modelos atuais são **multimodais** (texto+imagem; o Gemma 4 E2B
  também áudio) e rodam aqui só com entrada de texto, via `AutoProcessor` +
  `AutoModelForMultimodalLM`, como manda o model card do Gemma 4. O E4B
  (~16 GB) não cabe com folga em float16 numa T4 de 16 GB, por isso o E2B.
  O Qwen3.5-4B (~9,3 GB) caberia, mas o 2B é o par justo com o legado de
  1.5B e com o E2B.
- **Thinking desligado**: `enable_thinking=False` no chat template onde
  suportado; o card do Qwen3.5-2B diz que ele já opera em non-thinking por
  padrão. Blocos de thinking vazados são removidos antes do grading.
- **float16 para todos**, como no resto da série (a T4 não tem bf16
  nativo), mesmo os cards recomendando bf16/`dtype="auto"`. Documentado
  porque pode custar um pouco de qualidade nos modelos atuais.
- Qwen3.5/Gemma 4 exigem `transformers` recente; o notebook confere a
  versão e atualiza se estiver abaixo de 5.6.
- Se um modelo falhar ao carregar, o notebook registra `LOAD_ERROR` no
  resumo e continua com os demais — resultado parcial honesto em vez de
  kernel morto.

## Protocolo

Tesla T4, float16, `max_new_tokens=160`, `do_sample=False`. Saída: somente
`{"tool": "nome_ou_null", "arguments": {...}}`. 4 modelos × 100 cenários ×
2 estilos = 800 gerações, estimativa de **40–70 min de T4**.

**Métricas:** acurácia de seleção da ferramenta, acerto exato e field score
dos argumentos, JSON válido, ferramenta alucinada, acurácia de abstenção,
chamada falsa, latência média e pico de VRAM por modelo.

## Resultados

_Preencher após a execução no Kaggle — nenhum número inventado._

| Modelo | Geração | Estilo | Seleção | Args exatos | Field score | JSON válido | Alucinada | Abstenção | Latência | VRAM |
|---|---|---|---:|---:|---:|---:|---:|---:|---:|---:|
| Qwen 2.5 1.5B | legacy | schema_system | — | — | — | — | — | — | — | — |
| Qwen 2.5 1.5B | legacy | few_shot | — | — | — | — | — | — | — | — |
| Gemma 2 2B | legacy | schema_system | — | — | — | — | — | — | — | — |
| Gemma 2 2B | legacy | few_shot | — | — | — | — | — | — | — | — |
| Qwen3.5 2B | current | schema_system | — | — | — | — | — | — | — | — |
| Qwen3.5 2B | current | few_shot | — | — | — | — | — | — | — | — |
| Gemma 4 E2B | current | schema_system | — | — | — | — | — | — | — | — |
| Gemma 4 E2B | current | few_shot | — | — | — | — | — | — | — | — |

## Limitações honestas

100 cenários sintéticos, catálogo pequeno, pedidos sem acento e com valores
explícitos. Modelos atuais multimodais rodando só texto em float16, thinking
desligado. Mede seleção, argumentos e abstenção de uma chamada isolada —
não um agente completo. A comparação legado vs atual é justa no protocolo,
não no tamanho exato: o Gemma 4 E2B tem 2,3B efetivos (5,1B com embeddings)
contra 2B do Gemma 2.

## Arquivos

- `p11-model-refresh-notebook/` — notebook (12 células), depende do dataset do P10
- `build_notebook.py`, `smoke_test.py`, `VALIDATION.md`

Dataset (P10): https://www.kaggle.com/datasets/wdservercentral/ptbr-tool-calling-100
Kernel: https://www.kaggle.com/code/wdservercentral/ptbr-tool-calling-model-refresh
