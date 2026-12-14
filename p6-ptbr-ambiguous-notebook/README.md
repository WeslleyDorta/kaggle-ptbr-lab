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

Rodada no Kaggle em 2026-12-10 (kernel `ptbr-ambiguous-temporal-baseline`, Tesla T4, status `COMPLETE`). Resultados completos em [`outputs/summary.json`](outputs/summary.json) e [`outputs/results.csv`](outputs/results.csv) (400 linhas: 2 modelos × 100 casos × 2 condições).

| Modelo | Condição | Casos | JSON Válido | Field Score | Exact Key Match | Latência Média (s) | Pico VRAM (GB) |
| --- | --- | ---: | ---: | ---: | ---: | ---: | ---: |
| `Qwen/Qwen2.5-1.5B-Instruct` | `no_ref` | 100 | **100%** | 0.535 | **1.00** | 1.6772 | **1.99** |
| `Qwen/Qwen2.5-1.5B-Instruct` | `with_ref` | 100 | **100%** | 0.4908 | **1.00** | 2.0024 | **1.99** |
| `google/gemma-2-2b-it` | `no_ref` | 100 | **100%** | 0.5083 | **1.00** | 1.9574 | 3.86 |
| `google/gemma-2-2b-it` | `with_ref` | 100 | **100%** | 0.4767 | **1.00** | 2.5483 | 3.86 |

Referência para comparação (P5, subtipo `ambiguous`): Qwen 0.4444, Gemma 0.5778. A condição `no_ref` do P6 (Qwen 0.535, Gemma 0.5083, 100 casos só ambíguos) não é diretamente comparável ao `ambiguous` do P5 (Qwen 0.4444, Gemma 0.5778, só 15 casos, outro conjunto de casos).

### Delta pareado (with_ref − no_ref)

| Modelo | Delta geral | `bare_weekday` | `vague_soon` | `vague_end` | `relative_no_anchor` | `month_no_year` | `incomplete` |
| --- | ---: | ---: | ---: | ---: | ---: | ---: | ---: |
| `Qwen/Qwen2.5-1.5B-Instruct` | -0.0442 | 0.0049 | -0.1176 | 0.0 | -0.0343 | -0.1406 | 0.0209 |
| `google/gemma-2-2b-it` | -0.0316 | 0.0 | -0.1176 | 0.0 | -0.1323 | -0.1146 | 0.1823 |

A data de referência **não ajudou no geral**: o delta pareado foi negativo nos dois modelos (Qwen −0.0442, Gemma −0.0316). A única melhora relevante foi o Gemma em `incomplete` (+0.1823, de 0.3073 para 0.4896); as maiores quedas foram em `month_no_year` (Qwen −0.1406, Gemma −0.1146) e `vague_soon` (−0.1176 nos dois). O `vague_soon` funciona como controle — o esperado é idêntico nas duas condições, pois nem a referência resolve "em breve" ou "logo" — e mesmo assim o delta foi −0.1176 nos dois modelos, o que mostra que a frase da referência sozinha já perturba a geração. Nota de medição: em `with_ref` o esperado é a data resolvida em ISO (por exemplo, `2027-03`, `2026-12-14`), enquanto os modelos copiam na maioria das vezes a expressão como escrita, e o `field_score` é uma comparação por substring — então o delta negativo significa que os modelos não usaram a referência para resolver, e não que a referência tenha piorado a extração em termos absolutos. Isso aparece nos dados: apesar de `do_sample=False`, só 18 dos 200 pares têm saída idêntica entre as condições; 182 diferem.

<p align="center">
  <img src="outputs/eda_distribution.png" alt="P6 Dataset Distribution" width="32%" />
  <img src="outputs/benchmark_ambiguous_subtype.png" alt="P6 Benchmark by Ambiguous Subtype" width="32%" />
  <img src="outputs/benchmark_overall_latency.png" alt="P6 Overall Metrics and Latency Tradeoff" width="32%" />
</p>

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

## Use na sua IA

Dar a data de referência no prompt não ensinou o modelo a resolver data. No seu agente, resolva data em código ou treine o comportamento, como o P8 fez.
