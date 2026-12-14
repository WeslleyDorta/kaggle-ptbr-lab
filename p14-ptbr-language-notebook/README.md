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

Execução de 2026-12-12 (Tesla T4, 1.600 gerações, JSON válido 1,00 em
todas as condições). A célula final de deltas quebrou com subtração de
booleanos no pandas depois de salvar `results.csv`/`summary.json`; os
deltas abaixo foram recalculados dos mesmos dados e o notebook foi
corrigido (`.astype(float)`), sem rerodar a GPU.

| Modelo | Tarefa | A PT/PT | B EN/EN | C EN/PT | D PT/EN | Tokens entrada A | Tokens entrada B |
|---|---|---:|---:|---:|---:|---:|---:|
| Qwen3.5 2B | memória | 0,98 | 0,33 | 0,97 | 0,41 | 206,9 | 185,0 |
| Qwen3.5 2B | tool | 0,75 | 0,67 | 0,71 | 0,70 | 206,9 | 185,0 |
| Gemma 4 E2B | memória | 1,00 | 1,00 | 0,99 | 1,00 | 209,6 | 188,2 |
| Gemma 4 E2B | tool | 0,84 | 0,83 | 0,85 | 0,85 | 209,6 | 188,2 |

Deltas pareados de acurácia (n=100 pares por linha):

| Modelo | Tarefa | B−A | C−A | C−B | D−A |
|---|---|---:|---:|---:|---:|
| Qwen3.5 2B | memória | −0,65 (1W/66L) | −0,01 (2W/3L) | +0,64 (65W/1L) | −0,57 (0W/57L) |
| Qwen3.5 2B | tool | −0,08 (2W/10L) | −0,04 (2W/6L) | +0,04 (7W/3L) | −0,05 (2W/7L) |
| Gemma 4 E2B | memória | 0,00 | −0,01 | −0,01 | 0,00 |
| Gemma 4 E2B | tool | −0,01 | +0,01 | +0,02 | +0,01 |

Leitura: no Qwen3.5-2B, o que derruba a memória não é o idioma do
contexto, é o da **pergunta** — contexto em inglês com pergunta em PT-BR
(C, 0,97) empata com tudo em PT-BR (A, 0,98), enquanto pergunta em
inglês desaba mesmo com contexto em PT-BR (D, 0,41; B, 0,33; erro
dominante `other`, 0,59–0,67, não fato superado). Traduzir a memória
para inglês não perde nada aqui; traduzir a interface, sim. No Gemma 4
E2B o idioma é irrelevante nas duas tarefas (deltas ≤0,02). Em tool
calling o Qwen também prefere PT-BR (A 0,75 contra B 0,67), com
abstenção baixa em todas as condições (0,175–0,375), como no P10/P11.
Custo em tokens: entrada em PT-BR custa ~11% mais tokens que em inglês
nos dois modelos (206,9 vs 185,0 no Qwen; 209,6 vs 188,2 no Gemma) —
a camada PT-BR cobra em tokens, não em acurácia.

## Use na sua IA

Guarde a memória interna no idioma que for conveniente e fale com o usuário em PT-BR. Traduzir a memória não perdeu acerto aqui, o português cobrou em token.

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
