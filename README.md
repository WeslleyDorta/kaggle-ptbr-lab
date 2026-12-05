# Kaggle PT-BR Lab

[![Kaggle Profile](https://img.shields.io/badge/Kaggle-wdservercentral-20BEFF?logo=kaggle&logoColor=white)](https://www.kaggle.com/wdservercentral)
[![Python](https://img.shields.io/badge/Python-3.10%2B-3776AB?logo=python&logoColor=white)](https://www.python.org/)
[![License: MIT](https://img.shields.io/badge/License-MIT-yellow.svg)](LICENSE)

Benchmarks abertos, notebooks reproduzíveis e datasets sintéticos em **Português do Brasil (PT-BR)** para avaliação de LLMs (extração estruturada em JSON, correferência) e modelos de Embeddings para RAG executados em GPU no Kaggle.

> **English Summary:** Open benchmarks, reproducible Kaggle notebooks, and 100% synthetic Brazilian Portuguese (PT-BR) datasets (zero PII) evaluating small instruction-tuned LLMs for structured JSON extraction, multilingual embeddings for RAG, and coreference resolution.

---

## Por que este laboratório existe? (Substituindo APIs pagas em Memória de Agentes)

Sistemas de memória conversacional para agentes de IA (**Hindsight**, **Mem0**, **Zep**, **RAG local**) dependem de duas operações críticas a cada turno — que normalmente geram custo recorrente e latência quando enviadas para APIs pagas:

1. **Consolidação / Extração Estruturada (P1 + P3):** transformar texto informal em PT-BR em fatos JSON tipados com resolução correta de correferências (ex.: ligar *"ele"*, *"a patroa"*, *"o mesmo fornecedor"* às entidades certas). Os benchmarks aqui mostram que modelos open-weights compactos de **2B (`Gemma 2 2B`, 3.86 GB VRAM)** já alcançam **100%** de fidelidade estrutural em extração e superam modelos de 1.5B em correferência.
2. **Recuperação Semântica (P2):** localizar memórias relevantes com precisão mesmo diante de distratores difíceis em português — comparando modelos de alta precisão como `bge-m3` (`MRR@5 1.00`, `2.3 GB` VRAM) contra opções ultraleves para ambientes restritos, como `multilingual-e5-small` (`MRR@5 0.95`, `0.5 GB` VRAM).

---

## Projetos Publicados no Kaggle

| Projeto | Escopo | Modelos / Artefatos | Status | Link Kaggle |
| --- | --- | --- | --- | --- |
| **P1** | Extração Estruturada JSON em PT-BR (10 casos, Tesla T4) | `Qwen2.5-1.5B-Instruct`, `Gemma 2 2B IT`, `Gemma 3 4B IT` | Concluído | [ptbr-extracao-estruturada-v1](https://www.kaggle.com/code/wdservercentral/ptbr-extracao-estruturada-v1) |
| **P2** | Benchmark de Embeddings PT-BR para RAG | `bge-m3`, `multilingual-e5-small`, `multilingual-e5-base`, `MiniLM-L12-v2` | Concluído | [ptbr-embeddings-rag-benchmark](https://www.kaggle.com/code/wdservercentral/ptbr-embeddings-rag-benchmark) |
| **P3 (Dataset)** | 100 Casos Sintéticos de Correferência e Extração PT-BR | CSV, JSONL + script validador | Publicado (CC0-1.0) | [ptbr-coref-structured-extraction-100](https://www.kaggle.com/datasets/wdservercentral/ptbr-coref-structured-extraction-100) |
| **P3 (Baseline)** | Baseline de Correferência e Extração no Dataset P3 | `Gemma 2 2B IT` | Em execução (`QUEUED`) | `wdservercentral/ptbr-coref-extraction-baseline` |
| **C1** | Baseline clássico Titanic (warmup de pipeline) | `train_baseline.py` | Local | — |

---

## Resultados Principais

### P1 — Extração Estruturada PT-BR (`p1-ptbr-extraction/`)

Avaliação de fidelidade de schema JSON, preenchimento de campos, latência média e pico de VRAM em GPU Tesla T4:

| Modelo | Params | JSON Válido | Field Score | Exact Key Match | Latência Média (s) | Pico VRAM (GB) |
| --- | ---: | ---: | ---: | ---: | ---: | ---: |
| `Qwen/Qwen2.5-1.5B-Instruct` | 1.5B | 100% | 0.94 | 1.00 | 3.06 | 1.99 |
| `google/gemma-2-2b-it` | 2B | 100% | **1.00** | 1.00 | **2.89** | 3.86 |
| `google/gemma-3-4b-it` | 4B | 100% | **1.00** | 1.00 | 4.49 | 5.80 |

<p align="center">
  <img src="p1-ptbr-extraction/outputs/p1_accuracy.png" alt="P1 Accuracy" width="48%" />
  <img src="p1-ptbr-extraction/outputs/p1_tradeoff.png" alt="P1 Tradeoff" width="48%" />
</p>

### P2 — Benchmark de Embeddings PT-BR para RAG (`p2-ptbr-embeddings/`)

Avaliação de recuperação semântica em múltiplos domínios PT-BR (`Recall@1`, `Recall@3`, `MRR@5`), latência por consulta e throughput de indexação:

| Modelo | Dim | Recall@1 | Recall@3 | MRR@5 | Latência Query (ms) | Docs/s | Pico VRAM (GB) |
| --- | ---: | ---: | ---: | ---: | ---: | ---: | ---: |
| `BAAI/bge-m3` | 1024 | **1.000** | **1.000** | **1.000** | 23.43 | 65.5 | 2.315 |
| `intfloat/multilingual-e5-small` | 384 | 0.900 | **1.000** | 0.950 | 10.91 | 644.6 | 0.496 |
| `paraphrase-multilingual-MiniLM-L12-v2` | 384 | 0.867 | **1.000** | 0.928 | **10.31** | **658.0** | **0.495** |
| `intfloat/multilingual-e5-base` | 768 | 0.867 | 0.967 | 0.925 | 11.30 | 264.1 | 1.148 |

<p align="center">
  <img src="p2-ptbr-embeddings/outputs/benchmark_accuracy.png" alt="P2 Accuracy" width="32%" />
  <img src="p2-ptbr-embeddings/outputs/benchmark_tradeoff.png" alt="P2 Tradeoff" width="32%" />
  <img src="p2-ptbr-embeddings/outputs/benchmark_domains.png" alt="P2 Domains" width="32%" />
</p>

---

## Estrutura do Repositório

```text
├── c1-titanic-baseline/        # Warmup de submissão Kaggle
├── p1-ptbr-extraction/         # Benchmark P1 (scripts, notebook e outputs)
├── p2-ptbr-embeddings/         # Benchmark P2 (notebook e outputs)
├── p3-ptbr-coref-dataset/      # Dataset sintético P3 (100 casos + validador)
├── p3-ptbr-coref-notebook/     # Notebook baseline P3 (em execução no Kaggle)
├── LICENSE
└── README.md
```

## Reprodução

1. Instale a CLI oficial do Kaggle (`pip install kaggle`) e configure suas credenciais em `~/.kaggle/kaggle.json`.
2. Para validar o dataset P3 localmente:
   ```bash
   python3 p3-ptbr-coref-dataset/build_and_validate.py
   ```
3. Para enviar qualquer notebook ao Kaggle:
   ```bash
   kaggle kernels push -p p1-ptbr-extraction/
   ```

## Dados e Privacidade

Todos os textos, nomes, valores e cenários presentes nos benchmarks P1, P2 e no dataset P3 são **100% sintéticos**, gerados exclusivamente para avaliação técnica em PT-BR, sem dados pessoais reais (**zero PII**) e sem credenciais.
