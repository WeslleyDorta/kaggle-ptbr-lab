# P44 — Glimmer 1.5 30B (Q4_K P43): A/B com skills vs sem skills

Experimento privado no Kaggle (`wdservercentral/p44-glimmer-skills-ab`, `is_private: true`, 2x Tesla T4) comparando o efeito de injetar um bloco estático e auditado de skills no `system` prompt sobre a receita vencedora confirmada pelo P43 e Glimmer MaxVRAM (`INT4-Q4_K`, `ctx=4096`, `reasoning_effort=low`, `max_tokens=1024`, `temperature=0.0`).

## Desenho A/B
- Braço A (`sem_skills_q4k_low_t0`): baseline puro, bateria fixa P43 (10 tarefas sintéticas PT-BR: 6 `code_exec` com asserts reais, 2 `app_ptbr`, 2 `tool_call`).
- Braço B (`com_skills_q4k_low_t0`): mesmo modelo, receita e tarefas, com bloco estático correspondente ao `kind` da tarefa anexado ao `system` prompt (`skill_python_stdlib_defensivo`, `skill_seguranca_offline_rag`, `skill_tool_call_conservador`), declarado com versão e SHA-256 em `manifest.json`.
- Isolamento KV cache / cold start: servidor `llama-server` reiniciado (novo processo + nova porta) por braço, `POST /slots/0?action=erase` antes e após warmup, warmup neutro descartado e `load_s` salvo sob chave única (`load_s_{idx}_{arm}`).

## Controles e guardas
- `llama.cpp` `b13681` (CUDA 12.8 x64), `Muse-Glimmer-1.5-30B-INT4-Q4_K.gguf` rev `916bf4e6...`, SHA-256 fixados em `manifest.json`.
- `KAGGLE_DOCKER_IMAGE` fail-fast, zero `pip install`, `verify_file_sha256`, `safe_extract_tar` (`filter='data'`), `build_minimal_env`.
- Sandbox de código: `python -I -B`, AST allowlist, `resource.setrlimit` (`CPU=3s`, `AS=256MB`, `FSIZE=1MB`, `NOFILE=16`), nonce por execução.
- Disco no Kaggle: guarda `min_disk_bytes >= 22000000000` (22 GB).
- Skills sintéticas internas, sem PII, paths locais, tokens, IPs internos ou referências a Vault.

## Smoke CPU local
`python3 build_notebook.py && python3 smoke_test.py`

## Status
Em preparação / submetido para execução privada (resultados serão registrados após `COMPLETE`).
