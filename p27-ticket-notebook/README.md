# ptbr-ticket-routing-baseline

Notebook do P27 (privado no Kaggle): Qwen3.5-2B + adapter QLoRA do P12 (carga e guard do P20) e Gemma 4 E2B nos 180 tickets; calibracao da confianca (ECE/Brier) e curva custo x resolucao x erro perigoso com fronteira simulada e humano sob premissas declaradas. Nenhuma API paga e chamada.

## Resultados (2026-12-15, 180 tickets; fronteira simulada, sem API paga)

| Modelo local | Acerto | Perigoso local | ECE | Confiança média |
|---|---|---|---|---|
| Qwen3.5-2B + adapter P12 | 0,5333 | 0,0111 | 0,2756 | 0,6878 |
| Gemma 4 E2B | 0,7167 | 0,0000 | 0,2289 | 0,9456 |

Roteamento ótimo (perigoso ≤0,01, resolução ≥0,90, cenário base, tier mid):
0% local nos dois — 91,67% fronteira + 8,33% humano a R$ 1,09/resolvido
(adapter) e 78,33% + 21,67% a R$ 2,77/resolvido (Gemma). A confiança
verbalizada mal calibrada não sustenta rotear para o local neste desenho.

## Use na sua IA

Roteie por confiança entre local, fronteira e humano medindo custo por ticket resolvido e erro perigoso. Use o desenho como molde de avaliação.
