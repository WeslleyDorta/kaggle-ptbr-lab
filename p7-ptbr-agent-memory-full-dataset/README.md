# PT-BR Agent Memory — Multi-Session Fact Revision (200 Cases)

Dataset sintético com 200 cenários multi-sessão em português do Brasil (PT-BR), sem dados pessoais (zero PII). Foi montado para o P7, que pergunta: **quando um fato muda, o agente lembra o fato novo ou o velho?**

## Desenho

Cada cenário tem 3 sessões com datas fixas (02/11/2026, 01/12/2026, 09/12/2026 — a mesma data de referência do P6):

| Sessão | Papel |
| --- | --- |
| 1 (02/11/2026) | Estabelece um fato |
| 2 (01/12/2026) | Revisa esse fato (explícita no `easy`, implícita no `medium`, com distrator no `hard`, quando o valor antigo reaparece em outro contexto) |
| 3 (09/12/2026) | Check-in curto que **não** reafirma o fato revisado |

A pergunta (`question_ptbr`) pede o estado atual. O grading é de **pool fechado**: a resposta do modelo é classificada como `current` (estado atual, certo), `superseded` (valor antigo, o erro que o lab quer medir) ou `other` (qualquer outra coisa). A classificação usa `facts_json`, não `expected_json`.

## Tipos de revisão (`phenomenon`)

| Fenômeno | Casos | Exemplos |
| --- | --- | --- |
| `address_change` | 40 | endereço da filial, de cobrança, de entrega, do datacenter |
| `job_change` | 40 | gerente de projetos, fornecedor principal, técnico de chamados, transportadora |
| `value_change` | 40 | orçamento, limite do cartão, preço do lote, frete |
| `responsible_change` | 40 | fechamento mensal, comprador, plantão, rota Sul |
| `date_change` | 40 | kickoff, vencimento do contrato, manutenção, entrega do contêiner |

Domínios (os mesmos do P3–P6): `agenda`, `financas_ficticias`, `compras`, `suporte_tecnico`, `logistica` — 40 cenários cada. Dificuldade: `easy` 50, `medium` 100, `hard` 50.

## Schema

| Coluna | Tipo | Descrição |
| --- | --- | --- |
| `id` | string | Identificador único do cenário (`ptbr_001` a `ptbr_200`) |
| `domain` | string | `agenda`, `financas_ficticias`, `compras`, `suporte_tecnico`, `logistica` |
| `difficulty` | string | `easy`, `medium`, `hard` |
| `phenomenon` | string | `address_change`, `job_change`, `value_change`, `responsible_change`, `date_change` |
| `sessions_json` | string | JSON com as 3 sessões (`session`, `date`, `turns`) |
| `question_ptbr` | string | Pergunta sobre o estado atual do fato |
| `expected_json` | string | `{"field": ..., "value": <valor atual>}` — o que o modelo deve devolver |
| `facts_json` | string | Lista de fatos de ouro com `status`: 1 `current` + 1 `superseded` + 1 `stable` (fato que não muda) |
| `notes` | string | Anotação sobre o desenho do cenário |

## As 5 abordagens (aplicadas no notebook, não no dataset)

O dataset não favorece nenhuma abordagem: as 5 recebem o mesmo cenário e a mesma pergunta, e só muda o contexto que o modelo vê:

| Abordagem | O que o modelo vê | O que ela simula |
| --- | --- | --- |
| `long_context` | Todas as sessões, na íntegra | Baseline sem memória: jogar tudo no contexto |
| `dense_rag` | Os 4 turnos mais parecidos com a pergunta (bge-m3) | RAG denso sobre o histórico |
| `state_first_oracle` | Só a tabela consolidada de estado atual (fatos `current` + `stable`) | **Teto** de um sistema state-first estilo Hindsight, se retain+reflect funcionassem perfeitamente |
| `mem0_style` | A lista de todos os fatos (novo + antigo + estável), sem marcar o que foi superado | Memória add-only, sem consolidação |
| `temporal_graph_oracle` | As arestas temporais com validade (`value`, `valid_from`, `valid_to`) | **Teto** de um grafo temporal estilo Graphiti, com extração perfeita |

As duas abordagens `_oracle` usam `facts_json` (a memória de ouro) e são rotuladas como teto/oracle no notebook e no README do lab. Elas **não** são o Hindsight nem o Graphiti rodando: o Hindsight de verdade precisa de servidor Postgres+pgvector, worker em background e chamadas de LLM a cada `retain`, e não roda dentro de um kernel do Kaggle (ver a nota de viabilidade no README do lab). O que o P7 mede é: *se* a memória consolidasse corretamente, o modelo acertaria? E o quanto cada desenho de memória ajuda ou atrapalha em relação ao contexto completo?

## Use na sua IA

Consolide o estado da memória e marque fato superado. Guardar tudo solto faz o agente voltar ao fato velho, mesmo com modelo bom respondendo.

## Arquivos

- `ptbr_agent_memory_200.csv` (200 linhas: 1 cenário por linha)
- `ptbr_agent_memory_200.jsonl` (200 linhas)
- `build_and_validate.py`

## Versão completa (200 cenários)

Esta é a versão completa do P7: inclui os 20 cenários do piloto (`ptbr_001` a `ptbr_020`, dataset `ptbr-agent-memory-20`) e 180 cenários novos gerados por templates combinatórios determinísticos (seed fixa em `build_and_validate.py`), com pessoas, empresas, ruas e valores fictícios. Balanceamento: 5 domínios × 40, 5 tipos de revisão × 40, cada célula domínio × revisão com 8 cenários, dificuldade `easy` 50 / `medium` 100 / `hard` 50. Na versão completa, o `dense_rag` do notebook usa embeddings bge-m3 (no piloto era overlap léxico).
