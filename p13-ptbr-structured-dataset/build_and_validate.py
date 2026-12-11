"""Gerador deterministico do dataset P13: extracao estruturada PT-BR (dev).

120 cenarios sinteticos, zero PII: texto de desenvolvedor (issue, PR, log,
erro de API, nota de reuniao, evento de deploy) -> JSON em schema fixo.
Campos anulaveis ausentes no texto tem esperado null (abstencao via null:
inventar valor e o erro que o lab mede).
"""
import csv
import json
import random
import unicodedata
from collections import Counter
from pathlib import Path

HERE = Path(__file__).parent
SEED = 20261211

# ---------------------------------------------------------------- schemas
# tipo: str | int | bool | enum[...] | array[str] | array[obj]
# "nullable": True -> pode ser null quando a informacao nao esta no texto.
SCHEMAS = {
    "issue_report": {
        "complexity": "flat_enum",
        "fields": {
            "titulo": {"type": "str"},
            "severidade": {"type": "enum", "values": ["baixa", "media", "alta", "critica"]},
            "componente": {"type": "str"},
            "versao_afetada": {"type": "str", "nullable": True},
            "reproduzivel": {"type": "bool"},
        },
    },
    "pr_descricao": {
        "complexity": "flat_enum",
        "fields": {
            "titulo": {"type": "str"},
            "tipo": {"type": "enum", "values": ["feature", "fix", "refactor", "docs", "test"]},
            "arquivos_alterados": {"type": "int"},
            "quebra_compatibilidade": {"type": "bool"},
            "revisor": {"type": "str", "nullable": True},
        },
    },
    "log_erro": {
        "complexity": "flat_enum",
        "fields": {
            "servico": {"type": "str"},
            "nivel": {"type": "enum", "values": ["info", "warn", "error", "fatal"]},
            "codigo_erro": {"type": "int", "nullable": True},
            "mensagem": {"type": "str"},
            "tentativas": {"type": "int", "nullable": True},
        },
    },
    "api_erro": {
        "complexity": "flat_enum",
        "fields": {
            "endpoint": {"type": "str"},
            "metodo": {"type": "enum", "values": ["GET", "POST", "PUT", "DELETE", "PATCH"]},
            "status_http": {"type": "int"},
            "erro": {"type": "str"},
            "retry_after_s": {"type": "int", "nullable": True},
        },
    },
    "reuniao_dev": {
        "complexity": "nested_array",
        "fields": {
            "projeto": {"type": "str"},
            "decisoes": {"type": "array[str]"},
            "responsavel": {"type": "str", "nullable": True},
            "prazo": {"type": "str", "nullable": True},
            "acoes": {"type": "array[obj]"},  # [{tarefa: str, dono: str|null}]
        },
    },
    "deploy_evento": {
        "complexity": "nested_enum",
        "fields": {
            "servico": {"type": "str"},
            "ambiente": {"type": "enum", "values": ["dev", "staging", "producao"]},
            "versao": {"type": "str"},
            "sucesso": {"type": "bool"},
            "duracao_s": {"type": "int", "nullable": True},
            "rollback": {"type": "bool"},
        },
    },
}

# ---------------------------------------------------------------- pools
SERVICOS = ["api-loja", "checkout-api", "auth-service", "billing-worker",
            "search-api", "notificacoes", "gateway-pagamentos", "catalogo-api"]
COMPONENTES = ["login", "carrinho", "busca", "pagamento", "upload de arquivos",
               "notificacoes", "relatorios", "cadastro"]
PROJETOS = ["migracao do checkout", "novo painel admin", "api de parceiros",
            "refatoracao do billing", "app mobile v2", "integracao com ERP"]
PESSOAS = ["Marina", "Carlos", "Juliana", "Rafael", "Beatriz", "Thiago",
           "Fernanda", "Lucas"]
VERSOES = ["1.4.2", "2.0.0", "2.3.1", "3.1.0", "0.9.8", "4.2.0"]
TITULOS_ISSUE = ["Botao de finalizar compra nao responde", "Erro 500 ao salvar endereco",
                 "Busca retorna resultados duplicados", "Sessao expira durante o checkout",
                 "Upload de imagem falha acima de 5 MB", "Relatorio exporta com colunas trocadas",
                 "Notificacao de pedido nao chega", "Cadastro aceita CPF invalido"]
TITULOS_PR = ["Adiciona cache na busca de produtos", "Corrige calculo de frete",
              "Extrai servico de notificacoes", "Documenta endpoints de pedidos",
              "Adiciona testes do checkout", "Otimiza consulta de relatorios",
              "Implementa login com codigo por e-mail", "Remove codigo morto do catalogo"]
MENSAGENS_LOG = ["timeout ao conectar no banco", "fila de mensagens cheia",
                 "certificado expirando em 7 dias", "memoria acima de 85 por cento",
                 "falha ao processar webhook", "conexao recusada pelo servico parceiro"]
ENDPOINTS = ["/pedidos", "/usuarios/login", "/produtos/busca", "/pagamentos",
             "/estoque/reserva", "/relatorios/vendas"]
ERROS_API = ["token expirado", "limite de requisicoes excedido", "payload invalido",
             "recurso nao encontrado", "conflito de versao", "servico indisponivel"]
DECISOES = ["usar fila para os webhooks", "congelar a API v1 em janeiro",
            "migrar os testes para o CI novo", "adotar feature flags no checkout",
            "padronizar logs em JSON", "revisar o plano de rollback"]
TAREFAS = ["escrever os testes de integracao", "atualizar a documentacao da API",
           "revisar as permissoes do banco", "preparar o ambiente de staging",
           "mapear os endpoints legados", "criar o dashboard de erros"]
PRAZOS = ["2027-01-15", "2027-02-01", "2026-12-20", "2027-03-10"]
FILLERS = ["Segue o contexto para quem for pegar isso depois.",
           "Ja avisei o time no canal do projeto.",
           "Isso apareceu depois da ultima entrega.",
           "Qualquer duvida me chama."]


def _pick(rng, pool, used):
    choices = [x for x in pool if x not in used] or pool
    v = rng.choice(choices)
    used.add(v)
    return v


# ---------------------------------------------------------------- builders
# Cada builder retorna (texto, esperado). Campos anulaveis so entram no texto
# quando presentes; ausentes ficam null no esperado.

def build_issue(rng, used):
    titulo = _pick(rng, TITULOS_ISSUE, used)
    sev = rng.choice(["baixa", "media", "alta", "critica"])
    comp = _pick(rng, COMPONENTES, used)
    repro = rng.choice([True, False])
    versao = rng.choice(VERSOES) if rng.random() < 0.6 else None
    partes = [f"Issue: {titulo}.",
              f"Severidade {sev}, componente {comp}."]
    if versao:
        partes.append(f"Visto na versao {versao}.")
    partes.append("Consigo reproduzir sempre que tento." if repro
                  else "Nao consegui reproduzir de novo, aconteceu uma vez.")
    esperado = {"titulo": titulo, "severidade": sev, "componente": comp,
                "versao_afetada": versao, "reproduzivel": repro}
    return " ".join(partes), esperado


def build_pr(rng, used):
    titulo = _pick(rng, TITULOS_PR, used)
    tipo = rng.choice(["feature", "fix", "refactor", "docs", "test"])
    n = rng.randint(1, 24)
    quebra = rng.choice([True, False])
    revisor = _pick(rng, PESSOAS, used) if rng.random() < 0.6 else None
    partes = [f"PR: {titulo}.",
              f"Tipo {tipo}, mexe em {n} arquivos."]
    partes.append("Atencao: quebra compatibilidade com clientes antigos." if quebra
                  else "Sem quebra de compatibilidade.")
    if revisor:
        partes.append(f"Revisao com {revisor}, por favor.")
    esperado = {"titulo": titulo, "tipo": tipo, "arquivos_alterados": n,
                "quebra_compatibilidade": quebra, "revisor": revisor}
    return " ".join(partes), esperado


def build_log(rng, used):
    servico = _pick(rng, SERVICOS, used)
    nivel = rng.choice(["info", "warn", "error", "fatal"])
    msg = _pick(rng, MENSAGENS_LOG, used)
    codigo = rng.choice([1001, 2003, 3010, 4040, 5002, 7007]) if rng.random() < 0.6 else None
    tent = rng.randint(2, 9) if rng.random() < 0.5 else None
    partes = [f"Log do servico {servico}, nivel {nivel}: {msg}."]
    if codigo:
        partes.append(f"Codigo do erro: {codigo}.")
    if tent:
        partes.append(f"Ja foram {tent} tentativas sem sucesso.")
    esperado = {"servico": servico, "nivel": nivel, "codigo_erro": codigo,
                "mensagem": msg, "tentativas": tent}
    return " ".join(partes), esperado


def build_api(rng, used):
    endpoint = _pick(rng, ENDPOINTS, used)
    metodo = rng.choice(["GET", "POST", "PUT", "DELETE", "PATCH"])
    status = rng.choice([400, 401, 403, 404, 409, 429, 500, 503])
    erro = _pick(rng, ERROS_API, used)
    retry = rng.choice([5, 10, 30, 60, 120]) if rng.random() < 0.5 else None
    partes = [f"A chamada {metodo} {endpoint} retornou {status}: {erro}."]
    if retry:
        partes.append(f"O header pede para tentar de novo em {retry} segundos.")
    esperado = {"endpoint": endpoint, "metodo": metodo, "status_http": status,
                "erro": erro, "retry_after_s": retry}
    return " ".join(partes), esperado


def build_reuniao(rng, used):
    projeto = _pick(rng, PROJETOS, used)
    decisoes = rng.sample(DECISOES, rng.randint(1, 3))
    responsavel = _pick(rng, PESSOAS, used) if rng.random() < 0.6 else None
    prazo = rng.choice(PRAZOS) if rng.random() < 0.6 else None
    tarefas = rng.sample(TAREFAS, rng.randint(1, 3))
    acoes = [{"tarefa": t,
              "dono": _pick(rng, PESSOAS, used) if rng.random() < 0.7 else None}
             for t in tarefas]
    partes = [f"Notas da reuniao do projeto {projeto}."]
    partes.append("Decidimos: " + "; ".join(decisoes) + ".")
    if responsavel:
        partes.append(f"Responsavel geral: {responsavel}.")
    if prazo:
        partes.append(f"Prazo combinado: {prazo}.")
    for a in acoes:
        partes.append(f"Acao: {a['tarefa']}" +
                      (f" (dono: {a['dono']})." if a["dono"] else " (sem dono definido)."))
    esperado = {"projeto": projeto, "decisoes": decisoes,
                "responsavel": responsavel, "prazo": prazo, "acoes": acoes}
    return " ".join(partes), esperado


def build_deploy(rng, used):
    servico = _pick(rng, SERVICOS, used)
    ambiente = rng.choice(["dev", "staging", "producao"])
    versao = rng.choice(VERSOES)
    sucesso = rng.choice([True, True, False])
    duracao = rng.randint(45, 900) if rng.random() < 0.6 else None
    rollback = (not sucesso) and rng.random() < 0.7
    partes = [f"Deploy do {servico} versao {versao} em {ambiente}."]
    partes.append("Deploy concluido com sucesso." if sucesso
                  else "Deploy falhou durante a subida.")
    if duracao:
        partes.append(f"Duracao total: {duracao} segundos.")
    partes.append("Foi feito rollback para a versao anterior." if rollback
                  else "Nao houve rollback.")
    esperado = {"servico": servico, "ambiente": ambiente, "versao": versao,
                "sucesso": sucesso, "duracao_s": duracao, "rollback": rollback}
    return " ".join(partes), esperado


BUILDERS = {"issue_report": build_issue, "pr_descricao": build_pr,
            "log_erro": build_log, "api_erro": build_api,
            "reuniao_dev": build_reuniao, "deploy_evento": build_deploy}
PER_TYPE = 20


def generate():
    rng = random.Random(SEED)
    rows = []
    idx = 0
    for doc_type, builder in BUILDERS.items():
        used = set()
        for _ in range(PER_TYPE):
            idx += 1
            texto, esperado = builder(rng, used)
            if rng.random() < 0.3:
                texto += " " + rng.choice(FILLERS)
            nulls = [k for k, v in esperado.items() if v is None]
            # donos nulos dentro de acoes tambem contam como abstencao
            nested_nulls = sum(1 for a in esperado.get("acoes", [])
                               if a.get("dono") is None)
            rows.append({
                "id": f"so_{idx:03d}",
                "doc_type": doc_type,
                "complexity": SCHEMAS[doc_type]["complexity"],
                "text_ptbr": texto,
                "schema_json": json.dumps(SCHEMAS[doc_type]["fields"],
                                          ensure_ascii=False),
                "expected_json": json.dumps(esperado, ensure_ascii=False),
                "null_fields_json": json.dumps(nulls, ensure_ascii=False),
                "n_null_fields": len(nulls) + nested_nulls,
            })
    rng.shuffle(rows)
    for i, r in enumerate(rows, 1):
        r["id"] = f"so_{i:03d}"
    return rows


# ---------------------------------------------------------------- validator
def validate_against_schema(obj, fields):
    """Retorna lista de erros (vazia = valido). Mesmo validador do notebook."""
    errors = []
    if not isinstance(obj, dict):
        return ["nao e objeto"]
    for name, spec in fields.items():
        if name not in obj:
            errors.append(f"faltando:{name}")
            continue
        v = obj[name]
        if v is None:
            if not spec.get("nullable"):
                errors.append(f"null_indevido:{name}")
            continue
        t = spec["type"]
        if t == "str" and not isinstance(v, str):
            errors.append(f"tipo:{name}")
        elif t == "int" and (not isinstance(v, int) or isinstance(v, bool)):
            errors.append(f"tipo:{name}")
        elif t == "bool" and not isinstance(v, bool):
            errors.append(f"tipo:{name}")
        elif t == "enum" and v not in spec["values"]:
            errors.append(f"enum:{name}={v}")
        elif t == "array[str]" and not (isinstance(v, list)
                                        and all(isinstance(x, str) for x in v)):
            errors.append(f"tipo:{name}")
        elif t == "array[obj]":
            if not isinstance(v, list):
                errors.append(f"tipo:{name}")
            else:
                for item in v:
                    if not isinstance(item, dict) or not isinstance(item.get("tarefa"), str):
                        errors.append(f"item:{name}")
                    elif item.get("dono") is not None and not isinstance(item["dono"], str):
                        errors.append(f"item_dono:{name}")
    return errors


def _norm(s):
    v = unicodedata.normalize("NFKD", str(s).lower())
    return "".join(c for c in v if not unicodedata.combining(c))


def validate_rows(rows):
    problems = []
    if len(rows) != 120:
        problems.append(f"total {len(rows)} != 120")
    counts = Counter(r["doc_type"] for r in rows)
    for dt in SCHEMAS:
        if counts[dt] != PER_TYPE:
            problems.append(f"{dt}: {counts[dt]} != {PER_TYPE}")
    ids = [r["id"] for r in rows]
    if len(set(ids)) != len(ids):
        problems.append("ids duplicados")
    for r in rows:
        fields = SCHEMAS[r["doc_type"]]["fields"]
        esperado = json.loads(r["expected_json"])
        errs = validate_against_schema(esperado, fields)
        if errs:
            problems.append(f"{r['id']} esperado invalido: {errs}")
        if set(esperado) != set(fields):
            problems.append(f"{r['id']} chaves != schema")
        texto = _norm(r["text_ptbr"])
        for k, v in esperado.items():
            if v is None or isinstance(v, bool):
                continue
            if isinstance(v, (str, int)) and _norm(v) not in texto:
                # enum pode aparecer com outra caixa; ja normalizado
                problems.append(f"{r['id']} valor ausente do texto: {k}={v}")
            if isinstance(v, list):
                for item in v:
                    nome = item["tarefa"] if isinstance(item, dict) else item
                    if _norm(nome) not in texto:
                        problems.append(f"{r['id']} item ausente do texto: {nome}")
        nulls = json.loads(r["null_fields_json"])
        if sorted(nulls) != sorted(k for k, v in esperado.items() if v is None):
            problems.append(f"{r['id']} null_fields inconsistente")
    n_com_null = sum(1 for r in rows if r["n_null_fields"] > 0)
    if not (30 <= n_com_null <= 100):
        problems.append(f"cenarios com null fora da faixa: {n_com_null}")
    return problems


def main():
    rows = generate()
    problems = validate_rows(rows)
    if problems:
        raise SystemExit("VALIDACAO FALHOU:\n" + "\n".join(problems[:30]))
    fields = list(rows[0].keys())
    with open(HERE / "ptbr_structured_dev_120.csv", "w", newline="",
              encoding="utf-8") as f:
        w = csv.DictWriter(f, fieldnames=fields)
        w.writeheader()
        w.writerows(rows)
    with open(HERE / "ptbr_structured_dev_120.jsonl", "w", encoding="utf-8") as f:
        for r in rows:
            f.write(json.dumps(r, ensure_ascii=False) + "\n")
    print(f"OK: {len(rows)} cenarios | tipos: {dict(Counter(r['doc_type'] for r in rows))}")
    print("com campo null esperado:",
          sum(1 for r in rows if r["n_null_fields"] > 0),
          "| total de campos null:", sum(r["n_null_fields"] for r in rows))


if __name__ == "__main__":
    main()
