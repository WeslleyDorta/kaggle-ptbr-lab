# P26 — Notebook: redação LGPD local antes da fronteira

Kernel privado no Kaggle: `wdservercentral/ptbr-lgpd-redaction-baseline`
(GPU, dataset `wdservercentral/ptbr-lgpd-redaction-120`).
4 métodos — regex+rótulo, Qwen3.5-2B, Gemma 4 E2B, híbrido regex→Qwen —
sobre 120 documentos sintéticos, 360 gerações greedy na T4.

## Resultados (2026-12-15, 120 documentos)

| Método | Vazamento entidade | Vazamento documento | Nome vazado | Utilidade | Latência média |
|---|---|---|---|---|---|
| Regex + rótulo | 0,2308 | 1,0000 | 1,0000 | 1,0000 | ~0 s |
| Qwen3.5-2B | 0,2705 | 0,5333 | 0,4056 | 0,9771 | 10,0 s |
| Híbrido regex→Qwen | 0,1846 | 0,8333 | 0,8000 | 1,0000 | 8,7 s |
| Gemma 4 E2B | 0,0359 | 0,2333 | 0,1556 | 1,0000 | 12,9 s |

Regex zera os estruturados (CPF/CNPJ/endereço/PIX/processo) e vaza todo nome; o híbrido piora o nome em relação ao Qwen sozinho. Quasi-identificador restante 0,83-1,00 e proxy de reidentificação 0,91-1,00 em todos: redigir não anonimiza.

## Use na sua IA

Redija dado sensível localmente antes de qualquer chamada externa e meça vazamento residual e sobre-redação juntos. Use o desenho como molde de avaliação.
