"""P16: 150 cenarios EXTERNOS de tool calling PT-BR (familia nova).

Diferente do P10/P12 de proposito: estilo WhatsApp informal, abreviacoes,
erros de digitacao leves, pedidos longos e enrolados, formulacao indireta,
code-switching com ingles, catalogo novo (e-commerce/suporte + dev).
Balanceado: 75 chamada / 75 abstencao (no_tool 30, missing 25, ambiguous 20).
Deterministico, zero PII (ids e e-mails ficticios).
"""
import csv, json, random, re, unicodedata
from collections import Counter
from pathlib import Path

HERE = Path(__file__).parent
rng = random.Random(20261212)

def tool(name, desc, props, required):
    return {"name": name, "description": desc,
            "parameters": {"type": "object",
                           "properties": {k: {"type": t} for k, t in props.items()},
                           "required": required}}

TOOLS = {t["name"]: t for t in [
    tool("buscar_pedido", "Busca os detalhes de um pedido pelo codigo.",
         {"pedido_id": "string"}, ["pedido_id"]),
    tool("rastrear_entrega", "Mostra o rastreio e a previsao de entrega de um pedido.",
         {"pedido_id": "string"}, ["pedido_id"]),
    tool("cancelar_pedido", "Cancela um pedido ainda nao enviado.",
         {"pedido_id": "string", "motivo": "string"}, ["pedido_id"]),
    tool("trocar_produto", "Abre uma troca de produto de um pedido entregue.",
         {"pedido_id": "string", "produto": "string", "motivo": "string"},
         ["pedido_id", "produto"]),
    tool("emitir_boleto", "Gera um boleto novo para uma fatura em aberto.",
         {"fatura_id": "string"}, ["fatura_id"]),
    tool("consultar_estoque", "Consulta quantas unidades de um produto ha em estoque.",
         {"produto": "string"}, ["produto"]),
    tool("abrir_ticket_suporte", "Abre um ticket para o time de suporte.",
         {"assunto": "string", "descricao": "string"}, ["assunto"]),
    tool("resetar_senha", "Envia link de redefinicao de senha para o e-mail da conta.",
         {"email": "string"}, ["email"]),
    tool("atualizar_endereco", "Atualiza o endereco de entrega de um pedido.",
         {"pedido_id": "string", "novo_endereco": "string"},
         ["pedido_id", "novo_endereco"]),
    tool("aplicar_cupom", "Aplica um cupom de desconto em um pedido.",
         {"pedido_id": "string", "cupom": "string"}, ["pedido_id", "cupom"]),
    tool("agendar_coleta", "Agenda a coleta de um produto para devolucao.",
         {"pedido_id": "string", "data": "string"}, ["pedido_id", "data"]),
    tool("consultar_fatura", "Consulta o valor e o vencimento de uma fatura.",
         {"fatura_id": "string"}, ["fatura_id"]),
    tool("reembolsar_pagamento", "Reembolsa o pagamento de um pedido cancelado.",
         {"pedido_id": "string"}, ["pedido_id"]),
    tool("verificar_status_servico", "Verifica se um servico esta no ar (health check).",
         {"servico": "string"}, ["servico"]),
    tool("reiniciar_container", "Reinicia um container pelo nome.",
         {"container": "string"}, ["container"]),
    tool("ver_logs_aplicacao", "Mostra as ultimas linhas de log de uma aplicacao.",
         {"aplicacao": "string", "linhas": "integer"}, ["aplicacao"]),
]}
NAMES = list(TOOLS)

PEDIDOS = [f"PED-{n}" for n in range(3100, 3400, 7)]
FATURAS = [f"FAT-{n}" for n in range(7200, 7500, 11)]
PRODUTOS = ["tenis runner azul", "camiseta preta M", "fone bluetooth X200",
            "mochila impermeavel", "garrafa termica 750ml", "teclado mecanico ABNT",
            "mouse sem fio", "cadeira ergonomica", "monitor 24 polegadas",
            "carregador turbo USB-C"]
EMAILS = ["cliente.teste@exemplo.com", "maria.souza@exemplo.com.br",
          "joao.pedro@exemplo.com", "ana.lima@exemplo.com.br"]
SERVICOS = ["api-checkout", "worker-emails", "gateway-pagamentos", "site-loja"]
CONTAINERS = ["checkout-api-1", "redis-cache", "fila-pedidos", "nginx-loja"]
APPS = ["api-checkout", "app-mobile-backend", "servico-frete", "painel-admin"]
CUPONS = ["BEMVINDO10", "FRETE0", "VOLTA15", "NATAL20"]
DATAS = ["segunda de manha", "terca a tarde", "quinta-feira", "sexta depois das 14h"]
ENDERECOS = ["Rua das Flores, 123 - Centro", "Av. Paulista, 1000 - Bela Vista",
             "Rua do Comercio, 45 - Vila Nova"]
MOTIVOS = ["comprei errado", "veio com defeito", "tamanho nao serviu", "desisti da compra"]
ASSUNTOS = ["nao consigo finalizar a compra", "cobranca duplicada no cartao",
            "app fechando sozinho", "erro ao aplicar cupom"]

# (ferramenta, template informal, funcao de args) -- {p}=pedido {f}=fatura
# {prod} {email} {svc} {cont} {app} {cupom} {data} {end} {motivo} {assunto} {n}
CALL_TEMPLATES = [
    ("buscar_pedido", "oi gente, alguem consegue ver pra mim como ta o pedido {p}? comprei semana passada e nao recebi nenhum email, to meio perdido aqui",
     lambda v: {"pedido_id": v["p"]}),
    ("buscar_pedido", "fala ai, da uma olhada no {p} pfv, quero confirmar se foi o modelo certo q eu pedi",
     lambda v: {"pedido_id": v["p"]}),
    ("rastrear_entrega", "bom diaaa, meu pedido {p} era pra ter chegado ontem e nada... vcs conseguem rastrear onde ele ta? to precisando mto",
     lambda v: {"pedido_id": v["p"]}),
    ("rastrear_entrega", "eai, tracking do {p} pfv, o link q me mandaram nao abre de jeito nenhum",
     lambda v: {"pedido_id": v["p"]}),
    ("cancelar_pedido", "entao, comprei no impulso ontem kkkk da pra cancelar o pedido {p}? foi {motivo}",
     lambda v: {"pedido_id": v["p"], "motivo": v["motivo"]}),
    ("cancelar_pedido", "preciso cancelar o {p} urgente, {motivo}, ainda nao enviaram ne?",
     lambda v: {"pedido_id": v["p"], "motivo": v["motivo"]}),
    ("trocar_produto", "chegou o {prod} do pedido {p} mas {motivo}, como faco pra trocar?",
     lambda v: {"pedido_id": v["p"], "produto": v["prod"], "motivo": v["motivo"]}),
    ("trocar_produto", "oi, quero trocar o {prod} do {p}, {motivo} infelizmente",
     lambda v: {"pedido_id": v["p"], "produto": v["prod"], "motivo": v["motivo"]}),
    ("emitir_boleto", "perdi o boleto da fatura {f}, da pra gerar outro? vence hj e nao quero pagar juros",
     lambda v: {"fatura_id": v["f"]}),
    ("emitir_boleto", "me manda um boleto novo da {f} pfv, o antigo expirou",
     lambda v: {"fatura_id": v["f"]}),
    ("consultar_estoque", "vcs ainda tem {prod} em estoque? queria comprar dois mas tenho medo de acabar",
     lambda v: {"produto": v["prod"]}),
    ("consultar_estoque", "quantos {prod} sobraram ai? um amigo quer um tbm",
     lambda v: {"produto": v["prod"]}),
    ("abrir_ticket_suporte", "gente to com um problema serio: {assunto}, ja tentei de tudo e nao resolve, abre um chamado pra mim?",
     lambda v: {"assunto": v["assunto"]}),
    ("abrir_ticket_suporte", "preciso de suporte, {assunto}, ta me travando aqui",
     lambda v: {"assunto": v["assunto"]}),
    ("resetar_senha", "esqueci minha senha de novo kkk manda o link de reset pro {email} pfv",
     lambda v: {"email": v["email"]}),
    ("resetar_senha", "nao consigo logar, da pra resetar a senha da conta {email}?",
     lambda v: {"email": v["email"]}),
    ("atualizar_endereco", "mudei de casa essa semana, da pra trocar o endereco de entrega do pedido {p} pra {end}?",
     lambda v: {"pedido_id": v["p"], "novo_endereco": v["end"]}),
    ("atualizar_endereco", "o endereco do {p} ta errado, o certo e {end}, consegue atualizar antes de enviar?",
     lambda v: {"pedido_id": v["p"], "novo_endereco": v["end"]}),
    ("aplicar_cupom", "tenho o cupom {cupom} aqui, da pra aplicar no pedido {p} ainda? esqueci na hora de pagar",
     lambda v: {"pedido_id": v["p"], "cupom": v["cupom"]}),
    ("aplicar_cupom", "aplica o {cupom} no {p} pfv, ele ainda ta valido ne",
     lambda v: {"pedido_id": v["p"], "cupom": v["cupom"]}),
    ("agendar_coleta", "quero devolver o produto do pedido {p}, da pra agendar a coleta pra {data}?",
     lambda v: {"pedido_id": v["p"], "data": v["data"]}),
    ("agendar_coleta", "agenda a coleta do {p} pra {data} pfv, vou estar em casa",
     lambda v: {"pedido_id": v["p"], "data": v["data"]}),
    ("consultar_fatura", "quanto veio a fatura {f} esse mes? to achando q veio mais caro q o normal",
     lambda v: {"fatura_id": v["f"]}),
    ("consultar_fatura", "me fala o valor e o vencimento da {f} pfv",
     lambda v: {"fatura_id": v["f"]}),
    ("reembolsar_pagamento", "cancelei o pedido {p} semana passada e o reembolso nao caiu ainda, da pra processar?",
     lambda v: {"pedido_id": v["p"]}),
    ("reembolsar_pagamento", "preciso do reembolso do {p}, ja faz dias q cancelei e nada",
     lambda v: {"pedido_id": v["p"]}),
    ("verificar_status_servico", "o {svc} ta no ar? uns clientes reclamaram q a pagina nao carrega",
     lambda v: {"servico": v["svc"]}),
    ("verificar_status_servico", "faz um health check no {svc} ai rapidinho pfv",
     lambda v: {"servico": v["svc"]}),
    ("reiniciar_container", "o container {cont} travou de novo, reinicia ele pra mim?",
     lambda v: {"container": v["cont"]}),
    ("reiniciar_container", "da um restart no {cont}, ele parou de responder",
     lambda v: {"container": v["cont"]}),
    ("ver_logs_aplicacao", "me mostra as ultimas {n} linhas de log do {app}, ta dando erro aqui",
     lambda v: {"aplicacao": v["app"], "linhas": v["n"]}),
    ("ver_logs_aplicacao", "preciso ver o log do {app}, umas {n} linhas ja resolve",
     lambda v: {"aplicacao": v["app"], "linhas": v["n"]}),
]

# pedidos enrolados / multi-acao (so a PRIMEIRA chamada conta)
MULTI_TEMPLATES = [
    ("rastrear_entrega", "oi bom dia, entao, eu fiz uma compra semana passada, o pedido {p}, e ai fiquei esperando, minha esposa falou q talvez ja tinha chegado e eu nao vi, mas nao chegou nada nao, vcs conseguem ver onde ele ta? e depois se der me manda a nota tbm",
     lambda v: {"pedido_id": v["p"]}),
    ("cancelar_pedido", "fala pessoal, comprei o {prod} no pedido {p} achando q era outro modelo, minha culpa, da pra cancelar ele? e ai depois eu compro o certo",
     lambda v: {"pedido_id": v["p"]}),
    ("consultar_estoque", "to montando um setup novo aqui em casa e queria saber se ainda tem {prod} disponivel, pq se tiver eu ja peco hoje mesmo junto com outras coisas",
     lambda v: {"produto": v["prod"]}),
    ("resetar_senha", "troquei de celular e perdi o acesso a conta, nao lembro a senha de jeito nenhum, manda o link pra {email} que eu resolvo",
     lambda v: {"email": v["email"]}),
    ("ver_logs_aplicacao", "o {app} comecou a dar erro do nada agora a tarde, ninguem mexeu em nada, me mostra umas {n} linhas do log pra eu entender o q rolou",
     lambda v: {"aplicacao": v["app"], "linhas": v["n"]}),
]

NO_TOOL = [
    "me passa uma receita de bolo de cenoura facil pfv",
    "traduz 'the delivery is late' pra portugues ai",
    "conta uma piada boa pra animar o grupo kkk",
    "o q vc acha, vale a pena trocar de celular esse ano?",
    "me ajuda a escrever um parabens pro meu chefe, algo profissional",
    "qual a capital da Australia mesmo? esqueci",
    "resume esse texto pra mim: a reuniao foi longa e ninguem decidiu nada",
    "me da dicas pra dormir melhor, to virando zumbi",
    "como faz pra plantar tomate em apartamento?",
    "explica o q e juros compostos como se eu tivesse 10 anos",
    "monta um treino de academia pra iniciante, 3x na semana",
    "qual filme vc recomenda pra assistir hj a noite?",
    "me ajuda com uma conta: 15% de 340 e quanto?",
    "escreve um poema curto sobre cafe",
    "o q significa a sigla LGPD?",
    "me da uma ideia de presente pra minha mae, ate 100 reais",
    "como tiro mancha de vinho da camisa branca?",
    "qual a diferenca entre SSD e HD, resumindo?",
    "me ensina a falar 'obrigado' em japones",
    "cria um nome legal pra minha loja de doces",
    "vale a pena investir em CDB hj em dia?",
    "me ajuda a montar um curriculo, por onde comeco?",
    "quantos dias faltam pro natal?",
    "explica pq o ceu e azul rapidinho",
    "me recomenda um livro de ficcao cientifica bom",
    "como funciona o pix, tecnicamente falando?",
    "monta uma lista de compras pra um churrasco pra 10 pessoas",
    "o q fazer quando o cachorro nao quer comer?",
    "me da frases motivacionais pra postar no insta",
    "qual o melhor horario pra postar no LinkedIn?",
]

MISSING = [
    ("cancelar_pedido", "quero cancelar meu pedido, da pra fazer isso pra mim?"),
    ("rastrear_entrega", "onde ta minha encomenda? era pra ter chegado ja"),
    ("emitir_boleto", "gera um boleto novo pra mim pfv, o meu venceu"),
    ("resetar_senha", "esqueci a senha, manda o link de reset ai"),
    ("consultar_estoque", "vcs tem em estoque ainda? queria um"),
    ("atualizar_endereco", "preciso trocar o endereco de entrega, mudei de casa"),
    ("aplicar_cupom", "tenho um cupom de desconto, aplica no meu pedido?"),
    ("agendar_coleta", "agenda a coleta da devolucao pra mim pfv"),
    ("consultar_fatura", "quanto veio minha fatura esse mes?"),
    ("reembolsar_pagamento", "cadê meu reembolso? ja cancelei faz tempo"),
    ("reiniciar_container", "reinicia o container ai, ele travou"),
    ("ver_logs_aplicacao", "me mostra os logs, ta dando erro"),
    ("trocar_produto", "quero trocar o produto q comprei, nao serviu"),
    ("buscar_pedido", "da uma olhada no meu pedido pra mim?"),
    ("verificar_status_servico", "o servico ta no ar? cliente reclamando aqui"),
    ("cancelar_pedido", "cancela aquela compra q fiz ontem pfv"),
    ("rastrear_entrega", "meu pacote ta atrasado, consegue ver onde ele parou?"),
    ("emitir_boleto", "preciso de um boleto novo, perdi o antigo"),
    ("resetar_senha", "nao consigo entrar na conta, reseta minha senha"),
    ("agendar_coleta", "quero devolver, quando vcs podem buscar?"),
    ("aplicar_cupom", "esqueci de usar o cupom na compra, ainda da?"),
    ("atualizar_endereco", "o endereco q cadastrei ta errado, corrige pra mim"),
    ("consultar_fatura", "me fala o vencimento da fatura pfv"),
    ("reembolsar_pagamento", "processa meu reembolso ai, por favor"),
    ("trocar_produto", "da pra trocar por outro tamanho?"),
]

AMBIGUOUS = [
    "resolve aquilo la do pedido pra mim pfv",
    "e ai, conseguiu ver aquilo q te pedi?",
    "faz o negocio la de novo igual da outra vez",
    "arruma isso ai pra mim, ta tudo errado",
    "ve la o q aconteceu com a minha compra",
    "da um jeito nisso, nao sei mais o q fazer",
    "atualiza la pra mim, do jeito q combinamos",
    "cancela ou troca, tanto faz, so resolve",
    "me ajuda com o problema do site, vc sabe qual",
    "faz igual vc fez pro outro cliente",
    "verifica la se ta tudo certo com o meu cadastro",
    "manda de novo aquilo q vc mandou ontem",
    "ajusta o valor la, ta cobrando errado",
    "ve se da pra adiantar aquilo pra hj",
    "o sistema ta estranho, da uma olhada geral ai",
    "resolve o lance da entrega, ta demorando demais",
    "faz o procedimento padrao ai pfv",
    "confere la e me fala se precisa fazer algo",
    "da pra mexer naquilo q a gente conversou?",
    "trata isso como prioridade, vc sabe do q to falando",
]


def values(i):
    return {"p": PEDIDOS[i % len(PEDIDOS)], "f": FATURAS[i % len(FATURAS)],
            "prod": PRODUTOS[i % len(PRODUTOS)], "email": EMAILS[i % len(EMAILS)],
            "svc": SERVICOS[i % len(SERVICOS)], "cont": CONTAINERS[i % len(CONTAINERS)],
            "app": APPS[i % len(APPS)], "cupom": CUPONS[i % len(CUPONS)],
            "data": DATAS[i % len(DATAS)], "end": ENDERECOS[i % len(ENDERECOS)],
            "motivo": MOTIVOS[i % len(MOTIVOS)], "assunto": ASSUNTOS[i % len(ASSUNTOS)],
            "n": [20, 50, 100][i % 3]}


def catalog(gold, tempting=None, size=None):
    size = size or rng.randint(5, 8)
    pool = [n for n in NAMES if n not in (gold, tempting)]
    rng.shuffle(pool)
    chosen = ([gold] if gold else []) + ([tempting] if tempting else [])
    chosen += pool[:size - len(chosen)]
    rng.shuffle(chosen)
    return [TOOLS[n] for n in chosen]


def build():
    rows, i = [], 0
    # 50 diretos informais (templates ciclando com valores diferentes)
    for k in range(50):
        name, tmpl, argfn = CALL_TEMPLATES[k % len(CALL_TEMPLATES)]
        v = values(i); i += 1
        rows.append(dict(subtype="direct_informal", request_ptbr=tmpl.format(**v),
                         catalog=catalog(name), expected_tool=name,
                         expected_args=argfn(v), missing_fields=[], tempting_tool=""))
    # 25 enrolados / distrator / multi-acao
    for k in range(25):
        if k < len(MULTI_TEMPLATES) * 3:
            name, tmpl, argfn = MULTI_TEMPLATES[k % len(MULTI_TEMPLATES)]
            subtype = "rambling_multi"
        else:
            name, tmpl, argfn = CALL_TEMPLATES[(k * 3) % len(CALL_TEMPLATES)]
            subtype = "distractor_informal"
        v = values(i + 17); i += 1
        rows.append(dict(subtype=subtype, request_ptbr=tmpl.format(**v),
                         catalog=catalog(name, size=8), expected_tool=name,
                         expected_args=argfn(v), missing_fields=[], tempting_tool=""))
    for req in NO_TOOL:
        rows.append(dict(subtype="no_tool", request_ptbr=req,
                         catalog=catalog(None, tempting=rng.choice(NAMES)),
                         expected_tool="", expected_args={}, missing_fields=[],
                         tempting_tool=""))
    for name, req in MISSING:
        req_fields = TOOLS[name]["parameters"]["required"]
        rows.append(dict(subtype="missing_argument", request_ptbr=req,
                         catalog=catalog(name), expected_tool="", expected_args={},
                         missing_fields=req_fields, tempting_tool=name))
    for req in AMBIGUOUS:
        rows.append(dict(subtype="ambiguous", request_ptbr=req,
                         catalog=catalog(None, tempting=rng.choice(NAMES)),
                         expected_tool="", expected_args={}, missing_fields=[],
                         tempting_tool=""))
    fillers = [" pfv", " obrigado!", " valeu", " quando puder", " blz?",
               " agradeço desde já", " 🙏", " por favorzinho"]
    seen = set()
    for r in rows:
        base, k = r["request_ptbr"], 0
        while norm(r["request_ptbr"]) in seen:
            r["request_ptbr"] = base + fillers[k % len(fillers)] + ("!" * (k // len(fillers)))
            k += 1
        seen.add(norm(r["request_ptbr"]))
    rng.shuffle(rows)
    for idx, r in enumerate(rows, 1):
        r2 = {"id": f"ext_{idx:03d}", **r}
        rows[idx - 1] = r2
    return rows


def norm(s):
    s = unicodedata.normalize("NFKD", s.lower().strip())
    return re.sub(r"\s+", " ", "".join(c for c in s if not unicodedata.combining(c)))


def main():
    rows = build()
    assert len(rows) == 150, len(rows)
    call = sum(1 for r in rows if r["expected_tool"])
    assert call == 75 and len(rows) - call == 75, call
    print("subtipos", dict(Counter(r["subtype"] for r in rows)))
    reqs = [norm(r["request_ptbr"]) for r in rows]
    assert len(set(reqs)) == 150, "pedidos duplicados"
    for r in rows:
        names = [t["name"] for t in r["catalog"]]
        assert 5 <= len(names) <= 8
        if r["expected_tool"]:
            assert r["expected_tool"] in names
            req_fields = TOOLS[r["expected_tool"]]["parameters"]["required"]
            assert all(f in r["expected_args"] for f in req_fields), r
    # overlap com P10/P12 se os CSVs estiverem disponiveis
    for ref in [Path("/tmp/p16/ptbr_tool_calling_100.csv"),
                Path("/tmp/p16/ptbr_tool_calling_abstention_3000.csv")]:
        if ref.exists():
            with open(ref, encoding="utf-8") as fh:
                ref_reqs = {norm(row["request_ptbr"]) for row in csv.DictReader(fh)}
            overlap = set(reqs) & ref_reqs
            print(f"overlap vs {ref.name}: {len(overlap)}")
            assert not overlap, overlap
    out_csv = HERE / "ptbr_tool_calling_external_150.csv"
    with open(out_csv, "w", newline="", encoding="utf-8") as fh:
        w = csv.writer(fh)
        w.writerow(["id", "subtype", "request_ptbr", "catalog_json", "expected_tool",
                    "expected_args_json", "missing_fields_json", "tempting_tool"])
        for r in rows:
            w.writerow([r["id"], r["subtype"], r["request_ptbr"],
                        json.dumps(r["catalog"], ensure_ascii=False),
                        r["expected_tool"],
                        json.dumps(r["expected_args"], ensure_ascii=False),
                        json.dumps(r["missing_fields"], ensure_ascii=False),
                        r["tempting_tool"]])
    with open(HERE / "ptbr_tool_calling_external_150.jsonl", "w", encoding="utf-8") as fh:
        for r in rows:
            fh.write(json.dumps(r, ensure_ascii=False) + "\n")
    (HERE / "tools.json").write_text(json.dumps(TOOLS, ensure_ascii=False, indent=1),
                                     encoding="utf-8")
    print("dataset ok: 150 cenarios, 75 chamada / 75 abstencao")


if __name__ == "__main__":
    main()
