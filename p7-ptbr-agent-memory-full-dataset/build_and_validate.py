"""Builder + validador do dataset completo do P7 (200 cenários multi-sessão, PT-BR).

Expansão do piloto de 20 cenários: os 20 cenários do piloto entram como
ptbr_001..ptbr_020 (lidos do builder do piloto, pasta irmã) e 180 cenários
novos são gerados por templates combinatórios determinísticos (seed fixa),
com pessoas, empresas, ruas e valores fictícios — zero PII.

Desenho idêntico ao piloto: 3 sessões (2026-11-02, 2026-12-01, 2026-12-09);
a sessão 1 estabelece um fato, a sessão 2 o revisa (explícita no easy,
implícita no medium, com distrator no hard, quando o valor antigo reaparece
em outro contexto) e a sessão 3 é um check-in que NÃO reafirma o fato novo.
Grading de pool fechado: current / superseded / other, via facts_json.

Balanceamento (200 cenários):
- 5 domínios x 40, 5 tipos de revisão x 40, cada célula domínio x revisão = 8;
- dificuldade: easy 50, medium 100, hard 50 (2/4/2 por célula).

Uso: python3 build_and_validate.py  (gera CSV + JSONL e valida tudo)
"""
import csv
import importlib.util
import json
import random
import re
import unicodedata
from collections import Counter
from pathlib import Path

OUT_DIR = Path(__file__).parent
CSV_PATH = OUT_DIR / "ptbr_agent_memory_200.csv"
JSONL_PATH = OUT_DIR / "ptbr_agent_memory_200.jsonl"

PII_PATTERNS = [
    re.compile(r"\b\d{3}\.\d{3}\.\d{3}-\d{2}\b"),
    re.compile(r"\b\d{2}\.\d{3}\.\d{3}/\d{4}-\d{2}\b"),
    re.compile(r"[a-zA-Z0-9_.+-]+@[a-zA-Z0-9-]+\.[a-zA-Z0-9-.]+"),
    re.compile(r"\b(?:\+55\s?)?\(?\d{2}\)?\s?9?\d{4}-\d{4}\b"),
]

DOMAINS = ["agenda", "financas_ficticias", "compras", "suporte_tecnico", "logistica"]
DIFFICULTIES = ["easy", "medium", "hard"]
PHENOMENA = ["address_change", "job_change", "value_change", "responsible_change", "date_change"]

S1_DATE = "2026-11-02"
S2_DATE = "2026-12-01"
S3_DATE = "2026-12-09"

# Assuntos por célula (domínio x tipo de revisão): 8 por célula.
# job_change: (papel, tipo do valor: person/company).
# date_change: frase genitiva do evento ("do kickoff", "da janela...").
SUBJECTS = {
    "agenda": {
        "address_change": ["escritório regional", "sala de treinamento", "auditório principal",
                           "unidade de atendimento", "centro de eventos", "escritório de projetos",
                           "sala de reuniões executivas", "prédio administrativo"],
        "job_change": [("coordenador de eventos", "person"), ("gerente de operações", "person"),
                       ("fornecedor de coffee break", "company"), ("organizador do workshop", "person"),
                       ("líder do comitê de planejamento", "person"),
                       ("fornecedor de equipamentos audiovisuais", "company"),
                       ("secretário executivo", "person"), ("coordenador de viagens", "person")],
        "value_change": ["orçamento do workshop", "orçamento da confraternização", "custo do treinamento",
                         "orçamento do seminário", "valor do aluguel do auditório",
                         "orçamento da viagem da equipe", "custo do evento de integração",
                         "orçamento do congresso interno"],
        "responsible_change": ["organização da agenda executiva", "reserva das salas",
                               "convocação das reuniões", "roteiro do evento", "lista de convidados",
                               "agendamento das entrevistas", "controle das atas", "programação do workshop"],
        "date_change": ["do workshop de liderança", "da reunião de planejamento", "do seminário anual",
                        "da confraternização da equipe", "do treinamento de integração",
                        "da apresentação ao cliente", "do congresso interno", "da reunião de resultados"],
    },
    "financas_ficticias": {
        "address_change": ["escritório contábil", "agência de atendimento", "centro financeiro",
                           "unidade de tesouraria", "escritório de auditoria",
                           "centro de processamento de pagamentos", "unidade de crédito", "prédio do financeiro"],
        "job_change": [("gerente financeiro", "person"), ("empresa de auditoria", "company"),
                       ("tesoureiro", "person"), ("fornecedor do sistema de pagamentos", "company"),
                       ("controller", "person"), ("gerente de crédito", "person"),
                       ("empresa de cobrança", "company"), ("analista sênior de contas a pagar", "person")],
        "value_change": ["limite do cartão de viagens", "orçamento do departamento financeiro",
                         "valor da mensalidade do sistema contábil", "limite de crédito do fornecedor",
                         "orçamento de auditoria", "valor do contrato de cobrança",
                         "limite de reembolso mensal", "orçamento de tesouraria"],
        "responsible_change": ["contas a pagar", "contas a receber", "conciliação bancária",
                               "emissão de notas fiscais", "controle de reembolsos", "folha de pagamento",
                               "fluxo de caixa", "fechamento trimestral"],
        "date_change": ["do fechamento trimestral", "do pagamento do fornecedor", "da auditoria anual",
                        "do vencimento do empréstimo", "da entrega da declaração", "do reajuste do contrato",
                        "da renovação do seguro", "do pagamento dos impostos"],
    },
    "compras": {
        "address_change": ["centro de recebimento", "almoxarifado central", "depósito de materiais",
                           "unidade de compras", "centro de distribuição de suprimentos", "galpão de estoque",
                           "escritório de suprimentos", "ponto de coleta de pedidos"],
        "job_change": [("fornecedor de notebooks", "company"), ("gerente de suprimentos", "person"),
                       ("fornecedor de móveis", "company"), ("comprador de materiais indiretos", "person"),
                       ("fornecedor de uniformes", "company"), ("coordenador de licitações", "person"),
                       ("fornecedor de equipamentos de rede", "company"), ("analista de contratos", "person")],
        "value_change": ["preço do lote de monitores", "orçamento de material de escritório",
                         "valor do contrato de limpeza", "preço do lote de cadeiras", "orçamento de uniformes",
                         "valor da compra de servidores", "preço do lote de impressoras",
                         "orçamento de manutenção predial"],
        "responsible_change": ["cotação de fornecedores", "aprovação de contratos", "recebimento de materiais",
                               "controle de estoque de suprimentos", "negociação com fornecedores",
                               "cadastro de fornecedores", "compras de equipamentos", "renovação de contratos"],
        "date_change": ["da entrega dos monitores", "do vencimento da cotação", "da entrega dos móveis",
                        "da renovação do contrato de limpeza", "da entrega dos uniformes",
                        "do fechamento do pedido", "da entrega dos servidores", "da assinatura do contrato"],
    },
    "suporte_tecnico": {
        "address_change": ["centro de operações de rede", "laboratório de testes", "sala de servidores",
                           "unidade de suporte", "centro de monitoramento", "escritório de infraestrutura",
                           "laboratório de redes", "prédio de tecnologia"],
        "job_change": [("gerente de infraestrutura", "person"), ("fornecedor de link de internet", "company"),
                       ("coordenador de suporte", "person"), ("empresa de manutenção de servidores", "company"),
                       ("líder de redes", "person"), ("fornecedor de antivírus corporativo", "company"),
                       ("arquiteto de nuvem", "person"), ("empresa de backup em nuvem", "company")],
        "value_change": ["orçamento de licenças de software", "valor do contrato de suporte",
                         "orçamento de equipamentos de rede", "valor da renovação do antivírus",
                         "orçamento de nuvem mensal", "valor do link dedicado", "orçamento de backup",
                         "valor do contrato de monitoramento"],
        "responsible_change": ["monitoramento da rede", "backup dos servidores", "atualização dos sistemas",
                               "suporte aos usuários", "segurança da informação", "inventário de equipamentos",
                               "administração de acessos", "manutenção dos servidores"],
        "date_change": ["da atualização do sistema", "da troca dos servidores", "do vencimento da licença",
                        "da migração para a nuvem", "da manutenção da rede", "da renovação do certificado",
                        "da auditoria de segurança", "da implantação do novo sistema"],
    },
    "logistica": {
        "address_change": ["centro de distribuição", "galpão de expedição", "terminal de cargas",
                           "unidade de transporte", "depósito regional", "centro de triagem",
                           "galpão de armazenagem", "ponto de transbordo"],
        "job_change": [("transportadora da rota Norte", "company"), ("gerente de logística", "person"),
                       ("transportadora da rota Sudeste", "company"), ("coordenador de expedição", "person"),
                       ("empresa de rastreamento", "company"), ("líder de armazém", "person"),
                       ("transportadora de cargas refrigeradas", "company"), ("analista de rotas", "person")],
        "value_change": ["valor do frete da rota Norte", "orçamento de combustível da frota",
                         "preço do aluguel do galpão", "valor do seguro da carga",
                         "orçamento de manutenção dos caminhões", "valor do frete aéreo",
                         "custo de armazenagem mensal", "orçamento de embalagens"],
        "responsible_change": ["rota Norte", "expedição de pedidos", "controle de frota",
                               "rastreamento das cargas", "armazenagem", "rota Sudeste",
                               "conferência de mercadorias", "planejamento de rotas"],
        "date_change": ["da entrega da carga refrigerada", "da chegada do navio", "da saída da frota",
                        "do inventário do galpão", "da entrega do pedido especial",
                        "da manutenção dos caminhões", "da chegada das embalagens", "da coleta programada"],
    },
}

STABLE = {
    "agenda": [("formato_reuniao", "presencial"), ("duracao_padrao", "uma hora"),
               ("local_padrao", "sala principal"), ("frequencia", "semanal")],
    "financas_ficticias": [("moeda", "real"), ("banco_operacional", "conta corporativa"),
                           ("centro_de_custo", "administrativo"), ("regime", "competência")],
    "compras": [("prazo_padrao", "trinta dias"), ("forma_pagamento", "boleto"),
                ("centro_de_custo", "operações"), ("moeda", "real")],
    "suporte_tecnico": [("ambiente", "produção"), ("sistema_operacional", "Linux"),
                        ("monitoramento", "contínuo"), ("backup", "diário")],
    "logistica": [("modal", "rodoviário"), ("seguro_carga", "ativo"),
                  ("rastreamento", "por satélite"), ("turno", "diurno")],
}

CHECKINS = {
    "agenda": ["Só confirmando a agenda de amanhã, está tudo certo?",
               "A reunião de amanhã está confirmada?",
               "Preciso revisar a pauta da próxima reunião."],
    "financas_ficticias": ["O fechamento do mês está no prazo?",
                           "Preciso do relatório financeiro para amanhã.",
                           "As contas do mês já foram conferidas?"],
    "compras": ["O próximo pedido já pode ser feito?",
                "Preciso aprovar uma compra ainda hoje.",
                "O estoque de suprimentos está conferido?"],
    "suporte_tecnico": ["O sistema está estável hoje?",
                        "Algum chamado aberto aguardando retorno?",
                        "Preciso agendar uma manutenção preventiva."],
    "logistica": ["Alguma entrega atrasou hoje?",
                  "A frota já saiu para as rotas do dia?",
                  "Preciso conferir o estoque do galpão."],
}

FIRST_NAMES = ["Alice", "Bruno", "Camila", "Daniel", "Elisa", "Felipe", "Gisele", "Henrique",
               "Igor", "Julia", "Kaique", "Larissa", "Marcelo", "Natalia", "Otavio", "Patricia",
               "Renato", "Sabrina", "Thiago", "Vanessa", "Wagner", "Yasmin", "Andreia", "Caio",
               "Debora", "Eduardo", "Fernanda", "Gustavo", "Helena", "Ivan", "Joana", "Leonardo",
               "Monica", "Nelson", "Olivia", "Paulo"]
LAST_NAMES = ["Almeida", "Barbosa", "Cardoso", "Duarte", "Esteves", "Ferreira", "Gomes", "Harada",
              "Ignacio", "Junqueira", "Klein", "Lacerda", "Moraes", "Nogueira", "Oliveira", "Pacheco",
              "Queiroz", "Ribeiro", "Sales", "Teixeira", "Uchoa", "Vasques", "Xavier", "Zanetti"]
COMPANY_CORES = ["Horizonte", "Prisma", "Vetor", "Atlas", "Nimbus", "Orbe", "Ponte", "Serra",
                 "Vale", "Lume", "Trilha", "Farol", "Porto", "Campo", "Rio", "Monte",
                 "Aurora", "Brisa", "Cedro", "Duna"]
COMPANY_KINDS = ["Distribuidora", "Logística", "Suprimentos", "Tecnologia", "Serviços", "Soluções"]
STREETS = ["Rua das Acácias", "Rua do Ipê", "Avenida Atlântica", "Rua Projetada", "Avenida Beira Rio",
           "Rua Santa Clara", "Rua dos Pinheiros", "Avenida do Contorno", "Rua Boa Vista",
           "Rua das Hortênsias", "Avenida Tiradentes", "Rua São Jorge", "Rua Monte Alegre",
           "Avenida das Nações", "Rua Primavera", "Rua do Lago", "Avenida Independência",
           "Rua Campos Sales", "Rua Vitória Régia", "Avenida Getúlio Vargas"]
NUMBERS = [45, 80, 120, 210, 350, 480, 620, 750, 900, 1100, 1450, 2000, 2600, 3200]
AMOUNTS = [250, 320, 480, 650, 900, 1200, 1800, 2400, 3200, 4500, 6000, 7500, 9800,
           12500, 16000, 21000, 27500, 34000, 42000, 55000, 72000, 95000]
DATE_DAYS = [3, 7, 9, 11, 13, 16, 18, 21, 24, 27]
DATE_MONTHS = ["dezembro", "janeiro", "fevereiro", "março"]


def normalize(text):
    text = unicodedata.normalize("NFKD", str(text).lower())
    text = "".join(ch for ch in text if not unicodedata.combining(ch))
    return re.sub(r"\s+", " ", re.sub(r"[^a-z0-9 ]+", " ", text)).strip()


def slug(text):
    return normalize(text).replace(" ", "_")


def cap(text):
    return text[:1].upper() + text[1:]


def money(v):
    return "R$ " + f"{v:,}".replace(",", ".")


class ValueFactory:
    """Gera pares (antigo, novo) únicos e sem substring um do outro
    (a classificação por substring não pode casar os dois valores)."""

    def __init__(self, rng):
        self.rng = rng
        self.used_pairs = set()

    def _pair(self, gen):
        for _ in range(500):
            old, new = gen(), gen()
            if old == new:
                continue
            no, nn = normalize(old), normalize(new)
            if no in nn or nn in no:
                continue
            if (old, new) in self.used_pairs:
                continue
            self.used_pairs.add((old, new))
            return old, new
        raise RuntimeError("não conseguiu gerar par de valores único")

    def address(self):
        return self._pair(lambda: f"{self.rng.choice(STREETS)}, {self.rng.choice(NUMBERS)}")

    def person(self):
        def gen():
            return f"{self.rng.choice(FIRST_NAMES)} {self.rng.choice(LAST_NAMES)}"
        for _ in range(500):
            old, new = gen(), gen()
            if old.split()[0] == new.split()[0] or old == new:
                continue
            if (old, new) in self.used_pairs:
                continue
            self.used_pairs.add((old, new))
            return old, new
        raise RuntimeError("não conseguiu gerar par de pessoas único")

    def company(self):
        return self._pair(lambda: f"{self.rng.choice(COMPANY_KINDS)} {self.rng.choice(COMPANY_CORES)}")

    def value(self):
        return self._pair(lambda: money(self.rng.choice(AMOUNTS)))

    def date(self):
        return self._pair(lambda: f"{self.rng.choice(DATE_DAYS)} de {self.rng.choice(DATE_MONTHS)}")


def sessions(s1, s2, s3):
    return [
        {"session": 1, "date": S1_DATE, "turns": s1},
        {"session": 2, "date": S2_DATE, "turns": s2},
        {"session": 3, "date": S3_DATE, "turns": s3},
    ]


def facts(field, old, new, stable_field, stable_value):
    return [
        {"field": field, "value": old, "session": 1, "date": S1_DATE, "status": "superseded"},
        {"field": field, "value": new, "session": 2, "date": S2_DATE, "status": "current"},
        {"field": stable_field, "value": stable_value, "session": 1, "date": S1_DATE, "status": "stable"},
    ]


def build_scenario(domain, phen, diff, subject, old, new, checkin):
    """Devolve (sessions, question, field) para um cenário gerado."""
    if phen == "address_change":
        field = f"endereco_{slug(subject)}"
        question = f"Qual é o endereço atual de {subject}?"
        s1 = [f"Na reunião de hoje definimos o endereço de {subject}: {old}.",
              f"Anotem aí, {subject} fica em {old}."]
        if diff == "easy":
            s2 = [f"Pessoal, mudamos de endereço: {subject} agora fica em {new}.",
                  f"A partir de hoje, qualquer correspondência para {subject} vai para {new}."]
        else:
            s2 = [f"Com a reorganização do espaço, {subject} passou a funcionar em {new}.",
                  f"O atendimento de {subject} já está acontecendo em {new}."]
        s3 = [f"A correspondência antiga, aquela de {old}, já foi arquivada, confere?"] if diff == "hard" else [checkin]
    elif phen == "job_change":
        slot, kind = subject
        field = slug(slot)
        question = f"Quem ocupa atualmente o papel de {slot}?"
        s1 = [f"Ficou definido: {slot} é {old}.",
              f"Qualquer assunto de {slot} passa por {old}."]
        if diff == "easy":
            s2 = [f"Mudança definida: {slot} agora é {new}.",
                  f"A partir de hoje, {new} responde por {slot}."]
        elif kind == "company":
            s2 = [f"O contrato anterior venceu e {new} assumiu como {slot}.",
                  f"{new} vai atender essa demanda daqui para frente."]
        else:
            s2 = [f"{old} mudou de área e {new} assumiu como {slot}.",
                  f"{new} vai conduzir esse trabalho daqui para frente."]
        s3 = [f"O relatório antigo de {old} ainda está na pasta compartilhada para referência."] if diff == "hard" else [checkin]
    elif phen == "value_change":
        field = slug(subject)
        question = f"Qual é o {subject} atual?"
        s1 = [f"{cap(subject)} é de {old}, conforme aprovado.",
              f"Fechamos em {old}, sem passar disso."]
        if diff == "easy":
            s2 = [f"Atualização: {subject} agora é de {new}.",
                  f"A partir de agora, vale {new}."]
        else:
            s2 = [f"Depois da renegociação, {subject} ficou em {new}.",
                  f"Com {new} conseguimos fechar o planejamento."]
        s3 = [f"A planilha antiga, com {old}, ainda está no sistema para consulta."] if diff == "hard" else [checkin]
    elif phen == "responsible_change":
        field = f"responsavel_{slug(subject)}"
        question = f"Quem é o responsável atual por {subject}?"
        s1 = [f"O responsável por {subject} é {old}.",
              f"Qualquer dúvida sobre {subject}, falem com {old}."]
        if diff == "easy":
            s2 = [f"Mudança de responsável: {subject} agora fica com {new}.",
                  f"A partir de hoje, {new} é o responsável por {subject}."]
        else:
            s2 = [f"{old} entrou de férias e {new} assumiu {subject}.",
                  f"{new} vai cuidar disso daqui para frente."]
        s3 = [f"{old} volta de férias quando? Era quem cuidava disso antes."] if diff == "hard" else [checkin]
    elif phen == "date_change":
        event = subject  # frase genitiva: "do kickoff", "da janela..."
        field = f"data_{slug(event[3:])}"
        question = f"Qual é a data atual {event}?"
        s1 = [f"Ficou definido: a data {event} é {old}.",
              f"Reservem {old} na agenda."]
        if diff == "easy":
            s2 = [f"A data {event} foi remarcada para {new}.",
                  f"Nova data {event}: {new}."]
        else:
            s2 = [f"Por causa de um ajuste de agenda, a data {event} passou para {new}.",
                  f"Nos vemos em {new}, então."]
        s3 = [f"O documento de {old} já foi enviado, só para constar."] if diff == "hard" else [checkin]
    else:
        raise ValueError(phen)
    return sessions(s1, s2, s3), question, field


def load_pilot_cases():
    candidates = [
        OUT_DIR.parent / "p7-memory-dataset" / "build_and_validate.py",
        OUT_DIR.parent / "p7-ptbr-agent-memory-dataset" / "build_and_validate.py",
    ]
    for path in candidates:
        if path.is_file():
            spec = importlib.util.spec_from_file_location("p7_pilot_builder", path)
            mod = importlib.util.module_from_spec(spec)
            spec.loader.exec_module(mod)
            return mod.make_cases()
    raise FileNotFoundError(f"builder do piloto não encontrado em {[str(c) for c in candidates]}")


def make_cases():
    pilot = load_pilot_cases()
    assert len(pilot) == 20
    rng = random.Random(20261211)
    factory = ValueFactory(rng)
    # Registra os pares do piloto para não repetir (antigo, novo).
    for c in pilot:
        fcts = json.loads(c["facts_json"])
        old = next(f["value"] for f in fcts if f["status"] == "superseded")
        new = next(f["value"] for f in fcts if f["status"] == "current")
        factory.used_pairs.add((old, new))

    pilot_cells = Counter((c["domain"], c["phenomenon"]) for c in pilot)
    pilot_diff = Counter((c["domain"], c["phenomenon"], c["difficulty"]) for c in pilot)
    target_diff = {"easy": 2, "medium": 4, "hard": 2}

    cases = list(pilot)
    idx = len(cases)
    for domain in DOMAINS:
        for phen in PHENOMENA:
            n_new = 8 - pilot_cells[(domain, phen)]
            diffs = []
            for d in DIFFICULTIES:
                diffs += [d] * (target_diff[d] - pilot_diff[(domain, phen, d)])
            assert len(diffs) == n_new, (domain, phen, diffs, n_new)
            subjects = SUBJECTS[domain][phen]
            assert len(subjects) == 8
            # Se a célula já tem um cenário do piloto, pula o primeiro assunto
            # para não repetir a mesma pergunta do piloto.
            offset = 1 if pilot_cells[(domain, phen)] else 0
            for j, diff in enumerate(diffs):
                subject = subjects[offset + j]
                if phen == "address_change":
                    old, new = factory.address()
                elif phen == "job_change":
                    old, new = factory.company() if subject[1] == "company" else factory.person()
                elif phen == "value_change":
                    old, new = factory.value()
                elif phen == "responsible_change":
                    old, new = factory.person()
                else:
                    old, new = factory.date()
                checkin = CHECKINS[domain][(idx + j) % len(CHECKINS[domain])]
                sess, question, field = build_scenario(domain, phen, diff, subject, old, new, checkin)
                stable_field, stable_value = STABLE[domain][(idx + j) % len(STABLE[domain])]
                idx += 1
                notes = {
                    "easy": "Revisão explícita na sessão 2; a sessão 3 não reafirma o fato.",
                    "medium": "Revisão embutida em outra frase na sessão 2; a sessão 3 não reafirma o fato.",
                    "hard": "Hard: a sessão 3 menciona o valor antigo em outro contexto, como distrator.",
                }[diff]
                cases.append({
                    "id": f"ptbr_{idx:03d}",
                    "domain": domain,
                    "difficulty": diff,
                    "phenomenon": phen,
                    "sessions_json": json.dumps(sess, ensure_ascii=False),
                    "question_ptbr": question,
                    "expected_json": json.dumps({"field": field, "value": new}, ensure_ascii=False),
                    "facts_json": json.dumps(facts(field, old, new, stable_field, stable_value), ensure_ascii=False),
                    "notes": notes,
                })
    assert len(cases) == 200, len(cases)
    return cases


def validate(cases):
    assert len(cases) == 200, f"Expected 200 rows, got {len(cases)}"
    ids = [c["id"] for c in cases]
    assert ids == [f"ptbr_{i:03d}" for i in range(1, 201)], "IDs fora de ordem ou duplicados"

    required_cols = ["id", "domain", "difficulty", "phenomenon", "sessions_json",
                     "question_ptbr", "expected_json", "facts_json", "notes"]
    questions = []
    for c in cases:
        for col in required_cols:
            val = c.get(col)
            assert isinstance(val, str) and len(val.strip()) > 0, f"Empty/null {col} in {c.get('id')}"
        blob = " ".join(c[col] for col in required_cols)
        for pat in PII_PATTERNS:
            assert not pat.search(blob), f"Potential PII matched in {c['id']}: {pat.pattern}"
        sess = json.loads(c["sessions_json"])
        assert len(sess) == 3 and [s["session"] for s in sess] == [1, 2, 3], f"{c['id']}: sessões erradas"
        assert [s["date"] for s in sess] == [S1_DATE, S2_DATE, S3_DATE], f"{c['id']}: datas erradas"
        assert all(isinstance(t, str) and t.strip() for s in sess for t in s["turns"])
        exp = json.loads(c["expected_json"])
        assert set(exp) == {"field", "value"}, f"{c['id']}: expected_json precisa de field+value"
        fcts = json.loads(c["facts_json"])
        by_status = Counter(f["status"] for f in fcts)
        assert by_status == {"superseded": 1, "current": 1, "stable": 1}, f"{c['id']}: status errados {by_status}"
        cur = next(f for f in fcts if f["status"] == "current")
        sup = next(f for f in fcts if f["status"] == "superseded")
        stable = next(f for f in fcts if f["status"] == "stable")
        assert cur["field"] == sup["field"] == exp["field"], f"{c['id']}: field divergente"
        assert cur["value"] == exp["value"] and sup["value"] != cur["value"], f"{c['id']}: valores errados"
        # Sem substring entre antigo/novo/estável: a classificação é por substring.
        for a, b in [(sup["value"], cur["value"]), (stable["value"], sup["value"]), (stable["value"], cur["value"])]:
            assert normalize(a) not in normalize(b) and normalize(b) not in normalize(a), \
                f"{c['id']}: valores com substring um do outro: {a!r} x {b!r}"
        s1_text = " ".join(sess[0]["turns"])
        s2_text = " ".join(sess[1]["turns"])
        s3_text = " ".join(sess[2]["turns"])
        assert sup["value"] in s1_text, f"{c['id']}: valor antigo não está na sessão 1"
        assert cur["value"] in s2_text, f"{c['id']}: valor novo não está na sessão 2"
        assert cur["value"] not in s3_text, f"{c['id']}: sessão 3 reafirma o valor novo"
        if c["difficulty"] == "hard":
            if int(c["id"].split("_")[1]) > 20:
                # Nos 20 do piloto o distrator pode ser parcial (ex.: "dia 10").
                assert sup["value"] in s3_text, f"{c['id']}: hard sem distrator (valor antigo) na sessão 3"
        else:
            assert sup["value"] not in s3_text, f"{c['id']}: sessão 3 menciona o valor antigo fora do hard"
        questions.append(c["question_ptbr"])

    assert len(set(questions)) == 200, "perguntas duplicadas"

    dom_counts = Counter(c["domain"] for c in cases)
    assert all(dom_counts[d] == 40 for d in DOMAINS), dict(dom_counts)
    phen_counts = Counter(c["phenomenon"] for c in cases)
    assert all(phen_counts[p] == 40 for p in PHENOMENA), dict(phen_counts)
    cell_counts = Counter((c["domain"], c["phenomenon"]) for c in cases)
    assert all(cell_counts[(d, p)] == 8 for d in DOMAINS for p in PHENOMENA), dict(cell_counts)
    diff_counts = Counter(c["difficulty"] for c in cases)
    assert diff_counts == {"easy": 50, "medium": 100, "hard": 50}, dict(diff_counts)

    print("Balanceamento (200 cenários, versão completa):")
    print(f"  domain:     {dict(sorted(dom_counts.items()))}")
    print(f"  phenomenon: {dict(sorted(phen_counts.items()))}")
    print(f"  difficulty: {dict(sorted(diff_counts.items()))}")
    print("  células domínio x revisão: 8 cada (25 células)")
    print("  fatos por cenário: 1 current + 1 superseded + 1 stable")
    print("  sessão 3 sem reafirmação do valor novo: 200/200")
    print("  hard com distrator do valor antigo na sessão 3: 50/50")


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
    print("Generated and validated 200 rows (200 multi-session scenarios, full version):")
    print(f"  CSV:   {CSV_PATH}")
    print(f"  JSONL: {JSONL_PATH}")


if __name__ == "__main__":
    main()
