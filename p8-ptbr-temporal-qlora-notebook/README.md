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

_Piloto rodando (privado) — resultados ainda não medidos._

| Modelo | Split | field_score | date_exact | JSON válido |
| --- | --- | --- | --- | --- |
| Qwen base | heldout / P6 | — | — | — |
| Qwen QLoRA | heldout / P6 | — | — | — |

## Arquivos

- `p8-qlora-dataset/` — gerador, treino/held-out (CSV+JSONL), teste externo P6, metadados
- `p8-qlora-notebook/` — notebook de treino+avaliação e metadados do kernel
