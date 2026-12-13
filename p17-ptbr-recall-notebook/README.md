# P17 — Recall de memória de agente de código em PT-BR

Quando um agente de código guarda fatos do projeto ao longo de sessões
(stack, convenções, bugs, decisões) e um fato muda, a recuperação traz o
valor vigente ou o antigo? Este lab mede **recuperação pura** (sem geração):
150 cenários sintéticos PT-BR, cada um com uma memória de 13–15 entradas
datadas, um fato-alvo revisado em 120 deles e 30 de controle sem revisão.

**Nota honesta sobre Hindsight:** o Hindsight real é um servidor (Postgres +
pgvector, worker, chamada de LLM a cada retain) rodando na máquina do autor;
ele **não roda dentro deste kernel** e nada aqui afirma rodar Hindsight.
Os métodos são proxies rotulados. Rodar os mesmos cenários contra o
Hindsight real fica como passo futuro fora do Kaggle.

## Desenho

- 5 categorias × 30 (stack, convenção, bug, decisão, infra), dificuldade
  easy/medium/hard 50 cada, zero PII, projetos fictícios.
- Easy: revisão explícita ("saiu de X para Y"), pergunta direta.
  Medium: fato novo sem mencionar o antigo, pergunta parafraseada.
  Hard: pergunta indireta e registro histórico posterior citando o valor
  antigo.
- Distratores da mesma categoria e fatos neutros do projeto completam a
  loja; a consulta nunca contém o valor vigente nem o antigo (conferido no
  smoke test).

## Métodos

| Método | O que é |
|---|---|
| `bm25` | BM25 léxico puro sobre as entradas |
| `dense_bge_m3` | embeddings bge-m3, cosseno (estilo pgvector) |
| `hybrid_rrf` | fusão RRF de BM25 + denso |
| `hybrid_recency` | RRF reponderado pela idade da entrada (meia-vida 60 dias) |
| `state_first_oracle` | teto: consolidação de ouro remove o superado antes de recuperar |

Tesla T4 só para os embeddings; estimativa de poucos minutos de GPU.

## Métricas

- **hit@1, hit@5, MRR** do fato vigente (150 cenários).
- **superseded@1, superseded@5** e **vigente acima do antigo** (120 revisados).
- Quebra por dificuldade nos revisados.

## Resultados

_Preencher após a execução, com os números medidos. Nenhum número inventado._

| Método | hit@1 | hit@5 | MRR | superado@1 | superado@5 | vigente acima |
|---|---:|---:|---:|---:|---:|---:|
| bm25 | — | — | — | — | — | — |
| dense_bge_m3 | — | — | — | — | — | — |
| hybrid_rrf | — | — | — | — | — | — |
| hybrid_recency | — | — | — | — | — | — |
| state_first_oracle | — | — | — | — | — | — |

## Limitações honestas

Cenários sintéticos de template, textos sem acento, loja pequena por
cenário (13–15 entradas), consolidação do teto é de ouro (não mede erro de
consolidação de sistema real) e nenhum método aqui é o Hindsight real.
Mede recuperação, não a resposta final do agente. O ativo da série é o
dataset/protocolo PT-BR; modelo é variável que gira a cada trimestre.

## Arquivos

- `p17-recall-dataset/` — gerador/validador, CSV + JSONL, metadados.
- `p17-recall-notebook/` — notebook baseline (privado no Kaggle).
- `build_notebook.py`, `smoke_test.py`, `VALIDATION.md`.
