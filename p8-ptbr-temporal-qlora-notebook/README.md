# P8 — QLoRA para resolver datas em PT-BR

Continuação do P3–P6. O P6 mostrou que dar a data de referência **não** ajudou os modelos pequenos (delta pareado Qwen −0,0442; Gemma −0,0316): eles copiam a expressão ("março", "dia 10") em vez de resolver para a data ISO. A hipótese do P8 é que SFT com exemplos sintéticos resolvidos ensina a resolução.

## Desenho

- **Base:** `Qwen/Qwen2.5-1.5B-Instruct` (o modelo que mais sofreu no P6).
- **Método:** QLoRA 4-bit NF4 (double quant), r=8, alpha=16, dropout 0,05, módulos q/k/v/o/gate/up/down, lr 2e-4 cosine, batch efetivo 16, **3 épocas**, sequências ≤384 tokens, otimizador paged_adamw_8bit, Tesla T4 16 GB.
- **Treino:** 3.000 exemplos sintéticos PT-BR com data de referência no prompt e alvo JSON `{"event", "date" (ISO), "ambiguous"}` — mesmo schema do P5/P6. Subtipos: os 6 do P6 (`bare_weekday`, `vague_soon`, `vague_end`, `relative_no_anchor`, `month_no_year`, `incomplete`) + controles `unambiguous`. Datas de referência variadas (2025–2027), 5 domínios, zero PII, gerador determinístico (seed 20261211).
- **Convenções de resolução:** dia da semana = próxima ocorrência; "dia N" = próxima ocorrência; mês sem ano = próximo mês com esse nome (`AAAA-MM`); fim do mês = último dia; começo do mês (que vem) = dia 1 do próximo; fim da semana = sexta-feira; relativos ancorados na referência; `vague_soon` ("em breve") não resolve e mantém `ambiguous: true`.
- **Avaliação:** base vs ajustado, greedy, mesmo prompt do P5/P6, em 200 casos held-out sintéticos (disjuntos do treino) + 100 casos `with_ref` do P6 como teste externo. Métricas: `field_score` e JSON válido (P6) + acerto exato da data ISO e do flag `ambiguous`, por subtipo.

## Ressalvas

Treino e held-out vêm do mesmo gerador: o held-out mede aprendizado das convenções, não generalização plena. O teste externo do P6 (frases escritas à mão, referência fixa de 9/dez/2026) é a medida de generalização. Convenções como "fim da semana = sexta" são escolhas do lab, documentadas acima.

## Resultados

Rodada no Kaggle em 2026-12-11 (kernel `ptbr-temporal-qlora-baseline` v2, Tesla T4, status `COMPLETE`; treino de 30.0 min, pico de 4.90 GB de VRAM). Resultados completos em [`outputs/summary.json`](outputs/summary.json), [`outputs/results.csv`](outputs/results.csv) e [`outputs/results_base.csv`](outputs/results_base.csv). O adapter LoRA ficou só no output do Kaggle (não versionado no git pelo tamanho).

| Modelo | Split | field_score | date_exact | ambiguous_ok | JSON válido | Latência (s) |
| --- | --- | ---: | ---: | ---: | ---: | ---: |
| Qwen base | heldout | 0.5617 | 0.00 | 0.00 | 1.00 | 2.98 |
| Qwen base | p6_external | 0.4108 | 0.00 | 0.00 | 1.00 | 2.79 |
| Qwen QLoRA | heldout | 0.9900 | 0.97 | 1.00 | 1.00 | 3.41 |
| Qwen QLoRA | p6_external | 0.6900 | 0.46 | 0.98 | 0.99 | 3.10 |

A hipótese se confirma. O Qwen base nunca acerta a data ISO exata (`date_exact` 0.00 nos dois splits, mesmo com a data de referência no prompt — o achado do P6), e o QLoRA leva o held-out a 0.97 de `date_exact` e 0.9900 de `field_score`, com `ambiguous_ok` 1.00. No teste externo do P6 (frases escritas à mão, fora do gerador) o ganho é menor mas real: `field_score` 0.4108 → 0.6900 e `date_exact` 0.00 → 0.46, com `ambiguous_ok` 0.98. Ou seja: SFT sintético ensina a resolução e parte dela generaliza para frases humanas; o resto do gap é distribuição (frases do P6 não seguem as convenções do gerador em todos os casos).

Por subtipo (base + ajustado, splits combinados):

| Subtipo | field_score base | field_score QLoRA | date_exact QLoRA |
| --- | ---: | ---: | ---: |
| `bare_weekday` | 0.5530 | 0.9583 | 1.00 |
| `incomplete` | 0.5285 | 0.9329 | 1.00 |
| `month_no_year` | 0.5567 | 0.8475 | 0.66 |
| `relative_no_anchor` | 0.5108 | 0.8040 | 0.63 |
| `unambiguous` | 0.6222 | 1.0000 | 1.00 |
| `vague_end` | 0.5745 | 0.9220 | 0.85 |
| `vague_soon` | 0.2162 | 0.8108 | 0.54 |

## Use na sua IA

Fine-tuning sintético ensina formato e resolução que prompt não ensina. Gere exemplos do seu domínio, treine QLoRA pequeno e meça fora da distribuição antes de confiar.

## Arquivos

- `p8-qlora-dataset/` — gerador, treino/held-out (CSV+JSONL), teste externo P6, metadados
- `p8-qlora-notebook/` — notebook de treino+avaliação e metadados do kernel
