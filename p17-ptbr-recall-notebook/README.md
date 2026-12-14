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

Resultados da execução privada no Kaggle (Tesla T4), baixados em
2026-12-13. hit@1/hit@5/MRR nos 150 cenários; superado e vigente acima
nos 120 revisados.

| Método | hit@1 | hit@5 | MRR | superado@1 | superado@5 | vigente acima |
|---|---:|---:|---:|---:|---:|---:|
| bm25 | 0,3600 | 0,9933 | 0,6271 | 0,4833 | 0,9917 | 0,2250 |
| dense_bge_m3 | 0,3867 | 0,9733 | 0,6292 | 0,5833 | 1,0000 | 0,2750 |
| hybrid_rrf | 0,3667 | 0,9933 | 0,6313 | 0,5333 | 1,0000 | 0,2417 |
| hybrid_recency | 0,5400 | 0,8200 | 0,7029 | 0,0000 | 0,0833 | 1,0000 |
| state_first_oracle | 0,6933 | 0,9933 | 0,8364 | 0,0000 | 0,0000 | 1,0000 |

hit@1 / superado@1 nos revisados, por dificuldade:

| Método | easy | medium | hard |
|---|---|---|---|
| bm25 | 0,60 / 0,40 | 0,025 / 0,75 | 0,00 / 0,30 |
| dense_bge_m3 | 0,20 / 0,775 | 0,425 / 0,575 | 0,125 / 0,40 |
| hybrid_rrf | 0,50 / 0,50 | 0,10 / 0,85 | 0,05 / 0,25 |
| hybrid_recency | 1,00 / 0,00 | 1,00 / 0,00 | 0,025 / 0,00 |
| state_first_oracle | 0,90 / 0,00 | 0,85 / 0,00 | 0,125 / 0,00 |

Leitura: similaridade pura não sabe qual fato é o vigente. BM25, denso e
híbrido trazem o fato superado em primeiro lugar em 48–58% dos revisados,
e o vigente fica acima do antigo em só 23–28% — mesmo com hit@5 de
0,97–0,99, ou seja, o fato certo está na loja, só não vem primeiro.
Ponderar por recência zera o superado@1 e sobe o hit@1 para 0,54 (1,00 em
easy e medium), mas cobra no hit@5, que cai para 0,82. O teto state-first
mostra o espaço que sobra: hit@1 0,69 e MRR 0,84. No hard, pergunta
indireta com registro histórico citando o valor antigo derruba todo mundo,
inclusive o teto (hit@1 0,125): ali o problema deixa de ser ranking e
vira entender o que a pergunta pede.

## Use na sua IA

Pondere a busca de memória pela idade do fato e marque o superado. Fórmula de recência no README principal, em Como usar na sua IA.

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
