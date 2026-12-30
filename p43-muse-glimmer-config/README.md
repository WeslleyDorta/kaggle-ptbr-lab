# P43 — Muse Glimmer 1.5 30B: varredura de configuração para código PT-BR com testes reais

Experimento privado no Kaggle (`wdservercentral/p43-muse-glimmer-1-5-config-pt-br`, `is_private: true`, 2x Tesla T4) para definir uma receita reproduzível de inferência do `Muse Glimmer 1.5 30B` em tarefas de código Python com testes executáveis reais, aplicação PT-BR e chamadas de ferramenta.

## Base e modelos (SHA-256 fixados em `p43-manifest.json`)
- Engine: `ggml-org/llama.cpp` release `b13681` (CUDA 12.8 x64, mesmo build validado no P38).
- Modelo principal (`q4_k`): `meta-models/Muse-Glimmer-1.5-30B-GGUF` (`Muse-Glimmer-1.5-30B-INT4-Q4_K.gguf`, 15.69 GB, rev `916bf4e6737f6e99751310a7d4c569f21da516aa`).
- Quantização alternativa em `P43_MODE=full` (`iq3_s`): `ISTA-DASLab/Muse-Glimmer-1.5-30B-GSQ-RCO-GGUF` (`Muse-Glimmer-1.5-30B-GSQ-RCO-IQ3_S.gguf`, 13.44 GB, rev `910b6e20c9764098ef08b708df2e2be98a3c8394`).
- Drafter opcional em `P43_MODE=full` (`dflash_q4_k`): `dflash-Muse-Glimmer-1.5-30B-INT4-Q4_K.gguf` (1.88 GB), executado apenas se `llama-server --help` suportar `--spec-type` + `draft-dflash`.

## Suíte fixa (10 tarefas sintéticas PT-BR, idênticas entre configs)
- 6 tarefas `code_exec` com `assert` reais executados em subprocesso isolado (`python -I -B`, `env={'PATH': ''}`, allowlist AST, bloqueio de `pathlib.Path`/`getattr`/`format`/dunders, nonce aleatório de sucesso, `resource.setrlimit`, timeout 5s).
- 2 tarefas `app_ptbr` (revisão de segurança `tarfile`/`pip install` offline e diagnóstico Hindsight ARM64).
- 2 tarefas `tool_call` (seleção de ferramenta exata e abstenção sem parâmetro obrigatório).

## Matriz varrida
- `P43_MODE=subset` (v1): `baseline_p38` (`max_tokens=512`), `low_budget1024`, `meta_temp10_low` (`temp=1.0, top_p=0.95, top_k=64`), `med_budget1024` (`reasoning_effort=medium`), mais A/B `openai_tools_ab` e `ctx_16k_code_probe`.
- `P43_MODE=full` (v2): adiciona `high_budget2048`, `iq3_s_low_1024`, `ctx_32k_code_probe` e sonda condicional `dflash_q4_k`.

## Segurança e reprodução local
- Zero `pip install` em runtime; todos os downloads são HTTPS com limite de tamanho em stream e SHA-256 validado antes do uso.
- `KAGGLE_DOCKER_IMAGE` verificado contra o digest auditado no INV2/P38 (`gcr.io/kaggle-gpu-images/python@sha256:fc720c15545eb096a510e1f085b17fc118387a007599424d953a4f327b71cacf`).
- Smoke CPU local: `python3 build_p43_notebook.py && python3 smoke_test_p43.py` (`SMOKE_TEST_P43_ALL_OK`, 6 negativos de código + 9 AST/escape + spoof de nonce + timeout + fail-fast da imagem).

## Resultados — v2 (`P43_MODE=full`, `COMPLETE`)

Run privado concluído em 2026-12-30 (`3036.44s` / `50.61 min` até `P43 FINAL`; `3047.99s` até o fim do log), 2x Tesla T4 (`14911 MiB` total / `14806 MiB` livre por GPU no `llama-server --list-devices`; `15360 MiB` no `nvidia-smi`), `llama.cpp` `b13681`, `server_capabilities` todas `True` (`has_spec_type`, `has_draft_dflash`, `has_model_draft`, `has_reasoning_effort`, `has_reasoning_budget`). Outputs conferidos pelo Ivo (`reviewer`) contra `~/kaggle-lab/p43-output-full/summary.json`, `p43-muse-glimmer-1-5-config-pt-br.log` e logs `llama-*.log` -> **`APROVADO_COM_RESSALVAS`**.

| Config | Pass | Trunc | Format | Empty | Spur | Gen med (tok/s) | Wall (tok/s) | Prefill med (tok/s) | Lat média (s) | Tokens | Gen total (s) | VRAM (MB) | Falha / Notas |
|---|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|---|---|
| `baseline_p38` (`q4_k`, `low`, `max=512`, `t=0.0`) | 9/10 (0.9) | 1 | 1.0 | 0 | 0 | 14.90 | 11.52 | 206.38 | 24.627 | 2837 | 246.27 | 7407 / 7605 | `c03`: `syntax_error` (512 tok, `length`, `reas=565`); inclui cold start em `c01` |
| `low_budget1024` (`q4_k`, `low`, `max=1024`, `t=0.0`) | **10/10 (1.0)** | **0** | 1.0 | 0 | 0 | **14.91** | **14.76** | 25.65* | 19.986 | 2950 | 199.86 | 7407 / 7605 | **Empate 10/10 (determinístico `temp=0.0`)**; `c03` fechou com 771 tok |
| `meta_temp10_low` (`q4_k`, `low`, `max=1024`, `t=1.0`, `top_p=0.95`, `top_k=64`) | **10/10 (1.0)** | **0** | 1.0 | 0 | 0 | **14.91** | 14.73 | 26.13* | **19.239** | 2834 | 192.39 | 7407 / 7605 | **Winner declarado por latência** (`-0.747s` vs `low_budget1024`; `c03` 696 tok) |
| `med_budget1024` (`q4_k`, `medium`, `max=1024`, `t=0.0`) | 9/10 (0.9) | 1 | 0.9 | 1 | 0 | 14.90 | 14.62 | 212.76 | 39.613 | 5790 | 396.13 | 7407 / 7605 | `c03`: `missing_def:resumir_gastos` (1024 tok, `length`, `content_empty`, `reas=4145`) |
| `high_budget2048` (`q4_k`, `high`, `max=2048`, `t=0.0`) | 9/10 (0.9) | 1 | 0.9 | 1 | 0 | 14.90 | 14.72 | 211.29 | 72.626 | 10689 | 726.27 | 7407 / 7605 | `c03`: `missing_def:resumir_gastos` (2048 tok, `length`, `content_empty`, `reas=8034`) |
| `iq3_s_low_1024` (`iq3_s`, `low`, `max=1024`, `t=0.0`) | **10/10 (1.0)** | **0** | 1.0 | 0 | 0 | **10.46** | **7.15** | 174.14 | 43.465 | 3109 | 434.65 | **5537 / 5847** | Menor VRAM (`-1.87/-1.76 GB`), mas **~30% mais lento** em geração; inclui cold start em `c01` |

`by_kind` nas 6 configs principais: `app_ptbr=1.0` e `tool_call=1.0` em todas; `code_exec=0.8333` nas 3 com falha em `c03` e `1.0` nas 3 com `10/10`.

### Sondas adicionais (`full`)

| Sonda | Resultado | Trunc | Format | Gen med (tok/s) | Wall (tok/s) | Prefill med (tok/s) | Lat média (s) | VRAM (MB) | Notas |
|---|---|---:|---:|---:|---:|---:|---:|---|---|
| `openai_tools_ab` (`tools=[...]`, 4 tarefas) | 4/4 (1.0) | 0 | 1.0 | 14.66 | 12.09 | 252.06 | 14.312 | 7415 / 7613 | `spurious_tool_count=0`; `t01` (`tool_calls`, 144 tok), `t02` (`stop`, abstenção, 104 tok), `c01`/`c04` (`pass`) |
| `ctx_16k_code_probe` (`q4_k`, `c04`, ~16k ctx) | ok (`pass`) | 0 | — | 14.53 | — | 504.24 | 30.20 | 7533 / 7743 | 226 tokens, `finish_reason=stop` (log `Server ready [7521, 7731]`) |
| `ctx_32k_code_probe` (`q4_k`, `c04`, ~32k ctx) | ok (`pass`) | 0 | — | 14.61 | — | 509.62 | 46.35 | 7693 / 7919 | 263 tokens, `finish_reason=stop` (log `Server ready [7681, 7907]`) |
| `dflash_q4_k_low_1024` (`q4_k` + drafter 1.88 GB, 3 tarefas) | 3/3 (1.0) | 0 | 1.0 | **41.27** | 17.45 | 210.37 | 12.114 | 8659 / 9559 | `c01` cold start (`9.77 tok/s`, 26.07s); `c04` (`41.27 tok/s`, 6.93s); `t01` (`57.73 tok/s`, 3.35s). Sem `c01`: `wall=38.25`, `med=49.50 tok/s` |

### Receita final recomendada (empate 10/10 explicitado)
- **Vencedor automático do `summary.json`:** `meta_temp10_low` (`q4_k`, `ctx=4096`, `reasoning_effort=low`, `max_tokens=1024`, `temperature=1.0`, `top_p=0.95`, `top_k=64`, `tool_format=json_prompt`). `winner_reason`: `"meta_temp10_low venceu baseline_p38: pass_rate 1.0 (delta +0.1000), trunc 0 (delta -1), mean_lat 19.239s (delta -5.388s)"`.
- **Empate prático em qualidade (10/10, 0 trunc, 14.91 tok/s):**
  - Para **uso reprodutível em agentes/código (base recomendada)**: `low_budget1024` (`temp=0.0`, determinístico, `19.986s`).
  - Para **parâmetros recomendados pela Meta / menor latência observada neste run**: `meta_temp10_low` (`temp=1.0, top_p=0.95, top_k=64`, `19.239s`, delta `-0.747s` sobre `low_budget1024` com `N=1` — sem significância estatística para declarar superioridade).
- **Ressalva sobre `iq3_s_low_1024`:** atingiu `10/10` e economizou ~`1.87 / 1.76 GB` por T4 (`5537 / 5847 MB` vs `7407 / 7605 MB`), porém gerou a `10.46 tok/s` (~30% mais lento que `q4_k` `14.91 tok/s`) e levou `43.465s` de latência média (`31.135s` sem o cold start de `c01`). Só compensa quando a VRAM impedir `q4_k`.
- **Uso de ferramentas e contexto:** `openai_tools` nativo fechou `4/4` sem falso acionamento; `q4_k` manteve `14.53–14.61 tok/s` e `pass` até `32k` usando apenas `7693 / 7919 MB` (~52% das 2xT4).
- **DFlash-2:** acelerou geração em `2.77x–3.87x` nas 2 tarefas aquecidas (`c04` e `t01`), custando `+1.25 / +1.95 GB` por T4; requer validação maior (`n=10`, taxa de aceitação especulativa) antes de virar padrão.

### Ressalvas metodológicas (Ivo — `full`)
1. **Cold start severo na tarefa 0 (`c01_parse_data_br`):**
   - `baseline_p38/c01`: `66.325s`, `pp=8.59`, `tg=7.76` (ex-`c01`: `mean_lat=19.993s`, `wall=14.38`).
   - `iq3_s_low_1024/c01`: `154.438s`, `pp=2.27`, `tg=10.25` (ex-`c01`: `mean_lat=31.135s`, `wall=10.20`).
   - `dflash_q4_k_low_1024/c01`: `26.066s`, `tg=9.77` (ex-`c01`: `mean_lat=5.138s`, `wall=38.25`, `tg_med=49.50`).
2. **Prefill `*` (`pp_med` ~26 tok/s):** hits/misses de prefix/KV cache no servidor reaproveitado (`baseline_p38 -> low_budget1024 -> meta_temp10_low`); não comparável entre configs sem reset/isolamento.
3. **`timings_meta.load_q4_k_c4096_low` (`80.0s`):** sobrescrito 3x no dict (`144.1s` em `baseline_p38`, `66.0s` em `openai_tools_ab`, `80.0s` em `dflash_q4_k`).
4. **VRAM `Server ready` (log) vs `summary.json` (pós-inferência `nvidia-smi`):** ex.: `q4_k` `[7401, 7599]` vs `[7407, 7605]`; `iq3_s` `[5251, 5771]` vs `[5537, 5847]`; `dflash` `[8557, 9313]` vs `[8659, 9559]`.
5. **Raciocínio `medium`/`high`:** ambos esgotaram 100% do budget (`1024` / `2048` tokens) em `reasoning_content` em `c03_resumir_gastos`, entregando `content` vazio. `reasoning_effort=low` com `max_tokens=1024` resolveu sem truncamento.
6. **Micro-arredondamentos (0.01):** 5 métricas agregadas em `summary.json` usaram floats brutos antes do arredondamento por linha (sem impacto funcional).
7. **DFlash-2 sem taxa de aceitação especulativa:** `llama-q4_k-c4096-low-df.log` gravou apenas warnings de startup; amostra limitada a `n=3`.

## Resultados — v1 (`P43_MODE=subset`, `COMPLETE`)

Run privado concluído em 2026-12-29 (`09:35:53 UTC`), outputs conferidos pelo Ivo (`APROVADO` com ressalvas) em `~/kaggle-lab/p43-output/summary.json`:

| Config | Pass | Trunc | Format | Gen med (tok/s) | Wall (tok/s) | Prefill med (tok/s) | Lat média (s) | VRAM (MB) | Notas |
|---|---:|---:|---:|---:|---:|---:|---:|---|---|
| `baseline_p38` (`q4_k`, `low`, `max=512`, `t=0.0`) | 9/10 (0.90) | 1 | 1.00 | 15.04 | 11.53 | 220.12 | 23.986 | 7407 / 7605 | Falha em `c03` (`length`, 512 tok); cold start em `c01` |
| `low_budget1024` (`q4_k`, `low`, `max=1024`, `t=0.0`) | **10/10 (1.00)** | **0** | 1.00 | **15.04** | **14.91** | 27.94* | 20.072 | 7407 / 7605 | Vencedora provisória `subset` (`c03` 756 tok) |
| `meta_temp10_low` (`q4_k`, `low`, `max=1024`, `t=1.0`, `top_p=0.95`, `top_k=64`) | 10/10 (1.00) | 0 | 1.00 | 15.02 | 14.89 | 28.06* | 19.904 | 7407 / 7605 | Empate 10/10 (`-0.168s`), perdeu no desempate `gen_med` |
| `med_budget1024` (`q4_k`, `medium`, `max=1024`, `t=0.0`) | 9/10 (0.90) | 1 | 1.00 | 14.99 | 14.72 | 215.10 | 41.150 | 7407 / 7605 | Falha em `c03` (`length`, 1024 tok) |
| `openai_tools_ab` (4 tarefas) | 4/4 (1.00) | 0 | 1.00 | 14.98 | 12.52 | 281.70 | 13.917 | 7415 / 7613 | `spurious_tool_count=0` |
| `ctx_16k_code_probe` (`c04`, ~16k ctx) | ok (`pass`) | 0 | — | 14.74 | — | 521.89 | 32.010 | 7533 / 7743 | 263 tokens, `stop` |

## Status
- v1 privada (`P43_MODE=subset`): **`COMPLETE`** (`2026-12-29 09:35:53 UTC`), conferida pelo Ivo.
- v2 privada (`P43_MODE=full`): **`COMPLETE`** (`2026-12-30`, `50.61 min`), conferida pelo Ivo (`APROVADO_COM_RESSALVAS`).
- **P43 FECHADO** (sem merge e sem publicação).
