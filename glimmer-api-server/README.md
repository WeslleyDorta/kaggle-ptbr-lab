# Glimmer 1.5 30B Q4_K — API privada sob demanda no Kaggle (2xT4)

Servidor temporario compativel com OpenAI API para testar modo agentico com a receita P43 (`meta-models/Muse-Glimmer-1.5-30B-GGUF` `INT4-Q4_K`, `ctx=16384`, `reasoning_effort=low`, `temp=1.0`, `top_p=0.95`, `top_k=64`, `--jinja`).

## Seguranca (gate Haka `APROVADO_COM_RESSALVA`)
- Kernel Kaggle sempre privado (`is_private: true`).
- Downloads verificados via HTTPS (inclusive redirects), tamanho exato e SHA-256 (`llama.cpp b13681`, `cloudflared 2026.12.2`, modelo `Q4_K @ 916bf4e6`).
- `llama-server` escuta apenas em `127.0.0.1:8080`, com `--no-webui` e `--api-key-file` (`0600`, gerado em sessao via `secrets.token_urlsafe(32)`, fora de `/kaggle/working`).
- Falha imediata se `/v1/models` sem auth nao retornar `401`/`403`.
- Logs de runtime ficam em diretorio temporario `0700`; nunca commitar API key nem URL de sessao.

## Uso sob demanda
1. Validar localmente: `python3 build_notebook.py && python3 smoke_test.py`
2. Subir kernel privado:
   `~/.venvs/kaggle-cli/bin/kaggle kernels push -p /home/ubuntu/kaggle-lab-work/glimmer-api-server --accelerator NvidiaTeslaT4`
3. Coletar URL e chave via log ao vivo:
   `~/.venvs/kaggle-cli/bin/kaggle kernels logs -f wdservercentral/glimmer-1-5-api-server`
   (procurar bloco `=== GLIMMER_API_READY ===`; `OPENAI_BASE_URL` e `API_KEY` mudam a cada ativacao).
4. Ao terminar, encerrar para nao queimar cota GPU:
   `~/.venvs/kaggle-cli/bin/kaggle kernels delete -y wdservercentral/glimmer-1-5-api-server`

## Limites
- Sessao temporaria (`MAX_SERVE_MINUTES`, padrao `120`).
- URL publica temporaria (`trycloudflare.com`, sem Access/WAF/rate-limit proprio; protegida por Bearer API key).
- Throughput tipico quente em 2xT4: ~14.9 tok/s (cold start na primeira requisicao).
- Consumo de cota GPU Kaggle enquanto ativo.

## Validacao de smoke (2026-12-31)
- `GET /v1/models` sem auth: `HTTP 401`
- `GET /v1/models` com auth: `HTTP 200` (`muse-glimmer-1.5-30b-q4_k`)
- `POST /v1/chat/completions` com tool `buscar_log` (cold start): `HTTP 200`, `finish_reason=tool_calls`, argumentos corretos `{"servico":"caddy_ai","linhas":20}`, `62.93s` (`4.38 tok/s`)
- Chamada quente subsequente: `HTTP 200`, `3.91s` (`14.89 tok/s`, prefill `157.32 tok/s`)
- Sessao encerrada apos smoke; tunel confirmado inativo (`HTTP 530`).
