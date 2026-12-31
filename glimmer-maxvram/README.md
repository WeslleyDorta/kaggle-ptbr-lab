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

## Resultados (`v1`, kernel privado `COMPLETE`, `mode=gpu_2xt4_maxvram_full`, commit base `e84f7e6`)

### Bateria principal (10 tarefas PT-BR)

| config | modelo | pass_rate | truncados | latência média | tok/s mediana | VRAM pico (GPU0 / GPU1) |
|---|---|---:|---:|---:|---:|---:|
| `p43_q4k_low_t0` (vencedor) | `q4_k` | 10/10 (100%) | 0 | 21,031s | 14,64 | 7407 / 7605 MB |
| `q6kxl_low_t0` | `q6_k_xl` | 10/10 (100%) | 0 | 35,971s | 9,04 | 12137 / 12307 MB |
| `q6kxl_meta_t10` | `q6_k_xl` | 10/10 (100%) | 0 | 31,023s | 9,03 | 12137 / 12307 MB |

### Probes de contexto longo (`c04` com filler/marcador)

| config | modelo | pass_rate | truncados | latência média | tok/s mediana | VRAM pico (GPU0 / GPU1) |
|---|---|---:|---:|---:|---:|---:|
| `ctx_16384_f16` | `q6_k_xl` | 1/1 (100%) | 0 | 42,270s | 8,61 | 12265 / 12445 MB |
| `ctx_32768_f16` | `q6_k_xl` | 1/1 (100%) | 0 | 52,980s | 8,80 | 12425 / 12621 MB |
| `ctx_65536_q8_0` | `q6_k_xl` | 1/1 (100%) | 0 | 92,540s | 6,44 | 12549 / 12753 MB |
| `ctx_131072_q8_0` | `q6_k_xl` | 1/1 (100%) | 0 | 148,130s | 7,15 | 13073 / 13311 MB |
| `ctx_65536_q8_0` | `q4_k` | 1/1 (100%) | 0 | 74,510s | 12,28 | 7817 / 8051 MB |
| `ctx_131072_q8_0` | `q4_k` | 1/1 (100%) | 0 | 131,150s | 10,60 | 8341 / 8609 MB |

### Sonda especulativa DFlash-2 (3 tarefas: `c01`, `c04`, `t01`)

| config | modelo | pass_rate | truncados | latência média | tok/s mediana | VRAM pico (GPU0 / GPU1) |
|---|---|---:|---:|---:|---:|---:|
| `dflash_q6kxl_low_1024` | `q6_k_xl` + `dflash_q4_k` | 3/3 (100%) | 0 | 8,313s | 29,15 | 13391 / 14261 MB |

## Conclusão
- Empate técnico 10/10 (100%, zero truncamentos, `format_valid_rate=1.0`, zero `spurious_tool`) nas três configs da bateria principal (`p43_q4k_low_t0`, `q6kxl_low_t0`, `q6kxl_meta_t10`).
- `Q6_K_XL` não ganhou acerto e é ~38% mais lento que `q4_k` (9,04 vs 14,64 tok/s mediana; latência média 35,971s vs 21,031s), além de consumir ~4,7 GB a mais de VRAM por GPU.
- Contexto 128k viável nos dois modelos sem truncar: `q6_k_xl` 128k com VRAM 13073/13311 MB (7,15 tok/s, 148,130s); `q4_k` 128k com VRAM 8341/8609 MB (10,60 tok/s, 131,150s).
- Sonda `dflash_q6kxl_low_1024`: 3/3, mediana 29,15 tok/s (latência média 8,313s), VRAM 13391/14261 MB — ganho forte de velocidade, mas VRAM da GPU1 ficou no limite do teto de 14911 MB/T4 (650 MB de folga), restringindo contexto longo simultâneo.
- Receita vencedora: `q4_k` do P43 (`low`, `max_tokens=1024`, `temp=0.0`) segue como base oficial para os próximos passos.

*Observação:* os outputs brutos (`summary.json` de 41.510 bytes, log do kernel e logs `llama-*.log`) estão arquivados fora do git em `/home/ubuntu/kaggle-lab/glimmer-maxvram-output/`.

## Smoke CPU local
`python3 build_notebook.py && python3 smoke_test.py`

## Status
COMPLETE — kernel privado `wdservercentral/glimmer-1-5-maxvram-2xt4` v1 finalizado e resultados conferidos em `/home/ubuntu/references/kaggle-glimmer-maxvram-report.md`.
