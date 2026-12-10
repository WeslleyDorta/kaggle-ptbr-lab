import csv
import json
import re
from pathlib import Path

OUT_DIR = Path(__file__).parent
CSV_PATH = OUT_DIR / "ptbr_temporal_expressions_100.csv"
JSONL_PATH = OUT_DIR / "ptbr_temporal_expressions_100.jsonl"

PII_PATTERNS = [
    re.compile(r"\b\d{3}\.\d{3}\.\d{3}-\d{2}\b"),  # CPF
    re.compile(r"\b\d{2}\.\d{3}\.\d{3}/\d{4}-\d{2}\b"),  # CNPJ
    re.compile(r"[a-zA-Z0-9_.+-]+@[a-zA-Z0-9-]+\.[a-zA-Z0-9-.]+"),  # email
    re.compile(r"\b(?:\+55\s?)?\(?\d{2}\)?\s?9?\d{4}-\d{4}\b"),  # phone
]

DOMAINS = ["agenda", "financas_ficticias", "compras", "suporte_tecnico", "logistica"]
DIFFICULTIES = ["easy", "medium", "hard"]
# Subtipos temporais (coluna `phenomenon`, mesmo esquema do P3).
SUBTYPES = [
    "relative_date",   # datas relativas: ontem, anteontem, há três dias, na próxima semana
    "absolute_date",   # datas absolutas: 12 de março, dia 10, 28/06, segunda às 09h30
    "duration",        # durações: 3 dias, 12 meses, 40 minutos, 2 horas
    "recurrence",      # recorrência: todo dia 5, toda segunda, mensal
    "ambiguous",       # ambíguas: "sexta" sem data, "em breve", "no fim do mês"
    "temporal_coref",  # temporal + correferência: "três dias depois", "no mesmo dia"
]


def make_cases() -> list[dict]:
    cases = []

    # 1. agenda (20)
    agenda_specs = [
        ("easy", "relative_date", "Reunião com a equipe amanhã às 10h.", {"event": "reunião com a equipe", "day": "amanhã", "time": "10:00"}, "Data relativa simples."),
        ("easy", "absolute_date", "Agende dentista para 12 de março às 09h30.", {"event": "dentista", "date": "12 de março", "time": "09:30"}, "Data absoluta direta."),
        ("medium", "relative_date", "A vistoria estava marcada para anteontem, mas foi adiada para depois de amanhã.", {"event": "vistoria", "original_date_rel": "anteontem", "new_date_rel": "depois de amanhã"}, "Dois marcos relativos em contraste."),
        ("medium", "duration", "O workshop dura três dias, de segunda a quarta.", {"event": "workshop", "duration_days": 3, "start_day": "segunda", "end_day": "quarta"}, "Duração com início e fim."),
        ("hard", "ambiguous", "Marca a apresentação para sexta.", {"event": "apresentação", "day": "sexta", "ambiguous": True}, "'Sexta' sem mês ou ano: impossível saber qual sexta."),
        ("medium", "recurrence", "Reunião de alinhamento toda segunda-feira às 09h.", {"event": "reunião de alinhamento", "recurrence": "toda segunda-feira", "time": "09:00"}, "Recorrência semanal com horário."),
        ("hard", "temporal_coref", "A entrega era para ontem, mas o cliente pediu para passar para o mesmo dia da próxima semana.", {"event": "entrega", "original_date_rel": "ontem", "new_date_rel": "mesmo dia da próxima semana"}, "'O mesmo dia' retoma o dia da entrega original."),
        ("easy", "duration", "O curso vai de 5 a 9 de maio.", {"event": "curso", "start_date": "5 de maio", "end_date": "9 de maio"}, "Intervalo absoluto com duração implícita."),
        ("medium", "absolute_date", "A assembleia é no dia 20, às 19h, no salão principal.", {"event": "assembleia", "day": 20, "time": "19:00", "location": "salão principal"}, "Dia do mês + hora + local."),
        ("hard", "relative_date", "O simulado marcado para a sexta retrasada só aconteceu ontem; o próximo ficou para o último dia do mês.", {"past_planned": "sexta retrasada", "actual_date_rel": "ontem", "next_date_rel": "último dia do mês"}, "Três marcos relativos encadeados."),
        ("medium", "ambiguous", "Vamos nos encontrar no fim do mês, pode ser?", {"event": "encontro", "when": "fim do mês", "ambiguous": True}, "'Fim do mês' não fixa um dia."),
        ("easy", "recurrence", "Aula de inglês toda terça e quinta às 18h.", {"event": "aula de inglês", "recurrence": "toda terça e quinta", "time": "18:00"}, "Recorrência em dois dias da semana."),
        ("hard", "temporal_coref", "Marquei a consulta para segunda, mas ela foi remarcada para três dias depois.", {"event": "consulta", "original_day": "segunda", "new_date_rel": "três dias depois"}, "'Ela' retoma a consulta; 'três dias depois' ancora na segunda."),
        ("medium", "duration", "O plantão dura 12 horas, das 19h às 07h.", {"event": "plantão", "duration_hours": 12, "start_time": "19:00", "end_time": "07:00"}, "Duração em horas cruzando a meia-noite."),
        ("easy", "relative_date", "O aniversário da firma é na próxima sexta.", {"event": "aniversário da firma", "day": "próxima sexta"}, "Relativa com 'próxima'."),
        ("hard", "ambiguous", "Me liga quando chegar, pode ser no começo da semana que vem?", {"action": "ligar", "when": "começo da semana que vem", "ambiguous": True}, "'Começo da semana' é vago e depende de quem fala."),
        ("medium", "temporal_coref", "O prazo era hoje, mas a diretora estendeu para a mesma data do mês que vem.", {"event": "prazo", "original_date_rel": "hoje", "new_date_rel": "mesma data do mês que vem"}, "'A mesma data' retoma a data do prazo original."),
        ("easy", "absolute_date", "Prova final em 28/06 às 08h.", {"event": "prova final", "date": "28/06", "time": "08:00"}, "Data em formato curto."),
        ("medium", "recurrence", "O relatório é enviado todo dia 10.", {"event": "envio de relatório", "recurrence_day": 10}, "Recorrência mensal pelo dia."),
        ("hard", "duration", "As férias vão de 15 de dezembro a 5 de janeiro.", {"event": "férias", "start_date": "15 de dezembro", "end_date": "5 de janeiro"}, "Intervalo cruzando a virada do ano."),
    ]

    # 2. financas_ficticias (20)
    fin_specs = [
        ("easy", "relative_date", "A fatura vence amanhã.", {"bill": "fatura", "due_date_rel": "amanhã"}, "Vencimento relativo simples."),
        ("easy", "absolute_date", "Paguei o IPVA no dia 20 de janeiro.", {"bill": "IPVA", "payment_date": "20 de janeiro", "status": "pago"}, "Data absoluta de pagamento."),
        ("medium", "duration", "O desconto de 10% vale por 30 dias a partir de hoje.", {"discount_pct": 10, "duration_days": 30, "start_rel": "hoje"}, "Duração ancorada em 'hoje'."),
        ("medium", "recurrence", "A assinatura é cobrada todo mês no dia 15.", {"bill": "assinatura", "recurrence": "mensal", "recurrence_day": 15}, "Cobrança mensal fixa."),
        ("hard", "ambiguous", "Vou pagar no começo do mês.", {"action": "pagar", "when": "começo do mês", "ambiguous": True}, "'Começo do mês' não fixa o dia."),
        ("medium", "relative_date", "O extrato fechou há três dias e o vencimento cai na próxima segunda.", {"statement_closed_rel": "-3 dias", "due_date_rel": "próxima segunda"}, "Marcos de fatura relativos."),
        ("hard", "temporal_coref", "O reembolso pedido na semana passada só cai cinco dias úteis depois da aprovação, que saiu ontem.", {"request_rel": "semana passada", "approval_rel": "ontem", "payout_rel": "+5 dias úteis a partir de ontem"}, "Cadeia temporal com âncora em 'ontem'."),
        ("easy", "duration", "Parcele em 12 vezes.", {"action": "parcelar", "installments": 12, "duration_months": 12}, "Parcelamento como duração."),
        ("medium", "absolute_date", "O vencimento da conta de luz é 10/04.", {"bill": "conta de luz", "due_date": "10/04"}, "Vencimento em formato curto."),
        ("hard", "ambiguous", "O gerente disse que o crédito entra 'em breve'.", {"event": "entrada de crédito", "when": "em breve", "ambiguous": True}, "'Em breve' não tem prazo definido."),
        ("medium", "recurrence", "O salário cai todo último dia útil do mês.", {"event": "pagamento de salário", "recurrence": "todo último dia útil do mês"}, "Recorrência com regra de dia útil."),
        ("easy", "relative_date", "Antecipei a parcela de dezembro para hoje.", {"advance": "parcela de dezembro", "new_date_rel": "hoje"}, "Antecipação para 'hoje'."),
        ("hard", "temporal_coref", "A dívida era de janeiro, mas ela foi renegociada para o mesmo mês do ano que vem.", {"debt": "dívida de janeiro", "new_date_rel": "mesmo mês do ano que vem"}, "'Ela' retoma a dívida; 'mesmo mês' ancora em janeiro."),
        ("medium", "duration", "O empréstimo tem carência de 90 dias.", {"event": "empréstimo", "grace_period_days": 90}, "Carência como duração."),
        ("easy", "absolute_date", "O pix foi agendado para 25/12 às 08h.", {"payment_method": "PIX", "date": "25/12", "time": "08:00"}, "Agendamento absoluto de PIX."),
        ("hard", "relative_date", "O boleto emitido na segunda passada só pode ser pago até sexta desta semana.", {"issued_rel": "segunda passada", "due_date_rel": "sexta desta semana"}, "Emissão e limite relativos."),
        ("medium", "ambiguous", "O desconto vale até o fim do mês, mais ou menos.", {"discount": "desconto", "valid_until": "fim do mês", "ambiguous": True}, "Validade vaga com atenuador."),
        ("easy", "recurrence", "Desconto em folha todo mês.", {"event": "desconto em folha", "recurrence": "mensal"}, "Recorrência mensal simples."),
        ("medium", "temporal_coref", "A fatura de março venceu ontem e a de abril vence no mesmo dia do mês que vem.", {"invoice_march_due": "ontem", "invoice_april_due": "mesmo dia do mês que vem"}, "'O mesmo dia' retoma o dia do vencimento de março."),
        ("hard", "duration", "O fundo rendeu por 6 meses seguidos antes de cair.", {"event": "rendimento do fundo", "duration_months": 6, "status": "caiu depois"}, "Duração de um período de rendimento."),
    ]

    # 3. compras (20)
    compras_specs = [
        ("easy", "relative_date", "O pedido chega amanhã.", {"event": "entrega do pedido", "arrival_rel": "amanhã"}, "Chegada relativa simples."),
        ("easy", "absolute_date", "A promoção é só no dia 15/11.", {"event": "promoção", "date": "15/11"}, "Data absoluta de promoção."),
        ("medium", "duration", "Garantia estendida válida por 12 meses após a garantia de fábrica.", {"extended_months": 12, "starts_after": "garantia de fábrica"}, "Encadeamento de garantias."),
        ("medium", "recurrence", "O mercado entrega toda sexta-feira.", {"event": "entrega do mercado", "recurrence": "toda sexta-feira"}, "Entrega semanal fixa."),
        ("hard", "ambiguous", "Chega 'logo', segundo o vendedor.", {"event": "entrega", "when": "logo", "ambiguous": True}, "'Logo' não quantifica o prazo."),
        ("medium", "relative_date", "O cupom expirou ontem às 23h59.", {"coupon_status": "expired", "expired_at": "ontem 23:59"}, "Expiração com hora exata."),
        ("hard", "temporal_coref", "Comprei a TV na segunda e ela chegou três dias depois.", {"item": "TV", "purchase_day": "segunda", "arrival_rel": "três dias depois"}, "'Ela' retoma a TV; 'três dias depois' ancora na segunda."),
        ("easy", "duration", "O frete leva até 5 dias úteis.", {"shipping_max_business_days": 5}, "Prazo máximo de frete."),
        ("medium", "absolute_date", "A pré-venda começa em 01/09.", {"event": "pré-venda", "start_date": "01/09"}, "Início absoluto de pré-venda."),
        ("hard", "ambiguous", "O prazo de troca é de 'alguns dias'.", {"event": "troca", "deadline": "alguns dias", "ambiguous": True}, "'Alguns dias' é impreciso."),
        ("medium", "recurrence", "Assinatura da cesta básica todo dia 20.", {"event": "assinatura da cesta básica", "recurrence_day": 20}, "Assinatura mensal pelo dia."),
        ("easy", "relative_date", "A entrega foi adiada para depois de amanhã.", {"event": "entrega", "new_date_rel": "depois de amanhã"}, "Adiamento relativo."),
        ("hard", "temporal_coref", "O tênis estava em promoção na semana passada e voltou ao preço normal no mesmo dia desta semana.", {"item": "tênis", "promo_rel": "semana passada", "price_back_rel": "mesmo dia desta semana"}, "'O mesmo dia' retoma o dia da promoção."),
        ("medium", "duration", "O teste grátis dura 7 dias.", {"event": "teste grátis", "duration_days": 7}, "Duração de trial."),
        ("easy", "absolute_date", "Retirar na loja até 30/06 às 20h.", {"action": "retirar na loja", "deadline": "30/06 20:00"}, "Prazo absoluto de retirada."),
        ("hard", "relative_date", "A oferta que valia até ontem foi prorrogada para a próxima sexta.", {"event": "oferta", "original_end_rel": "ontem", "new_end_rel": "próxima sexta"}, "Prorrogação com dois marcos relativos."),
        ("medium", "ambiguous", "O vendedor disse que entrega no fim da semana.", {"event": "entrega", "when": "fim da semana", "ambiguous": True}, "'Fim da semana' varia por interpretação."),
        ("easy", "recurrence", "Toda segunda tem feira de ofertas.", {"event": "feira de ofertas", "recurrence": "toda segunda"}, "Recorrência semanal simples."),
        ("medium", "temporal_coref", "Paguei o boleto anteontem e o produto saiu para entrega no dia seguinte.", {"payment_rel": "anteontem", "shipping_rel": "dia seguinte"}, "'O dia seguinte' retoma o dia do pagamento."),
        ("hard", "duration", "O produto ficou 45 dias em trânsito antes de chegar.", {"event": "entrega do produto", "transit_days": 45}, "Duração longa de trânsito."),
    ]

    # 4. suporte_tecnico (20)
    sup_specs = [
        ("easy", "relative_date", "O erro começou ontem à noite.", {"event": "erro", "start_rel": "ontem à noite"}, "Início relativo de incidente."),
        ("easy", "absolute_date", "A manutenção é no dia 08/02, das 02h às 04h.", {"event": "manutenção", "date": "08/02", "window": "02:00-04:00"}, "Janela absoluta de manutenção."),
        ("medium", "duration", "O certificado SSL expira em 7 dias.", {"asset": "certificado SSL", "expires_in_days": 7}, "Prazo de expiração."),
        ("medium", "recurrence", "O backup roda todo dia às 03h.", {"event": "backup", "recurrence": "todo dia", "time": "03:00"}, "Backup diário com horário."),
        ("hard", "ambiguous", "O sistema volta 'em instantes'.", {"event": "volta do sistema", "when": "em instantes", "ambiguous": True}, "'Em instantes' não é um prazo."),
        ("medium", "relative_date", "O incidente começou há duas horas, logo após a atualização das 14h.", {"incident_start_rel": "-2 horas", "trigger_event": "atualização 14:00"}, "Causa e tempo relativos."),
        ("hard", "temporal_coref", "O servidor caiu na segunda e voltou no mesmo horário de terça.", {"device": "servidor", "down_day": "segunda", "back_rel": "mesmo horário de terça"}, "'O mesmo horário' retoma o horário da queda."),
        ("easy", "recurrence", "A senha expira a cada 90 dias.", {"event": "expiração de senha", "recurrence_days": 90}, "Recorrência por intervalo."),
        ("medium", "absolute_date", "O ticket foi aberto em 03/03 e fechado em 05/03.", {"ticket_opened": "03/03", "ticket_closed": "05/03"}, "Ciclo de vida com datas absolutas."),
        ("hard", "ambiguous", "O deploy vai 'em breve', sem previsão.", {"event": "deploy", "when": "em breve", "ambiguous": True}, "Previsão vaga de deploy."),
        ("medium", "recurrence", "A limpeza de logs acontece toda primeira segunda do mês.", {"event": "limpeza de logs", "recurrence": "toda primeira segunda do mês"}, "Recorrência com regra ordinal."),
        ("easy", "relative_date", "O alerta disparou há 10 minutos.", {"event": "alerta", "triggered_rel": "há 10 minutos"}, "Disparo relativo em minutos."),
        ("hard", "temporal_coref", "Reinicie o roteador hoje; se ele travar de novo amanhã no mesmo horário, troque o aparelho.", {"device": "roteador", "action": "reiniciar", "when": "hoje", "fallback_condition": "travar de novo amanhã no mesmo horário", "fallback_action": "trocar o aparelho"}, "Condicional temporal com âncora em 'hoje'."),
        ("medium", "duration", "A janela de manutenção dura 2 horas.", {"event": "janela de manutenção", "duration_hours": 2}, "Duração de janela."),
        ("easy", "absolute_date", "A atualização está agendada para 20/12 às 22h.", {"event": "atualização", "date": "20/12", "time": "22:00"}, "Agendamento absoluto."),
        ("hard", "relative_date", "O backup de ontem falhou, então o próximo roda daqui a 6 horas.", {"failed_backup_rel": "ontem", "next_run_rel": "daqui a 6 horas"}, "Falha ontem e próxima execução relativa."),
        ("medium", "ambiguous", "O suporte responde em 'até 24 horas úteis, aproximadamente'.", {"event": "resposta do suporte", "sla": "até 24 horas úteis", "ambiguous": True}, "SLA vago com atenuador."),
        ("easy", "recurrence", "Verificação de disco toda sexta às 23h.", {"event": "verificação de disco", "recurrence": "toda sexta", "time": "23:00"}, "Verificação semanal fixa."),
        ("medium", "temporal_coref", "O chamado foi aberto na terça e escalado no dia seguinte para o nível 2.", {"ticket_opened": "terça", "escalated_rel": "dia seguinte", "escalated_to": "nível 2"}, "'O dia seguinte' retoma a terça."),
        ("hard", "duration", "O servidor ficou fora do ar por 3 horas e 20 minutos.", {"device": "servidor", "downtime": "3 horas e 20 minutos", "downtime_minutes": 200}, "Duração de indisponibilidade."),
    ]

    # 5. logistica (20)
    log_specs = [
        ("easy", "relative_date", "O pacote chega amanhã.", {"item": "pacote", "arrival_rel": "amanhã"}, "Chegada relativa simples."),
        ("easy", "absolute_date", "A coleta é no dia 14/05 às 08h.", {"event": "coleta", "date": "14/05", "time": "08:00"}, "Coleta com data e hora."),
        ("medium", "duration", "O transporte leva de 2 a 4 dias úteis.", {"shipping_min_business_days": 2, "shipping_max_business_days": 4}, "Faixa de duração de transporte."),
        ("medium", "recurrence", "O caminhão sai toda segunda, quarta e sexta.", {"event": "saída do caminhão", "recurrence": "toda segunda, quarta e sexta"}, "Saídas em três dias da semana."),
        ("hard", "ambiguous", "A entrega chega 'por esses dias'.", {"event": "entrega", "when": "por esses dias", "ambiguous": True}, "'Por esses dias' não fixa data."),
        ("medium", "relative_date", "A coleta foi feita anteontem e o embarque ocorre amanhã.", {"pickup_rel": "anteontem", "boarding_rel": "amanhã"}, "Marcos logísticos relativos."),
        ("hard", "temporal_coref", "A carga saiu na segunda e chegou ao destino três dias depois.", {"item": "carga", "departure_day": "segunda", "arrival_rel": "três dias depois"}, "'Três dias depois' ancora na segunda."),
        ("easy", "duration", "O descarregamento leva 40 minutos.", {"event": "descarregamento", "duration_minutes": 40}, "Duração em minutos."),
        ("medium", "absolute_date", "O navio atraca em 22/07.", {"event": "atracação do navio", "date": "22/07"}, "Data absoluta de atracação."),
        ("hard", "ambiguous", "O prazo é 'no final do mês, se tudo der certo'.", {"event": "prazo", "when": "final do mês", "ambiguous": True}, "Prazo vago e condicional."),
        ("medium", "recurrence", "Entregas no centro todo dia útil às 10h.", {"event": "entregas no centro", "recurrence": "todo dia útil", "time": "10:00"}, "Entregas em dias úteis."),
        ("easy", "relative_date", "O caminhão chega em 40 minutos.", {"eta_minutes": 40}, "ETA relativo em minutos."),
        ("hard", "temporal_coref", "O contêiner foi liberado ontem e embarca no mesmo dia da semana que vem.", {"item": "contêiner", "released_rel": "ontem", "boarding_rel": "mesmo dia da semana que vem"}, "'O mesmo dia' retoma o dia da liberação."),
        ("medium", "duration", "A armazenagem é cobrada por dia, e a carga ficou 12 dias no galpão.", {"event": "armazenagem", "storage_days": 12}, "Duração de armazenagem."),
        ("easy", "absolute_date", "A vistoria do galpão é em 30/09 às 09h.", {"event": "vistoria do galpão", "date": "30/09", "time": "09:00"}, "Vistoria com data e hora."),
        ("hard", "relative_date", "O prazo original era sexta passada, mas foi estendido em dois dias úteis.", {"original_due": "sexta passada", "extension": "+2 dias úteis"}, "Extensão de prazo relativa."),
        ("medium", "ambiguous", "A previsão é de entrega 'na próxima semana, provavelmente'.", {"event": "entrega", "when": "na próxima semana", "ambiguous": True}, "Previsão vaga com atenuador."),
        ("easy", "recurrence", "Rota de coleta semanal, toda quinta.", {"event": "rota de coleta", "recurrence": "toda quinta"}, "Rota semanal fixa."),
        ("medium", "temporal_coref", "O pedido saiu para entrega hoje cedo e deve chegar no dia seguinte pela manhã.", {"event": "entrega do pedido", "departure_rel": "hoje cedo", "arrival_rel": "dia seguinte pela manhã"}, "'O dia seguinte' retoma o dia da saída."),
        ("hard", "duration", "A viagem dura 8 horas, com parada de 30 minutos no meio.", {"event": "viagem", "duration_hours": 8, "stop_minutes": 30}, "Duração com parada."),
    ]

    all_groups = [
        ("agenda", agenda_specs),
        ("financas_ficticias", fin_specs),
        ("compras", compras_specs),
        ("suporte_tecnico", sup_specs),
        ("logistica", log_specs),
    ]

    idx = 1
    for domain, specs in all_groups:
        assert len(specs) == 20, f"Expected 20 in {domain}, got {len(specs)}"
        for diff, subtype, text, expected, notes in specs:
            assert diff in DIFFICULTIES
            assert subtype in SUBTYPES
            cases.append(
                {
                    "id": f"ptbr_{idx:03d}",
                    "domain": domain,
                    "difficulty": diff,
                    "phenomenon": subtype,
                    "text_ptbr": text,
                    "expected_json": json.dumps(expected, ensure_ascii=False),
                    "notes": notes,
                }
            )
            idx += 1
    return cases


def validate(cases: list[dict]) -> None:
    assert len(cases) == 100, f"Expected 100 cases, got {len(cases)}"
    ids = {c["id"] for c in cases}
    assert len(ids) == 100, "Duplicate IDs found"
    texts = {c["text_ptbr"] for c in cases}
    assert len(texts) == 100, "Duplicate text_ptbr found"

    required_cols = ["id", "domain", "difficulty", "phenomenon", "text_ptbr", "expected_json", "notes"]
    for c in cases:
        for col in required_cols:
            val = c.get(col)
            assert isinstance(val, str) and len(val.strip()) > 0, f"Empty/null {col} in {c.get('id')}"
        parsed = json.loads(c["expected_json"])
        assert isinstance(parsed, dict) and len(parsed) > 0, f"Invalid expected_json in {c['id']}"
        blob = " ".join(c.values())
        for pat in PII_PATTERNS:
            assert not pat.search(blob), f"Potential PII matched in {c['id']}: {pat.pattern}"

    # Balanceamento: 20 por domínio; subtipo entre 14 e 22; dificuldade entre 25 e 45.
    from collections import Counter

    dom_counts = Counter(c["domain"] for c in cases)
    assert set(dom_counts) == set(DOMAINS), f"Missing domains: {set(DOMAINS) - set(dom_counts)}"
    for d, n in dom_counts.items():
        assert n == 20, f"Domain {d} has {n} cases, expected 20"

    sub_counts = Counter(c["phenomenon"] for c in cases)
    assert set(sub_counts) == set(SUBTYPES), f"Missing subtypes: {set(SUBTYPES) - set(sub_counts)}"
    for s, n in sub_counts.items():
        assert 14 <= n <= 22, f"Subtype {s} has {n} cases, expected 14-22"

    diff_counts = Counter(c["difficulty"] for c in cases)
    assert set(diff_counts) == set(DIFFICULTIES), f"Missing difficulties: {set(DIFFICULTIES) - set(diff_counts)}"
    for d, n in diff_counts.items():
        assert 25 <= n <= 45, f"Difficulty {d} has {n} cases, expected 25-45"

    print("Balanceamento:")
    print(f"  domain:     {dict(sorted(dom_counts.items()))}")
    print(f"  phenomenon: {dict(sorted(sub_counts.items()))}")
    print(f"  difficulty: {dict(sorted(diff_counts.items()))}")


def main() -> None:
    cases = make_cases()
    validate(cases)

    fieldnames = ["id", "domain", "difficulty", "phenomenon", "text_ptbr", "expected_json", "notes"]
    with CSV_PATH.open("w", encoding="utf-8", newline="") as f:
        writer = csv.DictWriter(f, fieldnames=fieldnames)
        writer.writeheader()
        writer.writerows(cases)

    with JSONL_PATH.open("w", encoding="utf-8") as f:
        for c in cases:
            f.write(json.dumps(c, ensure_ascii=False) + "\n")

    print(f"Generated and validated {len(cases)} cases:")
    print(f"  CSV:   {CSV_PATH}")
    print(f"  JSONL: {JSONL_PATH}")


if __name__ == "__main__":
    main()
