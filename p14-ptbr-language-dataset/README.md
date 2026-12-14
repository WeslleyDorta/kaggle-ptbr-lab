# P14 dataset — ablação de idioma PT-BR/EN (200 cenários pareados)

Gerado por `build_and_validate.py` (determinístico, zero PII). 100 cenários
de memória de agente + 100 de tool calling, cada um com contexto e pergunta
em PT-BR e em inglês emitidos pelo mesmo template. Gold canônico em
`gold_json`, idêntico nas duas línguas.

## Use na sua IA

Guarde a memória interna no idioma que for conveniente e fale com o usuário em PT-BR. Traduzir a memória não perdeu acerto aqui, o português cobrou em token.
