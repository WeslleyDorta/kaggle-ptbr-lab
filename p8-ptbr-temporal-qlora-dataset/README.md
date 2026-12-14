# Dataset P8 — treino QLoRA temporal PT-BR (3.000)

Exemplos sintéticos PT-BR para ensinar resolução de expressões temporais contra uma data de referência, no schema do P5/P6 (`event`, `date` ISO, `ambiguous`). 3.000 de treino + 200 held-out disjuntos + `p6_external_test.jsonl` (casos pareados do P6, teste externo). Gerador determinístico em `build_and_validate.py` (seed 20261211), zero PII. Convenções de resolução no README principal do P8.

## Use na sua IA

Fine-tuning sintético ensina formato e resolução que prompt não ensina. Gere exemplos do seu domínio, treine QLoRA pequeno e meça fora da distribuição antes de confiar.
