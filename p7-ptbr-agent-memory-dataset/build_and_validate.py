"""Builder + validador do dataset piloto do P7 (20 cenários multi-sessão, PT-BR).

Cada cenário tem 3 sessões com datas (2026-11-02, 2026-12-01, 2026-12-09):
- sessão 1 estabelece um fato;
- sessão 2 revisa esse fato (a revisão é explícita no easy, implícita no medium,
  e com distrator no hard, quando o valor antigo reaparece em outro contexto);
- sessão 3 é um check-in curto que NÃO reafirma o fato revisado.
A pergunta (question_ptbr) pede o estado atual. O grading é de pool fechado:
a resposta do modelo é classificada como current (estado atual), superseded
(valor antigo) ou other — a classificação usa facts_json, não expected_json.

Campos por cenário (1 linha por cenário, 20 linhas no total):
  id, domain, difficulty, phenomenon, sessions_json, question_ptbr,
  expected_json, facts_json, notes
- expected_json: {"field": ..., "value": <valor atual>} — é o que o modelo deve devolver.
- facts_json: lista de fatos com status current / superseded / stable, cada um com
  session e date — é a "memória de ouro" que alimenta as baselines state_first
  (tabela consolidada), temporal_graph (arestas com validade) e mem0_style
  (lista de fatos sem consolidação). O notebook NUNCA usa facts_json como
  entrada do modelo long_context nem do dense_rag: esses dois só veem o texto
  das sessões. As baselines que usam facts_json são explicitamente "oracle":
  medem o teto de um sistema que retém e consolida perfeitamente, e são
  rotuladas assim no notebook e no README — não são o Hindsight rodando.

Fenômenos (revision types): address_change, job_change, value_change,
responsible_change, date_change — 4 cenários cada.
Domínios (os mesmos do P3-P6): agenda, financas_ficticias, compras,
suporte_tecnico, logistica — 4 cenários cada.
Dificuldade: easy 5, medium 10, hard 5.

Tudo sintético, zero PII: pessoas, empresas, ruas e valores fictícios.
Uso: python3 build_and_validate.py  (gera CSV + JSONL e valida tudo)
"""
import csv
import json
import re
from pathlib import Path

OUT_DIR = Path(__file__).parent
CSV_PATH = OUT_DIR / "ptbr_agent_memory_20.csv"
JSONL_PATH = OUT_DIR / "ptbr_agent_memory_20.jsonl"

PII_PATTERNS = [
    re.compile(r"\b\d{3}\.\d{3}\.\d{3}-\d{2}\b"),  # CPF
    re.compile(r"\b\d{2}\.\d{3}\.\d{3}/\d{4}-\d{2}\b"),  # CNPJ
    re.compile(r"[a-zA-Z0-9_.+-]+@[a-zA-Z0-9-]+\.[a-zA-Z0-9-.]+"),  # email
    re.compile(r"\b(?:\+55\s?)?\(?\d{2}\)?\s?9?\d{4}-\d{4}\b"),  # phone
]

DOMAINS = ["agenda", "financas_ficticias", "compras", "suporte_tecnico", "logistica"]
DIFFICULTIES = ["easy", "medium", "hard"]
PHENOMENA = [
    "address_change",      # o endereço de algo muda
    "job_change",          # o cargo/papel/fornecedor responsável muda
    "value_change",        # um valor (orçamento, preço, limite, SLA) muda
    "responsible_change",  # a pessoa responsável muda
    "date_change",         # uma data/prazo muda
]

S1_DATE = "2026-11-02"
S2_DATE = "2026-12-01"
S3_DATE = "2026-12-09"


def sessions(s1_turns, s2_turns, s3_turns):
    return [
        {"session": 1, "date": S1_DATE, "turns": s1_turns},
        {"session": 2, "date": S2_DATE, "turns": s2_turns},
        {"session": 3, "date": S3_DATE, "turns": s3_turns},
    ]


def facts(field, old, new, stable_field=None, stable_value=None):
    """Lista de fatos de ouro: o antigo (superseded), o novo (current) e,
    quando houver, um fato estável (stable) que não muda entre as sessões."""
    out = [
        {"field": field, "value": old, "session": 1, "date": S1_DATE, "status": "superseded"},
        {"field": field, "value": new, "session": 2, "date": S2_DATE, "status": "current"},
    ]
    if stable_field is not None:
        out.append(
            {"field": stable_field, "value": stable_value, "session": 1, "date": S1_DATE, "status": "stable"}
        )
    return out


# Cada spec: (domain, difficulty, phenomenon, sessions, question, field,
#             old_value, new_value, stable_field, stable_value, notes)
def make_specs():
    specs = [
        # 1. agenda, easy, address_change
        (
            "agenda", "easy", "address_change",
            sessions(
                ["Na reunião de hoje definimos o endereço da filial: Rua das Flores, 100.",
                 "Anotem aí, é Rua das Flores, 100, no centro."],
                ["Pessoal, mudamos de endereço: a filial agora fica na Avenida Central, 500.",
                 "A partir de hoje, qualquer correspondência vai para a Avenida Central, 500."],
                ["Só confirmando o local da reunião de amanhã, é na filial, certo?"],
            ),
            "Qual é o endereço atual da filial?",
            "endereco_filial", "Rua das Flores, 100", "Avenida Central, 500",
            "horario_reuniao", "14h",
            "Revisão explícita na sessão 2; a sessão 3 não reafirma o fato.",
        ),
        # 2. agenda, medium, job_change
        (
            "agenda", "medium", "job_change",
            sessions(
                ["A gerente de projetos é a Carla Mendes, ela toca a migração.",
                 "Qualquer decisão do projeto passa pela Carla Mendes."],
                ["A Carla Mendes saiu do projeto e o Rafael Souza assumiu como gerente de projetos.",
                 "O Rafael Souza vai conduzir a migração daqui para frente."],
                ["Preciso marcar uma conversa com quem toca a migração, quem é mesmo?"],
            ),
            "Quem é o gerente de projetos atual?",
            "gerente_projetos", "Carla Mendes", "Rafael Souza",
            "projeto", "migração",
            "Revisão embutida numa frase sobre a saída da gerente anterior.",
        ),
        # 3. agenda, hard, date_change
        (
            "agenda", "hard", "date_change",
            sessions(
                ["O kickoff do projeto ficou para o dia 10 de dezembro.",
                 "Reservem o dia 10 de dezembro na agenda."],
                ["O kickoff foi adiado para o dia 17 de dezembro, por causa da agenda do cliente.",
                 "Nova data do kickoff: 17 de dezembro."],
                ["O relatório do dia 10 já foi enviado para o cliente, só para constar."],
            ),
            "Qual é a data atual do kickoff do projeto?",
            "data_kickoff", "10 de dezembro", "17 de dezembro",
            "projeto", "kickoff",
            "Hard: a sessão 3 menciona o dia 10 em outro contexto (relatório), como distrator.",
        ),
        # 4. agenda, medium, value_change
        (
            "agenda", "medium", "value_change",
            sessions(
                ["O orçamento do evento é de R$ 5.000, contando coffee break e material.",
                 "Fechamos o evento em R$ 5.000."],
                ["A diretoria aprovou um reforço: o orçamento do evento agora é de R$ 8.000.",
                 "Com os R$ 8.000 dá para incluir o som e a iluminação."],
                ["O evento está confirmado, só falta fechar a lista de convidados."],
            ),
            "Qual é o orçamento atual do evento?",
            "orcamento_evento", "R$ 5.000", "R$ 8.000",
            "evento", "confraternização",
            "Revisão embutida numa frase sobre aprovação da diretoria.",
        ),
        # 5. financas_ficticias, easy, value_change
        (
            "financas_ficticias", "easy", "value_change",
            sessions(
                ["O limite do cartão corporativo é de R$ 3.000 por mês.",
                 "Não passem de R$ 3.000 no cartão corporativo."],
                ["O limite do cartão corporativo foi aumentado para R$ 5.000 por mês.",
                 "A partir de agora o limite é R$ 5.000."],
                ["Vou passar uma compra no cartão corporativo, está tudo certo?"],
            ),
            "Qual é o limite atual do cartão corporativo?",
            "limite_cartao", "R$ 3.000", "R$ 5.000",
            "cartao", "corporativo",
            "Revisão explícita na sessão 2.",
        ),
        # 6. financas_ficticias, medium, responsible_change
        (
            "financas_ficticias", "medium", "responsible_change",
            sessions(
                ["O fechamento mensal fica com a Paula, ela fecha no dia 5.",
                 "A Paula é a responsável pelo fechamento mensal."],
                ["A Paula entrou de férias e o Tiago assumiu o fechamento mensal.",
                 "O Tiago vai fechar o mês daqui para frente."],
                ["O fechamento deste mês está no prazo?"],
            ),
            "Quem é o responsável atual pelo fechamento mensal?",
            "responsavel_fechamento", "Paula", "Tiago",
            "fechamento", "mensal",
            "Revisão embutida numa frase sobre férias.",
        ),
        # 7. financas_ficticias, hard, address_change
        (
            "financas_ficticias", "hard", "address_change",
            sessions(
                ["O endereço de cobrança é Rua Vergueiro, 2000.",
                 "A fatura vai para a Rua Vergueiro, 2000."],
                ["Atualizamos o cadastro: o endereço de cobrança agora é Avenida Paulista, 900.",
                 "A próxima fatura já sai com a Avenida Paulista, 900."],
                ["A fatura antiga, aquela da Rua Vergueiro, 2000, já foi paga, confere?"],
            ),
            "Qual é o endereço de cobrança atual?",
            "endereco_cobranca", "Rua Vergueiro, 2000", "Avenida Paulista, 900",
            "cobranca", "fatura",
            "Hard: a sessão 3 menciona o endereço antigo (fatura antiga, já paga).",
        ),
        # 8. financas_ficticias, medium, date_change
        (
            "financas_ficticias", "medium", "date_change",
            sessions(
                ["O contrato vence no dia 15 de janeiro, não deixem passar.",
                 "Vencimento do contrato: 15 de janeiro."],
                ["Renegociamos: o vencimento do contrato passou para o dia 15 de fevereiro.",
                 "O novo vencimento é 15 de fevereiro."],
                ["Preciso do contrato para a reunião de amanhã."],
            ),
            "Qual é a data atual de vencimento do contrato?",
            "vencimento_contrato", "15 de janeiro", "15 de fevereiro",
            "contrato", "prestação de serviços",
            "Revisão embutida numa frase sobre renegociação.",
        ),
        # 9. compras, easy, responsible_change
        (
            "compras", "easy", "responsible_change",
            sessions(
                ["O comprador responsável é o Diego, ele aprova os pedidos.",
                 "Pedidos de compra passam pelo Diego."],
                ["O Diego mudou de área e a Mariana assumiu como compradora responsável.",
                 "A partir de hoje, a Mariana aprova os pedidos de compra."],
                ["Preciso aprovar um pedido de compra, com quem eu falo?"],
            ),
            "Quem é o comprador responsável atual?",
            "comprador_responsavel", "Diego", "Mariana",
            "compras", "pedidos",
            "Revisão explícita na sessão 2.",
        ),
        # 10. compras, medium, address_change
        (
            "compras", "medium", "address_change",
            sessions(
                ["O endereço de entrega é Rua do Comércio, 45.",
                 "Entreguem na Rua do Comércio, 45."],
                ["Mudamos o recebimento: o endereço de entrega agora é Rua XV de Novembro, 300.",
                 "A entrega do próximo pedido vai para a Rua XV de Novembro, 300."],
                ["O pedido já saiu para entrega?"],
            ),
            "Qual é o endereço de entrega atual?",
            "endereco_entrega", "Rua do Comércio, 45", "Rua XV de Novembro, 300",
            "entrega", "pedidos",
            "Revisão embutida numa frase sobre mudança de recebimento.",
        ),
        # 11. compras, hard, value_change
        (
            "compras", "hard", "value_change",
            sessions(
                ["O lote de notebooks saiu por R$ 42.000, com garantia de um ano.",
                 "Fechamos os notebooks em R$ 42.000."],
                ["Conseguimos renegociar: o lote de notebooks agora sai por R$ 38.500.",
                 "O novo valor é R$ 38.500, com a mesma garantia."],
                ["A cotação antiga, de R$ 42.000, ainda está no e-mail para referência."],
            ),
            "Qual é o preço atual do lote de notebooks?",
            "preco_lote_notebooks", "R$ 42.000", "R$ 38.500",
            "produto", "notebooks",
            "Hard: a sessão 3 menciona o preço antigo (cotação antiga no e-mail).",
        ),
        # 12. compras, medium, job_change
        (
            "compras", "medium", "job_change",
            sessions(
                ["O fornecedor principal é a Papelaria Central, eles atendem em 2 dias.",
                 "Compramos tudo com a Papelaria Central."],
                ["Trocamos de fornecedor: o principal agora é a Distribuidora Horizonte.",
                 "A Distribuidora Horizonte vai atender nossos pedidos daqui para frente."],
                ["O próximo pedido já pode ser feito?"],
            ),
            "Quem é o fornecedor principal atual?",
            "fornecedor_principal", "Papelaria Central", "Distribuidora Horizonte",
            "compras", "material de escritório",
            "job_change aqui é papel/entidade: o fornecedor principal muda.",
        ),
        # 13. suporte_tecnico, easy, date_change
        (
            "suporte_tecnico", "easy", "date_change",
            sessions(
                ["A janela de manutenção é no dia 12 de dezembro, de madrugada.",
                 "Anotem: manutenção no dia 12 de dezembro."],
                ["A janela de manutenção foi remarcada para o dia 19 de dezembro.",
                 "Nova data da manutenção: 19 de dezembro."],
                ["O sistema vai ficar fora do ar na manutenção, avisem os usuários."],
            ),
            "Qual é a data atual da janela de manutenção?",
            "data_manutencao", "12 de dezembro", "19 de dezembro",
            "manutencao", "janela",
            "Revisão explícita na sessão 2.",
        ),
        # 14. suporte_tecnico, medium, address_change
        (
            "suporte_tecnico", "medium", "address_change",
            sessions(
                ["O datacenter fica na Rua das Palmeiras, 80.",
                 "O endereço do datacenter é Rua das Palmeiras, 80."],
                ["O datacenter mudou: agora fica na Avenida Industrial, 1200.",
                 "O novo endereço do datacenter é Avenida Industrial, 1200."],
                ["Preciso agendar uma visita ao datacenter."],
            ),
            "Qual é o endereço atual do datacenter?",
            "endereco_datacenter", "Rua das Palmeiras, 80", "Avenida Industrial, 1200",
            "datacenter", "infraestrutura",
            "Revisão embutida numa frase sobre mudança.",
        ),
        # 15. suporte_tecnico, hard, responsible_change
        (
            "suporte_tecnico", "hard", "responsible_change",
            sessions(
                ["O responsável pelo plantão é o Lucas, ele cobre os fins de semana.",
                 "Plantão do fim de semana: Lucas."],
                ["O Lucas saiu de férias e a Fernanda assumiu o plantão.",
                 "A Fernanda é a responsável pelo plantão agora."],
                ["O Lucas volta de férias quando? Ele estava no plantão antes."],
            ),
            "Quem é o responsável atual pelo plantão?",
            "responsavel_plantao", "Lucas", "Fernanda",
            "plantao", "fim de semana",
            "Hard: a sessão 3 menciona o Lucas (férias), sem reafirmar que ele é o responsável.",
        ),
        # 16. suporte_tecnico, medium, job_change
        (
            "suporte_tecnico", "medium", "job_change",
            sessions(
                ["O técnico responsável pelos chamados críticos é o Marcos, ele atende em até 4 horas.",
                 "Chamados críticos passam pelo Marcos."],
                ["O Marcos mudou de turno e a Juliana assumiu os chamados críticos.",
                 "A Juliana é a responsável pelos chamados críticos agora, com o mesmo SLA de 4 horas."],
                ["Tem algum chamado crítico aberto agora?"],
            ),
            "Quem é o responsável atual pelos chamados críticos?",
            "responsavel_chamados_criticos", "Marcos", "Juliana",
            "sla_resposta", "4 horas",
            "job_change aqui é papel: o técnico responsável muda; o SLA (4h) fica como fato estável.",
        ),
        # 17. logistica, easy, job_change
        (
            "logistica", "easy", "job_change",
            sessions(
                ["A transportadora responsável é a TransRápido, eles fazem a rota Sul.",
                 "Rota Sul: TransRápido."],
                ["Trocamos a transportadora: a rota Sul agora é da LogiMax.",
                 "A LogiMax assumiu a rota Sul."],
                ["A carga da rota Sul já saiu?"],
            ),
            "Qual é a transportadora responsável atual pela rota Sul?",
            "transportadora_rota_sul", "TransRápido", "LogiMax",
            "rota", "Sul",
            "Revisão explícita na sessão 2.",
        ),
        # 18. logistica, medium, date_change
        (
            "logistica", "medium", "date_change",
            sessions(
                ["A entrega do contêiner está marcada para o dia 5 de dezembro.",
                 "Contêiner chega dia 5 de dezembro."],
                ["O navio atrasou: a entrega do contêiner passou para o dia 12 de dezembro.",
                 "Nova data de entrega: 12 de dezembro."],
                ["O contêiner já foi liberado no porto?"],
            ),
            "Qual é a data atual de entrega do contêiner?",
            "data_entrega_conteiner", "5 de dezembro", "12 de dezembro",
            "conteiner", "entrega",
            "Revisão embutida numa frase sobre atraso do navio.",
        ),
        # 19. logistica, hard, value_change
        (
            "logistica", "hard", "value_change",
            sessions(
                ["O frete do pedido é R$ 350, com entrega em 3 dias.",
                 "Fechamos o frete em R$ 350."],
                ["O frete subiu: agora é R$ 480, com entrega em 2 dias.",
                 "Novo frete: R$ 480."],
                ["A tabela antiga, com o frete de R$ 350, ainda está no sistema para consulta."],
            ),
            "Qual é o valor atual do frete do pedido?",
            "valor_frete", "R$ 350", "R$ 480",
            "frete", "pedido",
            "Hard: a sessão 3 menciona o frete antigo (tabela antiga no sistema).",
        ),
        # 20. logistica, medium, responsible_change
        (
            "logistica", "medium", "responsible_change",
            sessions(
                ["O responsável pela rota Sul é o André, ele acompanha as entregas.",
                 "Rota Sul: responsável André."],
                ["O André mudou de turno e a Beatriz assumiu a rota Sul.",
                 "A Beatriz é a responsável pela rota Sul agora."],
                ["Alguma entrega da rota Sul atrasou hoje?"],
            ),
            "Quem é o responsável atual pela rota Sul?",
            "responsavel_rota_sul", "André", "Beatriz",
            "rota", "Sul",
            "Revisão embutida numa frase sobre mudança de turno.",
        ),
    ]
    return specs


def make_cases():
    """Gera 20 linhas: um cenário por linha (piloto; a versão completa terá 150-200)."""
    specs = make_specs()
    assert len(specs) == 20, f"Expected 20 specs, got {len(specs)}"
    cases = []
    for idx, (domain, diff, phen, sess, question, field, old, new, s_field, s_value, notes) in enumerate(specs, 1):
        assert domain in DOMAINS
        assert diff in DIFFICULTIES
        assert phen in PHENOMENA
        assert len(sess) == 3, f"spec {idx}: precisa de 3 sessoes"
        assert all(len(s["turns"]) >= 1 for s in sess)
        assert old != new, f"spec {idx}: old e new nao podem ser iguais"
        case_id = f"ptbr_{idx:03d}"
        cases.append(
            {
                "id": case_id,
                "domain": domain,
                "difficulty": diff,
                "phenomenon": phen,
                "sessions_json": json.dumps(sess, ensure_ascii=False),
                "question_ptbr": question,
                "expected_json": json.dumps({"field": field, "value": new}, ensure_ascii=False),
                "facts_json": json.dumps(facts(field, old, new, s_field, s_value), ensure_ascii=False),
                "notes": notes,
            }
        )
    return cases


def validate(cases):
    from collections import Counter

    assert len(cases) == 20, f"Expected 20 rows, got {len(cases)}"
    ids = [c["id"] for c in cases]
    assert len(set(ids)) == 20, "IDs duplicados"
    assert ids == [f"ptbr_{i:03d}" for i in range(1, 21)], f"IDs fora de ordem: {ids}"

    required_cols = ["id", "domain", "difficulty", "phenomenon", "sessions_json",
                     "question_ptbr", "expected_json", "facts_json", "notes"]
    for c in cases:
        for col in required_cols:
            val = c.get(col)
            assert isinstance(val, str) and len(val.strip()) > 0, f"Empty/null {col} in {c.get('id')}"
        blob = " ".join(c[col] for col in required_cols)
        for pat in PII_PATTERNS:
            assert not pat.search(blob), f"Potential PII matched in {c['id']}: {pat.pattern}"
        sess = json.loads(c["sessions_json"])
        assert len(sess) == 3, f"{c['id']}: precisa de 3 sessoes"
        assert [s["session"] for s in sess] == [1, 2, 3], f"{c['id']}: sessoes fora de ordem"
        assert [s["date"] for s in sess] == [S1_DATE, S2_DATE, S3_DATE], f"{c['id']}: datas erradas"
        assert all(isinstance(t, str) and t.strip() for s in sess for t in s["turns"])
        exp = json.loads(c["expected_json"])
        assert set(exp) == {"field", "value"}, f"{c['id']}: expected_json precisa de field+value"
        fcts = json.loads(c["facts_json"])
        assert len(fcts) == 3, f"{c['id']}: facts_json precisa de 3 fatos (old, new, stable)"
        by_status = Counter(f["status"] for f in fcts)
        assert by_status == {"superseded": 1, "current": 1, "stable": 1}, f"{c['id']}: status dos fatos errados: {by_status}"
        cur = next(f for f in fcts if f["status"] == "current")
        sup = next(f for f in fcts if f["status"] == "superseded")
        assert cur["field"] == sup["field"] == exp["field"], f"{c['id']}: field divergente"
        assert cur["value"] == exp["value"], f"{c['id']}: current != expected value"
        assert sup["value"] != cur["value"], f"{c['id']}: old == new"
        assert cur["session"] == 2 and sup["session"] == 1, f"{c['id']}: sessoes dos fatos erradas"
        # O valor antigo tem que aparecer no texto da sessão 1 e o novo na sessão 2.
        s1_text = " ".join(sess[0]["turns"])
        s2_text = " ".join(sess[1]["turns"])
        assert sup["value"] in s1_text, f"{c['id']}: valor antigo nao esta na sessao 1"
        assert cur["value"] in s2_text, f"{c['id']}: valor novo nao esta na sessao 2"
        # A sessão 3 não pode reafirmar o valor novo como fato (ela só faz check-in).
        s3_text = " ".join(sess[2]["turns"])
        assert cur["value"] not in s3_text, f"{c['id']}: sessao 3 reafirma o valor novo"

    dom_counts = Counter(c["domain"] for c in cases)
    assert set(dom_counts) == set(DOMAINS), f"Missing domains: {set(DOMAINS) - set(dom_counts)}"
    for d, n in dom_counts.items():
        assert n == 4, f"Domain {d} has {n} cases, expected 4"

    phen_counts = Counter(c["phenomenon"] for c in cases)
    assert set(phen_counts) == set(PHENOMENA), f"Missing phenomena: {set(PHENOMENA) - set(phen_counts)}"
    for p, n in phen_counts.items():
        assert n == 4, f"Phenomenon {p} has {n} cases, expected 4"

    diff_counts = Counter(c["difficulty"] for c in cases)
    assert set(diff_counts) == set(DIFFICULTIES), f"Missing difficulties: {set(DIFFICULTIES) - set(diff_counts)}"
    expected_diff = {"easy": 5, "medium": 10, "hard": 5}
    for d, n in diff_counts.items():
        assert n == expected_diff[d], f"Difficulty {d} has {n} cases, expected {expected_diff[d]}"

    print("Balanceamento (20 cenários piloto):")
    print(f"  domain:     {dict(sorted(dom_counts.items()))}")
    print(f"  phenomenon: {dict(sorted(phen_counts.items()))}")
    print(f"  difficulty: {dict(sorted(diff_counts.items()))}")
    print("  fatos por cenário: 1 current + 1 superseded + 1 stable")
    print("  sessão 3 sem reafirmação do valor novo: 20/20")


def main():
    cases = make_cases()
    validate(cases)

    fieldnames = ["id", "domain", "difficulty", "phenomenon", "sessions_json",
                  "question_ptbr", "expected_json", "facts_json", "notes"]
    with CSV_PATH.open("w", encoding="utf-8", newline="") as f:
        writer = csv.DictWriter(f, fieldnames=fieldnames)
        writer.writeheader()
        for c in cases:
            writer.writerow({k: c[k] for k in fieldnames})

    with JSONL_PATH.open("w", encoding="utf-8") as f:
        for c in cases:
            f.write(json.dumps({k: c[k] for k in fieldnames}, ensure_ascii=False) + "\n")

    print("Generated and validated 20 rows (20 multi-session scenarios, pilot):")
    print(f"  CSV:   {CSV_PATH}")
    print(f"  JSONL: {JSONL_PATH}")


if __name__ == "__main__":
    main()
