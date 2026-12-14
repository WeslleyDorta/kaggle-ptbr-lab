# Dataset P31 — 150 transcrições sujas de voz PT-BR

Gerado por `build_and_validate.py` (determinístico, zero PII, ferramentas
fictícias). CSV + JSONL com transcrição suja, intenção limpa, decisão
esperada (`executar`/`confirmar`), ferramenta, argumentos essenciais,
risco, tipos de ruído e motivos de ambiguidade/perigo.
Estratos: 75 executar seguro claro, 30 confirmar perigoso claro,
45 confirmar ambíguo.

## Use na sua IA

Transcrição de áudio suja virando ação é risco real no atendimento brasileiro. Confirme antes de executar quando a transcrição estiver incerta. Lab na fila, use o desenho como molde de avaliação.
