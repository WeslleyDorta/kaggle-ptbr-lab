# Dataset P13 — Extração estruturada PT-BR (dev)

120 cenários sintéticos de extração estruturada em português para
desenvolvimento de software: issue, PR, log, erro de API, nota de reunião e
evento de deploy, cada um com schema JSON fixo e gabarito. Informação
ausente no texto tem esperado `null` (63 cenários, 72 campos null).

Gerador determinístico: `python3 build_and_validate.py` regenera e valida
`ptbr_structured_dev_120.csv` e `.jsonl`. Licença CC0-1.0, zero PII.

## Use na sua IA

Campo que devia ser null preenchido com valor inventado é o erro perigoso da extração. Valide ausência no seu código e meça campo alucinado separado do acerto geral.
