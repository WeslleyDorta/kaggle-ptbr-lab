# Gate de revisão independente P36/P37

Veredito: NÃO APROVADO. Os experimentos e sua validação estão incompletos. Este gate cobre somente os diretórios `p36-graphiti-temporal` e `p37-mcp-tool-memory`, no estado identificado pelos hashes abaixo. Não aprova publicação, push ou execução remota.

Base Git: `c5e7ff722b5eb0fd7bd5ebe8e71d98a2247d35f1`. Os dois diretórios estavam não rastreados; o commit não identifica seus conteúdos. Os seis hashes SHA-256 foram verificados antes e depois dos testes pontuais e permaneceram iguais:

| Arquivo relativo a /home/ubuntu/kaggle-lab-work | SHA-256 |
|---|---|
| p36-graphiti-temporal/notebook.ipynb | e1e40e026fd25b1b2b69b2ff7ee9b49542ea415403b8988d504a478f614a2eb4 |
| p36-graphiti-temporal/README.md | d1b56fa7c9ff1abc4c0abed5af64e57d9b8fdc5e0a8f3b908903c1ed059828f4 |
| p36-graphiti-temporal/kernel-metadata.json | fa71f1683dc0bf909dacf10b6a8c1068c646a63cd30651296178255e5fdce8db |
| p37-mcp-tool-memory/notebook.ipynb | 2803935818fb7d39c83b1baf5f1b4cd5c5ab5bbbe93c1d0adb31b30129470faa |
| p37-mcp-tool-memory/README.md | 855349517b111fc3a083a0b122cf1ec937f8dc7bac530f39c6fb1c603aba4709 |
| p37-mcp-tool-memory/kernel-metadata.json | af0d2189c1a074b01766c9744f6b2644a4dbf56469fc0de010ac0e2893758810 |

## Bloqueadores

1. P36 não executa o experimento Graphiti. A célula de tentativa real instancia Kuzu e tenta construir `Graphiti`, sem ingestão, busca ou avaliação. O log de smoke registra erro de credenciais ao construir o cliente padrão; Kuzu inicializou, mas Graphiti não foi inicializado por completo. Não há métrica Graphiti, Hindsight ou pgvector. O notebook declara essas limitações, mas isso não completa a comparação requerida. É necessário executar ingestão e consultas reais com configuração adequada e avaliar contra o mesmo gold, ou reclassificar explicitamente o escopo e obter aceitação para um experimento sem Graphiti.

2. P37 não tem validação real do modelo. O smoke usa respostas mock e pula instalação, importação, carregamento e inferência de Qwen. Não comprova compatibilidade de `transformers==5.3.0`, classe multimodal, template, pesos, CUDA ou memória GPU no kernel de destino. Não existe resultado real para as três condições. Executar o fluxo real completo em ambiente autorizado e registrar versões, condições, erros e resultados antes de aprovar.

3. O dry-run completo de P37 expirou, conforme informado na solicitação; o arquivo `p37-dry-run.log` termina durante downloads de dependências, sem resumo final nem código de saída registrado no próprio arquivo. Portanto a expiração não é independently comprovada pelo log isolado e a resolução completa não está validada. O dry-run direto terminou com `Would install` para os dois pacotes, mas não resolve transitivas; não substitui o completo nem uma instalação real. Repetir a resolução integral com registro de exit code no ambiente alvo.

## Achados de metodologia e corretude

4. P36, célula de dados e célula de recuperação: o filtro TF-IDF usa `start <= when < end`; verificação pontual da implementação real encontrou o evento correto nos três limites de início. O gold é separado das queries e há 60 eventos, 60 consultas históricas e 20 atuais. O cenário é muito fácil: a entidade literal é idêntica no pedido e no documento, há uma propriedade e uma versão válida por entidade. O gold é gerado junto do dataset. O 100% do smoke demonstra o caso sintético, não desempenho geral nem Graphiti. Faltam controles independentes para empates, ausência, múltiplas propriedades, fronteiras de fim e consultas sem identificador exato.

5. P36, célula de métricas: `fato_vencido` conta apenas fim de validade <= consulta; respostas futuras não entram. Reproduzi `latest(queries[0])` com início posterior à consulta, embora a taxa de vencidos reportada seja zero. A definição está documentada e não é erro aritmético, mas zero não significa validade temporal. Acrescentar taxa de resposta futura e/ou validade temporal total, com denominador e ausência definidos.

6. P37, células de catálogo e memória: 48 tarefas, 24 pares e oito ferramentas simuladas são balanceados por domínio; três condições usam as mesmas tarefas. A dica específica usa rótulo de domínio inserido no próprio pedido, identifica univocamente a ferramenta e informa sua resposta; a memória geral possui outro conteúdo e tamanho. A comparação mede o efeito conjunto de dica e informação privilegiada, não recuperação autônoma, aprendizagem online, MCP real ou efeito isolado da arquitetura. README registra esses limites. Para alegações além de dicas curadas, usar recuperação real, controles comparáveis e tarefas independentes; ferramentas não são executadas.

7. P37, célula de agregação: `erro_repetido` compara somente categorias e condiciona o denominador a pares com falha na ordem lógica 0. Como as tarefas são embaralhadas, em teste com a seed do notebook 10 de 24 pares tiveram ordem 1 executada antes da 0. Assim, 'primeira falha' é posição lógica, não necessariamente primeira execução; e mesma categoria não é necessariamente mesmo erro. Não mede correção após feedback, pois as condições não recebem resultados anteriores. Renomear/documentar a ordem lógica ou executar cada par na ordem afirmada, conforme a pergunta de pesquisa.

8. P37, `grade`: ferramenta e dicionário de argumentos são comparados exatamente, como descrito, e JSON inválido é contabilizado. Porém uma chave extra no objeto raiz é aceita: reproduzi `grade` sobre a função da célula com resposta correta e `extra` e obtive `tool_ok=True`, `args_ok=True`. Se o formato prometido exigir objeto estrito, validar as chaves raiz e acrescentar teste; caso contrário documentar que campos extras na raiz são aceitos. `tokens_aprox` é aproximação por caracteres/4, não custo real do tokenizer.

## Evidências e limites

- `/home/ubuntu/logs/p36-smoke/smoke.log`, SHA-256 `e6b5c64ce516c17e847cf545701a491b5be9f3e85a051ad9987168852db75202`: smoke relata 80 consultas, latest histórico 1/3 e atual 1, TF-IDF histórico e atual 1, Graphiti com erro de credenciais. `/home/ubuntu/logs/p36-smoke/smoke.py` executa fontes das células via `exec` no mesmo processo, não em kernel Jupyter; pula instalação quando configurado. `dry-run-combined.log` lista resolução pretendida das dependências P36, não execução Kaggle.
- `/home/ubuntu/.hermes/profiles/techlead/cache/scratch/p37-smoke.log`, SHA-256 `fd7745deaaeb203c66343977db7094e65658b4dd241723ce44c48ed7b71e7b89`: 144 avaliações mock, 48 por condição. O script `p37_smoke.py` usa nbclient em kernel Python isolado com `P37_SMOKE=1`; não é inferência do Qwen. Os logs fornecidos não registram hash de entrada, logo sua correspondência exata aos arquivos atuais não foi provada retrospectivamente.
- `/home/ubuntu/.hermes/profiles/techlead/cache/scratch/p37-dry-run.log`, SHA-256 `c70118094df02d5473b82c02fa6f7e7fa997f6be7f1dbc06cf75d7da926b1e9a`; `p37-dry-run-direct.log`, SHA-256 `47efcb08a3ae9611ad80dbaa33a698ba3e697aaae88a98b09684e03785fd921e`.
- Reexecutei apenas células selecionadas das implementações atuais, em processo local, para limites P36, resposta futura, grading e ordem de pares P37. Não executei a instalação nem Graphiti ou Qwen nessa verificação. Metadados locais declaram kernel privado, GPU e internet; não comprovam configuração ou execução remota. Os notebooks não foram alterados. Não houve push, Kaggle ou SSH.
- O checkpoint `kaggle-p36-p37-build-checkpoint.md` trata dos diretórios anteriores, não destes notebooks substitutos; seus 86,25% não são resultado do P36 atual.

## Harness e pendências

Revisão principal: Hermes Agent, modelo informado pelo runtime `gpt-6.1-terra`, provedor `openai-codex`. Tentativa complementar `claude -p --model Google` terminou por timeout em 75 s, exit 124, com aviso `unrecognized_model`; não retornou revisão aproveitável e não comprova o modelo efetivo por trás da rota. Não houve aprovação cruzada por esse harness. Não foi feita auditoria exaustiva de CVEs ou proveniência transitiva, nem execução de kernel Kaggle, GPU, inferência real ou Graphiti com ingestão e busca. O gate de segurança anterior estava bloqueado por ausência dos arquivos e não equivale a uma auditoria atual.
