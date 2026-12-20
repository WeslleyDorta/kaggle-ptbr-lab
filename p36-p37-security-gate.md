# Gate final independente: P36 e P37

Data: 2026-12-20. Este parecer substitui o gate anterior, referente a hashes e versões anteriores. Perfil: security (Haka). Harness: Hermes Agent nativo, revisão manual assistida por ferramentas locais; não foi executado Claude CLI/Google_High. Modelo/provedor informado pelo runtime: gpt-6.1-terra / openai-codex, sem atestação independente.

## Veredito

NÃO APROVADO para execução automática de madrugada ou publicação. Há lacunas na aprovação da cadeia de dependências. P36 tem ressalva de privacidade na tentativa Graphiti. Isso não comprova comprometimento. A indisponibilidade de GPU e Graphiti real não é bloqueio exigido neste escopo; são limites de validação. [EV-01 a EV-07]

## Achados e condições de liberação

1. P37, correção do parecer: o bloqueio funcional anterior foi retirado. O requisito é a ordem de execução, não a ordem lógica do campo `order`. O loop percorre `tasks` embaralhadas sequencialmente, `results.append` registra essa sequência e `summarize` preserva a ordem ao agrupar cada par; `p[0]` e `p[1]` representam, portanto, a primeira e a segunda execução do par. O assert com `order` 1 sem erro seguido de `order` 0 com erro e zero falhas iniciais é coerente com esse requisito. A reconstrução de 10 pares [1, 0] não demonstra defeito. Esta conclusão é estática, não valida inferência real. [EV-02, EV-05]

2. Dependências, bloqueio de aprovação de supply chain: P36 instala cinco pins diretos, sem lock de transitivas nem verificação de hashes dos artefatos. P37 instala transformers 5.3.0 e accelerate 1.12.0 com `--no-deps`, verifica requisitos diretos declarados e depende da imagem para o restante, incluindo Torch >= 2.4. Não há prova neste gate de análise das versões resolvidas completas, advisories e procedência dos artefatos para o ambiente-alvo. Dry-run não é auditoria de pacotes. Antes de liberar execução que instale código externo, realizar gate de supply chain para versões e artefatos efetivos, com transitivas e compatibilidade da imagem; fixar e verificar hashes quando aplicável. Não se afirma vulnerabilidade específica sem prova. [EV-01, EV-02, EV-06]

3. P36, privacidade: o subprocesso copia o ambiente inteiro e remove somente prefixos selecionados; preserva outras variáveis, HOME, arquivos, configuração e acesso de rede. `DO_NOT_TRACK=1` é intenção, não prova de ausência de telemetria. O timeout não é sandbox. Portanto as declarações de isolamento e ausência total de credenciais/endpoints são mais amplas que a garantia do código. Usar ambiente mínimo explicitamente permitido, sem credenciais nem diretórios sensíveis, e controle de rede no ambiente de execução; revisar telemetria antes de uso. Não houve comprovação de vazamento neste escopo. [EV-01]

## Evidências e limites

[EV-01] P36 `notebook.ipynb`, células 1 a 4, linhas físicas JSON 20-22 e 141-157: pins, instalação automática e tentativa de Graphiti. Dados gerados de 20 entidades `contaNNN`, três cores e quatro datas; 60 eventos e 80 consultas. Não há entrada de dados de usuário no código inspecionado. Fatos e valores são construídos por literais e seed; isso não prova que um identificador sintético jamais coincida com dado real. TF-IDF em memória não é pgvector; Hindsight não é executado.

[EV-02] P37 `notebook.ipynb`, linhas físicas JSON 99, 123, 185, 195-196 e 203: 48 tarefas a partir de oito ferramentas e valores literais, sem execução das ferramentas, 144 avaliações em três condições. Dica específica usa a ferramenta do gabarito como oráculo, não recuperação autônoma. O modelo e tokenizer indicam a mesma revisão fixa `15852e8c16360a2fea060d615a32b45270f8a8fc`; a existência e integridade remotas dessa revisão não foram verificadas. PyTorch, CUDA e transitivas não são fixados. Nenhum dado real foi identificado no gerador inspecionado, sem extrapolar para conteúdo externo.

[EV-03] Os dois `kernel-metadata.json` declaram `is_private: true`, internet e GPU habilitadas e apontam para `notebook.ipynb` existente nas respectivas pastas. Declaração local não prova visibilidade real em Kaggle. Ambos os notebooks têm zero outputs salvos e `execution_count` nulo; JSON foi lido e cada célula Python passou em `ast.parse` sem execução. Isso não demonstra execução no ambiente-alvo nem ausência universal de segredos.

[EV-04] `/home/ubuntu/logs/p36-smoke/reparo3-smoke.log`: saída 0; 60 eventos, 80 consultas, testes locais TF-IDF/latest; Kuzu inicializou e Graphiti falhou por ausência de credencial. Sem ingestão, busca ou métrica Graphiti. O SHA do notebook no log coincide com EV-07. `/home/ubuntu/logs/p36-smoke/smoke.py` mostra execução de células no mesmo processo Python; não comprova sandbox de segurança. A configuração efetiva P36_SKIP_INSTALL do processo original não está comprovada pelo log analisado.

[EV-05] `/home/ubuntu/logs/p37-smoke/reparo4-smoke.log`: saída 0; 144 avaliações MOCK, sem resultado de modelo. O hash registrado coincide com EV-07. O log chama o kernel de isolado, mas não demonstra isolamento de sistema ou rede. A análise estática da agregação é coerente com a ordem de execução; o smoke não valida inferência real.

[EV-06] P36 `dry-run-combined.log` resolve os cinco pins em ambiente local CPython 3.11 aarch64 e lista transitivas, incluindo openai e posthog; `dry-run.log` anterior reutiliza pacotes da venv. P37 `reparo3-direct-dry-run.log` lista somente dois pacotes diretos; `reparo3-nontorch-transitive-dry-run.log` lista resolução local CPython 3.12 aarch64 excluindo Torch, não a imagem Kaggle. O `p37-dry-run.log` anterior termina em downloads CUDA sem resultado final observado; não tratá-lo como sucesso. Dry-runs não comprovam lock, execução ou compatibilidade no destino e resoluções locais não são necessariamente as futuras.

[EV-07] SHA-256 dos seis arquivos, relativo a `/home/ubuntu/kaggle-lab-work`:

```text
9d1ba927f8e0d37c5615bb475d832b15c346ebf242d093a353712ced0d3604e5  p36-graphiti-temporal/README.md
fa71f1683dc0bf909dacf10b6a8c1068c646a63cd30651296178255e5fdce8db  p36-graphiti-temporal/kernel-metadata.json
87adc5706bdef1577eaaad61d46475dbdd1245177b01b6b60eeef2c6b0463621  p36-graphiti-temporal/notebook.ipynb
827fa44d5eeb0a2235c8d435fcecd920223472d8fb39022563a9932e20657fc7  p37-mcp-tool-memory/README.md
af0d2189c1a074b01766c9744f6b2644a4dbf56469fc0de010ac0e2893758810  p37-mcp-tool-memory/kernel-metadata.json
d386f53865762c651cc68267bd11fee5266c7d55f6671a2ce15e427e949021fe  p37-mcp-tool-memory/notebook.ipynb
```

Hashes iguais nos dois snapshots de 09:28:57 e 09:29:05 UTC não provam estabilidade entre eles ou depois. Revalidar hashes e achados após qualquer mudança antes de liberar. A inspeção foi estática e limitada aos seis arquivos e logs indicados; não foi executado Kaggle, push, instalação ou célula dos notebooks nesta revisão. Não foram auditados pacotes binários, telemetria efetiva, imagem Kaggle, credenciais do ambiente ou estado remoto. Este relatório é o único arquivo deliberadamente alterado pela revisão.
