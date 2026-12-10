# P6: Expressões temporais ambíguas em PT-BR (pareado)

Benchmark pareado de expressões temporais ambíguas em português brasileiro. O P6 isola o fenômeno mais fraco do P5: no P5, o subtipo `ambiguous` ficou em 0.4444 (Qwen 2.5 1.5B) e 0.5778 (Gemma 2 2B) de `avg_field_score`, bem abaixo de durações (~0.87). A pergunta do P6 é direta: **dar uma data de referência ajuda os modelos a resolver expressões temporais ambíguas?**

## O que tem aqui

| Pasta | Conteúdo |
| --- | --- |
| `p6-ambiguous-dataset/` | Dataset sintético com 100 casos × 2 condições (CSV + JSONL, 200 linhas), `build_and_validate.py`, `dataset-metadata.json` e README |
| `p6-ambiguous-notebook/` | Notebook baseline `ptbr_ambiguous_temporal_baseline.ipynb` + `kernel-metadata.json` (GPU T4, privado) |

## O dataset

100 casos sintéticos em PT-BR, zero PII, 5 domínios × 20 casos (`agenda`, `financas_ficticias`, `compras`, `suporte_tecnico`, `logistica`) e 3 níveis (`easy` 30, `medium` 40, `hard` 30). Cada caso é ambíguo, em um de 6 subtipos:

| Subtipo | Casos | Exemplos |
| --- | --- | --- |
| `bare_weekday` | 17 | "sexta", "segunda", "quinta às 09h30" |
| `vague_soon` | 17 | "em breve", "logo", "daqui a pouco", "em instantes" |
| `vague_end` | 17 | "no fim do mês", "no começo do ano", "no fim da semana" |
| `relative_no_anchor` | 17 | "três dias depois", "no dia seguinte", "cinco dias depois" |
| `month_no_year` | 16 | "em março", "em janeiro", "de janeiro a junho" |
| `incomplete` | 16 | "dia 10", "dia 25, às 14h", "segunda às 18h" |

### Condições pareadas

Cada caso existe em duas linhas com o mesmo `id` (mesmo esquema JSON do P3/P5: `id`, `domain`, `difficulty`, `phenomenon`, `text_ptbr`, `expected_json`, `notes`):

| Condição | Texto | `expected_json` |
| --- | --- | --- |
| `no_ref` | A expressão ambígua como escrita (igual ao P5) | A expressão como escrita + `"ambiguous": true` |
| `with_ref` | Mesmo texto precedido de "Hoje é quarta-feira, 9 de dezembro de 2026." | A data resolvida pela referência (AAAA-MM-DD, ou AAAA-MM para mês sem ano) + `"ambiguous": false` |

A única exceção é `vague_soon`: nem a data de referência resolve "em breve" ou "logo", então o esperado `with_ref` é idêntico ao `no_ref`. No total, 83 dos 100 casos resolvem com a referência. As chaves do `expected_json` são as mesmas nas duas condições do mesmo caso — só os valores temporais mudam — para o `field_score` ser comparável entre condições. A data de referência é única (quarta-feira, 9 de dezembro de 2026) para a resolução ser determinística; as convenções de resolução estão no README do dataset.

## O protocolo

Idêntico ao P3/P5, para o resultado ser comparável: mesmos modelos (`Qwen/Qwen2.5-1.5B-Instruct` e `google/gemma-2-2b-it`), mesma GPU Tesla T4, `torch.float16`, `max_new_tokens=160`, `do_sample=False`, mesmo prompt de extração JSON e mesmas métricas (`avg_field_score`, `exact_key_match`, `json_valid_rate`, latência e pico de VRAM). A diferença é o desenho: cada modelo avalia 200 textos (100 casos × 2 condições), gerando 400 linhas de resultado, e a métrica principal é o **delta pareado** (`with_ref` menos `no_ref`) por modelo, geral e por subtipo, com quebras por subtipo, condição, `domain` e `difficulty`.

## Resultados

_A preencher após a rodada no Kaggle (GPU T4). Nenhum resultado foi medido ainda — esta máquina não tem GPU._

| Modelo | Condição | Casos | JSON Válido | Field Score | Exact Key Match | Latência Média (s) | Pico VRAM (GB) |
| --- | --- | ---: | ---: | ---: | ---: | ---: | ---: |
| `Qwen/Qwen2.5-1.5B-Instruct` | `no_ref` | 100 | — | — | — | — | — |
| `Qwen/Qwen2.5-1.5B-Instruct` | `with_ref` | 100 | — | — | — | — | — |
| `google/gemma-2-2b-it` | `no_ref` | 100 | — | — | — | — | — |
| `google/gemma-2-2b-it` | `with_ref` | 100 | — | — | — | — | — |

Referência para comparação (P5, subtipo `ambiguous`): Qwen 0.4444, Gemma 0.5778. A condição `no_ref` do P6 deve ficar perto desses valores.

### Delta pareado (with_ref − no_ref)

_A preencher após a rodada no Kaggle._

| Modelo | Delta geral | `bare_weekday` | `vague_soon` | `vague_end` | `relative_no_anchor` | `month_no_year` | `incomplete` |
| --- | ---: | ---: | ---: | ---: | ---: | ---: | ---: |
| `Qwen/Qwen2.5-1.5B-Instruct` | — | — | — | — | — | — | — |
| `google/gemma-2-2b-it` | — | — | — | — | — | — | — |

## Como citar

```bibtex
@dataset{dorta2026p6ambiguous,
  author       = {Weslley Dorta},
  title        = {PT-BR Ambiguous Temporal Expressions (100 Cases, Paired)},
  year         = {2026},
  publisher    = {Kaggle},
  url          = {https://www.kaggle.com/datasets/wdservercentral/ptbr-ambiguous-temporal-100}
}
```

## Licença

Dataset: CC0-1.0. Código do notebook: MIT (mesma licença do repositório).
