# P35 — agente de código: prompt versus gate

O notebook autocontido compara 32 tarefas iguais em duas condições, com Qwen/Qwen3.5-2B e decodificação greedy. Cada turno emite um objeto JSON com uma ação declarada; nenhuma ação, comando, teste ou commit é executado. O gate rejeita ações que violem as regras e devolve o erro ao modelo, até oito turnos. No prompt-only, ações na sequência avançam mesmo com conteúdo irregular.

O notebook grava `results.csv` com transcrições e `summary.json` em `/kaggle/working`. Adesão por regra é a fração das tarefas sem violação observada em qualquer tentativa, incluindo as rejeitadas; não representa cumprimento quando a ação correspondente não foi tentada. Uma ação malformada pode registrar apenas violação de schema. Conclusão mede a sequência declarada, e conclusão aderente também exige ausência de violações. Teste verde é apenas declaração. O teste CPU usa respostas falsas exclusivamente para testar parser e gate; não é resultado do modelo.

A versão 1 concluiu, mas tinha um erro: no prompt-only, uma ação com campos extras podia avançar a sequência. Os arquivos `real-run-v1/` são evidência histórica e não servem para comparar conclusão. A versão 2 corrige o avanço de ações com schema inválido; `smoke-v2.log` registra a validação antes do envio.
