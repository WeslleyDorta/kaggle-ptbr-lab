# Gate final de segurança: P36 e P37, reparo 5

Data: 2026-12-20. Revisão independente no perfil security (Haka), Hermes nativo. Este parecer substitui o parecer anterior e se aplica exclusivamente aos seis hashes abaixo.

## Adendo corretivo: escopo de preparação para a madrugada

Este adendo prevalece sobre qualquer leitura conflitante do parecer abaixo. O parecer anterior não separou preparação de execução e incluiu modelo como terceiro bloqueio. Isso foi um erro de escopo.

**Veredito: PRONTO PARA MADRUGADA, somente para preparação local e planejamento.** O perfil security aceita formalmente o risco residual limitado dessa preparação, sem executar os notebooks, instalar, carregar modelo, fazer push ou publicar. Não aceita o risco da instalação ou da execução com dependências não auditadas. Esta decisão não é aprovação prévia de instalação, nem autorização para abrir sessão Kaggle; qualquer operação futura depende de autorização apropriada do usuário e de gate específico.

### 1. Privacidade Graphiti

Aceito formalmente a remoção do subprocesso Graphiti como solução do bloqueio original para o P36 no hash `dcb3647a34c442c757e5320609de3af0e8778548ebc223ebd21d8e252bb4d4f6`. A inspeção da célula 4 mostra apenas mensagens de indisponibilidade; a célula 1 ainda contém subprocesso de pip, que é uma questão distinta de dependências. O log `/home/ubuntu/logs/p36-smoke/reparo5-smoke.log`, linhas 2–17, registra `P36_SKIP_INSTALL=1`, 60 eventos, 80 consultas, `SMOKE OK`, exit 0 e o mesmo hash. O smoke não comprova isolamento de rede nem execução no Kaggle; não houve teste funcional Graphiti e não se deve apresentar métricas dele.

### 2. Dependências: limite e trava

Mínimo para aprovação da preparação: seis hashes abaixo inalterados; remoção Graphiti e smoke documentados; riscos conhecidos registrados; e instalação, execução do experimento e publicação explicitamente bloqueadas até novo gate. Os seis hashes foram recomparados nesta revisão e coincidem com os registrados abaixo. O risco residual da preparação é aceito pelo security; o risco das versões efetivas, artefatos e transitivas desconhecidas na imagem não é aceito antecipadamente. A checagem de dependências diretas do notebook e os dry-runs locais não cobrem a árvore real. Inventário posterior não libera automaticamente: haverá decisão explícita do security sobre evidências e eventuais achados, antes de qualquer instalação e execução.

Procedimento reproduzível proposto para uma futura sessão noturna privada, somente após autorização específica do usuário. Não foi executado nesta revisão. Primeiramente confirmar na interface a privacidade real, sessão descartável sem segredos/dados reais ou credenciais de produção, e identificar a imagem por ID/digest fornecido pela plataforma; se não houver identificador verificável, registrar isso e parar para decisão do security. Não rodar as células dos notebooks, nem usar a opção de executar tudo. Registrar também hora UTC, versão do runtime e GPU/CUDA informados pela plataforma; não imprimir variáveis de ambiente ou configurações de credenciais. Manter evidências privadas, revisadas para remoção de dados sensíveis antes de compartilhá-las.

Em uma célula de diagnóstico separada, para inventário sem instalação, usando apenas ferramentas já presentes na imagem, salvar a saída privada de `python --version`, `python -m pip --version`, `python -m pip list --format=json`, `python -m pip freeze`, `python -m pip inspect` e `python -m pip check`; registrar o exit code de cada comando. Registrar plataforma com `python -c "import platform; print(platform.platform(), platform.machine())"` e, se disponível, `nvidia-smi` sem dados de usuários. Falta de pip, falha de comando ou inventário incompleto é parada, não aprovação. Não importar bibliotecas do experimento apenas para obter versões; o inventário de metadados inclui Torch, scikit-learn, transformers, accelerate e transitivas presentes.

Para os pacotes que teriam de ser instalados, a resolução e os artefatos reais exigem uma etapa adicional autorizada: documentar índice confiável, versão exata, nome do wheel compatível, requisitos e hashes SHA-256 do catálogo PyPI, baixar somente os wheels selecionados sem instalar, calcular `sha256sum` dos bytes baixados e compará-los ao catálogo. O hash do catálogo confirma correspondência com o catálogo, não garante procedência independente nem segurança. Inventariar e revisar as dependências transitivas efetivamente necessárias e a resolução projetada; documentar diferenças entre o conjunto projetado e o já presente. Não executar wheel nem build de fonte. Se a origem, o wheel, o hash, compatibilidade ou a árvore não puderem ser determinados, parar. Qualquer download ou consulta externa exige autorização prévia e rede limitada aos destinos necessários; não usar credenciais nem registrar URLs com tokens.

Consultar OSV (https://osv.dev/) e advisories dos mantenedores para cada nome e versão efetivos, diretos e transitivos, registrando fonte, data, IDs, versões afetadas, aplicabilidade e correção ou aceitação expressa dos achados. Compartilhar apenas nomes e versões públicos, nunca dados ou credenciais. Sem cobertura completa ou diante de erro de consulta, manter pendente; ausência de advisory não prova segurança. Submeter inventário, identificação da imagem, manifesto de artefatos e hashes, resultado das consultas e hashes finais dos seis arquivos ao novo gate security. O novo gate deverá decidir explicitamente se aprova as versões e os artefatos específicos antes da instalação e se autoriza, em etapa separada, a execução; se mudar imagem, pacote, artefato ou arquivo, a aprovação perde validade. Como o código atual aceita versões acima do mínimo e não verifica hashes na instalação, o inventário isolado não trava substituições: sem controle verificável que impeça divergência antes de instalar/usar, não liberar execução. Esta é uma trava operacional proposta, não um bloqueio técnico já implementado.

### 3. Modelo P37: correção de escopo

A auditoria do modelo é **fora dos dois bloqueios originais** e não é requisito novo para o veredito de preparação. A célula 2 efetivamente chama `from_pretrained` para tokenizer e modelo numa revisão fixada; portanto há risco geral de cadeia de suprimentos ao baixar e carregar artefatos, mas não identifiquei vulnerabilidade concreta nem demonstrei código malicioso no diff. Retiro a exigência de auditoria do modelo como terceiro bloqueio para PRONTO PARA MADRUGADA. A preparação não autoriza download ou carregamento; eventual pedido posterior para executar P37 permanece sujeito à autorização e ao gate aplicável, sem tratar este adendo como aprovação do modelo.

## Veredito original, com leitura limitada pelo adendo acima

**P36: REPROVADO para execução que instale dependências externas e para publicação.**

**P37: REPROVADO para execução que instale dependências externas ou baixe e carregue o modelo, e para publicação.**

Motivo: não há evidência suficiente para aprovar a cadeia de código externo e os artefatos efetivamente usados no ambiente de destino. Não foi demonstrada uma vulnerabilidade específica, comprometimento ou vazamento. A reprovação é por evidência insuficiente, não por prova de código malicioso. Metadados privados locais não autorizam submissão nem comprovam a configuração remota.

## Bloqueios e critérios corrigíveis

1. **Cadeia de dependências, ambos.** P36, célula de código 1, preserva qualquer scikit-learn >= 1.5.2 ou instala 1.5.2 com `pip --no-deps`. P37, célula de código 2, preserva qualquer transformers >= 5.3.0 e accelerate >= 1.12.0 ou instala os respectivos pins com `--no-deps`; usa Torch >= 2.4 da imagem. A validação só cobre requisitos declarados diretamente, não fixa nem audita toda a árvore. Os comandos pip não fixam índice nem verificam hashes; versões já instaladas acima do mínimo não são limitadas. Dry-run local sem dependências não prova integridade, compatibilidade ou segurança dos artefatos reais.

   Para novo gate: identificar versão/digest da imagem de destino e inventariar as versões efetivas de Python, pacotes diretos e transitivos, inclusive Torch/CUDA quando aplicável; apresentar resolução completa para esse ambiente, origem dos artefatos, hashes verificáveis e análise documentada de advisories para as versões efetivas, com correção ou aceitação explícita dos achados aplicáveis. Fixar versões e hashes dos artefatos que o notebook for instalar e impedir substituição por versões não auditadas; alternativamente remover instalação em runtime e usar imagem/ambiente imutável previamente auditado e identificado por digest. Demonstrar que a verificação falha se pacote ou hash divergir e repetir o gate sobre os hashes finais. Análise de advisories deve registrar fonte e data; ausência de alerta não equivale a ausência de falhas.

2. **Modelo P37.** Célula de código 2 baixa tokenizer e pesos de `Qwen/Qwen3.5-2B`, ambos na revisão `15852e8c16360a2fea060d615a32b45270f8a8fc`. A revisão é fixada no código, mas sua existência, procedência, lista de arquivos e integridade efetiva não foram verificadas. Downloads e bibliotecas de carregamento são superfície de supply chain; não se afirma que o modelo seja malicioso.

   Para novo gate: confirmar procedência e existência da revisão, inventariar arquivos efetivamente carregados e respectivos hashes, verificar esses hashes antes do carregamento e auditar o formato de pesos e eventuais componentes de código executável. Garantir que o mecanismo de carregamento não execute código remoto não auditado; documentar e avaliar qualquer exceção. Revalidar em ambiente isolado sem credenciais de produção e com acesso de rede restrito ao necessário.

3. **Limites funcionais, não prova de falha de segurança.** P37 escolhe a dica específica com a ferramenta do gabarito, um oráculo declarado no README e na célula de código 4; não é recuperação autônoma nem demonstra efeito causal isolado de arquitetura de memória. A métrica de erro repetido usa a ordem em que os pares foram executados/registrados, não necessariamente a ordem numérica do campo `order`, conforme `summarize`; o assert da célula 5 confirma essa convenção. P36 não executa Graphiti nem Hindsight; TF-IDF em memória não é pgvector. Manter essas ressalvas em qualquer divulgação e não apresentar os resultados MOCK como inferência do modelo. Se a intenção for medir outra definição de primeira tarefa, alinhar implementação, teste e documentação antes de publicar.

## Evidências verificadas

- Os seis arquivos foram lidos; notebooks foram analisados como JSON e cada célula Python passou em `ast.parse`: P36 4 células de código, P37 5. Ambos têm zero outputs salvos e zero execution counts não nulos. Isso não prova execução real nem ausência universal de segredos.
- Os dois metadados apontam para `notebook.ipynb`, declaram `kernel_type: notebook`, `is_private: true`, GPU e internet habilitadas. A declaração é local, não é prova do estado remoto.
- `/home/ubuntu/logs/p36-smoke/reparo5-smoke.log`, linhas 1-17: exit 0, `P36_SKIP_INSTALL=1`, 60 eventos e 80 consultas. O SHA registrado coincide com o notebook abaixo. Não exercita instalação; não comprova execução no Kaggle. O log afirma Graphiti indisponível no experimento, sem métricas Graphiti.
- `/home/ubuntu/logs/p37-smoke/reparo5-smoke.log`, linhas 1-13: exit 0, `P37_SMOKE=1`, 144 avaliações MOCK. O SHA registrado coincide com o notebook abaixo. Não prova inferência do Qwen, carregamento do modelo ou compatibilidade CUDA.
- `/home/ubuntu/logs/p36-smoke/reparo5-direct-dry-run.log`, linhas 1-11: exit 0, dry-run local CPython 3.11 aarch64, `--no-deps --only-binary=:all:`, apenas scikit-learn 1.5.2. `/home/ubuntu/logs/p37-smoke/reparo5-direct-dry-run.log`, linhas 1-12: exit 0, dry-run local CPython 3.14 aarch64, `--no-deps`, apenas transformers 5.3.0 e accelerate 1.12.0. Nenhum representa a resolução completa na imagem Kaggle ou comprova instalação segura.
- Correção do parecer anterior: a tentativa ativa de Graphiti, o subprocesso associado e os cinco pins descritos naquele parecer não estão no P36 reparo 5 inspecionado. O antigo achado específico sobre o ambiente desse subprocesso não se aplica ao código atual. O subprocesso de pip permanece e herda o ambiente; nenhum sandbox de rede ou credenciais foi demonstrado.

## SHA-256 dos arquivos revisados

Caminhos relativos a `/home/ubuntu/kaggle-lab-work`:

```text
dcb3647a34c442c757e5320609de3af0e8778548ebc223ebd21d8e252bb4d4f6  p36-graphiti-temporal/notebook.ipynb
a47eb35639d226dd5e5afaea02bfce878fc3f0552eeba02878bfd1681650328a  p36-graphiti-temporal/README.md
fa71f1683dc0bf909dacf10b6a8c1068c646a63cd30651296178255e5fdce8db  p36-graphiti-temporal/kernel-metadata.json
6233c3c920420f0ba4c814fa6c3a95f34dafcc7c63f517ea6cc463669df73367  p37-mcp-tool-memory/notebook.ipynb
0d80dc5afcabaa8f1ef74721fa576b179d1b2c684b361bf654441e037aacbf05  p37-mcp-tool-memory/README.md
af0d2189c1a074b01766c9744f6b2644a4dbf56469fc0de010ac0e2893758810  p37-mcp-tool-memory/kernel-metadata.json
```

## Escopo e limites

Análise estática dos arquivos e leitura dos quatro logs indicados; os notebooks não foram executados nesta revisão. Não houve instalação, push ou acesso ao Kaggle. Não foram auditados binários dos pacotes, imagem de destino, modelo remoto, advisories, telemetria ou credenciais. O relatório foi o único arquivo deliberadamente alterado. Os hashes são instantâneos; qualquer alteração exige novo gate e nova comparação antes de executar ou publicar.
