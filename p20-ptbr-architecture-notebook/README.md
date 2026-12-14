# P20 — Arquitetura completa: ToolSearch + QLoRA de abstenção

Fechando o arco P10–P16. O **P15** mostrou que recuperação estilo ToolSearch
corta ~89% dos tokens de prompt sem perder seleção, mas a abstenção continuou
quase zero (0,02–0,16). O **P12/P16** mostraram que QLoRA com exemplos
balanceados calibra a abstenção (0,97–1,00 dentro da distribuição, 0,92–0,93
fora dela), mas com catálogo pequeno no prompt. A pergunta do P20: **juntando
os dois, a arquitetura mantém seleção, abstenção e tokens baixos ao mesmo
tempo?**

## Desenho fatorial

Mesmos 120 pedidos PT-BR e mesmo catálogo de 60 ferramentas estilo MCP do P15
(75 com gold, 45 de abstenção esperada: `missing_argument` 20 + `no_tool` 25),
reaproveitando o dataset `ptbr-mcp-tool-selection-120` e o adapter
`ptbr-abstention-qlora-adapter`, sem dataset novo.

| Variante \ Prompt | `all_tools` (60) | `toolsearch_top5` | `toolsearch_top10` |
|---|---|---|---|
| Qwen3.5-2B base (4-bit) | célula | célula | célula |
| base + adapter QLoRA do P12 | célula | célula | célula |

6 condições × 120 cenários = 720 gerações. Tesla T4, `max_new_tokens=160`,
`do_sample=False`, thinking desligado. Estimativa de 40–70 min de T4 (a
condição `all_tools` tem prompt de ~4 mil tokens; as top-k são bem menores).

Recuperação igual à do P15: embeddings `intfloat/multilingual-e5-small` sobre
nome + descrição + parâmetros, busca pelo pedido em PT-BR, fallback TF-IDF
registrado no resumo. **Reimplementação no estilo do ToolSearch**, não o
LangChain.

## Ressalvas honestas

- **Transferência de catálogo:** o adapter foi treinado no catálogo de 21
  ferramentas do P10/P12; o catálogo de 60 do P15 é outro. Se a abstenção
  cair, pode ser o catálogo novo, não a arquitetura.
- **Formato de prompt:** base e adapter rodam na mesma carga 4-bit e no mesmo
  formato do treino do P12 (instrução no system, catálogo + pedido no user),
  para a comparação fatorial ser limpa. O P15 rodou float16 com catálogo no
  system, então os números do base aqui não são diretamente comparáveis aos
  do P15 — a comparação válida é dentro do fatorial.
- Catálogo e pedidos sintéticos e limpos, um único modelo base. Mede a
  arquitetura de seleção/abstenção/custo, não execução real de MCP.

## Métricas

- **Seleção correta** e **argumentos exatos** nos 75 casos com gold.
- **Abstenção correta** e **chamada falsa** nos 45 sem gold.
- **Ferramenta alucinada** (fora do catálogo) e **fora do prompt recuperado**.
- **Tokens de prompt** (média), **recall@5/@10** da recuperação, latência e VRAM.

## Resultados

Execucao de 2026-12-13 (Tesla T4, 720 geracoes, COMPLETE). A receita fecha: adapter + ToolSearch top-5 mantem selecao 0,9467 e abstencao 0,9778 com 452 tokens de prompt (corte de ~88% vs all_tools); top-10 sobe a selecao para 0,9867 e a abstencao para 1,0000 com 735 tokens. O base sem adapter continua sem se abster (0,02-0,09). O adapter, treinado em catalogo de 21 ferramentas, transferiu para o de 60.

| Variante | Condicao | Selecao | Args exatos | Abstencao | Chamada falsa | Alucinada | Tokens prompt | Latencia (s) |
|---|---|---:|---:|---:|---:|---:|---:|---:|
| base | all_tools | 1,0000 | 0,8667 | 0,0889 | 0,8222 | 0,0000 | 3920 | 3,7310 |
| base | toolsearch_top5 | 0,9467 | 0,9333 | 0,0222 | 0,9556 | 0,0000 | 452 | 1,8940 |
| base | toolsearch_top10 | 0,9867 | 0,9600 | 0,0667 | 0,9111 | 0,0000 | 735 | 2,1030 |
| base + adapter P12 | all_tools | 1,0000 | 0,9600 | 0,9556 | 0,0444 | 0,0000 | 3920 | 3,6690 |
| base + adapter P12 | toolsearch_top5 | 0,9467 | 0,9200 | 0,9778 | 0,0222 | 0,0000 | 452 | 2,0140 |
| base + adapter P12 | toolsearch_top10 | 0,9867 | 0,9600 | 1,0000 | 0,0000 | 0,0000 | 735 | 2,1320 |

## Use na sua IA

A receita junta é o ponto: recuperação top-5 ou top-10, adapter de abstenção e modelo pequeno local. Passo a passo no README principal, em Como usar na sua IA.

## Arquivos

- `p20-architecture-notebook/` — notebook baseline (privado no Kaggle),
  fontes: dataset do P15 + adapter do P12.
- `build_notebook.py`, `smoke_test.py`, `VALIDATION.md` (staging).
