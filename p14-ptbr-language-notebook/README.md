# P14 — Ablação de idioma: PT-BR vs inglês vs memória traduzida

Pergunta do Weslley (2026-12-12): trabalhar em PT-BR ajuda em algo, ou faz
mais sentido o brasileiro trabalhar em inglês e o agente traduzir as
memórias? Este lab mede com número: quanto custa a camada PT-BR, e traduzir
a memória para inglês perde alguma coisa?

## Desenho pareado

200 cenários, cada um nas duas línguas, emitidos pelo **mesmo gerador de
templates** (tradução de template controlada, não MT), gold canônico
idêntico:

- **100 de memória de agente** (padrão do P7): fato estabelecido em
  02/11, revisado em 01/12, sessão neutra em 09/12, pergunta sobre o valor
  atual. Grading fechado: `current` / `superseded` / `other`. Dificuldade:
  easy 30 (revisão explícita), medium 40 (revisão implícita), hard 30
  (distrator com outro valor ou valor antigo no passado).
- **100 de tool calling** (padrão do P10): catálogo de 6 ferramentas com
  descrições no idioma do contexto. direct 40, distractor_similar 20,
  missing_argument 15 e no_tool 25 (40 de abstenção esperada).

Quatro condições por cenário:

| Condição | Contexto (memória/catálogo) | Pergunta/pedido | Leitura |
|---|---|---|---|
| A `A_pt_pt` | PT-BR | PT-BR | tudo em português |
| B `B_en_en` | inglês | inglês | tudo em inglês |
| C `C_en_pt` | inglês | PT-BR | memória traduzida, interface PT-BR |
| D `D_pt_en` | PT-BR | inglês | inverso da C |

A instrução segue o idioma da pergunta (a interface); o contexto varia.
Deltas pareados por cenário: **B−A** custo da camada PT-BR inteira,
**C−A** ganho de traduzir a memória mantendo a interface, **C−B** custo de
voltar a interface para PT-BR, D−A controle.

## Modelos e protocolo

Qwen3.5-2B e Gemma 4 E2B-it (geração atual, Apache-2.0, só texto, thinking
desligado). Tesla T4, float16, `max_new_tokens=128`, `do_sample=False`.
2 modelos × 200 cenários × 4 condições = 1.600 gerações, estimativa de
60–120 min de T4.

Métricas por condição: acurácia (memória: fato atual; tool: seleção/
abstenção), taxa de fato superado, abstenção e chamada falsa, JSON válido,
latência e **tokens de entrada/saída** — o custo em tokens do PT-BR faz
parte da resposta.

## Resultados

_Preencher após a execução, com os números medidos. Nenhum número inventado._

| Modelo | Tarefa | A PT/PT | B EN/EN | C EN/PT | D PT/EN | Tokens entrada A | Tokens entrada B |
|---|---|---:|---:|---:|---:|---:|---:|
| Qwen3.5 2B | memória | — | — | — | — | — | — |
| Qwen3.5 2B | tool | — | — | — | — | — | — |
| Gemma 4 E2B | memória | — | — | — | — | — | — |
| Gemma 4 E2B | tool | — | — | — | — | — | — |

## Limitações honestas

Tradução de template, não MT nem texto real: mede o efeito do idioma do
contexto e da pergunta com conteúdo controlado, não a qualidade de um
tradutor automático no caminho. Valores muitas vezes neutros de idioma
(nomes de tecnologia/ferramenta), o que tende a **subestimar** a diferença.
Cenários sintéticos e limpos, como o resto da série.

## Arquivos

- `p14-language-dataset/` — gerador/validador, CSV + JSONL, metadados.
- `p14-language-notebook/` — notebook baseline (privado no Kaggle).
- `build_notebook.py`, `smoke_test.py`, `VALIDATION.md`.
