# Notebook P29 — `wdservercentral/ptbr-agent-drift-baseline`

Kernel privado, GPU T4, dataset `wdservercentral/ptbr-agent-drift-40`.
12 células: EDA, protocolo (3 condições de contexto + grading), execução
(Qwen3.5-2B e Gemma 4 E2B-it, greedy, 960 gerações curtas, salvamento
incremental), deriva por checkpoint (5/10/15/20), pass da trajetória e
limitações. Gerado por `../build_notebook.py`; validado por `../smoke_test.py`
(30/30). Kernel privado concluído em 2026-12-15.

## Resultados (concluído em 2026-12-15)

Pass da trajetória (fato + instrução vigentes no turno 20) e joint por
checkpoint, 40 trajetórias por condição:

| Modelo | Condição | Joint turno 5 | Joint turno 20 | Fato turno 20 | Instrução turno 20 | Pass trajetória |
| --- | --- | --- | --- | --- | --- | --- |
| Qwen3.5-2B | contexto completo | 0,8250 | 0,7750 | 0,8500 | 0,9250 | 0,7750 |
| Qwen3.5-2B | resumo periódico | 0,4250 | 0,1000 | 0,8750 | 0,1000 | 0,1000 |
| Qwen3.5-2B | memória oráculo | 0,6250 | 0,6500 | 0,8500 | 0,7750 | 0,6500 |
| Gemma 4 E2B | contexto completo | 0,9000 | 0,8250 | 0,8250 | 0,9750 | 0,8250 |
| Gemma 4 E2B | resumo periódico | 0,9000 | 0,2500 | 0,9000 | 0,2500 | 0,2500 |
| Gemma 4 E2B | memória oráculo | 0,8000 | 0,8000 | 0,8000 | 1,0000 | 0,8000 |

Leitura: contexto completo ganha dos dois atalhos nos dois modelos. O resumo
periódico preserva o fato (0,8750/0,9000 no turno 20) mas mata a instrução
vigente (0,1000/0,2500): resumir conversa longa joga fora justamente a regra
que mudou. Memória oráculo fica no meio (0,6500/0,8000) e não supera reler
tudo neste tamanho de trajetória.

## Use na sua IA

Agente longo deriva: fato muda, instrução muda e o modelo perde o fio. Meça por checkpoint ao longo da conversa, não só no fim — e cuidado com resumo periódico: ele preserva fato e perde instrução. Use o desenho como molde de avaliação.
