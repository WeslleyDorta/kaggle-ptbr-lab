# P7 (versão completa): Memória de agente em PT-BR — 200 cenários

Versão completa do P7 do `kaggle-ptbr-lab`: quando um fato muda ao longo de várias sessões, o agente responde com o fato atual ou com o fato superado?

- Dataset: [`wdservercentral/ptbr-agent-memory-200`](https://www.kaggle.com/datasets/wdservercentral/ptbr-agent-memory-200) — 200 cenários sintéticos em PT-BR, zero PII (inclui os 20 do piloto).
- Kernel: [`wdservercentral/ptbr-agent-memory-full`](https://www.kaggle.com/code/wdservercentral/ptbr-agent-memory-full) (privado, GPU T4).
- Piloto (20 cenários, commit `de6c799`): Qwen `state_first_oracle` 1,00 de acerto de estado atual contra 0,65 do `mem0_style` (0,30 de fato velho); Gemma `temporal_graph_oracle` 1,00, `long_context` 0,55.

## Desenho

Cada cenário tem 3 sessões (02/11, 01/12 e 09/12/2026): a primeira estabelece um fato, a segunda o revisa e a terceira é um check-in que não reafirma o fato. Balanceamento: 5 domínios × 40 (`agenda`, `financas_ficticias`, `compras`, `suporte_tecnico`, `logistica`), 5 tipos de revisão × 40 (`address_change`, `job_change`, `value_change`, `responsible_change`, `date_change`), dificuldade `easy` 50 / `medium` 100 / `hard` 50. Grading de pool fechado: `current` / `superseded` / `other`.

As 5 abordagens (mesmo cenário e mesma pergunta, só muda o contexto): `long_context`, `dense_rag` (top 4 turnos por similaridade de embedding **bge-m3** — no piloto era overlap léxico), `state_first_oracle` (teto state-first estilo Hindsight), `mem0_style` (lista add-only, sem marcar o superado) e `temporal_graph_oracle` (teto de grafo temporal estilo Graphiti). As abordagens `_oracle` usam a memória de ouro (`facts_json`) e são rotuladas como teto: o Hindsight real (servidor Postgres+pgvector) não roda dentro de um kernel do Kaggle.

Protocolo idêntico ao P3–P6: `Qwen/Qwen2.5-1.5B-Instruct` e `google/gemma-2-2b-it`, Tesla T4, `torch.float16`, `max_new_tokens=160`, `do_sample=False`. Total: 200 cenários × 5 abordagens × 2 modelos = 2.000 gerações.

## Resultados (versão completa)

Rodada no Kaggle em 2026-12-11 (kernel `ptbr-agent-memory-full`, Tesla T4, status `COMPLETE`). Resultados completos em [`outputs/summary.json`](outputs/summary.json) e [`outputs/results.csv`](outputs/results.csv) (2.000 linhas: 2 modelos × 200 cenários × 5 abordagens).

| Modelo | Abordagem | Cenários | JSON Válido | Estado atual | Superseded | Field Score | Latência Média (s) | Pico VRAM (GB) |
| --- | --- | ---: | ---: | ---: | ---: | ---: | ---: | ---: |
| `Qwen/Qwen2.5-1.5B-Instruct` | `long_context` | 200 | **100%** | 0.960 | 0.030 | 0.4850 | 1.5950 | 2.00 |
| `Qwen/Qwen2.5-1.5B-Instruct` | `dense_rag` | 200 | **100%** | 0.785 | 0.210 | 0.3950 | 1.5060 | 2.00 |
| `Qwen/Qwen2.5-1.5B-Instruct` | `state_first_oracle` | 200 | **100%** | 0.985 | 0.000 | 0.9600 | 1.4890 | 1.99 |
| `Qwen/Qwen2.5-1.5B-Instruct` | `mem0_style` | 200 | **100%** | 0.495 | 0.430 | 0.6250 | 1.5370 | 1.99 |
| `Qwen/Qwen2.5-1.5B-Instruct` | `temporal_graph_oracle` | 200 | **100%** | 0.875 | 0.030 | 0.8425 | 1.5010 | 2.00 |
| `google/gemma-2-2b-it` | `long_context` | 200 | **100%** | 0.840 | 0.000 | 0.4250 | 1.7430 | 3.88 |
| `google/gemma-2-2b-it` | `dense_rag` | 200 | **100%** | 0.845 | 0.105 | 0.4250 | 1.8220 | 3.88 |
| `google/gemma-2-2b-it` | `state_first_oracle` | 200 | **100%** | 0.975 | 0.000 | 0.9600 | 1.7860 | 3.87 |
| `google/gemma-2-2b-it` | `mem0_style` | 200 | **100%** | 0.795 | 0.070 | 0.6600 | 1.8360 | 3.87 |
| `google/gemma-2-2b-it` | `temporal_graph_oracle` | 200 | **100%** | 1.000 | 0.000 | 0.6800 | 1.8370 | 3.87 |

Com 200 cenários o quadro do piloto se confirma e fica mais nítido. O teto state-first é a melhor abordagem nos dois modelos (Qwen 0.985, Gemma 0.975 de estado atual, `superseded` 0.000 nos dois): quando a memória entrega só o fato consolidado, o modelo pequeno quase não erra. A lista add-only continua sendo o modo de falha clássico no Qwen (`mem0_style` 0.495 de estado atual, 0.430 de fato velho — pior que os 0.30 do piloto), enquanto no Gemma ela fica em 0.795 com 0.070 de `superseded`. O `dense_rag` com bge-m3 real não resolve o problema de revisão: recupera turnos parecidos, inclusive o fato antigo (Qwen 0.785 / `superseded` 0.210; Gemma 0.845 / 0.105) — similaridade semântica não sabe qual fato é o vigente. Contexto completo depende do modelo: Qwen resolve bem (0.960), Gemma não (0.840). O grafo temporal gabarita no Gemma (1.000) mas no Qwen erra por `other` (0.875, `other` 0.095), não por fato velho. JSON válido foi 100% nas 10 combinações. Leitura prática: para memória de agente com modelo pequeno, consolidar o estado (ou datar a validade) vale mais que recuperar mais contexto.

## Use na sua IA

Consolide o estado da memória e marque fato superado. Guardar tudo solto faz o agente voltar ao fato velho, mesmo com modelo bom respondendo.
