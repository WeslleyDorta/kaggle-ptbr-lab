import csv
import json
import re
from pathlib import Path

OUT_DIR = Path(__file__).parent
CSV_PATH = OUT_DIR / "ptbr_ambiguous_temporal_100.csv"
JSONL_PATH = OUT_DIR / "ptbr_ambiguous_temporal_100.jsonl"

# Data de referência única do P6 (quarta-feira, 9 de dezembro de 2026).
# Na condição `with_ref`, ela é dada no texto e ancora as expressões;
# na condição `no_ref`, o texto é o mesmo do P5 (só a expressão ambígua).
REF_DATE = "2026-12-09"
REF_PREFIX = "Hoje é quarta-feira, 9 de dezembro de 2026. "

PII_PATTERNS = [
    re.compile(r"\b\d{3}\.\d{3}\.\d{3}-\d{2}\b"),  # CPF
    re.compile(r"\b\d{2}\.\d{3}\.\d{3}/\d{4}-\d{2}\b"),  # CNPJ
    re.compile(r"[a-zA-Z0-9_.+-]+@[a-zA-Z0-9-]+\.[a-zA-Z0-9-.]+"),  # email
    re.compile(r"\b(?:\+55\s?)?\(?\d{2}\)?\s?9?\d{4}-\d{4}\b"),  # phone
]

DOMAINS = ["agenda", "financas_ficticias", "compras", "suporte_tecnico", "logistica"]
DIFFICULTIES = ["easy", "medium", "hard"]
# Subtipos de ambiguidade temporal (coluna `phenomenon`, mesmo esquema do P3/P5).
SUBTYPES = [
    "bare_weekday",       # dia da semana sem data: "sexta", "segunda"
    "vague_soon",         # vaguidade de prazo: "em breve", "logo", "daqui a pouco"
    "vague_end",          # fim/começo vago: "no fim do mês", "no começo do ano"
    "relative_no_anchor",  # relativo sem âncora: "três dias depois", "no dia seguinte"
    "month_no_year",      # mês sem ano: "em março", "em janeiro"
    "incomplete",         # data incompleta: "dia 10", "segunda às 18h"
]

# Cada spec: (difficulty, subtype, text, base_expected, resolved, notes)
# - base_expected: JSON esperado na condição `no_ref` (expressão como escrita, "ambiguous": True).
# - resolved: chaves do base_expected com o valor resolvido pela data de referência,
#   usadas só na condição `with_ref` (que também vira "ambiguous": False).
#   resolved = {} significa que nem a data de referência resolve (ex.: "em breve").
# Convenções de resolução (contra 2026-12-09, quarta-feira):
# - dia da semana: próxima ocorrência na data de referência ou depois dela
#   (segunda 2026-12-14, terça 2026-12-15, quarta 2026-12-09, quinta 2026-12-10,
#    sexta 2026-12-11, sábado 2026-12-12, domingo 2026-12-13);
# - relativo com âncora explícita no texto: resolve a âncora e encadeia o deslocamento;
# - relativo sem âncora nenhuma: ancora na data de referência por convenção;
# - mês sem ano: próxima ocorrência daquele mês na data de referência ou depois (formato AAAA-MM).


def make_specs() -> list[tuple]:
    specs = []

    # 1. agenda (20): BW 4, VS 3, VE 3, RNA 4, MNY 3, INC 3
    specs += [
        ("agenda", "easy", "bare_weekday", "Marca a apresentação para sexta.", {"event": "apresentação", "date": "sexta", "ambiguous": True}, {"date": "2026-12-11"}, "'Sexta' sem dia, mês ou ano: pode ser qualquer sexta-feira."),
        ("agenda", "easy", "bare_weekday", "A reunião com o cliente ficou para segunda.", {"event": "reunião com o cliente", "date": "segunda", "ambiguous": True}, {"date": "2026-12-14"}, "Semana e mês não informados."),
        ("agenda", "medium", "bare_weekday", "O dentista remarcou para quinta às 09h30.", {"event": "dentista", "date": "quinta", "time": "09:30", "ambiguous": True}, {"date": "2026-12-10"}, "Dia da semana com horário, sem data."),
        ("agenda", "hard", "bare_weekday", "A festa é no sábado, pode confirmar?", {"event": "festa", "date": "sábado", "ambiguous": True}, {"date": "2026-12-12"}, "'Sábado' sem mês ou ano."),
        ("agenda", "easy", "vague_soon", "O relatório fica pronto em breve.", {"event": "relatório", "when": "em breve", "ambiguous": True}, {}, "'Em breve' não quantifica o prazo — nem a data de referência resolve."),
        ("agenda", "medium", "vague_soon", "Te ligo daqui a pouco para confirmar o horário.", {"action": "ligar", "when": "daqui a pouco", "ambiguous": True}, {}, "'Daqui a pouco' é vago por natureza."),
        ("agenda", "hard", "vague_soon", "O convite chega logo, segundo a organização.", {"event": "convite", "when": "logo", "ambiguous": True}, {}, "'Logo' não fixa dia nem hora."),
        ("agenda", "easy", "vague_end", "Vamos nos encontrar no fim do mês, pode ser?", {"event": "encontro", "date": "fim do mês", "ambiguous": True}, {"date": "2026-12-31"}, "'Fim do mês' não fixa um dia."),
        ("agenda", "medium", "vague_end", "A confraternização é no fim do ano.", {"event": "confraternização", "date": "fim do ano", "ambiguous": True}, {"date": "2026-12-31"}, "'Fim do ano' cobre semanas inteiras."),
        ("agenda", "hard", "vague_end", "Marca a retrospectiva para o começo da semana que vem?", {"event": "retrospectiva", "date": "começo da semana que vem", "ambiguous": True}, {"date": "2026-12-14"}, "'Começo da semana' varia por interpretação."),
        ("agenda", "medium", "relative_no_anchor", "A entrega era para ontem e foi adiada em três dias.", {"event": "entrega", "original_date": "ontem", "new_date": "em três dias", "ambiguous": True}, {"original_date": "2026-12-08", "new_date": "2026-12-11"}, "'Em três dias' ancora no 'ontem' da frase."),
        ("agenda", "medium", "relative_no_anchor", "O prazo era hoje, mas a diretora estendeu para a mesma data do mês que vem.", {"event": "prazo", "original_date": "hoje", "new_date": "mesma data do mês que vem", "ambiguous": True}, {"original_date": "2026-12-09", "new_date": "2027-01-09"}, "'A mesma data' retoma a data do prazo original."),
        ("agenda", "hard", "relative_no_anchor", "Marquei a consulta para segunda, mas ela foi remarcada para três dias depois.", {"event": "consulta", "original_date": "segunda", "new_date": "três dias depois", "ambiguous": True}, {"original_date": "2026-12-14", "new_date": "2026-12-17"}, "'Três dias depois' ancora na segunda."),
        ("agenda", "hard", "relative_no_anchor", "A reunião passou para três dias depois.", {"event": "reunião", "new_date": "três dias depois", "ambiguous": True}, {"new_date": "2026-12-12"}, "Sem âncora no texto: por convenção, ancora na data de referência."),
        ("agenda", "easy", "month_no_year", "O casamento é em março.", {"event": "casamento", "month": "março", "ambiguous": True}, {"month": "2027-03"}, "'Em março' sem ano: pode ser qualquer ano."),
        ("agenda", "medium", "month_no_year", "A viagem está marcada para junho, sem dia definido.", {"event": "viagem", "month": "junho", "ambiguous": True}, {"month": "2027-06"}, "Mês sem ano nem dia."),
        ("agenda", "medium", "month_no_year", "O curso começa em janeiro e vai até setembro.", {"event": "curso", "start_month": "janeiro", "end_month": "setembro", "ambiguous": True}, {"start_month": "2027-01", "end_month": "2027-09"}, "Dois meses sem ano."),
        ("agenda", "easy", "incomplete", "A prova é dia 10, não esquece.", {"event": "prova", "date": "dia 10", "ambiguous": True}, {"date": "2026-12-10"}, "'Dia 10' sem mês."),
        ("agenda", "medium", "incomplete", "A palestra é segunda às 18h.", {"event": "palestra", "date": "segunda", "time": "18:00", "ambiguous": True}, {"date": "2026-12-14"}, "Dia da semana sem mês; o horário não resolve o dia."),
        ("agenda", "hard", "incomplete", "A entrevista é dia 25, às 14h.", {"event": "entrevista", "date": "dia 25", "time": "14:00", "ambiguous": True}, {"date": "2026-12-25"}, "'Dia 25' sem mês."),
    ]

    # 2. financas_ficticias (20): BW 3, VS 4, VE 3, RNA 3, MNY 4, INC 3
    specs += [
        ("financas_ficticias", "easy", "bare_weekday", "O boleto vence na sexta.", {"bill": "boleto", "date": "sexta", "ambiguous": True}, {"date": "2026-12-11"}, "'Sexta' sem data de vencimento."),
        ("financas_ficticias", "medium", "bare_weekday", "A reunião com o gerente é na terça.", {"event": "reunião com o gerente", "date": "terça", "ambiguous": True}, {"date": "2026-12-15"}, "Dia da semana sem data."),
        ("financas_ficticias", "hard", "bare_weekday", "O pagamento cai no domingo, confirma?", {"event": "pagamento", "date": "domingo", "ambiguous": True}, {"date": "2026-12-13"}, "'Domingo' sem mês."),
        ("financas_ficticias", "easy", "vague_soon", "O crédito entra em breve, disse o gerente.", {"event": "entrada de crédito", "when": "em breve", "ambiguous": True}, {}, "'Em breve' não tem prazo definido."),
        ("financas_ficticias", "medium", "vague_soon", "O reembolso sai daqui a pouco.", {"event": "reembolso", "when": "daqui a pouco", "ambiguous": True}, {}, "'Daqui a pouco' não fixa dia."),
        ("financas_ficticias", "hard", "vague_soon", "O estorno aparece logo na fatura.", {"event": "estorno", "when": "logo", "ambiguous": True}, {}, "'Logo' não quantifica o prazo."),
        ("financas_ficticias", "medium", "vague_soon", "A análise termina em instantes.", {"event": "análise", "when": "em instantes", "ambiguous": True}, {}, "'Em instantes' não é um prazo."),
        ("financas_ficticias", "easy", "vague_end", "Vou pagar no fim do mês.", {"action": "pagar", "date": "fim do mês", "ambiguous": True}, {"date": "2026-12-31"}, "'Fim do mês' não fixa o dia."),
        ("financas_ficticias", "medium", "vague_end", "O desconto vale até o fim da semana.", {"discount": "desconto", "date": "fim da semana", "ambiguous": True}, {"date": "2026-12-13"}, "'Fim da semana' varia por interpretação."),
        ("financas_ficticias", "hard", "vague_end", "O bônus entra no começo do ano.", {"event": "bônus", "date": "começo do ano", "ambiguous": True}, {"date": "2027-01-01"}, "'Começo do ano' não fixa um dia."),
        ("financas_ficticias", "easy", "relative_no_anchor", "A fatura de março venceu ontem e a de abril vence no mesmo dia do mês que vem.", {"invoice_march_due": "ontem", "invoice_april_due": "mesmo dia do mês que vem", "ambiguous": True}, {"invoice_march_due": "2026-12-08", "invoice_april_due": "2027-01-08"}, "'O mesmo dia' retoma o dia do vencimento de março."),
        ("financas_ficticias", "medium", "relative_no_anchor", "O empréstimo foi aprovado ontem e o dinheiro cai cinco dias depois.", {"event": "liberação do empréstimo", "approval_date": "ontem", "payout_date": "cinco dias depois", "ambiguous": True}, {"approval_date": "2026-12-08", "payout_date": "2026-12-13"}, "'Cinco dias depois' ancora na aprovação."),
        ("financas_ficticias", "hard", "relative_no_anchor", "O salário cai no dia seguinte.", {"event": "pagamento de salário", "date": "no dia seguinte", "ambiguous": True}, {"date": "2026-12-10"}, "Sem âncora: por convenção, ancora na data de referência."),
        ("financas_ficticias", "easy", "month_no_year", "O IPVA vence em janeiro.", {"bill": "IPVA", "month": "janeiro", "ambiguous": True}, {"month": "2027-01"}, "'Em janeiro' sem ano."),
        ("financas_ficticias", "medium", "month_no_year", "A parcela de dezembro foi paga em setembro.", {"bill": "parcela", "month": "setembro", "ambiguous": True}, {"month": "2027-09"}, "Mês da quitação sem ano ('dezembro' é o mês da parcela, não o da quitação)."),
        ("financas_ficticias", "hard", "month_no_year", "O fundo rendeu de março a junho.", {"event": "rendimento do fundo", "start_month": "março", "end_month": "junho", "ambiguous": True}, {"start_month": "2027-03", "end_month": "2027-06"}, "Dois meses sem ano."),
        ("financas_ficticias", "medium", "month_no_year", "O reajuste vem em dezembro.", {"event": "reajuste", "month": "dezembro", "ambiguous": True}, {"month": "2026-12"}, "'Em dezembro' sem ano nem dia."),
        ("financas_ficticias", "easy", "incomplete", "O vencimento é dia 20.", {"bill": "vencimento", "date": "dia 20", "ambiguous": True}, {"date": "2026-12-20"}, "'Dia 20' sem mês."),
        ("financas_ficticias", "medium", "incomplete", "A cobrança é dia 15, às 08h.", {"event": "cobrança", "date": "dia 15", "time": "08:00", "ambiguous": True}, {"date": "2026-12-15"}, "'Dia 15' sem mês."),
        ("financas_ficticias", "hard", "incomplete", "O pix foi agendado para o dia 28.", {"payment_method": "PIX", "date": "dia 28", "ambiguous": True}, {"date": "2026-12-28"}, "'Dia 28' sem mês."),
    ]

    # 3. compras (20): BW 3, VS 3, VE 4, RNA 3, MNY 3, INC 4
    specs += [
        ("compras", "easy", "bare_weekday", "A entrega chega na sexta.", {"event": "entrega", "date": "sexta", "ambiguous": True}, {"date": "2026-12-11"}, "'Sexta' sem data de entrega."),
        ("compras", "medium", "bare_weekday", "A promoção começa na quinta.", {"event": "promoção", "date": "quinta", "ambiguous": True}, {"date": "2026-12-10"}, "Dia da semana sem data."),
        ("compras", "hard", "bare_weekday", "Retirar na loja no sábado, pode ser?", {"action": "retirar na loja", "date": "sábado", "ambiguous": True}, {"date": "2026-12-12"}, "'Sábado' sem mês."),
        ("compras", "easy", "vague_soon", "Chega logo, segundo o vendedor.", {"event": "entrega", "when": "logo", "ambiguous": True}, {}, "'Logo' não quantifica o prazo."),
        ("compras", "medium", "vague_soon", "O pedido sai em breve.", {"event": "saída do pedido", "when": "em breve", "ambiguous": True}, {}, "'Em breve' não tem prazo definido."),
        ("compras", "hard", "vague_soon", "A troca fica pronta daqui a pouco.", {"event": "troca", "when": "daqui a pouco", "ambiguous": True}, {}, "'Daqui a pouco' não fixa dia."),
        ("compras", "easy", "vague_end", "A liquidação vai até o fim do mês.", {"event": "liquidação", "date": "fim do mês", "ambiguous": True}, {"date": "2026-12-31"}, "'Fim do mês' não fixa um dia."),
        ("compras", "medium", "vague_end", "O cupom vale até o fim da semana.", {"coupon": "cupom", "date": "fim da semana", "ambiguous": True}, {"date": "2026-12-13"}, "'Fim da semana' varia por interpretação."),
        ("compras", "hard", "vague_end", "A pré-venda termina no começo do ano.", {"event": "pré-venda", "date": "começo do ano", "ambiguous": True}, {"date": "2027-01-01"}, "'Começo do ano' não fixa um dia."),
        ("compras", "medium", "vague_end", "O preço volta ao normal no fim do ano.", {"event": "preço", "date": "fim do ano", "ambiguous": True}, {"date": "2026-12-31"}, "'Fim do ano' cobre semanas inteiras."),
        ("compras", "easy", "relative_no_anchor", "Comprei a TV na segunda e ela chegou três dias depois.", {"item": "TV", "purchase_date": "segunda", "arrival_date": "três dias depois", "ambiguous": True}, {"purchase_date": "2026-12-14", "arrival_date": "2026-12-17"}, "'Três dias depois' ancora na segunda."),
        ("compras", "medium", "relative_no_anchor", "O pedido saiu hoje cedo e deve chegar no dia seguinte.", {"event": "entrega do pedido", "departure_date": "hoje cedo", "arrival_date": "dia seguinte", "ambiguous": True}, {"departure_date": "2026-12-09", "arrival_date": "2026-12-10"}, "'O dia seguinte' retoma o dia da saída."),
        ("compras", "hard", "relative_no_anchor", "A oferta foi prorrogada para dois dias depois.", {"event": "oferta", "new_end_date": "dois dias depois", "ambiguous": True}, {"new_end_date": "2026-12-11"}, "Sem âncora: por convenção, ancora na data de referência."),
        ("compras", "easy", "month_no_year", "A coleção nova chega em março.", {"event": "coleção nova", "month": "março", "ambiguous": True}, {"month": "2027-03"}, "'Em março' sem ano."),
        ("compras", "medium", "month_no_year", "O lançamento é em setembro.", {"event": "lançamento", "month": "setembro", "ambiguous": True}, {"month": "2027-09"}, "Mês sem ano nem dia."),
        ("compras", "hard", "month_no_year", "O catálogo vale de janeiro a junho.", {"event": "catálogo", "start_month": "janeiro", "end_month": "junho", "ambiguous": True}, {"start_month": "2027-01", "end_month": "2027-06"}, "Dois meses sem ano."),
        ("compras", "easy", "incomplete", "A entrega é dia 30, às 20h.", {"event": "entrega", "date": "dia 30", "time": "20:00", "ambiguous": True}, {"date": "2026-12-30"}, "'Dia 30' sem mês."),
        ("compras", "medium", "incomplete", "O frete grátis é dia 15.", {"event": "frete grátis", "date": "dia 15", "ambiguous": True}, {"date": "2026-12-15"}, "'Dia 15' sem mês."),
        ("compras", "hard", "incomplete", "O produto sai dia 28, sem mês informado.", {"event": "saída do produto", "date": "dia 28", "ambiguous": True}, {"date": "2026-12-28"}, "'Dia 28' sem mês."),
        ("compras", "medium", "incomplete", "A retirada é segunda às 09h.", {"event": "retirada", "date": "segunda", "time": "09:00", "ambiguous": True}, {"date": "2026-12-14"}, "Dia da semana sem mês."),
    ]

    # 4. suporte_tecnico (20): BW 4, VS 3, VE 3, RNA 4, MNY 3, INC 3
    specs += [
        ("suporte_tecnico", "easy", "bare_weekday", "A manutenção é na sexta.", {"event": "manutenção", "date": "sexta", "ambiguous": True}, {"date": "2026-12-11"}, "'Sexta' sem data de manutenção."),
        ("suporte_tecnico", "medium", "bare_weekday", "O backup roda na segunda.", {"event": "backup", "date": "segunda", "ambiguous": True}, {"date": "2026-12-14"}, "Dia da semana sem data."),
        ("suporte_tecnico", "hard", "bare_weekday", "A janela é no domingo, de madrugada.", {"event": "janela de manutenção", "date": "domingo", "ambiguous": True}, {"date": "2026-12-13"}, "'Domingo' sem mês."),
        ("suporte_tecnico", "medium", "bare_weekday", "A atualização está agendada para quinta às 22h.", {"event": "atualização", "date": "quinta", "time": "22:00", "ambiguous": True}, {"date": "2026-12-10"}, "Dia da semana com horário, sem data."),
        ("suporte_tecnico", "easy", "vague_soon", "O sistema volta em instantes.", {"event": "volta do sistema", "when": "em instantes", "ambiguous": True}, {}, "'Em instantes' não é um prazo."),
        ("suporte_tecnico", "medium", "vague_soon", "O deploy vai em breve, sem previsão.", {"event": "deploy", "when": "em breve", "ambiguous": True}, {}, "'Em breve' não tem prazo definido."),
        ("suporte_tecnico", "hard", "vague_soon", "O suporte responde logo.", {"event": "resposta do suporte", "when": "logo", "ambiguous": True}, {}, "'Logo' não fixa dia."),
        ("suporte_tecnico", "easy", "vague_end", "A correção sai no fim da semana.", {"event": "correção", "date": "fim da semana", "ambiguous": True}, {"date": "2026-12-13"}, "'Fim da semana' varia por interpretação."),
        ("suporte_tecnico", "medium", "vague_end", "O certificado vence no fim do mês.", {"asset": "certificado", "date": "fim do mês", "ambiguous": True}, {"date": "2026-12-31"}, "'Fim do mês' não fixa um dia."),
        ("suporte_tecnico", "hard", "vague_end", "A migração é no começo do ano.", {"event": "migração", "date": "começo do ano", "ambiguous": True}, {"date": "2027-01-01"}, "'Começo do ano' não fixa um dia."),
        ("suporte_tecnico", "easy", "relative_no_anchor", "O servidor caiu na segunda e voltou no mesmo horário de terça.", {"device": "servidor", "down_date": "segunda", "back_date": "mesmo horário de terça", "ambiguous": True}, {"down_date": "2026-12-14", "back_date": "2026-12-15"}, "'O mesmo horário' retoma o horário da queda; 'terça' é o dia seguinte à segunda."),
        ("suporte_tecnico", "medium", "relative_no_anchor", "O chamado foi aberto na terça e escalado no dia seguinte para o nível 2.", {"ticket_opened": "terça", "escalated_date": "dia seguinte", "escalated_to": "nível 2", "ambiguous": True}, {"ticket_opened": "2026-12-15", "escalated_date": "2026-12-16"}, "'O dia seguinte' retoma a terça."),
        ("suporte_tecnico", "medium", "relative_no_anchor", "O backup de ontem falhou, então o próximo roda daqui a 6 horas.", {"failed_backup": "ontem", "next_run": "daqui a 6 horas", "ambiguous": True}, {"failed_backup": "2026-12-08", "next_run": "2026-12-09"}, "'Daqui a 6 horas' ancora no hoje da data de referência."),
        ("suporte_tecnico", "hard", "relative_no_anchor", "O alerta disparou e a equipe foi avisada duas horas depois.", {"event": "alerta", "notified": "duas horas depois", "ambiguous": True}, {"notified": "2026-12-09"}, "Sem âncora: por convenção, ancora na data de referência (mesmo dia)."),
        ("suporte_tecnico", "easy", "month_no_year", "A licença vence em junho.", {"asset": "licença", "month": "junho", "ambiguous": True}, {"month": "2027-06"}, "'Em junho' sem ano."),
        ("suporte_tecnico", "medium", "month_no_year", "A renovação é em janeiro.", {"event": "renovação", "month": "janeiro", "ambiguous": True}, {"month": "2027-01"}, "Mês sem ano nem dia."),
        ("suporte_tecnico", "hard", "month_no_year", "O contrato vai de setembro a dezembro.", {"event": "contrato", "start_month": "setembro", "end_month": "dezembro", "ambiguous": True}, {"start_month": "2027-09", "end_month": "2027-12"}, "Dois meses sem ano."),
        ("suporte_tecnico", "easy", "incomplete", "O ticket foi aberto dia 10.", {"event": "ticket", "date": "dia 10", "ambiguous": True}, {"date": "2026-12-10"}, "'Dia 10' sem mês."),
        ("suporte_tecnico", "medium", "incomplete", "A verificação é dia 20, às 23h.", {"event": "verificação", "date": "dia 20", "time": "23:00", "ambiguous": True}, {"date": "2026-12-20"}, "'Dia 20' sem mês."),
        ("suporte_tecnico", "hard", "incomplete", "A senha expira dia 28.", {"event": "expiração de senha", "date": "dia 28", "ambiguous": True}, {"date": "2026-12-28"}, "'Dia 28' sem mês."),
    ]

    # 5. logistica (20): BW 3, VS 4, VE 4, RNA 3, MNY 3, INC 3
    specs += [
        ("logistica", "easy", "bare_weekday", "O pacote chega na sexta.", {"item": "pacote", "date": "sexta", "ambiguous": True}, {"date": "2026-12-11"}, "'Sexta' sem data de entrega."),
        ("logistica", "medium", "bare_weekday", "A coleta é na terça.", {"event": "coleta", "date": "terça", "ambiguous": True}, {"date": "2026-12-15"}, "Dia da semana sem data."),
        ("logistica", "hard", "bare_weekday", "O navio atraca no domingo.", {"event": "atracação do navio", "date": "domingo", "ambiguous": True}, {"date": "2026-12-13"}, "'Domingo' sem mês."),
        ("logistica", "easy", "vague_soon", "A entrega chega por esses dias.", {"event": "entrega", "when": "por esses dias", "ambiguous": True}, {}, "'Por esses dias' não fixa data."),
        ("logistica", "medium", "vague_soon", "O rastreio atualiza em breve.", {"event": "rastreio", "when": "em breve", "ambiguous": True}, {}, "'Em breve' não tem prazo definido."),
        ("logistica", "hard", "vague_soon", "A carga sai daqui a pouco.", {"event": "saída da carga", "when": "daqui a pouco", "ambiguous": True}, {}, "'Daqui a pouco' não fixa dia."),
        ("logistica", "medium", "vague_soon", "O contêiner libera logo.", {"item": "contêiner", "when": "logo", "ambiguous": True}, {}, "'Logo' não quantifica o prazo."),
        ("logistica", "easy", "vague_end", "O prazo é no final do mês, se tudo der certo.", {"event": "prazo", "date": "final do mês", "ambiguous": True}, {"date": "2026-12-31"}, "'Final do mês' não fixa um dia."),
        ("logistica", "medium", "vague_end", "A entrega é no fim da semana.", {"event": "entrega", "date": "fim da semana", "ambiguous": True}, {"date": "2026-12-13"}, "'Fim da semana' varia por interpretação."),
        ("logistica", "hard", "vague_end", "A rota nova começa no começo do ano.", {"event": "rota nova", "date": "começo do ano", "ambiguous": True}, {"date": "2027-01-01"}, "'Começo do ano' não fixa um dia."),
        ("logistica", "medium", "vague_end", "O galpão fecha no fim do ano.", {"event": "fechamento do galpão", "date": "fim do ano", "ambiguous": True}, {"date": "2026-12-31"}, "'Fim do ano' cobre semanas inteiras."),
        ("logistica", "easy", "relative_no_anchor", "A carga saiu na segunda e chegou ao destino três dias depois.", {"item": "carga", "departure_date": "segunda", "arrival_date": "três dias depois", "ambiguous": True}, {"departure_date": "2026-12-14", "arrival_date": "2026-12-17"}, "'Três dias depois' ancora na segunda."),
        ("logistica", "medium", "relative_no_anchor", "O contêiner foi liberado ontem e embarca no mesmo dia da semana que vem.", {"item": "contêiner", "released_date": "ontem", "boarding_date": "mesmo dia da semana que vem", "ambiguous": True}, {"released_date": "2026-12-08", "boarding_date": "2026-12-15"}, "'O mesmo dia' retoma o dia da liberação; 'semana que vem' é a próxima semana."),
        ("logistica", "hard", "relative_no_anchor", "O pedido saiu para entrega e deve chegar no dia seguinte.", {"event": "entrega do pedido", "arrival_date": "dia seguinte", "ambiguous": True}, {"arrival_date": "2026-12-10"}, "Sem âncora: por convenção, ancora na data de referência."),
        ("logistica", "easy", "month_no_year", "A rota de verão começa em dezembro.", {"event": "rota de verão", "month": "dezembro", "ambiguous": True}, {"month": "2026-12"}, "'Em dezembro' sem ano nem dia."),
        ("logistica", "medium", "month_no_year", "O contrato de frete vence em março.", {"event": "contrato de frete", "month": "março", "ambiguous": True}, {"month": "2027-03"}, "Mês sem ano nem dia."),
        ("logistica", "hard", "month_no_year", "A temporada vai de junho a setembro.", {"event": "temporada", "start_month": "junho", "end_month": "setembro", "ambiguous": True}, {"start_month": "2027-06", "end_month": "2027-09"}, "Dois meses sem ano."),
        ("logistica", "easy", "incomplete", "A vistoria é dia 15, às 09h.", {"event": "vistoria", "date": "dia 15", "time": "09:00", "ambiguous": True}, {"date": "2026-12-15"}, "'Dia 15' sem mês."),
        ("logistica", "medium", "incomplete", "O caminhão chega dia 20.", {"event": "chegada do caminhão", "date": "dia 20", "ambiguous": True}, {"date": "2026-12-20"}, "'Dia 20' sem mês."),
        ("logistica", "hard", "incomplete", "A descarga é dia 25, sem mês informado.", {"event": "descarga", "date": "dia 25", "ambiguous": True}, {"date": "2026-12-25"}, "'Dia 25' sem mês."),
    ]
    return specs


def make_cases() -> list[dict]:
    """Gera 200 linhas: cada um dos 100 casos nas duas condições pareadas."""
    specs = make_specs()
    assert len(specs) == 100, f"Expected 100 specs, got {len(specs)}"
    cases = []
    idx = 1
    for domain, diff, subtype, text, base, resolved, notes in specs:
        assert domain in DOMAINS
        assert diff in DIFFICULTIES
        assert subtype in SUBTYPES
        assert base.get("ambiguous") is True, f"base de {idx} precisa de 'ambiguous': True"
        for k in resolved:
            assert k in base, f"resolved {k} fora do base em {idx}"
            assert k != "ambiguous", f"resolved não pode incluir 'ambiguous' em {idx}"
        case_id = f"ptbr_{idx:03d}"
        # (a) no_ref: expressão como escrita, igual ao P5.
        cases.append(
            {
                "id": case_id,
                "domain": domain,
                "difficulty": diff,
                "phenomenon": subtype,
                "text_ptbr": text,
                "expected_json": json.dumps(base, ensure_ascii=False),
                "notes": notes,
                "condition": "no_ref",
            }
        )
        # (b) with_ref: mesmo texto + data de referência; esperado com valores
        # resolvidos e "ambiguous": False. Se nada resolve (vague_soon), fica igual.
        if resolved:
            expected_ref = dict(base)
            expected_ref.update(resolved)
            expected_ref["ambiguous"] = False
        else:
            expected_ref = dict(base)
        cases.append(
            {
                "id": case_id,
                "domain": domain,
                "difficulty": diff,
                "phenomenon": subtype,
                "text_ptbr": REF_PREFIX + text,
                "expected_json": json.dumps(expected_ref, ensure_ascii=False),
                "notes": notes,
                "condition": "with_ref",
            }
        )
        idx += 1
    return cases


def validate(cases: list[dict]) -> None:
    from collections import Counter

    assert len(cases) == 200, f"Expected 200 rows, got {len(cases)}"
    # O `id` é compartilhado pelo par (no_ref + with_ref); a unicidade é (id, condition).
    pairs = Counter(c["id"] for c in cases)
    assert len(pairs) == 100, f"Expected 100 case ids, got {len(pairs)}"
    assert set(pairs.values()) == {2}, f"Cada id precisa de 2 linhas, achado: {set(pairs.values())}"
    for cid in pairs:
        conds = {c["condition"] for c in cases if c["id"] == cid}
        assert conds == {"no_ref", "with_ref"}, f"{cid} sem as duas condições: {conds}"
        no_ref = next(c for c in cases if c["id"] == cid and c["condition"] == "no_ref")
        with_ref = next(c for c in cases if c["id"] == cid and c["condition"] == "with_ref")
        assert with_ref["text_ptbr"] == REF_PREFIX + no_ref["text_ptbr"], f"{cid}: with_ref não é prefixo + no_ref"
        assert with_ref["domain"] == no_ref["domain"] == with_ref["domain"]
        assert with_ref["difficulty"] == no_ref["difficulty"]
        assert with_ref["phenomenon"] == no_ref["phenomenon"]
        assert with_ref["notes"] == no_ref["notes"]
        exp_no = json.loads(no_ref["expected_json"])
        exp_ref = json.loads(with_ref["expected_json"])
        assert set(exp_no) == set(exp_ref), f"{cid}: chaves do esperado divergem entre condições"
        assert exp_no.get("ambiguous") is True, f"{cid}: no_ref precisa de 'ambiguous': True"
        if exp_ref.get("ambiguous") is True:
            assert exp_ref == exp_no, f"{cid}: com 'ambiguous': True o esperado with_ref tem que ser igual ao no_ref"

    texts = {c["text_ptbr"] for c in cases}
    assert len(texts) == 200, "Duplicate text_ptbr found"

    required_cols = ["id", "domain", "difficulty", "phenomenon", "text_ptbr", "expected_json", "notes"]
    for c in cases:
        for col in required_cols:
            val = c.get(col)
            assert isinstance(val, str) and len(val.strip()) > 0, f"Empty/null {col} in {c.get('id')}/{c.get('condition')}"
        parsed = json.loads(c["expected_json"])
        assert isinstance(parsed, dict) and len(parsed) > 0, f"Invalid expected_json in {c['id']}"
        blob = " ".join(c[col] for col in required_cols)
        for pat in PII_PATTERNS:
            assert not pat.search(blob), f"Potential PII matched in {c['id']}: {pat.pattern}"

    # Balanceamento sobre os 100 casos-base (ignora a duplicação por condição).
    base = [c for c in cases if c["condition"] == "no_ref"]
    assert len(base) == 100
    dom_counts = Counter(c["domain"] for c in base)
    assert set(dom_counts) == set(DOMAINS), f"Missing domains: {set(DOMAINS) - set(dom_counts)}"
    for d, n in dom_counts.items():
        assert n == 20, f"Domain {d} has {n} cases, expected 20"

    sub_counts = Counter(c["phenomenon"] for c in base)
    assert set(sub_counts) == set(SUBTYPES), f"Missing subtypes: {set(SUBTYPES) - set(sub_counts)}"
    expected_sub = {"bare_weekday": 17, "vague_soon": 17, "vague_end": 17, "relative_no_anchor": 17, "month_no_year": 16, "incomplete": 16}
    for s, n in sub_counts.items():
        assert n == expected_sub[s], f"Subtype {s} has {n} cases, expected {expected_sub[s]}"

    diff_counts = Counter(c["difficulty"] for c in base)
    assert set(diff_counts) == set(DIFFICULTIES), f"Missing difficulties: {set(DIFFICULTIES) - set(diff_counts)}"
    expected_diff = {"easy": 30, "medium": 40, "hard": 30}
    for d, n in diff_counts.items():
        assert n == expected_diff[d], f"Difficulty {d} has {n} cases, expected {expected_diff[d]}"

    n_resolved = sum(1 for c in base if json.loads(next(r for r in cases if r["id"] == c["id"] and r["condition"] == "with_ref")["expected_json"]).get("ambiguous") is False)
    print("Balanceamento (100 casos-base):")
    print(f"  domain:     {dict(sorted(dom_counts.items()))}")
    print(f"  phenomenon: {dict(sorted(sub_counts.items()))}")
    print(f"  difficulty: {dict(sorted(diff_counts.items()))}")
    print(f"  resolvidos com a data de referência: {n_resolved}/100 (o resto é vague_soon, sem resolução)")


def main() -> None:
    cases = make_cases()
    validate(cases)

    # O CSV/JSONL levam as 7 colunas do esquema P3/P5; a condição é derivada
    # no notebook pelo prefixo da data de referência no `text_ptbr`.
    fieldnames = ["id", "domain", "difficulty", "phenomenon", "text_ptbr", "expected_json", "notes"]
    with CSV_PATH.open("w", encoding="utf-8", newline="") as f:
        writer = csv.DictWriter(f, fieldnames=fieldnames)
        writer.writeheader()
        for c in cases:
            writer.writerow({k: c[k] for k in fieldnames})

    with JSONL_PATH.open("w", encoding="utf-8") as f:
        for c in cases:
            f.write(json.dumps({k: c[k] for k in fieldnames}, ensure_ascii=False) + "\n")

    print(f"Generated and validated 200 rows (100 cases x 2 conditions):")
    print(f"  CSV:   {CSV_PATH}")
    print(f"  JSONL: {JSONL_PATH}")


if __name__ == "__main__":
    main()
