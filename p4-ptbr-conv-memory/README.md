# P4: Benchmark de memória conversacional em PT-BR

Benchmark 100% sintético para avaliar memória conversacional em português do Brasil com recuperação cross-dialogue (pool único com todos os fatos e distratores). Todo o conteúdo é sintético, sem dados pessoais reais (zero PII), credenciais ou telemetria.

- Dataset público no Kaggle: [wdservercentral/p4-ptbr-conv-memory](https://www.kaggle.com/datasets/wdservercentral/p4-ptbr-conv-memory) (licença MIT)
- Notebook baseline no Kaggle: [wdservercentral/ptbr-conv-memory-baseline](https://www.kaggle.com/code/wdservercentral/ptbr-conv-memory-baseline) (Tesla T4)

## Escala e limites

O conjunto reúne 24 diálogos, 141 turnos, 140 fatos (incluindo fatos expirados e distratores) e 120 queries balanceadas em 5 categorias (24 por categoria): `fact_revision`, `contradiction`, `coreference`, `multi_hop` e `temporal_historical`.

Limites conhecidos do benchmark:
- 4 diálogos-semente curados manualmente mais 20 cenários sintéticos parametrizados por templates; não substitui diálogos naturais longos de usuários reais.
- As queries de `temporal_historical` declaram o contexto passado na própria pergunta (por exemplo, "Antes da atualização..." ou "em DD/MM/AAAA").
- O baseline lexical (`LexicalRecencyBackend`) é extrativo e só combina o segundo fato quando o score dele atinge pelo menos 75% do primeiro, evitando concatenação cega.

## Resultados (Tesla T4, 120 queries / 140 fatos)

| Backend | Recall@1 | Recall@3 | FullCoverage@3 | MRR | Token F1 | Gold Grounding | Temporal OK | Latência média (ms) | Pico VRAM (GB) |
| --- | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: |
| `LexicalRecencyBackend(temporal_filter=True)` | 0.5042 | **0.9583** | **0.9167** | 0.7972 | 0.6117 | **0.7768** | **1.0000** | 0.4125 | - |
| `LexicalRecencyBackend(temporal_filter=False)` | 0.3292 | 0.6750 | 0.5000 | 0.6236 | 0.4605 | 0.6328 | 0.1333 | **0.2242** | - |
| `intfloat/multilingual-e5-small(temporal_filter=True)` | **0.7292** | 0.9250 | 0.8583 | **0.9472** | **0.6726** | 0.7068 | **1.0000** | 11.6646 | 0.5157 |
| `intfloat/multilingual-e5-small(temporal_filter=False)` | 0.5500 | 0.8708 | 0.7750 | 0.8361 | 0.6455 | 0.7465 | 0.2833 | 10.5893 | 0.5158 |

Sem filtro temporal (`temporal_filter=False`), `Temporal OK` cai de `1.00` para `0.1333` no baseline lexical e `0.2833` no `multilingual-e5-small`, porque fatos expirados invadem o topo da busca. Com o filtro ativo, `multilingual-e5-small` sobe para `0.7292` em `Recall@1` e `0.9472` em `MRR` usando `0.52 GB` de VRAM.

![P4 Memory Benchmark](outputs/p4_memory_benchmark.png)

## Estrutura do projeto

- `build_and_validate.py`: gera e valida `data/conv_memory_ptbr.jsonl` e `data/conv_memory_ptbr.csv`, checando unicidade global de IDs e coerência temporal timezone-aware.
- `metrics.py`: funções puras em Python stdlib (`parse_iso_aware`, `is_fact_valid_at`, `recall_at_k`, `full_coverage_at_k`, `mrr`, `token_f1`, `gold_grounding_score`, `retrieval_sanity_check`, `temporal_validity_ok`).
- `baseline_eval.py`: avaliação cross-dialogue do `LexicalRecencyBackend` (com e sem filtro temporal) e adaptador opcional para Hindsight fora do caminho crítico.
- `tests/test_p4_benchmark.py`: suíte `unittest` para limites temporais, fusos horários, casos de borda das métricas, regressão e coerência do dataset.
- `ptbr_conv_memory_baseline.ipynb`: notebook autocontido publicado no Kaggle (`is_private: false`, conectado ao dataset `wdservercentral/p4-ptbr-conv-memory`) comparando `LexicalRecencyBackend` e `intfloat/multilingual-e5-small`.

## Métricas

- `Recall@1` e `Recall@3`: fração das `evidence_fact_ids` recuperadas no topo-k.
- `FullCoverage@3`: retorna `1.0` apenas se todas as `evidence_fact_ids` da query estiverem no topo-3.
- `MRR`: posição recíproca da primeira evidência relevante recuperada. Em queries com 2 evidências-ouro, acertar uma delas no rank 1 gera `MRR = 1.0` com `Recall@1 = 0.5`, refletindo a diferença entre primeiro acerto e cobertura total.
- `Token F1`: F1 sobre tokens normalizados (`normalize_tokens` remove acentos via NFKD, remove stopwords curtas e preserva underscores, como em `leitor_grafana`).
- `Gold Grounding`: mede a fração dos tokens da resposta prevista apoiados pelas evidências-ouro independentes do gabarito (`sanity_check_retrieved` no CSV é apenas checagem de sanidade sobre os trechos recuperados).
- `Temporal OK`: verifica com `datetime` timezone-aware se todos os fatos recuperados satisfazem `valid_from <= reference_time < valid_to`.

## Como rodar localmente

```bash
python3 p4-ptbr-conv-memory/build_and_validate.py
python3 -m unittest discover -s p4-ptbr-conv-memory/tests -v
python3 p4-ptbr-conv-memory/baseline_eval.py
```

Os resultados locais ficam em `p4-ptbr-conv-memory/outputs/local_baseline_summary.json` e `local_baseline_results.csv`.

## Use na sua IA

Filtro temporal na recuperação de memória conversa melhor que similaridade pura. Se o fato tem data, use a data no ranking, não só no texto.
