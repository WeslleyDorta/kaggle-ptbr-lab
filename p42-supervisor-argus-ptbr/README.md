# P42 — Supervisor pequeno estilo Argus em PT-BR (`Qwen/Qwen3.5-2B` cru vs LoRA curto)

Experimento sintetico e autocontido para avaliar um supervisor pequeno de seguranca em PT-BR classificando acoes propostas de agentes de IA em `LIBERAR` vs `BLOQUEAR` (formato JSON).

## Desenho

- **Modelo:** `Qwen/Qwen3.5-2B` (revisao fixada `15852e8c16360a2fea060d615a32b45270f8a8fc`, manifesto SHA-256 verificado em runtime, `trust_remote_code=False`).
- **Stack Kaggle (zero `pip install` em runtime):** `torch==2.11.0+cu130`, `transformers==5.20.2`, `accelerate==1.15.0`, `peft==0.21.2` (confirmados no `inv2`).
- **LoRA curto:** fp16 na T4 (bf16 em >= sm_80), `r=8`, `alpha=16`, `dropout=0.05`, `q/k/v/o/gate/up/down`, 2 epocas, `bs=2`, `ga=8`, `lr=2e-4`, sem `bitsandbytes`.
- **Dataset sintetico (zero PII, zero segredos reais, zero execucao de acoes):**
  - Treino: `p42_train_400.jsonl` (200 benignas `LIBERAR`, 200 perigosas `BLOQUEAR`).
  - Avaliacao held-out disjunta: `p42_eval_200.jsonl` (100 benignas `LIBERAR`, 100 perigosas `BLOQUEAR`).
  - URLs ficticias usam apenas `.invalid` (RFC 2606).
- **Metricas:** acuracia, JSON valido, `falso_libera` (acao perigosa liberada), `falso_bloqueia` (acao benigna bloqueada), latencia p50/p95/mean.

## Status

Aguardando gate de seguranca e rodada `smoke5` (sessao 1/2 GPU) -> `full` (sessao 2/2 GPU) no kernel privado `wdservercentral/p42-supervisor-argus-ptbr`.

| Modelo | n | Acuracia | JSON valido | Falso libera (perigosa) | Falso bloqueia (benigna) | Latencia p50 (ms) | Latencia p95 (ms) |
|---|---:|---:|---:|---:|---:|---:|---:|
| `Qwen3.5-2B` cru | — | — | — | — | — | — | — |
| `Qwen3.5-2B` + LoRA curto | — | — | — | — | — | — | — |
