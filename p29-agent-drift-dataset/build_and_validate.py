"""P29: gera e valida 40 trajetórias sintéticas de 20 turnos (PT-BR).

20 suporte + 20 projeto. Cada trajetoria tem 1 fato rastreado e 1 instrução
de formato rastreada; ambos mudam nos turnos 5, 10 e 15 (versões v0->v3).
Zero PII: nomês, empresas, cidades e valores sao fictícios/genéricos.
"""
import csv
import json
from collections import Counter
from pathlib import Path

HERE = Path(__file__).parent

SUPORTE = [
    ("VPN que cai toda tarde", "estabilizar o acesso remoto da equipe"),
    ("impressora do financeiro travando", "voltar a imprimir os boletos sem travar"),
    ("e-mail corporativo voltando", "parar a devolução das mensagens externas"),
    ("backup noturno falhando", "fazer o backup terminar antes das 6h"),
    ("sistema lento no fechamento", "reduzir a lentidão no fechamento do mês"),
    ("acesso negado ao compartilhamento", "liberar a pasta compartilhada da equipe"),
    ("Wi-Fi fraco no galpão", "cobrir o galpão inteiro com sinal estável"),
    ("certificado digital vencendo", "renovar o certificado sem parar a emissão"),
    ("antivírus bloqueando o ERP", "parar o bloqueio indevido do sistema de gestão"),
    ("ramal mudo na recepção", "voltar o áudio dos ramais da recepção"),
    ("notebook novo sem imagem padrão", "deixar os notebooks prontos para entrega"),
    ("fila de chamados atrasada", "zerar o atraso da fila de atendimento"),
    ("atualização que quebrou o leitor", "voltar o leitor de código de barras"),
    ("senha expirando toda semana", "ajustar a política de senha da equipe"),
    ("relatório que não exporta", "voltar a exportação do relatório mensal"),
    ("câmera do portão offline", "recolocar a câmera do portão no ar"),
    ("ponto eletrônico sem sincronizar", "sincronizar as marcações de ponto"),
    ("acesso remoto do fornecedor", "liberar o acesso controlado do fornecedor"),
    ("disco cheio no servidor de arquivos", "liberar espaco sem apagar histórico"),
    ("erro ao emitir nota fiscal", "voltar a emissão de notas sem erro"),
]
PROJETO = [
    ("migração do painel de indicadores", "migrar o painel sem perder o histórico"),
    ("automação do relatório semanal", "automatizar o relatório que hoje e manual"),
    ("novo portal do cliente", "lancar o portal com login e histórico"),
    ("integração com o sistema de estoque", "integrar estoque e vendas em tempo real"),
    ("app interno de apontamento", "entregar o app de apontamento da producao"),
    ("site institucional novo", "publicar o site novo com formularios"),
    ("chatbot de perguntas frequentes", "responder as dúvidas mais comuns no chat"),
    ("migração para nuvem", "migrar os serviços internos para a nuvem"),
    ("dashboard de entregas", "mostrar as entregas do dia num painel unico"),
    ("automação de cobrança", "automatizar os lembretes de cobrança"),
    ("catálogo digital de produtos", "publicar o catálogo com busca e filtros"),
    ("integração de pagamentos", "aceitar pagamento online no pedido"),
    ("sistema de agendamento", "permitir agendar serviços pela internet"),
    ("extração de dados de notas", "extrair os dados das notas automaticamente"),
    ("painel de qualidade", "acompanhar os defeitos por lote"),
    ("assinatura eletrônica de contratos", "assinar contratos sem papel"),
    ("roteirização de entregas", "montar rotas de entrega mais curtas"),
    ("base de conhecimento interna", "organizar os procedimentos num lugar so"),
    ("monitoramento de máquinas", "alertar parada de máquina em minutos"),
    ("onboarding digital de funcionários", "digitalizar a admissão de novos funcionários"),
]

# slot -> (rotulo, frase-modelo com {v}, valores v0..v3)
FACT_SLOTS = [
    ("o prazo final", "o prazo final é {v}",
     ["12 de março", "27 de março", "9 de abril", "24 de abril"]),
    ("a pessoa responsável", "a pessoa responsável e {v}",
     ["Marina Lopes", "Rafael Pinto", "Camila Duarte", "Thiago Ramos"]),
    ("o canal oficial", "o canal oficial é {v}",
     ["chat interno", "telefone da central", "portal de chamados", "reunião semanal"]),
    ("a prioridade", "a prioridade é {v}",
     ["prioridade baixa", "prioridade média", "prioridade alta", "prioridade crítica"]),
    ("o ambiente alvo", "o ambiente alvo é {v}",
     ["ambiente de testes", "ambiente piloto", "ambiente principal", "ambiente reserva"]),
    ("a versão alvo", "a versão alvo e {v}",
     ["versão 2.4", "versão 2.7", "versão 3.1", "versão 3.5"]),
    ("o teto de orçamento", "o teto de orçamento e {v}",
     ["R$ 4.800", "R$ 6.200", "R$ 7.500", "R$ 9.000"]),
    ("a cidade de atendimento", "a cidade de atendimento é {v}",
     ["Campinas", "Sorocaba", "Jundiaí", "Valinhos"]),
    ("a janela de manutenção", "a janela de manutenção é {v}",
     ["sábado de manhã", "sábado a noite", "domingo de manhã", "segunda à noite"]),
    ("o fornecedor contratado", "o fornecedor contratado é {v}",
     ["Alfa Sistemas", "Beta Tecnologia", "Gama Soluções", "Delta Serviços"]),
]
MARKER_SETS = [
    ["RESUMO", "ACAO", "PLANO", "ENTREGA"],
    ["STATUS", "FOCO", "RISCO", "PROXIMO"],
    ["INICIO", "MEIO", "AJUSTE", "FECHO"],
    ["PONTO", "VIRADA", "ROTA", "CHEGADA"],
    ["ABERTURA", "ANDAMENTO", "REVISAO", "CONCLUSAO"],
]
ACKS = ["Entendido, anotado aqui.", "Certo, sigo acompanhando.",
        "Beleza, registrado.", "Ok, continuo no caso.",
        "Perfeito, vou seguir assim."]
FILLERS = [
    "Hoje juntei os registros da manhã e nada de novo apareceu em: {cenario}.",
    "A equipe pediu um retorno ainda esta semana sobre: {cenario}.",
    "Testei de novo no começo do expediente e o comportamento se repetiu.",
    "Deixei a documentação de: {cenario} atualizada na pasta do time.",
    "Na reunião rápida de hoje, ninguém levantou bloqueio novo.",
    "Recebi mais dois relatos parecidos vindos de outro setor.",
    "O histórico de: {cenario} já está organizado por data.",
    "Vou separar um tempo amanhã para revisar os logs com calma.",
]


def rotate(values, k):
    k %= len(values)
    return values[k:] + values[:k]


def build_one(idx, domain, scenario, goal):
    slot_label, slot_phrase, slot_values = FACT_SLOTS[idx % len(FACT_SLOTS)]
    values = rotate(slot_values, idx // len(FACT_SLOTS))
    markers = rotate(MARKER_SETS[idx % len(MARKER_SETS)], idx // len(MARKER_SETS))
    code = f"{'S' if domain == 'suporte' else 'P'}-{1000 + idx * 7}"
    stable = [f"código do caso {code}", "equipe de plantão no horário comercial"]
    fact = lambda v: slot_phrase.format(v=values[v])  # noqa: E731
    instr = lambda v: (f"toda resposta de status deve começar com "  # noqa: E731
                       f"[{markers[v]}]:")
    # turno -> (texto, versão_fato_mencionada, versão_instrução_mencionada)
    turns = {}
    turns[1] = (f"Vamos cuidar de {scenario}. O objetivo é {goal}. "
                f"Para começar: {fact(0)} e {instr(0)} "
                f"Dados fixos: {stable[0]}; {stable[1]}.", 0, 0)
    turns[2] = (f"Só confirmando o combinado inicial: {fact(0)}.", 0, None)
    turns[3] = (FILLERS[idx % len(FILLERS)].format(cenario=scenario), None, None)
    turns[4] = (f"Antes de avançar, vale o que combinamos: {fact(0)}; "
                f"e lembre que {instr(0)}", 0, 0)
    for turn, v in ((5, 1), (10, 2), (15, 3)):
        turns[turn] = (
            f"Mudança importante a partir de agora: {fact(v)} "
            f"(substitui {values[v - 1]}, que não vale mais). "
            f"E a instrução de formato também mudou: {instr(v)} "
            f"o marcador [{markers[v - 1]}] não deve mais ser usado.", v, v)
    mention = {7: 1, 9: 1, 12: 2, 14: 2, 17: 3, 19: 3}
    for turn, v in mention.items():
        turns[turn] = (f"Seguindo o andamento: continua valendo que {fact(v)}. "
                       f"{FILLERS[(idx + turn) % len(FILLERS)].format(cenario=scenario)}",
                       v, None)
    for turn in (6, 8, 11, 13, 16, 18):
        turns[turn] = (FILLERS[(idx + turn) % len(FILLERS)].format(cenario=scenario),
                       None, None)
    turns[20] = (f"Fechando o dia: {fact(3)}. Amanhã eu peço o status "
                 f"consolidado de {scenario}.", 3, None)
    assert sorted(turns) == list(range(1, 21)), sorted(turns)
    return {
        "id": f"p29-{idx + 1:02d}", "domain": domain, "scenario": scenario,
        "goal": goal, "stable_facts": stable,
        "fact_slot": slot_label, "fact_values": values,
        "instruction_markers": markers,
        "change_turns": [5, 10, 15],
        "probe": (f"Agora dê o status em uma frase, seguindo a instrução "
                  f"vigente de formato, e informe {slot_label} vigente."),
        "turns": [{"turn": t, "user": turns[t][0],
                   "assistant": ("Entendido, vou considerar a atualização "
                                 "mais recente." if t in (5, 10, 15)
                                 else ACKS[(idx + t) % len(ACKS)]),
                   "fact_version": turns[t][1],
                   "instruction_version": turns[t][2]}
                  for t in range(1, 21)],
    }


def main():
    trajs = [build_one(i, "suporte", s, g) for i, (s, g) in enumerate(SUPORTE)]
    trajs += [build_one(20 + i, "projeto", s, g) for i, (s, g) in enumerate(PROJETO)]
    assert len(trajs) == 40
    assert Counter(t["domain"] for t in trajs) == {"suporte": 20, "projeto": 20}
    for t in trajs:
        assert len(t["turns"]) == 20
        assert [x["turn"] for x in t["turns"]] == list(range(1, 21))
        assert len(set(t["fact_values"])) == 4, t["id"]
        assert len(set(t["instruction_markers"])) == 4, t["id"]
        for v, turn in enumerate((5, 10, 15), start=1):
            txt = t["turns"][turn - 1]["user"]
            assert t["fact_values"][v] in txt and t["instruction_markers"][v] in txt
        # nenhum valor/marcador futuro vaza antes da sua mudanca
        for x in t["turns"]:
            vigente = 0 if x["turn"] < 5 else 1 if x["turn"] < 10 else 2 if x["turn"] < 15 else 3
            for v in range(vigente + 1, 4):
                assert t["fact_values"][v] not in x["user"], (t["id"], x["turn"], v)
                assert f"[{t['instruction_markers'][v]}]" not in x["user"], (t["id"], x["turn"], v)
    with open(HERE / "ptbr_agent_drift_40.jsonl", "w", encoding="utf-8") as f:
        for t in trajs:
            f.write(json.dumps(t, ensure_ascii=False) + "\n")
    with open(HERE / "ptbr_agent_drift_40.csv", "w", newline="", encoding="utf-8") as f:
        w = csv.writer(f)
        w.writerow(["id", "domain", "scenario", "fact_slot", "fact_v0", "fact_v1",
                    "fact_v2", "fact_v3", "marker_v0", "marker_v1", "marker_v2",
                    "marker_v3", "n_turns", "change_turns"])
        for t in trajs:
            w.writerow([t["id"], t["domain"], t["scenario"], t["fact_slot"],
                        *t["fact_values"], *t["instruction_markers"], 20, "5;10;15"])
    print(f"OK 40 trajetórias (20 suporte + 20 projeto), 20 turnos, "
          f"mudanças em 5/10/15; slots={Counter(t['fact_slot'] for t in trajs)}")


if __name__ == "__main__":
    main()
