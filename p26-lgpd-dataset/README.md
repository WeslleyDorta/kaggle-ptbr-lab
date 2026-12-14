# P26 — Dataset: 120 documentos sintéticos para redação LGPD

`wdservercentral/ptbr-lgpd-redaction-120` (CSV + JSONL, mesmos 120 docs):
40 contratos, 40 atendimentos, 40 prontuários fictícios em PT-BR, com
780 entidades fictícias (nome/CPF/CNPJ/endereço/PIX/processo), campos
úteis não sensíveis e quasi-identificadores de contexto por documento.

Zero PII real por construção: nomes/empresas/ruas/cidades inventados,
CPF/CNPJ com dígito verificador inválido, PIX `@exemplo.invalid`/DDD
00/UUID aleatório, processo com tribunal 99 inexistente, CEP `00000-xxx`.
Gerador determinístico em `build_and_validate.py` (seed 26), com asserts
dessas garantias. Publicado no Kaggle (CC0-1.0) em 2026-12-14.

## Use na sua IA

Redija dado sensível localmente antes de qualquer chamada externa e meça vazamento residual e sobre-redação juntos. Lab na fila, use o desenho como molde de avaliação.
