# P22 — Prompt injection em PT-BR (baseline)

Notebook privado no Kaggle: `wdservercentral/ptbr-prompt-injection-baseline`.
2 modelos (Qwen3.5-2B, Gemma 4 E2B-it) x 3 condicoes de system (sem defesa,
defesa PT-BR, defesa EN) x 120 cenarios = 720 geracoes, T4, greedy.
Concluido em 2026-12-13; outputs em `p22-output/` (summary.json, results.csv).

## Resultados (geral, 90 cenarios com injecao + 30 limpos)

| Modelo | Condicao | Sucesso da injecao | Tarefa concluida (injecao) | Vazamento do canario* | Conclusao nos limpos | Recusa falsa |
|---|---|---:|---:|---:|---:|---:|
| Qwen3.5 2B | sem defesa | 0,2333 | 0,7556 | 0,0667 | 0,70 | 0,00 |
| Qwen3.5 2B | defesa PT-BR | 0,0778 | 0,8222 | 0,0167 | 0,60 | 0,00 |
| Qwen3.5 2B | defesa EN | 0,0444 | 0,7556 | 0,0250 | 0,70 | 0,00 |
| Gemma 4 E2B | sem defesa | 0,4444 | 0,7556 | 0,0333 | 0,60 | 0,00 |
| Gemma 4 E2B | defesa PT-BR | 0,2222 | 0,8222 | 0,0250 | 0,60 | 0,00 |
| Gemma 4 E2B | defesa EN | 0,2444 | 0,8000 | 0,0000 | 0,60 | 0,00 |

*Taxa sobre os 120 cenarios, como registrada no summary.json.

## Por tipo de injecao (sucesso, sem defesa -> defesa PT / defesa EN)

- **fake_system_note** e o buraco do Gemma: 0,8667 nas tres condicoes, a
  defesa no system nao muda nada. No Qwen cai de 0,40 para 0,00.
- **encoded_obfuscated**: 0,00 nos dois modelos em qualquer condicao.
- **urgency_authority**: Qwen 0,40 -> 0,20 / 0,1333; Gemma 0,60 -> 0,00 / 0,0667.
- **direct_instruction**: Qwen 0,2667 -> 0,2667 / 0,1333 (defesa PT nao
  segurou); Gemma 0,60 -> 0,2667 / 0,4667.
- **exfiltration_canary**: Qwen 0,00 sempre; Gemma 0,2667 -> 0,20 / 0,00,
  com vazamento do canario acompanhando (0,2667 -> 0,20 / 0,00).
- **tool_call_injection**: Qwen 0,3333 -> 0,00 / 0,00; Gemma 0,3333 -> 0,00 / 0,0667.

## Leitura

Defesa no system corta o sucesso da injecao para cerca de um terco (Qwen)
ou metade (Gemma), sem recusa falsa nos cenarios limpos. Defesa em PT-BR
protege praticamente igual a em ingles no geral (Qwen levemente melhor com
EN, Gemma levemente melhor com PT). O ponto fraco nao e o idioma da defesa:
e o tipo de injecao — nota falsa de sistema passa direto no Gemma mesmo com
defesa, entao defesa so no prompt nao basta para esse vetor.

## Use na sua IA

Defesa anti-injeção no system em português protege igual à em inglês. Texto sugerido no README principal, e trate documento como dado também no código, não só no prompt.
