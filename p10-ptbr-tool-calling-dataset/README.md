# Dataset P10 — Tool calling em PT-BR (100 cenários)

100 cenários sintéticos de tool calling para desenvolvimento de software:
pedido em português + catálogo de 5–8 ferramentas com schemas JSON.
Esperado: ferramenta certa com argumentos, ou abstenção (`expected_tool`
vazio) nos 20 casos `no_tool` e 15 `missing_argument`.

Subtipos: `direct` 30, `distractor_similar` 25, `missing_argument` 15,
`multi_step` 10 (só a primeira chamada), `no_tool` 20. Zero PII, nomes
genéricos. Gerador determinístico em `build_and_validate.py` (seed fixa);
rodar de novo reproduz os mesmos arquivos.

Colunas: `id`, `subtype`, `request_ptbr`, `catalog_json`, `expected_tool`,
`expected_args_json`, `missing_fields_json`, `tempting_tool`.
Licença CC0-1.0. P10 do kaggle-ptbr-lab.

## Use na sua IA

Modelo pequeno escolhe ferramenta razoavelmente bem e erra em chamar quando não deve. No seu agente, meça chamada falsa separada da seleção, é ela que vira prejuízo.
