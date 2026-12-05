import csv
import json
import re
from pathlib import Path

OUT_DIR = Path(__file__).parent
CSV_PATH = OUT_DIR / "ptbr_coref_extraction_100.csv"
JSONL_PATH = OUT_DIR / "ptbr_coref_extraction_100.jsonl"

PII_PATTERNS = [
    re.compile(r"\b\d{3}\.\d{3}\.\d{3}-\d{2}\b"),  # CPF
    re.compile(r"\b\d{2}\.\d{3}\.\d{3}/\d{4}-\d{2}\b"),  # CNPJ
    re.compile(r"[a-zA-Z0-9_.+-]+@[a-zA-Z0-9-]+\.[a-zA-Z0-9-.]+"),  # email
    re.compile(r"\b(?:\+55\s?)?\(?\d{2}\)?\s?9?\d{4}-\d{4}\b"),  # phone
]

DOMAINS = ["agenda", "financas_ficticias", "compras", "suporte_tecnico", "logistica"]
DIFFICULTIES = ["easy", "medium", "hard"]
PHENOMENA = ["coreference", "negation", "entity_swap", "temporal", "multi_entity"]


def make_cases() -> list[dict]:
    cases = []

    # 1. agenda (20)
    agenda_specs = [
        ("easy", "coreference", "Marquei reunião com Marina às 14h. Ela pediu para levar o relatório.", {"person": "Marina", "time": "14:00", "item": "relatório", "status": "scheduled"}, "Pronome 'Ela' retoma Marina."),
        ("medium", "coreference", "Lucas avisou Pedro que não poderá ir à clínica amanhã; o próprio Lucas remarcou para sexta.", {"absent_person": "Lucas", "notified_person": "Pedro", "location": "clínica", "new_day": "sexta"}, "Desambiguação entre dois referentes masculinos."),
        ("hard", "entity_swap", "Antes era Bia quem apresentava o projeto para Rafael, mas agora ele é quem vai expor para ela na sala 3.", {"presenter": "Rafael", "audience": "Bia", "location": "sala 3"}, "Inversão explícita de papéis (ele -> ela)."),
        ("medium", "negation", "Não cancele o almoço de quinta com a equipe; apenas adie o café da manhã de quarta.", {"keep_event": "almoço de quinta", "cancel_or_postpone": "café da manhã de quarta"}, "Negação seletiva entre dois eventos."),
        ("hard", "temporal", "A vistoria estava prevista para anteontem, porém foi empurrada para daqui a três dias úteis a partir de hoje.", {"original_date_rel": "anteontem", "new_date_rel": "+3 dias úteis", "event": "vistoria"}, "Referência temporal relativa dupla."),
        ("easy", "multi_entity", "Convidei Ana, Bruno e Carla para o workshop de terça às 10h.", {"participants": ["Ana", "Bruno", "Carla"], "event": "workshop", "day": "terça", "time": "10:00"}, "Lista simples de participantes."),
        ("medium", "coreference", "A diretora falou com o estagiário e pediu que ele enviasse a ata antes do meio-dia.", {"requester": "diretora", "assignee": "estagiário", "task": "enviar ata", "deadline": "12:00"}, "Correferência por gênero gramatical."),
        ("hard", "negation", "Jamais deixe de confirmar a reserva do auditório, exceto se nenhum palestrante responder até terça.", {"action": "confirmar reserva do auditório", "exception": "nenhum palestrante responder até terça"}, "Dupla condição negativa."),
        ("medium", "entity_swap", "Troque o turno da manhã de Tiago pelo da noite de Sofia na escala de sábado.", {"morning_assigned": "Sofia", "night_assigned": "Tiago", "day": "sábado"}, "Troca simétrica de turnos."),
        ("hard", "temporal", "O treinamento que seria na sexta retrasada acabou acontecendo ontem, e o próximo ficou para o último dia do mês.", {"past_planned": "sexta retrasada", "actual_date_rel": "ontem", "next_date_rel": "último dia do mês"}, "Múltiplos marcos temporais."),
        ("easy", "temporal", "Agende dentista para segunda-feira às 09h30.", {"event": "dentista", "day": "segunda-feira", "time": "09:30"}, "Expressão temporal direta."),
        ("medium", "multi_entity", "Na call das 16h entram o time de produto e o de dados; o financeiro só participa às 17h.", {"slot_16h": ["produto", "dados"], "slot_17h": ["financeiro"]}, "Agrupamento por horário."),
        ("hard", "coreference", "Helena disse a Júlia que sua apresentação estava pronta, mas era a de Júlia que ainda precisava de revisão.", {"speaker": "Helena", "listener": "Júlia", "needs_revision": "apresentação de Júlia"}, "Possessivo ambíguo resolvido na segunda oração."),
        ("medium", "negation", "Sem a presença do síndico não haverá assembleia hoje, embora a reunião do conselho continue de pé.", {"cancelled": "assembleia", "kept": "reunião do conselho"}, "Negação com contraste."),
        ("hard", "entity_swap", "Originalmente o mentor avaliaria o candidato; na dinâmica final os papéis se inverteram e este passou a entrevistar aquele.", {"interviewer": "candidato", "interviewee": "mentor"}, "Uso de 'este'/'aquele' com inversão."),
        ("easy", "negation", "Não agende nada para domingo à tarde.", {"blocked_period": "domingo à tarde", "action": "block"}, "Restrição negativa simples."),
        ("medium", "temporal", "Lembrete: pagar o condomínio dois dias antes do vencimento, que cai todo dia 10.", {"task": "pagar condomínio", "trigger_day": 8, "due_day": 10}, "Cálculo temporal relativo."),
        ("hard", "multi_entity", "Entre os três finalistas — Caio, Eduarda e Félix — só os dois últimos confirmaram presença no painel.", {"invited": ["Caio", "Eduarda", "Félix"], "confirmed": ["Eduarda", "Félix"], "unconfirmed": ["Caio"]}, "Seleção posicional 'os dois últimos'."),
        ("medium", "coreference", "O professor entregou o livro ao aluno e lhe desejou boa prova.", {"giver": "professor", "recipient": "aluno", "item": "livro"}, "Pronome clítico 'lhe'."),
        ("hard", "temporal", "Se a manutenção não terminar até as 18h de hoje, reagende a entrega para amanhã no primeiro horário.", {"condition": "manutenção não terminar até 18:00 hoje", "fallback_time": "amanhã primeiro horário", "event": "entrega"}, "Condicional temporal."),
    ]

    # 2. financas_ficticias (20)
    fin_specs = [
        ("easy", "coreference", "Recebi o boleto da energia. Vou pagá-lo ainda hoje.", {"bill": "energia", "action": "pagar", "when": "hoje"}, "Clítico '-lo' retoma boleto."),
        ("medium", "negation", "Não lance a despesa de R$ 120 na conta corrente; debite do cartão virtual.", {"amount": 120, "avoid_account": "conta corrente", "target_account": "cartão virtual"}, "Negação de conta origem."),
        ("hard", "entity_swap", "No mês passado a empresa Alpha devia R$ 5 mil à Beta; após o ajuste de notas, a Beta passou a dever R$ 2 mil à Alpha.", {"debtor": "Beta", "creditor": "Alpha", "amount": 2000}, "Inversão de credor/devedor."),
        ("medium", "temporal", "A fatura fechou há três dias e vence na próxima segunda.", {"statement_closed_rel": "-3 dias", "due_date_rel": "próxima segunda"}, "Marcos de fatura."),
        ("hard", "multi_entity", "Dos três aportes — Fundo A (R$ 300), Fundo B (R$ 500) e Fundo C (R$ 200) — apenas o primeiro e o último tiveram rendimento positivo.", {"positive": ["Fundo A", "Fundo C"], "non_positive": ["Fundo B"], "total_invested": 1000}, "Referência ordinal + soma."),
        ("easy", "multi_entity", "Separe R$ 400 para mercado e R$ 150 para farmácia.", {"allocations": [{"category": "mercado", "amount": 400}, {"category": "farmácia", "amount": 150}]}, "Alocação direta."),
        ("medium", "coreference", "O fornecedor enviou a nota fiscal, mas ela veio com o valor errado.", {"document": "nota fiscal", "issue": "valor errado", "sender": "fornecedor"}, "Pronome 'ela' retoma nota fiscal."),
        ("hard", "negation", "Nunca autorize transferência acima de R$ 1.000 sem dupla checagem, salvo se for para a conta reserva.", {"limit": 1000, "requires_2fa": True, "exception": "conta reserva"}, "Regra com exceção."),
        ("medium", "entity_swap", "Em vez de transferir da poupança para a conta de investimentos, faça o inverso: resgate R$ 800 da segunda para a primeira.", {"source": "conta de investimentos", "destination": "poupança", "amount": 800}, "Inversão 'da segunda para a primeira'."),
        ("hard", "temporal", "O reembolso solicitado na semana passada só cai em cinco dias úteis após a aprovação, que ocorreu ontem.", {"request_rel": "semana passada", "approval_rel": "ontem", "payout_rel": "+5 dias úteis a partir de ontem"}, "Cadeia temporal."),
        ("easy", "temporal", "Agende o pagamento do aluguel para todo dia 5.", {"bill": "aluguel", "recurrence_day": 5}, "Recorrência mensal."),
        ("medium", "multi_entity", "Paguei R$ 80 de internet e R$ 60 de água; a luz ficou para depois.", {"paid": [{"item": "internet", "amount": 80}, {"item": "água", "amount": 60}], "pending": ["luz"]}, "Separação pago vs pendente."),
        ("hard", "coreference", "Marta emprestou R$ 250 a Diogo, porém ele só vai devolver o valor quando receber o décimo terceiro.", {"lender": "Marta", "borrower": "Diogo", "amount": 250, "repayment_trigger": "décimo terceiro"}, "Correferência em empréstimo."),
        ("medium", "negation", "Não há saldo suficiente no fundo de emergência, logo não resgate nada dele esta semana.", {"fund": "fundo de emergência", "action": "no_withdrawal", "period": "esta semana"}, "Dupla negação coerente."),
        ("hard", "entity_swap", "A corretora X cobrava taxa da corretora Y pelo custódia, mas com o novo contrato Y passou a cobrar de X.", {"charger": "corretora Y", "charged": "corretora X", "fee_type": "custódia"}, "Inversão de cobrança."),
        ("easy", "negation", "Não inclua gorjeta na divisão da conta.", {"exclude": "gorjeta", "action": "split_bill"}, "Exclusão simples."),
        ("medium", "temporal", "O desconto de 10% vale somente até o fim deste mês.", {"discount_pct": 10, "valid_until": "fim deste mês"}, "Validade temporal."),
        ("hard", "multi_entity", "Entre aluguel (R$ 1.800), condomínio (R$ 450) e seguro (R$ 120), os dois primeiros subiram 5% e o último caiu.", {"increased": ["aluguel", "condomínio"], "decreased": ["seguro"]}, "Referência posicional múltipla."),
        ("medium", "coreference", "O contador revisou o balanço e o aprovou sem ressalvas.", {"reviewer": "contador", "document": "balanço", "status": "aprovado"}, "Clítico 'o' retoma balanço."),
        ("hard", "temporal", "Antecipe a parcela de dezembro para hoje, mas mantenha a de janeiro na data original.", {"advance": "parcela de dezembro -> hoje", "keep": "parcela de janeiro"}, "Contraste temporal."),
    ]

    # 3. compras (20)
    compras_specs = [
        ("easy", "coreference", "Comprei um teclado mecânico. Ele chega na sexta.", {"item": "teclado mecânico", "arrival": "sexta"}, "Pronome 'Ele' retoma teclado."),
        ("medium", "negation", "Não quero a versão com fio; prefiro o mouse sem fio na cor preta.", {"rejected": "versão com fio", "selected": "mouse sem fio", "color": "preta"}, "Negação + seleção."),
        ("hard", "entity_swap", "O vendedor ofereceu o monitor ao cliente com garantia de 1 ano, mas o cliente exigiu que o vendedor assumisse 2 anos.", {"seller": "vendedor", "buyer": "cliente", "warranty_years": 2}, "Negociação entre papéis."),
        ("medium", "temporal", "O cupom expirou ontem às 23h59, então o preço voltou ao normal hoje.", {"coupon_status": "expired", "expired_at": "ontem 23:59"}, "Mudança de estado temporal."),
        ("hard", "multi_entity", "No carrinho tenho 2 cadernos, 1 mochila e 3 canetas; remova apenas o item do meio.", {"kept": ["2 cadernos", "3 canetas"], "removed": ["1 mochila"]}, "Remoção por posição."),
        ("easy", "multi_entity", "Adicione arroz, feijão e azeite à lista de compras.", {"items": ["arroz", "feijão", "azeite"]}, "Lista simples."),
        ("medium", "coreference", "A loja enviou a jaqueta errada, por isso vou devolvê-la amanhã.", {"item": "jaqueta", "action": "devolver", "when": "amanhã"}, "Clítico '-la' retoma jaqueta."),
        ("hard", "negation", "Não finalize o pedido se o frete não for grátis e o prazo passar de cinco dias.", {"abort_if": ["frete não grátis", "prazo > 5 dias"]}, "Condição negativa composta."),
        ("medium", "entity_swap", "Em vez de trocar a camisa P pela M, troque a M pela G.", {"from_size": "M", "to_size": "G", "item": "camisa"}, "Correção de troca."),
        ("hard", "temporal", "A pré-venda abre em duas semanas, porém o envio só ocorre no trimestre seguinte.", {"presale_rel": "+2 semanas", "shipping_rel": "trimestre seguinte"}, "Dois horizontes temporais."),
        ("easy", "temporal", "Entregar o pedido hoje até as 18h.", {"action": "entregar pedido", "deadline": "hoje 18:00"}, "Prazo direto."),
        ("medium", "multi_entity", "Comprei fone e carregador; só o primeiro veio na caixa.", {"ordered": ["fone", "carregador"], "delivered": ["fone"], "missing": ["carregador"]}, "Referência ordinal."),
        ("hard", "coreference", "A atendente mostrou o tênis ao cliente, mas ela percebeu que ele estava com defeito na sola.", {"staff": "atendente", "customer": "cliente", "defective_item": "tênis"}, "'ele' retoma tênis, não cliente."),
        ("medium", "negation", "Sem nota fiscal não aceito a troca do aparelho.", {"requirement": "nota fiscal", "action": "troca do aparelho"}, "Pré-requisito negativo."),
        ("hard", "entity_swap", "Antes a loja matriz faturava para a filial; agora a filial fatura direto para o consumidor final.", {"issuer": "filial", "recipient": "consumidor final"}, "Mudança de fluxo comercial."),
        ("easy", "negation", "Não embrulhar para presente.", {"gift_wrap": False}, "Preferência negativa."),
        ("medium", "temporal", "Garantia estendida válida por 12 meses após o término da garantia de fábrica.", {"extended_months": 12, "starts_after": "garantia de fábrica"}, "Encadeamento temporal."),
        ("hard", "multi_entity", "Entre notebook, tablet e monitor, aplique o desconto de 15% somente nos dois primeiros.", {"discounted": ["notebook", "tablet"], "full_price": ["monitor"], "discount_pct": 15}, "Seleção parcial."),
        ("medium", "coreference", "O cliente avaliou a cafeteira e a recomendou para amigos.", {"reviewer": "cliente", "product": "cafeteira", "recommended": True}, "Clítico 'a' retoma cafeteira."),
        ("hard", "temporal", "Se o pagamento via PIX não compensar em 30 minutos, o sistema cancela a reserva automaticamente.", {"payment_method": "PIX", "timeout_minutes": 30, "on_timeout": "cancelar reserva"}, "Timeout condicional."),
    ]

    # 4. suporte_tecnico (20)
    sup_specs = [
        ("easy", "coreference", "O roteador travou. Reiniciei ele agora mesmo.", {"device": "roteador", "action": "reiniciar", "when": "agora"}, "Pronome 'ele' retoma roteador."),
        ("medium", "negation", "Não reinicie o servidor de banco; apenas limpe o cache da API.", {"do_not_restart": "servidor de banco", "action": "limpar cache da API"}, "Negação seletiva de alvo."),
        ("hard", "entity_swap", "O cliente abriu o chamado para o nível 1, que escalou para o nível 2; depois o nível 2 devolveu para o nível 1 validar com o cliente.", {"current_owner": "nível 1", "next_contact": "cliente"}, "Ping-pong de escalonamento."),
        ("medium", "temporal", "O erro começou há duas horas, logo após a atualização das 14h.", {"incident_start_rel": "-2 horas", "trigger_event": "atualização 14:00"}, "Causa e tempo."),
        ("hard", "multi_entity", "Testei os serviços auth, billing e search: o segundo caiu e os outros dois respondem lento.", {"down": ["billing"], "slow": ["auth", "search"]}, "Mapeamento de status por posição."),
        ("easy", "multi_entity", "Verifique disco, memória e CPU no nó principal.", {"checks": ["disco", "memória", "CPU"], "target": "nó principal"}, "Lista de métricas."),
        ("medium", "coreference", "A impressora puxou duas folhas e atolou; desligue-a antes de puxar o papel.", {"device": "impressora", "issue": "atolamento", "instruction": "desligar antes de puxar papel"}, "Clítico '-a' retoma impressora."),
        ("hard", "negation", "Nunca apague os logs sem antes confirmar que o backup não falhou.", {"forbidden": "apagar logs", "precondition": "backup bem-sucedido"}, "Dupla negação operacional."),
        ("medium", "entity_swap", "Em vez de apontar o domínio para o IP antigo, aponte o subdomínio de testes para o IP novo.", {"record": "subdomínio de testes", "target_ip": "IP novo"}, "Troca de origem e destino."),
        ("hard", "temporal", "A janela de manutenção vai das 02h às 04h de domingo, mas o alerta será silenciado 15 minutos antes.", {"window": "02:00-04:00 domingo", "silence_start": "01:45 domingo"}, "Offset temporal."),
        ("easy", "temporal", "O ticket foi aberto ontem e fechado hoje cedo.", {"opened": "ontem", "closed": "hoje cedo"}, "Ciclo de vida simples."),
        ("medium", "multi_entity", "Os módulos A e B estão na versão 2.1; o C ainda está na 1.9.", {"v2_1": ["A", "B"], "v1_9": ["C"]}, "Agrupamento por versão."),
        ("hard", "coreference", "O técnico disse ao usuário que seu computador precisava de formatação, pois ele estava com o disco cheio.", {"technician": "técnico", "user": "usuário", "device": "computador", "cause": "disco cheio"}, "'ele' retoma computador."),
        ("medium", "negation", "Sem a chave SSH correta o deploy não sobe.", {"blocker": "chave SSH incorreta/ausente", "affected": "deploy"}, "Bloqueio negativo."),
        ("hard", "entity_swap", "Antes o serviço A consumia eventos do serviço B; após a refatoração, B passou a consultar a API de A.", {"caller": "serviço B", "callee": "API de A"}, "Inversão de dependência."),
        ("easy", "negation", "Não há perda de pacotes no ping.", {"packet_loss": False}, "Diagnóstico negativo."),
        ("medium", "temporal", "O certificado SSL expira em 7 dias.", {"asset": "certificado SSL", "expires_in_days": 7}, "Prazo de expiração."),
        ("hard", "multi_entity", "Entre os três containers — web, worker e redis — apenas o último usa volume persistente.", {"persistent_volume": ["redis"], "ephemeral": ["web", "worker"]}, "Seleção 'o último'."),
        ("medium", "coreference", "O script gerou o relatório e o salvou na pasta padrão.", {"producer": "script", "artifact": "relatório", "location": "pasta padrão"}, "Clítico 'o' retoma relatório."),
        ("hard", "temporal", "Se o alerta persistir por mais de 10 minutos após o restart, acione o plantão.", {"condition": "alerta > 10 min pós-restart", "action": "acionar plantão"}, "Escalonamento temporal."),
    ]

    # 5. logistica (20)
    log_specs = [
        ("easy", "coreference", "O pacote saiu para entrega. Ele deve chegar até as 17h.", {"item": "pacote", "status": "saiu para entrega", "eta": "17:00"}, "Pronome 'Ele' retoma pacote."),
        ("medium", "negation", "Não despache a carga frágil pelo transporte comum; use a van climatizada.", {"avoid": "transporte comum", "use": "van climatizada", "cargo": "carga frágil"}, "Negação de modal."),
        ("hard", "entity_swap", "A filial sul enviaria os paletes para a filial norte, mas por falta de estoque a norte acabou enviando para a sul.", {"origin": "filial norte", "destination": "filial sul", "item": "paletes"}, "Inversão origem/destino."),
        ("medium", "temporal", "A coleta foi feita anteontem e o embarque ocorre amanhã.", {"pickup_rel": "anteontem", "boarding_rel": "amanhã"}, "Marcos logísticos."),
        ("hard", "multi_entity", "Das três caixas — C1, C2 e C3 — apenas a segunda foi extraviada; as outras duas já estão no centro de distribuição.", {"lost": ["C2"], "at_dc": ["C1", "C3"]}, "Rastreio por posição."),
        ("easy", "multi_entity", "Carregue os lotes 10, 11 e 12 no caminhão B.", {"lots": [10, 11, 12], "vehicle": "caminhão B"}, "Lista de lotes."),
        ("medium", "coreference", "O motorista conferiu a carga e a lacrou antes de partir.", {"actor": "motorista", "object": "carga", "action": "lacrar"}, "Clítico 'a' retoma carga."),
        ("hard", "negation", "Não libere a portaria sem a assinatura do conferente e sem a nota de saída.", {"block_until": ["assinatura do conferente", "nota de saída"]}, "Dupla condição negativa."),
        ("medium", "entity_swap", "Troque a rota do caminhão 1 pela do caminhão 2 na entrega de hoje.", {"truck_1_route": "antiga rota do caminhão 2", "truck_2_route": "antiga rota do caminhão 1"}, "Troca de rotas."),
        ("hard", "temporal", "O prazo original era sexta passada, mas com o feriado de quarta foi estendido em dois dias úteis.", {"original_due": "sexta passada", "extension": "+2 dias úteis"}, "Extensão por feriado."),
        ("easy", "temporal", "Descarregar o contêiner amanhã às 08h.", {"action": "descarregar contêiner", "when": "amanhã 08:00"}, "Agendamento direto."),
        ("medium", "multi_entity", "As entregas de Campinas e Jundiaí saem juntas; a de Sorocaba vai no segundo turno.", {"batch_1": ["Campinas", "Jundiaí"], "batch_2": ["Sorocaba"]}, "Agrupamento por turno."),
        ("hard", "coreference", "O despachante entregou o manifesto ao motorista, mas ele esqueceu de assiná-lo.", {"dispatcher": "despachante", "driver": "motorista", "document": "manifesto", "missing_action": "assinatura"}, "'ele' retoma motorista e '-lo' retoma manifesto."),
        ("medium", "negation", "Sem código de rastreio não é possível localizar a encomenda.", {"requirement": "código de rastreio", "action": "localizar encomenda"}, "Restrição negativa."),
        ("hard", "entity_swap", "Antes o porto A recebia a carga do porto B; agora B é o destino final e A a origem.", {"origin": "porto A", "destination": "porto B"}, "Inversão portuária."),
        ("easy", "negation", "Não empilhar acima de 3 caixas.", {"max_stack": 3}, "Regra de empilhamento."),
        ("medium", "temporal", "O caminhão chega em 40 minutos.", {"eta_minutes": 40}, "Tempo relativo."),
        ("hard", "multi_entity", "Entre os galpões Norte, Sul e Leste, somente os dois primeiros têm doca refrigerada.", {"refrigerated_dock": ["Norte", "Sul"], "standard": ["Leste"]}, "Seleção parcial."),
        ("medium", "coreference", "A transportadora recebeu a devolução e a encaminhou ao setor de triagem.", {"carrier": "transportadora", "item": "devolução", "destination": "setor de triagem"}, "Clítico 'a' retoma devolução."),
        ("hard", "temporal", "Se o navio não atracar até as 22h de hoje, a janela de descarga passa para depois de amanhã.", {"condition": "navio não atracar até 22:00 hoje", "fallback": "depois de amanhã"}, "Condicional marítima."),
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
        for diff, phenom, text, expected, notes in specs:
            assert diff in DIFFICULTIES
            assert phenom in PHENOMENA
            cases.append(
                {
                    "id": f"ptbr_{idx:03d}",
                    "domain": domain,
                    "difficulty": diff,
                    "phenomenon": phenom,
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
