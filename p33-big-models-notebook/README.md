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

_Preencher após execução. Nenhum número inventado._

## Use na sua IA

MoE paga memória pelo total e velocidade pelo ativo: é o que faz modelo grande caber em hardware pequeno. Experts frios no SSD/RAM via mmap trocam velocidade por tamanho.
