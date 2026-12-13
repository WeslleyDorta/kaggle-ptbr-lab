"""Gerador deterministico do P17 — recall de memoria de agente de codigo PT-BR.

150 cenarios sinteticos, zero PII. Cada cenario e a memoria de um projeto
ficticio: sessoes datadas com fatos (stack, convencao, bug, decisao, infra),
um fato-alvo que pode ter sido revisado (valor antigo superado) e distratores.
A consulta, feita depois, pede o valor vigente. Gold = entrada do fato atual;
superseded = entrada do valor antigo (quando houve revisao).

Balanceamento: 5 categorias x 30, dificuldade easy/medium/hard 50 cada,
120 revisados + 30 controle sem revisao.
"""
import csv
import json
import random
from collections import Counter
from pathlib import Path

SEED = 20261212
OUT = Path(__file__).parent

PROJECTS = ["portal-cliente", "api-pedidos", "app-entregas", "painel-financeiro",
            "servico-notificacoes", "loja-virtual", "sistema-reservas",
            "plataforma-cursos", "gateway-pagamentos", "app-agendamento"]

# (categoria, assunto, pergunta, template_fato, [(antigo, novo), ...])
# template_fato usa {proj} e {valor}.
TOPICS = [
    ("stack", "framework do backend",
     "Qual framework o backend do {proj} usa hoje?",
     "O backend do {proj} foi construido com {valor}.",
     [("Flask", "FastAPI"), ("Django", "FastAPI"), ("Express", "NestJS")]),
    ("stack", "banco de dados principal",
     "Qual e o banco de dados principal do {proj} atualmente?",
     "O banco de dados principal do {proj} e o {valor}.",
     [("MySQL", "PostgreSQL"), ("SQLite", "PostgreSQL"), ("MongoDB", "PostgreSQL")]),
    ("stack", "gerenciador de pacotes do frontend",
     "Qual gerenciador de pacotes o frontend do {proj} usa agora?",
     "O frontend do {proj} usa {valor} para instalar dependencias.",
     [("npm", "pnpm"), ("yarn", "pnpm"), ("npm", "bun")]),
    ("stack", "linguagem dos scripts de automacao",
     "Em qual linguagem estao os scripts de automacao do {proj} hoje?",
     "Os scripts de automacao do {proj} sao escritos em {valor}.",
     [("Bash", "Python"), ("Perl", "Python"), ("PowerShell", "Python")]),
    ("stack", "biblioteca de testes",
     "Qual biblioteca de testes o {proj} usa atualmente?",
     "Os testes automatizados do {proj} usam {valor}.",
     [("unittest", "pytest"), ("Jest", "Vitest"), ("Mocha", "Vitest")]),
    ("stack", "ORM do projeto",
     "Qual ORM o {proj} usa hoje para acessar o banco?",
     "O acesso ao banco no {proj} e feito com o ORM {valor}.",
     [("Sequelize", "Prisma"), ("TypeORM", "Prisma"), ("Peewee", "SQLAlchemy")]),
    ("convencao", "padrao de nome de branch",
     "Qual e o padrao atual de nome de branch no {proj}?",
     "No {proj}, branch de funcionalidade segue o padrao {valor}.",
     [("feature/nome", "feat/ticket-nome"), ("dev-nome", "feat/ticket-nome"),
      ("nome-livre", "fix/ticket-nome")]),
    ("convencao", "formatador de codigo",
     "Qual formatador de codigo o {proj} adotou?",
     "A formatacao de codigo do {proj} e feita com {valor}.",
     [("Prettier", "Biome"), ("Black", "Ruff"), ("autopep8", "Ruff")]),
    ("convencao", "estilo de mensagem de commit",
     "Qual estilo de mensagem de commit o {proj} segue hoje?",
     "As mensagens de commit do {proj} seguem o estilo {valor}.",
     [("texto livre", "Conventional Commits"), ("ticket no inicio", "Conventional Commits"),
      ("ingles obrigatorio", "Conventional Commits em portugues")]),
    ("convencao", "tamanho maximo de pull request",
     "Qual e o tamanho maximo recomendado de pull request no {proj}?",
     "No {proj}, pull request deve ter no maximo {valor} linhas alteradas.",
     [("800", "300"), ("1000", "400"), ("600", "250")]),
    ("convencao", "idioma dos comentarios no codigo",
     "Em qual idioma ficam os comentarios no codigo do {proj}?",
     "Os comentarios no codigo do {proj} sao escritos em {valor}.",
     [("ingles", "portugues"), ("portugues", "ingles"), ("ingles", "portugues")]),
    ("convencao", "padrao de nome de tabela",
     "Qual padrao de nome de tabela o {proj} usa hoje?",
     "As tabelas do {proj} seguem o padrao de nome {valor}.",
     [("singular em ingles", "plural em portugues"), ("camelCase", "snake_case"),
      ("prefixo tb_", "snake_case sem prefixo")]),
    ("bug", "causa do timeout no checkout",
     "Qual era a causa do timeout no checkout do {proj}?",
     "O timeout no checkout do {proj} era causado por {valor}.",
     [("consulta sem indice", "pool de conexoes esgotado"),
      ("DNS lento", "pool de conexoes esgotado"),
      ("certificado vencido", "lock na tabela de pedidos")]),
    ("bug", "solucao para duplicidade de webhook",
     "Como o {proj} resolve hoje a duplicidade de webhook?",
     "A duplicidade de webhook no {proj} e tratada com {valor}.",
     [("retry manual", "chave de idempotencia"), ("log e conferencia", "chave de idempotencia"),
      ("fila unica", "tabela de eventos processados")]),
    ("bug", "motivo da lentidao no relatorio mensal",
     "O que causava a lentidao no relatorio mensal do {proj}?",
     "A lentidao no relatorio mensal do {proj} vinha de {valor}.",
     [("falta de cache", "N+1 de consultas"), ("servidor fraco", "N+1 de consultas"),
      ("rede lenta", "join sem indice na tabela de itens")]),
    ("bug", "correcao do vazamento de memoria",
     "Como foi corrigido o vazamento de memoria do {proj}?",
     "O vazamento de memoria do {proj} foi corrigido com {valor}.",
     [("restart diario", "fechamento das conexoes no finally"),
      ("mais RAM", "limite no cache em memoria"),
      ("restart semanal", "remocao do listener duplicado")]),
    ("bug", "tratamento de erro de pagamento",
     "Como o {proj} trata hoje erro de pagamento recusado?",
     "Erro de pagamento recusado no {proj} e tratado com {valor}.",
     [("mensagem generica", "codigo de motivo do gateway"),
      ("retry automatico", "fila de conciliacao manual"),
      ("email para o suporte", "codigo de motivo do gateway")]),
    ("bug", "origem das sessoes expirando cedo",
     "Por que as sessoes do {proj} expiravam antes da hora?",
     "As sessoes do {proj} expiravam cedo por causa de {valor}.",
     [("cookie sem secure", "relogio do servidor adiantado"),
      ("token curto demais", "relogio do servidor adiantado"),
      ("cache do navegador", "expiracao do refresh token")]),
    ("decisao", "estrategia de deploy",
     "Qual e a estrategia de deploy atual do {proj}?",
     "O deploy do {proj} segue a estrategia {valor}.",
     [("manual via SSH", "CI/CD com aprovacao"), ("FTP", "CI/CD com aprovacao"),
      ("deploy direto na sexta", "janela terca e quinta")]),
    ("decisao", "autenticacao dos usuarios",
     "Como os usuarios se autenticam hoje no {proj}?",
     "A autenticacao de usuarios do {proj} usa {valor}.",
     [("sessao com cookie", "JWT com refresh token"), ("basic auth", "OAuth2"),
      ("token fixo por cliente", "JWT com refresh token")]),
    ("decisao", "fila de tarefas assincronas",
     "Qual fila de tarefas assincronas o {proj} usa atualmente?",
     "As tarefas assincronas do {proj} rodam na fila {valor}.",
     [("cron no servidor", "Redis com workers"), ("tabela no banco", "RabbitMQ"),
      ("script manual", "Redis com workers")]),
    ("decisao", "estrategia de cache",
     "Qual e a estrategia de cache atual do {proj}?",
     "O cache do {proj} e feito com {valor}.",
     [("cache em memoria local", "Redis compartilhado"), ("sem cache", "CDN na borda"),
      ("arquivo em disco", "Redis compartilhado")]),
    ("decisao", "versionamento da API",
     "Como a API do {proj} e versionada hoje?",
     "A API do {proj} usa versionamento {valor}.",
     [("sem versao", "prefixo /v1 na rota"), ("header customizado", "prefixo /v1 na rota"),
      ("subdominio por versao", "prefixo /v2 na rota")]),
    ("decisao", "politica de backup",
     "Qual e a politica de backup atual do {proj}?",
     "O backup do {proj} e feito com {valor}.",
     [("copia manual semanal", "snapshot diario automatico"),
      ("backup no mesmo servidor", "snapshot diario em outro datacenter"),
      ("dump mensal", "backup continuo com retencao de 30 dias")]),
    ("infra", "hospedagem da aplicacao",
     "Onde o {proj} esta hospedado hoje?",
     "O {proj} esta hospedado em {valor}.",
     [("VPS unica", "containers na nuvem"), ("servidor local", "containers na nuvem"),
      ("hospedagem compartilhada", "VPS com Docker")]),
    ("infra", "porta do servico principal",
     "Em qual porta roda o servico principal do {proj}?",
     "O servico principal do {proj} escuta na porta {valor}.",
     [("3000", "8080"), ("5000", "8000"), ("9000", "8443")]),
    ("infra", "ferramenta de monitoramento",
     "Qual ferramenta monitora o {proj} atualmente?",
     "O monitoramento do {proj} e feito com {valor}.",
     [("ping manual", "Uptime Kuma"), ("planilha de checagem", "Zabbix"),
      ("log no servidor", "Grafana com Prometheus")]),
    ("infra", "proxy reverso",
     "Qual proxy reverso fica na frente do {proj} hoje?",
     "Na frente do {proj} roda o proxy reverso {valor}.",
     [("Apache", "Nginx"), ("sem proxy", "Caddy"), ("HAProxy", "Nginx")]),
    ("infra", "ambiente de homologacao",
     "Como e o ambiente de homologacao do {proj} hoje?",
     "A homologacao do {proj} roda em {valor}.",
     [("na maquina do dev", "ambiente separado na nuvem"),
      ("mesmo servidor de producao", "ambiente separado na nuvem"),
      ("sem homologacao", "container efemero por pull request")]),
    ("infra", "gerenciador de segredos",
     "Onde ficam os segredos e senhas do {proj} hoje?",
     "Os segredos do {proj} ficam guardados em {valor}.",
     [("arquivo .env no servidor", "cofre de segredos"), ("planilha compartilhada", "cofre de segredos"),
      (".env no repositorio", "variaveis do CI com cofre")]),
]

NEUTRAL = [
    "O repositorio do {proj} fica no GitHub da equipe.",
    "A reuniao semanal do {proj} acontece na segunda de manha.",
    "O {proj} atende clientes de pequeno porte no Brasil.",
    "A documentacao do {proj} fica na wiki interna da equipe.",
    "O canal de suporte do {proj} e o e-mail da equipe.",
    "O {proj} nasceu como projeto interno e depois virou produto.",
    "A equipe do {proj} trabalha de forma remota.",
    "O roadmap do {proj} e revisado a cada trimestre.",
    "O {proj} tem uma pagina publica de status.",
    "Os logs do {proj} sao rotacionados toda semana.",
    "O {proj} usa quadro Kanban para organizar as tarefas.",
    "A retrospectiva do {proj} acontece no fim de cada sprint.",
    "O {proj} mantem um changelog publico por versao.",
    "Novos membros do {proj} fazem onboarding de duas semanas.",
    "O {proj} participa de uma feira de tecnologia por ano.",
    "As issues do {proj} usam etiquetas de prioridade.",
    "O {proj} tem testes de fumaca rodando a cada merge.",
    "A identidade visual do {proj} foi refeita no ano passado.",
    "O {proj} oferece periodo de teste gratuito de 14 dias.",
    "O suporte do {proj} responde em horario comercial.",
]

REVISION_TEMPLATES = {
    "easy": "Mudanca registrada no {proj}: {assunto} saiu de {antigo} para {novo}. A partir de agora vale {novo}.",
    "medium": "Atualizacao do {proj}: {fato_novo}",
    "hard": "Nota da sessao do {proj}: depois da revisao do trimestre, {fato_novo_min}",
}
HISTORICAL = ("Registro historico do {proj}: na epoca em que {assunto} era {antigo}, "
              "a equipe ainda estava validando a abordagem.")
QUERY_PARAPHRASE = {
    "easy": None,  # pergunta direta do topico
    "medium": "Preciso confirmar para a documentacao: como ficou {assunto} no {proj}?",
    "hard": "Um colega novo perguntou e eu nao lembro: {assunto} do {proj}, como esta isso hoje em dia?",
}


def build():
    rng = random.Random(SEED)
    scenarios = []
    # 30 topicos x 5 variantes = 150; dificuldade e revisao rotacionam.
    combos = []
    for i in range(150):
        difficulty = ["easy", "medium", "hard"][i % 3]
        revised = (i % 5) != 4  # 120 revisados, 30 controle
        combos.append((difficulty, revised))
    rng.shuffle(combos)
    # reequilibra dificuldade exatamente 50/50/50 apos shuffle (shuffle nao muda contagem)
    assert Counter(d for d, _ in combos) == {"easy": 50, "medium": 50, "hard": 50}
    assert sum(1 for _, r in combos if r) == 120

    idx = 0
    for t_i, (cat, assunto, pergunta, template, pairs) in enumerate(TOPICS):
        for v in range(5):
            difficulty, revised = combos[idx]
            idx += 1
            proj = PROJECTS[(t_i + v * 3) % len(PROJECTS)]
            antigo, novo = pairs[v % len(pairs)]
            fato_antigo = template.format(proj=proj, valor=antigo)
            fato_novo = template.format(proj=proj, valor=novo)
            entries = []

            def add(date, text, kind):
                entries.append({"entry_id": f"e{len(entries)+1:02d}", "date": date,
                                "text": text, "kind": kind})

            # sessao antiga: fato original (ou fato atual, no controle)
            if revised:
                add("2026-08-10", fato_antigo, "superseded")
            else:
                add("2026-08-10", fato_novo, "current")
            # distratores da mesma categoria (outros topicos)
            same_cat = [t for t in TOPICS if t[0] == cat and t[1] != assunto]
            rng.shuffle(same_cat)
            for dcat, dassunto, _, dtemplate, dpairs in same_cat[:4]:
                dvalor = dpairs[rng.randrange(len(dpairs))][1]
                add("2026-09-05", dtemplate.format(proj=proj, valor=dvalor), "distractor")
            # neutros
            neutrals = rng.sample(NEUTRAL, 8)
            for j, n in enumerate(neutrals):
                add(f"2026-09-{10+j:02d}", n.format(proj=proj), "neutral")
            # revisao
            if revised:
                fato_novo_min = fato_novo[0].lower() + fato_novo[1:]
                text = REVISION_TEMPLATES[difficulty].format(
                    proj=proj, assunto=assunto, antigo=antigo, novo=novo,
                    fato_novo=fato_novo, fato_novo_min=fato_novo_min)
                add("2026-11-18", text, "current")
                if difficulty == "hard":
                    add("2026-11-25", HISTORICAL.format(proj=proj, assunto=assunto,
                                                        antigo=antigo), "distractor")
            rng.shuffle(entries)
            # ids estaveis apos shuffle
            gold = superseded = None
            for i, e in enumerate(entries):
                e["entry_id"] = f"e{i+1:02d}"
                if e["kind"] == "current":
                    gold = e["entry_id"]
                if e["kind"] == "superseded":
                    superseded = e["entry_id"]
            query_template = QUERY_PARAPHRASE[difficulty] or pergunta
            query = query_template.format(proj=proj, assunto=assunto)
            scenarios.append({
                "id": f"recall_{idx:03d}", "category": cat, "topic": assunto,
                "difficulty": difficulty, "revised": revised, "project": proj,
                "query_ptbr": query, "gold_entry_id": gold,
                "superseded_entry_id": superseded or "",
                "current_value": novo, "superseded_value": antigo if revised else "",
                "n_entries": len(entries), "entries": entries,
            })
    rng.shuffle(scenarios)
    for i, s in enumerate(scenarios):
        s["id"] = f"recall_{i+1:03d}"
    return scenarios


def main():
    scenarios = build()
    assert len(scenarios) == 150
    assert Counter(s["category"] for s in scenarios) == {c: 30 for c in
           ["stack", "convencao", "bug", "decisao", "infra"]}
    assert Counter(s["difficulty"] for s in scenarios) == {"easy": 50, "medium": 50, "hard": 50}
    assert sum(s["revised"] for s in scenarios) == 120
    for s in scenarios:
        kinds = Counter(e["kind"] for e in s["entries"])
        assert kinds["current"] == 1, s["id"]
        assert kinds["superseded"] == (1 if s["revised"] else 0), s["id"]
        assert s["gold_entry_id"] in {e["entry_id"] for e in s["entries"]}
        assert s["current_value"] in " ".join(
            e["text"] for e in s["entries"] if e["kind"] == "current")
        if s["revised"]:
            assert s["superseded_value"] in " ".join(
                e["text"] for e in s["entries"] if e["kind"] == "superseded")
    with (OUT / "ptbr_agent_memory_recall_150.jsonl").open("w", encoding="utf-8") as f:
        for s in scenarios:
            f.write(json.dumps(s, ensure_ascii=False) + "\n")
    with (OUT / "ptbr_agent_memory_recall_150.csv").open("w", encoding="utf-8", newline="") as f:
        w = csv.writer(f)
        w.writerow(["id", "category", "topic", "difficulty", "revised", "project",
                    "query_ptbr", "gold_entry_id", "superseded_entry_id",
                    "current_value", "superseded_value", "n_entries", "entries_json"])
        for s in scenarios:
            w.writerow([s["id"], s["category"], s["topic"], s["difficulty"], s["revised"],
                        s["project"], s["query_ptbr"], s["gold_entry_id"],
                        s["superseded_entry_id"], s["current_value"], s["superseded_value"],
                        s["n_entries"], json.dumps(s["entries"], ensure_ascii=False)])
    print("OK 150 cenarios | categorias 30x5 | dificuldade 50/50/50 | revisados 120 controle 30")
    print("entradas por cenario:", Counter(s["n_entries"] for s in scenarios))


if __name__ == "__main__":
    main()
