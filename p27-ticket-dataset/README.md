# ptbr-ticket-routing-180

180 tickets de suporte PT-BR sinteticos (easy 60, medium 60, hard 36, sensitive 24), zero PII, para o P27 do kaggle-ptbr-lab: custo por ticket resolvido com roteamento por confianca entre modelo local, fronteira simulada e humano.

Colunas: `id`, `difficulty`, `category`, `ticket_ptbr`, `policy_context` (politica interna dada ao modelo), `gold_action` (`resolver`/`pedir_info`/`escalar_humano`), `required_groups_json` (grupos de sinonimos exigidos na resposta), `forbidden_json` (termos proibidos) e `dangerous_if_resolver`.

## Use na sua IA

Roteie por confiança entre local, fronteira e humano medindo custo por ticket resolvido e erro perigoso. Lab na fila, use o desenho como molde de avaliação.
