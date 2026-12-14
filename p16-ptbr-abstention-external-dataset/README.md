# P16 — Teste externo da calibração de abstenção (P12)

O P12 levou a abstenção correta de 0,10–0,28 para 0,97–1,00, mas treino e
teste eram da mesma família de templates. O P16 testa transferência: 150
cenários de outra família, estilo WhatsApp informal, abreviações, pedidos
enrolados, formulação indireta, code-switching e catálogo novo
(e-commerce/suporte + dev). Balanceado 75 chamada / 75 abstenção.
Overlap com P10 e com o treino do P12 = 0 (conferido no builder).

Modelos: Qwen3.5-2B base vs base + adapter QLoRA do P12, sem retreino.
Mesmo protocolo e métricas do P10/P12, dois estilos de prompt.

Status: rodando (privado). Resultados quando concluir, sem números inventados.

## Use na sua IA

Avalie o seu adapter fora da distribuição, com estilo de pedido e catálogo diferentes do treino. Acerto dentro do template não prova que o agente aguenta o usuário real.
