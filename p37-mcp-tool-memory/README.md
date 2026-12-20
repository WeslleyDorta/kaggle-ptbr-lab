# P37 — Memória para seleção de ferramentas MCP

Esta versão **substitui** `p37-qwen3.5-2b-tool-selection` como proposta P37, sem apagar nem alterar seu histórico e arquivos. O notebook compara seleção de oito ferramentas fictícias com armadilhas, sem executar ferramentas ou conectar a um servidor MCP real. Os dados são sintéticos e gerados no notebook com seed 37.

São 48 tarefas idênticas em cada condição: sem memória, memória geral e memória por ferramenta. A memória é composta por notas curadas antecipadamente para cada ferramenta, não aprendidas em tempo real. Na condição específica, a nota é selecionada pela ferramenta do gabarito (oráculo), não por uma recuperação autônoma; o pedido não contém rótulo artificial de domínio. As dicas específicas contêm nomes das ferramentas corretas; portanto medem o efeito dessas dicas, não apenas armazenamento de histórico. A memória geral tem conteúdo e tamanho diferentes; diferenças incluem o custo e a informação adicional, não um efeito causal isolado de arquitetura de memória.

Os pares compartilham uma armadilha, com valores diferentes. O erro repetido é a proporção dos pares com falha inicial cujo segundo erro possui a mesma categoria (JSON inválido, ferramenta errada ou argumentos errados), não necessariamente o mesmo valor incorreto. Há acerto de ferramenta, acerto conjunto de ferramenta e argumentos exatos e estimativa de tokens por caracteres/4; a estimativa não usa tokenizador e não deve ser tratada como custo exato. Todas as comparações são descritivas, pequenas e sintéticas.

## Kaggle

Importe esta pasta como notebook privado, com GPU e internet habilitadas. Execute `notebook.ipynb` do início ao fim. Os pins diretos são `transformers==5.3.0` e `accelerate==1.12.0`, instalados com `--no-deps`; o notebook verifica suas dependências diretas presentes na imagem e mantém o PyTorch da imagem Kaggle (versão mínima 2.4). O modelo `Qwen/Qwen3.5-2B` usa a revisão `15852e8c16360a2fea060d615a32b45270f8a8fc` para tokenizer e pesos. As transitivas, a imagem e o ambiente CUDA não são fixados; se faltarem dependências compatíveis, a execução para com erro. Compatibilidade da imagem e inferência GPU não foram verificadas neste ambiente. Decodificação gulosa.

## Smoke CPU isolado

Defina `P37_SMOKE=1` antes de executar o notebook num kernel Python com `nbformat`, `nbclient` e `ipykernel`. O smoke gera as 48 tarefas reais, exercita parser, grading, agregação e as três condições, mas usa respostas **MOCK** identificadas, sem baixar ou importar o modelo. Não são resultados de Qwen. Não há outputs persistidos neste repositório.
