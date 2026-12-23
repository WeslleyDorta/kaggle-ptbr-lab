# P36 — Graphiti e recuperação temporal

Este experimento substitui `p36-hindsight-vector-search`; o histórico anterior foi preservado sem alteração. Os dados são sintéticos e gerados no notebook com seed fixa. Execute `notebook.ipynb` sem internet (`enable_internet: false`); o metadata prepara kernel Kaggle privado, GPU e sem internet, embora o experimento use CPU.

Compara append-only latest-wins e TF-IDF scikit-learn com validade temporal, apenas estilo pgvector: não usa PostgreSQL/pgvector. Graphiti está indisponível neste experimento: no smoke anterior, graphiti-core 0.22.0 inicializou Kuzu e falhou com “Missing credentials” ao construir o cliente. Não houve ingestão, busca ou métricas Graphiti. Isso não demonstra indisponibilidade universal. Hindsight não é executado.

As 80 consultas (60 históricas, 20 atuais) não contêm a resposta; o gabarito separado só é usado na avaliação. Métricas: acerto histórico/atual, taxa de fatos vencidos e ausência de resposta. A taxa de fato vencido divide pelo total de consultas e conta tanto respostas futuras (início posterior à pergunta) quanto expiradas (fim anterior ou igual à pergunta); ausências não contam como vencidas. Os dados são pequenos e sintéticos, logo não demonstram desempenho de produção.

Dependência direta (sem instalação em runtime): exige exatamente `scikit-learn==1.6.1`, conforme inventário coletado no Kaggle (`wdservercentral/inv-invent-rio-do-ambiente-p36-e-p37`: Python 3.13.16, `scikit-learn==1.6.1`, `numpy==2.1.3`). Qualquer ausência ou divergência interrompe a execução com `RuntimeError` antes do experimento. Não há `pip install` no notebook.

Dry-run local (CPython 3.11, Linux aarch64): `/home/ubuntu/logs/p36-smoke/venv/bin/python -m pip install --dry-run --ignore-installed --only-binary=:all: --no-deps --index-url https://pypi.org/simple scikit-learn==1.5.2`. Resultado: `Would install scikit-learn-1.5.2`, saída 0. Não representa a imagem Kaggle.

Risco residual: numpy, scipy, joblib, threadpoolctl e outras dependências transitivas dependem da imagem; não há lock, auditoria completa, conferência de hashes nem avaliação de advisories dos artefatos efetivos. A validação de requisitos diretos não audita toda a árvore. A imagem Kaggle não foi inspecionada. A decisão de segurança cabe ao gate Haka antes da execução.
