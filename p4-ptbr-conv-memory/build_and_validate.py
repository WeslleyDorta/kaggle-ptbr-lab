"""Gera e valida o dataset sintético P4 de memória conversacional em PT-BR."""

from __future__ import annotations

import csv
import json
import re
from datetime import datetime, timedelta, timezone
from pathlib import Path

from metrics import is_fact_valid_at, parse_iso_aware

OUT_DIR = Path(__file__).parent / "data"
JSONL_PATH = OUT_DIR / "conv_memory_ptbr.jsonl"
CSV_PATH = OUT_DIR / "conv_memory_ptbr.csv"

PII_PATTERNS = [
    re.compile(r"\b\d{3}\.\d{3}\.\d{3}-\d{2}\b"),  # CPF
    re.compile(r"\b\d{2}\.\d{3}\.\d{3}/\d{4}-\d{2}\b"),  # CNPJ
    re.compile(r"[a-zA-Z0-9_.+-]+@[a-zA-Z0-9-]+\.[a-zA-Z0-9-.]+"),  # email
    re.compile(r"\b(?:\+55\s?)?\(?\d{2}\)?\s?9?\d{4}-\d{4}\b"),  # telefone
    re.compile(r"\b(?:sk-|ghp_|AIza|AKIA)[A-Za-z0-9_-]{10,}\b"),  # tokens
]

CATEGORIES = (
    "fact_revision",
    "contradiction",
    "coreference",
    "multi_hop",
    "temporal_historical",
)

HISTORICAL_MARKERS = (
    "antes ",
    "anteriormente",
    "originalmente",
    "na época",
    "inicialmente",
    "em ",
    "no dia ",
)

_TZ_BRT = timezone(timedelta(hours=-3))


def _seed_dialogues() -> list[dict]:
    """4 diálogos-semente curados manualmente com cobertura completa das 5 categorias."""
    return [
        {
            "dialogue_id": "dlg_infra_01",
            "domain": "infra_ficticia",
            "turns": [
                {
                    "turn_id": "t1",
                    "timestamp": "2026-03-01T09:00:00-03:00",
                    "speaker": "user",
                    "text_ptbr": "Subi o serviço de métricas da oficina na porta 9100 do servidor Polaris.",
                    "facts": [
                        {
                            "fact_id": "f_infra_1",
                            "entity": "servico_metricas",
                            "attribute": "porta_e_host",
                            "value": "porta 9100 no servidor Polaris",
                            "valid_from": "2026-03-01T09:00:00-03:00",
                            "valid_to": "2026-03-02T14:00:00-03:00",
                            "supersedes": None,
                        }
                    ],
                },
                {
                    "turn_id": "t2",
                    "timestamp": "2026-03-01T09:05:00-03:00",
                    "speaker": "assistant",
                    "text_ptbr": "Anotado. O serviço de métricas está no Polaris, porta 9100.",
                    "facts": [],
                },
                {
                    "turn_id": "t3",
                    "timestamp": "2026-03-02T14:00:00-03:00",
                    "speaker": "user",
                    "text_ptbr": "Deu conflito lá naquela porta. Mudei ele para a porta 9105, mas mantive no mesmo servidor.",
                    "facts": [
                        {
                            "fact_id": "f_infra_2",
                            "entity": "servico_metricas",
                            "attribute": "porta_e_host",
                            "value": "porta 9105 no servidor Polaris",
                            "valid_from": "2026-03-02T14:00:00-03:00",
                            "valid_to": None,
                            "supersedes": "f_infra_1",
                        }
                    ],
                },
                {
                    "turn_id": "t4",
                    "timestamp": "2026-03-03T10:00:00-03:00",
                    "speaker": "user",
                    "text_ptbr": "O painel do Polaris lê os dados desse serviço usando o usuário leitor_grafana.",
                    "facts": [
                        {
                            "fact_id": "f_infra_3",
                            "entity": "painel_polaris",
                            "attribute": "usuario_leitura",
                            "value": "leitor_grafana",
                            "valid_from": "2026-03-03T10:00:00-03:00",
                            "valid_to": None,
                            "supersedes": None,
                        }
                    ],
                },
                {
                    "turn_id": "t5",
                    "timestamp": "2026-03-04T11:30:00-03:00",
                    "speaker": "user",
                    "text_ptbr": "Aliás, ontem falei que o backup do Polaris rodava às 02h, mas na verdade ele roda às 03h30.",
                    "facts": [
                        {
                            "fact_id": "f_infra_4",
                            "entity": "backup_polaris",
                            "attribute": "horario",
                            "value": "03h30",
                            "valid_from": "2026-03-04T11:30:00-03:00",
                            "valid_to": None,
                            "supersedes": None,
                        }
                    ],
                },
                {
                    "turn_id": "t6",
                    "timestamp": "2026-03-04T12:00:00-03:00",
                    "speaker": "user",
                    "text_ptbr": "O servidor reserva Vega continua na porta 9200 apenas para testes internos.",
                    "facts": [
                        {
                            "fact_id": "f_infra_5",
                            "entity": "servico_vega",
                            "attribute": "porta_e_host",
                            "value": "porta 9200 no servidor Vega",
                            "valid_from": "2026-03-04T12:00:00-03:00",
                            "valid_to": None,
                            "supersedes": None,
                        }
                    ],
                },
            ],
            "queries": [
                {
                    "query_id": "q_infra_1",
                    "category": "fact_revision",
                    "question_ptbr": "Qual é a porta atual do serviço de métricas?",
                    "reference_time": "2026-03-05T08:00:00-03:00",
                    "expected_answer": "porta 9105 no servidor Polaris",
                    "evidence_fact_ids": ["f_infra_2"],
                    "evidence_turn_ids": ["t3"],
                },
                {
                    "query_id": "q_infra_2",
                    "category": "coreference",
                    "question_ptbr": "Em qual servidor ficou o serviço de métricas após a mudança de porta?",
                    "reference_time": "2026-03-05T08:00:00-03:00",
                    "expected_answer": "porta 9105 no servidor Polaris",
                    "evidence_fact_ids": ["f_infra_2"],
                    "evidence_turn_ids": ["t3"],
                },
                {
                    "query_id": "q_infra_3",
                    "category": "contradiction",
                    "question_ptbr": "Qual é o horário real do backup do Polaris?",
                    "reference_time": "2026-03-05T08:00:00-03:00",
                    "expected_answer": "03h30",
                    "evidence_fact_ids": ["f_infra_4"],
                    "evidence_turn_ids": ["t5"],
                },
                {
                    "query_id": "q_infra_4",
                    "category": "multi_hop",
                    "question_ptbr": "Com qual usuário o painel lê o serviço de métricas e em qual porta?",
                    "reference_time": "2026-03-05T08:00:00-03:00",
                    "expected_answer": "leitor_grafana na porta 9105",
                    "evidence_fact_ids": ["f_infra_2", "f_infra_3"],
                    "evidence_turn_ids": ["t3", "t4"],
                },
                {
                    "query_id": "q_infra_5",
                    "category": "temporal_historical",
                    "question_ptbr": "Antes da mudança de porta, em qual porta o serviço de métricas rodava em 01/03/2026?",
                    "reference_time": "2026-03-01T12:00:00-03:00",
                    "expected_answer": "porta 9100 no servidor Polaris",
                    "evidence_fact_ids": ["f_infra_1"],
                    "evidence_turn_ids": ["t1"],
                },
            ],
        },
        {
            "dialogue_id": "dlg_audio_02",
            "domain": "estudio_audio",
            "turns": [
                {
                    "turn_id": "t1",
                    "timestamp": "2026-04-10T18:00:00-03:00",
                    "speaker": "user",
                    "text_ptbr": "Para o ensaio de sábado, a bateria vai usar o microfone D112 no bumbo.",
                    "facts": [
                        {
                            "fact_id": "f_audio_1",
                            "entity": "bumbo_bateria",
                            "attribute": "microfone",
                            "value": "D112",
                            "valid_from": "2026-04-10T18:00:00-03:00",
                            "valid_to": "2026-04-11T10:00:00-03:00",
                            "supersedes": None,
                        }
                    ],
                },
                {
                    "turn_id": "t2",
                    "timestamp": "2026-04-10T18:05:00-03:00",
                    "speaker": "user",
                    "text_ptbr": "A mesa digital da sala B é uma XR18 e ela está ligada no roteador Estúdio_5G.",
                    "facts": [
                        {
                            "fact_id": "f_audio_2",
                            "entity": "mesa_sala_b",
                            "attribute": "modelo_e_rede",
                            "value": "XR18 no roteador Estúdio_5G",
                            "valid_from": "2026-04-10T18:05:00-03:00",
                            "valid_to": None,
                            "supersedes": None,
                        }
                    ],
                },
                {
                    "turn_id": "t3",
                    "timestamp": "2026-04-11T10:00:00-03:00",
                    "speaker": "user",
                    "text_ptbr": "Troquei o microfone do bumbo para um Beta 52A porque o anterior estava chiando.",
                    "facts": [
                        {
                            "fact_id": "f_audio_3",
                            "entity": "bumbo_bateria",
                            "attribute": "microfone",
                            "value": "Beta 52A",
                            "valid_from": "2026-04-11T10:00:00-03:00",
                            "valid_to": None,
                            "supersedes": "f_audio_1",
                        }
                    ],
                },
                {
                    "turn_id": "t4",
                    "timestamp": "2026-04-11T15:00:00-03:00",
                    "speaker": "user",
                    "text_ptbr": "A gravação multipista vai sair direto dela para o notebook da técnica.",
                    "facts": [
                        {
                            "fact_id": "f_audio_4",
                            "entity": "gravacao_multipista",
                            "attribute": "destino",
                            "value": "notebook da técnica via XR18",
                            "valid_from": "2026-04-11T15:00:00-03:00",
                            "valid_to": None,
                            "supersedes": None,
                        }
                    ],
                },
                {
                    "turn_id": "t5",
                    "timestamp": "2026-04-11T16:00:00-03:00",
                    "speaker": "user",
                    "text_ptbr": "Não vamos usar cabo no retorno de palco; o monitoramento será pelo transmissor IEM_B.",
                    "facts": [
                        {
                            "fact_id": "f_audio_5",
                            "entity": "retorno_palco",
                            "attribute": "sistema",
                            "value": "transmissor IEM_B (sem cabo)",
                            "valid_from": "2026-04-11T16:00:00-03:00",
                            "valid_to": None,
                            "supersedes": None,
                        }
                    ],
                },
            ],
            "queries": [
                {
                    "query_id": "q_audio_1",
                    "category": "fact_revision",
                    "question_ptbr": "Qual microfone está no bumbo da bateria agora?",
                    "reference_time": "2026-04-12T09:00:00-03:00",
                    "expected_answer": "Beta 52A",
                    "evidence_fact_ids": ["f_audio_3"],
                    "evidence_turn_ids": ["t3"],
                },
                {
                    "query_id": "q_audio_2",
                    "category": "coreference",
                    "question_ptbr": "De qual equipamento sai a gravação multipista para o notebook?",
                    "reference_time": "2026-04-12T09:00:00-03:00",
                    "expected_answer": "XR18",
                    "evidence_fact_ids": ["f_audio_2", "f_audio_4"],
                    "evidence_turn_ids": ["t2", "t4"],
                },
                {
                    "query_id": "q_audio_3",
                    "category": "multi_hop",
                    "question_ptbr": "Em qual rede está a mesa usada na gravação multipista?",
                    "reference_time": "2026-04-12T09:00:00-03:00",
                    "expected_answer": "Estúdio_5G",
                    "evidence_fact_ids": ["f_audio_2", "f_audio_4"],
                    "evidence_turn_ids": ["t2", "t4"],
                },
                {
                    "query_id": "q_audio_4",
                    "category": "contradiction",
                    "question_ptbr": "O retorno de palco vai usar cabo ou qual sistema?",
                    "reference_time": "2026-04-12T09:00:00-03:00",
                    "expected_answer": "transmissor IEM_B (sem cabo)",
                    "evidence_fact_ids": ["f_audio_5"],
                    "evidence_turn_ids": ["t5"],
                },
                {
                    "query_id": "q_audio_5",
                    "category": "temporal_historical",
                    "question_ptbr": "Antes da troca, qual microfone estava previsto no bumbo em 10/04/2026?",
                    "reference_time": "2026-04-10T20:00:00-03:00",
                    "expected_answer": "D112",
                    "evidence_fact_ids": ["f_audio_1"],
                    "evidence_turn_ids": ["t1"],
                },
            ],
        },
        {
            "dialogue_id": "dlg_fin_03",
            "domain": "financas_ficticias",
            "turns": [
                {
                    "turn_id": "t1",
                    "timestamp": "2026-05-01T10:00:00-03:00",
                    "speaker": "user",
                    "text_ptbr": "Defini o teto mensal da categoria mercado em R$ 1.200.",
                    "facts": [
                        {
                            "fact_id": "f_fin_1",
                            "entity": "orcamento_mercado",
                            "attribute": "teto_mensal",
                            "value": "R$ 1.200",
                            "valid_from": "2026-05-01T10:00:00-03:00",
                            "valid_to": "2026-05-15T12:00:00-03:00",
                            "supersedes": None,
                        }
                    ],
                },
                {
                    "turn_id": "t2",
                    "timestamp": "2026-05-02T11:00:00-03:00",
                    "speaker": "user",
                    "text_ptbr": "A conta de energia vence todo dia 12 e está no débito automático do Banco Norte.",
                    "facts": [
                        {
                            "fact_id": "f_fin_2",
                            "entity": "conta_energia",
                            "attribute": "vencimento_e_banco",
                            "value": "dia 12 no Banco Norte",
                            "valid_from": "2026-05-02T11:00:00-03:00",
                            "valid_to": None,
                            "supersedes": None,
                        }
                    ],
                },
                {
                    "turn_id": "t3",
                    "timestamp": "2026-05-15T12:00:00-03:00",
                    "speaker": "user",
                    "text_ptbr": "Reajustei o teto de mercado para R$ 1.450 neste mês.",
                    "facts": [
                        {
                            "fact_id": "f_fin_3",
                            "entity": "orcamento_mercado",
                            "attribute": "teto_mensal",
                            "value": "R$ 1.450",
                            "valid_from": "2026-05-15T12:00:00-03:00",
                            "valid_to": None,
                            "supersedes": "f_fin_1",
                        }
                    ],
                },
                {
                    "turn_id": "t4",
                    "timestamp": "2026-05-16T09:30:00-03:00",
                    "speaker": "user",
                    "text_ptbr": "Não pague a fatura de internet pelo Banco Norte; ela fica no cartão virtual.",
                    "facts": [
                        {
                            "fact_id": "f_fin_4",
                            "entity": "fatura_internet",
                            "attribute": "meio_pagamento",
                            "value": "cartão virtual (não Banco Norte)",
                            "valid_from": "2026-05-16T09:30:00-03:00",
                            "valid_to": None,
                            "supersedes": None,
                        }
                    ],
                },
                {
                    "turn_id": "t5",
                    "timestamp": "2026-05-17T10:00:00-03:00",
                    "speaker": "user",
                    "text_ptbr": "O saldo reservado para ela fica na conta poupança_energia.",
                    "facts": [
                        {
                            "fact_id": "f_fin_5",
                            "entity": "conta_energia",
                            "attribute": "origem_saldo",
                            "value": "conta poupança_energia",
                            "valid_from": "2026-05-17T10:00:00-03:00",
                            "valid_to": None,
                            "supersedes": None,
                        }
                    ],
                },
            ],
            "queries": [
                {
                    "query_id": "q_fin_1",
                    "category": "fact_revision",
                    "question_ptbr": "Qual é o teto mensal atual para mercado?",
                    "reference_time": "2026-05-20T10:00:00-03:00",
                    "expected_answer": "R$ 1.450",
                    "evidence_fact_ids": ["f_fin_3"],
                    "evidence_turn_ids": ["t3"],
                },
                {
                    "query_id": "q_fin_2",
                    "category": "contradiction",
                    "question_ptbr": "A fatura de internet deve ser paga pelo Banco Norte?",
                    "reference_time": "2026-05-20T10:00:00-03:00",
                    "expected_answer": "Não, fica no cartão virtual",
                    "evidence_fact_ids": ["f_fin_4"],
                    "evidence_turn_ids": ["t4"],
                },
                {
                    "query_id": "q_fin_3",
                    "category": "multi_hop",
                    "question_ptbr": "Qual conta usa o Banco Norte e em que dia vence?",
                    "reference_time": "2026-05-20T10:00:00-03:00",
                    "expected_answer": "conta de energia no dia 12",
                    "evidence_fact_ids": ["f_fin_2"],
                    "evidence_turn_ids": ["t2"],
                },
                {
                    "query_id": "q_fin_4",
                    "category": "coreference",
                    "question_ptbr": "Em qual conta fica o saldo reservado para a conta de energia?",
                    "reference_time": "2026-05-20T10:00:00-03:00",
                    "expected_answer": "conta poupança_energia",
                    "evidence_fact_ids": ["f_fin_2", "f_fin_5"],
                    "evidence_turn_ids": ["t2", "t5"],
                },
                {
                    "query_id": "q_fin_5",
                    "category": "temporal_historical",
                    "question_ptbr": "Antes do reajuste de 15/05, qual era o teto mensal de mercado em 05/05/2026?",
                    "reference_time": "2026-05-05T10:00:00-03:00",
                    "expected_answer": "R$ 1.200",
                    "evidence_fact_ids": ["f_fin_1"],
                    "evidence_turn_ids": ["t1"],
                },
            ],
        },
        {
            "dialogue_id": "dlg_agenda_04",
            "domain": "agenda",
            "turns": [
                {
                    "turn_id": "t1",
                    "timestamp": "2026-06-01T08:00:00-03:00",
                    "speaker": "user",
                    "text_ptbr": "Marquei revisão do carro com o mecânico Júlio para quarta às 09h.",
                    "facts": [
                        {
                            "fact_id": "f_ag_1",
                            "entity": "revisao_carro",
                            "attribute": "dia_hora_responsavel",
                            "value": "quarta às 09h com Júlio",
                            "valid_from": "2026-06-01T08:00:00-03:00",
                            "valid_to": "2026-06-02T16:00:00-03:00",
                            "supersedes": None,
                        }
                    ],
                },
                {
                    "turn_id": "t2",
                    "timestamp": "2026-06-02T16:00:00-03:00",
                    "speaker": "user",
                    "text_ptbr": "Ele pediu para passar a revisão para quinta às 14h.",
                    "facts": [
                        {
                            "fact_id": "f_ag_2",
                            "entity": "revisao_carro",
                            "attribute": "dia_hora_responsavel",
                            "value": "quinta às 14h com Júlio",
                            "valid_from": "2026-06-02T16:00:00-03:00",
                            "valid_to": None,
                            "supersedes": "f_ag_1",
                        }
                    ],
                },
                {
                    "turn_id": "t3",
                    "timestamp": "2026-06-02T16:10:00-03:00",
                    "speaker": "user",
                    "text_ptbr": "A oficina dele fica na Rua das Palmeiras, 420.",
                    "facts": [
                        {
                            "fact_id": "f_ag_3",
                            "entity": "oficina_julio",
                            "attribute": "endereco",
                            "value": "Rua das Palmeiras, 420",
                            "valid_from": "2026-06-02T16:10:00-03:00",
                            "valid_to": None,
                            "supersedes": None,
                        }
                    ],
                },
                {
                    "turn_id": "t4",
                    "timestamp": "2026-06-02T16:20:00-03:00",
                    "speaker": "user",
                    "text_ptbr": "Não entre pelo portão principal; a recepção da oficina do Júlio atende no portão lateral.",
                    "facts": [
                        {
                            "fact_id": "f_ag_4",
                            "entity": "oficina_julio",
                            "attribute": "acesso_recepcao",
                            "value": "portão lateral (não portão principal)",
                            "valid_from": "2026-06-02T16:20:00-03:00",
                            "valid_to": None,
                            "supersedes": None,
                        }
                    ],
                },
                {
                    "turn_id": "t5",
                    "timestamp": "2026-06-02T16:30:00-03:00",
                    "speaker": "user",
                    "text_ptbr": "A lavagem simples na oficina vizinha funciona apenas às sextas às 11h.",
                    "facts": [
                        {
                            "fact_id": "f_ag_5",
                            "entity": "lavagem_vizinha",
                            "attribute": "horario",
                            "value": "sexta às 11h",
                            "valid_from": "2026-06-02T16:30:00-03:00",
                            "valid_to": None,
                            "supersedes": None,
                        }
                    ],
                },
            ],
            "queries": [
                {
                    "query_id": "q_ag_1",
                    "category": "fact_revision",
                    "question_ptbr": "Quando ficou a revisão do carro?",
                    "reference_time": "2026-06-03T08:00:00-03:00",
                    "expected_answer": "quinta às 14h",
                    "evidence_fact_ids": ["f_ag_2"],
                    "evidence_turn_ids": ["t2"],
                },
                {
                    "query_id": "q_ag_2",
                    "category": "coreference",
                    "question_ptbr": "Onde fica a oficina do Júlio?",
                    "reference_time": "2026-06-03T08:00:00-03:00",
                    "expected_answer": "Rua das Palmeiras, 420",
                    "evidence_fact_ids": ["f_ag_2", "f_ag_3"],
                    "evidence_turn_ids": ["t2", "t3"],
                },
                {
                    "query_id": "q_ag_3",
                    "category": "multi_hop",
                    "question_ptbr": "Em que dia e endereço devo levar o carro?",
                    "reference_time": "2026-06-03T08:00:00-03:00",
                    "expected_answer": "quinta às 14h na Rua das Palmeiras, 420",
                    "evidence_fact_ids": ["f_ag_2", "f_ag_3"],
                    "evidence_turn_ids": ["t2", "t3"],
                },
                {
                    "query_id": "q_ag_4",
                    "category": "contradiction",
                    "question_ptbr": "Por qual portão atende a recepção da oficina do Júlio?",
                    "reference_time": "2026-06-03T08:00:00-03:00",
                    "expected_answer": "portão lateral (não portão principal)",
                    "evidence_fact_ids": ["f_ag_4"],
                    "evidence_turn_ids": ["t4"],
                },
                {
                    "query_id": "q_ag_5",
                    "category": "temporal_historical",
                    "question_ptbr": "Antes do reagendamento, para quando estava marcada a revisão do carro em 01/06/2026?",
                    "reference_time": "2026-06-01T12:00:00-03:00",
                    "expected_answer": "quarta às 09h com Júlio",
                    "evidence_fact_ids": ["f_ag_1"],
                    "evidence_turn_ids": ["t1"],
                },
            ],
        },
    ]


_SCENARIO_SPECS = [
    ("infra_ficticia", "api_pagamentos", "serviço de pagamentos", "porta 8080", "porta 8443", "nó Orion", "token_orion", "certificado tls_interno", "proxy reverso Nginx"),
    ("infra_ficticia", "fila_eventos", "fila de eventos", "broker Kafka_A", "broker Kafka_B", "cluster Atlas", "consumidor_billing", "partição 12", "tópico morto_dlq"),
    ("infra_ficticia", "banco_relatorios", "banco de relatórios", "réplica Leitura_1", "réplica Leitura_2", "zona Sul_DC", "usuario_bi", "janela 04h00", "índice analítico"),
    ("infra_ficticia", "cache_sessao", "cache de sessão", "porta 6379", "porta 6380", "servidor Boreal", "app_checkout", "TTL 30min", "pool dedicado"),
    ("estudio_audio", "captacao_caixa", "microfone da caixa", "SM57", "Audix i5", "canal 03 da X32", "preamp_A", "pad -10dB", "bumbo auxiliar"),
    ("estudio_audio", "gravacao_vozes", "interface de vozes", "taxa 44.1kHz", "taxa 48kHz", "sala de controle C", "daw_reaper", "buffer 128", "clock interno"),
    ("estudio_audio", "sistema_pa", "sistema de PA", "amplificador Crown_1", "amplificador Crown_2", "rack palco L", "tecnico_lucas", "crossover 90Hz", "subgrave passivo"),
    ("estudio_audio", "overheads_bateria", "par de overheads", "C414", "NT5", "estante direita", "placa_focus", "phantom +48V", "sala ao vivo"),
    ("financas_ficticias", "orcamento_transporte", "teto de transporte", "R$ 650", "R$ 780", "cartão Mobilidade", "app_corridas", "dia 08", "reembolso mensal"),
    ("financas_ficticias", "reserva_emergencia", "reserva de emergência", "banco Horizonte", "banco Meridiano", "conta CDB_Liquidez", "aporte_mensal", "dia 05", "fundo prefixado"),
    ("financas_ficticias", "assinatura_nuvem", "plano de nuvem", "plano Básico 200GB", "plano Plus 1TB", "cartão Corporativo_B", "equipe_dados", "fatura dia 18", "armazenamento frio"),
    ("financas_ficticias", "orcamento_lazer", "teto de lazer", "R$ 400", "R$ 520", "conta Digital_Sul", "controle_semanal", "sexta-feira", "vale cultura"),
    ("agenda", "consulta_dentista", "consulta odontológica", "terça às 10h", "sexta às 15h", "clínica Sorriso_Norte", "dra_camila", "sala 304", "estacionamento B"),
    ("agenda", "reuniao_arquitetura", "reunião de arquitetura", "segunda às 14h", "quarta às 16h", "sala virtual Meet_02", "lider_rafael", "pauta trimestral", "ata compartilhada"),
    ("agenda", "manutencao_rede", "janela de manutenção", "sábado às 01h", "domingo às 03h", "datacenter Leste_2", "plantao_ti", "aviso 48h", "gerador auxiliar"),
    ("agenda", "ensaio_geral", "ensaio geral da banda", "quinta às 19h", "sábado às 17h", "estúdio Harmonia_4", "baterista_bruno", "setlist 12 faixas", "afinador palco"),
    ("logistica_ficticia", "entrega_lote_alpha", "entrega do lote Alpha", "doca 02", "doca 07", "galpão Campinas_Sul", "transportadora_Velo", "lacre 9941", "palete refrigerado"),
    ("logistica_ficticia", "frota_vans", "saída da frota de vans", "rota Oeste_1", "rota Oeste_3", "pátio Central_B", "despachante_marina", "janela 06h30", "carga fracionada"),
    ("suporte_ficticio", "chamado_erp", "chamado do módulo ERP", "fila Nível_1", "fila Nível_2", "squad Faturamento", "analista_pedro", "SLA 4 horas", "ambiente homologação"),
    ("suporte_ficticio", "portal_cliente", "chamado do portal cliente", "versão 2.4.1", "versão 2.4.3", "cluster Produção_A", "monitor_sintetico", "alerta P2", "cache CDN"),
]


def _generate_synthetic_dialogues() -> list[dict]:
    """Gera 20 diálogos sintéticos determinísticos (100 queries, 20 por categoria) com distratores."""
    dialogues: list[dict] = []
    base_start = datetime(2026, 7, 1, 9, 0, tzinfo=_TZ_BRT)

    for idx, spec in enumerate(_SCENARIO_SPECS, start=5):
        (
            domain,
            entity_slug,
            entity_label,
            old_val,
            new_val,
            location,
            actor,
            extra_detail,
            distractor_val,
        ) = spec
        d_id = f"dlg_syn_{idx:02d}"
        t0 = base_start + timedelta(days=(idx - 5) * 4)
        t1_ts = t0.isoformat()
        t2_ts = (t0 + timedelta(hours=1)).isoformat()
        t3_ts = (t0 + timedelta(days=1, hours=2)).isoformat()
        t4_ts = (t0 + timedelta(days=1, hours=4)).isoformat()
        t5_ts = (t0 + timedelta(days=2, hours=1)).isoformat()
        t6_ts = (t0 + timedelta(days=2, hours=3)).isoformat()
        ref_now = (t0 + timedelta(days=3, hours=10)).isoformat()
        # Usa UTC em metade dos casos históricos para exercitar comparação cross-timezone
        hist_dt = t0 + timedelta(hours=2)
        ref_hist = hist_dt.astimezone(timezone.utc).isoformat().replace("+00:00", "Z") if idx % 2 == 0 else hist_dt.isoformat()

        f1 = f"f_syn_{idx:02d}_1"
        f2 = f"f_syn_{idx:02d}_2"
        f3 = f"f_syn_{idx:02d}_3"
        f4 = f"f_syn_{idx:02d}_4"
        f5 = f"f_syn_{idx:02d}_5"
        f6 = f"f_syn_{idx:02d}_6"

        turns = [
            {
                "turn_id": "t1",
                "timestamp": t1_ts,
                "speaker": "user",
                "text_ptbr": f"Registrei {entity_label} inicialmente em {old_val} vinculado a {location}.",
                "facts": [
                    {
                        "fact_id": f1,
                        "entity": entity_slug,
                        "attribute": "config_principal",
                        "value": f"{old_val} em {location}",
                        "valid_from": t1_ts,
                        "valid_to": t3_ts,
                        "supersedes": None,
                    }
                ],
            },
            {
                "turn_id": "t2",
                "timestamp": t2_ts,
                "speaker": "assistant",
                "text_ptbr": f"Confirmado o registro inicial de {entity_label}: {old_val} em {location}.",
                "facts": [],
            },
            {
                "turn_id": "t3",
                "timestamp": t3_ts,
                "speaker": "user",
                "text_ptbr": f"Atualizei {entity_label} para {new_val}, mantendo no mesmo local ({location}).",
                "facts": [
                    {
                        "fact_id": f2,
                        "entity": entity_slug,
                        "attribute": "config_principal",
                        "value": f"{new_val} em {location}",
                        "valid_from": t3_ts,
                        "valid_to": None,
                        "supersedes": f1,
                    }
                ],
            },
            {
                "turn_id": "t4",
                "timestamp": t4_ts,
                "speaker": "user",
                "text_ptbr": f"O responsável {actor} opera esse recurso usando {extra_detail}.",
                "facts": [
                    {
                        "fact_id": f3,
                        "entity": f"{entity_slug}_operacao",
                        "attribute": "responsavel_e_detalhe",
                        "value": f"{actor} com {extra_detail}",
                        "valid_from": t4_ts,
                        "valid_to": None,
                        "supersedes": None,
                    }
                ],
            },
            {
                "turn_id": "t5",
                "timestamp": t5_ts,
                "speaker": "user",
                "text_ptbr": f"Corrigindo uma nota anterior: não use {distractor_val} para {entity_label}; o padrão oficial é {new_val}.",
                "facts": [
                    {
                        "fact_id": f4,
                        "entity": entity_slug,
                        "attribute": "regra_oficial",
                        "value": f"{new_val} (não {distractor_val})",
                        "valid_from": t5_ts,
                        "valid_to": None,
                        "supersedes": None,
                    }
                ],
            },
            {
                "turn_id": "t6",
                "timestamp": t6_ts,
                "speaker": "user",
                "text_ptbr": f"Em paralelo, o item auxiliar {distractor_val} permanece apenas como reserva secundária fora de {location}.",
                "facts": [
                    {
                        "fact_id": f5,
                        "entity": f"{entity_slug}_reserva",
                        "attribute": "status_auxiliar",
                        "value": f"{distractor_val} reserva secundária",
                        "valid_from": t6_ts,
                        "valid_to": None,
                        "supersedes": None,
                    },
                    {
                        "fact_id": f6,
                        "entity": f"{entity_slug}_auditoria",
                        "attribute": "codigo_lote",
                        "value": f"lote_auditoria_{idx:02d}",
                        "valid_from": t6_ts,
                        "valid_to": None,
                        "supersedes": None,
                    },
                ],
            },
        ]

        date_br = t0.strftime("%d/%m/%Y")
        queries = [
            {
                "query_id": f"q_syn_{idx:02d}_rev",
                "category": "fact_revision",
                "question_ptbr": f"Qual é a configuração atual de {entity_label}?",
                "reference_time": ref_now,
                "expected_answer": f"{new_val} em {location}",
                "evidence_fact_ids": [f2],
                "evidence_turn_ids": ["t3"],
            },
            {
                "query_id": f"q_syn_{idx:02d}_cor",
                "category": "coreference",
                "question_ptbr": f"Quem opera esse recurso de {entity_label} e com qual detalhe?",
                "reference_time": ref_now,
                "expected_answer": f"{actor} com {extra_detail}",
                "evidence_fact_ids": [f2, f3],
                "evidence_turn_ids": ["t3", "t4"],
            },
            {
                "query_id": f"q_syn_{idx:02d}_con",
                "category": "contradiction",
                "question_ptbr": f"Deve-se usar {distractor_val} para {entity_label} ou qual é o padrão oficial?",
                "reference_time": ref_now,
                "expected_answer": f"{new_val} (não {distractor_val})",
                "evidence_fact_ids": [f4],
                "evidence_turn_ids": ["t5"],
            },
            {
                "query_id": f"q_syn_{idx:02d}_mh",
                "category": "multi_hop",
                "question_ptbr": f"Em qual local está {entity_label} atualizado e quem opera esse recurso?",
                "reference_time": ref_now,
                "expected_answer": f"{new_val} em {location} | {actor} com {extra_detail}",
                "evidence_fact_ids": [f2, f3],
                "evidence_turn_ids": ["t3", "t4"],
            },
            {
                "query_id": f"q_syn_{idx:02d}_hist",
                "category": "temporal_historical",
                "question_ptbr": f"Antes da atualização, qual era a configuração inicial de {entity_label} em {date_br}?",
                "reference_time": ref_hist,
                "expected_answer": f"{old_val} em {location}",
                "evidence_fact_ids": [f1],
                "evidence_turn_ids": ["t1"],
            },
        ]

        dialogues.append(
            {
                "dialogue_id": d_id,
                "domain": domain,
                "turns": turns,
                "queries": queries,
            }
        )

    return dialogues


def build_dataset() -> list[dict]:
    """Retorna 24 diálogos multi-turno sintéticos (120 queries balanceadas em 5 categorias)."""
    return _seed_dialogues() + _generate_synthetic_dialogues()


def validate_dataset(dialogues: list[dict]) -> dict:
    """Valida schema, unicidade global, coerência temporal timezone-aware e zero PII."""
    assert len(dialogues) >= 20, "Esperado ao menos 20 diálogos."
    global_fact_map: dict[str, dict] = {}
    global_query_ids: set[str] = set()
    by_category: dict[str, int] = {c: 0 for c in CATEGORIES}
    total_turns = 0
    total_facts = 0
    total_queries = 0

    for dlg in dialogues:
        local_fact_ids: set[str] = set()
        turn_ids: set[str] = set()
        for turn in dlg["turns"]:
            total_turns += 1
            parse_iso_aware(turn["timestamp"])
            assert turn["turn_id"] not in turn_ids, f"turn_id duplicado em {dlg['dialogue_id']}"
            turn_ids.add(turn["turn_id"])
            text = turn["text_ptbr"]
            for pat in PII_PATTERNS:
                assert not pat.search(text), f"PII detectado em {dlg['dialogue_id']}/{turn['turn_id']}"
            for fact in turn["facts"]:
                total_facts += 1
                fid = fact["fact_id"]
                assert fid not in global_fact_map, f"fact_id global duplicado: {fid}"
                parse_iso_aware(fact["valid_from"])
                if fact.get("valid_to") is not None:
                    parse_iso_aware(fact["valid_to"])
                local_fact_ids.add(fid)
                global_fact_map[fid] = fact

        for q in dlg["queries"]:
            total_queries += 1
            qid = q["query_id"]
            assert qid not in global_query_ids, f"query_id duplicado: {qid}"
            global_query_ids.add(qid)
            assert q["category"] in CATEGORIES, f"Categoria inválida: {q['category']}"
            by_category[q["category"]] += 1
            parse_iso_aware(q["reference_time"])
            assert q["evidence_fact_ids"], f"Query sem evidence_fact_ids: {qid}"
            for fid in q["evidence_fact_ids"]:
                assert fid in local_fact_ids, f"fact_id inexistente {fid} em {qid}"
                assert is_fact_valid_at(global_fact_map[fid], q["reference_time"]), (
                    f"Coerência temporal violada: {qid} aponta para {fid} inválido em {q['reference_time']}"
                )
            for tid in q["evidence_turn_ids"]:
                assert tid in turn_ids, f"turn_id inexistente {tid} em {qid}"
            if q["category"] == "temporal_historical":
                q_low = q["question_ptbr"].lower()
                assert any(m in q_low for m in HISTORICAL_MARKERS), (
                    f"Query histórica sem marcador temporal explícito: {qid}"
                )

    for cat, cnt in by_category.items():
        assert cnt > 0, f"Categoria sem queries: {cat}"

    return {
        "dialogues": len(dialogues),
        "turns": total_turns,
        "facts": total_facts,
        "queries": total_queries,
        "categories": sorted(by_category.keys()),
        "by_category": by_category,
    }


def save_dataset(dialogues: list[dict]) -> None:
    OUT_DIR.mkdir(parents=True, exist_ok=True)
    with JSONL_PATH.open("w", encoding="utf-8") as f:
        for dlg in dialogues:
            f.write(json.dumps(dlg, ensure_ascii=False) + "\n")

    with CSV_PATH.open("w", encoding="utf-8", newline="") as f:
        writer = csv.DictWriter(
            f,
            fieldnames=[
                "dialogue_id",
                "domain",
                "query_id",
                "category",
                "question_ptbr",
                "reference_time",
                "expected_answer",
                "evidence_fact_ids",
                "evidence_turn_ids",
            ],
        )
        writer.writeheader()
        for dlg in dialogues:
            for q in dlg["queries"]:
                writer.writerow(
                    {
                        "dialogue_id": dlg["dialogue_id"],
                        "domain": dlg["domain"],
                        "query_id": q["query_id"],
                        "category": q["category"],
                        "question_ptbr": q["question_ptbr"],
                        "reference_time": q["reference_time"],
                        "expected_answer": q["expected_answer"],
                        "evidence_fact_ids": json.dumps(q["evidence_fact_ids"], ensure_ascii=False),
                        "evidence_turn_ids": json.dumps(q["evidence_turn_ids"], ensure_ascii=False),
                    }
                )


if __name__ == "__main__":
    data = build_dataset()
    stats = validate_dataset(data)
    save_dataset(data)
    print("Dataset P4 validado:", json.dumps(stats, ensure_ascii=False))
