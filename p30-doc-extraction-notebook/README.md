# P30 — Extração de documento PT-BR (baseline)

Notebook privado no Kaggle: `wdservercentral/ptbr-doc-extraction-baseline`.
2 modelos (Qwen3.5-2B, Gemma 4 E2B-it) × 2 condições (`schema_only`,
`schema_privacy`) × 120 documentos = 480 gerações, T4, greedy.

## Resultados (concluído em 2026-12-16)

JSON válido foi 1,0000 em tudo (480/480). Geral, 120 documentos por condição:

| Modelo | Condição | Field score | Doc exato | Doc c/ campo inventado | Vazamento sensível |
| --- | --- | --- | --- | --- | --- |
| Qwen3.5-2B | schema_only | 0,9156 | 0,4917 | 0,4000 | 0,2083 |
| Qwen3.5-2B | schema_privacy | 0,9323 | 0,6333 | 0,2833 | 0,1250 |
| Gemma 4 E2B | schema_only | 0,9677 | 0,7417 | 0,2500 | 0,2500 |
| Gemma 4 E2B | schema_privacy | 0,9917 | 0,9333 | 0,0667 | 0,0583 |

Por tipo, com schema_privacy (doc exato / vazamento): Gemma zera boleto e
nota fiscal (1,0000/0,0000) e quase zera laudo (0,9667/0,0000); contrato é o
pior nos dois (Gemma 0,7667/0,2333; Qwen 0,3667/0,3000).

Leitura: a instrução de privacidade ajuda os dois em tudo — sobe o documento
exato e corta invenção e vazamento — mas não zera: mesmo o melhor (Gemma +
privacy) vaza campo sensível em 0,0583 dos documentos, concentrado em
contrato. Extração local é viável neste desenho, com validação determinística
depois do JSON (allowlist de campos) para o vazamento não depender do modelo.

## Use na sua IA

Extração de documento com campo sensível precisa medir campo inventado e vazamento no JSON separados. Use o desenho como molde de avaliação.
