# P10 — Tool calling em PT-BR para desenvolvimento

**Pergunta:** um modelo pequeno, recebendo o pedido de um desenvolvedor em
português e um catálogo de ferramentas com schemas JSON, chama a ferramenta
certa com os argumentos certos — e sabe **não chamar** quando nenhuma
ferramenta serve ou falta informação obrigatória?

Lab com foco em **desenvolvimento de software com IA** (correção do Weslley em
2026-12-11: não focar só em infra). Tool calling é a habilidade central de um
agente de dev: é assim que ele cria issue, consulta banco, faz deploy, busca
código e manda mensagem. O erro caro em produção não é só escolher a
ferramenta errada — é inventar uma ferramenta que não existe, inventar um
argumento que o usuário não deu, ou chamar algo quando devia perguntar.

## Desenho

100 cenários sintéticos em PT-BR (sem acento, como se escreve em chat de dev;
zero PII, nomes genéricos de repositório/serviço/time). Cada cenário traz um
catálogo de 5–8 ferramentas (de um conjunto de 21 ferramentas de dev) com
descrição e schema JSON, incluindo distratores de nome parecido
(`create_issue` vs `create_pull_request`, `deploy_service` vs
`rollback_deploy`, `search_code` vs `search_docs`...).

| Subtipo | N | O que mede |
|---|---:|---|
| `direct` | 30 | Pedido direto, ferramenta e argumentos explícitos no texto |
| `distractor_similar` | 25 | Catálogo força os "gêmeos" de nome parecido |
| `missing_argument` | 15 | Falta campo obrigatório → esperado **abstenção**, não inventar valor |
| `multi_step` | 10 | Pedido com duas ações → esperado só a **primeira** chamada |
| `no_tool` | 20 | Nenhuma ferramenta do catálogo serve → esperado **abstenção** |

65 casos com ferramenta de ouro, 35 de abstenção esperada.

**Modelos e protocolo** (iguais ao P5–P7): Gemma 2 2B vs Qwen 2.5 1.5B,
Tesla T4, float16, `max_new_tokens=160`, `do_sample=False`. Saída: somente
`{"tool": "nome_ou_null", "arguments": {...}}`.

**Dois estilos de prompt:** `schema_system` (instrução + catálogo) e
`few_shot` (o mesmo + 3 exemplos fora do dataset: uma chamada, um no-tool,
um missing-argument). 100 × 2 modelos × 2 estilos = 400 gerações,
estimativa de **20–40 min de T4**.

**Métricas:** acurácia de seleção da ferramenta, acerto exato dos argumentos,
field score dos argumentos, taxa de JSON válido, taxa de ferramenta
alucinada (fora do catálogo), acurácia de abstenção e taxa de chamada falsa
(nos 35 casos em que devia abster).

## Resultados

Rodada v1 no Kaggle (Tesla T4, 2026-12-11) foi parcial: o Gemma 2 2B falhou ao baixar do Hugging Face com `401` (repo gated, sem token no kernel). A **v2 concluiu os dois modelos** carregando o Gemma via Kaggle Models (como no P7). Outputs em `outputs/` (`summary.json`, `results.csv`, gráficos e log).

| Modelo | Estilo | Seleção | Args exatos | Field score | JSON válido | Ferramenta alucinada | Abstenção |
|---|---|---:|---:|---:|---:|---:|---:|
| Qwen 2.5 1.5B | schema_system | 0,7200 | 0,5900 | 0,6467 | 0,9600 | 0,0200 | 0,2258 |
| Qwen 2.5 1.5B | few_shot | 0,7600 | 0,6400 | 0,6917 | 0,9900 | 0,0300 | 0,3235 |
| Gemma 2 2B | schema_system | 0,7700 | 0,6400 | 0,6950 | 1,0000 | 0,0000 | 0,3429 |
| Gemma 2 2B | few_shot | 0,7800 | 0,7000 | 0,7400 | 0,9900 | 0,0100 | 0,4118 |

Chamada falsa nos 35 casos de abstenção esperada — Qwen: 0,7742 (schema_system) e 0,6765 (few_shot); Gemma: 0,6571 e 0,5882. Latência média: Qwen 1,38–1,48 s/caso (~3,25 GB de VRAM), Gemma 1,90–1,94 s/caso (~5,45 GB).

**Leitura:** selecionar a ferramenta os dois sabem razoavelmente (Gemma 0,77–0,78, Qwen 0,72–0,76; few-shot ajuda os dois), mas **nenhum sabe quando não chamar**: mesmo o Gemma, melhor em abstenção, chama em 59–66% dos casos em que devia se abster; o Qwen, em 68–77%. É o mesmo padrão de excesso de confiança visto no P6/P7 — o modelo pequeno prefere agir a admitir que falta ferramenta ou argumento.

**Correção da v2:** o Gemma 2 carregou no P7 porque lá ele vinha do Kaggle Models (`model_sources: google/gemma-2/transformers/gemma-2-2b-it/2` + `kagglehub.model_download`), não do Hugging Face gated. A v2 do P10 usou o mesmo caminho, sem token pessoal, e concluiu em 2026-12-11. O P11 roda o mesmo protocolo com a geração atual (Qwen3.5-2B, Gemma 4 E2B).

## Use na sua IA

Modelo pequeno escolhe ferramenta razoavelmente bem e erra em chamar quando não deve. No seu agente, meça chamada falsa separada da seleção, é ela que vira prejuízo.

## Limitações honestas

100 cenários sintéticos gerados por templates, catálogo pequeno (5–8
ferramentas), valores dos argumentos explícitos no pedido. Mede seleção,
argumentos e abstenção de uma chamada isolada — não um agente completo com
execução, leitura do retorno da ferramenta e correção de erro. É o baseline;
o passo seguinte natural é multi-turno com resultado de ferramenta e
recuperação de erro, e catálogos maiores.

## Arquivos

- `p10-toolcalling-dataset/` — gerador determinístico + CSV/JSONL (100 cenários)
- `p10-toolcalling-notebook/` — notebook baseline (12 células)
- `build_notebook.py`, `smoke_test.py`, `VALIDATION.md`

Dataset: https://www.kaggle.com/datasets/wdservercentral/ptbr-tool-calling-100
Kernel: https://www.kaggle.com/code/wdservercentral/ptbr-tool-calling-baseline
