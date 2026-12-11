# P7: Memória de agente em PT-BR — quando um fato muda, o modelo lembra o novo ou o velho?

Benchmark de memória de agente em português brasileiro. O P7 muda de pergunta em relação ao P5/P6: não é mais extrair uma expressão, é **manter o estado atual de um fato ao longo de várias sessões**. No P6, dar uma data de referência não resolveu expressões temporais ambíguas (delta −0,044 Qwen, −0,032 Gemma). Aqui a pergunta é se o desenho da memória resolve o que o prompt não resolveu: quando um fato muda, o agente responde com o fato novo ou com o fato velho?

## O que tem aqui

| Pasta | Conteúdo |
| --- | --- |
| `p7-memory-dataset/` | Dataset piloto com 20 cenários multi-sessão (CSV + JSONL), `build_and_validate.py`, `dataset-metadata.json` e README |
| `p7-memory-notebook/` | Notebook baseline `ptbr_agent_memory_baseline.ipynb` + `kernel-metadata.json` (GPU T4, privado) |

## O dataset (piloto, 20 cenários)

20 cenários sintéticos em PT-BR, zero PII, 5 domínios × 4 casos (`agenda`, `financas_ficticias`, `compras`, `suporte_tecnico`, `logistica`) e 3 níveis (`easy` 5, `medium` 10, `hard` 5). Cada cenário tem 3 sessões com datas fixas (02/11, 01/12 e 09/12/2026 — a mesma data de referência do P6):

| Sessão | Papel |
| --- | --- |
| 1 (02/11/2026) | Estabelece um fato |
| 2 (01/12/2026) | Revisa esse fato (explícita no `easy`, implícita no `medium`, com distrator no `hard`, quando o valor antigo reaparece em outro contexto) |
| 3 (09/12/2026) | Check-in curto que **não** reafirma o fato revisado |

A pergunta pede o estado atual. O grading é de **pool fechado**: a resposta é classificada como `current` (estado atual, certo), `superseded` (valor antigo — o erro que o lab quer medir) ou `other` (qualquer outra coisa).

| Tipo de revisão | Casos | Exemplos |
| --- | --- | --- |
| `address_change` | 4 | endereço da filial, de cobrança, de entrega, do datacenter |
| `job_change` | 4 | gerente de projetos, fornecedor principal, técnico de chamados, transportadora |
| `value_change` | 4 | orçamento, limite do cartão, preço do lote, frete |
| `responsible_change` | 4 | fechamento mensal, comprador, plantão, rota Sul |
| `date_change` | 4 | kickoff, vencimento do contrato, manutenção, entrega do contêiner |

Cada cenário carrega ainda `facts_json`: a lista de fatos de ouro (1 `current` + 1 `superseded` + 1 `stable`, fato que não muda). É ela que alimenta as baselines `_oracle` — ver abaixo.

## As 5 abordagens

O mesmo cenário e a mesma pergunta para as 5; só muda o contexto que o modelo vê:

| Abordagem | O que o modelo vê | O que ela simula |
| --- | --- | --- |
| `long_context` | Todas as sessões, na íntegra | Baseline sem memória: jogar tudo no contexto |
| `dense_rag` | Os 4 turnos mais parecidos com a pergunta (overlap léxico no piloto; bge-m3 na versão completa) | RAG denso sobre o histórico |
| `state_first_oracle` | Só a tabela consolidada de estado atual (fatos `current` + `stable`) | **Teto** de um sistema state-first estilo Hindsight, se retain+reflect funcionassem perfeitamente |
| `mem0_style` | A lista de todos os fatos (novo + antigo + estável), sem marcar o que foi superado | Memória add-only, sem consolidação |
| `temporal_graph_oracle` | As arestas temporais com validade (`value`, `valid_from`, `valid_to`) | **Teto** de um grafo temporal estilo Graphiti, com extração perfeita |

## O protocolo

Idêntico ao P3–P6, para o resultado ser comparável: mesmos modelos (`Qwen/Qwen2.5-1.5B-Instruct` e `google/gemma-2-2b-it`), mesma GPU Tesla T4, `torch.float16`, `max_new_tokens=160`, `do_sample=False`, mesmo prompt de extração JSON e mesmas métricas de base (`avg_field_score`, `exact_key_match`, `json_valid_rate`, latência e pico de VRAM). A diferença é o desenho: cada modelo avalia 20 cenários × 5 abordagens (100 gerações por modelo, 200 no total no piloto), e a métrica principal é a **acurácia de estado atual** (`current_state_accuracy`), com `superseded_rate` e `other_rate` como diagnóstico. Quebras por abordagem, tipo de revisão, `domain` e `difficulty`.

## Resultados (piloto)

_A preencher após a rodada no Kaggle (GPU T4). Nenhum resultado foi medido ainda — esta máquina não tem GPU._

| Modelo | Abordagem | Cenários | JSON Válido | Estado atual | Superseded | Field Score | Latência Média (s) | Pico VRAM (GB) |
| --- | --- | ---: | ---: | ---: | ---: | ---: | ---: | ---: |
| `Qwen/Qwen2.5-1.5B-Instruct` | `long_context` | 20 | — | — | — | — | — | 1.99 |
| `Qwen/Qwen2.5-1.5B-Instruct` | `dense_rag` | 20 | — | — | — | — | — | 1.99 |
| `Qwen/Qwen2.5-1.5B-Instruct` | `state_first_oracle` | 20 | — | — | — | — | — | 1.99 |
| `Qwen/Qwen2.5-1.5B-Instruct` | `mem0_style` | 20 | — | — | — | — | — | 1.99 |
| `Qwen/Qwen2.5-1.5B-Instruct` | `temporal_graph_oracle` | 20 | — | — | — | — | — | 1.99 |
| `google/gemma-2-2b-it` | `long_context` | 20 | — | — | — | — | — | 3.86 |
| `google/gemma-2-2b-it` | `dense_rag` | 20 | — | — | — | — | — | 3.86 |
| `google/gemma-2-2b-it` | `state_first_oracle` | 20 | — | — | — | — | — | 3.86 |
| `google/gemma-2-2b-it` | `mem0_style` | 20 | — | — | — | — | — | 3.86 |
| `google/gemma-2-2b-it` | `temporal_graph_oracle` | 20 | — | — | — | — | — | 3.86 |

Referência externa (StateMemBench, 2026, 234 cenários multi-sessão): os melhores sistemas acertam o estado atual ~20,5% das vezes. **Não é comparável a este piloto** — outro dataset, outros modelos, outra escala, outro grading. A comparação honesta é interna: qual abordagem ganha *neste* dataset, com *estes* modelos, e o quanto o `superseded_rate` cai quando o estado é consolidado (`state_first_oracle`) em relação à lista sem consolidação (`mem0_style`).

### Como ler o resultado (o que o lab foi desenhado para testar)

- Se `state_first_oracle` >> `mem0_style`, a consolidação (retain+reflect, o coração do Hindsight) é o que falta — e vale a pena levar os cenários para o Hindsight real na Ampere.
- Se `state_first_oracle` ≈ `long_context`, o modelo pequeno já resolve com contexto completo e o gargalo não é a memória.
- Se `state_first_oracle` ficar baixo mesmo com o estado consolidado na mão, o problema é o modelo (não consegue copiar o valor certo do contexto), não a memória.
- Se `mem0_style` tiver `superseded_rate` alto, é a evidência de que memória add-only sem consolidação faz o agente responder o fato velho — o modo de falha que o P7 quer medir.

## Nota de viabilidade do Hindsight (honestidade do desenho)

O Hindsight de verdade **não roda dentro de um kernel do Kaggle**. Ele é um servidor — Postgres+pgvector, worker em background e uma chamada de LLM a cada `retain` — e um kernel do Kaggle é um notebook em lote, sem servidor persistente e sem Postgres. Por isso o lab não afirma rodar o Hindsight: a baseline `state_first_oracle` é o equivalente fiel *em espírito* (retain → fatos com timestamp; recall → só o estado consolidado; reflect → deduplicação e marcação do superado), com extração perfeita, e mede o **teto** do desenho state-first.

O Hindsight real entra no passo seguinte, fora do Kaggle: os mesmos cenários rodam contra o servidor Hindsight da Ampere (o stack do Hermes Agent, que é onde o Hindsight vive no dia a dia), e o resultado é comparado com o teto `state_first_oracle` do Kaggle. Se o Hindsight real ficar perto do teto, o sistema está consolidando bem; se ficar perto do `mem0_style`, a consolidação dele é o gargalo. Detalhe: o Hindsight não aceita PR de fora — a contribuição útil lá é relato de bug reproduzível, não PR.

O Mem0 entra como `mem0_style` (lista add-only) e como referência de mercado, não como centro do lab: ele é teste recente em outro PC, não o sistema diário da Ampere. A comparação é entre desenhos de memória — state-first (Hindsight), add-only (Mem0), grafo temporal (Graphiti), persistência (LangGraph/LangMem) e RAG/contexto — com o Hindsight como sistema de referência.

## Estimativa de GPU

- **Piloto (20 cenários):** 200 gerações (20 × 5 abordagens × 2 modelos), ~1,5–2,5 s cada → ~10 min de geração + 2 cargas de modelo → **~15 min de T4 no total**. Cabe num intervalo do dia.
- **Versão completa (150–200 cenários):** 1.500–2.000 gerações → ~60–85 min de geração + cargas → **~1,5–2 h de T4**. É o tamanho certo para rodar **à noite**, enquanto o Weslley dorme, como ele pediu. Cabe com folga na cota semanal do Kaggle (~30 h/semana; 28,39 h livres na semana de 08–12/12/2026, renovação sábado 12/12 às 00:00 UTC).
- A versão completa ainda troca o `dense_rag` léxico por bge-m3 (mesmo embedding do P2/P4) e pode rodar o segundo modelo em paralelo no Colab T4.

## Próximos passos (aguardando autorização do usuário)

1. Revisar este staging e aprovar o desenho (ou pedir ajustes).
2. Sincronizar `p7-memory-dataset/` e `p7-memory-notebook/` para `~/kaggle-lab/` na Ampere e para o repo `kaggle-ptbr-lab` no GitHub (excluir `build_notebook.py` do sync — é material de trabalho local).
3. Criar o dataset no Kaggle (`ptbr-agent-memory-20`) e subir o kernel (`ptbr-agent-memory-baseline`, GPU T4).
4. Rodar o piloto (rápido, ~15 min), baixar `summary.json`/`results.csv` e preencher as tabelas acima.
5. Se o piloto mostrar que o desenho funciona: ampliar para 150–200 cenários com o mesmo builder, publicar o dataset completo e rodar a versão completa à noite; em paralelo, rodar os mesmos cenários contra o Hindsight real na Ampere.

## Como citar

```bibtex
@dataset{dorta2026p7memory,
  author       = {Weslley Dorta},
  title        = {PT-BR Agent Memory — Multi-Session Fact Revision (20 Pilot Cases)},
  year         = {2026},
  publisher    = {Kaggle},
  url          = {https://www.kaggle.com/datasets/wdservercentral/ptbr-agent-memory-20}
}
```

## Licença

Dataset: CC0-1.0. Código do notebook: MIT (mesma licença do repositório).
