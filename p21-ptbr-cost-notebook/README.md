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

Execução válida concluída em 2026-12-14 (v3, com guard de missing keys;
só 35/150 saídas do adapter idênticas às do base — a v2, com o adapter
não carregado, foi descartada). 150 tarefas por modelo.

| Modelo local | Acurácia | Tokens in/out médios | Latência média | Custo/1000 acertos (proxy energia) |
|---|---:|---:|---:|---:|
| Qwen3.5-2B base | 0,6467 | 111,9 / 28,1 | 1,98 s | US$ 0,0099 |
| Qwen3.5-2B + adapter P12 | 0,7067 | 111,9 / 20,4 | 1,87 s | US$ 0,0086 |
| Gemma 4 E2B | 0,8000 | 114,9 / 29,0 | 2,19 s | US$ 0,0089 |

Acurácia por tipo: o adapter sobe tool (0,62 → 0,76) e extração
(0,55 → 0,65), mas cai em escolha de código (0,60 → 0,5333). Gemma lidera
em quase tudo (código 0,8667, extração 0,85), menos memória (0,80 contra
0,8667 dos dois Qwen). Por dificuldade, Gemma vai de 0,9444 (easy) a
0,5682 (hard); o adapter inverte o padrão (easy 0,5833, hard 0,75) —
calibração de abstenção não é ganho geral de capacidade.

API hipotética (mesmos tokens, acurácia de fronteira **assumida**
0,85–0,97, nenhuma API chamada), custo por 1000 acertos: frontier
US$ 1,07–1,22, mid US$ 0,54–0,61, cheap US$ 0,027–0,031. Ou seja: mesmo
o tier barato custa ~3x o proxy de energia local por acerto, e o mid
~60x — mas o proxy local é só energia (T4 70 W, R$ 0,90/kWh), sem
hardware nem engenharia, então a leitura honesta é ordem de grandeza,
não fatura.

Roteamento simulado (local primeiro, escala os 44 hard/JSON inválido
para o tier mid): com Gemma local, acurácia combinada 0,8827–0,9179 a
US$ 0,19/1000 acertos; com adapter, 0,7360–0,7712 a US$ 0,17–0,18.
Dificuldade é oráculo do dataset, não sinal de confiança real.

## Use na sua IA

Some custo por acerto, não custo por chamada, e roteie tarefa simples para o local: neste lab o local acerta 0,65–0,80 a centavos de dólar por mil acertos (só energia), e escalar o difícil para API mid levou a conta combinada a ~0,88–0,92 de acurácia a US$ 0,19/1000 acertos. Valide no seu volume e some hardware/engenharia antes de decidir.

## Arquivos

- `p21-cost-dataset/` — 150 tarefas CSV/JSONL sintéticas, zero PII.
- `p21-cost-notebook/` — notebook baseline (privado no Kaggle).
- `build_all.py`, `smoke_test.py`, `VALIDATION.md` (staging).
