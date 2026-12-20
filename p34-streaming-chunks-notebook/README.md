# P34 — PII sintética em streaming

O notebook autocontido `p34_streaming.ipynb` gera 50 casos determinísticos e solicita ao Qwen/Qwen3.5-2B que repita cada texto. Os mesmos chunks do `TextIteratorStreamer` passam, durante a geração, por três condições: sem redação, regex em cada chunk e regex com cauda de 80 caracteres. O último filtro tem limite para padrões longos e não é uma proteção geral de PII.

A versão 2 do kernel privado `wdservercentral/p34-streaming-chunks-real` concluiu no Kaggle. Os resultados estão em `real-run-v2/summary.json` e `real-run-v2/results.csv`; o smoke CPU e a validação de formato estão em `smoke-v2-output.txt`. `real-run-v1/` registra a execução anterior, na qual os filtros eram aplicados depois da geração e o buffer era integral; não representa o método da versão 2.

A métrica compara literalmente o valor sintético esperado. Um valor dividido entre chunks pode ter `pii_chunk` falso e `pii_final` verdadeiro. Ela não identifica todas as variantes possíveis nem demonstra segurança para dados reais. As respostas geradas no experimento foram curtas: o buffer emitiu um chunk por resposta; a emissão incremental com entrada mais longa foi exercitada no smoke, não demonstrada nesses resultados do modelo.

PIIMiddleware não foi executado: Haka não aprovou a árvore de dependências. O notebook registra a resolução via pip dry-run de `langchain==1.7.0`, sem instalação. Os resultados não comparam LangChain com as outras condições.
