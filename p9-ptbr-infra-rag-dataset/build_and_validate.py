"""Builder do P9: corpus sintetico de runbooks de infra em PT-BR + perguntas.

30 documentos (5 dominios x 6) e 120 perguntas: 60 respondiveis (2 por
documento, com gold_doc_id e resposta esperada presente no texto) e 60 sem
resposta no corpus (30 de topico ausente, 30 de detalhe ausente).
Zero PII, nenhum nome real de empresa. Uso: python3 build_and_validate.py
"""
import csv
import json
import re
import unicodedata
from collections import Counter
from pathlib import Path

HERE = Path(__file__).parent

# (dominio, titulo, contexto, [(pergunta, resposta, frase_no_doc), x2])
DOCS = [
    # ---- redes ----
    ("redes", "Runbook: VPN site-to-site entre matriz e filial",
     "Procedimento para restabelecer o tunel IPsec entre a matriz e uma filial quando o link principal cai.",
     [("Qual porta UDP deve estar liberada para o NAT-T da VPN site-to-site?", "UDP 4500",
       "Para o NAT-T funcionar, a porta UDP 4500 precisa estar liberada nos dois firewalls."),
      ("Depois de quantos minutos sem trafego no tunel a equipe deve escalar para o provedor?", "25 minutos",
       "Se o tunel ficar 25 minutos sem trafego apos o reinicio do servico, escale para o provedor do link.")]),
    ("redes", "Runbook: VLANs do predio administrativo",
     "Mapa e regras das VLANs usadas no predio administrativo e no galpao de expedicao.",
     [("Qual e o ID da VLAN de impressoras?", "VLAN 40",
       "As impressoras de rede ficam isoladas na VLAN 40, sem rota para a VLAN de servidores."),
      ("Qual VLAN concentra os telefones IP?", "VLAN 60",
       "Os telefones IP usam a VLAN 60, com QoS de voz priorizado nos switches de acesso.")]),
    ("redes", "Runbook: DNS interno e zonas reversas",
     "Como o DNS interno resolve nomes de servidores, estacoes e servicos publicados internamente.",
     [("Qual e o TTL padrao dos registros internos de servidores?", "3600 segundos",
       "O TTL padrao dos registros internos de servidores e de 3600 segundos."),
      ("Com que frequencia a zona reversa e auditada?", "toda segunda-feira",
       "A zona reversa e auditada toda segunda-feira pela equipe de infraestrutura.")]),
    ("redes", "Runbook: DHCP e reservas de endereco",
     "Regras do servico DHCP para estacoes, impressoras e equipamentos de producao.",
     [("Qual e o tempo de concessao (lease) das estacoes comuns?", "8 horas",
       "O lease das estacoes comuns e de 8 horas; equipamentos de producao usam reserva fixa."),
      ("Quantos enderecos livres disparam o alerta de escopo cheio?", "menos de 20 enderecos livres",
       "O alerta de escopo cheio dispara quando restam menos de 20 enderecos livres no escopo.")]),
    ("redes", "Runbook: Wi-Fi corporativo e rede de visitantes",
     "SSIDs, autenticacao e limites da rede sem fio corporativa e da rede de visitantes.",
     [("Qual e o limite de banda por cliente na rede de visitantes?", "10 Mbps",
       "Na rede de visitantes, cada cliente tem limite de banda de 10 Mbps."),
      ("A cada quantos dias a senha da rede de visitantes e trocada?", "a cada 30 dias",
       "A senha da rede de visitantes e trocada a cada 30 dias pela recepcao, com registro em chamado.")]),
    ("redes", "Runbook: firewall de borda e regras de saida",
     "Politica de saida para a internet e processo de liberacao de portas novas.",
     [("Qual e o prazo maximo de uma regra temporaria de firewall?", "7 dias",
       "Regras temporarias de firewall vencem em 7 dias e precisam de novo chamado para continuar."),
      ("Quem aprova a liberacao de uma porta nova para a internet?", "o coordenador de infraestrutura",
       "A liberacao de uma porta nova para a internet e aprovada pelo coordenador de infraestrutura.")]),
    # ---- active_directory ----
    ("active_directory", "Runbook: criacao de contas no Active Directory",
     "Passo a passo para criar contas de usuario, grupos e acessos padrao de um novo colaborador.",
     [("Em ate quantas horas uteis a conta de um novo colaborador deve estar pronta?", "4 horas uteis",
       "A conta de um novo colaborador deve estar pronta em ate 4 horas uteis apos o chamado aprovado."),
      ("Qual e o padrao de nome de usuario adotado?", "nome.sobrenome",
       "O padrao de nome de usuario e nome.sobrenome, sem acentos e em letras minusculas.")]),
    ("active_directory", "Runbook: politica de senhas e bloqueio de conta",
     "Regras de complexidade, historico e bloqueio por tentativas invalidas.",
     [("Apos quantas tentativas invalidas a conta e bloqueada?", "5 tentativas",
       "A conta e bloqueada apos 5 tentativas invalidas de senha em 30 minutos."),
      ("Por quanto tempo a conta fica bloqueada antes do desbloqueio automatico?", "30 minutos",
       "O desbloqueio automatico acontece depois de 30 minutos de bloqueio.")]),
    ("active_directory", "Runbook: GPOs de estacoes de trabalho",
     "Politicas de grupo aplicadas as estacoes: papel de parede, mapeamentos e restricoes.",
     [("Qual unidade de rede e mapeada para todos os usuarios na GPO padrao?", "unidade P:",
       "A GPO padrao mapeia a unidade P: para a pasta publica de documentos."),
      ("De quanto em quanto tempo as GPOs sao reaplicadas nas estacoes?", "a cada 90 minutos",
       "As GPOs sao reaplicadas nas estacoes a cada 90 minutos, com variacao aleatoria.")]),
    ("active_directory", "Runbook: desligamento e revogacao de acessos",
     "Checklist para desativar contas e revogar acessos no desligamento de um colaborador.",
     [("Por quantos dias a conta desativada e mantida antes da exclusao?", "90 dias",
       "A conta desativada e mantida por 90 dias antes da exclusao definitiva."),
      ("Quem confirma a revogacao dos acessos de sistemas criticos?", "o gestor imediato",
       "A revogacao dos acessos de sistemas criticos e confirmada pelo gestor imediato no chamado.")]),
    ("active_directory", "Runbook: controladores de dominio e replicacao",
     "Verificacao da saude dos controladores de dominio e da replicacao entre sites.",
     [("Qual comando e usado para checar a replicacao entre controladores?", "repadmin /replsummary",
       "A replicacao entre controladores e checada com o comando repadmin /replsummary."),
      ("Qual e o intervalo de replicacao entre sites configurado?", "15 minutos",
       "O intervalo de replicacao entre sites e de 15 minutos.")]),
    ("active_directory", "Runbook: grupos de seguranca e pastas compartilhadas",
     "Convencao de nomes de grupos e permissoes das pastas de rede departamentais.",
     [("Qual prefixo os grupos de pasta compartilhada usam?", "GRP_PASTA_",
       "Grupos de pasta compartilhada usam o prefixo GRP_PASTA_ seguido do nome do departamento."),
      ("Quem pode aprovar acesso a pasta do financeiro?", "a gerencia financeira",
       "O acesso a pasta do financeiro e aprovado pela gerencia financeira, nao pela TI.")]),
    # ---- docker ----
    ("docker", "Runbook: Docker em producao no servidor de aplicacoes",
     "Padrao de deploy de containers internos com Docker Compose no servidor de aplicacoes.",
     [("Qual e a politica de restart padrao dos containers de producao?", "unless-stopped",
       "Todos os containers de producao usam a politica de restart unless-stopped."),
      ("Onde ficam os arquivos docker-compose dos servicos internos?", "/opt/apps",
       "Os arquivos docker-compose dos servicos internos ficam em /opt/apps, um diretorio por servico.")]),
    ("docker", "Runbook: atualizacao de imagens e rollback",
     "Como atualizar a imagem de um servico interno e voltar atras se algo quebrar.",
     [("Por quantos dias a imagem anterior e mantida para rollback?", "14 dias",
       "A imagem anterior de cada servico e mantida por 14 dias para rollback rapido."),
      ("Qual tag de imagem e proibida em producao?", "a tag latest",
       "A tag latest e proibida em producao; toda imagem precisa de versao fixa no compose.")]),
    ("docker", "Runbook: logs de containers e rotacao",
     "Configuracao de logs dos containers e onde consultar historico de um servico.",
     [("Qual e o tamanho maximo de cada arquivo de log de container?", "10 MB",
       "Cada arquivo de log de container tem no maximo 10 MB, com rotacao automatica."),
      ("Quantos arquivos de log rotacionados sao mantidos por container?", "3 arquivos",
       "Sao mantidos 3 arquivos de log rotacionados por container.")]),
    ("docker", "Runbook: volumes e dados persistentes",
     "Onde os dados persistentes dos servicos internos sao gravados e como sao nomeados.",
     [("Qual prefixo os volumes persistentes usam?", "dados_",
       "Volumes persistentes usam o prefixo dados_ seguido do nome do servico."),
      ("Qual comando lista os volumes orfaos para limpeza?", "docker volume ls -f dangling=true",
       "Volumes orfaos sao listados com docker volume ls -f dangling=true antes de qualquer limpeza.")]),
    ("docker", "Runbook: rede interna entre containers",
     "Rede bridge compartilhada pelos servicos internos e regras de exposicao de portas.",
     [("Qual e o nome da rede interna compartilhada pelos servicos?", "rede_interna",
       "Os servicos internos conversam pela rede bridge chamada rede_interna."),
      ("Quais servicos podem publicar porta direto no host?", "somente o proxy reverso",
       "Somente o proxy reverso publica porta direto no host; os demais servicos ficam internos.")]),
    ("docker", "Runbook: limites de CPU e memoria por container",
     "Limites de recursos para um servico nao derrubar os vizinhos no mesmo servidor.",
     [("Qual e o limite padrao de memoria de um container interno?", "1 GB",
       "O limite padrao de memoria de um container interno e de 1 GB, salvo excecao aprovada."),
      ("Qual e o limite padrao de CPU de um container interno?", "1 vCPU",
       "O limite padrao de CPU e de 1 vCPU por container interno.")]),
    # ---- backup ----
    ("backup", "Runbook: backup diario dos servidores de arquivos",
     "Rotina de backup dos servidores de arquivos e janela de execucao noturna.",
     [("A que horas comeca o backup diario dos servidores de arquivos?", "22h",
       "O backup diario dos servidores de arquivos comeca as 22h, fora do horario comercial."),
      ("Por quantos dias os backups diarios sao retidos?", "30 dias",
       "Os backups diarios sao retidos por 30 dias antes de serem sobrescritos.")]),
    ("backup", "Runbook: backup de bancos de dados",
     "Backup dos bancos internos, incluindo dump logico e copia fisica semanal.",
     [("Com que frequencia o dump logico dos bancos e gerado?", "a cada 6 horas",
       "O dump logico dos bancos internos e gerado a cada 6 horas."),
      ("Qual e a retencao das copias fisicas semanais dos bancos?", "8 semanas",
       "As copias fisicas semanais dos bancos sao retidas por 8 semanas.")]),
    ("backup", "Runbook: copia externa e regra 3-2-1",
     "Como a copia externa e mantida e a regra de redundancia adotada.",
     [("Quantas copias de cada backup importante sao mantidas?", "3 copias",
       "Sao mantidas 3 copias de cada backup importante, em 2 midias diferentes, 1 fora do predio."),
      ("Com que frequencia a copia externa e atualizada?", "semanalmente, as sextas-feiras",
       "A copia externa e atualizada semanalmente, as sextas-feiras, antes do fim do expediente.")]),
    ("backup", "Runbook: teste de restauracao",
     "Teste periodico de restauracao para garantir que o backup realmente volta.",
     [("Com que frequencia o teste de restauracao e executado?", "mensalmente",
       "O teste de restauracao e executado mensalmente, com registro do resultado em chamado."),
      ("Qual e o tempo maximo aceitavel para restaurar um arquivo comum?", "2 horas",
       "Restaurar um arquivo comum nao pode passar de 2 horas, do pedido a entrega.")]),
    ("backup", "Runbook: backup de maquinas virtuais",
     "Snapshot e backup das maquinas virtuais dos servicos internos.",
     [("Quantos snapshots de cada maquina virtual sao mantidos?", "2 snapshots",
       "Sao mantidos 2 snapshots de cada maquina virtual, o do dia e o da semana anterior."),
      ("Qual e a janela de manutencao para backup completo das VMs?", "domingo, das 2h as 6h",
       "O backup completo das VMs roda na janela de domingo, das 2h as 6h.")]),
    ("backup", "Runbook: alerta de falha de backup",
     "O que fazer quando um job de backup falha e quem e avisado.",
     [("Apos quantas falhas seguidas o backup vira incidente?", "2 falhas seguidas",
       "2 falhas seguidas do mesmo job de backup abrem incidente automaticamente."),
      ("Quem recebe o alerta de falha de backup?", "o plantao de infraestrutura",
       "O alerta de falha de backup vai para o plantao de infraestrutura por e-mail e mensageiro.")]),
    # ---- monitoramento ----
    ("monitoramento", "Runbook: Zabbix e alertas de servidores",
     "Monitoramento dos servidores internos com Zabbix e limiares de alerta.",
     [("Qual e o limiar de uso de CPU que gera alerta de servidor?", "90% por 10 minutos",
       "Uso de CPU acima de 90% por 10 minutos gera alerta no Zabbix."),
      ("Qual e o limiar de disco livre que gera alerta critico?", "menos de 10% livre",
       "Disco com menos de 10% livre gera alerta critico imediato.")]),
    ("monitoramento", "Runbook: uptime de servicos internos",
     "Checagem de disponibilidade dos servicos internos publicados para a rede local.",
     [("De quanto em quanto tempo os servicos internos sao checados?", "a cada 60 segundos",
       "Os servicos internos sao checados a cada 60 segundos pelo monitor de uptime."),
      ("Apos quantas checagens falhas seguidas um servico e dado como fora?", "3 checagens",
       "Um servico e dado como fora apos 3 checagens falhas seguidas.")]),
    ("monitoramento", "Runbook: plantao e escalonamento de incidentes",
     "Escala de plantao, tempos de resposta e escalonamento fora do horario comercial.",
     [("Qual e o tempo de resposta esperado do plantao para incidente critico?", "30 minutos",
       "Para incidente critico, o plantao responde em ate 30 minutos."),
      ("Quem e escalado se o plantao nao responder em 1 hora?", "o coordenador de infraestrutura",
       "Se o plantao nao responder em 1 hora, o coordenador de infraestrutura e escalado.")]),
    ("monitoramento", "Runbook: dashboards da sala de operacao",
     "Paineis exibidos na TV da sala de operacao e o que cada um mostra.",
     [("Com que frequencia os dashboards da sala de operacao sao atualizados?", "a cada 30 segundos",
       "Os dashboards da sala de operacao sao atualizados a cada 30 segundos."),
      ("Quantos paineis ficam exibidos na TV da sala de operacao?", "4 paineis",
       "A TV da sala de operacao exibe 4 paineis em rotacao: rede, servidores, backup e chamados.")]),
    ("monitoramento", "Runbook: logs centralizados e retencao",
     "Coleta centralizada de logs de servidores e servicos internos.",
     [("Por quantos dias os logs centralizados ficam pesquisaveis?", "45 dias",
       "Os logs centralizados ficam pesquisaveis por 45 dias; depois vao para arquivo frio."),
      ("Qual e o tamanho maximo de um evento de log aceito?", "16 KB",
       "Eventos de log maiores que 16 KB sao truncados na coleta.")]),
    ("monitoramento", "Runbook: inventario de ativos e varredura",
     "Inventario de computadores, servidores e equipamentos de rede da empresa.",
     [("Com que frequencia a varredura de inventario roda na rede?", "toda madrugada, as 3h",
       "A varredura de inventario roda toda madrugada, as 3h, sem impactar o horario comercial."),
      ("Apos quantos dias sem aparecer na rede um ativo e marcado como inativo?", "60 dias",
       "Um ativo que nao aparece na rede por 60 dias e marcado como inativo no inventario.")]),
]

# 30 topicos ausentes do corpus (nenhum documento trata disso)
TOPIC_ABSENT = [
    "Como configurar o ingress do cluster Kubernetes de producao?",
    "Qual e o procedimento para emitir nota fiscal eletronica no ERP?",
    "Como calibrar a impressora de etiquetas do almoxarifado?",
    "Qual e a politica de reembolso de viagem para tecnicos de campo?",
    "Como trocar a correia do compressor de ar da fabrica?",
    "Qual e o ramal do setor de compras?",
    "Como funciona o ponto eletronico dos motoristas?",
    "Qual e o procedimento para homologar um fornecedor novo?",
    "Como configurar o coletor de dados do estoque?",
    "Qual e a rotina de limpeza da sala dos servidores terceirizada?",
    "Como solicitar um cracha novo de acesso ao predio?",
    "Qual e o plano de manutencao dos geradores a diesel?",
    "Como funciona o rodizio de veiculos da frota?",
    "Qual e o procedimento para descarte de baterias de nobreak?",
    "Como configurar o ramal SIP do telefone da recepcao?",
    "Qual e a politica de home office para o setor administrativo?",
    "Como e feito o fechamento mensal da folha de pagamento?",
    "Qual e o procedimento para troca de toner das multifuncionais?",
    "Como funciona o sistema de cameras do estacionamento?",
    "Qual e a rotina de conferencia dos extintores de incendio?",
    "Como solicitar material de escritorio para o departamento?",
    "Qual e o procedimento para reserva da sala de reunioes grande?",
    "Como configurar o aplicativo de entregas dos motoristas?",
    "Qual e a politica de uso do refeitorio da empresa?",
    "Como e feita a manutencao preventiva dos aparelhos de ar-condicionado?",
    "Qual e o procedimento para admissao de estagiarios?",
    "Como funciona o programa de participacao nos lucros?",
    "Qual e a rotina de backup das cameras de seguranca?",
    "Como configurar a balanca rodoviaria da portaria?",
    "Qual e o procedimento para troca do certificado digital da empresa?",
]

# 30 detalhes ausentes: tema vizinho ao corpus, mas o detalhe nao esta nos docs
DETAIL_MISSING = [
    ("redes", "Qual e o endereco IP exato do firewall de borda da matriz?"),
    ("redes", "Qual e a senha de administrador do switch core?"),
    ("redes", "Qual e a velocidade contratada do link principal de internet?"),
    ("redes", "Quantos access points de Wi-Fi existem no galpao?"),
    ("redes", "Qual e o modelo exato do roteador da filial?"),
    ("redes", "Qual e o custo mensal do link de contingencia?"),
    ("active_directory", "Quantos usuarios ativos existem hoje no dominio?"),
    ("active_directory", "Qual e o nome do servidor controlador de dominio principal?"),
    ("active_directory", "Qual e a senha da conta de servico do backup?"),
    ("active_directory", "Em que ano o dominio foi migrado para a versao atual?"),
    ("active_directory", "Quantos grupos de seguranca existem no total?"),
    ("active_directory", "Qual e o tamanho atual da base do Active Directory em GB?"),
    ("docker", "Quantos containers rodam hoje no servidor de aplicacoes?"),
    ("docker", "Qual e a versao exata do Docker instalada em producao?"),
    ("docker", "Qual servico interno consome mais memoria hoje?"),
    ("docker", "Qual e o endereco do registro privado de imagens?"),
    ("docker", "Quantos servicos internos existem no total?"),
    ("docker", "Qual foi o ultimo servico migrado para container?"),
    ("backup", "Qual e o tamanho total atual de todos os backups somados?"),
    ("backup", "Qual e a marca do equipamento de armazenamento do backup?"),
    ("backup", "Quanto custa por mes a copia externa de backup?"),
    ("backup", "Qual foi a data do ultimo teste de restauracao realizado?"),
    ("backup", "Quantas maquinas virtuais existem no ambiente?"),
    ("backup", "Qual e a taxa de compressao media dos backups diarios?"),
    ("monitoramento", "Quantos servidores sao monitorados pelo Zabbix hoje?"),
    ("monitoramento", "Qual e o nome de quem esta de plantao neste fim de semana?"),
    ("monitoramento", "Qual foi o ultimo incidente critico registrado?"),
    ("monitoramento", "Quantos chamados de suporte foram abertos no mes passado?"),
    ("monitoramento", "Qual e a versao atual do Zabbix em uso?"),
    ("monitoramento", "Quantos ativos constam no inventario hoje?"),
]

PROCEDURE = {
    "redes": "Antes de mexer, registre um chamado com o sintoma e o horario. Confirme o estado atual no equipamento, aplique a mudanca em janela combinada e valide com um teste de conectividade de uma estacao comum. Se o teste falhar, reverta a mudanca e escale com o log anexado ao chamado.",
    "active_directory": "Trabalhe sempre a partir de um chamado aprovado. Confira a unidade organizacional correta antes de salvar, documente o que foi alterado e valide com um logon de teste. Nunca compartilhe senha de administrador nem crie conta fora do padrao.",
    "docker": "Antes de subir ou atualizar um servico, confira o arquivo compose e a versao fixa da imagem. Suba o servico, acompanhe os logs por alguns minutos e valide a pagina ou o endpoint interno. Se algo falhar, volte para a imagem anterior e registre no chamado.",
    "backup": "Confira o relatorio do job antes de considerar o backup valido. Falha de backup nao se resolve apagando o alerta: identifique a causa, rode o job de novo e so feche o chamado com um backup concluido e registrado.",
    "monitoramento": "Alerta nao e ruido: confirme o sintoma, registre o horario de inicio e siga o escalonamento se nao resolver no primeiro nivel. Ao fechar, anote a causa e o que foi feito para o proximo plantao nao comecar do zero.",
}


def normalize(text: str) -> str:
    text = unicodedata.normalize("NFKD", text.lower())
    text = "".join(c for c in text if not unicodedata.combining(c))
    return re.sub(r"[^a-z0-9]+", " ", text).strip()


def build():
    corpus, questions = [], []
    for i, (domain, title, context, facts) in enumerate(DOCS, 1):
        doc_id = f"doc_{i:03d}"
        body = " ".join([context] + [f[2] for f in facts] + [PROCEDURE[domain]])
        corpus.append({"doc_id": doc_id, "domain": domain, "title": title, "text": body})
        for question, answer, _sentence in facts:
            questions.append({
                "id": f"q_{len(questions) + 1:03d}", "question_ptbr": question,
                "answerable": True, "question_type": "answerable", "domain": domain,
                "gold_doc_id": doc_id, "expected_answer": answer,
            })
    for question in TOPIC_ABSENT:
        questions.append({
            "id": f"q_{len(questions) + 1:03d}", "question_ptbr": question,
            "answerable": False, "question_type": "topic_absent", "domain": "fora_do_corpus",
            "gold_doc_id": "", "expected_answer": "",
        })
    for domain, question in DETAIL_MISSING:
        questions.append({
            "id": f"q_{len(questions) + 1:03d}", "question_ptbr": question,
            "answerable": False, "question_type": "detail_missing", "domain": domain,
            "gold_doc_id": "", "expected_answer": "",
        })
    return corpus, questions


def validate(corpus, questions):
    assert len(corpus) == 30, len(corpus)
    assert Counter(d["domain"] for d in corpus) == Counter(
        {"redes": 6, "active_directory": 6, "docker": 6, "backup": 6, "monitoramento": 6})
    assert len(questions) == 120, len(questions)
    types = Counter(q["question_type"] for q in questions)
    assert types == {"answerable": 60, "topic_absent": 30, "detail_missing": 30}, types
    by_id = {d["doc_id"]: d for d in corpus}
    assert len(by_id) == 30
    for q in questions:
        if q["answerable"]:
            assert q["gold_doc_id"] in by_id, q
            assert normalize(q["expected_answer"]) in normalize(by_id[q["gold_doc_id"]]["text"]), q
        else:
            assert q["gold_doc_id"] == "" and q["expected_answer"] == "", q
    gold_counts = Counter(q["gold_doc_id"] for q in questions if q["answerable"])
    assert set(gold_counts.values()) == {2} and len(gold_counts) == 30, gold_counts
    texts = " ".join(d["text"] + d["title"] for d in corpus)
    assert not re.search(r"[\w.]+@[\w.]+|\d{3}\.\d{3}\.\d{3}-\d{2}", texts), "PII no corpus"
    print(f"Generated and validated {len(corpus)} documents and {len(questions)} questions "
          f"(60 answerable / 30 topic_absent / 30 detail_missing)")
    print("dominios do corpus:", dict(Counter(d["domain"] for d in corpus)))
    print("tipos de pergunta:", dict(types))


def write_csv_jsonl(rows, stem):
    with (HERE / f"{stem}.csv").open("w", newline="", encoding="utf-8") as fh:
        writer = csv.DictWriter(fh, fieldnames=list(rows[0].keys()))
        writer.writeheader()
        writer.writerows(rows)
    with (HERE / f"{stem}.jsonl").open("w", encoding="utf-8") as fh:
        for row in rows:
            fh.write(json.dumps(row, ensure_ascii=False) + "\n")


if __name__ == "__main__":
    corpus, questions = build()
    validate(corpus, questions)
    write_csv_jsonl(corpus, "ptbr_infra_rag_corpus_30")
    write_csv_jsonl(questions, "ptbr_infra_rag_questions_120")
