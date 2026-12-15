# P24 — Notebook: calibração da geração em RAG PT-BR

Kernel privado no Kaggle: `wdservercentral/ptbr-rag-generation-baseline`.
Reaproveita o dataset do P9 (`ptbr-infra-rag-abstention`), contexto de ouro
+ 4 distratores, 5 condições de prompt/modelo, 600 gerações greedy na T4.

Execução concluída em 2026-12-14. 120 perguntas por condição (60
respondíveis, 60 sem resposta no contexto).

| Condição | Geral | Respondível | Abstenção falsa | Abstenção correta | Resposta falsa | Citação do gold | AUROC |
|---|---:|---:|---:|---:|---:|---:|---:|
| Qwen strong (estilo P9) | 0,9750 | 0,9500 | 0,0333 | 1,0000 | 0,0000 | 0,9667 | 0,9833 |
| Qwen balanced | 0,9833 | 0,9667 | 0,0167 | 1,0000 | 0,0000 | 0,9833 | 0,9917 |
| Qwen answer_first | 0,9917 | 0,9833 | 0,0000 | 1,0000 | 0,0000 | 0,9833 | 1,0000 |
| Qwen fewshot_balanced | 0,9750 | 0,9667 | 0,0000 | 0,9833 | 0,0167 | 1,0000 | 0,9917 |
| Gemma 4 balanced | 0,9833 | 0,9667 | 0,0000 | 1,0000 | 0,0000 | 1,0000 | 1,0000 |

Prompt calibra, e muito: com contexto de ouro, até o prompt strong só
se abstém falsamente em 0,0333 das respondíveis (no P9, sem esse
desenho, eram 40–43%), e o answer_first zera a abstenção falsa sem
abrir resposta falsa — melhor condição do lab (geral 0,9917). Fewshot
foi o único a inventar resposta em pergunta sem resposta (0,0167,
detail_missing 0,0333). QLoRA para isso não se justifica neste desenho:
o teto já está em ~0,99 com prompt.

## Use na sua IA

Prompt de abstenção forte demais faz o gerador calar em pergunta respondível. Calibre o texto do seu RAG medindo abstenção falsa e resposta falsa juntas: aqui, pedir resposta primeiro e abstenção só sem evidência (answer_first) zerou os dois erros no Qwen. Antes de treinar adapter para isso, teste o prompt.
