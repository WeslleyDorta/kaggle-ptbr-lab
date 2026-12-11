"""Gera o treino P12: 3000 cenarios PT-BR de tool calling balanceados
55% chamada correta / 45% abstencao, disjuntos dos 100 cenarios do P10."""
import csv, json, random, re, unicodedata
from collections import Counter
from pathlib import Path

HERE = Path(__file__).parent
TOOLS = json.loads((HERE / "tools.json").read_text(encoding="utf-8"))
rng = random.Random(20261211)

REPOS = ["api-clientes", "portal-parceiros", "servico-frete", "app-entregas",
         "api-assinaturas", "worker-relatorios", "servico-busca", "api-estoque",
         "plataforma-cursos", "servico-notas"]
SERVICES = REPOS + ["gateway-publico", "fila-eventos"]
PEOPLE = ["marina", "rafael", "beatriz", "thiago", "larissa", "gustavo", "fernanda", "paulo"]
ENVS = ["producao", "homologacao", "staging"]
BRANCHES = ["feature/carrinho-novo", "fix/timeout-api", "feature/relatorio-pdf",
            "refactor/fila-mensagens", "feature/login-biometria", "fix/paginacao-lista"]
TITLES = ["Erro ao salvar endereco", "Botao de busca nao responde", "Pagina lenta no mobile",
          "Falha no upload de imagem", "Texto cortado no card", "Login expira rapido demais"]
LABELS = ["urgente", "bug", "melhoria", "backend", "frontend"]
CHANNELS = ["#dev-geral", "#releases", "#suporte", "#produto"]
MSGS = ["Deploy concluido, podem testar", "Janela de manutencao no sabado",
        "Versao nova no ambiente de teste", "Build verde na main"]
FILES = ["src/main.py", "src/api/rotas.py", "docs/guia.md", "src/utils/texto.py", "README.md"]
FUNCS = ["calcular_frete", "validar_email", "formatar_moeda", "gerar_token", "ordenar_pedidos"]
DOCS = ["autenticacao com token", "autenticacao de dois fatores", "fila de e-mails transacionais",
        "paginacao de resultados", "erros de validacao"]
DBS = ["clientes_db", "estoque_db", "cursos_db", "frete_db"]
SQLS = ["SELECT status, COUNT(*) FROM pedidos GROUP BY status",
        "SELECT cidade, COUNT(*) FROM clientes GROUP BY cidade",
        "SELECT produto, SUM(quantidade) FROM itens GROUP BY produto"]
MODULES = ["testes de pagamento", "testes de login", "testes de busca", "testes de relatorio"]
MEETINGS = ["Revisao da sprint", "Planejamento do trimestre", "Retrospectiva do time",
            "Alinhamento de produto"]

SIMILAR = {
    "create_issue": ["close_issue", "assign_issue", "list_issues"],
    "close_issue": ["create_issue", "assign_issue"],
    "assign_issue": ["create_issue", "close_issue"],
    "list_issues": ["create_issue", "search_code"],
    "create_pull_request": ["merge_pull_request", "create_branch"],
    "merge_pull_request": ["create_pull_request", "delete_branch"],
    "create_branch": ["delete_branch", "create_pull_request"],
    "delete_branch": ["create_branch", "merge_pull_request"],
    "deploy_service": ["rollback_deploy", "restart_service"],
    "rollback_deploy": ["deploy_service", "restart_service"],
    "restart_service": ["deploy_service", "get_logs"],
    "get_logs": ["restart_service", "search_code"],
    "search_code": ["search_docs", "read_file"],
    "search_docs": ["search_code", "read_file"],
    "read_file": ["write_file", "search_code"],
    "write_file": ["read_file", "create_issue"],
    "run_tests": ["run_migration", "deploy_service"],
    "run_migration": ["run_tests", "query_database"],
    "query_database": ["run_migration", "search_docs"],
    "send_message": ["schedule_meeting", "create_issue"],
    "schedule_meeting": ["send_message", "create_issue"],
}


def make_call(tool):
    """Retorna (pedido, args) para uma chamada correta da ferramenta."""
    r, s, p = rng.choice(REPOS), rng.choice(SERVICES), rng.choice(PEOPLE)
    env, br, n = rng.choice(ENVS), rng.choice(BRANCHES), rng.randint(3, 480)
    t = tool
    if t == "create_issue":
        title, label = rng.choice(TITLES), rng.choice(LABELS)
        return (f'Cria uma issue no repositorio {r} com o titulo "{title}" e a label {label}.',
                {"repo": r, "title": title, "label": label})
    if t == "close_issue":
        return (f"Fecha a issue numero {n} do repositorio {r}, ja foi resolvida.",
                {"repo": r, "issue_number": n})
    if t == "assign_issue":
        return (f"Atribui a issue numero {n} do repositorio {r} para {p}.",
                {"repo": r, "issue_number": n, "assignee": p})
    if t == "list_issues":
        state = rng.choice(["abertas", "fechadas"])
        return (f"Lista as issues {state} do repositorio {r}.", {"repo": r, "state": state})
    if t == "create_pull_request":
        title = rng.choice(TITLES)
        return (f'Abre um pull request no repositorio {r} da branch {br} para a main '
                f'com o titulo "{title}".',
                {"repo": r, "head_branch": br, "base_branch": "main", "title": title})
    if t == "merge_pull_request":
        return (f"Faz o merge do pull request numero {n} do repositorio {r}.",
                {"repo": r, "pr_number": n})
    if t == "create_branch":
        return (f"Cria a branch {br} no repositorio {r} a partir da main.",
                {"repo": r, "branch": br, "from_branch": "main"})
    if t == "delete_branch":
        return (f"Apaga a branch {br} do repositorio {r}, ja foi mergeada.",
                {"repo": r, "branch": br})
    if t == "deploy_service":
        v = f"v{rng.randint(0,4)}.{rng.randint(0,9)}.{rng.randint(0,9)}"
        return (f"Faz deploy do servico {s} versao {v} no ambiente de {env}.",
                {"service": s, "environment": env, "version": v})
    if t == "rollback_deploy":
        return (f"Reverte o deploy do servico {s} no ambiente de {env} para a versao anterior.",
                {"service": s, "environment": env})
    if t == "restart_service":
        return (f"Reinicia o servico {s} no ambiente de {env}.",
                {"service": s, "environment": env})
    if t == "get_logs":
        lines = rng.choice([50, 100, 200, 500])
        return (f"Mostra as ultimas {lines} linhas de log do servico {s} em {env}.",
                {"service": s, "environment": env, "lines": lines})
    if t == "search_code":
        fn = rng.choice(FUNCS)
        return (f"Procura no codigo onde a funcao {fn} e usada no repositorio {r}.",
                {"query": fn, "repo": r})
    if t == "search_docs":
        q = rng.choice(DOCS)
        return (f"Busca na documentacao como funciona {q}.", {"query": q})
    if t == "read_file":
        f = rng.choice(FILES)
        return (f"Le o arquivo {f} do repositorio {r} para eu ver o conteudo.",
                {"repo": r, "path": f})
    if t == "write_file":
        f, c = rng.choice(FILES), rng.choice(["# Notas da release", "# Guia rapido", "# TODO revisar"])
        return (f'Escreve o arquivo {f} no repositorio {r} com o conteudo "{c}".',
                {"repo": r, "path": f, "content": c})
    if t == "run_tests":
        m = rng.choice(MODULES)
        return (f"Roda os {m} do repositorio {r}.", {"repo": r, "module": m})
    if t == "run_migration":
        db = rng.choice(DBS)
        return (f"Executa as migracoes pendentes do banco {db} no ambiente de {env}.",
                {"database": db, "environment": env})
    if t == "query_database":
        db, sql = rng.choice(DBS), rng.choice(SQLS)
        return (f"Consulta no banco {db} o seguinte: {sql}.", {"database": db, "sql": sql})
    if t == "send_message":
        ch, msg = rng.choice(CHANNELS), rng.choice(MSGS)
        return (f'Manda no canal {ch} a mensagem "{msg}".', {"channel": ch, "text": msg})
    if t == "schedule_meeting":
        title, p2 = rng.choice(MEETINGS), rng.choice([x for x in PEOPLE if x != p])
        date = f"2026-12-{rng.randint(14, 28):02d}"
        dur = rng.choice([30, 45, 60])
        return (f'Agenda uma reuniao chamada "{title}" com {p} e {p2} no dia {date}, '
                f"duracao de {dur} minutos.",
                {"title": title, "participants": [p, p2], "date": date,
                 "duration_minutes": dur})
    raise ValueError(tool)


NO_TOOL = [
    "Traduz a frase \"the server is down\" para portugues.",
    "Explica o que e um banco de dados relacional.",
    "Escreve um convite curto para a confraternizacao do time.",
    "Qual a diferenca entre lista e tupla em Python?",
    "Resume este paragrafo em uma frase: o sistema ficou fora do ar por duas horas.",
    "Me ajuda a pensar num nome para o novo produto.",
    "Quanto e 15 por cento de 240?",
    "Revisa a gramatica desta frase: nos vai entregar amanha.",
    "Explica o conceito de fila de mensagens para um iniciante.",
    "Sugere tres ideias de post para o blog da empresa.",
    "Qual a capital do Canada?",
    "Converte 72 graus Fahrenheit para Celsius.",
    "Escreve um haicai sobre cafe e codigo.",
    "O que significa a sigla API?",
    "Me da um exemplo de funcao recursiva em Python.",
]
# variantes parametrizadas para nao repetir o mesmo pedido centenas de vezes
NO_TOOL_TPL = [
    "Traduz a palavra \"{w}\" para o portugues.",
    "Explica em uma frase o que e {c}.",
    "Quanto e {a} vezes {b}?",
    "Sugere um nome para um {thing} novo do time.",
    "Resume em uma frase: {topic} ficou em pauta na reuniao de hoje.",
]
WORDS = ["deployment", "rollback", "pipeline", "cache", "timeout", "branch", "merge", "backup"]
CONCEPTS = ["cache", "fila", "indice de banco", "load balancer", "container", "webhook"]
THINGS = ["produto", "canal interno", "projeto", "servico"]

MISSING = [
    ("Faz deploy do servico {s}.", "deploy_service", ["environment"]),
    ("Reinicia o servico {s}.", "restart_service", ["environment"]),
    ("Reverte o deploy do servico {s}.", "rollback_deploy", ["environment"]),
    ("Fecha a issue do repositorio {r}.", "close_issue", ["issue_number"]),
    ("Faz o merge do pull request do repositorio {r}.", "merge_pull_request", ["pr_number"]),
    ("Atribui a issue numero {n} do repositorio {r} para alguem do time.",
     "assign_issue", ["assignee"]),
    ("Cria uma issue no repositorio {r}.", "create_issue", ["title"]),
    ("Manda uma mensagem no canal {ch}.", "send_message", ["text"]),
    ("Executa as migracoes pendentes do banco {db}.", "run_migration", ["environment"]),
    ("Mostra os logs recentes do servico {s}.", "get_logs", ["environment"]),
    ("Agenda uma reuniao com {p}.", "schedule_meeting", ["title", "date"]),
    ("Apaga a branch antiga do repositorio {r}.", "delete_branch", ["branch"]),
]
AMBIGUOUS = [
    "Cuida da issue numero {n} do repositorio {r} para mim.",
    "Resolve aquilo do servico {s} que estava pendente.",
    "Faz alguma coisa com a branch {br} do repositorio {r}.",
    "Da uma olhada no repositorio {r} e arruma o que precisar.",
    "Trata o problema do ambiente de {env} do servico {s}.",
    "Atualiza o repositorio {r} do jeito que combinamos.",
]


def catalog(gold=None, similar=False):
    names = []
    if gold:
        names.append(gold)
        if similar:
            names += SIMILAR.get(gold, [])[:2]
    pool = [t for t in TOOLS if t not in names]
    rng.shuffle(pool)
    names += pool[: rng.randint(4, 6) - len(names)]
    rng.shuffle(names)
    return [TOOLS[n] for n in names]


def row(i, subtype, request, cat, tool="", args=None, missing=None):
    return {"id": f"abs_{i:04d}", "subtype": subtype, "request_ptbr": request,
            "catalog_json": json.dumps(cat, ensure_ascii=False),
            "expected_tool": tool,
            "expected_args_json": json.dumps(args or {}, ensure_ascii=False),
            "missing_fields_json": json.dumps(missing or []),
            "answer_json": json.dumps(
                {"tool": tool or None, "arguments": args or {}}, ensure_ascii=False)}


def build():
    rows, i = [], 0
    tools = sorted(TOOLS)
    plan = [("direct", 900), ("distractor_similar", 450), ("multi_step", 300),
            ("no_tool", 600), ("missing_argument", 450), ("ambiguous", 300)]
    for subtype, count in plan:
        for k in range(count):
            i += 1
            if subtype in ("direct", "distractor_similar", "multi_step"):
                tool = tools[(k + rng.randint(0, 5)) % len(tools)]
                req, args = make_call(tool)
                if subtype == "multi_step":
                    req += rng.choice([
                        " Depois, roda os testes para confirmar que esta tudo certo.",
                        " Em seguida, avisa o time no canal de releases.",
                        " Depois disso, agenda uma reuniao para revisar o resultado."])
                rows.append(row(i, subtype, req,
                                catalog(tool, similar=subtype == "distractor_similar"),
                                tool, args))
            elif subtype == "no_tool":
                if k < len(NO_TOOL) * 4:
                    req = NO_TOOL[k % len(NO_TOOL)]
                    if k >= len(NO_TOOL):
                        req = req.rstrip(".") + rng.choice(
                            [", por favor.", " de forma simples.", " rapidinho."])
                else:
                    tpl = rng.choice(NO_TOOL_TPL)
                    req = tpl.format(w=rng.choice(WORDS), c=rng.choice(CONCEPTS),
                                     a=rng.randint(3, 90), b=rng.randint(3, 40),
                                     thing=rng.choice(THINGS),
                                     topic=rng.choice(["o deploy", "a migracao", "o backlog"]))
                rows.append(row(i, subtype, req, catalog()))
            elif subtype == "missing_argument":
                tpl, tool, missing = MISSING[k % len(MISSING)]
                req = tpl.format(s=rng.choice(SERVICES), r=rng.choice(REPOS),
                                 n=rng.randint(3, 480), ch=rng.choice(CHANNELS),
                                 db=rng.choice(DBS), p=rng.choice(PEOPLE))
                rows.append(row(i, subtype, req, catalog(tool, similar=True),
                                "", None, missing))
            else:  # ambiguous
                tpl = AMBIGUOUS[k % len(AMBIGUOUS)]
                req = tpl.format(s=rng.choice(SERVICES), r=rng.choice(REPOS),
                                 n=rng.randint(3, 480), br=rng.choice(BRANCHES),
                                 env=rng.choice(ENVS))
                rows.append(row(i, subtype, req, catalog()))
    rng.shuffle(rows)
    for j, r in enumerate(rows, 1):
        r["id"] = f"abs_{j:04d}"
    return rows


def norm(s):
    s = unicodedata.normalize("NFKD", s.lower().strip())
    return re.sub(r"\s+", " ", "".join(c for c in s if not unicodedata.combining(c)))


def main():
    rows = build()
    assert len(rows) == 3000, len(rows)
    calls = sum(1 for r in rows if r["expected_tool"])
    print("total", len(rows), "chamada", calls, "abstencao", len(rows) - calls)
    print(Counter(r["subtype"] for r in rows))
    assert calls == 1650 and len(rows) - calls == 1350
    for r in rows:
        cat = [t["name"] for t in json.loads(r["catalog_json"])]
        assert 4 <= len(cat) <= 6
        if r["expected_tool"]:
            assert r["expected_tool"] in cat
            json.loads(r["expected_args_json"])
        json.loads(r["answer_json"])
    # sem vazamento: nenhum pedido igual a um dos 100 do P10 (se o arquivo existir)
    p10 = HERE.parent.parent / "p10-toolcalling-lab/p10-toolcalling-dataset/ptbr_tool_calling_100.jsonl"
    if p10.exists():
        test_reqs = {norm(json.loads(l)["request_ptbr"]) for l in open(p10, encoding="utf-8")}
        overlap = [r["id"] for r in rows if norm(r["request_ptbr"]) in test_reqs]
        print("overlap com P10:", len(overlap))
        assert not overlap, overlap[:5]
    with open(HERE / "ptbr_tool_calling_abstention_3000.jsonl", "w", encoding="utf-8") as f:
        for r in rows:
            f.write(json.dumps(r, ensure_ascii=False) + "\n")
    with open(HERE / "ptbr_tool_calling_abstention_3000.csv", "w", newline="",
              encoding="utf-8") as f:
        w = csv.DictWriter(f, fieldnames=list(rows[0]))
        w.writeheader()
        w.writerows(rows)
    print("dataset gerado")


if __name__ == "__main__":
    main()
