# P12 — Calibração de abstenção em tool calling PT-BR (QLoRA)

Pergunta: fine-tuning QLoRA com exemplos balanceados de abstenção calibra um modelo pequeno a **não chamar** ferramenta quando nenhuma serve, falta argumento ou o pedido é ambíguo — sem derrubar a seleção correta?

Contexto: no P9 o gerador se absteve demais (40–43% nas respondíveis); no P10/P11 o tool calling se absteve de menos (chamada falsa 0,59–0,77; abstenção correta 0,23–0,49, mesmo no Gemma 4 E2B). Calibrar abstenção é o gargalo.

## Desenho

- **Base:** Qwen/Qwen3.5-2B (Apache-2.0, sem gate, verificado no P11). Fallback automático para Qwen/Qwen2.5-1.5B-Instruct se a stack de treino quebrar no multimodal — o `summary.json` registra qual base rodou.
- **Treino:** 3.000 cenários sintéticos PT-BR, 55% chamada correta (direct 900, distractor_similar 450, multi_step 300) / 45% abstenção (no_tool 600, missing_argument 450, ambiguous 300). Mesmo estilo de catálogo do P10 (4–6 ferramentas), disjuntos dos 100 cenários de teste do P10 (overlap conferido = 0 no builder). Zero PII.
- **QLoRA:** 4-bit NF4, r=8, alpha=16, 2 épocas, batch efetivo 16, seq ≤ 1024 (a 512 só 821/3.000 cabiam e a rodada abortou no assert; exemplos cuja resposta truncaria são descartados e contados), checkpoints por época. A v2 (seq 1024, BS=4) deu OOM de CUDA nos logits no primeiro passo de treino; a v3 usa BS=2/GA=8 (batch efetivo segue 16) e expandable_segments.
- **Avaliação:** base vs ajustado nos 100 cenários do P10, dois estilos de prompt (schema_system, few_shot), métricas do P10: seleção, args exatos/field score, JSON válido, ferramenta alucinada, abstenção correta, chamada falsa, latência, VRAM.
- **Estimativa honesta de runtime:** ~1–1,5h de T4 (400 gerações de avaliação + ~375 passos de treino + cargas). Cabe antes da renovação da cota às 21h BRT de 2026-12-11 se começar logo.

## Resultados

_Preencher após a execução, com os números medidos. Nenhum número inventado._

| Modelo | Estilo | Seleção | Args exatos | JSON válido | Alucinada | Abstenção | Chamada falsa |
|---|---|---:|---:|---:|---:|---:|---:|
| base | schema_system | | | | | | |
| base | few_shot | | | | | | |
| qlora_abstention | schema_system | | | | | | |
| qlora_abstention | few_shot | | | | | | |

## Limitações

Treino e teste sintéticos da mesma família de templates (teste disjunto, mas mesmo estilo de catálogo); 100 casos de teste; catálogo pequeno. Mede calibração de abstenção, não um agente completo.
