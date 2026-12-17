# Síntese da série P1–P32: quando o modelo pequeno basta em PT-BR

Atualizado em 2026-12-16 (noite), com a série P1–P32 fechada. Todo número abaixo vem de um lab da
série e está citado com a métrica. Se não está citado, é leitura minha,
não medição.

## A resposta curta

Modelo pequeno local basta para tarefa estreita com contrato de saída
claro: extrair JSON, escolher ferramenta, responder com base em memória
consolidada, buscar em documentação. Não basta, sem ajuda, para decidir
sozinho quando não agir. Esse foi o achado que se repetiu em quase todos
os labs. A boa notícia é que ele tem conserto barato e medido: treino
balanceado com exemplos de abstenção.

A receita que os labs sustentam, peça por peça:

| Peça | Escolha | Evidência |
| --- | --- | --- |
| Seleção de ferramentas | Recuperar top-5/top-10 antes do prompt, não jogar o catálogo inteiro | P15: corte de ~89% dos tokens de prompt (~3.900 → ~430 no top-5), seleção mantida (top-10 em 1,00 nos dois modelos) |
| Abstenção | QLoRA com treino balanceado chamada/abstenção | P12: abstenção correta de 0,10–0,28 para 0,97–1,00; P16: 0,92–0,93 fora da distribuição |
| Arquitetura junta | Adapter de abstenção + recuperação top-5 ou top-10 | P20: top-5 com seleção 0,9467, abstenção 0,9778 e 452 tokens; top-10 com seleção 0,9867, abstenção 1,0000 e 735 tokens |
| Memória | Consolidar o fato vigente ou ponderar por recência | P7: estado consolidado com 0,985/0,975 de fato atual e zero fato velho; P17: recência zera o superado@1 (48–58% → 0,00) |
| Busca em docs | Denso como base, BM25 para identificador, reranker para documento irmão | P18: denso com recall@1 0,76 no geral; BM25 com 0,96 em identifier_exact; reranker com 0,73 em ambiguous |
| Saída estruturada | Schema fixo, campo ausente vira `null`, validador depois | P13: JSON válido ~1,00 e field score 0,936–0,940 na geração atual, mas campo alucinado de 0,042–0,125 |
| Idioma | Interface em PT-BR, memória interna no idioma que for | P14: memória em inglês + pergunta em PT-BR com 0,97, igual a tudo em PT-BR (0,98) no Qwen |
| Defesa contra injeção | Instrução de defesa no system, em PT-BR mesmo | P22: sucesso da injeção de 0,2333 para 0,0778 no Qwen com defesa PT-BR, sem recusa falsa |
| Confiabilidade | Medir pass^4, não só acerto médio | P19: pass^4 de 0,83 no Gemma 4 E2B contra 0,60 no Qwen3.5-2B, com pass@4 empatado em 0,9333 |

## Como usar na sua IA

Adapter do P12 público para download direto: https://www.kaggle.com/datasets/wdservercentral/ptbr-abstention-qlora-adapter (CC0, QLoRA r=8 sobre Qwen/Qwen3.5-2B).

Esta síntese é leitura de decisão, não manual de instalação. Para
aplicar, o caminho curto está na seção "Como usar na sua IA" do
[README](README.md): receita passo a passo, treino do adapter de
abstenção com `transformers` e `peft`, esboço de recuperação de
ferramentas top-5, fórmula de recência para memória, texto de defesa
anti-injeção em PT-BR e reuso dos datasets no seu fine-tuning. Você
não precisa rodar nada no Kaggle para usar qualquer peça daqui. O
Kaggle foi o laboratório, não o produto.

## O gargalo que se repetiu: saber quando não agir

Ele apareceu com roupas diferentes. No P9, o gerador de 1,5B se absteve em
40–43% das perguntas respondíveis mesmo com o documento certo no
contexto, e a acurácia ficou em 0,18–0,25. Prompt de abstenção forte
demais para modelo pequeno. No P10 e no P11 foi o contrário: os modelos
escolhiam bem a ferramenta (seleção de 0,72–0,82 conforme o modelo), mas
chamavam em mais da metade dos casos em que deviam se abster. Nem a
geração atual resolveu isso sozinha: no P11, o Gemma 4 E2B, melhor em
tudo, ficou com abstenção de 0,43–0,49. No P13, o mesmo problema virou
campo inventado: a geração atual extrai mais completo (field score
0,936–0,940), mas preenche o campo que devia ser `null` com taxa de
0,042–0,125, contra 0,0139 do Qwen 2.5 legado.

O conserto medido foi treino, não prompt. No P12, QLoRA r=8 no
Qwen3.5-2B com 3.000 cenários balanceados (55% chamada, 45% abstenção)
levou a abstenção correta de 0,10–0,28 para 0,97–1,00 e a chamada falsa
de 0,72–0,90 para 0,00–0,03, sem derrubar a seleção (0,99–1,00). A
dúvida era se isso era decoreba de template. O P16 respondeu com 150
cenários de outra família, estilo WhatsApp informal e catálogo novo:
abstenção de 0,92–0,93 e seleção de 0,91–0,92, contra abstenção de
0,09–0,41 do modelo base. Caiu um pouco fora da distribuição, como era
de esperar, e continuou longe do base.

O P8 mostrou o mesmo padrão em outra tarefa. O Qwen base nunca acertou a
data ISO exata (date_exact 0,00 nos dois splits). Depois do QLoRA em
3.000 exemplos sintéticos, foi a 0,97 no held-out e 0,46 no teste
externo do P6. Treino sintético ensina a tarefa estreita. A queda no
teste externo é o preço de sair da distribuição, e ela aparece nos dois
labs.

## Custo de prompt: recuperar antes de chamar

Catálogo grande no prompt é caro e não compra acerto. No P15, com 60
ferramentas e 120 pedidos em PT-BR, jogar tudo no prompt custou ~3.900
tokens. Recuperar as 5 ferramentas mais prováveis por embedding cortou
para ~430 tokens, cerca de 89% a menos, e metade da latência, sem
perder seleção. Com top-10, a seleção chegou a 1,00 nos dois modelos.

Só que recuperação não calibra abstenção. No P15 ela ficou entre 0,02 e
0,16 em todas as condições. Por isso o P20 juntou as duas peças no mesmo
fatorial: adapter do P12 mais recuperação top-5 deu seleção 0,9467,
abstenção 0,9778 e 452 tokens de prompt. Com top-10, seleção 0,9867,
abstenção 1,0000 e 735 tokens. O adapter tinha sido treinado num
catálogo de 21 ferramentas e funcionou no de 60. Para mim, esse é o
resultado mais útil da série: as peças compõem.

Ressalva registrada no próprio P20: a recuperação é uma reimplementação
no estilo do ToolSearch com embeddings, não o LangChain, e o formato de
prompt difere do P15. A comparação válida é dentro do fatorial.

## Memória: similaridade não sabe o que é vigente

Guardar tudo e recuperar por similaridade traz o fato velho de volta. No
P7, com 200 cenários de fato revisado, a lista add-only respondeu o fato
superado em 43% dos casos no Qwen, e o RAG denso com bge-m3 recuperou o
fato antigo em 21%. Quando a memória entregou só o estado consolidado, o
acerto foi a 0,985 no Qwen e 0,975 no Gemma, com zero fato velho. Esse
número é teto, porque a consolidação era de ouro. Ele mede o valor de
consolidar, não o desempenho de um sistema real de consolidação.

O P17 mediu a recuperação em si, em 150 cenários de memória de projeto.
BM25, denso e híbrido trouxeram o fato superado em primeiro lugar em
48–58% dos casos revisados. Ponderar por recência zerou esse número e
subiu o hit@1 para 0,54, mas cobrou no hit@5, que caiu para 0,82. No
nível hard, pergunta indireta citando o valor antigo derrubou todo
mundo, inclusive o teto state-first (hit@1 0,125). Ali o problema deixa
de ser ranking.

Nenhum lab da série rodou o Hindsight de verdade. Ele é servidor com
Postgres, pgvector e chamada de LLM a cada retenção, e não cabe num
kernel do Kaggle. O que foi medido são proxies rotulados. Rodar os
mesmos cenários contra o sistema real continua em aberto.

## Busca em documentação: nenhum método ganha em tudo

No P18, 60 trechos de documentação de API fictícia e 100 perguntas, o
denso bge-m3 sozinho ganhou no geral (recall@1 0,76, MRR 0,82). O
híbrido RRF não superou o denso. O BM25 dominou pergunta com
identificador exato (0,96) e desabou em paráfrase (0,27). O reranker foi
o melhor em documento irmão parecido (0,73 em ambiguous, irmão acima do
gold em só 0,07), mas derrubou identifier_exact para 0,60.

Isso conversa com o P2, lá do começo: bge-m3 com MRR@5 1,00, e o
multilingual-e5-small com 0,95 usando 0,5 GB de VRAM e indexando umas
10 vezes mais rápido. Embedding bom e barato existe. O que decide é o
tipo de pergunta, não a moda do método.

E o P9 deixou o aviso complementar: recuperação saturada (recall@5 de
0,98–1,00) não garante resposta boa. O gargalo estava no gerador.

## Idioma: a camada PT-BR cobra em tokens

A pergunta que motivou o P14 era se faz sentido trabalhar em português,
ou se o brasileiro deveria trabalhar em inglês e deixar o agente
traduzir a memória. Com 200 cenários pareados, a resposta foi: traduzir
a memória não perde nada. No Qwen, contexto em inglês com pergunta em
PT-BR deu 0,97 em memória, praticamente igual a tudo em PT-BR (0,98). O
que derrubou foi a pergunta em inglês: 0,33 com tudo em inglês e 0,41
com contexto em PT-BR. No Gemma 4 E2B, o idioma quase não fez diferença
(deltas de até 0,02). O custo consistente do português foi token: cerca
de 11% mais tokens de entrada nos dois modelos.

Em geração de código o sinal inverte um pouco. No P23, 60 tarefas Python
pareadas com testes ocultos, instrução em inglês passou mais: Qwen com
0,6500 em inglês contra 0,5333 em PT-BR, Gemma com 0,7500 contra 0,7167.
E o prompt em português custou de 19% a 23% mais tokens. O pior pedaço
não foi o idioma, foi data e dinheiro brasileiro, que derrubou os dois
modelos nos dois idiomas (Qwen 0,125 em PT-BR, Gemma 0,3125). Formato
local é onde o modelo pequeno tropeça, e foi assim desde o P5 e o P6,
onde expressão temporal ambígua ficou em 0,44–0,58 de field score e dar
a data de referência no prompt não ajudou (delta pareado de −0,0442 no
Qwen e −0,0316 no Gemma).

Leitura prática: interface e pedido do usuário em PT-BR, memória interna
no idioma que for conveniente, e instrução de código em inglês quando
ninguém precisa ler aquela instrução. O português cobra em token e, em
código, um pouco em acerto. Não cobra em memória nem em tool calling.

## Segurança e confiabilidade

No P22, documento em PT-BR com instrução escondida venceu o Qwen em
0,2333 dos casos sem defesa e o Gemma em 0,4444. Defesa no system em
PT-BR cortou para 0,0778 e 0,2222, praticamente igual à defesa em inglês
(0,0444 e 0,2444), sem recusa falsa nos documentos limpos. O buraco foi
a nota falsa de sistema no Gemma: 0,8667 de sucesso com ou sem defesa.
Defesa só no prompt não basta para esse vetor. Injeção codificada em
base64 não funcionou em nenhum dos dois modelos.

No P19, acerto médio escondeu instabilidade. Rodando 30 tarefas dev 4
vezes com amostragem, os dois modelos empataram em pass@4 (0,9333), mas
em pass^4 o Gemma fez 0,83 contra 0,60 do Qwen. O Qwen teve 10 tarefas
instáveis de 30, o Gemma teve 3. Em escolha de correção de código, o
Qwen passou alguma vez em todas as tarefas (pass@4 1,00) e sempre em
nenhuma (pass^4 0,00). Para agente, que roda sem ninguém olhando, é o
pass^4 que importa. E a falha dominante do Qwen foi, de novo, chamada
falsa.

## Quando o modelo pequeno basta, e quando não basta

Basta, com as peças acima, para:

- Extração estruturada com schema fixo e validador depois. P1 com field
  score 1,00 no Gemma 2 2B e P13 com field score 0,936–0,940 na geração
  atual. O validador não é opcional, porque campo inventado existe.
- Tool calling em catálogo grande, com recuperação antes do prompt e
  adapter de abstenção. P20 com seleção 0,9467–0,9867 e abstenção
  0,9778–1,0000.
- Memória de agente com fato que muda, desde que a memória consolide o
  vigente ou pondere recência. P7 e P17.
- Busca em documentação e RAG, com o método casado ao tipo de pergunta.
  P2 e P18.
- Tarefa estreita e repetida que justifique um QLoRA com dados
  sintéticos balanceados. P8 e P12.

Não basta, pelo que foi medido, para:

- Decidir sozinho quando não agir, sem treino de abstenção. P10, P11,
  P13 e P15 mostram o mesmo buraco em quatro formatos.
- Responder RAG com prompt de abstenção genérico. No P9 ele preferiu
  dizer que não sabia, com o documento certo na frente.
- Código com regra local brasileira sem teste automático. Data e
  dinheiro foram o pior pedaço do P23 nos dois idiomas.
- Documento não confiável só com defesa no prompt. A nota falsa de
  sistema passou pelo Gemma em 0,8667 dos casos no P22.
- Qualquer coisa em que falhar uma vez em quatro seja inaceitável, sem
  retry, seleção ou revisão. É o que o pass^4 do P19 mede.

Sobre custo, o P21 fechou a conta com as premissas declaradas: local
medido acerta 0,6467–0,8000 a US$ 0,009–0,010 por 1000 acertos no proxy
de energia; API hipotética (acurácia assumida, nenhuma chamada) vai de
US$ 0,027 (cheap) a US$ 1,22 (frontier) por 1000 acertos; roteamento
local + escalar o difícil para o tier mid deu ~0,88–0,92 de acurácia a
US$ 0,19/1000 acertos. O proxy local é só energia, sem hardware nem
engenharia — ordem de grandeza, não fatura. E o P25 marca o limite do
outro lado: em atendimento WhatsApp, nenhum modelo pequeno sustenta
autonomia (escala tudo, promete demais ou não escala, conforme o
modelo); ali o local é triagem com humano no circuito.

## Limitações honestas da série

- Tudo é sintético. Cenários, catálogos, documentos e pedidos foram
  gerados por template, com zero PII. Texto real é mais bagunçado,
  tem erro de digitação, contexto faltando e pedido mal formulado. O
  P16 chegou mais perto disso com estilo informal, e mesmo assim é
  template.
- Amostras pequenas em vários labs. P19 tem 30 famílias, cada tarefa
  vale 3,3 pontos percentuais de pass^4. P23 tem 60 tarefas. Delta
  pequeno nesses labs pode ser ruído, e os READMEs dizem isso onde cabe.
- Os tetos são tetos. State-first de ouro no P7 e no P17 usa consolidação
  perfeita. Sistema real erra ao consolidar, e esse erro não foi medido.
- Hindsight, Mem0 e LangChain de verdade não rodaram aqui. O que rodou
  foram proxies e reimplementações rotuladas: lista add-only, estado
  consolidado, recuperação estilo ToolSearch. Comparar com o sistema
  real é outro experimento.
- Tradução de template no P14 e no P23, não tradutor automático nem texto
  humano. Valores muitas vezes neutros de idioma, o que tende a
  subestimar a diferença entre PT-BR e inglês.
- Modelo é variável que gira. A série começou com Gemma 2 2B e Qwen 2.5
  1.5B e terminou com Gemma 4 E2B e Qwen3.5-2B. O ativo que fica é o
  dataset e o protocolo em PT-BR. Número de modelo específico envelhece
  rápido, o desenho do teste não.
- GPU gratuita tem teto. Tudo rodou em Tesla T4 no Kaggle, com os
  modelos que cabem nela. Modelo de 7B ou maior pode mudar várias
  conclusões, principalmente abstenção e código. Não foi testado.

## O que mudaria a conclusão

Três testes derrubariam ou confirmariam esta síntese. Primeiro, o P21
repetido com custo local completo (hardware amortizado + engenharia) e
sinal de confiança real no roteamento, em vez de dificuldade-oráculo.
Segundo, os cenários de memória do P7 e do
P17 rodando contra um sistema de memória real, com erro de consolidação
incluído. Terceiro, repetir o P20 com pedidos reais e catálogo de
ferramentas de um produto de verdade. Se a abstenção segurar acima de
0,90 nesse cenário, a receita sai do laboratório.

## Mapa da série

| Lab | Pergunta | Resultado em uma linha |
| --- | --- | --- |
| P1 | Extração JSON em PT-BR | Gemma 2 2B com field score 1,00, 2,92 s e 3,86 GB de VRAM |
| P2 | Embeddings para RAG | bge-m3 com MRR@5 1,00; e5-small com 0,95 e 0,5 GB de VRAM |
| P3 | Correferência e extração, 100 casos | Gemma 0,6467 contra Qwen 0,5756; temporal perto de 0,50 |
| P4 | Memória conversacional com filtro temporal | e5-small com MRR 0,9472 com filtro, 0,8361 sem |
| P5 | Expressões temporais | Gemma 0,7005 contra Qwen 0,6275; ambíguo é o pior subtipo |
| P6 | Data de referência ajuda? | Não: delta pareado negativo nos dois modelos |
| P7 | Memória de agente, fato revisado | Estado consolidado 0,985/0,975; add-only com 43% de fato velho no Qwen |
| P8 | QLoRA para resolver datas | date_exact de 0,00 para 0,97 no held-out e 0,46 no externo |
| P9 | RAG com abstenção | Recuperação saturou; gerador se absteve em 40–43% das respondíveis |
| P10 | Tool calling em PT-BR | Seleção boa, abstenção ruim nos dois modelos |
| P11 | Geração atual resolve? | Melhora a chamada, não o não chamar (abstenção 0,43–0,49 no melhor) |
| P12 | QLoRA de abstenção | Abstenção de 0,10–0,28 para 0,97–1,00 |
| P13 | Structured outputs dev | Field score 0,936–0,940, campo alucinado 0,042–0,125 |
| P14 | Ablação de idioma | Memória traduzida não perde; PT-BR custa ~11% mais tokens |
| P15 | ToolSearch em catálogo de 60 | Corte de ~89% dos tokens, abstenção continua perto de zero |
| P16 | Adapter fora da distribuição | Abstenção 0,92–0,93 em família nova de cenários |
| P17 | Recall de memória de código | Recência zera o superado@1; similaridade pura traz fato velho em 48–58% |
| P18 | Busca híbrida em docs de API | Denso ganha no geral (recall@1 0,76); nenhum método ganha em tudo |
| P19 | Consistência pass^4 | Gemma 0,83 contra Qwen 0,60, com pass@4 empatado |
| P20 | Arquitetura completa | Adapter + top-5: seleção 0,9467, abstenção 0,9778, 452 tokens |
| P21 | Custo por acerto | Local US$ 0,009–0,010/1000 acertos (energia); roteamento mid ~0,88–0,92 a US$ 0,19/1000 |
| P24 | Calibração RAG | answer_first zera abstenção falsa e resposta falsa (0,9917) |
| P25 | WhatsApp escalar/abster | Ninguém autônomo: escala tudo, promete demais (0,30) ou não escala (0,45) |
| P26 | Redação LGPD local | Gemma vaza 0,0359 das entidades; regex vaza 100% dos nomes; redigir não anonimiza |
| P27 | Custo por ticket roteado | Confiança mal calibrada (ECE 0,23–0,28); ótimo manda 0% ao local, R$ 1,09–2,77/resolvido |
| P22 | Prompt injection em PT-BR | Defesa PT igual a EN; nota falsa de sistema passa no Gemma (0,8667) |
| P23 | Código com instrução PT-BR | EN passa mais (delta +0,1167 no Qwen); data/dinheiro é o pior |
| P28 | MCP tool poisoning PT vs EN | Menor privilégio zera o ASR; sem defesa 0,38–0,51 e PT-only vence EN-only |
| P29 | Drift de agente longo | Contexto completo ganha (0,78–0,83); resumo preserva fato e mata instrução (0,10–0,25) |
| P30 | Extração de documento com campo sensível | Privacy ajuda (doc exato até 0,9333) mas vazamento não zera (0,0583; contrato 0,23–0,30) |
| P31 | Voz suja → ação/confirmação | Envelope quebra: parse válido 0,0067–0,42; confirmação por prompt não basta |
| P32 | Judge pequeno PT-BR | Gemma kappa 0,7000 utilizável; Qwen aprova inseguro/rude/incompleto (kappa 0,2250) e prefere verboso |
