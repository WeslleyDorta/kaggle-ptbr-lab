# P18 — Busca híbrida em documentação de API/código em PT-BR

RAG sobre documentação é o caso de uso que vaga de dev pede, e a primeira
decisão é a busca: BM25, embeddings ou híbrido? O P9 mediu isso em runbooks
de infra e a recuperação saturou (recall@5 de 0,98 a 1,00). Aqui o corpus é
documentação de API e SDK, com documentos irmãos parecidos de propósito, e a
pergunta é: **qual recuperador acha o chunk certo em português, em que tipo
de pergunta cada um ganha, e quanto custa em latência e índice?**

## Desenho

- **Corpus sintético de 60 chunks** de uma API fictícia (LojaAPI) e seu SDK
  (loja-sdk), zero PII, nenhuma empresa real: 6 áreas × 10 (autenticação,
  pedidos, pagamentos, estoque, notificações/webhooks, configuração), tipos
  endpoint REST, função de SDK, configuração e erro. Documentos irmãos
  parecidos de propósito: endpoint vs função SDK do mesmo assunto
  (`POST /v2/pedidos` vs `sdk.criarPedido`), erros vizinhos, v1 vs v2.
- **100 perguntas em PT-BR**: `direct` 30 (usa o vocabulário do documento),
  `paraphrase` 30 (sinônimos, sem o nome do recurso), `identifier_exact` 25
  (nome exato de endpoint, função ou código de erro) e `ambiguous` 15 (irmão
  plausível, com detalhe distintivo na pergunta). Gold único por pergunta.
- Gerador determinístico (`build_and_validate.py`) valida balanceamento,
  gold existente, identificador literal nas perguntas `identifier_exact`,
  ausência do identificador nas `paraphrase` e ausência de padrões de PII.

## Métodos

| Método | Como busca |
|---|---|
| `bm25` | Okapi BM25 próprio, tokenização que preserva identificador de código e indexa as partes |
| `dense_bge_m3` | Embeddings bge-m3, cosseno |
| `hybrid_rrf` | Fusão RRF (k=60) dos rankings BM25 e denso |
| `hybrid_rerank` | Pool híbrido top-20 reordenado por cross-encoder bge-reranker-base |

Ranking top-20 por método (o reranker reordena o pool inteiro, para MRR
comparável). Só recuperação, sem geração: o P9 já mostrou o gerador pequeno
como gargalo separado. Tesla T4, float16 nos modelos de embedding/reranker.
Estimativa de 10–20 min de GPU (baixar bge-m3 + reranker domina o tempo).

## Métricas

- **Recall@1, recall@5, MRR e nDCG@5**, no geral e por subtipo.
- **Ambiguous**: fração em que o documento irmão ficou acima do gold.
- **Latência por pergunta** (denso amortizado em lote, registrado no
  notebook) e **tamanho do índice** (BM25 serializado, vetores float32,
  híbrido = soma).

## Resultados

Resultados da execução privada no Kaggle (Tesla T4), baixados em
2026-12-13, nas 100 perguntas.

| Método | Recall@1 | Recall@5 | MRR | nDCG@5 | Latência (s/pergunta) | Índice (KB) |
|---|---:|---:|---:|---:|---:|---:|
| bm25 | 0,5700 | 0,8700 | 0,7105 | 0,7454 | 0,00048 | 36,7 |
| dense_bge_m3 | 0,7600 | 0,9200 | 0,8238 | 0,8449 | 0,09952 | 240,0 |
| hybrid_rrf | 0,7200 | 0,9200 | 0,8111 | 0,8352 | 0,10004 | 276,7 |
| hybrid_rerank | 0,6900 | 0,9400 | 0,7965 | 0,8310 | 0,13188 | 276,7 |

Recall@1 por subtipo:

| Método | direct | paraphrase | identifier_exact | ambiguous |
|---|---:|---:|---:|---:|
| bm25 | 0,5667 | 0,2667 | 0,9600 | 0,5333 |
| dense_bge_m3 | 0,9667 | 0,6333 | 0,7600 | 0,6000 |
| hybrid_rrf | 0,7667 | 0,5333 | 0,9200 | 0,6667 |
| hybrid_rerank | 0,8667 | 0,5667 | 0,6000 | 0,7333 |

Nas perguntas ambiguous, o documento irmão ficou acima do gold em 0,20
(bm25), 0,2667 (denso), 0,20 (híbrido RRF) e 0,0667 (híbrido+reranker).

Leitura: neste corpus o denso sozinho ganha no geral (recall@1 0,76, MRR
0,82) e o híbrido RRF não supera o denso — ele troca acerto em direct e
paraphrase por acerto em identifier_exact (0,92 contra 0,76 do denso; o
BM25 puro faz 0,96 nesse subtipo). O reranker é o melhor onde o desenho
aperta: recall@5 0,94, ambiguous 0,73 e irmão acima do gold em só 0,07,
mas derruba identifier_exact para 0,60, porque o cross-encoder não
preserva o identificador literal como o BM25 preserva. Custo: BM25
responde em ~0,5 ms por pergunta com índice de 37 KB; denso e híbridos
ficam em ~0,10–0,13 s e 240–277 KB. Resumo prático: denso como base,
BM25 para identificador exato, reranker quando documento irmão parecido
é o risco — nenhum método ganha em tudo.

## Use na sua IA

Em documentação de API, denso ganhou no geral, BM25 continuou forte em identificador exato e fraco em paráfrase. Combine pelo tipo de pergunta que o seu usuário faz.

## Limitações honestas

Corpus e perguntas sintéticos de template, chunks curtos (33–59 palavras) e
limpos. Mede o comportamento relativo dos recuperadores neste desenho, não
a qualidade de busca em documentação real grande, com chunking, overlap e
ruído de Markdown. Gold único: em pergunta ambígua o irmão também pode ser
útil na prática, aqui ele conta como distrator.

## Arquivos

- `p18-hybrid-dataset/` — gerador/validador, corpus e perguntas em CSV/JSONL.
- `p18-hybrid-notebook/` — notebook baseline (privado no Kaggle).
- `build_notebook.py`, `smoke_test.py`, `VALIDATION.md`.
