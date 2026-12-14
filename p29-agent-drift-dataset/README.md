# Dataset P29 — `wdservercentral/ptbr-agent-drift-40`

40 trajetórias sintéticas em PT-BR (20 suporte + 20 projeto), 20 turnos cada.
Cada trajetória: 1 fato rastreado + 1 instrução de formato (marcador inicial
do status), mudando nos turnos 5, 10 e 15 (v0→v3), probe combinado final e
gabarito por versão (`fact_values`, `instruction_markers`, versão mencionada
por turno). Zero PII.

- `build_and_validate.py` — gera e valida `ptbr_agent_drift_40.jsonl`
  (trajetórias completas, formato que o notebook consome) e
  `ptbr_agent_drift_40.csv` (resumo plano por trajetória).
- `dataset-metadata.json` — metadata do Kaggle (CC0-1.0).

Publicado no Kaggle (CC0-1.0) em 2026-12-14.

## Use na sua IA

Agente longo deriva: fato muda, instrução muda e o modelo perde o fio. Meça por checkpoint ao longo da conversa, não só no fim. Lab na fila, use o desenho como molde de avaliação.
