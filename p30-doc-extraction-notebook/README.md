# P30 — Extração de documento PT-BR (baseline)

Notebook privado no Kaggle: `wdservercentral/ptbr-doc-extraction-baseline`.
2 modelos (Qwen3.5-2B, Gemma 4 E2B-it) × 2 condições (`schema_only`,
`schema_privacy`) × 120 documentos = 480 gerações, T4, greedy.

## Resultados

Preencher após a execução (summary.json): JSON válido, field score,
documento exato, campo inventado e vazamento sensível por condição e por
tipo de documento.

## Use na sua IA

Extração de documento com campo sensível precisa medir campo inventado e vazamento no JSON separados. Lab na fila, use o desenho como molde de avaliação.
