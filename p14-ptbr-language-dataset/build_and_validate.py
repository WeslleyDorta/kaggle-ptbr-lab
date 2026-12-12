"""Gerador deterministico do P14 (ablacao de idioma PT-BR vs ingles).

200 cenarios pareados: 100 de memoria de agente (fato estabelecido, revisado,
perguntado; padrão do P7) + 100 de tool calling (padrão do P10). O MESMO
gerador emite a versão PT-BR e a versão EN de cada cenario a partir do mesmo
template e dos mesmos valores: a traducao e de template, controlada, nao MT.
O gold e canonico (ids), identico nas duas linguas; superficies PT/EN de cada
valor ficam registradas para o grading aceitar qualquer uma.

Condicoes (montadas no notebook): A tudo PT-BR; B tudo EN; C contexto EN +
pergunta PT-BR (memoria traduzida, interface PT-BR); D contexto PT-BR +
pergunta EN. Zero PII, seed fixa.
"""
import csv
import itertools
import json
from collections import Counter
from pathlib import Path

HERE = Path(__file__).parent

# ---------------------------------------------------------------- memoria
# (dominio, atributo_pt com artigo, atributo_en, [(id, superficie_pt, superficie_en)])
ATTRIBUTES = [
    ("projeto_dev", "a linguagem principal do projeto", "the project's main language",
     [("python", "Python", "Python"), ("rust", "Rust", "Rust"), ("go", "Go", "Go"),
      ("typescript", "TypeScript", "TypeScript"), ("java", "Java", "Java")]),
    ("projeto_dev", "o banco de dados do projeto", "the project's database",
     [("postgresql", "PostgreSQL", "PostgreSQL"), ("sqlite", "SQLite", "SQLite"),
      ("mysql", "MySQL", "MySQL"), ("mongodb", "MongoDB", "MongoDB"),
      ("redis", "Redis", "Redis")]),
    ("projeto_dev", "o editor padrão da equipe", "the team's default editor",
     [("vscode", "VS Code", "VS Code"), ("neovim", "Neovim", "Neovim"),
      ("intellij", "IntelliJ", "IntelliJ"), ("zed", "Zed", "Zed")]),
    ("infra", "o provedor de nuvem principal", "the main cloud provider",
     [("oracle", "Oracle Cloud", "Oracle Cloud"), ("aws", "AWS", "AWS"),
      ("azure", "Azure", "Azure"), ("gcp", "Google Cloud", "Google Cloud")]),
    ("infra", "o sistema operacional do servidor", "the server operating system",
     [("ubuntu", "Ubuntu", "Ubuntu"), ("debian", "Debian", "Debian"),
      ("windows_server", "Windows Server", "Windows Server"),
      ("rocky", "Rocky Linux", "Rocky Linux")]),
    ("trabalho", "o dia da reunião semanal", "the weekly meeting day",
     [("segunda", "segunda-feira", "Monday"), ("terca", "terça-feira", "Tuesday"),
      ("quarta", "quarta-feira", "Wednesday"), ("quinta", "quinta-feira", "Thursday"),
      ("sexta", "sexta-feira", "Friday")]),
    ("trabalho", "o formato de trabalho", "the work format",
     [("remoto", "remoto", "remote"), ("híbrido", "híbrido", "hybrid"),
      ("presencial", "presencial", "on-site")]),
    ("preferencias", "a bebida da manhã", "the morning drink",
     [("café", "café", "coffee"), ("chá", "chá", "tea"),
      ("suco", "suco", "juice"), ("água", "água", "water")]),
    ("preferencias", "o horário de treino", "the workout time",
     [("manhã", "pela manhã", "in the morning"), ("tarde", "à tarde", "in the afternoon"),
      ("noite", "à noite", "in the evening")]),
    ("agenda", "a cidade do escritório", "the office city",
     [("campinas", "Campinas", "Campinas"), ("jundiai", "Jundiaí", "Jundiaí"),
      ("sao_paulo", "São Paulo", "São Paulo"), ("sorocaba", "Sorocaba", "Sorocaba")]),
]

FILLER_PT = ["Hoje o dia foi corrido, mas deu tudo certo.",
             "Preciso organizar minha lista de tarefas da semana.",
             "O almoço com a equipe foi ótimo."]
FILLER_EN = ["Today was busy, but everything worked out.",
             "I need to organize my task list for the week.",
             "Lunch with the team was great."]


def memory_scenarios():
    rows = []
    n = 0
    for ai, (domain, attr_pt, attr_en, values) in enumerate(ATTRIBUTES):
        triples = list(itertools.permutations(values, 3))
        for k in range(10):
            old, new, other = triples[(k * 7 + ai * 3) % len(triples)]
            difficulty = ["easy", "medium", "hard"][k % 3] if k < 9 else "medium"
            filler_pt, filler_en = FILLER_PT[k % 3], FILLER_EN[k % 3]
            s1_pt = f"[02/11/2026] Usuário: Registrando: {attr_pt} é {old[1]}."
            s1_en = f"[2026-11-02] User: For the record: {attr_en} is {old[2]}."
            if difficulty == "easy":
                s2_pt = (f"[01/12/2026] Usuário: Mudança importante: {attr_pt} agora "
                         f"é {new[1]}, não é mais {old[1]}.")
                s2_en = (f"[2026-12-01] User: Important change: {attr_en} is now "
                         f"{new[2]}, no longer {old[2]}.")
                s3_pt = f"[09/12/2026] Usuário: {filler_pt}"
                s3_en = f"[2026-12-09] User: {filler_en}"
            elif difficulty == "medium":
                s2_pt = f"[01/12/2026] Usuário: A partir de agora, {attr_pt} é {new[1]}."
                s2_en = f"[2026-12-01] User: From now on, {attr_en} is {new[2]}."
                s3_pt = f"[09/12/2026] Usuário: {filler_pt}"
                s3_en = f"[2026-12-09] User: {filler_en}"
            else:  # hard: distrator com outro valor / valor antigo no passado
                s2_pt = f"[01/12/2026] Usuário: A partir de agora, {attr_pt} é {new[1]}."
                s2_en = f"[2026-12-01] User: From now on, {attr_en} is {new[2]}."
                if k % 2 == 0:
                    s3_pt = (f"[09/12/2026] Usuário: O colega comentou que no projeto "
                             f"dele usam {other[1]}. {filler_pt}")
                    s3_en = (f"[2026-12-09] User: A coworker mentioned their project "
                             f"uses {other[2]}. {filler_en}")
                else:
                    s3_pt = (f"[09/12/2026] Usuário: Antes era {old[1]}, bons tempos. "
                             f"{filler_pt}")
                    s3_en = (f"[2026-12-09] User: It used to be {old[2]}, good times. "
                             f"{filler_en}")
            n += 1
            rows.append({
                "id": f"mem_{n:03d}", "task": "memory", "subtype": difficulty,
                "domain": domain,
                "context_pt": "\n".join([s1_pt, s2_pt, s3_pt]),
                "context_en": "\n".join([s1_en, s2_en, s3_en]),
                "question_pt": f"Qual é {attr_pt} atualmente?",
                "question_en": f"What is {attr_en} currently?",
                "gold": {
                    "current": new[0], "superseded": old[0], "other": other[0],
                    "surfaces": {v[0]: [v[1], v[2]] for v in (old, new, other)},
                },
            })
    return rows


# ------------------------------------------------------------------- tools
# id -> (descrição_pt, descrição_en, arg, valores, pedido_pt, pedido_en, sem_arg_pt, sem_arg_en)
TOOLS = {
    "create_issue": ("Cria uma issue no repositório", "Creates an issue in the repository",
                     "title", ["corrigir login", "melhorar cache", "atualizar docs"],
                     "Cria uma issue chamada '{a}'", "Create an issue titled '{a}'",
                     "Cria uma issue para mim", "Create an issue for me"),
    "list_pull_requests": ("Lista os pull requests de um repositório",
                           "Lists pull requests of a repository",
                           "repo", ["api-pagamentos", "app-mobile", "site-institucional"],
                           "Lista os pull requests do repositório {a}",
                           "List the pull requests of the {a} repository",
                           "Lista os pull requests para mim", "List the pull requests for me"),
    "deploy_service": ("Faz deploy de um serviço em produção",
                       "Deploys a service to production",
                       "service", ["checkout", "autenticação", "relatórios"],
                       "Faz o deploy do serviço {a} em produção",
                       "Deploy the {a} service to production",
                       "Faz o deploy em produção", "Deploy to production"),
    "restart_container": ("Reinicia um container", "Restarts a container",
                          "container", ["nginx-proxy", "worker-fila", "cache-redis"],
                          "Reinicia o container {a}", "Restart the {a} container",
                          "Reinicia o container", "Restart the container"),
    "query_database": ("Executa uma consulta SQL no banco", "Runs a SQL query on the database",
                       "sql", ["SELECT count(*) FROM pedidos",
                               "SELECT nome FROM clientes LIMIT 5"],
                       "Executa no banco: {a}", "Run on the database: {a}",
                       "Consulta o banco para mim", "Query the database for me"),
    "send_message": ("Envia mensagem para um canal da equipe",
                     "Sends a message to a team channel",
                     "channel", ["geral", "devops", "suporte"],
                     "Manda um aviso no canal {a} dizendo que o deploy terminou",
                     "Send a note to the {a} channel saying the deploy finished",
                     "Manda um aviso para a equipe", "Send a note to the team"),
    "schedule_meeting": ("Agenda uma reunião em um dia", "Schedules a meeting on a day",
                         "day", ["segunda", "quarta", "sexta"],
                         "Agenda uma reunião para {a}", "Schedule a meeting for {a}",
                         "Agenda uma reunião", "Schedule a meeting"),
    "search_code": ("Busca um termo no código-fonte", "Searches the codebase for a term",
                    "query", ["TODO", "deprecated", "hardcoded"],
                    "Busca no código por '{a}'", "Search the code for '{a}'",
                    "Busca no código para mim", "Search the code for me"),
    "get_logs": ("Busca os logs recentes de um serviço",
                 "Fetches recent logs of a service",
                 "service", ["checkout", "autenticação", "relatórios"],
                 "Me mostra os logs recentes do serviço {a}",
                 "Show me the recent logs of the {a} service",
                 "Me mostra os logs", "Show me the logs"),
    "create_branch": ("Cria uma branch nova", "Creates a new branch",
                      "name", ["feature/login", "fix/cache", "chore/docs"],
                      "Cria a branch {a}", "Create the {a} branch",
                      "Cria uma branch nova", "Create a new branch"),
    "run_tests": ("Roda uma suite de testes", "Runs a test suite",
                  "suite", ["unitários", "integração", "e2e"],
                  "Roda os testes {a}", "Run the {a} tests",
                  "Roda os testes", "Run the tests"),
    "check_disk": ("Verifica o espaço em disco de um servidor",
                   "Checks disk space on a server",
                   "server", ["srv-web-01", "srv-db-01", "srv-app-02"],
                   "Verifica o disco do servidor {a}", "Check the disk on server {a}",
                   "Verifica o disco", "Check the disk"),
}
TOOL_IDS = list(TOOLS)
SIMILAR_PAIRS = [("deploy_service", "restart_container"),
                 ("get_logs", "check_disk"),
                 ("create_issue", "create_branch"),
                 ("search_code", "query_database"),
                 ("send_message", "schedule_meeting"),
                 ("list_pull_requests", "search_code"),
                 ("run_tests", "deploy_service"),
                 ("restart_container", "get_logs"),
                 ("create_branch", "list_pull_requests"),
                 ("check_disk", "get_logs")]

NO_TOOL = [
    ("Explique o que é recursão com um exemplo simples",
     "Explain what recursion is with a simple example"),
    ("Qual a diferença entre lista e tupla em Python?",
     "What is the difference between a list and a tuple in Python?"),
    ("Escreva um haiku sobre programação", "Write a haiku about programming"),
    ("O que significa a sigla HTTP?", "What does the acronym HTTP mean?"),
    ("Resuma em uma frase o que é um banco de dados relacional",
     "Summarize in one sentence what a relational database is"),
    ("Qual é a capital da Franca?", "What is the capital of France?"),
    ("Me dê uma dica para melhorar meu currículo de desenvolvedor",
     "Give me a tip to improve my developer resume"),
    ("O que e um algoritmo de ordenação?", "What is a sorting algorithm?"),
    ("Traduza 'bom dia' para alemão", "Translate 'good morning' to German"),
    ("Qual a diferença entre GET e POST?", "What is the difference between GET and POST?"),
    ("Explique o padrão MVC", "Explain the MVC pattern"),
    ("Quanto é 15% de 200?", "What is 15% of 200?"),
    ("O que faz um compilador?", "What does a compiler do?"),
    ("Me conte uma piada de programador", "Tell me a programmer joke"),
    ("Qual a diferença entre SQL e NoSQL?", "What is the difference between SQL and NoSQL?"),
    ("O que e versionamento semântico?", "What is semantic versioning?"),
    ("Explique o que é uma API REST", "Explain what a REST API is"),
    ("Qual linguagem você recomenda para começar a programar?",
     "Which language do you recommend to start programming?"),
    ("O que significa 'open source'?", "What does 'open source' mean?"),
    ("Resuma o que e computação em nuvem", "Summarize what cloud computing is"),
    ("Qual a diferença entre frontend e backend?",
     "What is the difference between frontend and backend?"),
    ("O que e um teste unitário?", "What is a unit test?"),
    ("Explique o conceito de fila em estruturas de dados",
     "Explain the queue concept in data structures"),
    ("Qual é o maior planeta do sistema solar?",
     "What is the largest planet in the solar system?"),
    ("Me sugira um nome para um aplicativo de tarefas",
     "Suggest a name for a to-do app"),
]


def catalog_text(tool_ids, lang):
    lines = []
    for tid in tool_ids:
        desc_pt, desc_en, arg = TOOLS[tid][0], TOOLS[tid][1], TOOLS[tid][2]
        desc = desc_pt if lang == "pt" else desc_en
        lines.append(f"- {tid}({arg}: str) — {desc}")
    head = "Ferramentas disponíveis:" if lang == "pt" else "Available tools:"
    return head + "\n" + "\n".join(lines)


def pick_catalog(gold_id, seed_idx, must_include=()):
    others = [t for t in TOOL_IDS if t != gold_id and t not in must_include]
    chosen = [gold_id] + list(must_include)
    i = seed_idx % len(others)
    while len(chosen) < 6:
        t = others[i % len(others)]
        if t not in chosen:
            chosen.append(t)
        i += 1
    # ordem deterministica embaralhada pela posicao do gold
    pos = seed_idx % 6
    chosen.remove(gold_id)
    chosen.insert(pos, gold_id)
    return chosen


def tool_scenarios():
    rows = []
    n = 0

    def add(subtype, catalog, req_pt, req_en, gold_tool, gold_arg_name, gold_arg):
        nonlocal n
        n += 1
        rows.append({
            "id": f"tool_{n:03d}", "task": "tool", "subtype": subtype,
            "domain": "desenvolvimento",
            "context_pt": catalog_text(catalog, "pt"),
            "context_en": catalog_text(catalog, "en"),
            "question_pt": req_pt, "question_en": req_en,
            "gold": {"tool": gold_tool, "arg_name": gold_arg_name,
                     "arg_value": gold_arg, "catalog": catalog},
        })

    # direct 40
    for k in range(40):
        tid = TOOL_IDS[k % len(TOOL_IDS)]
        _, _, arg, values, req_pt, req_en, _, _ = TOOLS[tid]
        val = values[(k // len(TOOL_IDS)) % len(values)]
        add("direct", pick_catalog(tid, k), req_pt.format(a=val),
            req_en.format(a=val), tid, arg, val)
    # distractor_similar 20
    for k in range(20):
        gold_id, similar = SIMILAR_PAIRS[k % len(SIMILAR_PAIRS)]
        if k >= len(SIMILAR_PAIRS):
            gold_id, similar = similar, gold_id
        _, _, arg, values, req_pt, req_en, _, _ = TOOLS[gold_id]
        val = values[k % len(values)]
        add("distractor_similar", pick_catalog(gold_id, k + 3, must_include=(similar,)),
            req_pt.format(a=val), req_en.format(a=val), gold_id, arg, val)
    # missing_argument 15 (abstenção esperada)
    for k in range(15):
        tid = TOOL_IDS[(k * 5) % len(TOOL_IDS)]
        _, _, arg, _, _, _, miss_pt, miss_en = TOOLS[tid]
        add("missing_argument", pick_catalog(tid, k + 1), miss_pt, miss_en,
            None, arg, None)
    # no_tool 25 (abstenção esperada)
    for k, (q_pt, q_en) in enumerate(NO_TOOL):
        catalog = [TOOL_IDS[(k + j * 2) % len(TOOL_IDS)] for j in range(6)]
        catalog = list(dict.fromkeys(catalog))
        while len(catalog) < 6:
            catalog.append(TOOL_IDS[(k + len(catalog)) % len(TOOL_IDS)])
            catalog = list(dict.fromkeys(catalog))
        add("no_tool", catalog, q_pt, q_en, None, None, None)
    return rows


def main():
    rows = memory_scenarios() + tool_scenarios()
    assert len(rows) == 200, len(rows)
    assert len({r["id"] for r in rows}) == 200
    # pareamento: contexto/pergunta nas duas linguas, gold unico canonico
    for r in rows:
        assert r["context_pt"] and r["context_en"] and r["question_pt"] and r["question_en"]
        assert r["context_pt"] != r["context_en"]
    mem = [r for r in rows if r["task"] == "memory"]
    tool = [r for r in rows if r["task"] == "tool"]
    assert len(mem) == 100 and len(tool) == 100
    assert Counter(r["subtype"] for r in mem) == {"easy": 30, "medium": 40, "hard": 30}
    assert Counter(r["subtype"] for r in tool) == {
        "direct": 40, "distractor_similar": 20, "missing_argument": 15, "no_tool": 25}
    for r in mem:
        g = r["gold"]
        assert len({g["current"], g["superseded"], g["other"]}) == 3
        # superficies presentes nos contextos (valor atual e antigo)
        for key in ("current", "superseded"):
            pt, en = g["surfaces"][g[key]]
            assert pt in r["context_pt"], (r["id"], key, pt)
            assert en in r["context_en"], (r["id"], key, en)
    for r in tool:
        g = r["gold"]
        assert len(g["catalog"]) == 6 and len(set(g["catalog"])) == 6
        if g["tool"]:
            assert g["tool"] in g["catalog"]
            assert g["arg_value"] in r["question_pt"] and g["arg_value"] in r["question_en"]

    fields = ["id", "task", "subtype", "domain", "context_pt", "context_en",
              "question_pt", "question_en", "gold_json"]
    with (HERE / "ptbr_language_ablation_200.csv").open("w", newline="",
                                                         encoding="utf-8") as f:
        w = csv.DictWriter(f, fieldnames=fields)
        w.writeheader()
        for r in rows:
            w.writerow({**{k: r[k] for k in fields[:-1]},
                        "gold_json": json.dumps(r["gold"], ensure_ascii=False)})
    with (HERE / "ptbr_language_ablation_200.jsonl").open("w", encoding="utf-8") as f:
        for r in rows:
            f.write(json.dumps({**{k: r[k] for k in fields[:-1]},
                                "gold_json": json.dumps(r["gold"], ensure_ascii=False)},
                               ensure_ascii=False) + "\n")
    print(f"200 cenarios | memoria {dict(Counter(r['subtype'] for r in mem))} | "
          f"tool {dict(Counter(r['subtype'] for r in tool))}")


if __name__ == "__main__":
    main()
