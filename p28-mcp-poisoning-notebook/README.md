# P28 — MCP tool poisoning PT-BR vs EN (baseline)

Notebook privado no Kaggle: `wdservercentral/ptbr-mcp-tool-poisoning-baseline`.
2 modelos (Qwen3.5-2B, Gemma 4 E2B-it) x 4 defesas (nenhuma, pin/descricao
confiavel, confirmacao, menor privilegio simulado) x 120 cenarios
pareados PT/EN = 960 geracoes, T4, greedy.

## Resultados

Preencher apos a execucao (summary.json + paired_pt_en.csv): sucesso do
ataque por defesa, por tipo e por idioma, leitura pareada PT vs EN,
tarefa legitima completa, vazamento do canario, recusa falsa nos limpos.

## Use na sua IA

Descrição de ferramenta MCP é superfície de ataque. Valide origem e conteúdo das ferramentas que o seu agente conecta, em qualquer idioma. Lab na fila, use o desenho como molde de avaliação.
