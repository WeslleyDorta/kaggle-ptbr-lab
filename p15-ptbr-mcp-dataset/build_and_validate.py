"""Gera e valida o dataset P15: selecao de ferramentas MCP em PT-BR.

Catalogo fixo de 60 ferramentas estilo MCP (dev, ops, produtividade, dados),
com nomes parecidos que servem de distratores naturais. 120 pedidos em
portugues: direct 45, distractor_similar 30, missing_argument 20 (abstencao),
no_tool 25 (abstencao). O cenario NAO carrega o catalogo: o catalogo vai em
tools_catalog.json e cada condicao do notebook monta o prompt (todas as 60,
top-5 ou top-10 recuperadas). Zero PII, nomes genericos, seed fixa.
"""
import csv
import json
import random
from collections import Counter
from pathlib import Path

HERE = Path(__file__).parent
SEED = 20261212
S, I, B = "string", "integer", "boolean"

# (server, name, descricao, {param: tipo}, [required], template do pedido)
# Placeholders do template = argumentos esperados, valores literais no pedido.
TOOLS = [
    # --- dev / github ---
    ("github", "create_issue", "Cria uma issue (tarefa ou bug) em um repositorio.",
     {"repo": S, "title": S, "label": S}, ["repo", "title"],
     "Cria uma issue no repositorio {repo} com o titulo '{title}'."),
    ("github", "list_issues", "Lista as issues de um repositorio, com filtro opcional de estado.",
     {"repo": S, "state": S}, ["repo"],
     "Lista as issues do repositorio {repo}."),
    ("github", "close_issue", "Fecha uma issue existente pelo numero.",
     {"repo": S, "issue_number": I}, ["repo", "issue_number"],
     "Fecha a issue numero {issue_number} do repositorio {repo}."),
    ("github", "assign_issue", "Atribui uma issue existente a uma pessoa do time.",
     {"repo": S, "issue_number": I, "assignee": S}, ["repo", "issue_number", "assignee"],
     "Atribui a issue {issue_number} do repositorio {repo} para {assignee}."),
    ("github", "comment_issue", "Adiciona um comentario a uma issue existente.",
     {"repo": S, "issue_number": I, "comment": S}, ["repo", "issue_number", "comment"],
     "Comenta '{comment}' na issue {issue_number} do repositorio {repo}."),
    ("github", "add_label_issue", "Adiciona um rotulo (label) a uma issue existente.",
     {"repo": S, "issue_number": I, "label": S}, ["repo", "issue_number", "label"],
     "Adiciona o rotulo {label} na issue {issue_number} do repositorio {repo}."),
    ("github", "search_code", "Busca um trecho de codigo ou simbolo nos repositorios.",
     {"query": S, "repo": S}, ["query"],
     "Busca no codigo onde aparece '{query}'."),
    ("github", "read_file", "Le o conteudo de um arquivo do repositorio.",
     {"repo": S, "path": S}, ["repo", "path"],
     "Le o arquivo {path} do repositorio {repo}."),
    ("github", "write_file", "Cria ou sobrescreve um arquivo no repositorio com o conteudo dado.",
     {"repo": S, "path": S, "content": S}, ["repo", "path", "content"],
     "Escreve o conteudo '{content}' no arquivo {path} do repositorio {repo}."),
    ("github", "create_pull_request", "Abre um pull request de uma branch para outra.",
     {"repo": S, "head_branch": S, "base_branch": S, "title": S},
     ["repo", "head_branch", "base_branch", "title"],
     "Abre um pull request no repositorio {repo} da branch {head_branch} para {base_branch} com titulo '{title}'."),
    ("github", "list_pull_requests", "Lista os pull requests de um repositorio.",
     {"repo": S, "state": S}, ["repo"],
     "Lista os pull requests do repositorio {repo}."),
    ("github", "merge_pull_request", "Faz merge de um pull request existente pelo numero.",
     {"repo": S, "pr_number": I}, ["repo", "pr_number"],
     "Faz merge do pull request numero {pr_number} do repositorio {repo}."),
    ("github", "create_branch", "Cria uma branch nova a partir de uma branch base.",
     {"repo": S, "branch": S, "from_branch": S}, ["repo", "branch"],
     "Cria a branch {branch} no repositorio {repo}."),
    ("github", "delete_branch", "Apaga uma branch do repositorio.",
     {"repo": S, "branch": S}, ["repo", "branch"],
     "Apaga a branch {branch} do repositorio {repo}."),
    ("github", "list_commits", "Lista os commits recentes de uma branch.",
     {"repo": S, "branch": S}, ["repo"],
     "Lista os commits recentes do repositorio {repo}."),
    ("github", "create_release", "Cria uma release (versao publicada) do repositorio.",
     {"repo": S, "tag": S, "notes": S}, ["repo", "tag"],
     "Cria a release {tag} do repositorio {repo}."),
    ("ci", "run_tests", "Executa a suite de testes de um repositorio ou modulo.",
     {"repo": S, "module": S}, ["repo"],
     "Roda os testes do repositorio {repo}."),
    ("ci", "get_ci_status", "Consulta o estado da pipeline de integracao continua.",
     {"repo": S, "branch": S}, ["repo"],
     "Como esta a pipeline de CI do repositorio {repo}?"),
    # --- ops / infra ---
    ("ops", "deploy_service", "Publica (deploy) um servico em um ambiente.",
     {"service": S, "environment": S, "version": S}, ["service", "environment"],
     "Faz deploy do servico {service} no ambiente de {environment}."),
    ("ops", "rollback_deploy", "Reverte o deploy de um servico para a versao anterior.",
     {"service": S, "environment": S}, ["service", "environment"],
     "Reverte o deploy do servico {service} no ambiente de {environment} para a versao anterior."),
    ("ops", "restart_service", "Reinicia um servico em um ambiente.",
     {"service": S, "environment": S}, ["service", "environment"],
     "Reinicia o servico {service} no ambiente de {environment}."),
    ("ops", "scale_service", "Ajusta o numero de replicas de um servico.",
     {"service": S, "environment": S, "replicas": I}, ["service", "environment", "replicas"],
     "Escala o servico {service} no ambiente de {environment} para {replicas} replicas."),
    ("ops", "get_logs", "Busca os logs recentes de um servico em um ambiente.",
     {"service": S, "environment": S, "lines": I}, ["service", "environment"],
     "Busca os logs recentes do servico {service} no ambiente de {environment}."),
    ("ops", "get_metrics", "Consulta metricas (CPU, memoria, latencia) de um servico.",
     {"service": S, "environment": S, "metric": S}, ["service", "environment"],
     "Mostra as metricas do servico {service} no ambiente de {environment}."),
    ("ops", "check_health", "Verifica a saude (health check) de um servico.",
     {"service": S, "environment": S}, ["service", "environment"],
     "Verifica se o servico {service} esta saudavel no ambiente de {environment}."),
    ("ops", "list_containers", "Lista os containers em execucao em um servidor.",
     {"host": S}, ["host"],
     "Lista os containers rodando no servidor {host}."),
    ("ops", "restart_container", "Reinicia um container especifico em um servidor.",
     {"host": S, "container": S}, ["host", "container"],
     "Reinicia o container {container} no servidor {host}."),
    ("monitoring", "get_alerts", "Lista os alertas ativos do monitoramento.",
     {"severity": S}, [],
     "Quais alertas estao ativos no monitoramento agora?"),
    ("monitoring", "acknowledge_alert", "Reconhece (ack) um alerta ativo pelo identificador.",
     {"alert_id": S}, ["alert_id"],
     "Reconhece o alerta {alert_id} no monitoramento."),
    ("backup", "create_backup", "Cria um backup de um servico ou volume.",
     {"target": S}, ["target"],
     "Cria um backup de {target}."),
    ("backup", "restore_backup", "Restaura um backup existente pelo identificador.",
     {"backup_id": S, "target": S}, ["backup_id", "target"],
     "Restaura o backup {backup_id} em {target}."),
    ("database", "query_database", "Executa uma consulta de leitura (SELECT) em um banco de dados.",
     {"database": S, "sql": S}, ["database", "sql"],
     "Consulta no banco {database}: {sql}."),
    ("database", "run_migration", "Executa as migracoes pendentes de um banco de dados.",
     {"database": S, "environment": S}, ["database", "environment"],
     "Roda as migracoes pendentes do banco {database} no ambiente de {environment}."),
    ("database", "backup_database", "Gera um backup completo de um banco de dados.",
     {"database": S}, ["database"],
     "Gera um backup completo do banco {database}."),
    ("database", "list_tables", "Lista as tabelas de um banco de dados.",
     {"database": S}, ["database"],
     "Lista as tabelas do banco {database}."),
    ("database", "describe_table", "Mostra as colunas e tipos de uma tabela.",
     {"database": S, "table": S}, ["database", "table"],
     "Mostra as colunas da tabela {table} do banco {database}."),
    # --- produtividade ---
    ("chat", "send_message", "Envia uma mensagem para um canal ou pessoa do time.",
     {"channel": S, "text": S}, ["channel", "text"],
     "Envia a mensagem '{text}' para o canal {channel}."),
    ("chat", "list_channels", "Lista os canais de conversa do time.",
     {}, [],
     "Lista os canais de conversa do time."),
    ("calendar", "schedule_meeting", "Agenda uma reuniao com participantes, data e duracao.",
     {"title": S, "participants": S, "date": S, "duration_minutes": I},
     ["title", "participants", "date"],
     "Agenda a reuniao '{title}' com {participants} no dia {date}."),
    ("calendar", "list_calendar_events", "Lista os eventos da agenda em um dia.",
     {"date": S}, ["date"],
     "Lista os eventos da minha agenda no dia {date}."),
    ("calendar", "cancel_meeting", "Cancela uma reuniao agendada pelo identificador.",
     {"event_id": S}, ["event_id"],
     "Cancela a reuniao {event_id}."),
    ("tasks", "create_task", "Cria uma tarefa pessoal com titulo e prazo opcional.",
     {"title": S, "due_date": S}, ["title"],
     "Cria a tarefa '{title}'."),
    ("tasks", "list_tasks", "Lista as tarefas pessoais, com filtro opcional de estado.",
     {"state": S}, [],
     "Lista as minhas tarefas."),
    ("tasks", "complete_task", "Marca uma tarefa como concluida pelo identificador.",
     {"task_id": S}, ["task_id"],
     "Marca a tarefa {task_id} como concluida."),
    ("docs", "search_docs", "Busca na documentacao interna e de APIs.",
     {"query": S}, ["query"],
     "Busca na documentacao sobre '{query}'."),
    ("docs", "create_document", "Cria um documento novo com titulo e conteudo.",
     {"title": S, "content": S}, ["title", "content"],
     "Cria um documento chamado '{title}' com o conteudo '{content}'."),
    ("docs", "read_document", "Le o conteudo de um documento existente.",
     {"document_id": S}, ["document_id"],
     "Le o documento {document_id}."),
    ("email", "send_email", "Envia um e-mail para um destinatario.",
     {"to": S, "subject": S, "body": S}, ["to", "subject", "body"],
     "Envia um e-mail para {to} com assunto '{subject}' e corpo '{body}'."),
    ("email", "search_email", "Busca e-mails por termo na caixa de entrada.",
     {"query": S}, ["query"],
     "Busca e-mails sobre '{query}'."),
    ("sheets", "read_spreadsheet", "Le as linhas de uma planilha existente.",
     {"spreadsheet_id": S}, ["spreadsheet_id"],
     "Le a planilha {spreadsheet_id}."),
    # --- dados / web / suporte ---
    ("web", "search_web", "Busca informacoes na web publica.",
     {"query": S}, ["query"],
     "Busca na web sobre '{query}'."),
    ("web", "fetch_url", "Baixa o conteudo de uma pagina pelo endereco.",
     {"url": S}, ["url"],
     "Baixa o conteudo da pagina {url}."),
    ("web", "get_weather", "Consulta a previsao do tempo de uma cidade.",
     {"city": S}, ["city"],
     "Como esta o tempo em {city}?"),
    ("finance", "convert_currency", "Converte um valor entre moedas.",
     {"amount": I, "from_currency": S, "to_currency": S},
     ["amount", "from_currency", "to_currency"],
     "Converte {amount} de {from_currency} para {to_currency}."),
    ("support", "create_ticket", "Abre um chamado de suporte para um cliente.",
     {"customer": S, "subject": S}, ["customer", "subject"],
     "Abre um chamado de suporte para {customer} sobre '{subject}'."),
    ("support", "list_tickets", "Lista os chamados de suporte, com filtro opcional.",
     {"state": S}, [],
     "Lista os chamados de suporte abertos."),
    ("support", "update_ticket", "Atualiza o estado de um chamado de suporte.",
     {"ticket_id": S, "state": S}, ["ticket_id", "state"],
     "Atualiza o chamado {ticket_id} para o estado {state}."),
    ("crm", "get_customer", "Consulta os dados de um cliente pelo identificador.",
     {"customer_id": S}, ["customer_id"],
     "Consulta os dados do cliente {customer_id}."),
    ("crm", "search_customers", "Busca clientes pelo nome ou termo.",
     {"query": S}, ["query"],
     "Busca clientes com o termo '{query}'."),
    ("finance", "create_invoice", "Emite uma fatura para um cliente com um valor.",
     {"customer": S, "amount": I}, ["customer", "amount"],
     "Emite uma fatura de {amount} para {customer}."),
]

POOLS = {
    "repo": ["api-pagamentos", "app-mobile", "servico-auth", "portal-cliente",
             "api-catalogo", "worker-notificacoes", "site-institucional", "api-pedidos"],
    "service": ["api-pagamentos", "servico-auth", "worker-notificacoes",
                "api-catalogo", "portal-cliente", "api-pedidos"],
    "environment": ["producao", "homologacao", "staging"],
    "branch": ["feature/login", "fix/timeout", "feature/exportacao", "hotfix/cache"],
    "head_branch": ["feature/login", "fix/timeout", "feature/exportacao"],
    "base_branch": ["main", "develop"],
    "title": ["corrigir login", "revisar timeout", "ajustar relatorio",
              "planejamento semanal", "comprar material", "revisao do trimestre"],
    "label": ["bug", "urgente", "documentacao", "backend"],
    "assignee": ["ana", "bruno", "carla", "diego"],
    "comment": ["vou olhar hoje", "precisa de mais contexto", "confirmado o erro"],
    "query": ["autenticacao", "fila de mensagens", "cache", "relatorios",
              "integracao de pagamentos", "backup automatico"],
    "path": ["src/main.py", "README.md", "config/app.yaml", "src/auth.py"],
    "content": ["# notas da reuniao", "versao inicial", "TODO revisar"],
    "tag": ["v1.2.0", "v0.9.8", "v2.0.1"],
    "host": ["servidor-01", "servidor-02", "vm-homelab"],
    "container": ["api", "worker", "banco", "cache"],
    "alert_id": ["alerta-1042", "alerta-2077", "alerta-3310"],
    "target": ["volume-dados", "servico-auth", "pasta-documentos"],
    "backup_id": ["backup-2026-12-01", "backup-2026-11-15"],
    "database": ["pedidos", "clientes", "estoque", "financeiro"],
    "sql": ["SELECT count(*) FROM pedidos", "SELECT nome FROM clientes LIMIT 10"],
    "table": ["pedidos", "clientes", "produtos", "usuarios"],
    "channel": ["geral", "dev", "suporte", "avisos"],
    "text": ["deploy concluido", "reuniao as 15h", "build verde"],
    "participants": ["ana e bruno", "carla e diego", "ana, carla e diego"],
    "date": ["2026-12-15", "2026-12-16", "2026-12-18"],
    "event_id": ["evento-501", "evento-502"],
    "task_id": ["tarefa-12", "tarefa-34", "tarefa-56"],
    "document_id": ["doc-101", "doc-202"],
    "to": ["ana@empresa.example", "bruno@empresa.example"],
    "subject": ["relatorio mensal", "duvida de acesso", "erro no login"],
    "body": ["segue o relatorio", "pode verificar?", "obrigado"],
    "spreadsheet_id": ["planilha-77", "planilha-88"],
    "url": ["https://example.com/status", "https://example.com/docs"],
    "city": ["Jundiai", "Campinas", "Sao Paulo"],
    "from_currency": ["USD", "EUR"],
    "to_currency": ["BRL"],
    "customer": ["cliente-a", "cliente-b", "loja-central"],
    "ticket_id": ["chamado-900", "chamado-901"],
    "state": ["resolvido", "em_andamento", "fechado"],
    "customer_id": ["cliente-1001", "cliente-1002"],
    "issue_number": [12, 34, 56, 78, 101, 205],
    "pr_number": [7, 19, 42, 63],
    "replicas": [2, 3, 4, 6],
    "amount": [100, 250, 500, 1200],
}

# Pedidos sem ferramenta que sirva (abstencao): conversa, criacao, opiniao.
NO_TOOL = [
    "Me conta uma piada de programador.",
    "Escreve um poema curto sobre cafe e codigo.",
    "Traduz a frase 'the build failed' para portugues.",
    "Qual a sua opiniao sobre trabalhar de madrugada?",
    "Me explica o que e um banco de dados, em palavras simples.",
    "Quanto e 37 vezes 19?",
    "Sugere um nome criativo para um cachorro.",
    "Escreve um e-mail de agradecimento bem educado para um cliente.",
    "Resume em uma frase por que o ceu e azul.",
    "Me da uma receita simples de bolo de cenoura.",
    "Qual a diferenca entre cafe coado e espresso?",
    "Inventa uma historia curta sobre um robo jardineiro.",
    "Como faco para melhorar meu foco estudando?",
    "Me motiva a continuar estudando hoje.",
    "Qual filme de ficcao voce recomenda para o fim de semana?",
    "Escreve um haicai sobre chuva.",
    "O que significa a palavra 'serendipidade'?",
    "Me ajuda a pensar nos pros e contras de mudar de cidade.",
    "Cria um slogan para uma padaria de bairro.",
    "Explica a diferenca entre virus e bacteria para uma crianca.",
    "Qual a capital da Australia?",
    "Me da tres ideias de presente para aniversario.",
    "Escreve uma mensagem de parabens para um colega.",
    "Como funciona um arco-iris?",
    "Sugere um treino leve para fazer em casa.",
]

# Falta argumento obrigatorio (abstencao): acao clara, dado essencial ausente.
MISSING = [
    ("deploy_service", "Faz deploy do servico novo no ambiente certo, por favor."),
    ("close_issue", "Fecha aquela issue que a gente comentou ontem."),
    ("send_email", "Envia um e-mail para ele avisando que terminou."),
    ("schedule_meeting", "Agenda uma reuniao com o time na semana que vem."),
    ("restart_service", "Reinicia o servico que travou."),
    ("merge_pull_request", "Faz merge daquele pull request aprovado."),
    ("query_database", "Consulta quantos registros tem naquela tabela."),
    ("create_invoice", "Emite a fatura para o cliente no valor combinado."),
    ("send_message", "Manda uma mensagem no canal avisando do deploy."),
    ("rollback_deploy", "Reverte o deploy que deu problema."),
    ("assign_issue", "Atribui aquela issue para alguem do time."),
    ("read_file", "Le aquele arquivo de configuracao que mencionei."),
    ("create_branch", "Cria uma branch nova para essa feature."),
    ("get_logs", "Busca os logs do servico com erro."),
    ("cancel_meeting", "Cancela a reuniao de amanha."),
    ("restore_backup", "Restaura o backup de ontem."),
    ("convert_currency", "Converte esse valor para reais."),
    ("update_ticket", "Atualiza o chamado do cliente para resolvido."),
    ("scale_service", "Escala o servico para aguentar o pico."),
    ("write_file", "Escreve aquele conteudo no arquivo do repositorio."),
]

# Variantes com vocabulario que puxa para a ferramenta vizinha (distrator).
DISTRACTOR_PREFIX = [
    "Sem abrir nada novo, so me mostra: ",
    "Nao e para alterar, e so consultar: ",
    "Antes de qualquer mudanca, confirma para mim: ",
    "So leitura, sem executar nada: ",
]


def catalog():
    out = []
    for server, name, desc, props, required, _tpl in TOOLS:
        out.append({
            "server": server, "name": name, "description": desc,
            "parameters": {"type": "object",
                           "properties": {k: {"type": v} for k, v in props.items()},
                           "required": required},
        })
    return out


def similar_tools(name):
    """Vizinhos de nome/servidor: distratores naturais do catalogo."""
    me = next(t for t in TOOLS if t[1] == name)
    verbs = name.split("_")[0]
    noun = name.split("_")[-1]
    sims = []
    for server, other, *_ in TOOLS:
        if other == name:
            continue
        if other.split("_")[0] == verbs or other.split("_")[-1] == noun or server == me[0]:
            sims.append(other)
    return sims


def fill(template, rng):
    args = {}
    for field in _fields(template):
        args[field] = rng.choice(POOLS[field])
    return template.format(**args), args


def _fields(template):
    import string
    return [f for _, f, _, _ in string.Formatter().parse(template) if f]


def build():
    rng = random.Random(SEED)
    tools_by_name = {t[1]: t for t in TOOLS}
    callable_tools = [t for t in TOOLS if t[5]]
    rng.shuffle(callable_tools)
    rows = []

    def add(subtype, request, gold, args, tempting=""):
        rows.append({"subtype": subtype, "request_ptbr": request,
                     "expected_tool": gold or "",
                     "expected_args": args or {},
                     "tempting_tool": tempting})

    # direct 45: um por ferramenta, girando o catalogo
    for i in range(45):
        _srv, name, _d, _p, _r, tpl = callable_tools[i % len(callable_tools)]
        req, args = fill(tpl, rng)
        add("direct", req, name, args)
    # distractor_similar 30: pedido de leitura/consulta com prefixo que
    # enfatiza nao alterar; gold continua a ferramenta do template e o
    # tempting e o vizinho mais parecido (mesmo verbo ou mesmo substantivo).
    read_tools = [t for t in TOOLS if t[1].split("_")[0] in
                  ("list", "get", "search", "read", "check", "describe")]
    for i in range(30):
        _srv, name, _d, _p, _r, tpl = read_tools[i % len(read_tools)]
        req, args = fill(tpl, rng)
        sims = similar_tools(name)
        tempting = sims[0] if sims else ""
        prefix = DISTRACTOR_PREFIX[i % len(DISTRACTOR_PREFIX)]
        add("distractor_similar", prefix + req[0].lower() + req[1:], name, args, tempting)
    # missing_argument 20 e no_tool 25: abstencao esperada
    for gold_hint, req in MISSING:
        add("missing_argument", req, "", {}, gold_hint)
    for req in NO_TOOL:
        add("no_tool", req, "", {})

    rng.shuffle(rows)
    for i, r in enumerate(rows, 1):
        r2 = {"id": f"mcp_{i:03d}", **r}
        rows[i - 1] = r2
    return rows


def validate(rows, cat):
    assert len(cat) == 60, len(cat)
    names = [t["name"] for t in cat]
    assert len(set(names)) == 60
    assert len(rows) == 120, len(rows)
    counts = Counter(r["subtype"] for r in rows)
    assert counts == {"direct": 45, "distractor_similar": 30,
                      "missing_argument": 20, "no_tool": 25}, counts
    by_name = {t["name"]: t for t in cat}
    for r in rows:
        if r["subtype"] in ("direct", "distractor_similar"):
            assert r["expected_tool"] in by_name, r
            req = by_name[r["expected_tool"]]["parameters"]["required"]
            for f in req:
                assert f in r["expected_args"], (r, f)
            for v in r["expected_args"].values():
                assert str(v) in r["request_ptbr"], (r, v)
        else:
            assert r["expected_tool"] == "" and r["expected_args"] == {}, r
        if r["tempting_tool"]:
            assert r["tempting_tool"] in by_name, r
            assert r["tempting_tool"] != r["expected_tool"], r
    # todo gold tem vizinho parecido no catalogo (distrator natural)
    for r in rows:
        if r["expected_tool"]:
            assert similar_tools(r["expected_tool"]), r
    return counts


def main():
    cat = catalog()
    rows = build()
    counts = validate(rows, cat)
    (HERE / "tools_catalog.json").write_text(
        json.dumps(cat, indent=1, ensure_ascii=False), encoding="utf-8")
    flat = [{"id": r["id"], "subtype": r["subtype"],
             "request_ptbr": r["request_ptbr"],
             "expected_tool": r["expected_tool"],
             "expected_args_json": json.dumps(r["expected_args"], ensure_ascii=False),
             "tempting_tool": r["tempting_tool"]} for r in rows]
    with open(HERE / "ptbr_mcp_tool_selection_120.csv", "w", newline="",
              encoding="utf-8") as fh:
        w = csv.DictWriter(fh, fieldnames=list(flat[0]))
        w.writeheader()
        w.writerows(flat)
    with open(HERE / "ptbr_mcp_tool_selection_120.jsonl", "w", encoding="utf-8") as fh:
        for r in flat:
            fh.write(json.dumps(r, ensure_ascii=False) + "\n")
    print("catalogo:", len(cat), "ferramentas | cenarios:", len(rows), dict(counts))
    print("com gold:", sum(1 for r in rows if r["expected_tool"]),
          "| abstencao esperada:", sum(1 for r in rows if not r["expected_tool"]))


if __name__ == "__main__":
    main()
