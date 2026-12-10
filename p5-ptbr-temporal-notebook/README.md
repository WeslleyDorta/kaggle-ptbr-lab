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

_A preencher após a rodada no Kaggle (GPU T4). Nenhum resultado foi medido ainda — esta máquina não tem GPU._

| Modelo | Params | Casos | JSON Válido | Field Score | Exact Key Match | Latência Média (s) | Pico VRAM (GB) |
| --- | ---: | ---: | ---: | ---: | ---: | ---: | ---: |
| `Qwen/Qwen2.5-1.5B-Instruct` | 1.5B | 100 | — | — | — | — | — |
| `google/gemma-2-2b-it` | 2B | 100 | — | — | — | — | — |

Referência para comparação (P3, subtipo `temporal`): Qwen 0.38, Gemma 0.4867.

### Quebra por subtipo temporal

_A preencher após a rodada no Kaggle._

| Subtipo | Casos | `Qwen2.5-1.5B-Instruct` | `google/gemma-2-2b-it` |
| --- | ---: | ---: | ---: |
| `relative_date` | 20 | — | — |
| `absolute_date` | 15 | — | — |
| `duration` | 19 | — | — |
| `recurrence` | 16 | — | — |
| `ambiguous` | 15 | — | — |
| `temporal_coref` | 15 | — | — |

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
