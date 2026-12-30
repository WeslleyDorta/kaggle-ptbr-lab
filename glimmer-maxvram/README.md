# Glimmer 1.5 MaxVRAM — 2x Tesla T4 (~32 GB somados)

Experimento privado no Kaggle (`wdservercentral/glimmer-1-5-maxvram-2xt4`, `is_private: true`, 2x Tesla T4) para testar a maior quantização de alta qualidade do `Muse Glimmer 1.5 30B` que cabe nos ~32 GB somados das 2xT4 (sem limitar por placa de mercado), com contexto longo e comparação direta contra a receita vencedora do P43 (`INT4-Q4_K`).

## Modelos e binários (SHA-256 e revisões fixadas em `manifest.json`)
- Engine: `ggml-org/llama.cpp` release `b13681` (CUDA 12.8 x64, mesmo build auditado no P38/P43).
- Baseline P43 (`q4_k`): `meta-models/Muse-Glimmer-1.5-30B-GGUF` (`Muse-Glimmer-1.5-30B-INT4-Q4_K.gguf`, 15.69 GB, rev `916bf4e6737f6e99751310a7d4c569f21da516aa`).
- Max VRAM (`q6_k_xl`): `unsloth/Muse-Glimmer-1.5-30B-GGUF` (`Muse-Glimmer-1.5-30B-UD-Q6_K_XL.gguf`, 26.25 GB / 24.44 GiB, rev `3fd47b689ebdc2e160b537717cae869a85e1811a`).
- Drafter condicional (`dflash_q4_k`): `meta-models/Muse-Glimmer-1.5-30B-GGUF` (`dflash-Muse-Glimmer-1.5-30B-INT4-Q4_K.gguf`, 1.88 GB).

*Nota sobre escolha da quantização:* `Q8_0` (29.61 GB / 27.58 GiB) sobra < ~1.6 GiB somados nos `29822 MiB` utilizáveis das 2xT4 (`14911 MiB` x 2) — apertado para compute buffers + KV cache de contexto longo. `UD-Q6_K_XL` (24.44 GiB) entrega salto de precisão sobre `Q4_K` (14.61 GiB) mantendo ~4.7 GiB livres para contexto longo e buffers CUDA.

## Matriz (`GMAX_MODE=full`)
- Bateria fixa P43 (10 tarefas sintéticas PT-BR: 6 `code_exec` isoladas com `assert` reais, 2 `app_ptbr`, 2 `tool_call`):
  - `p43_q4k_low_t0` (`q4_k`, `ctx=4096`, `reasoning_effort=low`, `max_tokens=1024`, `temp=0.0`)
  - `q6kxl_low_t0` (`q6_k_xl`, `ctx=4096`, `reasoning_effort=low`, `max_tokens=1024`, `temp=0.0`)
  - `q6kxl_meta_t10` (`q6_k_xl`, `ctx=4096`, `reasoning_effort=low`, `max_tokens=1024`, `temp=1.0`, `top_p=0.95`, `top_k=64`)
- Probes de contexto longo (`c04` com filler/marcador, `-ctk q8_0 -ctv q8_0` nos probes >= 64k):
  - `q6_k_xl`: `16384`, `32768`, `65536`, `131072`
  - `q4_k`: `65536`, `131072`
- Sonda condicional `dflash_q6kxl` (3 tarefas; registra `oom_or_error` se não couber).

## Smoke CPU local
`python3 build_notebook.py && python3 smoke_test.py`

## Status
Pendente de gate Haka e push privado.
