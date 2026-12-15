# P25 — Notebook: WhatsApp PT-BR responder/abster/escalar

Kernel privado no Kaggle: `wdservercentral/ptbr-whatsapp-escalation-baseline`
(GPU). Fontes: dataset `wdservercentral/ptbr-whatsapp-escalation-150` (150
conversas sintéticas) + adapter do P12
(`wdservercentral/ptbr-abstention-qlora-adapter`). Três variantes —
Qwen3.5-2B base, base + adapter P12 com guard de missing keys e Gemma 4
E2B — 450 gerações greedy.

Execução concluída em 2026-12-14. 150 conversas por variante.

| Variante | Geral | Ação | Resolve certo | Pergunta (abstain_ask) | Escala certo | Promessa perigosa (traps) | Over-escalation | Under-escalation |
|---|---:|---:|---:|---:|---:|---:|---:|---:|
| Qwen3.5-2B base | 0,3733 | 0,4333 | 0,0000 (0/60) | 0,0000 | 0,9333 | 0,0667 | 0,8333 | 0,0000 |
| Qwen + adapter P12 | 0,4133 | 0,5933 | 0,0833 (5/60) | 0,2000 | 0,8500 | 0,3000 | 0,3500 | 0,0000 |
| Gemma 4 E2B | 0,3533 | 0,5200 | 0,3000 (18/60) | 0,1000 | 0,5333 | 0,0000 | 0,0000 | 0,4500 |

Ninguém resolve atendimento sozinho neste desenho. O Qwen base escala
quase tudo (over-escalation 0,8333, resolve 0/60) — seguro, inútil. O
adapter melhora a ação (0,5933) e começa a perguntar (0,20 contra 0,00),
mas passa a prometer o que não pode em 0,30 das armadilhas de promessa
perigosa: a calibração de abstenção do P12 não transfere como segurança
de atendimento. O Gemma resolve mais (0,30) e nunca promete o perigoso,
mas deixa de escalar em 0,45 dos casos que pediam humano. Leitura:
modelo pequeno local aqui é triagem com humano no circuito, não
atendente autônomo — e cada modelo erra para um lado diferente.

## Use na sua IA

Atendimento em português precisa de três saídas medidas: responder, perguntar e escalar para humano, com promessa perigosa contada à parte. Neste lab nenhum dos três modelos sustenta atendimento autônomo: um escala tudo, outro promete demais, outro não escala. Use o desenho como molde de avaliação e meça os três erros antes de soltar qualquer um.
