#!/usr/bin/env python3
"""P8: gerador determinístico de exemplos sintéticos PT-BR para QLoRA.
Ensina resolver expressões temporais contra uma data de referência -> JSON ISO.
Schema igual P5/P6: {"event":..., "date":..., "ambiguous": bool}
Convenções: dia da semana = próxima ocorrência (estritamente depois da ref);
dia N = próxima ocorrência; mês sem ano = próximo mês com esse nome (AAAA-MM);
fim do mês = último dia do mês da ref; começo do mês que vem = dia 1 do próximo;
fim da semana = sexta-feira da semana da ref (ou da seguinte, se já passou);
relativos ancorados na ref; vague_soon não resolve (ambiguous=true).
"""
import calendar, csv, hashlib, json, random
from datetime import date, timedelta
from pathlib import Path

SEED = 20261211
OUT = Path(__file__).parent
WD = ["segunda-feira","terça-feira","quarta-feira","quinta-feira","sexta-feira","sábado","domingo"]
WD_SHORT = ["segunda","terça","quarta","quinta","sexta","sábado","domingo"]
MONTHS = ["janeiro","fevereiro","março","abril","maio","junho","julho","agosto","setembro","outubro","novembro","dezembro"]
NUM = {1:"um",2:"dois",3:"três",4:"quatro",5:"cinco",6:"seis",7:"sete",8:"oito",9:"nove",10:"dez",14:"catorze",15:"quinze",20:"vinte",30:"trinta"}
EVENTS = {
 "agenda":["a reunião com o cliente","a apresentação do projeto","a consulta de retorno","o treinamento da equipe","a entrevista com o candidato","a reunião de planejamento","o encontro com o fornecedor","a revisão do cronograma"],
 "financas_ficticias":["o pagamento do boleto","o vencimento da fatura","a transferência programada","o fechamento do caixa","a renovação do contrato","o depósito do aluguel","a cobrança do serviço","o reajuste da mensalidade"],
 "compras":["a entrega do pedido","a retirada na loja","a troca do produto","o início da promoção","a chegada da encomenda","a visita à loja","a compra dos materiais","a entrega dos equipamentos"],
 "suporte_tecnico":["a manutenção programada","a atualização do sistema","a troca do servidor","a visita do técnico","a janela de backup","a migração dos dados","a revisão dos acessos","o teste de contingência"],
 "logistica":["a coleta da mercadoria","o embarque da carga","a chegada do caminhão","a conferência do estoque","a rota de entrega","o inventário do depósito","a expedição dos pedidos","a descarga dos materiais"],
}
TEMPLATES = ["Marca {ev} para {expr}.","{Ev} ficou para {expr}.","Preciso agendar {ev} para {expr}.","Lembra de {ev} {expr}.","{Ev} está previsto para {expr}.","Vamos deixar {ev} para {expr}.","Confirma {ev} {expr}, por favor.","{Ev} deve acontecer {expr}."]
DOMAINS = list(EVENTS)

def ref_sentence(d): return f"Hoje é {WD[d.weekday()]}, {d.day} de {MONTHS[d.month-1]} de {d.year}."
def cap(s): return s[0].upper()+s[1:]

def make(rng, subtype, domain):
    ref = date(2025,1,1) + timedelta(days=rng.randrange(0, 900))
    ev = rng.choice(EVENTS[domain]); tpl = rng.choice(TEMPLATES)
    amb = False
    if subtype == "bare_weekday":
        w = rng.randrange(7); delta = (w - ref.weekday()) % 7 or 7
        resolved = ref + timedelta(days=delta)
        expr = rng.choice([WD_SHORT[w], WD[w], f"na {WD_SHORT[w]}", f"{WD_SHORT[w]} às {rng.choice(['09h','10h30','14h','16h'])}"])
        if expr.startswith("na "): tpl = rng.choice(["{Ev} ficou para {expr}.","Marca {ev} {expr}."])
        date_out = resolved.isoformat()
    elif subtype == "vague_soon":
        expr = rng.choice(["em breve","logo","daqui a pouco","em instantes","já já","logo mais"])
        tpl = rng.choice(["{Ev} deve acontecer {expr}.","Confirma {ev} {expr}, por favor.","Lembra de {ev} {expr}."])
        date_out, amb = expr, True
    elif subtype == "vague_end":
        kind = rng.choice(["fim_mes","comeco_proximo","fim_semana","comeco_mes"])
        if kind == "fim_mes":
            expr = rng.choice(["no fim do mês","no final do mês","no fim deste mês"])
            resolved = date(ref.year, ref.month, calendar.monthrange(ref.year, ref.month)[1])
        elif kind == "comeco_proximo":
            expr = rng.choice(["no começo do mês que vem","no início do próximo mês","no começo do mês seguinte"])
            y, m = (ref.year+1, 1) if ref.month == 12 else (ref.year, ref.month+1)
            resolved = date(y, m, 1)
        elif kind == "comeco_mes":
            expr = rng.choice(["no começo do mês","no início do mês"])
            y, m = (ref.year+1, 1) if ref.month == 12 else (ref.year, ref.month+1)
            resolved = date(y, m, 1)  # começo deste mês já passou -> próximo
        else:
            expr = rng.choice(["no fim da semana","no final da semana"])
            delta = (4 - ref.weekday()) % 7  # sexta
            resolved = ref + timedelta(days=delta)
        tpl = rng.choice(["{Ev} ficou para {expr}.","Marca {ev} {expr}.","{Ev} está previsto para {expr}."])
        date_out = resolved.isoformat()
    elif subtype == "relative_no_anchor":
        n = rng.choice([1,2,3,4,5,6,7,8,9,10,14,15,20,30])
        form = rng.randrange(4)
        if n == 1: expr = rng.choice(["amanhã","no dia seguinte","um dia depois"])
        elif form == 0: expr = f"daqui a {NUM[n]} dias"
        elif form == 1: expr = f"{NUM[n]} dias depois"
        elif form == 2: expr = f"em {n} dias"
        else: expr = f"daqui a {n} dias"
        if n == 7 and rng.random() < .3: expr = "semana que vem"
        tpl = rng.choice(["{Ev} ficou para {expr}.","Marca {ev} para {expr}.","{Ev} está previsto para {expr}."])
        date_out = (ref + timedelta(days=n)).isoformat()
    elif subtype == "month_no_year":
        m = rng.choice([x for x in range(1,13) if x != ref.month])
        expr = rng.choice([f"em {MONTHS[m-1]}", f"para {MONTHS[m-1]}", f"no mês de {MONTHS[m-1]}"])
        y = ref.year if m > ref.month else ref.year + 1
        tpl = rng.choice(["{Ev} ficou para {expr}.","Marca {ev} {expr}.","{Ev} está previsto {expr}."])
        date_out = f"{y:04d}-{m:02d}"
    elif subtype == "incomplete":
        dnum = rng.randrange(1, 29)
        y, m = ref.year, ref.month
        if dnum <= ref.day:
            y, m = (y+1, 1) if m == 12 else (y, m+1)
        expr = rng.choice([f"dia {dnum}", f"no dia {dnum}", f"dia {dnum:02d} às {rng.choice(['08h','13h30','15h','18h'])}"])
        tpl = rng.choice(["{Ev} ficou para {expr}.","Marca {ev} para {expr}.","{Ev} está previsto para {expr}."])
        date_out = date(y, m, dnum).isoformat()
    elif subtype == "unambiguous":
        resolved = ref + timedelta(days=rng.randrange(1, 120))
        form = rng.randrange(3)
        if form == 0: expr = f"em {resolved.day} de {MONTHS[resolved.month-1]} de {resolved.year}"
        elif form == 1: expr = f"no dia {resolved.day:02d}/{resolved.month:02d}/{resolved.year}"
        else: expr = f"para {resolved.day} de {MONTHS[resolved.month-1]} de {resolved.year}"
        tpl = rng.choice(["{Ev} ficou para {expr}.","Marca {ev} {expr}.","{Ev} está previsto para {expr}."])
        date_out = resolved.isoformat()
    else: raise ValueError(subtype)
    text = ref_sentence(ref) + " " + tpl.format(ev=ev, Ev=cap(ev), expr=expr)
    expected = {"event": ev[2:] if ev.startswith(("a ","o ")) else ev, "date": date_out, "ambiguous": amb}
    return {"domain": domain, "phenomenon": subtype, "reference_date": ref.isoformat(),
            "text_ptbr": text, "expected_json": json.dumps(expected, ensure_ascii=False)}

SUBTYPES = ["bare_weekday","vague_soon","vague_end","relative_no_anchor","month_no_year","incomplete","unambiguous"]
# pesos: vague_soon menor (não resolve), controles presentes
WEIGHTS = [18,8,15,18,13,15,13]

def generate(n, rng, seen):
    rows = []
    while len(rows) < n:
        st = rng.choices(SUBTYPES, weights=WEIGHTS)[0]
        row = make(rng, st, rng.choice(DOMAINS))
        key = hashlib.sha256(row["text_ptbr"].encode()).hexdigest()
        if key in seen: continue
        seen.add(key); rows.append(row)
    return rows

def main():
    rng = random.Random(SEED); seen = set()
    train = generate(3000, rng, seen)
    test = generate(200, rng, seen)  # disjoint por construção (seen compartilhado)
    for name, rows, prefix in [("train", train, "p8train"), ("heldout", test, "p8test")]:
        for i, r in enumerate(rows, 1): r2 = {"id": f"{prefix}_{i:04d}", **r}; rows[i-1] = r2
        with open(OUT/f"ptbr_temporal_qlora_{name}.jsonl","w",encoding="utf-8") as f:
            for r in rows: f.write(json.dumps(r, ensure_ascii=False)+"\n")
        with open(OUT/f"ptbr_temporal_qlora_{name}.csv","w",newline="",encoding="utf-8") as f:
            w = csv.DictWriter(f, fieldnames=list(rows[0])); w.writeheader(); w.writerows(rows)
    from collections import Counter
    print("train", len(train), Counter(r["phenomenon"] for r in train))
    print("heldout", len(test), Counter(r["phenomenon"] for r in test))

if __name__ == "__main__": main()
