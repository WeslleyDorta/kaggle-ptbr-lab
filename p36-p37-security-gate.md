# Gate de segurança P36/P37

Data: 2026-12-20, snapshots às 06:10:08 e 06:10:32 -03:00.

Veredito: NÃO APROVADO para execução/publicação. P36 e P37 têm lacunas de resolução e de segurança da cadeia de dependências; P37 não tem dry-run completo nem inferência GPU comprovada. A insuficiência de evidência não é evidência de comprometimento. Este parecer substitui o gate anterior, que registrava ausência dos diretórios.

## Evidências e limites dos testes

- EV-01: `p36-graphiti-temporal/notebook.ipynb`, células de código 2, 4, 6 e 8, e `p37-mcp-tool-memory/notebook.ipynb`, células 2, 4, 6, 7 e 9: JSON carregado e `ast.parse` aplicado ao source concatenado de cada célula; todos passaram. Todas as células de código têm outputs vazios e execution_count null. Não é teste de runtime. Os números são posições no array do notebook, começando em 1.
- EV-02: ambos `kernel-metadata.json`, linhas 4–13: `code_file` aponta para notebook existente na própria pasta; notebook, private=true, GPU=true e internet=true; sem fontes de dataset/modelo. Privacidade é declaração local, não prova de configuração remota. Não houve acesso ao Kaggle.
- EV-03: P36, código na primeira célula: `scikit-learn==1.5.2`, `graphiti-core==0.22.0`, `kuzu==0.11.3`, `httpx==0.28.1`, `nbformat==5.10.4`. P37, segunda célula: `transformers==5.3.0`, `accelerate==1.12.0`; Torch depende da imagem. Transitivas sem lock ou hashes de artefatos em ambos. P37 baixa `Qwen/Qwen3.5-2B` sem revisão fixada e não fixa imagem/CUDA.
- EV-04: `/home/ubuntu/logs/p36-smoke/dry-run-combined.log:1–136` termina em `Would install` com os cinco pins e transitivas para CPython 3.11/aarch64. Isso não prova resolução, instalação ou compatibilidade no runtime Kaggle x86/GPU. `/home/ubuntu/logs/p36-smoke/install.log:127–147` registra instalação anterior em duas etapas, não valida instalação simultânea no destino.
- EV-05: `/home/ubuntu/logs/p36-smoke/smoke.log:1–28` relata 60 eventos, 80 consultas e asserts concluídos; Kuzu inicializou, mas Graphiti falhou na criação por ausência de credenciais OpenAI. Não houve ingestão/consulta Graphiti ou execução Hindsight. O código remove prefixos específicos do ambiente do subprocesso, mas copia o restante do ambiente; isso não é sandbox nem prova ausência de todas as credenciais ou de rede. `DO_NOT_TRACK` é intenção, não comprovação independente de telemetria bloqueada.
- EV-06: `/home/ubuntu/.hermes/profiles/techlead/cache/scratch/p37-dry-run.log:1–154` inclui resolução parcial e downloads pesados de Torch/CUDA; termina durante download e não tem `Would install`, sucesso ou código de saída. O usuário informa que o dry-run completo expirou; o trecho final do log, sozinho, não comprova motivo nem duração. Portanto resolução transitiva completa NÃO validada. `/home/ubuntu/.hermes/profiles/techlead/cache/scratch/p37-dry-run-direct.log:1–7` lista só os dois pacotes diretos, sem transitivas: não substitui o dry-run completo.
- EV-07: `/home/ubuntu/.hermes/profiles/techlead/cache/scratch/p37-install.log:1–134` instala ferramentas de teste notebook (nbformat, nbclient, ipykernel), não prova instalação de Transformers, Accelerate, Torch ou modelo. `/home/ubuntu/.hermes/profiles/techlead/cache/scratch/p37-smoke.log:1–7` relata 144 avaliações com MOCK. Os resultados exercitam parser/contagem e não demonstram inferência nem qualidade de Qwen. A frase do log sobre kernel isolado não demonstra isolamento de segurança do SO. Os logs não trazem hash vinculando formalmente cada execução à versão atual do notebook.
- EV-08: P36 gera entidades, cores e datas sintéticas no código; gold separado das consultas. TF-IDF em memória não é pgvector; `latest` ignora tempo e pode devolver fatos futuros, que a métrica de vencidos não contabiliza. O log de smoke não equivale a benchmark de Graphiti. P37 gera 48 tarefas sintéticas e ferramentas fictícias não são executadas. Na memória específica, rótulo de domínio no pedido identifica a dica que contém a ferramenta correta; mede efeito de dica curada, não memória aprendida ou recuperação MCP real. Tokens são estimados por caracteres/4. Detalhes nos notebooks e READMEs respectivos.
- EV-09: inspeção estática dos notebooks e metadados não encontrou segredo explícito no conteúdo examinado. Isso não prova ausência de segredos em dependências, ambiente, logs não solicitados ou rede. A instalação executa código de terceiros; os downloads e bibliotecas não foram auditados ou verificados por hash. Consultas OSV/PyPI para todos os diretos e transitivos, avisos de segurança e procedência independente não foram realizadas. A verificação de cadeias está incompleta e falha fechada.
- EV-10: `/home/ubuntu/kaggle-lab-work/smoke_test_p36_p37.py:14–15,61–62` aponta para projetos antigos com outros nomes. Não usar sua saída como evidência dos notebooks deste gate.

## Pendências para reavaliação

Resolver e registrar versões diretas e transitivas com hashes para o runtime efetivo, auditar procedência e advisories, e obter dry-run completo de P37 no ambiente-alvo sem troca inadvertida do Torch/CUDA da imagem. Verificar modelo por revisão imutável e compatibilidade com Transformers/CUDA; executar testes apropriados somente após autorização e em ambiente com isolamento verificado. Para Graphiti real seriam necessários clientes LLM/embeddings adequados, com política explícita para dados, credenciais e destinos de rede; não substituir por resultados simulados. Não há aprovação para push, Kaggle ou SSH neste gate.

## SHA-256 dos artefatos examinados

Os valores abaixo foram iguais nos dois snapshots informados; isso não prova estabilidade entre eles ou depois. Revalidar após qualquer mudança.

```text
d1b56fa7c9ff1abc4c0abed5af64e57d9b8fdc5e0a8f3b908903c1ed059828f4  p36-graphiti-temporal/README.md
fa71f1683dc0bf909dacf10b6a8c1068c646a63cd30651296178255e5fdce8db  p36-graphiti-temporal/kernel-metadata.json
e1e40e026fd25b1b2b69b2ff7ee9b49542ea415403b8988d504a478f614a2eb4  p36-graphiti-temporal/notebook.ipynb
855349517b111fc3a083a0b122cf1ec937f8dc7bac530f39c6fb1c603aba4709  p37-mcp-tool-memory/README.md
af0d2189c1a074b01766c9744f6b2644a4dbf56469fc0de010ac0e2893758810  p37-mcp-tool-memory/kernel-metadata.json
2803935818fb7d39c83b1baf5f1b4cd5c5ab5bbbe93c1d0adb31b30129470faa  p37-mcp-tool-memory/notebook.ipynb
e6b5c64ce516c17e847cf545701a491b5be9f3e85a051ad9987168852db75202  /home/ubuntu/logs/p36-smoke/smoke.log
da19752d5eedfbf281dd0c6c2f27a9d2bc8117cc3e5a72867319e6801ef67bd1  /home/ubuntu/logs/p36-smoke/dry-run-combined.log
81673913ba14cd2ea89fdfdd891ba55392b79fdcb5d74983402539d313117a20  /home/ubuntu/logs/p36-smoke/install.log
fd7745deaaeb203c66343977db7094e65658b4dd241723ce44c48ed7b71e7b89  /home/ubuntu/.hermes/profiles/techlead/cache/scratch/p37-smoke.log
c70118094df02d5473b82c02fa6f7e7fa997f6be7f1dbc06cf75d7da926b1e9a  /home/ubuntu/.hermes/profiles/techlead/cache/scratch/p37-dry-run.log
47efcb08a3ae9611ad80dbaa33a698ba3e697aaae88a98b09684e03785fd921e  /home/ubuntu/.hermes/profiles/techlead/cache/scratch/p37-dry-run-direct.log
b922d4b7b4ac3221763afdc4c02c9ad1f9d209f63b60a829d7b8fcd45a53ed42  /home/ubuntu/.hermes/profiles/techlead/cache/scratch/p37-install.log
```

## Operação e harness

Neste gate não executei células ou código dos projetos, não instalei pacotes, não alterei notebooks e não fiz push, acesso Kaggle ou SSH. Os testes mencionados são evidências de logs preexistentes; AST/JSON e hashes foram verificados diretamente agora. O único arquivo de projeto alterado foi este parecer.

Perfil security (Haka), harness Hermes Agent nativo. O runtime desta sessão informa modelo `gpt-6.1-terra`, provedor `openai-codex`; não houve execução `claude -p`/Google_High neste gate. Identidade do modelo é a informada pelo runtime, não uma atestação criptográfica independente.
