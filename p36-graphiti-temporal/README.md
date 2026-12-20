# P36 — Graphiti e recuperação temporal

Este experimento substitui `p36-hindsight-vector-search`; o histórico anterior foi preservado sem alteração. Os dados são sintéticos e gerados no notebook com seed fixa. Execute `notebook.ipynb` em ambiente com internet; o metadata prepara kernel Kaggle privado, GPU e internet, embora o experimento use CPU.

Compara append-only latest-wins e TF-IDF scikit-learn com validade temporal, apenas **estilo** pgvector: não usa PostgreSQL/pgvector. O teste de Graphiti usa o pacote real e tenta Kuzu embutido em subprocesso sem credenciais, com timeout; se indisponível, registra erro real e não inventa métricas. A inicialização não significa ingestão nem busca. Hindsight não é executado.

As 80 consultas (60 históricas, 20 atuais) não contêm a resposta; o gabarito separado só é usado na avaliação. Métricas: acerto histórico/atual, taxa de fatos vencidos e ausência de resposta. A taxa de fato vencido divide pelo total de consultas e conta tanto respostas futuras (início posterior à pergunta) quanto expiradas (fim anterior ou igual à pergunta); ausências não contam como vencidas. Os dados são pequenos e sintéticos, logo não demonstram desempenho de produção.

Pins diretos: `scikit-learn==1.5.2`, `graphiti-core==0.22.0`, `kuzu==0.11.3`, `httpx==0.28.1`, `nbformat==5.10.4`. O `httpx` é declarado explicitamente porque a versão do Graphiti o importa, mas não o declara como dependência. A execução instala os pacotes; `P36_SKIP_INSTALL=1` permite smoke em venv já preparado.
