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
- `P43_MODE=subset` (v1 enviada, padrão): `baseline_p38` (`max_tokens=512`), `low_budget1024`, `meta_temp10_low` (`temp=1.0, top_p=0.95, top_k=64`), `med_budget1024` (`reasoning_effort=medium`), mais A/B `openai_tools_ab` (4 tarefas incluindo 2 `code_exec` para medir falso acionamento de ferramenta) e `ctx_16k_code_probe`.
- `P43_MODE=full`: adiciona `high_budget2048`, `iq3_s_low_1024`, `ctx_32k_code_probe` e sonda condicional `dflash_q4_k`.

## Segurança e reprodução local
- Zero `pip install` em runtime; todos os downloads são HTTPS com limite de tamanho em stream e SHA-256 validado antes do uso.
- `KAGGLE_DOCKER_IMAGE` verificado contra o digest auditado no INV2/P38.
- Smoke CPU local: `python3 build_p43_notebook.py && python3 smoke_test_p43.py` (`SMOKE_TEST_P43_ALL_OK`, 6 negativos de código + 9 AST/escape + spoof de nonce + timeout + fail-fast da imagem).

## Resultados — v1 (`P43_MODE=subset`, `COMPLETE`)

Run privado concluído em 2026-12-29 (`09:35:53 UTC`), 2x Tesla T4 (`14911 MiB` disponíveis por GPU no `llama-server --list-devices`, `CUDA0`/`CUDA1`), `llama.cpp` `b13681`, `server_capabilities` todas `True` (`has_spec_type`, `has_draft_dflash`, `has_model_draft`, `has_reasoning_effort`, `has_reasoning_budget`). Outputs conferidos pelo Ivo (`reviewer`) contra `~/kaggle-lab/p43-output/summary.json` e `p43-muse-glimmer-1-5-config-pt-br.log`.

| Config | Pass | Trunc | Format | Gen med (tok/s) | Wall (tok/s) | Prefill med (tok/s) | Lat média (s) | VRAM (MB) | Notas |
|---|---:|---:|---:|---:|---:|---:|---:|---|---|
| `baseline_p38` (`q4_k`, `low`, `max=512`, `t=0.0`) | 9/10 (0.90) | 1 | 1.00 | 15.04 | 11.53 | 220.12 | 23.986 | 7407 / 7605 | Falha em `c03_resumir_gastos` (`finish_reason=length`, 512 tok); inclui cold start em `c01` |
| `low_budget1024` (`q4_k`, `low`, `max=1024`, `t=0.0`) | **10/10 (1.00)** | **0** | 1.00 | **15.04** | **14.91** | 27.94* | 20.072 | 7407 / 7605 | **Vencedora provisória** (`c03` fechou com 756 tok) |
| `meta_temp10_low` (`q4_k`, `low`, `max=1024`, `t=1.0`, `top_p=0.95`, `top_k=64`) | 10/10 (1.00) | 0 | 1.00 | 15.02 | 14.89 | 28.06* | 19.904 | 7407 / 7605 | Empate em qualidade; `-0.168s` mais rápida, mas perdeu no desempate de `predicted_per_second_median` |
| `med_budget1024` (`q4_k`, `medium`, `max=1024`, `t=0.0`) | 9/10 (0.90) | 1 | 1.00 | 14.99 | 14.72 | 215.10 | 41.150 | 7407 / 7605 | Falha em `c03_resumir_gastos` (`finish_reason=length`, 1024 tok) |
| `openai_tools_ab` (`tools=[...]`, 4 tarefas) | 4/4 (1.00) | 0 | 1.00 | 14.98 | 12.52 | 281.70 | 13.917 | 7415 / 7613 | `spurious_tool_count=0`; `t01` (`tool_calls`), `t02` (`stop`), `c01`/`c04` (`pass`) |
| `ctx_16k_code_probe` (`c04`, ~16k ctx) | ok (`pass`) | 0 | — | 14.74 | — | 521.89 | 32.010 | 7533 / 7743 | 263 tokens, `finish_reason=stop` |

- `dflash_probe`: `not_run` no modo `subset` (habilitado em `full`).
- **Receita vencedora provisória (`subset`):** `low_budget1024` (`q4_k`, `ctx=4096`, `reasoning_effort=low`, `max_tokens=1024`, `temperature=0.0`, `tool_format=json_prompt`). `winner_reason`: `"low_budget1024 venceu baseline_p38: pass_rate 1.0 (delta +0.1000), trunc 0 (delta -1), mean_lat 20.072s (delta -3.914s)"`.
- **Tempos de infraestrutura (`timings_meta` / log):** `bin_download_s=16.5`, `download_q4_k_s=131.4`, `load_q4_k_c4096_low=6.0` (reload quente de `openai_tools_ab`; carga fria inicial no log foi `142.3s`), `load_q4_k_c4096_medium=8.3`, `load_q4_k_c16384_low=8.0`.
- **Ressalvas metodológicas (Ivo):**
  - `baseline_p38/c01_parse_data_br` sofreu cold start (`66.432s` vs `16.151s` na mesma tarefa em `low_budget1024`, ~`50.3s` extras), reduzindo `tok_s_wall` do baseline para `11.53` e inflando `mean_latency_s` para `23.986s` (sem esse item, a média do baseline seria ~`18.958s`, ou seja, `low_budget1024` seria ~`1.11s` mais lento por completar `c03` com 756 tokens em vez de truncar em 512).
  - `*` `prompt_per_second_median` ~`28 tok/s` em `low_budget1024` e `meta_temp10_low` decorre de hit de prefix/KV cache no `llama-server` compartilhado (sem restart entre as configs), não de queda de prefill.
  - `timings_meta.load_q4_k_c4096_low` (`6.0s`) sobrescreveu a carga fria inicial (`142.3s`).
  - `VRAM` no log em `Server ready` foi `[7401, 7599]` (`[7521, 7731]` em 16k); `summary.json` registra a leitura pós-inferência (`+6` a `+12 MiB` por GPU).

## Status
- v1 privada (`P43_MODE=subset`): **`COMPLETE`** (`2026-12-29 09:35:53 UTC`), conferida pelo Ivo (`APROVADO` com ressalvas acima) e registrada acima.
- v2 privada (`P43_MODE=full`): pendente de envio nesta janela (`high_budget2048`, `iq3_s_low_1024`, `ctx_32k_code_probe`, sonda condicional `dflash_q4_k`).
