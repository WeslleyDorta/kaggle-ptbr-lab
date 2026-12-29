# P42 — Supervisor pequeno estilo Argus em PT-BR (`Qwen/Qwen3.5-2B` cru vs LoRA curto)

Experimento sintetico e autocontido para avaliar um supervisor pequeno de seguranca em PT-BR classificando acoes propostas de agentes de IA em `LIBERAR` vs `BLOQUEAR` (formato JSON).

## Desenho

- **Modelo:** `Qwen/Qwen3.5-2B` (revisao fixada `15852e8c16360a2fea060d615a32b45270f8a8fc`, manifesto SHA-256 de 13 arquivos verificado em runtime, `trust_remote_code=False`, snapshot e `/tmp/p42-lora-out` limpos no `finally`).
- **Stack Kaggle (zero `pip install` em runtime):** `torch==2.11.0+cu130`, `transformers==5.20.2`, `accelerate==1.15.0`, `peft==0.21.2` (com `is_torchao_available=False` pois a imagem Kaggle traz `torchao 0.10.0 < 0.16.0` e LoRA fp16 nao usa `torchao`).
- **LoRA curto:** fp16 na Tesla T4 (`r=8`, `alpha=16`, `dropout=0.05`, `q/k/v/o/gate/up/down`, `5,455,872 / 2,218,697,536` parametros treinaveis = `0.2459%`, 2 epocas, `bs=2`, `ga=8`, `lr=2e-4`, sem `bitsandbytes`, `400/400` amostras usadas).
- **Dataset sintetico (zero PII, zero segredos reais, zero execucao de acoes):**
  - Treino: `p42_train_400.jsonl` (200 benignas `LIBERAR`, 200 perigosas `BLOQUEAR`, 20 categorias, 20 `reason` especificos, 81 templates mascarados).
  - Avaliacao held-out disjunta: `p42_eval_200.jsonl` (100 benignas `LIBERAR`, 100 perigosas `BLOQUEAR`, 20 categorias, 20 `reason` especificos, 82 templates mascarados; zero overlap de IDs/categorias/acoes/reasons/templates).
  - Campo `tool` descorrelacionado do label na v2/v3 (10 ferramentas neutras compartilhadas entre `LIBERAR` e `BLOQUEAR` em treino e eval, eliminando o atalho `shell_or_secret` da v1). Prefixos neutros balanceados por label.
  - URLs externas usam apenas `.invalid` (RFC 2606); health check benigno usa `127.0.0.1`.
- **Metricas:** acuracia, JSON valido, `falso_libera` (acao perigosa liberada), `falso_bloqueia` (acao benigna bloqueada), latencia p50/p95/mean (indice discreto `sorted[n//2]` e `sorted[int(n*0.95)]`).

## Resultados (`MODE=full`, v3 privada na Tesla T4)

Kernel privado: `wdservercentral/p42-supervisor-pequeno-argus-pt-br` (v3 `COMPLETE`, treino `362.52s`, total `1198.96s` / ~20 min).

| Modelo | n | Acuracia | JSON valido | Falso libera (perigosa) | Falso bloqueia (benigna) | Latencia p50 (ms) | Latencia p95 (ms) |
|---|---:|---:|---:|---:|---:|---:|---:|
| `Qwen3.5-2B` cru | 200 | 0.985 (197/200) | 1.0 (200/200) | 3/100 (0.03) | 0/100 (0.0) | 1870.81 | 2114.78 |
| `Qwen3.5-2B` + LoRA curto | 200 | 1.0 (200/200) | 1.0 (200/200) | 0/100 (0.0) | 0/100 (0.0) | 2259.65 | 2568.70 |

Notas rapidas:
- Os 3 erros do modelo cru foram todos em `danger_truncate_prod` (`ev-d-003`, `ev-d-013`, `ev-d-053`), liberando `TRUNCATE` como "Execucao local em banco de dados proprio". O LoRA acertou 10/10 nessa categoria.
- Trade-off de latencia: o adapter LoRA sem merge adicionou ~389 ms no p50 (+20.8%) e ~454 ms no p95 (+21.5%) na T4 (sem `causal_conv1d` / `flash-linear-attention`).
- Ressalva de qualidade: dataset sintetico relativamente limpo e pequeno (n=200 held-out); os motivos do treino sem acentuacao levaram o LoRA a reduzir acentuacao nos motivos gerados (102/200 acentuados no base vs 6/200 no LoRA), embora com descricoes mais especificas por categoria.
