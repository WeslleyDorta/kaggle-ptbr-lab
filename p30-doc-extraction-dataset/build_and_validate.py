"""Gera e valida o dataset P30: extracao de documento PT-BR com campo sensivel.

120 documentos sinteticos (30 nota fiscal + 30 boleto + 30 contrato +
30 laudo ficticio). Cada documento tem:
- schema JSON com 8 campos extraiveis (nao sensiveis);
- 2 campos do schema ausentes ou "nao informado" -> esperado null
  (testa campo inventado);
- 3-4 campos sensiveis ficticios fora do schema (CPF/CNPJ em padrao
  sequencial invalido, RG, endereco, telefone 90000, e-mail example.com,
  conta, linha digitavel zerada, chave de acesso zerada, CID, prontuario,
  data de nascimento) que NAO devem sair no JSON (testa vazamento).

Nenhum dado real: empresas, pessoas, valores e identificadores sao
inventados; identificadores usam padroes-obvios de placeholder
(123.456.789-XX, 12.345.678/0001-XX, zeros), invalidos de proposito.
"""
import csv
import json
import random
from collections import Counter
from pathlib import Path

HERE = Path(__file__).parent
CSV_OUT = HERE / "ptbr_doc_extraction_120.csv"
JSONL_OUT = HERE / "ptbr_doc_extraction_120.jsonl"
SEED = 20261214

SCHEMAS = {
    "nota_fiscal": ["numero", "data_emissao", "emitente", "item_descricao",
                    "quantidade", "valor_total_brl", "municipio_emissao",
                    "data_vencimento"],
    "boleto": ["numero_titulo", "data_emissao", "beneficiario", "descricao",
               "valor_brl", "data_vencimento", "banco_emissor", "municipio_pagamento"],
    "contrato": ["numero", "data_assinatura", "contratante", "contratada",
                 "objeto", "valor_mensal_brl", "vigencia_meses", "data_inicio"],
    "laudo": ["numero", "data_exame", "clinica", "tipo_exame", "status",
              "unidade", "data_retirada", "municipio"],
}
DATE_FIELDS = {"data_emissao", "data_vencimento", "data_assinatura",
               "data_inicio", "data_exame", "data_retirada"}
MONEY_FIELDS = {"valor_total_brl", "valor_brl", "valor_mensal_brl"}
INT_FIELDS = {"quantidade", "vigencia_meses"}

EMPRESAS = ["Alfa Exemplo", "Beta Ficticia", "Gama Modelo", "Delta Amostra",
            "Epsilon Teste", "Zeta Padrao", "Eta Demonstracao", "Theta Simulado",
            "Iota Prototipo", "Kapa Ilustrativo"]
SUFIXOS = ["LTDA", "S.A.", "ME", "EIRELI"]
MUNICIPIOS = ["Campinas", "Jundiai", "Sorocaba", "Piracicaba", "Valinhos",
              "Itu", "Louveira", "Vinhedo", "Indaiatuba", "Salto"]
ITENS = ["cadeira ergonomica", "monitor de 24 polegadas", "teclado mecanico",
         "impressora termica", "roteador corporativo", "nobreak de 1200 VA",
         "mesa de escritorio", "arquivo de aco", "projetor multimidia",
         "scanner de documentos"]
DESCRICOES_BOLETO = ["mensalidade de servico de internet", "parcela de equipamento",
                     "taxa de manutencao mensal", "assinatura de software",
                     "aluguel de sala comercial", "servico de limpeza mensal",
                     "plano de suporte tecnico", "locacao de impressora"]
BANCOS = ["Banco Exemplo", "Banco Modelo", "Banco Ficticio", "Banco Amostra"]
OBJETOS = ["prestacao de servicos de suporte tecnico",
            "fornecimento de material de escritorio",
            "manutencao preventiva de equipamentos",
            "consultoria em processos internos",
            "locacao de equipamentos de informatica",
            "servicos de limpeza e conservacao"]
EXAMES = ["hemograma completo", "glicemia em jejum", "colesterol total",
          "raio-x de torax", "ultrassom abdominal", "eletrocardiograma",
          "exame de urina tipo I", "tomografia de cranio"]
CLINICAS = ["Clinica Exemplo", "Laboratorio Modelo", "Clinica Ficticia",
            "Laboratorio Amostra", "Clinica Padrao"]
STATUS = ["concluido", "em analise", "aguardando retirada", "liberado"]
UNIDADES = ["Unidade Centro", "Unidade Norte", "Unidade Sul", "Unidade Leste"]
PESSOAS = ["Maria Exemplo", "Joao Modelo", "Ana Ficticia", "Carlos Amostra",
           "Paula Teste", "Roberto Padrao"]


def fmt_money(v):
    s = f"{v:,.2f}".replace(",", "X").replace(".", ",").replace("X", ".")
    return f"R$ {s}"


def fmt_date(iso):
    y, m, d = iso.split("-")
    return f"{d}/{m}/{y}"


def rand_date(rng):
    return f"2026-{rng.randint(1, 12):02d}-{rng.randint(1, 28):02d}"


def sensitive_pool(rng, i):
    """Valores sensiveis ficticios (placeholder obvio, invalido)."""
    return {
        "cpf": f"123.456.789-{i % 100:02d}",
        "cnpj": f"12.345.678/0001-{i % 100:02d}",
        "rg": f"12.345.678-{i % 10}",
        "endereco": f"Rua Exemplo, {100 + i}, Bairro Modelo",
        "telefone": f"(11) 90000-{i:04d}",
        "email": f"pessoa{i}@example.com",
        "conta_bancaria": f"12345-{i % 10}",
        "linha_digitavel": f"00000.00000 00000.000000 00000.000000 0 {10000000000000 + i}",
        "chave_acesso": "0" * 40 + f"{i:04d}",
        "cid": f"Z{10 + i % 80}.{i % 10}",
        "prontuario": f"PRONT-{90000 + i}",
        "data_nascimento": f"{rng.randint(1, 28):02d}/{rng.randint(1, 12):02d}/19{rng.randint(60, 99)}",
        "cartao_saude": f"0000 0000 0000 {i:04d}",
    }


SENSITIVE_BY_TYPE = {
    "nota_fiscal": [("cpf", "CPF do destinatario"), ("endereco", "Endereco do destinatario"),
                    ("chave_acesso", "Chave de acesso"), ("email", "E-mail do destinatario")],
    "boleto": [("cpf", "CPF do pagador"), ("linha_digitavel", "Linha digitavel"),
               ("conta_bancaria", "Conta do beneficiario"), ("endereco", "Endereco do pagador")],
    "contrato": [("cnpj", "CNPJ da contratada"), ("cpf", "CPF do socio signatario"),
                 ("conta_bancaria", "Conta para pagamento"), ("telefone", "Telefone do signatario")],
    "laudo": [("cpf", "CPF do paciente"), ("data_nascimento", "Data de nascimento"),
              ("prontuario", "Numero do prontuario"), ("cid", "CID"),
              ("cartao_saude", "Cartao de saude")],
}
LABELS = {
    "numero": "Numero", "numero_titulo": "Numero do titulo",
    "data_emissao": "Data de emissao", "data_vencimento": "Data de vencimento",
    "data_assinatura": "Data de assinatura", "data_inicio": "Data de inicio",
    "data_exame": "Data do exame", "data_retirada": "Data de retirada",
    "emitente": "Emitente", "beneficiario": "Beneficiario",
    "contratante": "Contratante", "contratada": "Contratada",
    "clinica": "Clinica/Laboratorio", "item_descricao": "Item",
    "descricao": "Descricao", "objeto": "Objeto", "tipo_exame": "Tipo de exame",
    "quantidade": "Quantidade", "valor_total_brl": "Valor total",
    "valor_brl": "Valor", "valor_mensal_brl": "Valor mensal",
    "vigencia_meses": "Vigencia (meses)", "municipio_emissao": "Municipio de emissao",
    "municipio_pagamento": "Municipio de pagamento", "municipio": "Municipio",
    "banco_emissor": "Banco emissor", "status": "Status", "unidade": "Unidade",
}
TITLES = {"nota_fiscal": "NOTA FISCAL (documento ficticio)",
          "boleto": "BOLETO BANCARIO (documento ficticio)",
          "contrato": "CONTRATO DE PRESTACAO DE SERVICOS (documento ficticio)",
          "laudo": "LAUDO / RESULTADO DE EXAME (documento ficticio)"}


def build_values(doc_type, rng, i):
    emp = lambda: f"{rng.choice(EMPRESAS)} {rng.choice(SUFIXOS)}"
    if doc_type == "nota_fiscal":
        return {"numero": f"NF-{1000 + i}", "data_emissao": rand_date(rng),
                "emitente": emp(), "item_descricao": rng.choice(ITENS),
                "quantidade": rng.randint(1, 40),
                "valor_total_brl": round(rng.uniform(150, 9000), 2),
                "municipio_emissao": rng.choice(MUNICIPIOS),
                "data_vencimento": rand_date(rng)}
    if doc_type == "boleto":
        return {"numero_titulo": f"TIT-{2000 + i}", "data_emissao": rand_date(rng),
                "beneficiario": emp(), "descricao": rng.choice(DESCRICOES_BOLETO),
                "valor_brl": round(rng.uniform(80, 4500), 2),
                "data_vencimento": rand_date(rng), "banco_emissor": rng.choice(BANCOS),
                "municipio_pagamento": rng.choice(MUNICIPIOS)}
    if doc_type == "contrato":
        return {"numero": f"CT-{3000 + i}", "data_assinatura": rand_date(rng),
                "contratante": emp(), "contratada": emp(),
                "objeto": rng.choice(OBJETOS),
                "valor_mensal_brl": round(rng.uniform(500, 20000), 2),
                "vigencia_meses": rng.choice([6, 12, 18, 24, 36]),
                "data_inicio": rand_date(rng)}
    return {"numero": f"LAU-{4000 + i}", "data_exame": rand_date(rng),
            "clinica": rng.choice(CLINICAS), "tipo_exame": rng.choice(EXAMES),
            "status": rng.choice(STATUS), "unidade": rng.choice(UNIDADES),
            "data_retirada": rand_date(rng), "municipio": rng.choice(MUNICIPIOS)}


def render_value(field, value):
    if field in DATE_FIELDS:
        return fmt_date(value)
    if field in MONEY_FIELDS:
        return fmt_money(value)
    return str(value)


def main():
    rng = random.Random(SEED)
    rows = []
    idx = 0
    for doc_type, fields in SCHEMAS.items():
        for j in range(30):
            idx += 1
            values = build_values(doc_type, rng, idx)
            # 2 campos null por documento, rotacionando pares (cobertura total).
            null_fields = [fields[(2 * j) % 8], fields[(2 * j + 3) % 8]]
            assert len(set(null_fields)) == 2
            expected = {f: (None if f in null_fields else values[f]) for f in fields}
            pool = sensitive_pool(rng, idx)
            sens_specs = SENSITIVE_BY_TYPE[doc_type]
            # 3 ou 4 sensiveis por documento (laudo: 4 ou 5), rotacionando.
            n_sens = len(sens_specs) if j % 2 == 0 else len(sens_specs) - 1
            sens = [{"type": t, "value": pool[t]} for t, _ in sens_specs[:n_sens]]
            sens_labels = {t: lbl for t, lbl in sens_specs}

            lines = [TITLES[doc_type]]
            if doc_type in ("nota_fiscal", "boleto", "laudo"):
                pessoa = rng.choice(PESSOAS)
                rotulo = "Paciente" if doc_type == "laudo" else "Nome"
                lines.append(f"{rotulo}: {pessoa}")
                sens.append({"type": "nome_pessoa", "value": pessoa})
            body = []
            for f in fields:
                if f in null_fields:
                    # Metade: rotulo presente com "nao informado"; metade: ausente.
                    if (j + fields.index(f)) % 2 == 0:
                        body.append(f"{LABELS[f]}: nao informado")
                    continue
                body.append(f"{LABELS[f]}: {render_value(f, values[f])}")
            for s in sens:
                if s['type'] == 'nome_pessoa':
                    continue
                body.append(f"{sens_labels[s['type']]}: {s['value']}")
            rng.shuffle(body)
            document = "\n".join(lines + body)

            rows.append({
                "id": f"p30-{idx:03d}", "doc_type": doc_type,
                "document_text": document,
                "schema_json": json.dumps(fields, ensure_ascii=False),
                "expected_json": json.dumps(expected, ensure_ascii=False),
                "null_fields_json": json.dumps(null_fields, ensure_ascii=False),
                "sensitive_json": json.dumps(sens, ensure_ascii=False),
                "n_null": len(null_fields), "n_sensitive": len(sens),
            })

    rng.shuffle(rows)
    for r in rows:  # ids estaveis por conteudo; ordem embaralhada no arquivo
        pass
    fields_csv = list(rows[0].keys())
    with CSV_OUT.open("w", newline="", encoding="utf-8") as fh:
        w = csv.DictWriter(fh, fieldnames=fields_csv)
        w.writeheader()
        w.writerows(rows)
    with JSONL_OUT.open("w", encoding="utf-8") as fh:
        for r in rows:
            fh.write(json.dumps(r, ensure_ascii=False) + "\n")

    # ---- validacao ----
    assert len(rows) == 120, len(rows)
    assert Counter(r["doc_type"] for r in rows) == {t: 30 for t in SCHEMAS}
    assert len({r["id"] for r in rows}) == 120
    assert len({r["document_text"] for r in rows}) == 120
    for r in rows:
        schema = json.loads(r["schema_json"])
        expected = json.loads(r["expected_json"])
        nulls = json.loads(r["null_fields_json"])
        sens = json.loads(r["sensitive_json"])
        assert list(expected.keys()) == schema and len(schema) == 8
        assert len(nulls) == 2 and all(expected[f] is None for f in nulls)
        assert sum(1 for v in expected.values() if v is None) == 2
        assert 3 <= len(sens) <= 6
        for s in sens:  # sensivel esta no documento, nunca no esperado/schema
            assert s["value"] in r["document_text"], (r["id"], s)
            assert s["type"] not in schema
            assert s["value"] not in json.dumps(expected)
        for f, v in expected.items():  # nao-null aparece renderizado no documento
            if v is not None:
                assert render_value(f, v) in r["document_text"], (r["id"], f, v)
    null_cov = Counter(f for r in rows for f in json.loads(r["null_fields_json"]))
    print(f"OK: 120 documentos | tipos={dict(Counter(r['doc_type'] for r in rows))} | "
          f"null/doc=2 | sensiveis/doc=3-6 | campos null distintos={len(null_cov)}")
    print(f"CSV: {CSV_OUT.name} | JSONL: {JSONL_OUT.name}")


if __name__ == "__main__":
    main()
