# P23 — Geração de código PT-BR vs inglês (notebook)

Kernel privado `wdservercentral/ptbr-code-generation-baseline`, GPU +
internet, dataset `wdservercentral/ptbr-code-generation-60`.
Greedy 240 gerações + pass@4 amostrado 320. Concluído em 2026-12-13;
outputs em `p23-output/` (summary.json, results.csv).

## Resultados greedy (60 tarefas pareadas PT-BR/EN, testes ocultos)

| Modelo | PT-BR pass | EN pass | Delta EN-PT | EN vence / PT vence | Tokens prompt PT / EN |
|---|---:|---:|---:|---:|---:|
| Qwen3.5 2B | 0,5333 | 0,6500 | +0,1167 | 10 / 3 | 89,4 / 72,8 |
| Gemma 4 E2B | 0,7167 | 0,7500 | +0,0333 | 4 / 2 | 85,9 / 72,0 |

Por categoria (pass PT / EN): algoritmo Qwen 0,75/0,85 e Gemma 0,95/1,00;
string Qwen 0,75/0,8333 e Gemma 0,8333/0,8333; lista/dict Qwen 0,50/0,50 e
Gemma 0,75/0,8333; data/dinheiro brasileiro e o pior nos dois idiomas —
Qwen 0,125/0,375, Gemma 0,3125/0,3125.

## Pass@4 amostrado (subconjunto de 20 tarefas)

| Modelo | Idioma | pass@1 médio | pass@4 (alguma) | pass^4 (todas) |
|---|---|---:|---:|---:|
| Qwen3.5 2B | PT-BR | 0,3875 | 0,65 | 0,20 |
| Qwen3.5 2B | EN | 0,5250 | 0,75 | 0,25 |
| Gemma 4 E2B | PT-BR | 0,7125 | 0,80 | 0,60 |
| Gemma 4 E2B | EN | 0,7875 | 0,85 | 0,75 |

## Leitura

Instrução em português gera código um pouco pior e custa ~19–23% mais
tokens de prompt. O efeito e maior no Qwen (delta +0,1167) que no Gemma
(+0,0333, dentro do ruído de 60 tarefas). O gargalo real nao e o idioma:
data/dinheiro brasileiro derruba os dois modelos nos dois idiomas.

## Use na sua IA

Instrução de código em inglês passou mais nos testes, e data e dinheiro brasileiro derrubaram os dois modelos. Formato local merece teste e validação próprios no seu agente.
