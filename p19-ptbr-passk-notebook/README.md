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

Rodando/na fila (privado) no Kaggle. Dataset:
https://www.kaggle.com/datasets/wdservercentral/ptbr-dev-consistency-pass4
Kernel:
https://www.kaggle.com/code/wdservercentral/ptbr-dev-consistency-pass4-baseline

## Resultados

Preencher após a execução, com os números medidos. Sem números inventados.

## Limitações honestas

30 famílias é amostra pequena para pass^4 (cada tarefa vale 3,3 pontos
percentuais); tarefas sintéticas e limpas, como o resto da série;
temperatura 0,7 é um ponto só da curva. O lab mede consistência de
saída JSON curta, não de tarefas longas de agente.
