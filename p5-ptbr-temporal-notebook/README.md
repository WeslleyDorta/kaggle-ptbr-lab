# P5: Expressões temporais em PT-BR

Benchmark de expressões temporais em português brasileiro. O P5 isola o fenômeno que mais derrubou os modelos no P3: no baseline P3, o subtipo `temporal` ficou em 0.38 (Qwen 2.5 1.5B) e 0.49 (Gemma 2 2B) de `avg_field_score`, bem abaixo de correferência (0.74/0.79) e multi-entidade (0.76/0.75).

## O que tem aqui

| Pasta | Conteúdo |
| --- | --- |
| `p5-temporal-dataset/` | Dataset sintético com 100 casos (CSV + JSONL), `build_and_validate.py`, `dataset-metadata.json` e README |
| `p5-temporal-notebook/` | Notebook baseline `ptbr_temporal_baseline.ipynb` + `kernel-metadata.json` (GPU T4, privado) |

## O dataset

100 casos sintéticos em PT-BR, zero PII, 5 domínios × 20 casos (`agenda`, `financas_ficticias`, `compras`, `suporte_tecnico`, `logistica`) e 3 níveis (`easy` 30, `medium` 40, `hard` 30). Cada caso é temporal, em um de 6 subtipos:

| Subtipo | Casos | Exemplos |
| --- | --- | --- |
| `relative_date` | 20 | ontem, anteontem, há três dias, na próxima semana |
| `duration` | 19 | 3 dias, 12 meses, 40 minutos, 2 horas |
| `recurrence` | 16 | todo dia 5, toda segunda, mensal |
| `absolute_date` | 15 | 12 de março, dia 10, 28/06 |
| `ambiguous` | 15 | "sexta" sem data, "em breve", "no fim do mês" |
| `temporal_coref` | 15 | "três dias depois", "no mesmo dia", "na mesma data" |

Mesmo esquema JSON do P3 (`id`, `domain`, `difficulty`, `phenomenon`, `text_ptbr`, `expected_json`, `notes`) para comparabilidade direta. O `expected_json` registra a expressão temporal como escrita, sem data de referência fixa, para a avaliação ser determinística. Casos ambíguos trazem `"ambiguous": true`.

## O protocolo

Idêntico ao P3, para o resultado ser comparável: mesmos modelos (`Qwen/Qwen2.5-1.5B-Instruct` e `google/gemma-2-2b-it`), mesma GPU Tesla T4, `torch.float16`, `max_new_tokens=160`, `do_sample=False`, mesmo prompt de extração JSON e mesmas métricas (`avg_field_score`, `exact_key_match`, `json_valid_rate`, latência e pico de VRAM). A quebra por `phenomenon` vira a quebra por subtipo temporal; o P5 adiciona uma quebra por `difficulty`.

## Resultados

Rodada no Kaggle em 2026-12-09 (kernel `ptbr-temporal-expressions-baseline`, Tesla T4, status `COMPLETE`). Resultados completos em [`outputs/summary.json`](outputs/summary.json) e [`outputs/results.csv`](outputs/results.csv).

| Modelo | Params | Casos | JSON Válido | Field Score | Exact Key Match | Latência Média (s) | Pico VRAM (GB) |
| --- | ---: | ---: | ---: | ---: | ---: | ---: | ---: |
| `Qwen/Qwen2.5-1.5B-Instruct` | 1.5B | 100 | **100%** | 0.6275 | **1.00** | **1.599** | **1.99** |
| `google/gemma-2-2b-it` | 2B | 100 | **100%** | **0.7005** | **1.00** | 1.901 | 3.86 |

Referência para comparação (P3, subtipo `temporal`): Qwen 0.38, Gemma 0.4867.

### Quebra por subtipo temporal

| Subtipo | Casos | `Qwen2.5-1.5B-Instruct` | `google/gemma-2-2b-it` |
| --- | ---: | ---: | ---: |
| `duration` | 19 | 0.8684 | **0.8772** |
| `absolute_date` | 15 | 0.6722 | **0.7389** |
| `relative_date` | 20 | 0.5083 | **0.7333** |
| `temporal_coref` | 15 | 0.6889 | **0.6978** |
| `ambiguous` | 15 | 0.4444 | **0.5778** |
| `recurrence` | 16 | **0.5625** | 0.5313 |

`duration` é o subtipo mais fácil para os dois modelos (~0.87); `ambiguous` é o mais difícil (0.58 Gemma / 0.44 Qwen). `recurrence` é o único subtipo em que o Qwen vence o Gemma. Os scores são mais altos que o subtipo `temporal` do P3 porque o P5 registra a expressão temporal como escrita, sem exigir resolução para uma data de referência — é uma medida diferente, não uma melhora direta sobre o P3.

<p align="center">
  <img src="outputs/eda_distribution.png" alt="P5 Dataset Distribution" width="32%" />
  <img src="outputs/benchmark_temporal_subtype.png" alt="P5 Benchmark by Temporal Subtype" width="32%" />
  <img src="outputs/benchmark_overall_latency.png" alt="P5 Overall Metrics and Latency Tradeoff" width="32%" />
</p>

## Como citar

```bibtex
@dataset{dorta2026p5temporal,
  author       = {Weslley Dorta},
  title        = {PT-BR Temporal Expressions (100 Cases)},
  year         = {2026},
  publisher    = {Kaggle},
  url          = {https://www.kaggle.com/datasets/wdservercentral/ptbr-temporal-expressions-100}
}
```

## Licença

Dataset: CC0-1.0. Código do notebook: MIT (mesma licença do repositório).

## Use na sua IA

Data ambígua em português é onde modelo pequeno mais erra. Não deixe o agente chutar: peça confirmação ou resolva com regra determinística a partir da data de referência.
