# P16 — Teste externo da calibração de abstenção (P12)

O P12 levou a abstenção correta de 0,10–0,28 para 0,97–1,00, mas treino e
teste eram da mesma família de templates. O P16 testa transferência: 150
cenários de outra família, estilo WhatsApp informal, abreviações, pedidos
enrolados, formulação indireta, code-switching e catálogo novo
(e-commerce/suporte + dev). Balanceado 75 chamada / 75 abstenção.
Overlap com P10 e com o treino do P12 = 0 (conferido no builder).

Modelos: Qwen3.5-2B base vs base + adapter QLoRA do P12, sem retreino.
Mesmo protocolo e métricas do P10/P12, dois estilos de prompt.

## Resultados

Execução de 2026-12-12 (Tesla T4, 600 gerações, JSON válido 1,00 e
ferramenta alucinada 0,00 em todas as condições).

| Modelo | Estilo | Seleção | Args exatos | Abstenção | Chamada falsa | Latência (s) |
|---|---|---:|---:|---:|---:|---:|
| base | schema_system | 0,5200 | 0,4600 | 0,0933 | 0,9067 | 2,15 |
| base | few_shot | 0,6800 | 0,6200 | 0,4133 | 0,5867 | 1,98 |
| adapter P12 | schema_system | 0,9200 | 0,8133 | 0,9200 | 0,0800 | 2,31 |
| adapter P12 | few_shot | 0,9067 | 0,8067 | 0,9333 | 0,0667 | 2,32 |

Leitura: a calibração do P12 transfere. Fora da família de templates do
treino, o adapter mantém abstenção de 0,92–0,93 (contra 0,97–1,00
dentro da distribuição) e seleção de 0,91–0,92, enquanto o base se
abstém em só 0,09–0,41 e chama ferramenta errada em até 0,91 dos casos.
O fine-tuning balanceado não decorou template: aprendeu a se abster.

## Use na sua IA

Avalie o seu adapter fora da distribuição, com estilo de pedido e catálogo diferentes do treino. Acerto dentro do template não prova que o agente aguenta o usuário real.
