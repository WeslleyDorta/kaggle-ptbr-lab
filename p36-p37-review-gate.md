# Gate funcional P36/P37 — reparo, rodada 5

Veredito: APROVADO COM LIMITES para a lógica revisada e os testes locais descritos. Não é aprovação de execução real no Kaggle, de segurança das dependências ou de publicação. Não encontrei bug concreto bloqueante nos fluxos verificados. Este gate substitui o relatório anterior, cujos hashes e descrição de dependências pertenciam a outra versão.

## Escopo e identidade

Repositório `/home/ubuntu/kaggle-lab-work`, branch `p36-p37-reparo-20261220`, HEAD/base `2a9d4d3ed745fb47c6db3cda3672edc5f9d8b04c`. Os quatro arquivos alterados no diff estão em working tree; os metadados não apresentam diff contra a base. Inspecionei o diff integral e os seis arquivos finais. Há alterações e arquivos não rastreados fora do escopo; não foram incluídos no gate. `git diff --check 2a9d4d3 -- p36-graphiti-temporal p37-mcp-tool-memory` terminou com saída 0.

Ivo, perfil `reviewer`, revisão e testes próprios no Hermes Agent, modelo efetivo `gpt-6.1-terra`, provedor `openai-codex`. A tentativa delegada `claude -p --model Google` retornou aviso `unrecognized_model` e não produziu revisão aproveitável; foi encerrada. Não há aprovação cruzada por outro modelo. A inspeção de processos após o encerramento não encontrou a tentativa ou seu processo associado.

## SHA-256 dos seis arquivos

Os hashes foram calculados antes e depois dos testes próprios e permaneceram iguais. Os seis arquivos não foram alterados por esta revisão.

```text
dcb3647a34c442c757e5320609de3af0e8778548ebc223ebd21d8e252bb4d4f6  p36-graphiti-temporal/notebook.ipynb
a47eb35639d226dd5e5afaea02bfce878fc3f0552eeba02878bfd1681650328a  p36-graphiti-temporal/README.md
fa71f1683dc0bf909dacf10b6a8c1068c646a63cd30651296178255e5fdce8db  p36-graphiti-temporal/kernel-metadata.json
6233c3c920420f0ba4c814fa6c3a95f34dafcc7c63f517ea6cc463669df73367  p37-mcp-tool-memory/notebook.ipynb
0d80dc5afcabaa8f1ef74721fa576b179d1b2c684b361bf654441e037aacbf05  p37-mcp-tool-memory/README.md
af0d2189c1a074b01766c9744f6b2644a4dbf56469fc0de010ac0e2893758810  p37-mcp-tool-memory/kernel-metadata.json
```

## Testes próprios de dependências

Executei trechos das células reais dos notebooks com `importlib.metadata`, `subprocess.run` e, no P37, `torch` simulados. Em cada projeto: pacote presente compatível, ausente, versão antiga, falha de pip, dependência direta ausente e dependência direta incompatível. Os 12 casos passaram: versão presente não chamou pip; ausente ou antiga chamou o mock com pin e `--no-deps`; erro de pip propagou `CalledProcessError`; dependência ausente ou incompatível produziu `RuntimeError`. Em P37, o trecho foi interrompido antes de importar transformers ou carregar modelo. O mock de instalação atualiza a versão simulada; não comprova resolução nem instalação real. Uma primeira execução do probe falhou por faltar `subprocess` no namespace do próprio teste; corrigi o probe, não o notebook, e reexecutei com saída 0.

Script: `/home/ubuntu/.hermes/profiles/reviewer/cache/scratch/reparo5_dependency_probe.py`, SHA-256 `64207b9d291b2b73077b1c1b3929ab84e07540c3504659c63bdcd57c46fc349f`.
Log próprio: `/home/ubuntu/.hermes/profiles/reviewer/cache/scratch/reparo5-dependency-probe.log`, SHA-256 `394dc430cd8534e2c22e011e21506b0e161ea969888500b6078d075c954631bc`, `EXIT=0`. O diretório scratch é temporário e pode ser limpo automaticamente.

## Smokes e dry-runs existentes

Os quatro logs abaixo já existiam quando iniciei a revisão; li seus conteúdos e não os reexecutei nem sobrescrevi. Seus `EXIT=0` são registros dos processos anteriores, não saídas de novas execuções minhas. Os dois smokes registram hash do notebook correspondente, coincidente com os arquivos atuais; não identificam por hash todos os seis arquivos.

```text
0688f3dfa7e59a4a1f8da795ba5fef0dddbaf88432cf779c56b854c663a55b0b  /home/ubuntu/logs/p36-smoke/reparo5-smoke.log
4ce09c317c0b7df6a627bd6e1af746ea57a9d4cf129da04065c4130964c0e24a  /home/ubuntu/logs/p37-smoke/reparo5-smoke.log
3a2b079682d1e9dadf9a3b639d2600b485ba380027d69703f78d09edfd127d5b  /home/ubuntu/logs/p36-smoke/reparo5-direct-dry-run.log
ee511a3ef8a1c79e50abd20ebaaa88538aaae925f2de7fac5efc73d7a3de60f1  /home/ubuntu/logs/p37-smoke/reparo5-direct-dry-run.log
```

P36: o script de smoke lido valida nbformat e metadata, e executa diretamente as células, sem kernel Jupyter, com `P36_SKIP_INSTALL=1`. O log registra 60 eventos e 80 consultas; latest-wins: acerto histórico 1/3, atual 1 e inválidos 0,5; TF-IDF: 1, 1 e 0 neste conjunto. O caminho real de instalação não é exercitado por esse smoke.

P37: o script de smoke lido usa `nbclient` e kernel Jupyter, com `P37_SMOKE=1`; o log registra 144 avaliações com respostas mock, 48 por condição. Não são métricas do Qwen, nem esse modo exercita a célula real de dependências.

Os dry-runs anteriores usaram `--no-deps`: P36 registra wheel scikit-learn 1.5.2 em CPython 3.11 aarch64; P37 registra transformers 5.3.0 e accelerate 1.12.0 em CPython 3.14 aarch64. Ambos registram saída 0, mas não comprovam resolução transitiva ou compatibilidade com a imagem Kaggle. Nenhum pip, inclusive dry-run, foi executado por mim nesta revisão.

## Escopo funcional e riscos

P36 compara latest-wins e TF-IDF com filtro temporal em dados pequenos e sintéticos. A taxa de fatos temporalmente inválidos inclui fatos futuros e expirados, e usa o total de consultas como denominador. Não usa PostgreSQL/pgvector. Graphiti e Hindsight não são executados nesta versão; o texto sobre `Missing credentials` descreve um smoke anterior, não uma tentativa executada agora. Não há ingestão ou busca Graphiti a validar neste gate.

P37 simula oito ferramentas, sem servidor MCP. As dicas por ferramenta são escolhidas com oráculo e revelam a ferramenta esperada; as memórias são curadas, não aprendizado online. As condições não recebem resultados prévios. A métrica de erro repetido considera a ordem de execução embaralhada, não a ordem lógica do campo `order`. Tokens são estimados por caracteres, não medidos pelo tokenizer.

Os metadados locais apontam para `notebook.ipynb` e declaram privado, GPU e internet. Isso não comprova estado remoto. Dependências transitivas, artefatos, hashes de pacotes, advisories, versão real da imagem, CUDA, carregamento do modelo e inferência GPU não foram validados. O código preserva versões acima do mínimo; o sucesso do teste simulado não prova que toda versão futura seja compatível. Segurança e decisão sobre o risco de dependências permanecem para o gate Haka.

Não executei pip real, instalação, Kaggle ou push. Não autorizei publicação nem alterei os seis arquivos.
