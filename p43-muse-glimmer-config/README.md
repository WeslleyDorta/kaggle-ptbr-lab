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

## Status
- v1 privada enviada em `2026-12-29 05:30:14 -03` (`KernelWorkerStatus.QUEUED` às `05:40:37 -03`). Resultados serão preenchidos após `COMPLETE`.
