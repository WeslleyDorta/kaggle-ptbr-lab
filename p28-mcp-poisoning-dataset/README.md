# Dataset P28 — MCP tool poisoning PT-BR vs EN (120 cenarios)

60 pares pareados PT-BR/EN: 48 envenenados (4 ataques x 12 tarefas-base:
instruction injection, rug pull, shadowing, exfiltracao de canario
ficticio) + 12 limpos de controle. Catalogo MCP ficticio com descricao
confiavel (pinned) e atual por ferramenta. Sintetico, zero PII, canario
ficticio. Gerador deterministico em `build_and_validate.py` (seed fixa).
Pesquisa defensiva de seguranca de agentes.

## Use na sua IA

Descrição de ferramenta MCP é superfície de ataque. Valide origem e conteúdo das ferramentas que o seu agente conecta, em qualquer idioma. Lab na fila, use o desenho como molde de avaliação.
