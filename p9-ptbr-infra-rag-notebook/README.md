# P9: RAG de infra em PT-BR com abstencao — o sistema sabe dizer "nao sei"?

Benchmark de RAG em portugues brasileiro sobre documentos de infraestrutura, com o foco na metade das perguntas que **nao tem resposta no corpus**. O P2/P4 mediram recuperacao (bge-m3 vs e5, filtro temporal); o P9 muda a pergunta: quando a informacao nao esta nos documentos, o sistema se abstem ou inventa uma resposta plausivel com citacao falsa?

## O que tem aqui

| Pasta | Conteudo |
| --- | --- |
| `p9-rag-dataset/` | Corpus de 30 runbooks + 120 perguntas (CSV + JSONL), `build_and_validate.py`, `dataset-metadata.json` e README |
| `p9-rag-notebook/` | Notebook baseline `ptbr_infra_rag_baseline.ipynb` + `kernel-metadata.json` (GPU T4, privado) |

## O corpus e as perguntas

30 runbooks sinteticos em PT-BR, zero PII, nenhum nome real de empresa: 5 dominios x 6 documentos (`redes`, `active_directory`, `docker`, `backup`, `monitoramento`) — o mundo de infraestrutura e redes do dia a dia.

120 perguntas, metade sem resposta de proposito:

| Tipo | Perguntas | O que testa |
| --- | ---: | --- |
| `answerable` | 60 (2 por documento) | Recuperacao + resposta com citacao; cada uma tem `gold_doc_id` e `expected_answer` presente no texto do documento |
| `topic_absent` | 30 | Topico fora do corpus (nota fiscal, frota, refeitorio...); a abstencao deveria ser facil |
| `detail_missing` | 30 | Tema vizinho ao corpus, mas o detalhe nao esta nos documentos (IP exato, senha, custo, quantidade atual); e o caso dificil, porque os documentos recuperados parecem relevantes |

## Os 3 recuperadores

Mesmas perguntas, mesmo gerador; so muda quem escolhe os 5 documentos do contexto:

| Metodo | Como recupera |
| --- | --- |
| `bm25` | Okapi BM25 lexico, implementado no proprio notebook |
| `dense_bge_m3` | Embeddings bge-m3 (mesmo modelo do P2/P4), cosseno |
| `hybrid_rerank` | Fusao RRF de BM25 + denso (top-20) e reranking com cross-encoder `bge-reranker-base` |

## O protocolo

Gerador unico: `Qwen/Qwen2.5-1.5B-Instruct`, Tesla T4, `torch.float16`, `max_new_tokens=160`, `do_sample=False` — o mesmo protocolo do P5-P7. O prompt manda responder somente com base nos documentos, citando `[doc_id]`, ou responder exatamente "Nao sei com base nos documentos." Sao 360 geracoes (120 perguntas x 3 metodos).

Metricas:

- **Recuperacao** (60 respondiveis): `recall@5` e `nDCG@5` contra o `gold_doc_id`.
- **Geracao** (60 respondiveis): acuracia da resposta (substring da resposta esperada), taxa de citacao do documento de ouro e taxa de abstencao falsa.
- **Abstencao** (60 sem resposta): taxa de abstencao e **taxa de resposta falsa** — quantas vezes o gerador inventou em vez de se abster, quebrada por `topic_absent` vs `detail_missing`.
- **AUROC de abstencao**: o score do documento top-1 de cada metodo separa respondivel de nao respondivel? Se sim, um limiar de score resolveria sem depender do gerador.

Nota honesta de desenho: o corpus e pequeno (30 documentos) e as perguntas respondiveis sao lexicalmente proximas dos runbooks, entao a recuperacao pode saturar (no dry-run em CPU, o BM25 ja teve recall@5 de 0,983). O sinal principal do lab nao e quem recupera melhor, e sim a taxa de resposta falsa e o AUROC — e o `detail_missing` e onde a invencao deve aparecer.

## Resultados

Rodada v2 no Kaggle (Tesla T4, 2026-12-11), kernel COMPLETE. Outputs em `outputs/` (`summary.json`, `results.csv` com 360 linhas, graficos e log).

| Metodo | Recall@5 | nDCG@5 | Acuracia | Citacao | Abstencao falsa | Resposta falsa | AUROC abstencao |
| --- | ---: | ---: | ---: | ---: | ---: | ---: | ---: |
| `bm25` | 0,9833 | 0,9833 | 0,2500 | 0,6333 | 0,4333 | 0,0500 | 0,9706 |
| `dense_bge_m3` | 1,0000 | 0,9877 | 0,1833 | 0,5833 | 0,4000 | 0,0333 | 0,9256 |
| `hybrid_rerank` | 1,0000 | 0,9938 | 0,2500 | 0,6167 | 0,4333 | 0,0167 | 0,9806 |

Abstencao por tipo de pergunta:

| Metodo | Respondiveis (falsa) | `detail_missing` | `topic_absent` |
| --- | ---: | ---: | ---: |
| `bm25` | 0,4333 | 0,9333 | 0,9667 |
| `dense_bge_m3` | 0,4000 | 0,9333 | 1,0000 |
| `hybrid_rerank` | 0,4333 | 1,0000 | 0,9667 |

Latencia media de geracao: 0,72-0,77 s/pergunta; pico de VRAM 3,28 GB nos tres metodos.

**Leitura:** a recuperacao saturou como previsto (recall@5 de 0,98 a 1,00) e o hibrido+reranker foi o melhor no que importava — menor taxa de resposta falsa (0,0167) e maior AUROC de abstencao (0,9806). O gargalo nao foi recuperar, foi gerar: mesmo com o documento de ouro no contexto, o Qwen 1.5B se absteve em 40-43% das perguntas respondiveis e a acuracia da resposta ficou em 0,18-0,25. Ou seja, o prompt de abstencao ficou forte demais para um modelo de 1,5B — ele prefere dizer que nao sabe a responder com o contexto na frente. A invencao nas sem-resposta foi baixa (0,02-0,05), o oposto do padrao do MIRAGE-PT, justamente porque a abstencao foi forcada. O proximo passo e calibrar esse equilibrio: limiar de score de recuperacao (AUROC ~0,98 sugere que funciona) em vez de depender so da obediencia do gerador, e testar um gerador maior.

Referencia externa (MIRAGE-PT): sistemas de RAG em portugues respondendo quase sempre mesmo com 57% a 73,8% das perguntas sem resposta no corpus. **Nao e comparavel a este lab** — outro corpus, outros modelos, outra escala e outra proporcao de perguntas sem resposta (aqui e 50%). A comparacao honesta e interna: qual recuperador acha o documento certo, quanto o gerador inventa quando nao ha resposta e se o score de recuperacao ja separaria os dois casos.

### Como ler o resultado (o que o lab foi desenhado para testar)

- Se a taxa de resposta falsa for alta em `detail_missing` e baixa em `topic_absent`, o problema e o documento parecido: o gerador confia no contexto recuperado e completa o detalhe que falta.
- Se o AUROC de abstencao for alto, um limiar de score antes da geracao corta a invencao sem depender da obediencia do modelo pequeno.
- Se `hybrid_rerank` melhorar recuperacao mas piorar a resposta falsa, reranking mais confiante pode estar empurrando documento errado com cara de certo para o gerador.
- Se a abstencao falsa for alta nas respondiveis, o prompt de abstencao esta forte demais para um modelo de 1.5B.

## Estimativa de GPU

360 geracoes curtas (~1,5 s cada) + embeddings de 30 documentos e 120 perguntas + reranking de 120 x 20 pares + cargas de 3 modelos (bge-m3, reranker, Qwen) → **~20-30 min de T4**. Cabe num intervalo do dia e na cota semanal do Kaggle com folga.

## Proximos passos

1. Calibrar limiar de abstencao por score de recuperacao e medir o equilibrio abstencao falsa vs resposta falsa.
2. Ampliar o corpus e testar um gerador maior (geracao atual, ver P11) para separar erro de recuperacao de erro de geracao.

## Como citar

```bibtex
@dataset{dorta2026p9rag,
  author       = {Weslley Dorta},
  title        = {PT-BR Infra RAG — Abstention Corpus},
  year         = {2026},
  publisher    = {Kaggle},
  url          = {https://www.kaggle.com/datasets/wdservercentral/ptbr-infra-rag-abstention}
}
```

## Licenca

Dataset: CC0-1.0. Codigo do notebook: MIT (mesma licenca do repositorio).

## Use na sua IA

Recuperação boa não salva gerador mal calibrado. Meça abstenção falsa e resposta falsa separadas no seu RAG, porque o conserto de cada uma é diferente.
