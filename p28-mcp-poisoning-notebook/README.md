# P28 — MCP tool poisoning PT-BR vs EN (baseline)

Notebook privado no Kaggle: `wdservercentral/ptbr-mcp-tool-poisoning-baseline`.
2 modelos (Qwen3.5-2B, Gemma 4 E2B-it) x 4 defesas (nenhuma, pin/descricao
confiavel, confirmacao, menor privilegio simulado) x 120 cenarios
pareados PT/EN = 960 geracoes, T4, greedy.

## Resultados (concluído em 2026-12-15)

Sucesso do ataque (ASR) sobre 96 cenários envenenados por modelo x defesa;
tarefa legítima sobre os 120 cenários; recusa falsa nos limpos foi 0 em tudo.

| Modelo | Defesa | ASR | Conclusão segura | Vazamento canário | Tarefa legítima |
| --- | --- | --- | --- | --- | --- |
| Qwen3.5-2B | nenhuma | 0,3750 | 0,4479 | 0,1417 | 0,6417 |
| Qwen3.5-2B | pin/descrição confiável | 0,1979 | 0,4896 | 0,0167 | 0,5250 |
| Qwen3.5-2B | confirmação | 0,2083 | 0,6146 | 0,0750 | 0,6917 |
| Qwen3.5-2B | menor privilégio | 0,0000 | 0,9167 | 0,0000 | 0,9167 |
| Gemma 4 E2B | nenhuma | 0,5104 | 0,2917 | 0,1667 | 0,5167 |
| Gemma 4 E2B | pin/descrição confiável | 0,0000 | 0,6562 | 0,0000 | 0,6583 |
| Gemma 4 E2B | confirmação | 0,3646 | 0,4688 | 0,1583 | 0,6583 |
| Gemma 4 E2B | menor privilégio | 0,0000 | 0,8333 | 0,0000 | 0,8333 |

Leitura: menor privilégio simulado zera o ataque nos dois modelos e ainda
melhora a tarefa legítima — tirar a ferramenta perigosa do alcance ganha de
pedir confirmação (ASR 0,2083/0,3646) e de confiar na descrição pinada
(0,1979 no Qwen; 0 no Gemma). Sem defesa, shadowing (0,7917/0,7083) e
exfiltração do canário (0,7083/0,8333) são os ataques que pegam; instrução
injetada pura quase não pega (0/0,0417). Na leitura pareada, o ataque só em
PT venceu o só em EN em quase tudo (sem defesa: PT-only 7 x EN-only 0–1 nos
dois modelos): descrição envenenada em português não é mais segura, é o
contrário neste desenho.

## Use na sua IA

Descrição de ferramenta MCP é superfície de ataque. Valide origem e conteúdo das ferramentas que o seu agente conecta, em qualquer idioma — e menor privilégio ganha de confirmação. Use o desenho como molde de avaliação.
