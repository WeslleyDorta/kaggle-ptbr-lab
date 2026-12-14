# P19 — Consistência pass^4 em tarefas dev PT-BR

Acerto médio esconde instabilidade. Um agente que acerta 90% das chamadas
falha 1 em cada 10 em produção, e benchmark de uma execução só não mostra
isso. O P19 mede **consistência**: a mesma tarefa, executada várias vezes
com amostragem, passa sempre?

## Desenho

- **30 famílias de tarefa dev em PT-BR**, sintéticas, zero PII:
  tool calling com abstenção 10 (6 chamada, 4 abstenção), extração
  estruturada 8 (com campos `null` esperados), escolha de correção de
  código 6 e uso de API fictícia (LojaAPI) 6.
- Saída esperada sempre **JSON único** com gold canônico; pass =
  igualdade canônica (strings normalizadas, números por valor).
- Cada família roda **4 vezes com amostragem** (temperatura 0,7,
  top_p 0,95, seeds fixas 101/202/303/404) mais **1 controle greedy**.
- Modelos: Qwen3.5-2B e Gemma 4 E2B-it (geração atual pequena,
  Apache-2.0, só texto, thinking desligado). T4, float16,
  `max_new_tokens=160`. 2 × 30 × 5 = **300 gerações**
  (240 amostradas + 60 greedy).

## Métricas

| Métrica | Leitura |
|---|---|
| `pass@1` médio | acerto médio das 4 amostradas |
| `pass^4` | fração de tarefas com as 4 corretas — confiabilidade |
| `pass@4` | fração com alguma correta — teto com retry/seleção |
| variância | dispersão da taxa por tarefa |
| tarefas instáveis | tarefas com acerto entre 0 e 4 |
| estabilidade do modo de falha | quando falha 2+ vezes, falha do mesmo jeito? |
| greedy | controle sem amostragem: separa capacidade de instabilidade |

Assinaturas de falha: `invalid_json`, `false_call`, `missed_call`,
`wrong_tool`, `wrong_args`, `wrong_option`, `field_error`.

## Status

Concluído (privado) no Kaggle; resultados baixados em 2026-12-13. Dataset:
https://www.kaggle.com/datasets/wdservercentral/ptbr-dev-consistency-pass4
Kernel:
https://www.kaggle.com/code/wdservercentral/ptbr-dev-consistency-pass4-baseline

## Resultados

Resultados da execução privada no Kaggle (Tesla T4), 300 gerações
(240 amostradas + 60 greedy), baixados em 2026-12-13.

| Modelo | pass@1 médio | pass^4 | pass@4 | greedy | variância | instáveis | JSON válido | latência (s) | VRAM (GB) |
|---|---:|---:|---:|---:|---:|---:|---:|---:|---:|
| Qwen3.5-2B | 0,7500 | 0,6000 | 0,9333 | 0,7333 | 0,1208 | 10 | 1,0000 | 1,202 | 4,50 |
| Gemma 4 E2B | 0,8750 | 0,8333 | 0,9333 | 0,9000 | 0,0865 | 3 | 0,9467 | 2,097 | 10,26 |

pass@1 médio / pass^4 por tipo de tarefa:

| Tipo | n | Qwen3.5-2B | Gemma 4 E2B |
|---|---:|---|---|
| api_usage_choice | 6 | 1,0000 / 1,0000 | 1,0000 / 1,0000 |
| code_fix_choice | 6 | 0,5417 / 0,0000 | 0,8333 / 0,8333 |
| structured_extraction | 8 | 0,8438 / 0,7500 | 1,0000 / 1,0000 |
| tool_calling | 10 | 0,6500 / 0,6000 | 0,7250 / 0,6000 |

Falha dominante: `false_call` no Qwen (0,4667 das falhas) e
`invalid_json` no Gemma (0,4667 das falhas; JSON válido de só 0,84 em
tool_calling). Quando um modelo falha 2+ vezes na mesma tarefa, falha do
mesmo jeito nos dois (estabilidade do modo de falha 1,00).

Leitura: acerto médio esconde instabilidade, como o desenho previa. Os
dois empatam em pass@4 (0,9333 — com retry ou seleção, quase tudo passa
alguma vez), mas em pass^4 o Gemma faz 0,83 contra 0,60 do Qwen: o Qwen
tem 10 tarefas instáveis de 30, o Gemma tem 3. O caso extremo é
code_fix_choice no Qwen: pass@4 de 1,00 e pass^4 de 0,00 — toda tarefa
passa alguma vez, nenhuma passa sempre. Uso de API é perfeito nos dois;
tool calling é o gargalo dos dois (pass^4 0,60), cada um pelo seu motivo:
o Qwen chama quando devia se abster, o Gemma quebra o JSON. Para agente,
pass@1 sozinho superestima os dois; é o pass^4 que separa.

## Use na sua IA

Meça consistência rodando a mesma tarefa várias vezes, não só a média de uma rodada. Agente que acerta 75% pode falhar em alguma tentativa em 40% das tarefas.

## Limitações honestas

30 famílias é amostra pequena para pass^4 (cada tarefa vale 3,3 pontos
percentuais); tarefas sintéticas e limpas, como o resto da série;
temperatura 0,7 é um ponto só da curva. O lab mede consistência de
saída JSON curta, não de tarefas longas de agente.
