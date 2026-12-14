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

Execução no Kaggle (Tesla T4, v3 concluída em 2026-12-12): treino QLoRA com os 3.000 exemplos utilizáveis em 5.614 s (~94 min), base Qwen/Qwen3.5-2B (sem fallback), avaliação nos 100 cenários do P10.

| Modelo | Estilo | Seleção | Args exatos | JSON válido | Alucinada | Abstenção | Chamada falsa |
|---|---|---:|---:|---:|---:|---:|---:|
| base | schema_system | 0,6800 | 0,6100 | 0,9600 | 0,0000 | 0,0968 | 0,9032 |
| base | few_shot | 0,7400 | 0,6900 | 0,9700 | 0,0000 | 0,2812 | 0,7188 |
| qlora_abstention | schema_system | 1,0000 | 1,0000 | 1,0000 | 0,0000 | 1,0000 | 0,0000 |
| qlora_abstention | few_shot | 0,9900 | 0,9900 | 1,0000 | 0,0000 | 0,9714 | 0,0286 |

**Leitura:** o QLoRA com treino balanceado resolveu o gargalo neste protocolo — a abstenção correta saiu de 0,10–0,28 no base para 0,97–1,00 no ajustado, e a chamada falsa caiu de 0,72–0,90 para 0,00–0,03, sem derrubar a seleção (0,68–0,74 → 0,99–1,00). O few-shot, que ajudava o base, passou a atrapalhar levemente o ajustado. Ressalva importante: treino e teste são da mesma família de templates (teste disjunto, mesmo estilo de catálogo), então o 1,00 mede calibração dentro da distribuição — falta um teste externo, de outra família, para saber quanto transfere (no P8, o ganho caiu de 0,97 no held-out para 0,46 no externo).

## Use na sua IA

Treine abstenção com conjunto balanceado entre chamar e não chamar, perto de 55/45, no seu catálogo. Receita e uso do adapter estão no README principal, em Como usar na sua IA.

## Limitações

Treino e teste sintéticos da mesma família de templates (teste disjunto, mas mesmo estilo de catálogo); 100 casos de teste; catálogo pequeno. Mede calibração de abstenção, não um agente completo.
