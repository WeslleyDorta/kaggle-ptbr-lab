# P21 — Custo por acerto: modelo pequeno local vs API de fronteira

Pergunta da série: quando o modelo pequeno basta em PT-BR, e quanto custa
cada acerto? 150 tarefas PT-BR de dev/agente com grading automático:
tool calling + abstenção (50), extração estruturada (40), memória QA (30)
e escolha de correção de código (30), dificuldades easy 36 / medium 70 /
hard 44.

## O que é medido e o que é hipótese

- **Local, medido na T4:** Qwen3.5-2B base (4-bit), base + adapter QLoRA
  do P12, Gemma 4 E2B-it. Acurácia, tokens de entrada/saída, latência,
  VRAM e GPU-segundos.
- **API, hipótese rotulada:** nenhuma API paga foi chamada e não há chave.
  O custo hipotético usa os tokens medidos localmente e preços publicados
  (abaixo). A acurácia de fronteira **não foi medida**: tabela de
  sensibilidade com acurácia assumida de 0,85 / 0,92 / 0,97 e análise de
  break-even.
- **Custo local, proxy com premissas declaradas:** energia de uma T4 a
  70 W, R$ 0,90/kWh, USD/BRL 5,40. Não inclui hardware, manutenção nem
  tempo de engenharia. Kaggle é gratuito; o proxy serve para ordem de
  grandeza.
- **Roteamento simulado:** local primeiro; escala para API (tier mid) o
  subconjunto hard ou com JSON inválido. Dificuldade é oráculo do dataset,
  declarado como proxy de sinal de confiança. Acurácia do escalado é a
  assumida da sensibilidade.

## Preços de API usados (USD por 1M tokens, entrada/saída)

Pesquisados em 2026-12-13, fontes secundárias que citam as páginas oficiais
dos provedores:

| Tier do lab | Preço | Referência |
|---|---:|---|
| frontier | $4,00 / $20,00 | Claude Opus 5.5; Gemini 4 Argon após 01/12/2026 |
| mid | $2,00 / $10,00 | Claude Sonnet 5.5; GPT-6.2-sol |
| cheap | $0,10 / $0,50 | Claude Haiku 5.5 (prompt até 100k) |

Fontes: https://aicost.tools/llm-cost/anthropic/ (verificado 2026-12-11),
https://underclassic.com/claude-api-pricing.html (re-checado 2026-12-13),
https://www.datastudios.org/post/openai-shuts-down-gpt-5-o3-api-december-11-gpt-6-migration-costs
(preços lidos 2026-12-13), https://developer.puter.com/tutorials/gemini-api-pricing/
(atualizado 2026-11-23). Preço muda; o lab registra a data e a premissa.

## Resultados

_Preencher após a execução, com os números medidos. Nenhum número inventado._

| Modelo local | Acurácia | Tokens in/out médios | Latência média | Custo/1000 acertos (proxy) |
|---|---:|---:|---:|---:|
| Qwen3.5-2B base | — | — | — | — |
| Qwen3.5-2B + adapter P12 | — | — | — | — |
| Gemma 4 E2B | — | — | — | — |

## Use na sua IA

Some custo por acerto, não custo por chamada, e roteie tarefa simples para o local. Este lab ainda está fechando, então valide a conta no seu volume antes de decidir.

## Arquivos

- `p21-cost-dataset/` — 150 tarefas CSV/JSONL sintéticas, zero PII.
- `p21-cost-notebook/` — notebook baseline (privado no Kaggle).
- `build_all.py`, `smoke_test.py`, `VALIDATION.md` (staging).
