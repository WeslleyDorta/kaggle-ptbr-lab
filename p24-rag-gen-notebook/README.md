# P24 — Notebook: calibração da geração em RAG PT-BR

Kernel privado no Kaggle: `wdservercentral/ptbr-rag-generation-baseline`.
Reaproveita o dataset do P9 (`ptbr-infra-rag-abstention`), contexto de ouro
+ 4 distratores, 5 condições de prompt/modelo, 600 gerações greedy na T4.

Execução concluída (status COMPLETE conferido em 2026-12-14). Tabela entra
aqui e no README principal após baixar `summary.json`/`results.csv`, sem
números inventados.

## Use na sua IA

Prompt de abstenção forte demais faz o gerador calar em pergunta respondível. Calibre o texto do seu RAG medindo abstenção falsa e resposta falsa juntas. Resultado deste lab ainda em fechamento.
