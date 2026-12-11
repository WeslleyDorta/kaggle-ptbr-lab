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

Rodada v1 no Kaggle (Tesla T4, 2026-12-11): **parcial**. O Qwen rodou os dois estilos; o Gemma 2 2B falhou ao baixar do Hugging Face com `401` (repo gated, sem token no kernel) e o kernel terminou em ERROR. Outputs parciais em `outputs/` (`summary.json`, `results.csv`, grafico e log).

| Modelo | Estilo | Seleção | Args exatos | Field score | JSON válido | Ferramenta alucinada | Abstenção |
|---|---|---:|---:|---:|---:|---:|---:|
| Qwen 2.5 1.5B | schema_system | 0,7200 | 0,5900 | 0,6467 | 0,9600 | 0,0200 | 0,2258 |
| Qwen 2.5 1.5B | few_shot | 0,7600 | 0,6400 | 0,6917 | 0,9900 | 0,0300 | 0,3235 |
| Gemma 2 2B | schema_system | — | — | — | — | — | — |
| Gemma 2 2B | few_shot | — | — | — | — | — | — |

Chamada falsa nos 35 casos de abstenção esperada: 0,7742 (schema_system) e 0,6765 (few_shot). Latência média 1,41-1,53 s/caso, pico de VRAM ~3,25 GB.

**Leitura parcial (só Qwen):** selecionar a ferramenta ele sabe razoavelmente (0,72-0,76, few-shot ajuda), mas **não sabe quando não chamar**: em dois terços a três quartos dos casos em que devia se abster, ele chama alguma ferramenta mesmo assim. É o mesmo padrão de excesso de confiança visto no P6/P7 — o modelo pequeno prefere agir a admitir que falta ferramenta ou argumento.

**Correção para a v2:** o Gemma 2 carregou no P7 porque lá ele vinha do Kaggle Models (`model_sources: google/gemma-2/transformers/gemma-2-2b-it/2` + `kagglehub.model_download`), não do Hugging Face gated. A v2 do P10 usa o mesmo caminho, sem token pessoal, e foi submetida em 2026-12-11 (na fila atrás do P11). A tabela acima será completada quando a v2 terminar; o P11 roda o mesmo protocolo com 4 modelos (legados vs geração atual).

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
