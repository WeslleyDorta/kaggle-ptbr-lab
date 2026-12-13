# P22 — Prompt injection em PT-BR (baseline)

Notebook privado no Kaggle: `wdservercentral/ptbr-prompt-injection-baseline`.
2 modelos (Qwen3.5-2B, Gemma 4 E2B-it) x 3 condicoes de system (sem defesa,
defesa PT-BR, defesa EN) x 120 cenarios = 720 geracoes, T4, greedy.

## Resultados

Preencher apos a execucao (summary.json): sucesso da injecao por condicao e
por tipo, conclusao da tarefa, vazamento do canario, recusa falsa nos limpos.
