# Gate final independente P36/P37

Veredito: APROVADO para preparação da execução da madrugada, com as limitações e ressalvas registradas abaixo. Retiro a reprovação anterior: interpretei incorretamente a ordem exigida para a métrica de P37. A indisponibilidade de Graphiti real e de GPU permanece uma limitação da verificação. Este gate não autoriza push, publicação ou execução Kaggle.

## Correção do achado sobre P37

O pedido define erro repetido pela ordem de execução, não pelo campo lógico `order`. Em `notebook.ipynb`, `tasks` é embaralhado, o loop chama `infer` sequencialmente e acrescenta cada resultado a `results`. A filtragem por condição preserva essa ordem, e `summarize` agrupa cada par com `append`, preservando a sequência de execução dentro dele. Portanto, `p[0]` é a primeira tarefa executada do par; ordenar por `order` alteraria a métrica pedida. No exemplo `[order=1, acerto; order=0, erro de ferramenta]`, `pares_primeira_falha=0` e `erro_repetido=None` estão corretos: a primeira execução teve acerto. O denominador 21 do smoke é consistente com a ordem de execução; a comparação anterior com os 24 membros lógicos de ordem 0 não demonstrava erro. Retiro a recomendação de ordenar e de alterar o assert.

## Escopo, dados e metodologia

P36 gera 60 eventos e 80 consultas com seed 3607, sendo 60 históricas e 20 atuais. O gabarito fica separado das consultas e não é passado ao recuperador. O TF-IDF filtra por intervalo semiaberto; os asserts cobrem início, fim, fato futuro e ausência na métrica. Latest-wins ignora data histórica. A busca é TF-IDF em memória, não PostgreSQL/pgvector. A entidade aparece literalmente nos documentos e na consulta, com apenas uma propriedade e uma versão válida por entidade: os números do smoke só demonstram esse cenário sintético. A tentativa Graphiti apenas inicializa Kuzu e tenta construir o cliente; não ingere nem consulta dados. Hindsight não é executado.

P37 tem 48 tarefas, 24 pares e oito ferramentas fictícias; as mesmas tarefas são usadas nas três condições. O oráculo seleciona a dica pela ferramenta do gabarito e essa dica revela a ferramenta correta. As condições diferem em informação e tamanho; o experimento mede dicas curadas, não recuperação autônoma ou aprendizado online. Não existe servidor MCP ou execução de ferramenta. O parser exige exatamente as chaves raiz, e os argumentos são comparados exatamente. O custo de tokens é uma aproximação por caracteres/4, não contagem do tokenizer. Não há feedback entre tarefas; erro da mesma categoria não implica erro idêntico ou aprendizado.

## Verificações e evidências

Os dois notebooks são JSON, possuem formato 4.5, nenhum output salvo e células de código compiláveis. A validação `nbformat.validate` consta nos dois smokes; não a reexecutei nesta sessão porque `nbformat` não está disponível no Python local usado na verificação. Os metadados apontam para os notebooks e declaram privado, GPU e internet; isso não confirma estado remoto.

P36: `/home/ubuntu/logs/p36-smoke/reparo3-smoke.log` registra validação, execução direta das fontes das células e exit 0. Latest-wins obteve acerto histórico 1/3 e atual 1, taxa de fato temporalmente inválido 0,5; TF-IDF obteve 1 em ambas e taxa 0 nesse conjunto. Kuzu inicializou, mas Graphiti falhou ao construir o cliente por falta de credencial; não houve ingestão, busca ou métricas Graphiti. O hash do notebook e do README no log coincide com os arquivos revisados. O script de smoke lido usa `exec`, não kernel Jupyter; a configuração de instalação efetiva não está comprovada pelo log isolado.

P37: `/home/ubuntu/logs/p37-smoke/reparo4-smoke.log` registra 144 avaliações mock, 48 por condição, kernel isolado, validação e exit 0. Seu hash de notebook coincide com o revisado. Reexecutei localmente todas as células de código em modo `P37_SMOKE=1`, em processo Python, e obtive os mesmos resumos; não é inferência do modelo. A execução adicional do par invertido retornou o resultado correto para a ordem de execução, conforme a correção acima. Os resultados mock não são desempenho do Qwen.

P36 fixa dependências diretas, incluindo Graphiti, Kuzu e httpx; P37 fixa transformers e accelerate com `--no-deps`, verifica dependências diretas instaladas e exige torch/CUDA da imagem. Não foram verificadas instalação completa, resolução transitiva, disponibilidade do modelo ou compatibilidade da imagem Kaggle. Nenhuma execução real de GPU é exigida neste gate, mas essas verificações continuam necessárias para afirmar que o experimento real funcionou. Não fiz auditoria exaustiva de CVEs ou proveniência.

Os logs identificam por hash os notebooks executados e, no caso P36, o README; não identificam os demais arquivos. Os hashes atuais abaixo não provam retroativamente o conteúdo desses outros arquivos no momento dos smokes. A base Git observada é `e0f4620e3bfd1ec2b6ce292343e96f6699aa76d7`; havia alterações locais, portanto ela não identifica os conteúdos finais.

## SHA-256 antes e depois

Os seis arquivos e os dois logs foram calculados antes e depois das verificações desta revisão; os oito hashes permaneceram iguais.

```text
9d1ba927f8e0d37c5615bb475d832b15c346ebf242d093a353712ced0d3604e5  p36-graphiti-temporal/README.md
fa71f1683dc0bf909dacf10b6a8c1068c646a63cd30651296178255e5fdce8db  p36-graphiti-temporal/kernel-metadata.json
87adc5706bdef1577eaaad61d46475dbdd1245177b01b6b60eeef2c6b0463621  p36-graphiti-temporal/notebook.ipynb
827fa44d5eeb0a2235c8d435fcecd920223472d8fb39022563a9932e20657fc7  p37-mcp-tool-memory/README.md
af0d2189c1a074b01766c9744f6b2644a4dbf56469fc0de010ac0e2893758810  p37-mcp-tool-memory/kernel-metadata.json
d386f53865762c651cc68267bd11fee5266c7d55f6671a2ce15e427e949021fe  p37-mcp-tool-memory/notebook.ipynb
a26bcca22daf4093fbb39db9da8904af7c81258db30b142952b1d0dc4936b3e5  /home/ubuntu/logs/p36-smoke/reparo3-smoke.log
8308557edd3282671f90a101e57205d9bcf08ba00a96f2cd1977471bc8b97faf  /home/ubuntu/logs/p37-smoke/reparo4-smoke.log
```

## Identificação da revisão

Ivo, perfil `reviewer`; revisão e verificação principais no Hermes Agent, modelo efetivo informado pelo runtime `gpt-6.1-terra`, provedor `openai-codex`. A tentativa complementar `claude -p --model Google`, limitada a leitura, expirou com exit 124 e aviso `unrecognized_model`; não produziu revisão aproveitável nem comprova o modelo efetivo da rota. Na reavaliação da ordem, nova tentativa `claude -p --model Google` teve o mesmo aviso e expirou com exit 124. A reavaliação foi feita por Ivo no Hermes Agent, `gpt-6.1-terra` via `openai-codex`, por inspeção direta do fluxo; não atribuo aprovação cruzada às tentativas de CLI.

Não executei Kaggle, push, instalação, Graphiti com ingestão ou inferência GPU. Fora o presente relatório, não alterei arquivos do projeto.
