# Notebook P29 — `wdservercentral/ptbr-agent-drift-baseline`

Kernel privado, GPU T4, dataset `wdservercentral/ptbr-agent-drift-40`.
12 células: EDA, protocolo (3 condições de contexto + grading), execução
(Qwen3.5-2B e Gemma 4 E2B-it, greedy, 960 gerações curtas, salvamento
incremental), deriva por checkpoint (5/10/15/20), pass da trajetória e
limitações. Gerado por `../build_notebook.py`; validado por `../smoke_test.py`
(30/30). Kernel privado push pendente em 2026-12-14: limite de 2 sessões GPU (P21 na fila + kernel anterior rodando).

## Use na sua IA

Agente longo deriva: fato muda, instrução muda e o modelo perde o fio. Meça por checkpoint ao longo da conversa, não só no fim. Lab na fila, use o desenho como molde de avaliação.
