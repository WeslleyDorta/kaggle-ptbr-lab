# P39 — OpenFrogNano-4B em código e agente PT-BR

Avalia `Tiiny/OpenFrogNano-4B` (via GGUF `bartowski/Tiiny_OpenFrogNano-4B-GGUF`, revisão `fda227e0ccd4001a834356b3fa1503e922532ed0`, arquivo `Tiiny_OpenFrogNano-4B-Q4_K_M.gguf`, 2.74 GB) usando `llama-server` (`ggml-org/llama.cpp` release `b13681` CUDA 12.8 x64, mesmos assets e SHA-256 validados no P38) contra os baselines dos labs anteriores:

- **P23** (`wdservercentral/ptbr-code-generation-60`, 60 tarefas Python pareadas PT-BR/EN com testes unitários ocultos em subprocesso isolado):
  - `Qwen3.5-2B`: greedy PT `0.5333` / EN `0.6500` (delta `+0.1167`)
  - `Gemma 4 E2B`: greedy PT `0.7167` / EN `0.7500` (delta `+0.0333`)
- **P19** (`wdservercentral/ptbr-dev-consistency-pass4`, 30 famílias dev PT-BR JSON: 10 `tool_calling` com 6 call + 4 abstain, 8 `structured_extraction`, 6 `code_fix_choice`, 6 `api_usage_choice`):
  - `Qwen3.5-2B`: greedy `0.7333`, JSON válido `1.0000`
  - `Gemma 4 E2B`: greedy `0.9000`, JSON válido `0.9467`
- **P38 `AGENT_CODE_TASKS`** (10 tarefas PT-BR de código/agente com grader estrito, executado no modo `full`).

Fonte do modelo: https://poixeai.github.io/blog/posts/en/openfrognano-4b-loop-rl/ (`arXiv:2612.14924`, base `Qwen/Qwen3.5-4B`, licença Apache-2.0).

## Modos
- `P39_MODE=smoke5`: 5 tarefas reais (`str03`, `dat09`, `alg14` do P23 PT-BR + `tc_01` call e `tc_07` abstain do P19).
- `P39_MODE=full` (default): bateria completa greedy (120 gerações P23 PT+EN + 30 gerações P19 + 10 gerações `AGENT_CODE_TASKS` = 160 gerações).
- `P39_SMOKE=1`: simulação offline em CPU com respostas **MOCK** (não representa desempenho do modelo).

## Segurança e travas
- Zero `pip install` em runtime. Zero `trust_remote_code`.
- Verifica `KAGGLE_DOCKER_IMAGE` contra o digest registrado no INV2.
- Downloads HTTPS verificados por streaming (tamanho exato + SHA-256) em `mkdtemp` privado (`0700`).
- `safe_extract_tar` bloqueia device nodes, FIFO, path traversal, symlinks/hardlinks externos e bits setuid/setgid.
- Datasets P23 e P19 verificados por tamanho e SHA-256 exatos (`p39-manifest.json`).
- Código Python gerado no P23 executa em subprocesso isolado (`cwd=mkdtemp`, `env` mínimo, `timeout=5s`, whitelist AST de imports e nomes proibidos).
- Fail-fast CUDA (`--list-devices` exige >= 1 GPU CUDA e VRAM > 1000 MiB após load) antes de baixar o GGUF.
- Limite honesto: `enable_internet=true` não restringe rede no container apenas aos domínios do manifesto; o risco residual é avaliado pelo gate Haka antes do push.

## Resultados (execução privada v2 no Kaggle — `MODE=full`, `gpu_2xt4_full`, 2026-12-28)

### P23 (60 tarefas Python pareadas PT-BR/EN, greedy)
| Modelo | PT-BR pass | EN pass | Delta EN-PT | Sintaxe PT/EN | Truncado PT/EN | tok/s |
|---|---:|---:|---:|---:|---:|---:|
| `Qwen3.5-2B` (baseline P23) | `0.5333` | `0.6500` | `+0.1167` | — | — | — |
| `Gemma 4 E2B` (baseline P23) | `0.7167` | `0.7500` | `+0.0333` | — | — | — |
| `OpenFrogNano-4B Q4_K_M` (P39) | `0.7000` | `0.6833` | `-0.0167` | `1.0000 / 1.0000` | `0 / 0` | `40.74` (`61.02` sem cold start) |

Quebra P23 por categoria (`OpenFrogNano-4B Q4_K_M`):
| Categoria | PT | EN | Delta EN-PT |
|---|---:|---:|---:|
| `algorithm` (n=20) | `0.9500` | `0.9000` | `-0.0500` |
| `date_money` (n=16) | `0.3750` | `0.3125` | `-0.0625` |
| `list_dict` (n=12) | `0.7500` | `0.7500` | `0.0000` |
| `string` (n=12) | `0.6667` | `0.7500` | `+0.0833` |

### P19 (30 famílias dev PT-BR JSON, greedy)
| Modelo | Greedy acc | JSON válido | Tool call válida (10) | Call (6) | Abstain (4) | Truncado |
|---|---:|---:|---:|---:|---:|---:|
| `Qwen3.5-2B` (baseline P19) | `0.7333` | `1.0000` | — | — | — | — |
| `Gemma 4 E2B` (baseline P19) | `0.9000` | `0.9467` | — | — | — | — |
| `OpenFrogNano-4B Q4_K_M` (P39) | `0.8667` | `1.0000` | `0.7000` | `1.0000` | `0.0000` | `0` |

Notas P19: `api_usage_choice` `6/6`, `code_fix_choice` `6/6`, `structured_extraction` `8/8`, `tool_calling` `6/10` (3 `wrong_args` por `{"tool": null, "arguments": null}` em vez de `{}`, e 1 `false_call` em `tc_08` com `"repo": "null", "numero": "null"`).

### `AGENT_CODE_TASKS` (10 tarefas PT-BR, greedy)
- Acerto estrito: `0.5000` (`5/10`), JSON válido `1.0000`, truncado `0`.
- Passaram: `ag-01`, `ag-04`, `ag-07`, `ag-09`, `ag-10`.
- Falharam: `ag-02` (`git diff` vs `git show`), `ag-03` (`relative_to(root)`), `ag-05` (`transferir` com `origem: null` em vez de abster), `ag-06` (sem `traversal`), `ag-08` (`conjunto` vs `set`, falso negativo léxico do grader).

### Telemetria global (`gpu_2xt4_full`, 2× Tesla T4, `llama.cpp b13681`)
- `160` gerações, `11340` tokens, `275.16s` nominal (`tok/s = 41.21`; sem cold start de `84.60s` em `str01` PT: `190.56s`, `tok/s = 59.36`).
- `tg_med = 69.31 tok/s`, `pp_med = 367.82 tok/s`, `VRAM = [1517, 1757] MiB`, `load_s = 118.1s`.
- `finish_reason = stop` em `160/160`, `has_reasoning_content = False` em `160/160`, `truncated = 0`.
