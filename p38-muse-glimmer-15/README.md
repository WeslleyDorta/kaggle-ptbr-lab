# P38 — Muse Glimmer 1.5 30B (INT4 Q4_K) em 2x Tesla T4

Experimento privado no Kaggle para avaliar `meta-models/Muse-Glimmer-1.5-30B-GGUF` (`Muse-Glimmer-1.5-30B-INT4-Q4_K.gguf`, 15.69 GB, revisao `916bf4e6737f6e99751310a7d4c569f21da516aa`) contra os baselines do P33:
- `gpt-oss-20b-mxfp4`: accuracy `0.9667`, `4.53 tok/s` (`p33-output/summary-v3-partial.json`)
- `gemma-4-31b-q4`: accuracy `0.9500`, `0.52 tok/s` (`p33-output/summary-v2-partial.json`)

## Metricas
1. Bateria P33 completa (`ptbr_big_models_60.jsonl`, 60 tarefas: `tool`, `extraction`, `memory`, `code_choice`).
2. Probe PT-BR de codigo e agente (10 tarefas sinteticas com validacao JSON estrita).
3. VRAM por GPU (`nvidia-smi`), `tok/s`, latencia media e ponto de quebra de contexto (`8192`, `16384`, `32768`, parando no primeiro erro/OOM).

## Seguranca e travas
- Zero `pip install` em runtime.
- Verifica `KAGGLE_DOCKER_IMAGE` contra o digest registrado no INV2 (falha se ausente ou divergente).
- Todos os downloads (`llama.cpp` release `b13681` CUDA 12.8 x64, `cudart` CUDA 12.8 x64 e GGUF) sao HTTPS e verificados por tamanho exato e SHA-256 (`p38-manifest.json`) antes de extrair/executar.
- Extracao tar com bloqueio de path traversal, device nodes, symlinks e hardlinks fora do destino.
- Dataset `ptbr_big_models_60.jsonl` verificado por tamanho e SHA-256.
- Pesos e binarios temporarios sao removidos ao final da execucao.
- `P38_SMOKE=1` roda apenas com respostas MOCK em CPU (nao representa benchmark do modelo).
- Limite honesto: `enable_internet=true` nao restringe tecnicamente a rede apenas aos downloads; `KAGGLE_DOCKER_IMAGE` e os binarios externos tem riscos residuais a serem avaliados pelo gate Haka antes do push.
