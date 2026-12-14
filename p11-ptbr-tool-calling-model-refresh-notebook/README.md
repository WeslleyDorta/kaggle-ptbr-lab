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

Execução no Kaggle (Tesla T4, 2026-12-11): **concluída, completa** — os 4 modelos rodaram. A primeira rodada foi parcial (Gemma 2 2B com `401` gated no Hugging Face); a rerun carregou o Gemma 2 via Kaggle Models, como no P10 v2, e fechou a tabela. Outputs em `outputs/` (`summary.json`, `results.csv`, gráficos e log).

| Modelo | Geração | Estilo | Seleção | Args exatos | Field score | JSON válido | Alucinada | Abstenção | Latência | VRAM |
|---|---|---|---:|---:|---:|---:|---:|---:|---:|---:|
| Qwen 2.5 1.5B | legacy | schema_system | 0,7200 | 0,5900 | 0,6467 | 0,9600 | 0,0200 | 0,2258 | 1,46 s | 3,23 GB |
| Qwen 2.5 1.5B | legacy | few_shot | 0,7600 | 0,6400 | 0,6917 | 0,9900 | 0,0300 | 0,3235 | 1,57 s | 3,26 GB |
| Gemma 2 2B | legacy | schema_system | 0,7700 | 0,6400 | 0,6950 | 1,0000 | 0,0000 | 0,3429 | 2,03 s | 5,43 GB |
| Gemma 2 2B | legacy | few_shot | 0,7800 | 0,7000 | 0,7400 | 0,9900 | 0,0100 | 0,4118 | 2,08 s | 5,46 GB |
| Qwen3.5 2B | current | schema_system | 0,7200 | 0,6400 | 0,6750 | 0,9600 | 0,0000 | 0,2258 | 2,10 s | 4,58 GB |
| Qwen3.5 2B | current | few_shot | 0,7600 | 0,7000 | 0,7250 | 0,9900 | 0,0000 | 0,3235 | 1,94 s | 4,59 GB |
| Gemma 4 E2B | current | schema_system | 0,8000 | 0,7400 | 0,7700 | 1,0000 | 0,0000 | 0,4286 | 2,49 s | 10,34 GB |
| Gemma 4 E2B | current | few_shot | 0,8200 | 0,7500 | 0,7850 | 1,0000 | 0,0000 | 0,4857 | 2,43 s | 10,36 GB |

Chamada falsa nos 35 casos de abstenção esperada: Qwen 2.5 e Qwen3.5 empatam em 0,7742 (schema_system) e 0,6765 (few_shot); Gemma 2 legado faz 0,6571 e 0,5882; Gemma 4 E2B, 0,5714 e 0,5143.

**Leitura:** com a tabela completa, o Gemma 2 legado (seleção 0,77–0,78, abstenção 0,34–0,41) fica em segundo, à frente dos dois Qwen — a ordem de abstenção é Gemma 4 > Gemma 2 > Qwens. O achado do P10 transfere para a geração atual. O Gemma 4 E2B é o melhor em todas as métricas e o único com JSON sempre válido e zero ferramenta alucinada, mas ainda chama ferramenta em mais da metade dos casos em que devia se abster. O Qwen3.5-2B não move seleção nem abstenção em relação ao Qwen 2.5 1.5B — melhora só nos argumentos (+0,05/+0,06 de args exatos) e zera a alucinação de ferramenta. Modelo novo melhora a qualidade da chamada; o "saber não chamar" continua sendo o gargalo, e few-shot segue ajudando todo mundo. Custo: o Gemma 4 usa ~10,4 GB de VRAM e ~2,3 s/caso, contra ~3,2 GB e ~1,4 s do Qwen legado.

## Use na sua IA

Trocar para a geração atual do modelo não calibrou abstenção. Antes de trocar de modelo esperando conserto, meça seleção e abstenção no seu catálogo.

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
