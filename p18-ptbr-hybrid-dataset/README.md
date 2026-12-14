# Dataset P18 — PT-BR Code Docs Hybrid Search

60 chunks sintéticos em PT-BR de documentação de uma API fictícia (LojaAPI)
e seu SDK: endpoints REST, funções de SDK, configuração e erros, em 6 áreas,
com documentos irmãos parecidos de propósito. 100 perguntas PT-BR com gold
único: direct 30, paraphrase 30, identifier_exact 25, ambiguous 15.

Arquivos: `ptbr_code_docs_corpus_60.csv/.jsonl` e
`ptbr_code_docs_questions_100.csv/.jsonl`. Gerado e validado por
`build_and_validate.py` (determinístico, zero PII, nenhuma empresa real).
Licença CC0-1.0. P18 do kaggle-ptbr-lab.

## Use na sua IA

Em documentação de API, denso ganhou no geral, BM25 continuou forte em identificador exato e fraco em paráfrase. Combine pelo tipo de pergunta que o seu usuário faz.
