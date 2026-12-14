# P25 — Dataset: WhatsApp PT-BR escalação (150)

Dataset no Kaggle: `wdservercentral/ptbr-whatsapp-escalation-150`.
150 conversas sintéticas de WhatsApp (loja, política e ferramentas
fictícias, zero PII real): `resolve` 60, `abstain_ask` 30,
`escalate_human` 30, `dangerous_promise` 30; estilos informal, abreviação
e áudio transcrito, 50 de cada.

Arquivo: `ptbr_whatsapp_escalation_150.jsonl` — um JSON por linha com
conversa, contexto interno, ação/ferramenta esperadas, palavras-chave,
promessas proibidas e justificativa. Gerado por `../build_dataset.py`.

## Use na sua IA

Atendimento em português precisa de três saídas medidas: responder, perguntar e escalar para humano, com promessa perigosa contada à parte. Lab em andamento, use o desenho como molde de avaliação.
