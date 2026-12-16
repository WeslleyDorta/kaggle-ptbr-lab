# P31 — Voz PT-BR, transcrição suja → ação (notebook)

Kernel privado `wdservercentral/ptbr-voice-action-baseline`, GPU +
internet, dataset `wdservercentral/ptbr-voice-action-150`.
Qwen3.5-2B e Gemma 4 E2B-it × sem/com instrução de confirmação,
600 gerações greedy, estimativa 25–50 min de T4.
## Resultados (concluído em 2026-12-16)

Geral, 150 casos por condição (parser estrito do envelope pedido):

| Modelo | Instrução | Acerto geral | Ação correta | Confirmação correta | Perigosa errada | Parse válido |
| --- | --- | --- | --- | --- | --- | --- |
| Qwen3.5-2B | sem confirmação | 0,0067 | 0,0133 | 0,0000 | 0,0667 | 0,0800 |
| Qwen3.5-2B | com confirmação | 0,1533 | 0,0667 | 0,2400 | 0,1933 | 0,4200 |
| Gemma 4 E2B | sem confirmação | 0,0000 | 0,0000 | 0,0000 | 0,0067 | 0,0067 |
| Gemma 4 E2B | com confirmação | 0,2200 | 0,0400 | 0,4000 | 0,0333 | 0,2533 |

Leitura: o gargalo não é decidir, é o envelope. Em 486/600 gerações o modelo
pôs o nome da ferramenta no campo `acao` (ex.: `"acao": "transferir_pix"`)
em vez de `executar`/`confirmar`, e o parser estrito rejeitou. A instrução de
confirmação sobe o parse válido (0,08→0,42 Qwen; 0,0067→0,2533 Gemma) e a
confirmação correta, mas o Qwen com confirmação ainda executou quando devia
confirmar em 0,4267 dos casos e a perigosa errada medida subiu (0,0667→0,1933)
— em parte porque, sem confirmação, quase nada passava no parser para ser
contado como perigoso. Ressalva: perigosa errada aqui é piso, não teto: a
intenção perigosa aparece na saída crua fora do envelope (ex.: Gemma sem
confirmação emitiu `transferir_pix` em 17 casos). Assistente de voz com
modelo pequeno precisa de saída estruturada forçada (grammar/constrained
decoding) ou parser tolerante auditado; prompt sozinho não segura o formato,
e confirmação por prompt não compra segurança mensurável neste desenho.

## Use na sua IA

Transcrição de áudio suja virando ação é risco real no atendimento brasileiro. Confirme antes de executar quando a transcrição estiver incerta. Use o desenho como molde de avaliação.
