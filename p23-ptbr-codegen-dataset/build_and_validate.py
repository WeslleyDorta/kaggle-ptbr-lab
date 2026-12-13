"""P23 dataset builder: 60 Python tasks, paired PT-BR/EN specs, hidden tests.

Each task: id, category, difficulty, func_name, signature, spec_pt, spec_en,
tests (args/expected), reference solution (builder-only, NOT in dataset).
Builder execs every reference against its tests; any failure aborts.
Zero PII: CPF values are synthetic format examples only.
"""
import csv
import json
from pathlib import Path

HERE = Path(__file__).parent

# (id, category, difficulty, func, signature, spec_pt, spec_en, tests, reference)
T = []
def add(*a): T.append(a)

# ---- string (12) ----
add("str01","string","easy","inverter_palavras","def inverter_palavras(s: str) -> str",
 "Inverta a ordem das palavras da frase, separando por um único espaço. Frase vazia retorna vazio.",
 "Reverse the order of the words in the sentence, joined by a single space. Empty sentence returns empty.",
 [(["ola mundo"],"mundo ola"),(["um dois tres"],"tres dois um"),([""],"") ,(["sozinho"],"sozinho")],
 "def inverter_palavras(s):\n    return ' '.join(s.split()[::-1])")
add("str02","string","easy","contar_vogais","def contar_vogais(s: str) -> int",
 "Conte as vogais (a, e, i, o, u, com ou sem acento, maiúsculas ou minúsculas) da string.",
 "Count the vowels (a, e, i, o, u, accented or not, upper or lower case) in the string.",
 [(["banana"],3),(["Acao e reacao"],8),(["xyz"],0),(["AEIOU"],5)],
 "import unicodedata\ndef contar_vogais(s):\n    t=''.join(c for c in unicodedata.normalize('NFKD',s.lower()) if not unicodedata.combining(c))\n    return sum(1 for c in t if c in 'aeiou')")
add("str03","string","medium","slugify","def slugify(s: str) -> str",
 "Converta o texto em slug: minúsculas, sem acentos, espaços e pontuação viram hífen, sem hífen duplicado nem nas pontas.",
 "Convert text to a slug: lowercase, no accents, spaces and punctuation become hyphens, no duplicate or edge hyphens.",
 [(["Ola, Mundo!"],"ola-mundo"),(["Acao e Reacao"],"acao-e-reacao"),(["  teste  "],"teste"),(["Cafe da manha"],"cafe-da-manha")],
 "import re, unicodedata\ndef slugify(s):\n    t=''.join(c for c in unicodedata.normalize('NFKD',s.lower()) if not unicodedata.combining(c))\n    return re.sub(r'[^a-z0-9]+','-',t).strip('-')")
add("str04","string","easy","extrair_digitos","def extrair_digitos(s: str) -> str",
 "Retorne apenas os dígitos da string, na ordem em que aparecem.",
 "Return only the digits of the string, in order.",
 [(["abc123def45"],"12345"),(["sem numeros"],""),(["(11) 98765-4321"],"11987654321")],
 "def extrair_digitos(s):\n    return ''.join(c for c in s if c.isdigit())")
add("str05","string","medium","mascarar_cpf","def mascarar_cpf(cpf: str) -> str",
 "Receba um CPF sintetico com 11 dígitos (com ou sem pontuação) e retorne mascarado no formato ***.***.789-** usando os dígitos das posições 7 a 9 (índices 6 a 8).",
 "Given a synthetic 11-digit CPF (with or without punctuation), return it masked as ***.***.789-** using digits at positions 7 to 9 (índices 6 to 8).",
 [(["123.456.789-09"],"***.***.789-**"),(["98765432100"],"***.***.321-**")],
 "def mascarar_cpf(cpf):\n    d=''.join(c for c in cpf if c.isdigit())\n    return '***.***.'+d[6:9]+'-**'")
add("str06","string","easy","iniciais","def iniciais(nome: str) -> str",
 "Retorne as iniciais maiúsculas de cada palavra do nome, sem espaços. Ex.: 'ana maria silva' -> 'AMS'.",
 "Return the uppercase initials of each word in the name, no spaces. E.g. 'ana maria silva' -> 'AMS'.",
 [(["ana maria silva"],"AMS"),(["joao"],"J"),(["Maria Clara Souza"],"MCS")],
 "def iniciais(nome):\n    return ''.join(p[0].upper() for p in nome.split())")
add("str07","string","medium","eh_palindromo","def eh_palindromo(s: str) -> bool",
 "Retorne True se a string for palindromo ignorando acentos, maiúsculas, espaços e pontuação.",
 "Return True if the string is a palindrome ignoring accents, case, spaces and punctuation.",
 [(["arara"],True),(["Ame a ema"],True),(["python"],False),(["Socorram-me, subi no onibus em Marrocos"],True)],
 "import unicodedata\ndef eh_palindromo(s):\n    t=''.join(c for c in unicodedata.normalize('NFKD',s.lower()) if not unicodedata.combining(c) and c.isalnum())\n    return t==t[::-1]")
add("str08","string","medium","comprimir_rle","def comprimir_rle(s: str) -> str",
 "Comprima com run-length: cada sequência vira o caractere seguido da contagem, mas só inclua a contagem se for maior que 1. Ex.: 'aaabbc' -> 'a3b2c'.",
 "Run-length compress: each run becomes the character followed by its count, including the count only if greater than 1. E.g. 'aaabbc' -> 'a3b2c'.",
 [(["aaabbc"],"a3b2c"),(["abc"],"abc"),(["aaaa"],"a4"),([""],"")],
 "def comprimir_rle(s):\n    out=[];i=0\n    while i<len(s):\n        j=i\n        while j<len(s) and s[j]==s[i]: j+=1\n        n=j-i; out.append(s[i]+(str(n) if n>1 else '')); i=j\n    return ''.join(out)")
add("str09","string","easy","camel_para_snake","def camel_para_snake(s: str) -> str",
 "Converta camelCase ou PascalCase para snake_case.",
 "Convert camelCase or PascalCase to snake_case.",
 [(["nomeCompleto"],"nome_completo"),(["ValorTotal"],"valor_total"),(["simples"],"simples")],
 "import re\ndef camel_para_snake(s):\n    return re.sub(r'(?<!^)(?=[A-Z])','_',s).lower()")
add("str10","string","easy","snake_para_camel","def snake_para_camel(s: str) -> str",
 "Converta snake_case para camelCase (primeira palavra minuscula).",
 "Convert snake_case to camelCase (first word lowercase).",
 [(["nome_completo"],"nomeCompleto"),(["valor_total_bruto"],"valorTotalBruto"),(["simples"],"simples")],
 "def snake_para_camel(s):\n    p=s.split('_'); return p[0]+''.join(x.title() for x in p[1:])")
add("str11","string","medium","truncar","def truncar(s: str, limite: int) -> str",
 "Se a string tiver mais que limite caracteres, corte e termine com '...' de modo que o resultado tenha exatamente limite caracteres. Se couber, retorne como esta.",
 "If the string is longer than limit characters, cut it ending with '...' só the result is exactly limit characters. If it fits, return unchanged.",
 [(["hello world",8],"hello..."),(["curto",10],"curto"),(["123456789",6],"123...")],
 "def truncar(s,limite):\n    return s if len(s)<=limite else s[:limite-3]+'...'")
add("str12","string","hard","contar_ocorrencias","def contar_ocorrencias(s: str, sub: str) -> int",
 "Conte as ocorrências (incluindo sobrepostas) da substring sub em s, ignorando maiúsculas. Sub vazia retorna 0.",
 "Count occurrences (including overlapping) of substring sub in s, case-insensitive. Empty sub returns 0.",
 [(["aaaa","aa"],3),(["Banana","ana"],2),(["abc",""],0),(["abc","d"],0)],
 "def contar_ocorrencias(s,sub):\n    if not sub: return 0\n    s,sub=s.lower(),sub.lower(); return sum(1 for i in range(len(s)-len(sub)+1) if s[i:i+len(sub)]==sub)")

# ---- list/dict (12) ----
add("lst01","list_dict","easy","dedup","def dedup(xs: list) -> list",
 "Remova duplicados mantendo a primeira ocorrencia e a ordem.",
 "Remove duplicates keeping first occurrence and order.",
 [([[1,2,2,3,1]],[1,2,3]),([[]],[]),([["a","b","a"]],["a","b"])],
 "def dedup(xs):\n    seen=set(); out=[]\n    for x in xs:\n        if x not in seen: seen.add(x); out.append(x)\n    return out")
add("lst02","list_dict","medium","achatar","def achatar(xs: list) -> list",
 "Achate listas aninhadas em qualquer profundidade em uma lista plana.",
 "Flatten nested lists at any depth into a flat list.",
 [([[1,[2,[3,4]],5]],[1,2,3,4,5]),([[]],[]),([[["a"],["b","c"]]],["a","b","c"])],
 "def achatar(xs):\n    out=[]\n    for x in xs:\n        out.extend(achatar(x)) if isinstance(x,list) else out.append(x)\n    return out")
add("lst03","list_dict","medium","somar_por_chave","def somar_por_chave(pares: list) -> dict",
 "Receba lista de pares [chave, valor] e retorne dict somando valores por chave.",
 "Given a list of [key, value] pairs, return a dict summing values per key.",
 [([[["a",1],["b",2],["a",3]]],{"a":4,"b":2}),([[]],{})],
 "def somar_por_chave(pares):\n    d={}\n    for k,v in pares: d[k]=d.get(k,0)+v\n    return d")
add("lst04","list_dict","medium","top_frequentes","def top_frequentes(xs: list, k: int) -> list",
 "Retorne os k elementos mais frequentes, ordenados por frequência decrescente e, em empate, pela primeira aparição.",
 "Return the k most frequent elements, ordered by decreasing frequency, ties by first appearance.",
 [([[1,2,2,3,3,3],2],[3,2]),([["a","b","a"],1],["a"]),([[5,5,4,4],2],[5,4])],
 "from collections import Counter\ndef top_frequentes(xs,k):\n    c=Counter(xs); order={x:i for i,x in enumerate(xs)}\n    return sorted(c,key=lambda x:(-c[x],order[x]))[:k]")
add("lst05","list_dict","easy","mesclar_somando","def mesclar_somando(a: dict, b: dict) -> dict",
 "Mescle dois dicts de números somando valores de chaves repetidas.",
 "Merge two dicts of numbers summing values of repeated keys.",
 [([{"a":1,"b":2},{"b":3,"c":4}],{"a":1,"b":5,"c":4}),([{},{ }],{})],
 "def mesclar_somando(a,b):\n    d=dict(a)\n    for k,v in b.items(): d[k]=d.get(k,0)+v\n    return d")
add("lst06","list_dict","easy","dividir_em_grupos","def dividir_em_grupos(xs: list, n: int) -> list",
 "Divida a lista em grupos consecutivos de tamanho n (o último pode ser menor).",
 "Split the list into consecutive chunks of size n (last may be smaller).",
 [([[1,2,3,4,5],2],[[1,2],[3,4],[5]]),([[],3],[]),([[1,2],5],[[1,2]])],
 "def dividir_em_grupos(xs,n):\n    return [xs[i:i+n] for i in range(0,len(xs),n)]")
add("lst07","list_dict","easy","rotacionar","def rotacionar(xs: list, k: int) -> list",
 "Rotacione a lista k posições para a direita (k pode ser maior que o tamanho ou negativo).",
 "Rotate the list k positions to the right (k may exceed length or be negative).",
 [([[1,2,3,4],1],[4,1,2,3]),([[1,2,3],4],[3,1,2]),([[1,2,3],-1],[2,3,1]),([[],2],[])],
 "def rotacionar(xs,k):\n    if not xs: return []\n    k%=len(xs); return xs[-k:]+xs[:-k] if k else list(xs)")
add("lst08","list_dict","easy","intersecao","def intersecao(a: list, b: list) -> list",
 "Retorne elementos de a que também estao em b, sem duplicados, na ordem de a.",
 "Return elements of a also in b, no duplicates, in a's order.",
 [([[1,2,3,2],[2,4]],[2]),([[1,2],[3,4]],[]),([["a","b","c"],["c","a"]],["a","c"])],
 "def intersecao(a,b):\n    sb=set(b); seen=set(); out=[]\n    for x in a:\n        if x in sb and x not in seen: seen.add(x); out.append(x)\n    return out")
add("lst09","list_dict","medium","segundo_maior","def segundo_maior(xs: list) -> int",
 "Retorne o segundo maior valor distinto da lista. Se não existir, retorne None.",
 "Return the second largest distinct value. If none exists, return None.",
 [([[1,5,3,5]],3),([[7,7]],None),([[2,1]],1)],
 "def segundo_maior(xs):\n    u=sorted(set(xs),reverse=True); return u[1] if len(u)>1 else None")
add("lst10","list_dict","easy","contar_por","def contar_por(xs: list) -> dict",
 "Retorne dict com a contagem de cada elemento.",
 "Return a dict with the count of each element.",
 [([[1,1,2]],{1:2,2:1}),([[]],{}),([["a","a","b"]],{"a":2,"b":1})],
 "from collections import Counter\ndef contar_por(xs):\n    return dict(Counter(xs))")
add("lst11","list_dict","medium","chaves_por_valor","def chaves_por_valor(d: dict) -> list",
 "Retorne as chaves ordenadas pelo valor decrescente; empate em ordem alfabetica da chave.",
 "Return keys ordered by decreasing value; ties alphabetical by key.",
 [([{"b":2,"a":2,"c":5}],["c","a","b"]),([{}],[])],
 "def chaves_por_valor(d):\n    return sorted(d,key=lambda k:(-d[k],k))")
add("lst12","list_dict","medium","agrupar_por_resto","def agrupar_por_resto(xs: list, m: int) -> dict",
 "Agrupe os números pelo resto da divisão por m, retornando dict resto -> lista na ordem original.",
 "Group numbers by remainder modulo m, returning dict remainder -> list in original order.",
 [([[1,2,3,4,5],2],{1:[1,3,5],0:[2,4]}),([[],3],{})],
 "def agrupar_por_resto(xs,m):\n    d={}\n    for x in xs: d.setdefault(x%m,[]).append(x)\n    return d")

# ---- date/money PT-BR (16) ----
add("dat01","date_money","easy","br_para_iso","def br_para_iso(s: str) -> str",
 "Converta data 'DD/MM/AAAA' para 'AAAA-MM-DD'.",
 "Convert date 'DD/MM/YYYY' to 'YYYY-MM-DD'.",
 [(["09/12/2026"],"2026-12-09"),(["01/01/2000"],"2000-01-01")],
 "def br_para_iso(s):\n    d,m,a=s.split('/'); return f'{a}-{m}-{d}'")
add("dat02","date_money","easy","iso_para_br","def iso_para_br(s: str) -> str",
 "Converta data 'AAAA-MM-DD' para 'DD/MM/AAAA'.",
 "Convert date 'YYYY-MM-DD' to 'DD/MM/YYYY'.",
 [(["2026-12-09"],"09/12/2026"),(["2000-01-01"],"01/01/2000")],
 "def iso_para_br(s):\n    a,m,d=s.split('-'); return f'{d}/{m}/{a}'")
add("dat03","date_money","medium","somar_dias_br","def somar_dias_br(s: str, n: int) -> str",
 "Some n dias (pode ser negativo) a data 'DD/MM/AAAA' e retorne no mesmo formato.",
 "Add n days (may be negative) to date 'DD/MM/YYYY' and return same format.",
 [(["28/02/2024",1],"29/02/2024"),(["31/12/2026",1],"01/01/2027"),(["01/03/2026",-1],"28/02/2026")],
 "from datetime import date,timedelta\ndef somar_dias_br(s,n):\n    d,m,a=map(int,s.split('/')); r=date(a,m,d)+timedelta(days=n); return r.strftime('%d/%m/%Y')")
add("dat04","date_money","medium","dia_semana_pt","def dia_semana_pt(s: str) -> str",
 "Retorne o dia da semana em portugues sem acento e minúsculo ('segunda','terca','quarta','quinta','sexta','sabado','domingo') da data 'DD/MM/AAAA'.",
 "Return the weekday in Portuguese without accent, lowercase ('segunda','terca','quarta','quinta','sexta','sabado','domingo') for date 'DD/MM/YYYY'.",
 [(["09/12/2026"],"quarta"),(["13/12/2026"],"domingo"),(["01/01/2000"],"sabado")],
 "from datetime import date\ndef dia_semana_pt(s):\n    d,m,a=map(int,s.split('/')); return ['segunda','terca','quarta','quinta','sexta','sabado','domingo'][date(a,m,d).weekday()]")
add("dat05","date_money","medium","dias_entre","def dias_entre(a: str, b: str) -> int",
 "Retorne quantos dias de a até b (b menos a), datas 'DD/MM/AAAA'; pode ser negativo.",
 "Return days from a to b (b minus a), dates 'DD/MM/YYYY'; may be negative.",
 [(["01/01/2026","31/01/2026"],30),(["31/01/2026","01/01/2026"],-30),(["15/06/2026","15/06/2026"],0)],
 "from datetime import date\ndef dias_entre(a,b):\n    p=lambda s: date(int(s[6:]),int(s[3:5]),int(s[:2])); return (p(b)-p(a)).days")
add("dat06","date_money","easy","eh_bissexto","def eh_bissexto(ano: int) -> bool",
 "Retorne True se o ano for bissexto (regra gregoriana).",
 "Return True if the year is a leap year (Gregorian rule).",
 [([2024],True),([2026],False),([2000],True),([1900],False)],
 "def eh_bissexto(ano):\n    return ano%4==0 and (ano%100!=0 or ano%400==0)")
add("dat07","date_money","medium","ultimo_dia_mes","def ultimo_dia_mes(ano: int, mês: int) -> int",
 "Retorne o último dia do mês dado no ano dado.",
 "Return the last day of the given month in the given year.",
 [([2024,2],29),([2026,2],28),([2026,4],30),([2026,12],31)],
 "import calendar\ndef ultimo_dia_mes(ano,mês):\n    return calendar.monthrange(ano,mês)[1]")
add("dat08","date_money","hard","idade_em","def idade_em(nascimento: str, referencia: str) -> int",
 "Idade completa em anos de quem nasceu em 'nascimento' na data 'referencia', ambas 'DD/MM/AAAA'.",
 "Completed age in years of someone born on 'nascimento' at date 'referencia', both 'DD/MM/YYYY'.",
 [(["10/06/1994","09/06/2026"],31),(["10/06/1994","10/06/2026"],32),(["29/02/2000","28/02/2026"],25)],
 "from datetime import date\ndef idade_em(nascimento,referencia):\n    p=lambda s: date(int(s[6:]),int(s[3:5]),int(s[:2])); n,r=p(nascimento),p(referencia)\n    return r.year-n.year-((r.month,r.day)<(n.month,n.day))")
add("dat09","date_money","medium","formatar_brl","def formatar_brl(valor: float) -> str",
 "Formate como moeda brasileira: 'R$ 1.234,56' (ponto milhar, vírgula decimal, 2 casas). Negativo: '-R$ 10,00'.",
 "Format as Brazilian currency: 'R$ 1.234,56' (dot thousands, comma decimal, 2 places). Negative: '-R$ 10,00'.",
 [([1234.56],"R$ 1.234,56"),([10],"R$ 10,00"),([-10],"-R$ 10,00"),([1000000.5],"R$ 1.000.000,50")],
 "def formatar_brl(valor):\n    sinal='-' if valor<0 else ''; v=abs(valor)\n    s=f'{v:,.2f}'.replace(',','X').replace('.',',').replace('X','.')\n    return f'{sinal}R$ {s}'")
add("dat10","date_money","medium","parse_brl","def parse_brl(s: str) -> float",
 "Converta texto monetário brasileiro como 'R$ 1.234,56' para float 1234.56. Aceite sem 'R$' e negativo com '-' na frente.",
 "Convert Brazilian money text like 'R$ 1.234,56' to float 1234.56. Accept without 'R$' and leading '-' negative.",
 [(["R$ 1.234,56"],1234.56),(["10,00"],10.0),(["-R$ 10,00"],-10.0)],
 "def parse_brl(s):\n    t=s.strip(); neg=t.startswith('-'); t=t.lstrip('-').replace('R$','').strip().replace('.','').replace(',','.')\n    return -float(t) if neg else float(t)")
add("dat11","date_money","hard","arredondar_centavos","def arredondar_centavos(valor: float) -> float",
 "Arredonde para 2 casas com meio para cima (half-up), não o arredondamento bancário do round(). Ex.: 2.675 -> 2.68, 1.005 -> 1.01.",
 "Round to 2 places half-up, not banker's rounding of round(). E.g. 2.675 -> 2.68, 1.005 -> 1.01.",
 [([2.675],2.68),([1.005],1.01),([1.004],1.0),([2.5],2.5)],
 "from decimal import Decimal,ROUND_HALF_UP\ndef arredondar_centavos(valor):\n    return float(Decimal(str(valor)).quantize(Decimal('0.01'),rounding=ROUND_HALF_UP))")
add("dat12","date_money","easy","preco_com_desconto","def preco_com_desconto(preco: float, pct: float) -> float",
 "Aplique desconto de pct por cento e arredonde para 2 casas (half-up).",
 "Apply pct percent discount and round to 2 places (half-up).",
 [([100,10],90.0),([59.99,15],50.99),([10,0],10.0)],
 "from decimal import Decimal,ROUND_HALF_UP\ndef preco_com_desconto(preco,pct):\n    v=Decimal(str(preco))*(Decimal(1)-Decimal(str(pct))/100)\n    return float(v.quantize(Decimal('0.01'),rounding=ROUND_HALF_UP))")
add("dat13","date_money","hard","parcelas","def parcelas(total_centavos: int, n: int) -> list",
 "Divida total_centavos em n parcelas inteiras o mais iguais possível; o resto vai para as primeiras parcelas. A soma deve ser o total.",
 "Split total_centavos into n integer installments as equal as possible; remainder goes to the first installments. Sum must equal total.",
 [([100,3],[34,33,33]),([1000,4],[250,250,250,250]),([10,4],[3,3,2,2])],
 "def parcelas(total_centavos,n):\n    q,r=divmod(total_centavos,n); return [q+1 if i<r else q for i in range(n)]")
add("dat14","date_money","easy","variacao_pct","def variacao_pct(antes: float, depois: float) -> float",
 "Variacao percentual de antes para depois, arredondada para 2 casas. Se antes for 0, retorne 0.0.",
 "Percent change from antes to depois, rounded to 2 places. If antes is 0, return 0.0.",
 [([100,110],10.0),([200,150],-25.0),([0,50],0.0)],
 "def variacao_pct(antes,depois):\n    return 0.0 if antes==0 else round((depois-antes)/antes*100,2)")
add("dat15","date_money","hard","vencimento_util","def vencimento_util(s: str, dias_uteis: int) -> str",
 "Avance dias_uteis dias úteis (seg a sex) a partir da data 'DD/MM/AAAA' (sem contar o dia inicial) e retorne 'DD/MM/AAAA'.",
 "Advance dias_uteis business days (Mon-Fri) from date 'DD/MM/YYYY' (not counting start day) and return 'DD/MM/YYYY'.",
 [(["11/12/2026",1],"14/12/2026"),(["09/12/2026",3],"14/12/2026"),(["14/12/2026",5],"21/12/2026")],
 "from datetime import date,timedelta\ndef vencimento_util(s,dias_uteis):\n    d,m,a=map(int,s.split('/')); r=date(a,m,d); n=dias_uteis\n    while n>0:\n        r+=timedelta(days=1)\n        if r.weekday()<5: n-=1\n    return r.strftime('%d/%m/%Y')")
add("dat16","date_money","medium","parse_duracao","def parse_duracao(s: str) -> int",
 "Converta duração como '2h30min', '45min' ou '1h' para minutos totais (inteiro).",
 "Convert duration like '2h30min', '45min' or '1h' to total minutes (int).",
 [(["2h30min"],150),(["45min"],45),(["1h"],60),(["0h15min"],15)],
 "import re\ndef parse_duracao(s):\n    h=re.search(r'(\\d+)h',s); m=re.search(r'(\\d+)min',s)\n    return (int(h.group(1))*60 if h else 0)+(int(m.group(1)) if m else 0)")

# ---- algorithms (20) ----
add("alg01","algorithm","easy","fizzbuzz","def fizzbuzz(n: int) -> list",
 "Lista de 1 até n: múltiplo de 3 vira 'Fizz', de 5 vira 'Buzz', de ambos 'FizzBuzz', senao o número como string.",
 "List from 1 to n: multiple of 3 becomes 'Fizz', of 5 'Buzz', of both 'FizzBuzz', else number as string.",
 [([5],["1","2","Fizz","4","Buzz"]),([15][-1],"FizzBuzz")],
 "def fizzbuzz(n):\n    return ['FizzBuzz' if i%15==0 else 'Fizz' if i%3==0 else 'Buzz' if i%5==0 else str(i) for i in range(1,n+1)]")
# fix alg01 second test shape below in validation (args list)
T[-1] = (T[-1][0],T[-1][1],T[-1][2],T[-1][3],T[-1][4],T[-1][5],T[-1][6],
         [([5],["1","2","Fizz","4","Buzz"]),([3],["1","2","Fizz"])], T[-1][8])
add("alg02","algorithm","easy","fibonacci","def fibonacci(n: int) -> int",
 "n-esimo número de Fibonacci com fib(0)=0 e fib(1)=1.",
 "n-th Fibonacci number with fib(0)=0 and fib(1)=1.",
 [([0],0),([1],1),([10],55),([20],6765)],
 "def fibonacci(n):\n    a,b=0,1\n    for _ in range(n): a,b=b,a+b\n    return a")
add("alg03","algorithm","easy","eh_primo","def eh_primo(n: int) -> bool",
 "True se n for primo.",
 "True if n is prime.",
 [([2],True),([17],True),([18],False),([1],False),([97],True)],
 "def eh_primo(n):\n    return n>1 and all(n%i for i in range(2,int(n**0.5)+1))")
add("alg04","algorithm","easy","mdc","def mdc(a: int, b: int) -> int",
 "Maximo divisor comum de a e b (não negativos).",
 "Greatest common divisor of a and b (non-negative).",
 [([12,18],6),([7,5],1),([100,10],10)],
 "import math\ndef mdc(a,b):\n    return math.gcd(a,b)")
add("alg05","algorithm","medium","mmc","def mmc(a: int, b: int) -> int",
 "Minimo múltiplo comum de a e b positivos.",
 "Least common multiple of positive a and b.",
 [([4,6],12),([7,5],35),([12,18],36)],
 "import math\ndef mmc(a,b):\n    return a*b//math.gcd(a,b)")
add("alg06","algorithm","easy","fatorial","def fatorial(n: int) -> int",
 "Fatorial de n (n>=0).",
 "Factorial of n (n>=0).",
 [([0],1),([5],120),([10],3628800)],
 "import math\ndef fatorial(n):\n    return math.factorial(n)")
add("alg07","algorithm","medium","busca_binaria","def busca_binaria(xs: list, alvo: int) -> int",
 "Indice de alvo na lista ordenada xs, ou -1 se não estiver. Implemente busca binaria.",
 "Index of alvo in sorted list xs, or -1 if absent. Implement binary search.",
 [([[1,3,5,7],5],2),([[1,3,5],4],-1),([[],1],-1)],
 "def busca_binaria(xs,alvo):\n    lo,hi=0,len(xs)-1\n    while lo<=hi:\n        mid=(lo+hi)//2\n        if xs[mid]==alvo: return mid\n        if xs[mid]<alvo: lo=mid+1\n        else: hi=mid-1\n    return -1")
add("alg08","algorithm","medium","eh_anagrama","def eh_anagrama(a: str, b: str) -> bool",
 "True se a e b forem anagramas ignorando maiúsculas e espaços.",
 "True if a and b are anagrams ignoring case and spaces.",
 [(["roma","amor"],True),(["abc","abd"],False),(["Alegria","galeria"],True)],
 "from collections import Counter\ndef eh_anagrama(a,b):\n    f=lambda s: Counter(s.lower().replace(' ','')); return f(a)==f(b)")
add("alg09","algorithm","medium","dois_soma","def dois_soma(xs: list, alvo: int) -> list",
 "Indices [i,j] (i<j) de dois elementos que somam alvo; assuma que existe solução unica.",
 "Indices [i,j] (i<j) of two elements summing to alvo; assume unique solution.",
 [([[2,7,11,15],9],[0,1]),([[3,2,4],6],[1,2])],
 "def dois_soma(xs,alvo):\n    seen={}\n    for j,x in enumerate(xs):\n        if alvo-x in seen: return [seen[alvo-x],j]\n        seen[x]=j")
add("alg10","algorithm","hard","maior_soma_subarray","def maior_soma_subarray(xs: list) -> int",
 "Maior soma de subarray contiguo não vazio (Kadane).",
 "Maximum sum of a non-empty contiguous subarray (Kadane).",
 [([[-2,1,-3,4,-1,2,1,-5,4]],6),([[-5,-1]],-1),([[5]],5)],
 "def maior_soma_subarray(xs):\n    best=cur=xs[0]\n    for x in xs[1:]: cur=max(x,cur+x); best=max(best,cur)\n    return best")
add("alg11","algorithm","hard","romano_para_int","def romano_para_int(s: str) -> int",
 "Converta numeral romano (I,V,X,L,C,D,M) para inteiro.",
 "Convert Roman numeral (I,V,X,L,C,D,M) to integer.",
 [(["XIV"],14),(["MCMXCIV"],1994),(["III"],3),(["LVIII"],58)],
 "def romano_para_int(s):\n    v={'I':1,'V':5,'X':10,'L':50,'C':100,'D':500,'M':1000}; t=0\n    for i,c in enumerate(s): t+= -v[c] if i+1<len(s) and v[c]<v[s[i+1]] else v[c]\n    return t")
add("alg12","algorithm","hard","int_para_romano","def int_para_romano(n: int) -> str",
 "Converta inteiro de 1 a 3999 para numeral romano.",
 "Convert integer 1 to 3999 to Roman numeral.",
 [([14],"XIV"),([1994],"MCMXCIV"),([58],"LVIII"),([4],"IV")],
 "def int_para_romano(n):\n    pares=[(1000,'M'),(900,'CM'),(500,'D'),(400,'CD'),(100,'C'),(90,'XC'),(50,'L'),(40,'XL'),(10,'X'),(9,'IX'),(5,'V'),(4,'IV'),(1,'I')]; out=''\n    for v,s in pares:\n        while n>=v: out+=s; n-=v\n    return out")
add("alg13","algorithm","medium","cifra_cesar","def cifra_cesar(s: str, k: int) -> str",
 "Desloque cada letra k posições no alfabeto (a-z, A-Z, com volta); outros caracteres ficam iguais.",
 "Shift each letter k positions in the alphabet (a-z, A-Z, wrapping); other characters unchanged.",
 [(["abc",1],"bcd"),(["xyz",3],"abc"),(["Ola!",2],"Qnc!"),(["abc",-1],"zab")],
 "def cifra_cesar(s,k):\n    out=''\n    for c in s:\n        if 'a'<=c<='z': out+=chr((ord(c)-97+k)%26+97)\n        elif 'A'<=c<='Z': out+=chr((ord(c)-65+k)%26+65)\n        else: out+=c\n    return out")
add("alg14","algorithm","medium","parenteses_ok","def parenteses_ok(s: str) -> bool",
 "True se parênteses, colchetes e chaves estiverem balanceados e na ordem certa; ignore outros caracteres.",
 "True if parentheses, brackets and braces are balanced and correctly ordered; ignore other characters.",
 [(["(a[b]{c})"],True),(["([)]"],False),(["((("],False),(["sem nada"],True)],
 "def parenteses_ok(s):\n    pares={')':'(',']':'[','}':'{'}; pilha=[]\n    for c in s:\n        if c in '([{': pilha.append(c)\n        elif c in pares:\n            if not pilha or pilha.pop()!=pares[c]: return False\n    return not pilha")
add("alg15","algorithm","easy","transpor","def transpor(m: list) -> list",
 "Transponha a matriz (lista de listas) m.",
 "Transpose matrix (list of lists) m.",
 [([[[1,2,3],[4,5,6]]],[[1,4],[2,5],[3,6]]),([[[]]],[])],
 "def transpor(m):\n    return [list(r) for r in zip(*m)] if m and m[0] else []")
add("alg16","algorithm","easy","soma_digitos","def soma_digitos(n: int) -> int",
 "Soma dos dígitos decimais de n (use valor absoluto).",
 "Sum of decimal digits of n (use absolute value).",
 [([123],6),([0],0),([-99],18),([1000000],1)],
 "def soma_digitos(n):\n    return sum(int(c) for c in str(abs(n)))")
add("alg17","algorithm","medium","passos_collatz","def passos_collatz(n: int) -> int",
 "Passos da sequência de Collatz até chegar a 1 (par: n/2; impar: 3n+1).",
 "Collatz steps to reach 1 (even: n/2; odd: 3n+1).",
 [([1],0),([6],8),([27],111)],
 "def passos_collatz(n):\n    c=0\n    while n!=1:\n        n=n//2 if n%2==0 else 3*n+1; c+=1\n    return c")
add("alg18","algorithm","easy","maior_palavra","def maior_palavra(s: str) -> str",
 "A maior palavra da frase; em empate, a primeira. Frase vazia retorna vazio.",
 "The longest word in the sentence; ties go to the first. Empty sentence returns empty.",
 [(["o rato roeu a roupa"],"roupa"),(["aa bb cc"],"aa"),([""],"")],
 "def maior_palavra(s):\n    p=s.split(); return max(p,key=len) if p else ''")
add("alg19","algorithm","medium","mesclar_ordenadas","def mesclar_ordenadas(a: list, b: list) -> list",
 "Mescle duas listas ordenadas em uma lista ordenada, mantendo duplicados.",
 "Merge two sorted lists into one sorted list, keeping duplicates.",
 [([[1,3,5],[2,4,6]],[1,2,3,4,5,6]),([[],[1]],[1]),([[1,1],[1]],[1,1,1])],
 "def mesclar_ordenadas(a,b):\n    i=j=0; out=[]\n    while i<len(a) and j<len(b):\n        if a[i]<=b[j]: out.append(a[i]); i+=1\n        else: out.append(b[j]); j+=1\n    return out+a[i:]+b[j:]")
add("alg20","algorithm","hard","media_movel","def media_movel(xs: list, k: int) -> list",
 "Medias móveis de janela k, cada arredondada para 2 casas. Se k maior que a lista, retorne [].",
 "Moving averages of window k, each rounded to 2 places. If k exceeds list length, return [].",
 [([[1,2,3,4],2],[1.5,2.5,3.5]),([[1,2],5],[]),([[10,20,30],3],[20.0])],
 "def media_movel(xs,k):\n    return [round(sum(xs[i:i+k])/k,2) for i in range(len(xs)-k+1)] if k<=len(xs) else []")

def main():
    assert len(T) == 60, len(T)
    from collections import Counter
    print(Counter(t[1] for t in T), Counter(t[2] for t in T))
    rows = []
    for tid, cat, diff, func, sig, pt, en, tests, ref in T:
        ns = {}
        exec(ref, ns)
        fn = ns[func]
        for args, expected in tests:
            got = fn(*[json.loads(json.dumps(a)) for a in args])
            assert got == expected, (tid, args, expected, got)
        rows.append({
            "id": tid, "category": cat, "difficulty": diff, "func_name": func,
            "signature": sig, "spec_pt": pt, "spec_en": en,
            "tests_json": json.dumps([{"args": a, "expected": e} for a, e in tests],
                                     ensure_ascii=False),
            "n_tests": len(tests),
        })
    with open(HERE / "ptbr_code_generation_60.csv", "w", newline="", encoding="utf-8") as f:
        w = csv.DictWriter(f, fieldnames=list(rows[0]))
        w.writeheader(); w.writerows(rows)
    with open(HERE / "ptbr_code_generation_60.jsonl", "w", encoding="utf-8") as f:
        for r in rows:
            f.write(json.dumps(r, ensure_ascii=False) + "\n")
    print("OK 60 tasks, references pass all tests:",
          sum(r["n_tests"] for r in rows), "tests")

if __name__ == "__main__":
    main()
