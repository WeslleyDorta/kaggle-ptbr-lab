# Dataset P17 — ptbr-agent-memory-recall-150

150 cenários sintéticos PT-BR de memória de agente de código, zero PII.
Cada cenário: memória datada de projeto fictício (13–15 entradas), fato-alvo
revisado em 120, controle sem revisão em 30, categorias stack/convenção/
bug/decisão/infra (30 cada), dificuldade easy/medium/hard (50 cada).
Gold = entrada do fato vigente; superseded = entrada do valor antigo.

Gerador determinístico: `build_and_validate.py` (seed fixa, valida
balanceamento e coerência gold/superado).

## Use na sua IA

Pondere a busca de memória pela idade do fato e marque o superado. Fórmula de recência no README principal, em Como usar na sua IA.
