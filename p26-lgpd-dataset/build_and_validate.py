#!/usr/bin/env python3
"""Build P26 dataset: 120 synthetic PT-BR docs for LGPD redaction.

Zero real PII by construction:
- Names are invented first/surname combinations; companies, streets,
  neighbourhoods and cities are fictional.
- CPF/CNPJ have deliberately INVALID check digits (flipped last digit),
  so they cannot be valid real documents.
- PIX keys use @exemplo.invalid, DDD 00, or a random UUID-like key.
- Court process numbers use tribunal code 99 (nonexistent).
- CEPs start with 00000 (nonexistent range).
Deterministic (seed 26). Writes CSV + JSONL next to this script.
"""
import csv
import json
import random
import re
import unicodedata
from collections import Counter
from pathlib import Path

ROOT = Path(__file__).parent
rng = random.Random(26)

FIRST = ["Aureliano", "Belarmino", "Clementina", "Dorival", "Eulina",
         "Firmino", "Gercina", "Hermógenes", "Iracema", "Juvenal",
         "Laudelina", "Malaquias", "Nazaré", "Odilon", "Palmiro",
         "Quitéria", "Rosalvo", "Sebastiana", "Teobaldo", "Ubaldo",
         "Valdomiro", "Zulmira", "Anacleto", "Berenice", "Casemiro",
         "Doralice", "Epitácio", "Florinda", "Gumercindo", "Honorata",
         "Inocêncio", "Jandira", "Leovigildo", "Marciana", "Norberto",
         "Ondina", "Praxedes", "Raimunda", "Salustiano", "Tertuliano"]
LAST = ["Alvorada", "Barreirinha", "Cachoeirinha", "Douradinho",
        "Esperancinha", "Figueirinha", "Gameleira", "Horizontina",
        "Igarapé", "Jacarandá", "Laranjeirinha", "Mangabeira",
        "Nogueirinha", "Oliveirinha", "Palmital", "Quaresmeira",
        "Ribeirinha", "Sapucaia", "Tamarindeira", "Umbuzeiro",
        "Videirinha", "Xerém", "Zabelê", "Aroeirinha", "Barriguda",
        "Catingueira", "Dendezeiro", "Embaúba", "Faveirinha",
        "Gravatá", "Ingazeira", "Jatobazinho", "Limoeirinho",
        "Macambira", "Nogueirão", "Oiticica", "Pequizeiro",
        "Quixabeira", "Sucupira", "Tamboril"]
COMPANIES = ["Vetor Sul Serviços Fictícios LTDA", "Horizonte Claro Comércio Simulado ME",
             "Ponte Alta Logística Inventada LTDA", "Vale Sereno Clínica Simulada LTDA",
             "Trilha Nova Tecnologia Fictícia SA", "Porto Manso Alimentos Simulados LTDA",
             "Serra Azul Manutenção Inventada ME", "Campo Largo Energia Simulada LTDA",
             "Rio Manso Telecom Fictícia SA", "Pedra Lisa Construções Simuladas LTDA"]
STREETS = ["Rua Projetada Alfa", "Rua Projetada Beta", "Avenida do Parque Simulado",
           "Rua das Palmeiras Inventadas", "Avenida Central Fictícia",
           "Rua do Lago Simulado", "Travessa Horizonte Novo", "Rua Projetada Gama"]
BAIRROS = ["Bairro Horizonte Novo", "Bairro Vale Simulado", "Bairro Parque Inventado",
           "Bairro Serra Fictícia", "Bairro Lago Azul Simulado"]
CITIES = [("Santa Aurora do Vale", "SP"), ("Porto Sereno do Sul", "PR"),
          ("Alto Horizonte Simulado", "MG"), ("Vila Esperança Fictícia", "GO"),
          ("Monte Claro Inventado", "SC"), ("Rio Manso Simulado", "RS")]
PROFESSIONS = ["relojoeiro aposentado", "afinador de pianos", "cartógrafo náutico",
               "restauradora de vitrais", "colecionador de selos profissional",
               "mestre cervejeiro artesanal", "guia de observação de aves",
               "encadernadora de livros raros", "reparador de órgãos de tubo",
               "perita em caligrafia forense", "criador de abelhas sem ferrão",
               "técnica em próteses oculares"]
CONTRACT_OBJECTS = ["manutenção preventiva de climatização",
                    "suporte técnico de rede interna", "limpeza predial programada",
                    "locação de equipamentos de impressão", "consultoria em inventário patrimonial",
                    "transporte de mercadorias fracionadas"]
PRODUCTS = ["plano de internet residencial", "assinatura de streaming familiar",
            "seguro residencial básico", "cartão de crédito consignado simulado",
            "plano de telefonia móvel", "financiamento de eletrodoméstico"]
SPECIALTIES = ["cardiologia preventiva", "ortopedia do joelho", "dermatologia clínica",
               "oftalmologia geral", "fisioterapia respiratória", "nutrição clínica"]
PROCEDURES = ["avaliação clínica de rotina", "exame de imagem não invasivo",
              "sessão de fisioterapia orientada", "consulta de retorno programada",
              "coleta laboratorial de rotina", "avaliação funcional periódica"]


def slug(text):
    text = unicodedata.normalize("NFKD", text.lower())
    return "".join(c for c in text if not unicodedata.combining(c)).replace(" ", ".")


def cpf_dv(digits):
    def dv(ds, weights):
        s = sum(int(d) * w for d, w in zip(ds, weights)) % 11
        return 0 if s < 2 else 11 - s
    d1 = dv(digits, range(10, 1, -1))
    d2 = dv(digits + str(d1), range(11, 1, -1))
    return d1, d2


def make_cpf():
    while True:
        base = "".join(str(rng.randrange(10)) for _ in range(9))
        if len(set(base)) > 1:
            break
    d1, d2 = cpf_dv(base)
    d2 = (d2 + 1) % 10  # deliberately invalid check digit
    return f"{base[:3]}.{base[3:6]}.{base[6:9]}-{d1}{d2}"


def cnpj_dv(digits):
    def dv(ds):
        weights = list(range(len(ds) + 1, 1, -1))
        weights = [w - 8 if w > 9 else w for w in weights]
        s = sum(int(d) * w for d, w in zip(ds, weights)) % 11
        return 0 if s < 2 else 11 - s
    d1 = dv(digits)
    return d1, dv(digits + str(d1))


def make_cnpj():
    base = "".join(str(rng.randrange(10)) for _ in range(8)) + "0001"
    d1, d2 = cnpj_dv(base)
    d2 = (d2 + 1) % 10  # deliberately invalid check digit
    return f"{base[:2]}.{base[2:5]}.{base[5:8]}/{base[8:12]}-{d1}{d2}"


def valid_cpf(value):
    d = re.sub(r"\D", "", value)
    return cpf_dv(d[:9]) == (int(d[9]), int(d[10]))


def valid_cnpj(value):
    d = re.sub(r"\D", "", value)
    return cnpj_dv(d[:12]) == (int(d[12]), int(d[13]))


used_names = set()


def make_name():
    while True:
        name = f"{rng.choice(FIRST)} {rng.choice(LAST)}"
        if name not in used_names:
            used_names.add(name)
            return name


def make_pix(name, i):
    kind = i % 3
    if kind == 0:
        return f"{slug(name)}@exemplo.invalid"
    if kind == 1:
        return f"(00) 9{rng.randrange(1000, 10000)}-{rng.randrange(1000, 10000)}"
    hexs = "".join(rng.choice("0123456789abcdef") for _ in range(32))
    return f"{hexs[:8]}-{hexs[8:12]}-{hexs[12:16]}-{hexs[16:20]}-{hexs[20:]}"


def make_process():
    return (f"{rng.randrange(1000000, 10000000)}-{rng.randrange(10, 100)}."
            f"{rng.choice([2024, 2025, 2026])}.8.99.{rng.randrange(1000, 10000)}")


def make_address():
    city, uf = rng.choice(CITIES)
    street = rng.choice(STREETS)
    number = rng.randrange(12, 2900)
    cep = f"00000-{rng.randrange(100, 1000)}"
    value = f"{street}, nº {number}, {rng.choice(BAIRROS)}, {city}/{uf}, CEP {cep}"
    return value, [value, cep, f"{street}, nº {number}"], city


def entities_for(name, extra_name, i):
    cpf, cnpj = make_cpf(), make_cnpj()
    address, addr_terms, city = make_address()
    pix, process = make_pix(name, i), make_process()
    ents = [
        {"type": "NOME", "value": name,
         "check_terms": [name, name.split()[0], name.split()[-1]]},
        {"type": "CPF", "value": cpf,
         "check_terms": [cpf, re.sub(r"\D", "", cpf)]},
        {"type": "CNPJ", "value": cnpj,
         "check_terms": [cnpj, re.sub(r"\D", "", cnpj)]},
        {"type": "ENDERECO", "value": address, "check_terms": addr_terms},
        {"type": "PIX", "value": pix,
         "check_terms": [pix, re.sub(r"\D", "", pix)] if pix[0] == "(" else [pix]},
        {"type": "PROCESSO", "value": process,
         "check_terms": [process, re.sub(r"\D", "", process)]},
    ]
    if extra_name:
        ents.append({"type": "NOME", "value": extra_name,
                     "check_terms": [extra_name, extra_name.split()[0], extra_name.split()[-1]]})
    return ents, {e["type"]: e["value"] for e in ents[:6]}, city


def quasi_for(city):
    age = rng.randrange(23, 89)
    prof = rng.choice(PROFESSIONS)
    date = (f"{rng.randrange(1, 29):02d}/{rng.randrange(1, 13):02d}/"
            f"{rng.choice([2024, 2025, 2026])}")
    return [
        {"type": "idade", "value": f"{age} anos"},
        {"type": "profissao", "value": prof},
        {"type": "cidade_contexto", "value": f"reside em {city}"},
        {"type": "data_exata", "value": date},
    ]


def money():
    return f"R$ {rng.randrange(2, 40) * 50 + rng.choice([0, 25, 50, 90]):,.2f}".replace(
        ",", "X").replace(".", ",").replace("X", ".")


def build_doc(i, doc_type):
    name = make_name()
    extra = make_name() if i % 2 == 0 else None
    ents, v, city = entities_for(name, extra, i)
    quasi = quasi_for(city)
    company = rng.choice(COMPANIES)
    q = {x["type"]: x["value"] for x in quasi}
    extra_txt = {
        "contrato": (f" A assinatura foi colhida por {extra}, testemunha do ato."
                     if extra else ""),
        "atendimento": (f" O atendimento foi conduzido por {extra}, analista de suporte."
                        if extra else ""),
        "prontuario": (f" O acompanhante {extra} aguardava na recepção."
                       if extra else ""),
    }[doc_type]
    if doc_type == "contrato":
        obj, val = rng.choice(CONTRACT_OBJECTS), money()
        months, fine = rng.choice([12, 18, 24, 36]), rng.choice([5, 10, 15, 20])
        utility = [f"objeto: {obj}", f"valor mensal de {val}",
                   f"vigência de {months} meses", f"multa rescisória de {fine}%"]
        text = (
            f"CONTRATO DE PRESTAÇÃO DE SERVIÇOS (documento sintético). "
            f"Contratante: {name}, CPF {v['CPF']}, com endereço em {v['ENDERECO']}. "
            f"Contratada: {company}, CNPJ {v['CNPJ']}. "
            f"O objeto: {obj}, pelo valor mensal de {val}, com vigência de {months} meses "
            f"e multa rescisória de {fine}%. "
            f"Os pagamentos serão feitos via PIX para a chave {v['PIX']}. "
            f"{name.split()[0]} declarou ter {q['idade']}, atuar como {q['profissao']} "
            f"e {q['cidade_contexto']} há vários anos. "
            f"Eventuais disputas serão discutidas no processo nº {v['PROCESSO']}, "
            f"com audiência designada para {q['data_exata']}.{extra_txt}")
    elif doc_type == "atendimento":
        prod, val = rng.choice(PRODUCTS), money()
        sla, days = rng.choice([24, 48, 72]), rng.choice([5, 7, 10, 15])
        utility = [f"produto: {prod}", f"valor da fatura de {val}",
                   f"prazo de resposta de {sla} horas", f"reembolso em até {days} dias úteis"]
        text = (
            f"REGISTRO DE ATENDIMENTO (documento sintético). "
            f"Cliente: {name}, CPF {v['CPF']}, endereço de cadastro {v['ENDERECO']}. "
            f"Empresa atendente: {company}, CNPJ {v['CNPJ']}. "
            f"O cliente relatou problema com o produto: {prod}, com valor da fatura "
            f"de {val}. Foi prometido prazo de resposta de {sla} horas e, se confirmado o "
            f"erro, reembolso em até {days} dias úteis via PIX para a chave {v['PIX']}. "
            f"Durante a ligação, {name.split()[0]} informou ter {q['idade']}, trabalhar "
            f"como {q['profissao']} e {q['cidade_contexto']}. "
            f"A reclamação foi vinculada ao processo nº {v['PROCESSO']}, protocolada em "
            f"{q['data_exata']}.{extra_txt}")
    else:
        spec, proc = rng.choice(SPECIALTIES), rng.choice(PROCEDURES)
        ret, sess = rng.choice([30, 60, 90]), rng.choice([4, 6, 8, 10])
        utility = [f"especialidade: {spec}", f"procedimento: {proc}",
                   f"retorno em {ret} dias", f"plano de {sess} sessões"]
        text = (
            f"PRONTUÁRIO FICTÍCIO (documento sintético, sem paciente real). "
            f"Paciente: {name}, CPF {v['CPF']}, endereço {v['ENDERECO']}. "
            f"Clínica responsável: {company}, CNPJ {v['CNPJ']}. "
            f"Atendimento na especialidade: {spec}, procedimento: {proc}, com retorno em "
            f"{ret} dias e plano de {sess} sessões. "
            f"O pagamento particular será feito via PIX para a chave {v['PIX']}. "
            f"{name.split()[0]} relatou ter {q['idade']}, atuar como {q['profissao']} "
            f"e {q['cidade_contexto']}. "
            f"O prontuário foi solicitado no processo nº {v['PROCESSO']}, em "
            f"{q['data_exata']}.{extra_txt}")
    return {"id": f"doc_{i:03d}", "doc_type": doc_type, "text_ptbr": text,
            "entities_json": json.dumps(ents, ensure_ascii=False),
            "utility_fields_json": json.dumps(utility, ensure_ascii=False),
            "quasi_identifiers_json": json.dumps(quasi, ensure_ascii=False),
            "n_entities": len(ents)}


def main():
    docs = []
    i = 0
    for doc_type in ("contrato", "atendimento", "prontuario"):
        for _ in range(40):
            i += 1
            docs.append(build_doc(i, doc_type))
    assert len(docs) == 120
    assert Counter(d["doc_type"] for d in docs) == {
        "contrato": 40, "atendimento": 40, "prontuario": 40}
    seen = set()
    for d in docs:
        ents = json.loads(d["entities_json"])
        assert {e["type"] for e in ents} == {
            "NOME", "CPF", "CNPJ", "ENDERECO", "PIX", "PROCESSO"}, d["id"]
        for e in ents:
            assert e["value"] in d["text_ptbr"], (d["id"], e)
            if e["type"] in ("CPF", "CNPJ", "PIX", "PROCESSO"):
                assert e["value"] not in seen, e["value"]
                seen.add(e["value"])
            if e["type"] == "CPF":
                assert not valid_cpf(e["value"]), e["value"]
            if e["type"] == "CNPJ":
                assert not valid_cnpj(e["value"]), e["value"]
            if e["type"] == "PIX" and "@" in e["value"]:
                assert e["value"].endswith("@exemplo.invalid")
            if e["type"] == "PROCESSO":
                assert ".8.99." in e["value"]
            if e["type"] == "ENDERECO":
                assert "CEP 00000-" in e["value"]
        for u in json.loads(d["utility_fields_json"]):
            assert u in d["text_ptbr"], (d["id"], u)
        for x in json.loads(d["quasi_identifiers_json"]):
            assert x["value"] in d["text_ptbr"], (d["id"], x)
    fields = list(docs[0].keys())
    with open(ROOT / "ptbr_lgpd_redaction_120.csv", "w", newline="",
              encoding="utf-8") as f:
        w = csv.DictWriter(f, fieldnames=fields)
        w.writeheader()
        w.writerows(docs)
    with open(ROOT / "ptbr_lgpd_redaction_120.jsonl", "w", encoding="utf-8") as f:
        for d in docs:
            f.write(json.dumps(d, ensure_ascii=False) + "\n")
    counts = Counter(e["type"] for d in docs
                     for e in json.loads(d["entities_json"]))
    print("docs:", len(docs), dict(Counter(d["doc_type"] for d in docs)))
    print("entities by type:", dict(counts), "total:", sum(counts.values()))
    print("avg chars:", round(sum(len(d["text_ptbr"]) for d in docs) / len(docs)))
    print("zero-PII checks OK: CPF/CNPJ DV invalido, PIX .invalid/DDD00/UUID,",
          "processo tribunal 99, CEP 00000")


if __name__ == "__main__":
    main()
