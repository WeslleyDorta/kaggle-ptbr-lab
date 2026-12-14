# Dataset P15 — Seleção de ferramentas MCP em PT-BR

120 pedidos sintéticos em português sobre um catálogo fixo de 60 ferramentas
estilo MCP (`tools_catalog.json`): direct 45, distractor_similar 30,
missing_argument 20, no_tool 25 (75 com gold, 45 de abstenção esperada).
Zero PII, nomes genéricos, gerador determinístico em `build_and_validate.py`
(seed fixa; argumento esperado literal no pedido).

Arquivos: `ptbr_mcp_tool_selection_120.csv`, `.jsonl`, `tools_catalog.json`,
`dataset-metadata.json`. Licença CC0-1.0.

## Use na sua IA

Recupere as ferramentas relevantes antes do prompt em vez de mandar o catálogo inteiro. Esboço de implementação no README principal, em Como usar na sua IA.
