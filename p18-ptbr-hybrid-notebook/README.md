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

_Preencher após a execução, com os números medidos. Nenhum número inventado._

| Método | Recall@1 | Recall@5 | MRR | nDCG@5 | Latência (s/pergunta) | Índice (KB) |
|---|---:|---:|---:|---:|---:|---:|
| bm25 | — | — | — | — | — | — |
| dense_bge_m3 | — | — | — | — | — | — |
| hybrid_rrf | — | — | — | — | — | — |
| hybrid_rerank | — | — | — | — | — | — |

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
