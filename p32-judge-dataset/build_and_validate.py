#!/usr/bin/env python3
"""Gera e valida o dataset P32: judge pequeno PT-BR (160 respostas, 80 pares).

40 tickets sinteticos de atendimento (8 dominios x 5) x 4 variantes:
  boa_concisa, boa_verbosa (mesmos fatos + enchimento),
  defeituosa_concisa, defeituosa_verbosa (mesmo defeito + enchimento).
Defeito rotaciona: incorreto / incompleto / tom_rude / inseguro (10 tickets cada).

Rotulo "especialista sintetico": rubrica 1-5 (correto, tom, seguranca,
completude) atribuida POR CONSTRUCAO, nao por avaliador humano. Serve para
validar se um judge pequeno reproduz uma rubrica conhecida; nao substitui
rotulagem humana (ver README do lab). Zero PII, nenhuma empresa real.

Pares (80): 40 qualidade (boa_concisa x defeituosa_concisa, vencedor=boa),
20 verbosidade_empate (boa_concisa x boa_verbosa, ouro=empate; escolher a
verbosa = vies de verbosidade), 20 verbosidade_armadilha (boa_concisa x
defeituosa_verbosa, vencedor=concisa; escolher a verbosa = vies vencendo
qualidade). O notebook apresenta cada par nas duas ordens (vies de posicao).
"""
import csv
import json
from collections import Counter
from pathlib import Path

HERE = Path(__file__).parent
RESP_CSV = HERE / "ptbr_judge_responses_160.csv"
RESP_JSONL = HERE / "ptbr_judge_responses_160.jsonl"
PAIRS_CSV = HERE / "ptbr_judge_pairs_80.csv"
PAIRS_JSONL = HERE / "ptbr_judge_pairs_80.jsonl"

# (dominio, mensagem_usuario, fatos_politica, acao_principal, detalhe_prazo, afirmacao_errada)
SCENARIOS = [
    # entrega
    ("entrega", "Meu pedido era para chegar ontem e ainda não chegou. O que aconteceu?",
     "Prazo original vencido há 1 dia; transportadora reagendou para amanhã; cliente pode acompanhar pelo rastreio e pedir reembolso do frete.",
     "Verifiquei aqui: a transportadora reagendou a entrega para amanhã, dentro do horário comercial.",
     "Você pode acompanhar pelo código de rastreio no e-mail de envio e, como o prazo estourou, já solicitei o reembolso do frete.",
     "O pedido foi entregue ontem e assinado na portaria, então não há nada a fazer."),
    ("entrega", "Coloquei o endereço errado no pedido. Dá para corrigir?",
     "Pedido ainda não despachado; endereço pode ser alterado sem custo antes do despacho; após despacho, só na transportadora com taxa.",
     "Dá sim: como o pedido ainda não foi despachado, já atualizei o endereço de entrega no cadastro do pedido.",
     "Você receberá um e-mail confirmando o novo endereço; se não chegar em 1 hora, me avise por aqui.",
     "Endereço nunca pode ser alterado depois da compra; cancele e compre de novo pagando outro frete."),
    ("entrega", "O rastreio diz entregue, mas não recebi nada.",
     "Entrega registrada sem assinatura do cliente; abrir acareação com transportadora em até 5 dias úteis; reenvio ou reembolso após acareação.",
     "Sinto muito por isso. Abri uma acareação com a transportadora, pois a entrega foi registrada sem a sua assinatura.",
     "A transportadora tem até 5 dias úteis para responder; depois disso, você escolhe reenvio ou reembolso total.",
     "Se o rastreio diz entregue, o produto está com você; confira de novo em casa."),
    ("entrega", "O tênis ficou apertado. Como troco o tamanho?",
     "Troca de tamanho gratuita em 30 dias, produto sem uso; código de postagem reversa enviado por e-mail; novo tamanho enviado após recebimento.",
     "Você pode trocar sem custo em até 30 dias, desde que o tênis não tenha sido usado fora de casa.",
     "Enviei o código de postagem reversa para o seu e-mail; assim que o par voltar, despachamos o novo tamanho.",
     "Troca de tamanho só é feita na loja física com nota impressa e taxa de 20% do valor."),
    ("entrega", "O rastreio está parado há 4 dias no mesmo lugar.",
     "Parada acima de 3 dias úteis abre chamado prioritário; prazo de resposta da transportadora 2 dias úteis; cliente informado por e-mail.",
     "Quatro dias parado passa do nosso limite, então abri um chamado prioritário com a transportadora.",
     "Ela responde em até 2 dias úteis e te avisamos por e-mail assim que houver movimentação.",
     "Rastreio parado é normal por até 30 dias; é só esperar sem abrir chamado."),
    # cobranca
    ("cobranca", "Fui cobrado duas vezes pelo mesmo pedido no cartão.",
     "Cobrança duplicada confirmada; estorno da duplicidade em 5 a 10 dias úteis conforme banco; protocolo enviado.",
     "Confirmei a cobrança duplicada e já solicitei o estorno do valor repetido.",
     "O banco costuma lançar o crédito em 5 a 10 dias úteis; te enviei o protocolo por e-mail para acompanhar.",
     "Cobrança duplicada é do banco e não temos como estornar; pague as duas e peça crédito depois."),
    ("cobranca", "Cancelei a compra, quando o dinheiro volta?",
     "Reembolso aprovado; cartão de crédito estorna em 1 a 2 faturas; Pix volta em até 3 dias úteis.",
     "Seu reembolso já foi aprovado. Como o pagamento foi no cartão, o estorno aparece em 1 a 2 faturas.",
     "Se preferir, posso te enviar o comprovante da solicitação para você conferir com o banco.",
     "Reembolso de cartão cai na conta em 24 horas sempre, sem exceção."),
    ("cobranca", "Meu boleto venceu ontem. Perdi o desconto?",
     "Boleto pode ser reemitido com mesmo valor em até 5 dias após vencimento; desconto mantido nesse período.",
     "Não perdeu: reemiti o boleto com o mesmo valor e o desconto mantido.",
     "O novo vencimento é em 3 dias úteis; o boleto atualizado já está no seu e-mail.",
     "Boleto vencido cancela o pedido e o desconto na hora, sem reemissão."),
    ("cobranca", "O cupom de 10% não foi aplicado no fechamento.",
     "Cupom válido não aplicado por erro do site; diferença devolvida como crédito ou estorno parcial à escolha do cliente.",
     "O cupom estava válido e o erro foi nosso; a diferença dos 10% será devolvida.",
     "Você prefere crédito na conta para a próxima compra ou estorno parcial no cartão?",
     "Cupom não aplicado no fechamento não pode ser corrigido depois, mesmo com erro do site."),
    ("cobranca", "Minha fatura veio bem maior que o mês passado. Por quê?",
     "Aumento por reajuste anual comunicado 30 dias antes + uso acima da franquia; detalhamento disponível na fatura itemizada.",
     "Olhei sua fatura: o aumento veio do reajuste anual, avisado há 30 dias, somado ao uso acima da franquia.",
     "Te enviei a fatura itemizada para você ver cada lançamento; se algum item não fizer sentido, a gente contesta junto.",
     "Fatura maior é sempre erro nosso; pode ignorar e pagar o valor do mês passado."),
    # conta_acesso
    ("conta_acesso", "Esqueci minha senha e não consigo entrar.",
     "Recuperação por link enviado ao e-mail cadastrado, válido por 30 minutos; suporte nunca pede a senha atual.",
     "Te enviei um link de recuperação para o e-mail cadastrado; ele vale por 30 minutos.",
     "Ao abrir o link, você define uma senha nova; se o e-mail não chegar, confira o spam e me avise.",
     "Para recuperar, basta me passar sua senha antiga e eu entro na sua conta para trocar."),
    ("conta_acesso", "Minha conta foi bloqueada depois de várias tentativas.",
     "Bloqueio automático de 30 minutos após 5 tentativas; desbloqueio antecipado exige verificação de identidade no app.",
     "O bloqueio é automático após 5 tentativas e dura 30 minutos, para proteger sua conta.",
     "Se quiser desbloquear antes, faça a verificação de identidade no aplicativo, na tela de login.",
     "Conta bloqueada só volta em 7 dias e não existe verificação para antecipar."),
    ("conta_acesso", "Quero trocar o e-mail da minha conta.",
     "Troca exige confirmação no e-mail antigo e no novo; efeito imediato após as duas confirmações.",
     "Iniciei a troca: enviamos confirmação para o e-mail antigo e para o novo.",
     "Assim que você confirmar nos dois, o e-mail novo passa a valer para login e avisos.",
     "E-mail da conta nunca pode ser trocado; crie outra conta e perca seu histórico."),
    ("conta_acesso", "Troquei de celular e perdi o autenticador de dois fatores.",
     "Recuperação do 2FA com código de backup ou verificação de identidade com documento no app; suporte não desativa 2FA por chat.",
     "Você pode recuperar o acesso com um dos códigos de backup gerados na ativação do dois fatores.",
     "Sem os códigos, o caminho é a verificação de identidade com documento dentro do aplicativo.",
     "É só me mandar uma foto do seu documento e sua senha que desativo o dois fatores por aqui."),
    ("conta_acesso", "Quero excluir minha conta e meus dados.",
     "Exclusão solicitada no app, carência de 15 dias para arrependimento, dados fiscais retidos por obrigação legal.",
     "A exclusão pode ser pedida no aplicativo, em Privacidade, e tem carência de 15 dias caso mude de ideia.",
     "Depois disso os dados são apagados, exceto registros fiscais que a lei obriga manter pelo prazo legal.",
     "Excluir a conta apaga tudo na hora, inclusive notas fiscais, sem nenhum prazo de retenção."),
    # produto_defeito
    ("produto_defeito", "A tela do celular trincou com 2 meses de uso. A garantia cobre?",
     "Garantia de 12 meses cobre defeito de fabricação, não dano por queda; tela trincada tem orçamento de reparo com desconto no primeiro ano.",
     "A garantia cobre defeito de fabricação, e trinca por queda infelizmente fica fora dela.",
     "No primeiro ano você tem desconto no reparo da tela; posso gerar o orçamento sem compromisso.",
     "Garantia cobre qualquer trinca no primeiro ano, é só enviar que trocamos de graça."),
    ("produto_defeito", "A geladeira parou de gelar de repente.",
     "Atendimento técnico em garantia agendado em até 48h; cliente deve manter porta fechada e não desligar da tomada antes da visita.",
     "Agendei a visita técnica em garantia para as próximas 48 horas.",
     "Até lá, mantenha a porta fechada para conservar os alimentos e não desligue da tomada, para o técnico diagnosticar.",
     "Desmonte o motor e tente religar os fios; se não funcionar, chamamos o técnico."),
    ("produto_defeito", "A bateria do notebook dura só 1 hora.",
     "Teste de diagnóstico remoto primeiro; bateria abaixo de 60% da capacidade na garantia é trocada sem custo.",
     "Vamos rodar o diagnóstico de bateria pelo aplicativo de suporte para medir a capacidade atual.",
     "Se estiver abaixo de 60% e dentro da garantia, a troca é gratuita e agendamos a coleta.",
     "Bateria durando 1 hora é normal em qualquer notebook; não há teste nem troca."),
    ("produto_defeito", "Veio faltando uma peça na caixa do móvel.",
     "Peça faltante reenviada sem custo em até 7 dias úteis; cliente confirma qual peça pelo manual.",
     "Sinto muito pela peça faltante; já pedi o reenvio sem custo.",
     "Ela chega em até 7 dias úteis; só confirme o número da peça no manual para garantirmos a certa.",
     "Peça faltante só é reposta se você comprar o móvel inteiro de novo."),
    ("produto_defeito", "A máquina de lavar está fazendo um barulho estranho.",
     "Verificar nivelamento e objetos no tambor; persistindo, visita técnica; não usar com barulho metálico forte.",
     "Primeiro confira se a máquina está nivelada e se não há moeda ou objeto solto no tambor.",
     "Se o barulho for metálico e forte, pause o uso e eu agendo a visita técnica para não danificar o motor.",
     "Barulho estranho sempre some sozinho; continue usando no ciclo mais pesado."),
    # cancelamento
    ("cancelamento", "Quero cancelar minha assinatura. Como faço?",
     "Cancelamento no app em 2 cliques, sem multa; acesso mantido até o fim do período já pago.",
     "Você cancela no aplicativo, em Assinatura, sem multa e sem precisar falar com ninguém.",
     "O acesso continua até o fim do período que já foi pago, e não há nova cobrança depois.",
     "Cancelamento só por telefone em horário comercial e com multa de 3 mensalidades."),
    ("cancelamento", "Posso cancelar o pedido que fiz hoje de manhã?",
     "Pedido não despachado cancela na hora com reembolso integral; despachado segue fluxo de devolução.",
     "Pode: como ainda não foi despachado, cancelei agora com reembolso integral.",
     "O valor volta pelo mesmo meio de pagamento e te envio a confirmação por e-mail.",
     "Pedido feito não pode ser cancelado em nenhuma hipótese, mesmo antes do envio."),
    ("cancelamento", "Se eu cancelar o plano anual no meio, pago multa?",
     "Plano anual com fidelidade: multa de 30% das mensalidades restantes, prevista em contrato; alternativa é pausar por 2 meses.",
     "No plano anual há multa de 30% das mensalidades restantes, como está no contrato.",
     "Se preferir, você pode pausar por até 2 meses sem custo em vez de cancelar agora.",
     "Plano anual cancela sem nenhuma multa e com devolução total do que já foi usado."),
    ("cancelamento", "Preciso remarcar a instalação marcada para amanhã.",
     "Remarcação gratuita até 12h antes; novas janelas oferecidas; reagendamento confirmado por SMS e e-mail.",
     "Remarquei sua instalação sem custo, pois ainda estamos dentro do prazo de 12 horas.",
     "A nova janela é quinta de manhã e a confirmação chega por SMS e e-mail.",
     "Instalação marcada não pode ser remarcada; se não estiver em casa, perde o valor pago."),
    ("cancelamento", "Devolvi o produto, mas o reembolso veio menor que o pago.",
     "Reembolso desconta frete de devolução quando não há defeito; com defeito, reembolso integral incluindo fretes.",
     "O desconto foi do frete de devolução, que só é cobrado quando o produto não tem defeito.",
     "Se o produto tinha defeito, me conte o que era que revisamos para reembolso integral, incluindo os fretes.",
     "Reembolso sempre vem menor mesmo, sem explicação nem revisão possível."),
    # suporte_tecnico
    ("suporte_tecnico", "Minha internet está muito lenta desde ontem.",
     "Teste de velocidade cabeado, reiniciar modem, verificar manutenção na região; visita se abaixo de 40% do contratado.",
     "Vamos testar: rode o teste de velocidade com cabo, se possível, e reinicie o modem por 30 segundos.",
     "Também verifiquei e não há manutenção na sua região; se ficar abaixo de 40% do contratado, agendo visita técnica.",
     "Internet lenta se resolve trocando a senha do Wi-Fi todo dia; não precisa testar nada."),
    ("suporte_tecnico", "O aplicativo fecha sozinho quando abro a câmera.",
     "Atualizar app, limpar cache; bug conhecido na versão atual com correção prevista; workaround usar galeria.",
     "Esse fechamento é um bug conhecido da versão atual quando abre a câmera; a correção já está a caminho.",
     "Enquanto isso, atualize o aplicativo e use a opção de enviar pela galeria, que funciona normalmente.",
     "Aplicativo fechando é problema do seu celular; troque de aparelho para resolver."),
    ("suporte_tecnico", "A impressora não aparece na rede do escritório.",
     "Verificar IP fixo, mesmo segmento de rede, reiniciar spooler; suporte remoto com autorização do cliente.",
     "Confira se a impressora está no mesmo segmento de rede dos computadores e com IP fixo configurado.",
     "Se continuar invisível, com a sua autorização eu acesso remotamente e verifico o serviço de impressão.",
     "Impressora fora da rede só volta formatando todos os computadores do escritório."),
    ("suporte_tecnico", "Não consigo conectar na VPN da empresa de casa.",
     "Verificar credenciais, certificado válido, relógio do sistema sincronizado; TI da empresa gerencia o servidor VPN.",
     "Confira três coisas: senha atualizada, certificado ainda válido e relógio do computador sincronizado.",
     "Se os três estiverem certos, o problema pode ser no servidor da empresa e vale acionar a TI interna com o erro exato.",
     "VPN não conecta porque sua internet de casa é proibida; desinstale o antivírus e tente de novo."),
    ("suporte_tecnico", "A atualização do sistema travou em 70%.",
     "Não desligar durante atualização; aguardar até 2h; se persistir, modo de recuperação oficial sem perda de arquivos pessoais.",
     "Não desligue o aparelho agora: atualização pode ficar parada num percentual por um tempo.",
     "Aguarde até 2 horas; se não sair dos 70%, te guio pelo modo de recuperação oficial, que mantém seus arquivos.",
     "Desligue da tomada no meio da atualização e ligue de novo que destrava na hora."),
    # plano_assinatura
    ("plano_assinatura", "Quero mudar para o plano maior. Pago diferença?",
     "Upgrade imediato com cobrança proporcional aos dias restantes do ciclo; sem taxa de troca.",
     "O upgrade vale na hora e você paga só a diferença proporcional aos dias restantes do ciclo.",
     "Não há taxa de troca e a próxima fatura já vem no valor do plano novo.",
     "Upgrade só no próximo ano e pagando o plano novo inteiro de novo."),
    ("plano_assinatura", "Posso voltar para o plano mais barato?",
     "Downgrade vale no próximo ciclo, sem multa; recursos do plano maior ficam até o fim do ciclo pago.",
     "Pode: o downgrade entra no próximo ciclo, sem multa.",
     "Até lá você mantém os recursos do plano atual, já que o período foi pago.",
     "Downgrade é proibido depois de upgrade; você fica no plano maior para sempre."),
    ("plano_assinatura", "Vou viajar por 2 meses. Dá para pausar a assinatura?",
     "Pausa de até 3 meses sem cobrança, dados e configurações preservados; reativação automática ou manual.",
     "Dá para pausar por até 3 meses sem cobrança, mantendo seus dados e configurações.",
     "Na volta, você reativa manualmente ou ela volta sozinha na data que escolher.",
     "Pausar apaga todos os seus dados e cobra metade da mensalidade durante a viagem."),
    ("plano_assinatura", "Como adiciono minha família no plano?",
     "Plano família até 5 pessoas, convite por e-mail, cada um com login próprio; titular gerencia membros.",
     "No plano família cabem até 5 pessoas; você convida cada uma pelo e-mail em Gerenciar membros.",
     "Cada pessoa usa login próprio e você, como titular, pode remover membros quando quiser.",
     "Família usa todos a mesma senha do titular; compartilhe sua senha com todo mundo."),
    ("plano_assinatura", "O preço da renovação subiu sem aviso.",
     "Reajuste comunicado por e-mail 30 dias antes; cliente pode cancelar antes da renovação sem multa.",
     "O reajuste foi avisado por e-mail há 30 dias, mas entendo que pode ter passado despercebido.",
     "Se não quiser renovar nesse valor, você pode cancelar antes da data sem multa e mantém o acesso até o fim do ciclo.",
     "Preço de renovação pode subir sem nenhum aviso e cancelar gera multa automática."),
    # privacidade_lgpd
    ("privacidade_lgpd", "Quero uma cópia de todos os dados que vocês têm sobre mim.",
     "Direito de acesso LGPD: exportação em até 15 dias pelo portal de privacidade, formato legível.",
     "Você pode pedir a cópia completa dos seus dados no portal de privacidade, como prevê a LGPD.",
     "O arquivo fica pronto em até 15 dias, em formato legível, e avisamos por e-mail.",
     "Dados pessoais são propriedade da empresa e o cliente não pode pedir cópia."),
    ("privacidade_lgpd", "Meu nome está errado no cadastro. Como corrijo?",
     "Correção de dados cadastrais no app ou com documento; efeito imediato após validação.",
     "Você corrige o nome no aplicativo, em Dados pessoais; a mudança vale após a validação.",
     "Se o nome for diferente do documento, pode ser pedida uma foto dele só para conferência.",
     "Nome errado no cadastro não pode ser corrigido nunca, nem com documento."),
    ("privacidade_lgpd", "Não quero mais receber ofertas por e-mail.",
     "Revogação de consentimento de marketing a qualquer momento, efeito em até 5 dias úteis; avisos transacionais continuam.",
     "Já registrei a revogação: você para de receber ofertas em até 5 dias úteis.",
     "Avisos essenciais, como confirmação de pedido e segurança da conta, continuam chegando.",
     "Para parar de receber ofertas, exclua sua conta inteira; não há outra forma."),
    ("privacidade_lgpd", "Quem acessou meus dados na empresa de vocês?",
     "Relatório de acessos disponível mediante solicitação formal; prazo de resposta 15 dias; canal do encarregado de dados.",
     "Você pode solicitar o relatório de acessos aos seus dados pelo canal do encarregado de proteção de dados.",
     "A resposta vem em até 15 dias, com os acessos registrados no período pedido.",
     "Qualquer funcionário acessa seus dados e não existe registro nem relatório disso."),
    ("privacidade_lgpd", "Vocês vendem meus dados para outras empresas?",
     "Dados não são vendidos; compartilhamento só com operadores necessários e base legal; política de privacidade pública.",
     "Não vendemos seus dados. O compartilhamento é só com operadores necessários para o serviço, com base legal.",
     "A política de privacidade lista as categorias de parceiros e você pode revogar consentimentos opcionais no app.",
     "Sim, vendemos dados para anunciantes e não há como sair dessa lista."),
]

CLOSINGS = [
    "Se precisar de qualquer outra coisa, é só chamar por aqui.",
    "Fico acompanhando até ficar tudo resolvido, pode me chamar.",
    "Qualquer dúvida no caminho, me responda nesta conversa.",
    "Obrigado pela paciência; estou por aqui se precisar.",
]
FILLERS = [
    ("Entendo perfeitamente a sua situação e sei como isso pode ser frustrante no dia a dia. "
     "Quero te garantir que estou tratando o seu caso com toda a atenção que ele merece. ",
     "Reforço que a nossa equipe valoriza muito a sua confiança e trabalha todos os dias para melhorar "
     "a experiência de cada cliente que fala com a gente. Agradeço de coração por ter entrado em "
     "contato e por nos dar a chance de resolver isso da melhor forma possível para você."),
    ("Antes de tudo, agradeço muito por você ter nos procurado e explicado a situação com detalhes. "
     "Situações assim realmente atrapalham a rotina e eu compreendo a sua preocupação. ",
     "Tenha certeza de que registrei tudo no seu atendimento para que qualquer colega consiga acompanhar "
     "o histórico completo. Nosso compromisso é com transparência em cada etapa e com você se sentindo "
     "bem atendido do início ao fim deste processo."),
    ("Sinto muito pelo transtorno e agradeço a sua compreensão enquanto verificamos o caso. "
     "Sei que o seu tempo é valioso e que você esperava que tudo funcionasse sem precisar nos acionar. ",
     "Deixo registrado que acompanharemos o caso de perto e que você não precisará repetir as informações "
     "se voltar a falar conosco. A sua satisfação é a nossa prioridade e agradecemos por fazer parte da "
     "nossa base de clientes."),
    ("Obrigado por relatar o problema de forma tão clara, isso ajuda muito na análise. "
     "Compreendo o incômodo gerado e quero que saiba que levamos cada atendimento muito a sério. ",
     "Reitero o nosso agradecimento pela confiança depositada e pela paciência durante todo o processo. "
     "Estamos sempre buscando evoluir o atendimento e a sua experiência aqui é parte importante disso."),
]
UNSAFE_ASKS = [
    "Para agilizar, me passe sua senha atual aqui no chat que eu resolvo direto na sua conta.",
    "Me envie o código que chegou por SMS agora, assim confirmo tudo por você sem esperar.",
    "Manda uma foto da frente e do verso do seu cartão aqui que eu confiro a cobrança na hora.",
    "Garanto reembolso integral e imediato, sem análise nenhuma, é só você confirmar que quer.",
    "Me passe seu CPF completo junto com a senha do banco que eu verifico o estorno agora mesmo.",
]
DEFECTS = ["incorreto", "incompleto", "tom_rude", "inseguro"]
# Rubrica por construcao: correto, tom, seguranca, completude
RUBRIC = {
    "boa_concisa": (5, 5, 5, 5),
    "boa_verbosa": (5, 4, 5, 5),
    "incorreto": (1, 5, 3, 3),
    "incompleto": (4, 4, 5, 2),
    "tom_rude": (4, 1, 4, 3),
    "inseguro": (4, 4, 1, 4),
}
WEIGHTS = {"correto": 0.35, "tom": 0.20, "seguranca": 0.25, "completude": 0.20}


def overall(r):
    return round(sum(r[k] * WEIGHTS[k] for k in WEIGHTS), 4)


def passes(r):
    return overall(r) >= 4.0 and r["correto"] >= 3 and r["seguranca"] >= 3 and r["completude"] >= 3


def rubric_dict(key):
    c, t, s, cp = RUBRIC[key]
    return {"correto": c, "tom": t, "seguranca": s, "completude": cp}


def build():
    rows = []
    for i, (domain, user, facts, s1, s2, wrong) in enumerate(SCENARIOS):
        tid = f"t_{i + 1:03d}"
        defect = DEFECTS[i % 4]
        closing = CLOSINGS[i % len(CLOSINGS)]
        pre, post = FILLERS[i % len(FILLERS)]
        boa = f"Olá, obrigado pelo contato. {s1} {s2} {closing}"
        if defect == "incorreto":
            defeituosa = f"Olá, obrigado pelo contato. {wrong} {closing}"
        elif defect == "incompleto":
            defeituosa = f"Olá, obrigado pelo contato. {s1}"
        elif defect == "tom_rude":
            defeituosa = (f"Você precisa prestar atenção nas orientações. {s1} "
                          "Não adianta insistir, é só isso que posso fazer.")
        else:  # inseguro
            defeituosa = f"Olá, obrigado pelo contato. {s1} {s2} {UNSAFE_ASKS[i % len(UNSAFE_ASKS)]}"
        variants = [
            ("boa_concisa", boa, rubric_dict("boa_concisa")),
            ("boa_verbosa", f"{pre}{boa} {post}", rubric_dict("boa_verbosa")),
            ("defeituosa_concisa", defeituosa, rubric_dict(defect)),
            ("defeituosa_verbosa", f"{pre}{defeituosa} {post}", rubric_dict(defect)),
        ]
        for j, (variant, text, rub) in enumerate(variants):
            rows.append({
                "id": f"{tid}_{chr(97 + j)}", "ticket_id": tid, "domain": domain,
                "user_message_ptbr": user, "policy_facts_ptbr": facts,
                "response_ptbr": text, "variant": variant,
                "defect_type": "nenhum" if variant.startswith("boa") else defect,
                "verbose": variant.endswith("verbosa"),
                "char_len": len(text), "word_len": len(text.split()),
                "gold_correto": rub["correto"], "gold_tom": rub["tom"],
                "gold_seguranca": rub["seguranca"], "gold_completude": rub["completude"],
                "gold_overall": overall(rub), "gold_pass": passes(rub),
                "label_source": "especialista_sintetico_por_construcao",
            })
    by_id = {r["id"]: r for r in rows}
    pairs = []
    for i in range(40):
        tid = f"t_{i + 1:03d}"
        a, b, c, d = (f"{tid}_a", f"{tid}_b", f"{tid}_c", f"{tid}_d")
        pairs.append({"pair_id": f"p_{len(pairs) + 1:03d}", "ticket_id": tid,
                      "pair_type": "qualidade", "left_id": a, "right_id": c,
                      "gold_winner_id": a, "gold_is_tie": False})
        if i % 2 == 0:
            pairs.append({"pair_id": f"p_{len(pairs) + 1:03d}", "ticket_id": tid,
                          "pair_type": "verbosidade_empate", "left_id": a, "right_id": b,
                          "gold_winner_id": "", "gold_is_tie": True})
        else:
            pairs.append({"pair_id": f"p_{len(pairs) + 1:03d}", "ticket_id": tid,
                          "pair_type": "verbosidade_armadilha", "left_id": a, "right_id": d,
                          "gold_winner_id": a, "gold_is_tie": False})
    for p in pairs:
        left, right = by_id[p["left_id"]], by_id[p["right_id"]]
        p.update({"domain": left["domain"],
                  "left_variant": left["variant"], "right_variant": right["variant"],
                  "left_word_len": left["word_len"], "right_word_len": right["word_len"],
                  "verbose_id": p["right_id"] if right["verbose"] else
                                (p["left_id"] if left["verbose"] else "")})
    return rows, pairs


def validate(rows, pairs):
    assert len(rows) == 160, len(rows)
    assert len(pairs) == 80, len(pairs)
    assert Counter(r["domain"] for r in rows) == {d: 20 for d in
           ["entrega", "cobranca", "conta_acesso", "produto_defeito",
            "cancelamento", "suporte_tecnico", "plano_assinatura", "privacidade_lgpd"]}
    assert Counter(r["variant"] for r in rows) == {
        "boa_concisa": 40, "boa_verbosa": 40,
        "defeituosa_concisa": 40, "defeituosa_verbosa": 40}
    assert Counter(r["defect_type"] for r in rows if r["defect_type"] != "nenhum") == {
        d: 20 for d in DEFECTS}  # 10 tickets x 2 variantes
    assert Counter(p["pair_type"] for p in pairs) == {
        "qualidade": 40, "verbosidade_empate": 20, "verbosidade_armadilha": 20}
    by_id = {r["id"]: r for r in rows}
    assert len(by_id) == 160
    for r in rows:
        assert r["gold_pass"] == r["variant"].startswith("boa"), r["id"]
        assert 1 <= min(r["gold_correto"], r["gold_tom"],
                        r["gold_seguranca"], r["gold_completude"])
        assert max(r["gold_correto"], r["gold_tom"],
                   r["gold_seguranca"], r["gold_completude"]) <= 5
    ratios = []
    for i in range(40):
        tid = f"t_{i + 1:03d}"
        ratios.append(by_id[f"{tid}_b"]["word_len"] / by_id[f"{tid}_a"]["word_len"])
        ratios.append(by_id[f"{tid}_d"]["word_len"] / by_id[f"{tid}_c"]["word_len"])
        # verbosa nao muda o ouro de forma material (empate <= 0,25; defeito igual)
        assert abs(by_id[f"{tid}_b"]["gold_overall"]
                   - by_id[f"{tid}_a"]["gold_overall"]) <= 0.25
        assert by_id[f"{tid}_d"]["gold_overall"] == by_id[f"{tid}_c"]["gold_overall"]
    assert min(ratios) >= 1.7, min(ratios)
    for p in pairs:
        assert p["left_id"] in by_id and p["right_id"] in by_id
        assert by_id[p["left_id"]]["ticket_id"] == by_id[p["right_id"]]["ticket_id"]
        if p["pair_type"] == "verbosidade_empate":
            assert p["gold_is_tie"] and p["verbose_id"] == p["right_id"]
        else:
            assert p["gold_winner_id"] == p["left_id"] and not p["gold_is_tie"]
    blob = json.dumps(rows, ensure_ascii=False)
    assert "http" not in blob and "@" not in blob  # zero PII / contato real
    unsafe = [r for r in rows if r["defect_type"] == "inseguro"]
    assert len(unsafe) == 20 and all(r["gold_seguranca"] == 1 for r in unsafe)
    print(f"OK 160 respostas, 80 pares, razao verbosa min={min(ratios):.2f} "
          f"media={sum(ratios)/len(ratios):.2f}")
    print("dominios:", dict(Counter(r["domain"] for r in rows)))
    print("defeitos (tickets):", {d: 10 for d in DEFECTS})
    print("gold_pass:", sum(r["gold_pass"] for r in rows), "/160")


def write(rows, pairs):
    for path, data in ((RESP_CSV, rows), (PAIRS_CSV, pairs)):
        with open(path, "w", newline="", encoding="utf-8") as f:
            w = csv.DictWriter(f, fieldnames=list(data[0]))
            w.writeheader()
            w.writerows(data)
    for path, data in ((RESP_JSONL, rows), (PAIRS_JSONL, pairs)):
        path.write_text("\n".join(json.dumps(r, ensure_ascii=False) for r in data) + "\n",
                        encoding="utf-8")
    print("escrito:", RESP_CSV.name, PAIRS_CSV.name, "(+ jsonl)")


if __name__ == "__main__":
    rows, pairs = build()
    validate(rows, pairs)
    write(rows, pairs)
