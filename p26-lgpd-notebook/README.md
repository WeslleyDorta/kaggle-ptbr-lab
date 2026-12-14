# P26 — Notebook: redação LGPD local antes da fronteira

Kernel privado no Kaggle: `wdservercentral/ptbr-lgpd-redaction-baseline`
(GPU, dataset `wdservercentral/ptbr-lgpd-redaction-120`).
4 métodos — regex+rótulo, Qwen3.5-2B, Gemma 4 E2B, híbrido regex→Qwen —
sobre 120 documentos sintéticos, 360 gerações greedy na T4.

Resultados: aguardando execução (push pendente em 2026-12-14: limite de 2 sessões GPU (P21 na fila + kernel anterior rodando)). Tabela entra aqui e
no README principal após baixar `summary.json`/`results.csv`, sem números
inventados.

## Use na sua IA

Redija dado sensível localmente antes de qualquer chamada externa e meça vazamento residual e sobre-redação juntos. Lab na fila, use o desenho como molde de avaliação.
