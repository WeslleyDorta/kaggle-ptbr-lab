# Dataset P30 — Extração de documento PT-BR (120 documentos)

30 nota fiscal + 30 boleto + 30 contrato + 30 laudo fictício, sintéticos,
zero dado real. Cada documento: schema de 8 campos não sensíveis,
2 campos esperados `null` e 3–6 campos sensíveis fictícios fora do schema
(identificadores em padrão-placeholder inválido) que não devem sair no
JSON extraído. Gerador determinístico em `build_and_validate.py`
(seed fixa). P30 do kaggle-ptbr-lab.

## Use na sua IA

Extração de documento com campo sensível precisa medir campo inventado e vazamento no JSON separados. Lab na fila, use o desenho como molde de avaliação.
