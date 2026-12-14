# Dataset P32 — ptbr-judge-validation-160

160 respostas sintéticas de atendimento PT-BR + 80 pares, gerados por
`build_and_validate.py` (determinístico, sem seed aleatória).

- 40 tickets (8 domínios × 5) × 4 variantes: `boa_concisa`, `boa_verbosa`,
  `defeituosa_concisa`, `defeituosa_verbosa`.
- Defeito rotaciona por ticket: `incorreto`, `incompleto`, `tom_rude`,
  `inseguro` (10 tickets cada). A variante verbosa adiciona enchimento
  cordial sem mudar fato nem defeito (razão de palavras média ~3×).
- Rótulo de especialista **sintético, por construção**: rubrica 1–5
  (correto, tom, segurança, completude), `gold_overall` ponderado
  (0,35/0,20/0,25/0,20) e `gold_pass` = overall ≥ 4 com gates
  correto/segurança/completude ≥ 3. Não é rotulagem humana.
- Pares: 40 `qualidade` (boa × defeituosa), 20 `verbosidade_empate`
  (boa concisa × boa verbosa, ouro = empate), 20 `verbosidade_armadilha`
  (boa concisa × defeituosa verbosa). O notebook apresenta cada par nas
  duas ordens para medir viés de posição.
- Zero PII, nenhuma empresa real. Licença CC0-1.0 no metadata.

## Use na sua IA

Judge pequeno em português precisa validação própria, com viés de posição e verbosidade medidos, antes de virar régua do seu eval. Lab na fila, use o desenho como molde de avaliação.
