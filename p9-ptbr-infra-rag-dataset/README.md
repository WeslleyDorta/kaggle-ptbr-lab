# Dataset P9: corpus de runbooks de infra em PT-BR + perguntas com e sem resposta

30 runbooks sinteticos de infraestrutura em portugues brasileiro (redes, Active Directory, Docker, backup e monitoramento; 6 por dominio, zero PII, nenhum nome real de empresa) e 120 perguntas: 60 respondiveis a partir do corpus (2 por documento, com `gold_doc_id` e `expected_answer`), 30 de topico ausente e 30 de detalhe ausente (tema vizinho, detalhe fora dos documentos).

Arquivos:

- `ptbr_infra_rag_corpus_30.csv` / `.jsonl` — `doc_id`, `domain`, `title`, `text`
- `ptbr_infra_rag_questions_120.csv` / `.jsonl` — `id`, `question_ptbr`, `answerable`, `question_type`, `domain`, `gold_doc_id`, `expected_answer`
- `build_and_validate.py` — gera e valida tudo (balanceamento, gold existente, resposta esperada presente no documento de ouro, sem gold nas nao respondiveis, varredura de PII)

Licenca: CC0-1.0.

## Use na sua IA

Recuperação boa não salva gerador mal calibrado. Meça abstenção falsa e resposta falsa separadas no seu RAG, porque o conserto de cada uma é diferente.
