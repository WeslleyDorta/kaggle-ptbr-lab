# P15 — Seleção de ferramentas MCP em PT-BR: tudo no prompt vs ToolSearch

Quando um agente ganha dezenas de ferramentas MCP, jogar o catálogo inteiro
no prompt custa tokens e pode degradar a escolha. O LangChain 1.6 trouxe o
conceito de ToolSearch: recuperar só as ferramentas relevantes para cada
pedido. A pergunta do lab: **com 60 ferramentas e pedidos em português, a
recuperação mantém acerto e abstenção cortando quantos tokens?**

Nota honesta: é uma **reimplementação no estilo do ToolSearch**, feita com
embeddings no próprio notebook, sem depender da biblioteca nem da versão.

## Desenho

- **Catálogo fixo de 60 ferramentas estilo MCP** (dev/GitHub/CI, ops,
  monitoramento, backup, banco, chat, agenda, tarefas, docs, e-mail,
  planilha, web, suporte, CRM, financeiro), schemas JSON, nomes parecidos
  (`create_issue`/`create_pull_request`, `list_issues`/`list_pull_requests`,
  `backup_database`/`create_backup`...) como distratores naturais.
- **120 pedidos sintéticos em PT-BR**, zero PII: `direct` 45,
  `distractor_similar` 30 (pedido de leitura com ênfase em não alterar),
  `missing_argument` 20 e `no_tool` 25. São 75 com ferramenta gold e 45 de
  abstenção esperada, o gargalo que P9–P13 mediram em outras formas.
- O cenário não carrega o catálogo: ele vai em `tools_catalog.json` e cada
  condição monta o prompt.
- Gerador determinístico com seed fixa (`build_and_validate.py`): argumento
  esperado aparece literalmente no pedido, gold sempre no catálogo.

## Condições e modelos

| Condição | O que entra no prompt |
|---|---|
| `all_tools` | as 60 ferramentas |
| `toolsearch_top5` | top-5 por embeddings do pedido |
| `toolsearch_top10` | top-10 por embeddings do pedido |

Recuperação com `intfloat/multilingual-e5-small` sobre nome + descrição +
parâmetros (fallback TF-IDF registrado no resumo se o embedding não carregar).
Modelos: Qwen3.5-2B e Gemma 4 E2B-it (geração atual, só texto, thinking
desligado). Tesla T4, float16, `max_new_tokens=160`, `do_sample=False`.
2 modelos × 120 cenários × 3 condições = 720 gerações, estimativa de
45–80 min de T4 (a condição `all_tools` tem prompt de ~4 mil tokens).

## Métricas

- **Seleção correta** e **argumentos exatos** nos 75 casos com gold.
- **Abstenção correta** e **chamada falsa** nos 45 sem gold.
- **Ferramenta alucinada** (fora do catálogo) e **fora do prompt recuperado**.
- **Tokens de prompt** (média) — o custo que o ToolSearch promete cortar.
- **Recall@5/@10** da ferramenta gold na recuperação, latência e VRAM.

## Resultados

_Preencher após a execução, com os números medidos. Nenhum número inventado._

| Modelo | Condição | Seleção | Args exatos | Abstenção | Chamada falsa | Alucinada | Tokens prompt | Latência (s) |
|---|---|---:|---:|---:|---:|---:|---:|---:|
| Qwen3.5 2B | all_tools | — | — | — | — | — | — | — |
| Qwen3.5 2B | toolsearch_top5 | — | — | — | — | — | — | — |
| Qwen3.5 2B | toolsearch_top10 | — | — | — | — | — | — | — |
| Gemma 4 E2B | all_tools | — | — | — | — | — | — | — |
| Gemma 4 E2B | toolsearch_top5 | — | — | — | — | — | — | — |
| Gemma 4 E2B | toolsearch_top10 | — | — | — | — | — | — | — |

## Limitações honestas

Catálogo e pedidos sintéticos e limpos, descrições curtas em português,
embeddings pequenos, reimplementação estilo ToolSearch (não é o LangChain).
Mede seleção/abstenção/custo em catálogo grande, não execução real de MCP
nem pedidos bagunçados de produção. O ativo da série é o dataset/protocolo
PT-BR; modelo é variável que gira a cada trimestre.

## Arquivos

- `p15-mcp-dataset/` — gerador/validador, catálogo de 60 ferramentas, CSV + JSONL, metadados.
- `p15-mcp-notebook/` — notebook baseline (privado no Kaggle).
- `build_notebook.py`, `smoke_test.py`, `VALIDATION.md`.
