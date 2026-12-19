# P33 — Modelos grandes nas 2xT4 + offload SSD/RAM

Pergunta: modelo grande (MoE/denso) cabe nas duas T4 do Kaggle somadas, e o que a técnica de experts sob demanda (mmap do SSD + experts na CPU/RAM) entrega num 120B?

Método: mesma bateria PT-BR de 60 tarefas (subset estratificado do P21: tool 20, extração 16, memória 12, code_choice 12), JSON canônico, greedy. GGUF via llama.cpp, split entre 2 T4.

| Modelo | Tipo | Arquivo | Licença |
|---|---|---:|---|
| Qwen3.5-2B Q4_K_M | baseline | 1,28 GB | Apache-2.0 |
| gpt-oss-20b MXFP4 | MoE 20B/3,6B ativos | 12,11 GB | Apache-2.0 |
| Qwen3.5-35B-A3B Q4_K_M | MoE 35B/~3B ativos | 22,02 GB | Apache-2.0 |
| Gemma 4 31B Q4_K_M | denso 31B | 18,32 GB | Apache-2.0 |
| gpt-oss-120b MXFP4 | MoE 120B/5,1B ativos, mmap SSD + experts CPU | 63,39 GB | Apache-2.0 |

## Resultados

Bateria de 60 tarefas (120b: subset de 20). Baseline e Gemma da v2; gpt-oss-20b e Qwen35 da v3 (na v2 os dois truncaram a saída e os números saíram inválidos — corrigido com no_think/parse do canal final).

| Modelo | Acerto | tool | extração | memória | code_choice | JSON válido | tok/s | latência média |
|---|---:|---:|---:|---:|---:|---:|---:|---:|
| Qwen3.5-2B (baseline) | 0,7333 | 0,95 | 0,4375 | 0,9167 | 0,5833 | 1,0 | 5,2 | 4,3 s |
| gpt-oss-20b MXFP4 | **0,9667** | 1,0 | 0,875 | 1,0 | 1,0 | 1,0 | 4,53 | 21,0 s |
| Qwen3.5-35B-A3B Q4 | 0,9167 | 0,85 | 0,875 | 1,0 | 1,0 | 1,0 | 4,39 | 113,5 s |
| Gemma 4 31B Q4 (denso) | 0,95 | 1,0 | 0,8125 | 1,0 | 1,0 | 1,0 | 0,52 | 40,1 s |
| gpt-oss-120b MXFP4 | não rodou (v3 e v4) | — | — | — | — | — | — | — |

Leitura: os três grandes cabem nas 2xT4 somadas e sobem de 0,73 para 0,92–0,97; extração é o tipo mais fraco em todos. Velocidade não segue o tamanho: o denso 31B gera a 0,52 tok/s (split entre GPUs cobra caro), enquanto os MoE ficam em ~4,4–4,5 tok/s — mas a latência média do Qwen35 (113 s/tarefa) mostra que ele gasta muito mais tokens por resposta.

120b: na v3 o kernel morreu ~20 min depois de iniciar o modelo (provável OOM de RAM). O llama-cpp-python não expõe `n_cpu_moe`, então não há offload de experts de verdade — só 12 camadas na GPU e o resto via mmap/CPU. A v4 rodou só o 120b, com ctx 2048, max_tokens 512 e checkpoint por tarefa, e morreu do mesmo jeito: ~20 min depois de iniciar o carregamento, sem completar nenhuma tarefa. Fechando o P33 com esse achado: nesse setup (2xT4 do Kaggle + llama-cpp-python sem `n_cpu_moe`), o 120b de 63 GB não cabe — o limite não é a VRAM somada, é a RAM/offload de experts que a biblioteca não expõe.

## Use na sua IA

MoE paga memória pelo total e velocidade pelo ativo: é o que faz modelo grande caber em hardware pequeno. Experts frios no SSD/RAM via mmap trocam velocidade por tamanho.
