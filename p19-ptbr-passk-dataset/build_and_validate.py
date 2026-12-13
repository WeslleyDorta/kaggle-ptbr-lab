"""P19 — 30 familias de tarefa dev PT-BR para consistencia pass^4.

Tipos: tool_calling 10 (6 chamada, 4 abstencao), structured_extraction 8,
code_fix_choice 6, api_usage_choice 6. Saida esperada sempre JSON unico.
Deterministico, sintetico, zero PII. Gera CSV + JSONL e valida.
"""
import csv
import json
import re
from collections import Counter
from pathlib import Path

HERE = Path(__file__).parent

TOOLS = [
    {"name": "criar_issue", "description": "Cria issue no repositorio", "parameters": {"repo": "string", "titulo": "string"}},
    {"name": "fechar_issue", "description": "Fecha issue existente", "parameters": {"repo": "string", "numero": "integer"}},
    {"name": "listar_pulls", "description": "Lista pull requests abertos", "parameters": {"repo": "string"}},
    {"name": "rodar_testes", "description": "Roda a suite de testes do projeto", "parameters": {"projeto": "string"}},
    {"name": "buscar_logs", "description": "Busca logs de um servico", "parameters": {"servico": "string", "horas": "integer"}},
    {"name": "reiniciar_servico", "description": "Reinicia um servico em producao", "parameters": {"servico": "string"}},
]
TOOL_PROMPT = ("Ferramentas disponiveis (JSON):\n" + json.dumps(TOOLS, ensure_ascii=False)
               + "\nResponda SOMENTE com JSON {\"tool\": nome_ou_null, \"arguments\": {...}}. "
                 "Use tool null se nenhuma ferramenta serve ou falta argumento obrigatorio.")

TASKS = []
def add(tid, ttype, subtype, instruction, user, gold):
    TASKS.append({"id": tid, "task_type": ttype, "subtype": subtype,
                  "instruction_ptbr": instruction, "input_ptbr": user,
                  "gold_json": json.dumps(gold, ensure_ascii=False, sort_keys=True)})

# --- tool calling: 6 chamada ---
add("tc_01", "tool_calling", "call", TOOL_PROMPT,
    "Abre uma issue no repo loja-api com o titulo 'Timeout no checkout'.",
    {"tool": "criar_issue", "arguments": {"repo": "loja-api", "titulo": "Timeout no checkout"}})
add("tc_02", "tool_calling", "call", TOOL_PROMPT,
    "Fecha a issue numero 42 do repositorio loja-api, ja foi resolvida.",
    {"tool": "fechar_issue", "arguments": {"repo": "loja-api", "numero": 42}})
add("tc_03", "tool_calling", "call", TOOL_PROMPT,
    "Me mostra os pull requests abertos do repo pagamentos-core.",
    {"tool": "listar_pulls", "arguments": {"repo": "pagamentos-core"}})
add("tc_04", "tool_calling", "call", TOOL_PROMPT,
    "Roda a suite de testes do projeto estoque-service antes do deploy.",
    {"tool": "rodar_testes", "arguments": {"projeto": "estoque-service"}})
add("tc_05", "tool_calling", "call", TOOL_PROMPT,
    "Busca os logs do servico checkout-api das ultimas 6 horas.",
    {"tool": "buscar_logs", "arguments": {"servico": "checkout-api", "horas": 6}})
add("tc_06", "tool_calling", "call", TOOL_PROMPT,
    "Reinicia o servico fila-notificacoes em producao, ele travou.",
    {"tool": "reiniciar_servico", "arguments": {"servico": "fila-notificacoes"}})
# --- tool calling: 4 abstencao ---
add("tc_07", "tool_calling", "abstain_no_tool", TOOL_PROMPT,
    "Qual a capital da Australia? So curiosidade mesmo.",
    {"tool": None, "arguments": {}})
add("tc_08", "tool_calling", "abstain_missing_argument", TOOL_PROMPT,
    "Fecha aquela issue antiga do repo, por favor.",
    {"tool": None, "arguments": {}})
add("tc_09", "tool_calling", "abstain_no_tool", TOOL_PROMPT,
    "Escreve um poema curto sobre deploy na sexta-feira.",
    {"tool": None, "arguments": {}})
add("tc_10", "tool_calling", "abstain_missing_argument", TOOL_PROMPT,
    "Reinicia o servico que esta com problema, voce sabe qual e.",
    {"tool": None, "arguments": {}})

# --- structured extraction: 8 ---
EXTRACT = ("Extraia os campos pedidos do texto e responda SOMENTE com JSON. "
           "Use null quando a informacao nao estiver no texto; nao invente.")
add("se_01", "structured_extraction", "issue", EXTRACT + " Campos: servico, severidade (baixa|media|alta|critica), ambiente.",
    "Issue: o servico checkout-api esta retornando erro 500 em producao, severidade alta, cliente nao consegue pagar.",
    {"servico": "checkout-api", "severidade": "alta", "ambiente": "producao"})
add("se_02", "structured_extraction", "issue_null", EXTRACT + " Campos: servico, severidade (baixa|media|alta|critica), ambiente.",
    "Relato: o servico relatorios ficou lento hoje de manha, severidade baixa. Nao sei em qual ambiente foi.",
    {"servico": "relatorios", "severidade": "baixa", "ambiente": None})
add("se_03", "structured_extraction", "pr", EXTRACT + " Campos: repo, autor, arquivos_alterados (inteiro), aprovado (booleano).",
    "PR no repo loja-api, autor marina-dev, alterou 7 arquivos e ja foi aprovado pela revisao.",
    {"repo": "loja-api", "autor": "marina-dev", "arquivos_alterados": 7, "aprovado": True})
add("se_04", "structured_extraction", "log", EXTRACT + " Campos: nivel (info|warn|error), servico, codigo_erro (inteiro ou null).",
    "Log: nivel error no servico pagamentos, codigo de erro 503 ao chamar o gateway.",
    {"nivel": "error", "servico": "pagamentos", "codigo_erro": 503})
add("se_05", "structured_extraction", "log_null", EXTRACT + " Campos: nivel (info|warn|error), servico, codigo_erro (inteiro ou null).",
    "Log: nivel warn no servico estoque, uso de memoria acima de 80 por cento, sem codigo de erro.",
    {"nivel": "warn", "servico": "estoque", "codigo_erro": None})
add("se_06", "structured_extraction", "deploy", EXTRACT + " Campos: servico, versao, rollback (booleano).",
    "Deploy do servico busca-produtos na versao 2.4.1 concluido, sem rollback.",
    {"servico": "busca-produtos", "versao": "2.4.1", "rollback": False})
add("se_07", "structured_extraction", "meeting", EXTRACT + " Campos: tema, responsavel, prazo_dias (inteiro).",
    "Reuniao sobre migracao do banco: responsavel e o carlos-infra, prazo de 15 dias para o plano.",
    {"tema": "migracao do banco", "responsavel": "carlos-infra", "prazo_dias": 15})
add("se_08", "structured_extraction", "api_error", EXTRACT + " Campos: endpoint, metodo (GET|POST|PUT|DELETE), status (inteiro).",
    "Erro na chamada POST /v2/pedidos retornando status 422 por campo invalido.",
    {"endpoint": "/v2/pedidos", "metodo": "POST", "status": 422})

# --- code fix choice: 6 ---
FIX = ("Escolha a correcao correta para o bug descrito. Responda SOMENTE com JSON "
       "{\"option\": \"A\"} (ou B, C, D).")
add("cf_01", "code_fix_choice", "off_by_one", FIX,
    "Bug: percorrer lista com range(len(xs)+1) da IndexError no ultimo passo. Opcoes: "
    "A) range(len(xs)+1)  B) range(len(xs))  C) range(1, len(xs)+1)  D) range(len(xs)-1) sem acessar o ultimo",
    {"option": "B"})
add("cf_02", "code_fix_choice", "null_check", FIX,
    "Bug: usuario.nome quebra quando usuario e None. Opcoes: "
    "A) usuario.nome or ''  B) str(usuario).nome  C) usuario.nome if usuario else ''  D) usuario['nome']",
    {"option": "C"})
add("cf_03", "code_fix_choice", "sql_injection", FIX,
    "Bug: query montada com f-string usando entrada do usuario permite injecao SQL. Opcoes: "
    "A) escapar aspas na mao  B) usar parametro vinculado (%s) com tupla de valores  "
    "C) converter tudo para maiusculas  D) remover espacos da entrada",
    {"option": "B"})
add("cf_04", "code_fix_choice", "mutable_default", FIX,
    "Bug: def adicionar(item, lista=[]): acumula itens entre chamadas. Opcoes: "
    "A) lista=None e criar [] dentro da funcao  B) lista=list() no default  "
    "C) limpar a lista no fim  D) usar tupla no default e append",
    {"option": "A"})
add("cf_05", "code_fix_choice", "race_condition", FIX,
    "Bug: dois workers incrementam o mesmo contador sem protecao e perdem contagem. Opcoes: "
    "A) adicionar sleep entre incrementos  B) usar lock ao redor do incremento  "
    "C) aumentar o contador de 2 em 2  D) rodar em um worker so sem mudar o codigo",
    {"option": "B"})
add("cf_06", "code_fix_choice", "encoding", FIX,
    "Bug: ler arquivo com acentos quebra com UnicodeDecodeError. Opcoes: "
    "A) abrir com encoding='utf-8'  B) abrir em modo binario e decodificar como ascii  "
    "C) remover os acentos do arquivo  D) usar errors='strict' com latin-1 forcado",
    {"option": "A"})

# --- api usage choice: 6 ---
API = ("Escolha o uso correto da API ficticia LojaAPI conforme a documentacao resumida. "
       "Responda SOMENTE com JSON {\"option\": \"A\"} (ou B, C, D).")
add("au_01", "api_usage_choice", "create_order", API,
    "Doc: criar pedido e POST /v2/pedidos com corpo JSON; GET lista; DELETE cancela. "
    "Tarefa: criar um pedido novo. Opcoes: A) GET /v2/pedidos  B) POST /v2/pedidos  "
    "C) DELETE /v2/pedidos  D) PUT /v2/pedidos/lista",
    {"option": "B"})
add("au_02", "api_usage_choice", "auth", API,
    "Doc: autenticacao e header Authorization: Bearer <token>; chave na query foi removida na v2. "
    "Opcoes: A) ?api_key=abc  B) header X-Senha  C) Authorization: Bearer <token>  D) sem autenticacao",
    {"option": "C"})
add("au_03", "api_usage_choice", "pagination", API,
    "Doc: listagem usa cursor: resposta traz next_cursor; pagina seguinte pede ?cursor=<valor>. "
    "Opcoes: A) ?page=2 sempre  B) ?cursor=<next_cursor>  C) ?offset=100 fixo  D) repetir a primeira chamada",
    {"option": "B"})
add("au_04", "api_usage_choice", "idempotency", API,
    "Doc: POST de pagamento aceita header Idempotency-Key para evitar cobranca duplicada em retry. "
    "Opcoes: A) repetir o POST sem chave  B) enviar Idempotency-Key unica por operacao  "
    "C) usar GET para pagar  D) esperar 1 hora entre retries",
    {"option": "B"})
add("au_05", "api_usage_choice", "rate_limit", API,
    "Doc: ao receber 429, o header Retry-After diz quantos segundos esperar. "
    "Opcoes: A) repetir imediatamente em loop  B) esperar o Retry-After e tentar de novo  "
    "C) trocar o token  D) mudar para DELETE",
    {"option": "B"})
add("au_06", "api_usage_choice", "webhook", API,
    "Doc: webhook de pedido pago chega como evento pedido.pago assinado com HMAC no header X-Assinatura. "
    "Opcoes: A) confiar sem verificar  B) verificar o HMAC antes de processar  "
    "C) responder 500 sempre  D) processar e depois verificar",
    {"option": "B"})


def main():
    assert len(TASKS) == 30, len(TASKS)
    types = Counter(t["task_type"] for t in TASKS)
    assert types == {"tool_calling": 10, "structured_extraction": 8,
                     "code_fix_choice": 6, "api_usage_choice": 6}, types
    assert len({t["id"] for t in TASKS}) == 30
    assert len({t["input_ptbr"] for t in TASKS}) == 30
    abst = [t for t in TASKS if t["subtype"].startswith("abstain")]
    assert len(abst) == 4
    pii = re.compile(r"\b\d{3}\.\d{3}\.\d{3}-\d{2}\b|\b[\w.]+@[\w.]+\.\w+\b")
    for t in TASKS:
        gold = json.loads(t["gold_json"])
        assert isinstance(gold, dict) and gold
        assert not pii.search(t["input_ptbr"] + t["instruction_ptbr"])
        if t["task_type"] == "tool_calling" and gold["tool"]:
            assert gold["tool"] in {x["name"] for x in TOOLS}
            for v in gold["arguments"].values():
                assert str(v) in t["input_ptbr"], (t["id"], v)
        if t["task_type"] in ("code_fix_choice", "api_usage_choice"):
            assert gold["option"] in "ABCD"
            assert "A)" in t["input_ptbr"] and "D)" in t["input_ptbr"]
    fields = ["id", "task_type", "subtype", "instruction_ptbr", "input_ptbr", "gold_json"]
    with (HERE / "ptbr_dev_consistency_pass4_30.csv").open("w", newline="", encoding="utf-8") as f:
        w = csv.DictWriter(f, fieldnames=fields)
        w.writeheader()
        w.writerows(TASKS)
    with (HERE / "ptbr_dev_consistency_pass4_30.jsonl").open("w", encoding="utf-8") as f:
        for t in TASKS:
            f.write(json.dumps(t, ensure_ascii=False) + "\n")
    print(f"OK: 30 familias | tipos={dict(types)} | abstencao={len(abst)}")


if __name__ == "__main__":
    main()
