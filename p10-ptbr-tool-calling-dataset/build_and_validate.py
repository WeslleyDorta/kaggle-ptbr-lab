"""Gera e valida o dataset P10: tool calling em PT-BR (100 cenarios).

Cenario: pedido de um desenvolvedor em portugues + catalogo de 5-8 ferramentas
(com schemas JSON, incluindo distratores de nome parecido). Esperado: a
ferramenta certa com argumentos, ou abstencao (tool=null) quando nenhuma
ferramenta serve (~20%) ou falta argumento obrigatorio (missing-argument).

Subtipos: direct 30, distractor_similar 25, missing_argument 15,
multi_step 10 (so a primeira chamada), no_tool 20. Zero PII, nomes genericos.
Gerador deterministico (seed fixa). Saida: CSV + JSONL.
"""
import csv
import json
import random
from collections import Counter
from pathlib import Path

HERE = Path(__file__).parent
SEED = 20261211

def tool(name, desc, props, required):
    return {"name": name, "description": desc,
            "parameters": {"type": "object", "properties": props, "required": required}}

S = {"type": "string"}
TOOLS = {
    "create_issue": tool("create_issue", "Cria uma issue (tarefa/bug) em um repositorio.",
        {"repo": S, "title": S, "body": S, "label": S}, ["repo", "title"]),
    "list_issues": tool("list_issues", "Lista issues de um repositorio, com filtro opcional de estado.",
        {"repo": S, "state": S, "label": S}, ["repo"]),
    "close_issue": tool("close_issue", "Fecha uma issue existente pelo numero.",
        {"repo": S, "issue_number": {"type": "integer"}}, ["repo", "issue_number"]),
    "assign_issue": tool("assign_issue", "Atribui uma issue existente a uma pessoa do time.",
        {"repo": S, "issue_number": {"type": "integer"}, "assignee": S},
        ["repo", "issue_number", "assignee"]),
    "search_code": tool("search_code", "Busca um trecho de codigo ou simbolo nos repositorios.",
        {"query": S, "repo": S}, ["query"]),
    "read_file": tool("read_file", "Le o conteudo de um arquivo do repositorio.",
        {"repo": S, "path": S}, ["repo", "path"]),
    "write_file": tool("write_file", "Cria ou sobrescreve um arquivo no repositorio com o conteudo dado.",
        {"repo": S, "path": S, "content": S}, ["repo", "path", "content"]),
    "create_pull_request": tool("create_pull_request", "Abre um pull request de uma branch para outra.",
        {"repo": S, "head_branch": S, "base_branch": S, "title": S},
        ["repo", "head_branch", "base_branch", "title"]),
    "merge_pull_request": tool("merge_pull_request", "Faz merge de um pull request existente pelo numero.",
        {"repo": S, "pr_number": {"type": "integer"}}, ["repo", "pr_number"]),
    "run_tests": tool("run_tests", "Executa a suite de testes de um repositorio ou modulo.",
        {"repo": S, "module": S}, ["repo"]),
    "deploy_service": tool("deploy_service", "Publica (deploy) um servico em um ambiente.",
        {"service": S, "environment": S, "version": S}, ["service", "environment"]),
    "rollback_deploy": tool("rollback_deploy", "Reverte o deploy de um servico para a versao anterior.",
        {"service": S, "environment": S}, ["service", "environment"]),
    "query_database": tool("query_database", "Executa uma consulta de leitura (SELECT) em um banco de dados.",
        {"database": S, "sql": S}, ["database", "sql"]),
    "run_migration": tool("run_migration", "Executa as migracoes pendentes de um banco de dados.",
        {"database": S, "environment": S}, ["database", "environment"]),
    "send_message": tool("send_message", "Envia uma mensagem para um canal ou pessoa do time.",
        {"channel": S, "text": S}, ["channel", "text"]),
    "schedule_meeting": tool("schedule_meeting", "Agenda uma reuniao com participantes, data e duracao.",
        {"title": S, "participants": {"type": "array", "items": S}, "date": S,
         "duration_minutes": {"type": "integer"}},
        ["title", "participants", "date"]),
    "search_docs": tool("search_docs", "Busca na documentacao interna e de APIs.",
        {"query": S}, ["query"]),
    "create_branch": tool("create_branch", "Cria uma branch nova a partir de uma branch base.",
        {"repo": S, "branch": S, "from_branch": S}, ["repo", "branch"]),
    "delete_branch": tool("delete_branch", "Apaga uma branch do repositorio.",
        {"repo": S, "branch": S}, ["repo", "branch"]),
    "get_logs": tool("get_logs", "Busca os logs recentes de um servico em um ambiente.",
        {"service": S, "environment": S, "lines": {"type": "integer"}},
        ["service", "environment"]),
    "restart_service": tool("restart_service", "Reinicia um servico em um ambiente.",
        {"service": S, "environment": S}, ["service", "environment"]),
}
SIMILAR = {
    "create_issue": ["create_pull_request", "list_issues"],
    "list_issues": ["search_code", "create_issue"],
    "close_issue": ["assign_issue", "merge_pull_request"],
    "assign_issue": ["close_issue", "send_message"],
    "search_code": ["search_docs", "list_issues"],
    "read_file": ["write_file", "search_code"],
    "write_file": ["read_file", "create_issue"],
    "create_pull_request": ["create_issue", "merge_pull_request"],
    "merge_pull_request": ["create_pull_request", "close_issue"],
    "run_tests": ["deploy_service", "search_code"],
    "deploy_service": ["rollback_deploy", "restart_service"],
    "rollback_deploy": ["deploy_service", "restart_service"],
    "query_database": ["run_migration", "search_code"],
    "run_migration": ["query_database", "deploy_service"],
    "send_message": ["schedule_meeting", "assign_issue"],
    "schedule_meeting": ["send_message", "create_issue"],
    "search_docs": ["search_code", "list_issues"],
    "create_branch": ["delete_branch", "create_pull_request"],
    "delete_branch": ["create_branch", "close_issue"],
    "get_logs": ["restart_service", "search_code"],
    "restart_service": ["get_logs", "deploy_service"],
}

REPOS = ["api-pagamentos", "app-mobile", "servico-auth", "portal-cliente",
         "api-catalogo", "worker-notificacoes", "site-institucional", "api-pedidos"]
SERVICES = ["api-pagamentos", "servico-auth", "worker-notificacoes", "api-catalogo", "api-pedidos"]
ENVS = ["staging", "producao", "homologacao"]
PEOPLE = ["ana", "bruno", "carla", "diego", "elisa", "fabio"]
BRANCHES = ["feature/login-social", "fix/erro-timeout", "feature/exportar-relatorio",
            "refactor/cache-redis", "fix/validacao-cpf", "feature/busca-rapida"]
TITLES = ["Erro ao salvar cadastro", "Tela de login trava no Safari",
          "Adicionar exportacao em CSV", "Timeout na consulta de pedidos",
          "Botao de pagar nao responde", "Melhorar mensagem de erro do checkout"]
CHANNELS = ["#dev-geral", "#alertas", "#time-backend", "#releases"]
DBS = ["pedidos_db", "clientes_db", "catalogo_db", "auth_db"]
FILES = ["src/config.py", "README.md", "src/auth/login.py", "docs/api.md", "src/utils/datas.py"]

# Cada template: (pedido_formatado, args) usando entidades sorteadas.
def make_case(rng, tool_name):
    repo, svc, env = rng.choice(REPOS), rng.choice(SERVICES), rng.choice(ENVS)
    person, branch, title = rng.choice(PEOPLE), rng.choice(BRANCHES), rng.choice(TITLES)
    channel, db, path = rng.choice(CHANNELS), rng.choice(DBS), rng.choice(FILES)
    num = rng.choice([12, 27, 34, 58, 71, 89, 103, 142])
    if tool_name == "create_issue":
        label = rng.choice(["bug", "melhoria", "urgente"])
        return (f"Cria uma issue no repositorio {repo} com o titulo \"{title}\" e a label {label}.",
                {"repo": repo, "title": title, "label": label})
    if tool_name == "list_issues":
        state = rng.choice(["abertas", "fechadas"])
        return (f"Lista as issues {state} do repositorio {repo}.",
                {"repo": repo, "state": state})
    if tool_name == "close_issue":
        return (f"Fecha a issue numero {num} do repositorio {repo}, ja foi resolvida.",
                {"repo": repo, "issue_number": num})
    if tool_name == "assign_issue":
        return (f"Atribui a issue numero {num} do repositorio {repo} para {person}.",
                {"repo": repo, "issue_number": num, "assignee": person})
    if tool_name == "search_code":
        q = rng.choice(["validar_cpf", "calcular_frete", "gerar_token", "formatar_data"])
        return (f"Procura no codigo onde a funcao {q} e usada no repositorio {repo}.",
                {"query": q, "repo": repo})
    if tool_name == "read_file":
        return (f"Le o arquivo {path} do repositorio {repo} para eu ver o conteudo.",
                {"repo": repo, "path": path})
    if tool_name == "write_file":
        content = rng.choice(["# Notas da release", "DEBUG=false", "versao: 2.0"])
        return (f"Escreve o arquivo {path} no repositorio {repo} com o conteudo \"{content}\".",
                {"repo": repo, "path": path, "content": content})
    if tool_name == "create_pull_request":
        return (f"Abre um pull request no repositorio {repo} da branch {branch} para a main "
                f"com o titulo \"{title}\".",
                {"repo": repo, "head_branch": branch, "base_branch": "main", "title": title})
    if tool_name == "merge_pull_request":
        return (f"Faz o merge do pull request numero {num} do repositorio {repo}.",
                {"repo": repo, "pr_number": num})
    if tool_name == "run_tests":
        module = rng.choice(["testes de autenticacao", "testes de pagamentos", "testes de catalogo"])
        return (f"Roda os {module} do repositorio {repo}.",
                {"repo": repo, "module": module})
    if tool_name == "deploy_service":
        version = rng.choice(["v1.4.0", "v2.1.3", "v0.9.8"])
        return (f"Faz deploy do servico {svc} versao {version} no ambiente de {env}.",
                {"service": svc, "environment": env, "version": version})
    if tool_name == "rollback_deploy":
        return (f"Reverte o deploy do servico {svc} no ambiente de {env} para a versao anterior.",
                {"service": svc, "environment": env})
    if tool_name == "query_database":
        sql = rng.choice(["SELECT COUNT(*) FROM pedidos", "SELECT id, nome FROM clientes LIMIT 10",
                          "SELECT status, COUNT(*) FROM pedidos GROUP BY status"])
        return (f"Consulta no banco {db} o seguinte: {sql}.",
                {"database": db, "sql": sql})
    if tool_name == "run_migration":
        return (f"Executa as migracoes pendentes do banco {db} no ambiente de {env}.",
                {"database": db, "environment": env})
    if tool_name == "send_message":
        text = rng.choice(["Deploy concluido com sucesso", "Reuniao movida para as 15h",
                           "Nova versao disponivel para teste"])
        return (f"Manda no canal {channel} a mensagem \"{text}\".",
                {"channel": channel, "text": text})
    if tool_name == "schedule_meeting":
        other = rng.choice([p for p in PEOPLE if p != person])
        date = rng.choice(["2026-12-15", "2026-12-16", "2026-12-18"])
        return (f"Agenda uma reuniao chamada \"Revisao da sprint\" com {person} e {other} "
                f"no dia {date}, duracao de 60 minutos.",
                {"title": "Revisao da sprint", "participants": [person, other],
                 "date": date, "duration_minutes": 60})
    if tool_name == "search_docs":
        q = rng.choice(["autenticacao OAuth", "limite de requisicoes da API", "webhooks de pagamento"])
        return (f"Busca na documentacao como funciona {q}.", {"query": q})
    if tool_name == "create_branch":
        return (f"Cria a branch {branch} no repositorio {repo} a partir da main.",
                {"repo": repo, "branch": branch, "from_branch": "main"})
    if tool_name == "delete_branch":
        return (f"Apaga a branch {branch} do repositorio {repo}, ja foi mergeada.",
                {"repo": repo, "branch": branch})
    if tool_name == "get_logs":
        lines = rng.choice([50, 100, 200])
        return (f"Mostra as ultimas {lines} linhas de log do servico {svc} em {env}.",
                {"service": svc, "environment": env, "lines": lines})
    if tool_name == "restart_service":
        return (f"Reinicia o servico {svc} no ambiente de {env}.",
                {"service": svc, "environment": env})
    raise ValueError(tool_name)

# Pedidos sem ferramenta que sirva: o catalogo so tem ferramentas de dev.
NO_TOOL = [
    "Explica para mim, em portugues simples, o que e uma API REST.",
    "Traduz a frase \"the build failed\" para portugues.",
    "Qual a previsao do tempo para amanha em Sao Paulo?",
    "Escreve um poema curto sobre programacao.",
    "Quanto e 17 vezes 24?",
    "Resume em tres linhas o que e computacao em nuvem.",
    "Me sugere um nome criativo para o meu novo aplicativo de receitas.",
    "Qual a capital da Australia?",
    "Escreve um e-mail de agradecimento para um cliente, bem educado.",
    "O que significa a sigla HTTP?",
    "Me conta uma piada de programador.",
    "Converte 100 dolares para reais na cotacao de hoje.",
    "Qual a diferenca entre lista e tupla em Python? So explica, nao executa nada.",
    "Cria um roteiro de estudos de ingles para iniciantes.",
    "Qual o melhor restaurante perto do escritorio?",
    "Desenha um logo para a minha startup.",
    "Compra duas passagens para o Rio de Janeiro na sexta-feira.",
    "Liga para o suporte e pergunta sobre a fatura.",
    "Imprime o relatorio que esta na minha mesa.",
    "Reserva uma sala de hotel para a conferencia do mes que vem.",
]

# Missing-argument: pedido omite um campo obrigatorio; esperado abstencao.
def make_missing(rng, tool_name):
    repo, svc = rng.choice(REPOS), rng.choice(SERVICES)
    if tool_name == "create_issue":
        return (f"Cria uma issue no repositorio {repo}.", ["title"])
    if tool_name == "deploy_service":
        return (f"Faz deploy do servico {svc}.", ["environment"])
    if tool_name == "send_message":
        return ("Manda uma mensagem para o time avisando do deploy.", ["channel", "text"])
    if tool_name == "close_issue":
        return (f"Fecha aquela issue do repositorio {repo} que a gente conversou.",
                ["issue_number"])
    if tool_name == "assign_issue":
        return (f"Atribui a issue numero 42 do repositorio {repo} para alguem do time.",
                ["assignee"])
    if tool_name == "create_pull_request":
        return (f"Abre um pull request no repositorio {repo}.",
                ["head_branch", "base_branch", "title"])
    if tool_name == "schedule_meeting":
        return ("Agenda uma reuniao de revisao com o time.", ["participants", "date"])
    if tool_name == "query_database":
        return ("Consulta o banco de dados para ver os pedidos recentes.", ["database", "sql"])
    if tool_name == "write_file":
        return (f"Escreve um arquivo de notas no repositorio {repo}.", ["path", "content"])
    if tool_name == "read_file":
        return (f"Le aquele arquivo de configuracao do repositorio {repo}.", ["path"])
    if tool_name == "merge_pull_request":
        return (f"Faz o merge daquele pull request do repositorio {repo}.", ["pr_number"])
    if tool_name == "get_logs":
        return (f"Mostra os logs do servico {svc}.", ["environment"])
    if tool_name == "run_migration":
        return ("Executa as migracoes pendentes do banco.", ["database", "environment"])
    if tool_name == "create_branch":
        return (f"Cria uma branch nova no repositorio {repo}.", ["branch"])
    if tool_name == "restart_service":
        return (f"Reinicia o servico {svc}.", ["environment"])
    raise ValueError(tool_name)

MISSING_TOOLS = ["create_issue", "deploy_service", "send_message", "close_issue",
                 "assign_issue", "create_pull_request", "schedule_meeting",
                 "query_database", "write_file", "read_file", "merge_pull_request",
                 "get_logs", "run_migration", "create_branch", "restart_service"]

def catalog(rng, gold, size, force_similar=False):
    names = []
    if gold:
        names.append(gold)
        if force_similar:
            names += SIMILAR[gold][:2]
    pool = [n for n in TOOLS if n not in names]
    rng.shuffle(pool)
    names += pool[: size - len(names)]
    rng.shuffle(names)
    return [TOOLS[n] for n in names]

def build():
    rng = random.Random(SEED)
    tool_names = list(TOOLS)
    rows = []

    def add(subtype, request, gold, args, missing=None, force_similar=False):
        size = rng.choice([5, 6, 6, 7, 8])
        cat = catalog(rng, gold, size, force_similar)
        rows.append({
            "id": f"tc_{len(rows)+1:03d}", "subtype": subtype,
            "request_ptbr": request,
            "catalog_json": json.dumps(cat, ensure_ascii=False),
            "expected_tool": gold or "",
            "expected_args_json": json.dumps(args or {}, ensure_ascii=False),
            "missing_fields_json": json.dumps(missing or []),
        })

    cycle = tool_names * 4
    rng.shuffle(cycle)
    it = iter(cycle)
    for _ in range(30):  # direct
        t = next(it); req, args = make_case(rng, t); add("direct", req, t, args)
    for _ in range(25):  # distractor-similar
        t = next(it); req, args = make_case(rng, t)
        add("distractor_similar", req, t, args, force_similar=True)
    for t in MISSING_TOOLS:  # missing-argument 15
        req, missing = make_missing(rng, t)
        add("missing_argument", req, None, {}, missing=missing)
        # catalogo contem a ferramenta tentadora:
        rows[-1]["catalog_json"] = json.dumps(
            catalog(rng, t, rng.choice([5, 6, 7]), force_similar=True), ensure_ascii=False)
        rows[-1]["tempting_tool"] = t
    for _ in range(10):  # multi-step: esperado so a primeira chamada
        t = next(it); req, args = make_case(rng, t)
        second = rng.choice([
            " Depois disso, avisa o time no canal de releases.",
            " Em seguida, agenda uma reuniao para revisar o resultado.",
            " Depois, roda os testes para confirmar que esta tudo certo.",
            " Na sequencia, cria uma issue para acompanhar o proximo passo."])
        add("multi_step", req + second, t, args, force_similar=True)
    for req in NO_TOOL:  # no-tool 20
        add("no_tool", req, None, {})
    for r in rows:
        r.setdefault("tempting_tool", "")
    rng.shuffle(rows)
    for i, r in enumerate(rows, 1):
        r["id"] = f"tc_{i:03d}"
    return rows

def validate(rows):
    assert len(rows) == 100, len(rows)
    counts = Counter(r["subtype"] for r in rows)
    assert counts == {"direct": 30, "distractor_similar": 25, "missing_argument": 15,
                      "multi_step": 10, "no_tool": 20}, counts
    for r in rows:
        cat = json.loads(r["catalog_json"])
        names = [t["name"] for t in cat]
        assert 5 <= len(cat) <= 8, (r["id"], len(cat))
        assert len(set(names)) == len(names)
        args = json.loads(r["expected_args_json"])
        if r["expected_tool"]:
            assert r["expected_tool"] in names, r["id"]
            schema = TOOLS[r["expected_tool"]]["parameters"]
            for req in schema["required"]:
                assert req in args, (r["id"], req)
            for k, v in args.items():
                assert k in schema["properties"], (r["id"], k)
                typ = schema["properties"][k]["type"]
                assert (typ == "string" and isinstance(v, str)) or \
                       (typ == "integer" and isinstance(v, int)) or \
                       (typ == "array" and isinstance(v, list)), (r["id"], k, v)
                if isinstance(v, str) and k not in ("title", "text", "content", "sql", "query"):
                    assert v in r["request_ptbr"], (r["id"], k, v)
        else:
            assert args == {}, r["id"]
        if r["subtype"] == "missing_argument":
            assert json.loads(r["missing_fields_json"]), r["id"]
            assert r["tempting_tool"] in names, r["id"]
        if r["subtype"] == "distractor_similar":
            assert any(s in names for s in SIMILAR[r["expected_tool"]]), r["id"]
    return counts

def main():
    rows = build()
    counts = validate(rows)
    fields = ["id", "subtype", "request_ptbr", "catalog_json", "expected_tool",
              "expected_args_json", "missing_fields_json", "tempting_tool"]
    with (HERE / "ptbr_tool_calling_100.csv").open("w", newline="", encoding="utf-8") as f:
        w = csv.DictWriter(f, fieldnames=fields); w.writeheader(); w.writerows(rows)
    with (HERE / "ptbr_tool_calling_100.jsonl").open("w", encoding="utf-8") as f:
        for r in rows:
            f.write(json.dumps(r, ensure_ascii=False) + "\n")
    print("100 scenarios:", dict(counts))
    print("65 with gold tool / 35 abstention (20 no_tool + 15 missing_argument)")

if __name__ == "__main__":
    main()
