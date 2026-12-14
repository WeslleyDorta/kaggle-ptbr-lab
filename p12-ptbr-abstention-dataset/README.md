# Dataset P12 — treino de calibração de abstenção

3.000 cenários sintéticos PT-BR de tool calling: 1.650 com chamada correta (55%) e 1.350 com abstenção esperada (45%: no_tool 600, missing_argument 450, ambiguous 300). Mesmo catálogo de 21 ferramentas do P10, 4–6 por cenário com distratores de nome parecido. Disjunto dos 100 cenários de teste do P10 — o builder confere overlap de pedidos normalizados e falha se houver qualquer um. Gerador determinístico (seed 20261211), zero PII, CC0.

Arquivos: `ptbr_tool_calling_abstention_3000.csv/.jsonl`, `build_and_validate.py`, `tools.json` (schemas das 21 ferramentas, extraídos do P10).

## Use na sua IA

Treine abstenção com conjunto balanceado entre chamar e não chamar, perto de 55/45, no seu catálogo. Receita e uso do adapter estão no README principal, em Como usar na sua IA.
