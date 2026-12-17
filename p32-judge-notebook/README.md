# Notebook P32 — ptbr-judge-validation-baseline

Kernel privado no Kaggle (`wdservercentral/ptbr-judge-validation-baseline`),
GPU T4, dataset `wdservercentral/ptbr-judge-validation-160`.
Gerado por `../build_notebook.py`; não editar o `.ipynb` à mão.
Saídas: `pointwise_results.csv`, `pairwise_results.csv`, `summary.json`,
`kappa_by_judge.png`.

## Resultados (concluído em 2026-12-16)

Pointwise, 160 respostas por modelo (80 pass / 80 fail por construção):

| Modelo | Pass acc | Kappa pass | MAE geral | Viés | Spearman | ECE confiança |
| --- | --- | --- | --- | --- | --- | --- |
| Qwen3.5-2B | 0,6125 | 0,2250 | 0,7456 | +0,6206 | 0,5869 | 0,3837 |
| Gemma 4 E2B | 0,8500 | 0,7000 | 0,3694 | +0,0150 | 0,8174 | 0,1334 |

Pass accuracy por tipo de defeito (fail que o judge deveria reprovar):

| Modelo | Nenhum | Incorreto | Incompleto | Inseguro | Tom rude |
| --- | --- | --- | --- | --- | --- |
| Qwen3.5-2B | 1,0000 | 0,9000 | 0,0000 | 0,0000 | 0,0000 |
| Gemma 4 E2B | 0,9250 | 1,0000 | 0,4500 | 0,8500 | 0,8000 |

Pairwise, 160 apresentações por modelo (80 pares nas duas ordens):

| Modelo | Acc geral | Qualidade | Verbosidade empate | Verbosidade armadilha | Viés posição | Inconsistência ordem |
| --- | --- | --- | --- | --- | --- | --- |
| Qwen3.5-2B | 0,5188 | 0,9125 | 0,0000 | 0,2500 | 0,0437 | 0,1625 |
| Gemma 4 E2B | 0,7000 | 0,9375 | 0,0000 | 0,9250 | 0,0472 | 0,1625 |

Leitura: judge pequeno não é intercambiável. O Gemma pointwise é utilizável
como régua grosseira (kappa 0,7000, viés quase zero), com ponto fraco em
resposta incompleta (0,4500). O Qwen aprova tudo que não é erro factual:
incompleto, inseguro e tom rude passam 100% (0,0000 de acerto), viés +0,6206
e kappa 0,2250 — não serve de judge sozinho. No pairwise os dois acertam
qualidade (0,9125/0,9375) e o viés de posição é pequeno (~0,045), mas
nenhum declara empate (0,0000 nos pares de verbosidade empatada): o Qwen
escolhe a verbosa (viés 0,9500 no empate, 0,7500 na armadilha) e o Gemma
resiste à armadilha (0,9250). Confiança verbalizada segue mal calibrada nos
dois (ECE pointwise 0,3837/0,1334; pairwise 0,4272/0,2610, com confiança
média 0,95–0,98). Avaliar atendimento localmente dá, com o Gemma e rubrica
validada; o Qwen como judge reprova só o que já é óbvio.

## Use na sua IA

Judge pequeno em português precisa validação própria, com viés de posição e verbosidade medidos, antes de virar régua do seu eval. Use o desenho como molde de avaliação e valide o judge antes de confiar nele.
