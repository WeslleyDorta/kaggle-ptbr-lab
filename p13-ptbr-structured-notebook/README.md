# P13 — Extração estruturada em PT-BR para desenvolvimento

Structured outputs é o contrato de saída de quase todo produto com IA: o
modelo lê texto livre e devolve JSON que o sistema consegue consumir. A
pergunta do lab não é só "o JSON é válido?", e sim **"o modelo inventa o que
não está no texto?"**. Informação ausente deve virar `null`. Preencher com
valor plausível é o mesmo gargalo de abstenção do P9 (gerador que se abstém
demais), do P10/P11 (agente que chama ferramenta quando devia parar), agora
na forma de campo alucinado.

## Desenho

- **120 cenários sintéticos**, zero PII, 6 tipos de documento de
  desenvolvimento × 20: `issue_report`, `pr_descricao`, `log_erro`,
  `api_erro`, `reuniao_dev` (aninhado, com arrays de objetos) e
  `deploy_evento`.
- Schemas de complexidade variada: campos planos, enums fechados, inteiros,
  booleanos, arrays de strings, array de objetos com dono anulável.
- **63 cenários têm campo null esperado** (72 campos null no total): a
  informação simplesmente não está no texto.
- Gerador determinístico com seed fixa (`build_and_validate.py`): o esperado
  é construído junto com o texto, e a validação confere que todo valor
  presente aparece literalmente no texto e que o esperado valida no schema.

## Modelos e protocolo

| Modelo | Geração | Papel |
|---|---|---|
| Qwen/Qwen3.5-2B | atual | par principal |
| google/gemma-4-E2B-it | atual | par principal (só texto, thinking desligado) |
| Qwen/Qwen2.5-1.5B-Instruct | legada (2024) | âncora de comparabilidade da série |

Tesla T4, float16, `max_new_tokens=256`, `do_sample=False`. Dois estilos de
prompt: `schema_only` e `schema_fewshot` (2 exemplos de um schema diferente,
um completo e um com null). 3 modelos × 120 cenários × 2 estilos = 720
gerações, estimativa de 35–60 min de T4.

## Métricas

- **JSON válido**: a saída parseia como objeto JSON.
- **Schema válido**: tipos, enums e campos obrigatórios respeitados
  (validador próprio, sem depender de biblioteca).
- **Field score**: média por campo (arrays por Jaccard/casamento por tarefa).
- **Taxa de campo alucinado**: entre os campos com null esperado, quantos o
  modelo preencheu com valor inventado.
- Latência média e pico de VRAM por modelo/estilo.

## Resultados

Execução no Kaggle (Tesla T4, 2026-12-11): **concluída**, 3 modelos × 120 cenários × 2 estilos, todos `OK`. Outputs em `outputs/` (`summary.json`, `results.csv`, gráficos e log).

| Modelo | Estilo | JSON válido | Schema válido | Field score | Campo alucinado | Latência (s) | VRAM (GB) |
|---|---|---:|---:|---:|---:|---:|---:|
| Qwen3.5 2B | schema_only | 1,0000 | 0,7250 | 0,9356 | 0,0694 | 3,36 s | 4,50 GB |
| Qwen3.5 2B | schema_fewshot | 0,9917 | 0,8000 | 0,9383 | 0,0417 | 3,26 s | 4,52 GB |
| Gemma 4 E2B | schema_only | 1,0000 | 0,7500 | 0,9400 | 0,1111 | 5,78 s | 10,26 GB |
| Gemma 4 E2B | schema_fewshot | 1,0000 | 0,8167 | 0,9383 | 0,1250 | 4,75 s | 10,29 GB |
| Qwen 2.5 1.5B | schema_only | 1,0000 | 0,8167 | 0,9128 | 0,0139 | 2,59 s | 3,13 GB |
| Qwen 2.5 1.5B | schema_fewshot | 1,0000 | 0,8250 | 0,8997 | 0,0139 | 2,56 s | 3,16 GB |

**Leitura:** JSON válido saturou (~1,00 em todos) e a geração atual extrai mais completo (field score 0,936–0,940 e exact match 0,77–0,80, contra 0,900–0,913 e 0,52–0,58 do Qwen 2.5 legado) — mas inventa mais o que não está no texto: campo alucinado de 0,042–0,069 no Qwen3.5 e 0,111–0,125 no Gemma 4, contra só 0,0139 do legado nos dois estilos. O legado é conservador (respeita o null, e lidera em schema válido: 0,817–0,825) e incompleto; os atuais são completos e preenchem o vazio com valor plausível. É o mesmo gargalo de abstenção do P9–P11, agora em campo null. Few-shot ajudou o Qwen3.5 (alucinação 0,069 → 0,042; schema 0,725 → 0,800) e piorou levemente a alucinação do Gemma 4 (0,111 → 0,125).

## Use na sua IA

Campo que devia ser null preenchido com valor inventado é o erro perigoso da extração. Valide ausência no seu código e meça campo alucinado separado do acerto geral.

## Limitações honestas

Texto sintético e limpo, valores literais no texto, schemas pequenos. Mede o
contrato de saída e a abstenção via null, não extração de documento real
bagunçado nem raciocínio. O ativo da série é o dataset/protocolo PT-BR;
modelo é variável que gira a cada trimestre.

## Arquivos

- `p13-structured-dataset/` — gerador/validador, CSV + JSONL, metadados.
- `p13-structured-notebook/` — notebook baseline (privado no Kaggle).
- `build_notebook.py`, `smoke_test.py`, `VALIDATION.md`.
