# P38 — Muse Glimmer 1.5 30B (INT4 Q4_K) em 2x Tesla T4

Experimento privado no Kaggle para avaliar `meta-models/Muse-Glimmer-1.5-30B-GGUF` (`Muse-Glimmer-1.5-30B-INT4-Q4_K.gguf`, 15.69 GB, revisao `916bf4e6737f6e99751310a7d4c569f21da516aa`) contra os baselines do P33:
- `gpt-oss-20b-mxfp4`: accuracy `0.9667`, `4.53 tok/s` (`p33-output/summary-v3-partial.json`)
- `gemma-4-31b-q4`: accuracy `0.9500`, `0.52 tok/s` (`p33-output/summary-v2-partial.json`)

## Metricas
1. Bateria P33 completa (`ptbr_big_models_60.jsonl`, 60 tarefas: `tool`, `extraction`, `memory`, `code_choice`, padrao `SUBSET_MODE=False` em v4) ou subset estratificado de 10 tarefas (`P38_SUBSET=1`: `p21-001`, `p21-014`, `p21-032`, `p21-051`, `p21-054`, `p21-075`, `p21-091`, `p21-114`, `p21-121`, `p21-144`).
2. Probe PT-BR de codigo e agente (10 tarefas sinteticas com validacao JSON estrita; em v2 exige tambem `acao` em `ag-02` e `mitigacao` em `ag-06`; em v4 usa `max_tokens=512`).
3. Diagnostico GPU/CUDA (`--list-devices`, `ldd libggml-cuda*.so`, `llama-server -v`, `nvidia-smi` antes/apos load/apos 1a tarefa), VRAM por GPU, `prompt_per_second` e `predicted_per_second`, latencia media e ponto de quebra de contexto (`8192`, `16384`, `32768`, no modo completo).

## Resultados v4 (bateria completa privada, 2026-12-25)
- Commit: `3f10fe9` (branch `p36-p37-reparo-20261220`, sem merge). Outputs: `~/kaggle-lab/p38-output-full/`.
- P33 completo (60 tarefas): accuracy `1.0000` (60/60), `json_valid=1.0`, `finish_reason=stop` em todas (`easy=15/15`, `medium=26/26`, `hard=19/19`).
  - `gpt-oss-20b-mxfp4`: `0.9667`, `4.53 tok/s` -> delta `+0.0333`, `~2.86x` mais rapido (`12.97 tok/s` em P33) / `~3.30x` (`14.94 tok/s` mediana gen).
  - `gemma-4-31b-q4`: `0.9500`, `0.52 tok/s` -> delta `+0.0500`, `~24.94x` mais rapido (`12.97 tok/s` em P33) / `~28.73x` (`14.94 tok/s` mediana gen).
- Velocidade: `tok_s` global `13.17` (8967 tokens em 680.78s), `p33_tok_s` `12.97` (`14.26` excluindo cold-start `p21-001`), `prompt_per_second_median` `140.04 tok/s`, `predicted_per_second_median` `14.94 tok/s`, latencia media P33 `9.244s` (`8.393s` ex-warmup).
- Code/Agent PT-BR (10 tarefas, `max_tokens=512`): accuracy `0.9` (9/10), `json_valid=0.9`. Unica falha: `ag-03` (`finish_reason=length` em 512 tokens, JSON truncado no meio de `"bug"`).
- `context_probe` (2x T4, `max_tokens=512`): `8192` ok (`VRAM [7453, 7655]`, `12.51s`, `pp 423.64 tok/s`), `16384` ok (`VRAM [7533, 7743]`, `17.73s`, `pp 471.70 tok/s`), `32768` ok (`VRAM [7693, 7919]`, `27.45s`, `pp 520.90 tok/s`). Sem OOM.

## Alteracoes v2 (pos-timeout v1)
- `llama-server`: `-np 1`, `--no-reasoning-preserve`, `--reasoning-effort low`, `-v`, `timeout_s=300` (mantendo `-ngl 999 --split-mode layer --tensor-split 1,1 -fa on --jinja`).
- Remocao de eventuais stubs `libcuda.so*` dentro de `bin_dir` apos extracao + re-filtragem de `verified_files`.
- `kernel-metadata.json`: alinhado para `id: wdservercentral/p38-muse-glimmer-1-5`, `title: P38 Muse Glimmer 1 5`.
- Mesmos binarios/assets e SHA-256 do manifesto `p38-manifest.json` (`b13681` CUDA 12.8 x64 + `Muse-Glimmer-1.5-30B-INT4-Q4_K.gguf`).

## Seguranca e travas
- Zero `pip install` em runtime.
- Verifica `KAGGLE_DOCKER_IMAGE` contra o digest registrado no INV2 (falha se ausente ou divergente).
- Todos os downloads (`llama.cpp` release `b13681` CUDA 12.8 x64, `cudart` CUDA 12.8 x64 e GGUF) sao HTTPS e verificados por tamanho exato e SHA-256 (`p38-manifest.json`) antes de extrair/executar.
- Extracao tar com bloqueio de path traversal, device nodes, symlinks e hardlinks fora do destino.
- Dataset `ptbr_big_models_60.jsonl` verificado por tamanho e SHA-256.
- Pesos e binarios temporarios sao removidos ao final da execucao.
- `P38_SMOKE=1` roda apenas com respostas MOCK em CPU (nao representa benchmark do modelo).
- Limite honesto: `enable_internet=true` nao restringe tecnicamente a rede apenas aos downloads; `KAGGLE_DOCKER_IMAGE` e os binarios externos tem riscos residuais avaliados pelo gate Haka antes do push.
