"""P18 — corpus sintetico PT-BR de documentacao de API/SDK + 100 perguntas.

Produto ficticio "LojaAPI" e SDK "loja-sdk": nenhum nome de empresa real,
zero PII. 60 chunks (6 areas x 10) com documentos irmaos parecidos de
proposito (endpoint vs funcao SDK do mesmo assunto, erros vizinhos, v1 vs v2)
para a busca nao saturar. 100 perguntas: direct 30, paraphrase 30,
identifier_exact 25, ambiguous 15 (irmao plausivel + detalhe distintivo).

Uso: python3 build_and_validate.py  (gera CSV/JSONL e valida tudo)
"""
import csv
import json
import re
import unicodedata
from collections import Counter
from pathlib import Path

HERE = Path(__file__).parent

# (area, kind, identifier, title, topico, parafrase, descricao, detalhes)
DOCS = [
    # ---------------- autenticacao ----------------
    ("autenticacao", "endpoint", "POST /v2/auth/login", "Login de usuario",
     "o login de usuario", "entrar com e-mail e senha e receber um token de acesso",
     "Autentica um usuario com e-mail e senha e devolve um par de tokens JWT.",
     "Parametros obrigatorios: email e senha. Retorna access_token com validade de 15 minutos e refresh_token de 30 dias. Apos 5 tentativas erradas a conta bloqueia por 10 minutos e a resposta e 423."),
    ("autenticacao", "endpoint", "POST /v2/auth/refresh", "Renovacao de token",
     "a renovacao do token de acesso", "trocar um token vencido por um novo sem pedir a senha de novo",
     "Troca um refresh_token valido por um novo access_token sem exigir senha.",
     "Parametro obrigatorio: refresh_token. O refresh_token antigo e invalidado na troca (rotacao). Se o refresh_token ja tiver sido usado, a sessao inteira e revogada e a resposta e 401."),
    ("autenticacao", "endpoint", "POST /v2/auth/logout", "Logout e revogacao de sessao",
     "o logout com revogacao de sessao", "encerrar a sessao e invalidar os tokens na hora",
     "Encerra a sessao atual e revoga o access_token e o refresh_token informados.",
     "Requer cabecalho Authorization com o access_token. A revogacao e imediata: chamadas seguintes com o mesmo token retornam 401. Nao encerra sessoes de outros dispositivos."),
    ("autenticacao", "endpoint", "POST /v2/auth/recuperar-senha", "Solicitar recuperacao de senha",
     "a solicitacao de recuperacao de senha", "pedir um link para trocar a senha esquecida",
     "Envia um e-mail com link de redefinicao de senha valido por 1 hora.",
     "Parametro obrigatorio: email. A resposta e sempre 202, exista ou nao a conta, para nao vazar cadastro. Limite de 3 solicitacoes por hora por e-mail."),
    ("autenticacao", "endpoint", "POST /v2/auth/redefinir-senha", "Redefinir senha com token",
     "a redefinicao de senha com token do e-mail", "definir uma senha nova usando o link recebido",
     "Define uma nova senha a partir do token enviado por e-mail na recuperacao.",
     "Parametros: token_recuperacao e nova_senha com no minimo 10 caracteres. Ao redefinir, todas as sessoes abertas sao revogadas. Token expirado retorna 410."),
    ("autenticacao", "endpoint", "GET /v2/auth/sessao", "Consultar sessao atual",
     "a consulta da sessao atual", "descobrir quem esta logado e quando o token vence",
     "Retorna os dados do usuario autenticado e a expiracao do token em uso.",
     "Retorna usuario_id, email, perfis e expira_em. Sem token valido retorna 401. Nao retorna permissoes detalhadas, apenas os perfis do usuario."),
    ("autenticacao", "endpoint", "POST /v2/auth/mfa/ativar", "Ativar autenticacao em dois fatores",
     "a ativacao da autenticacao em dois fatores", "ligar o segundo fator com aplicativo autenticador",
     "Inicia a ativacao do MFA por aplicativo autenticador (TOTP) para o usuario.",
     "Retorna segredo_totp e QR code em base64. A ativacao so conclui apos confirmar um codigo valido em /v2/auth/mfa/verificar. Gera 8 codigos de recuperacao de uso unico."),
    ("autenticacao", "endpoint", "POST /v2/auth/mfa/verificar", "Verificar codigo MFA",
     "a verificacao do codigo MFA", "confirmar o codigo de seis digitos do autenticador",
     "Valida o codigo TOTP de 6 digitos durante o login ou a ativacao do MFA.",
     "Parametros: desafio_id e codigo. O codigo vale por 30 segundos, com tolerancia de uma janela. Tres codigos errados seguidos bloqueiam o desafio."),
    ("autenticacao", "sdk", "sdk.autenticarCliente", "SDK: autenticarCliente",
     "a funcao de autenticacao do SDK", "fazer login pelo SDK guardando o token automaticamente",
     "Funcao do loja-sdk que faz login e guarda os tokens em memoria para as chamadas seguintes.",
     "Argumentos: email, senha e opcoes. Renova o access_token sozinha quando ele expira. Lanca ErroAutenticacao se as credenciais forem recusadas."),
    ("autenticacao", "error", "TOKEN_EXPIRADO_401", "Erro TOKEN_EXPIRADO_401",
     "o erro de token expirado", "a chamada falhou porque o token de acesso venceu",
     "Erro retornado quando o access_token enviado ja expirou.",
     "Codigo HTTP 401 com campo codigo igual a TOKEN_EXPIRADO_401. A correcao e renovar o token em POST /v2/auth/refresh e repetir a chamada uma unica vez."),
    # ---------------- pedidos ----------------
    ("pedidos", "endpoint", "POST /v2/pedidos", "Criar pedido",
     "a criacao de pedido", "registrar uma compra nova com itens e endereco de entrega",
     "Cria um pedido com itens, cliente e endereco de entrega, no estado aguardando_pagamento.",
     "Parametros: cliente_id, itens com sku e quantidade, endereco_entrega. Aceita cabecalho Idempotency-Key para evitar duplicidade. Retorna 201 com pedido_id e total calculado."),
    ("pedidos", "endpoint", "GET /v2/pedidos/{id}", "Consultar pedido",
     "a consulta de um pedido pelo identificador", "ver os detalhes e o estado de uma compra especifica",
     "Retorna os dados completos de um pedido: itens, total, estado e prazos.",
     "Retorna estado atual, historico resumido e previsao de entrega. Pedido inexistente retorna 404. Nao inclui dados de pagamento alem do estado do pagamento."),
    ("pedidos", "endpoint", "GET /v2/pedidos", "Listar pedidos com filtros",
     "a listagem de pedidos com filtros", "buscar varias compras filtrando por estado e periodo",
     "Lista pedidos com filtros por estado, cliente e periodo, com paginacao por cursor.",
     "Parametros de consulta: estado, cliente_id, criado_de, criado_ate, cursor e limite ate 100. A ordenacao padrao e do mais recente para o mais antigo."),
    ("pedidos", "endpoint", "PATCH /v2/pedidos/{id}", "Atualizar pedido",
     "a atualizacao parcial de um pedido", "mudar o endereco ou a observacao de uma compra ainda nao paga",
     "Atualiza campos editaveis de um pedido que ainda nao foi pago nem enviado.",
     "Campos editaveis: endereco_entrega e observacao. Alterar itens nao e permitido; para isso cancele e crie outro pedido. Pedido pago retorna 409."),
    ("pedidos", "endpoint", "POST /v2/pedidos/{id}/cancelar", "Cancelar pedido",
     "o cancelamento de pedido", "anular uma compra e liberar o estoque reservado",
     "Cancela um pedido nao enviado, liberando a reserva de estoque dos itens.",
     "Parametro opcional: motivo. Se ja houver pagamento capturado, o estorno e iniciado automaticamente. Pedido ja enviado nao pode ser cancelado e retorna 409."),
    ("pedidos", "endpoint", "POST /v2/pedidos/{id}/confirmar", "Confirmar pedido",
     "a confirmacao de pedido apos pagamento", "marcar a compra como confirmada para separar no estoque",
     "Confirma manualmente um pedido cujo pagamento foi aprovado fora do fluxo automatico.",
     "Exige perfil operador. So aceita pedidos em aguardando_pagamento com pagamento aprovado. A confirmacao dispara a separacao no estoque e o e-mail ao cliente."),
    ("pedidos", "endpoint", "GET /v2/pedidos/{id}/historico", "Historico do pedido",
     "o historico de estados do pedido", "ver a linha do tempo de tudo que aconteceu com a compra",
     "Retorna a linha do tempo de eventos do pedido, do criado ao entregue.",
     "Cada evento traz tipo, instante e ator (sistema, cliente ou operador). Inclui tentativas de pagamento recusadas. Ordenacao cronologica crescente."),
    ("pedidos", "sdk", "sdk.criarPedido", "SDK: criarPedido",
     "a funcao de criar pedido do SDK", "registrar a compra pelo SDK com chave de idempotencia automatica",
     "Funcao do loja-sdk que cria um pedido gerando a Idempotency-Key automaticamente.",
     "Argumentos: clienteId, itens e enderecoEntrega. Retorna o pedido criado. Em caso de timeout, repetir a chamada com a mesma chave nao duplica o pedido."),
    ("pedidos", "sdk", "sdk.cancelarPedido", "SDK: cancelarPedido",
     "a funcao de cancelar pedido do SDK", "anular a compra pelo SDK informando o motivo",
     "Funcao do loja-sdk que cancela um pedido pelo identificador, com motivo opcional.",
     "Argumentos: pedidoId e motivo. Lanca ErroConflito se o pedido ja foi enviado. O estorno, quando existe, acontece de forma assincrona."),
    ("pedidos", "error", "PEDIDO_JA_CANCELADO_409", "Erro PEDIDO_JA_CANCELADO_409",
     "o erro de pedido ja cancelado", "tentar cancelar ou confirmar uma compra que ja foi anulada",
     "Erro retornado ao operar sobre um pedido que ja esta cancelado.",
     "Codigo HTTP 409 com campo codigo igual a PEDIDO_JA_CANCELADO_409. Cancelamento e irreversivel: para retomar a compra, crie um pedido novo."),
    # ---------------- pagamentos ----------------
    ("pagamentos", "endpoint", "POST /v2/pagamentos/pix", "Gerar cobranca Pix",
     "a geracao de cobranca Pix", "criar um QR code Pix para o cliente pagar o pedido",
     "Gera uma cobranca Pix com QR code e codigo copia-e-cola para um pedido.",
     "Parametros: pedido_id e expiracao_minutos ate 1440, padrao 30. Retorna qr_code, copia_e_cola e txid. A confirmacao chega por webhook, nao por consulta repetida."),
    ("pagamentos", "endpoint", "POST /v2/pagamentos/cartao", "Pagar com cartao de credito",
     "o pagamento com cartao de credito", "cobrar no cartao com parcelamento",
     "Processa pagamento com cartao de credito tokenizado, com opcao de parcelas.",
     "Parametros: pedido_id, token_cartao e parcelas de 1 a 12. Nunca envie numero do cartao direto; use o token gerado no navegador. Recusa do emissor retorna 402."),
    ("pagamentos", "endpoint", "GET /v2/pagamentos/{id}", "Consultar pagamento",
     "a consulta de um pagamento", "ver se o pagamento foi aprovado, recusado ou estornado",
     "Retorna o estado de um pagamento: pendente, aprovado, recusado ou estornado.",
     "Inclui metodo, valor, parcelas e motivo da recusa quando houver. Para Pix, inclui o txid. Nao substitui o webhook de confirmacao."),
    ("pagamentos", "endpoint", "POST /v2/pagamentos/{id}/estornar", "Estornar pagamento",
     "o estorno de pagamento", "devolver o valor ao cliente total ou parcialmente",
     "Estorna total ou parcialmente um pagamento aprovado.",
     "Parametro opcional: valor, para estorno parcial. No Pix a devolucao cai na conta de origem em ate 1 hora; no cartao, aparece na fatura em ate 2 ciclos."),
    ("pagamentos", "endpoint", "POST /v2/pagamentos/{id}/capturar", "Capturar pre-autorizacao",
     "a captura de pre-autorizacao de cartao", "confirmar a cobranca de um valor reservado no cartao",
     "Captura um pagamento de cartao pre-autorizado, total ou parcialmente.",
     "A pre-autorizacao vale por 7 dias; depois disso a captura retorna 410. Valor capturado nao pode passar do autorizado. O restante e liberado automaticamente."),
    ("pagamentos", "endpoint", "GET /v2/pagamentos/{id}/comprovante", "Comprovante de pagamento",
     "o comprovante de pagamento", "baixar o recibo da transacao aprovada",
     "Retorna o comprovante de um pagamento aprovado em PDF ou JSON.",
     "Parametro formato: pdf ou json. So existe comprovante para pagamento aprovado ou estornado. Pagamento pendente retorna 404."),
    ("pagamentos", "sdk", "sdk.gerarPix", "SDK: gerarPix",
     "a funcao de gerar Pix do SDK", "criar a cobranca Pix pelo SDK e aguardar a confirmacao",
     "Funcao do loja-sdk que gera a cobranca Pix e pode aguardar a confirmacao por polling interno.",
     "Argumentos: pedidoId, expiracaoMinutos e aguardarConfirmacao. Com aguardarConfirmacao, resolve quando o webhook confirma ou rejeita no vencimento."),
    ("pagamentos", "sdk", "sdk.estornarPagamento", "SDK: estornarPagamento",
     "a funcao de estornar pagamento do SDK", "devolver o dinheiro pelo SDK total ou em parte",
     "Funcao do loja-sdk que estorna um pagamento aprovado, total ou parcialmente.",
     "Argumentos: pagamentoId e valor opcional. Retorna o estorno criado com previsao de credito. Lanca ErroValidacao se o valor passar do saldo estornavel."),
    ("pagamentos", "error", "PAGAMENTO_RECUSADO_402", "Erro PAGAMENTO_RECUSADO_402",
     "o erro de pagamento recusado", "o emissor do cartao negou a cobranca",
     "Erro retornado quando o emissor recusa o pagamento com cartao.",
     "Codigo HTTP 402 com campo codigo igual a PAGAMENTO_RECUSADO_402 e motivo_recusa do emissor. Nao repita a cobranca automaticamente; peca outro meio ao cliente."),
    ("pagamentos", "error", "PIX_EXPIRADO_410", "Erro PIX_EXPIRADO_410",
     "o erro de Pix expirado", "o QR code venceu antes de o cliente pagar",
     "Erro retornado ao consultar ou confirmar uma cobranca Pix vencida.",
     "Codigo HTTP 410 com campo codigo igual a PIX_EXPIRADO_410. Gere uma nova cobranca para o mesmo pedido; a antiga nao pode ser reativada."),
    # ---------------- estoque ----------------
    ("estoque", "endpoint", "GET /v2/estoque/{sku}", "Consultar estoque por SKU",
     "a consulta de estoque por SKU", "saber quantas unidades de um produto estao disponiveis",
     "Retorna quantidade disponivel, reservada e em transito de um SKU.",
     "Disponivel ja desconta as reservas ativas. SKU inexistente retorna 404. O dado e consistente na leitura, sem cache."),
    ("estoque", "endpoint", "POST /v2/estoque/reservas", "Reservar estoque",
     "a reserva de estoque", "segurar unidades de um produto por alguns minutos",
     "Reserva unidades de um ou mais SKUs por tempo limitado para um pedido.",
     "Parametros: itens e validade_minutos ate 60, padrao 15. Se faltar qualquer item, nenhuma reserva e feita e a resposta e 422 com os itens faltantes."),
    ("estoque", "endpoint", "DELETE /v2/estoque/reservas/{id}", "Liberar reserva de estoque",
     "a liberacao de reserva de estoque", "devolver as unidades seguradas para o disponivel",
     "Libera manualmente uma reserva ativa, devolvendo as unidades ao disponivel.",
     "Liberar reserva ja expirada retorna 410. A liberacao e idempotente: repetir a chamada retorna 204 sem efeito colateral."),
    ("estoque", "endpoint", "PATCH /v2/estoque/{sku}/quantidade", "Ajustar quantidade em estoque",
     "o ajuste manual de quantidade em estoque", "corrigir o saldo de um produto apos inventario",
     "Ajusta a quantidade fisica de um SKU, registrando o motivo do ajuste.",
     "Parametros: quantidade_fisica e motivo obrigatorio. Exige perfil estoquista. O ajuste gera movimentacao do tipo ajuste_inventario."),
    ("estoque", "endpoint", "GET /v2/estoque/movimentacoes", "Movimentacoes de estoque",
     "a listagem de movimentacoes de estoque", "auditar entradas e saidas de produtos no periodo",
     "Lista movimentacoes de estoque: entrada, saida, reserva, liberacao e ajuste.",
     "Filtros: sku, tipo, periodo e cursor. Cada movimentacao traz saldo anterior e posterior. Retencao do historico: 2 anos."),
    ("estoque", "endpoint", "POST /v2/estoque/transferencias", "Transferir estoque entre depositos",
     "a transferencia de estoque entre depositos", "mover unidades de um centro de distribuicao para outro",
     "Cria uma transferencia de unidades entre dois depositos da mesma loja.",
     "Parametros: sku, quantidade, deposito_origem e deposito_destino. As unidades ficam em transito ate a confirmacao de recebimento no destino."),
    ("estoque", "sdk", "sdk.consultarEstoque", "SDK: consultarEstoque",
     "a funcao de consultar estoque do SDK", "checar a disponibilidade de varios produtos de uma vez pelo SDK",
     "Funcao do loja-sdk que consulta o estoque de varios SKUs em uma chamada.",
     "Argumentos: lista de SKUs ate 50. Retorna mapa sku para disponivel. SKU inexistente aparece com disponivel zero e flag nao_encontrado."),
    ("estoque", "sdk", "sdk.reservarEstoque", "SDK: reservarEstoque",
     "a funcao de reservar estoque do SDK", "segurar os itens pelo SDK antes de fechar a compra",
     "Funcao do loja-sdk que reserva itens e renova a reserva enquanto o checkout avanca.",
     "Argumentos: itens e validadeMinutos. Retorna reservaId e expira_em. Lanca ErroEstoqueInsuficiente listando os SKUs sem saldo."),
    ("estoque", "error", "ESTOQUE_INSUFICIENTE_422", "Erro ESTOQUE_INSUFICIENTE_422",
     "o erro de estoque insuficiente", "nao ha unidades bastantes para reservar ou vender",
     "Erro retornado quando a quantidade pedida passa do disponivel de algum SKU.",
     "Codigo HTTP 422 com campo codigo igual a ESTOQUE_INSUFICIENTE_422 e lista itens_faltantes com disponivel por SKU. Nenhuma reserva parcial e mantida."),
    ("estoque", "error", "SKU_NAO_ENCONTRADO_404", "Erro SKU_NAO_ENCONTRADO_404",
     "o erro de SKU nao encontrado", "o codigo do produto nao existe no catalogo",
     "Erro retornado ao consultar ou reservar um SKU que nao existe.",
     "Codigo HTTP 404 com campo codigo igual a SKU_NAO_ENCONTRADO_404. Confira maiusculas e hifens: o SKU e sensivel a caixa."),
    # ---------------- notificacoes e webhooks ----------------
    ("notificacoes", "endpoint", "POST /v2/notificacoes/email", "Enviar e-mail transacional",
     "o envio de e-mail transacional", "mandar um e-mail de confirmacao usando um modelo pronto",
     "Envia e-mail transacional a partir de um modelo cadastrado, com variaveis.",
     "Parametros: modelo_id, destinatario e variaveis. Limite de 1000 e-mails por hora por loja. Retorna notificacao_id para acompanhar a entrega."),
    ("notificacoes", "endpoint", "POST /v2/notificacoes/sms", "Enviar SMS",
     "o envio de SMS", "mandar mensagem de texto curta para o celular do cliente",
     "Envia SMS de ate 160 caracteres para um numero brasileiro com DDD.",
     "Parametros: telefone e mensagem. Numeros sem DDD retornam 400. O custo por SMS e debitado do saldo da loja; sem saldo retorna 402."),
    ("notificacoes", "endpoint", "POST /v2/notificacoes/push", "Enviar notificacao push",
     "o envio de notificacao push", "avisar o cliente no aplicativo do celular",
     "Envia notificacao push para os dispositivos registrados de um cliente.",
     "Parametros: cliente_id, titulo, corpo e dados opcionais. Cliente sem dispositivo ativo retorna 202 com entregas zero, sem erro."),
    ("notificacoes", "endpoint", "GET /v2/notificacoes/{id}", "Consultar entrega de notificacao",
     "a consulta de entrega de notificacao", "saber se o e-mail ou SMS chegou ao destinatario",
     "Retorna o estado de entrega de uma notificacao: fila, enviada, entregue ou falhou.",
     "Inclui tentativas e motivo da falha quando houver. O estado entregue depende da confirmacao do provedor e pode demorar minutos."),
    ("notificacoes", "endpoint", "POST /v2/webhooks", "Registrar webhook",
     "o registro de webhook", "receber avisos automaticos quando algo muda no pedido",
     "Registra uma URL para receber eventos como pedido.pago e pagamento.estornado.",
     "Parametros: url HTTPS e lista de eventos. Retorna segredo_assinatura para validar o cabecalho X-Loja-Assinatura. URL HTTP e recusada com 400."),
    ("notificacoes", "endpoint", "GET /v2/webhooks/{id}/entregas", "Entregas de webhook",
     "o historico de entregas de webhook", "ver as tentativas de envio de eventos para minha URL",
     "Lista as tentativas de entrega de um webhook, com codigo HTTP retornado.",
     "Mostra ate 50 tentativas recentes, incluindo corpo enviado e tempo de resposta. Entrega com sucesso e qualquer resposta 2xx em ate 5 segundos."),
    ("notificacoes", "endpoint", "POST /v2/webhooks/{id}/reenviar", "Reenviar evento de webhook",
     "o reenvio manual de evento de webhook", "disparar de novo um aviso que meu servidor perdeu",
     "Reenvia manualmente o ultimo evento de um tipo para a URL registrada.",
     "Parametro: tipo_evento. O reenvio leva o mesmo evento_id original, para o recebedor deduplicar. Limite de 10 reenvios por hora."),
    ("notificacoes", "sdk", "sdk.enviarEmail", "SDK: enviarEmail",
     "a funcao de enviar e-mail do SDK", "disparar o e-mail pelo SDK com modelo e variaveis",
     "Funcao do loja-sdk que envia e-mail transacional por modelo com variaveis tipadas.",
     "Argumentos: modeloId, destinatario e variaveis. Valida as variaveis do modelo localmente antes de chamar a API. Retorna notificacaoId."),
    ("notificacoes", "sdk", "sdk.registrarWebhook", "SDK: registrarWebhook",
     "a funcao de registrar webhook do SDK", "cadastrar a URL de avisos pelo SDK ja validando a assinatura",
     "Funcao do loja-sdk que registra webhook e devolve um validador de assinatura pronto.",
     "Argumentos: url e eventos. Retorna segredo e funcao validarAssinatura(corpo, cabecalho). A validacao usa HMAC SHA-256 com comparacao em tempo constante."),
    ("notificacoes", "error", "WEBHOOK_ASSINATURA_INVALIDA_401", "Erro WEBHOOK_ASSINATURA_INVALIDA_401",
     "o erro de assinatura de webhook invalida", "o aviso recebido nao bate com o segredo esperado",
     "Erro que o recebedor deve retornar quando a assinatura do webhook nao confere.",
     "Codigo HTTP 401 com campo codigo igual a WEBHOOK_ASSINATURA_INVALIDA_401. Confira se o corpo bruto, sem reformatar o JSON, entrou no calculo do HMAC."),
    # ---------------- configuracao, SDK e erros gerais ----------------
    ("configuracao", "sdk", "sdk.configurarCliente", "SDK: configurarCliente",
     "a configuracao do cliente do SDK", "ajustar tempo limite e tentativas automaticas do SDK",
     "Configura o cliente do loja-sdk: chave de API, ambiente, timeout e retries.",
     "Opcoes: chaveApi, ambiente, timeoutMs padrao 10000 e maxRetries padrao 2. Retry automatico so em erro de rede e 5xx, nunca em 4xx."),
    ("configuracao", "config", "rate-limit", "Limite de requisicoes (rate limit)",
     "o limite de requisicoes da API", "quantas chamadas posso fazer por minuto sem ser bloqueado",
     "A API limita requisicoes por chave: 600 por minuto no plano padrao.",
     "Os cabecalhos X-Limite-Restante e X-Limite-Reinicia informam o saldo e o instante de reinicio. Ao passar do limite, a resposta e 429 com Retry-After."),
    ("configuracao", "config", "idempotencia", "Idempotencia com Idempotency-Key",
     "a idempotencia das chamadas de criacao", "repetir a chamada sem duplicar pedido ou cobranca",
     "Chamadas de criacao aceitam o cabecalho Idempotency-Key para nao duplicar recursos.",
     "A chave vale por 24 horas e deve ser unica por operacao, por exemplo um UUID. Mesma chave com corpo diferente retorna 409."),
    ("configuracao", "config", "paginacao-cursor", "Paginacao por cursor",
     "a paginacao por cursor das listagens", "percorrer listas grandes pagina a pagina sem pular itens",
     "Listagens usam paginacao por cursor opaco, estavel mesmo com insercoes novas.",
     "Parametros: cursor e limite ate 100. A resposta traz proximo_cursor ou null no fim. Nao tente montar o cursor na mao; ele e opaco e pode mudar."),
    ("configuracao", "config", "versionamento-v1-v2", "Versionamento da API v1 e v2",
     "o versionamento da API entre v1 e v2", "o que muda da versao antiga para a atual e ate quando a antiga vive",
     "A v2 e a versao atual; a v1 recebe apenas correcoes de seguranca ate dezembro de 2027.",
     "A versao vai no caminho da URL, por exemplo /v2/pedidos. Na v2, datas sao ISO 8601 com fuso e erros trazem o campo codigo; na v1, datas eram epoch e erros so traziam mensagem."),
    ("configuracao", "error", "LIMITE_EXCEDIDO_429", "Erro LIMITE_EXCEDIDO_429",
     "o erro de limite de requisicoes excedido", "fiz chamadas demais e a API mandou esperar",
     "Erro retornado quando a chave passa do limite de requisicoes por minuto.",
     "Codigo HTTP 429 com campo codigo igual a LIMITE_EXCEDIDO_429 e cabecalho Retry-After em segundos. Espere o tempo indicado e reduza a concorrencia."),
    ("configuracao", "error", "VALIDACAO_400", "Erro VALIDACAO_400",
     "o erro de validacao de campos", "algum campo enviado esta invalido ou faltando",
     "Erro retornado quando campos obrigatorios faltam ou estao fora do formato.",
     "Codigo HTTP 400 com campo codigo igual a VALIDACAO_400 e lista erros com campo e mensagem por item. Corrija todos os campos de uma vez; a lista e completa."),
    ("configuracao", "sdk", "sdk.tratarErros", "SDK: tratarErros e classes de erro",
     "o tratamento de erros do SDK", "capturar as falhas da API por tipo no codigo",
     "O loja-sdk lanca classes de erro tipadas a partir do campo codigo da API.",
     "Classes: ErroValidacao, ErroAutenticacao, ErroConflito, ErroEstoqueInsuficiente e ErroLimite. Toda classe traz codigo, statusHttp e requestId para suporte."),
    ("configuracao", "config", "ambiente-sandbox", "Ambiente sandbox e producao",
     "a diferenca entre sandbox e producao", "testar a integracao sem cobrar ninguem de verdade",
     "O sandbox simula pagamentos e entregas sem efeito real, com dados descartaveis.",
     "Chaves de sandbox comecam com sk_teste_ e so funcionam no ambiente de teste. Cartoes de teste terminam em 0002 para recusa e 0001 para aprovacao. Dados do sandbox sao apagados toda semana."),
    ("configuracao", "config", "request-id-logs", "Logs e rastreamento com request_id",
     "o rastreamento de chamadas com request_id", "achar uma chamada especifica nos registros para suporte",
     "Toda resposta traz o cabecalho X-Request-Id, que identifica a chamada nos logs.",
     "Guarde o request_id ao reportar problema ao suporte. No SDK, ele aparece em erro.requestId. Os logs de chamadas ficam disponiveis por 90 dias."),
]

# ambiguous: (pergunta, indice_gold, indice_irmao) — detalhe distintivo na pergunta
AMBIGUOUS = [
    ("Quero encerrar o acesso do usuario, mas so a sessao atual, sem derrubar os outros dispositivos. Qual chamada uso?", 2, 5),
    ("Preciso de um token novo, mas sem pedir a senha outra vez para o usuario. O que chamo?", 1, 0),
    ("O usuario esqueceu a senha e ja recebeu o link por e-mail. Qual endpoint define a senha nova?", 4, 3),
    ("Quero mudar o endereco de entrega de um pedido que ainda nao foi pago. Qual chamada faz isso?", 13, 14),
    ("Preciso ver tudo que ja aconteceu com um pedido, incluindo pagamento recusado, em ordem cronologica. Onde busco?", 16, 11),
    ("Vou criar o pedido pelo SDK e quero a chave de idempotencia gerada sozinha. Qual funcao uso?", 17, 10),
    ("O cliente pagou no Pix mas o QR code venceu antes. Qual erro recebo e o que faco?", 29, 20),
    ("Quero devolver so parte do valor de um pagamento aprovado no cartao. Qual chamada aceita valor parcial?", 23, 24),
    ("Reservei o estoque mas o cliente desistiu antes de pagar. Como devolvo as unidades ao disponivel?", 32, 31),
    ("Preciso corrigir o saldo fisico de um produto depois do inventario, registrando o motivo. Qual endpoint?", 33, 30),
    ("Meu servidor ficou fora do ar e perdi um aviso de pedido pago. Como disparo esse evento de novo?", 36, 35),
    ("Quero saber se o e-mail de confirmacao realmente chegou ao cliente. Onde consulto?", 33 + 10, 30 + 10),
    ("Estou recebendo erro ao validar o aviso que chega na minha URL e o JSON parece certo. O que provavelmente errei no calculo?", 49, 44),
    ("Fiz chamadas demais e a API mandou esperar. Qual erro e esse e como sei quanto tempo aguardar?", 55, 51),
    ("Quero testar a integracao inteira sem cobrar ninguem, com cartao que simula recusa. Qual ambiente e qual cartao uso?", 58, 50),
]

DIRECT_TEMPLATES = [
    "Como funciona {topico} na LojaAPI? Quais parametros sao obrigatorios e o que retorna?",
    "Onde encontro na documentacao {topico} e quais sao os limites e erros possiveis?",
    "Preciso implementar {topico}. Qual e o comportamento esperado e os retornos?",
]
PARAPHRASE_TEMPLATES = [
    "Preciso {parafrase}. Como faco isso usando a API?",
    "Qual e o jeito certo de {parafrase} na integracao?",
    "Na minha loja, quero {parafrase}. Qual recurso da documentacao cobre isso?",
]


def identifier_question(kind, identifier):
    if kind == "endpoint":
        return f"O endpoint {identifier} serve para que e o que ele retorna?"
    if kind == "sdk":
        return f"Como uso a funcao {identifier} do loja-sdk? Quais argumentos ela recebe?"
    if kind == "error":
        return f"Recebi o erro {identifier} na integracao. O que significa e como resolvo?"
    return f"Como funciona a configuracao {identifier} na LojaAPI?"


def normalize(text):
    text = unicodedata.normalize("NFKD", str(text).lower())
    return "".join(c for c in text if not unicodedata.combining(c))


def build():
    corpus = []
    for i, (area, kind, identifier, title, topico, parafrase, descricao, detalhes) in enumerate(DOCS):
        corpus.append({
            "doc_id": f"doc_{i + 1:03d}",
            "area": area, "kind": kind, "identifier": identifier, "title": title,
            "text": f"{title}. {descricao} {detalhes} Identificador: {identifier}.",
        })
    questions = []
    # direct: docs pares (30); paraphrase: docs impares (30)
    for n, i in enumerate(range(0, 60, 2)):
        questions.append({"subtype": "direct", "gold": i,
                          "question": DIRECT_TEMPLATES[n % 3].format(topico=DOCS[i][4])})
    for n, i in enumerate(range(1, 60, 2)):
        questions.append({"subtype": "paraphrase", "gold": i,
                          "question": PARAPHRASE_TEMPLATES[n % 3].format(parafrase=DOCS[i][5])})
    # identifier_exact: 25 docs espalhados (passo ~2,4)
    id_idx = [round(i * 59 / 24) for i in range(25)]
    assert len(set(id_idx)) == 25
    for i in id_idx:
        questions.append({"subtype": "identifier_exact", "gold": i,
                          "question": identifier_question(DOCS[i][1], DOCS[i][2])})
    for question, gold, sibling in AMBIGUOUS:
        questions.append({"subtype": "ambiguous", "gold": gold, "sibling": sibling,
                          "question": question})
    for n, q in enumerate(questions, 1):
        q["id"] = f"q_{n:03d}"
        q["gold_doc_id"] = corpus[q["gold"]]["doc_id"]
        q["sibling_doc_id"] = corpus[q["sibling"]]["doc_id"] if "sibling" in q else ""
        q["area"] = corpus[q["gold"]]["area"]
    return corpus, questions


def validate(corpus, questions):
    assert len(corpus) == 60, len(corpus)
    assert Counter(d["area"] for d in corpus) == {a: 10 for a in
           ["autenticacao", "pedidos", "pagamentos", "estoque", "notificacoes", "configuracao"]}
    assert len({d["doc_id"] for d in corpus}) == 60
    assert len({d["identifier"] for d in corpus}) == 60
    assert len(questions) == 100
    counts = Counter(q["subtype"] for q in questions)
    assert counts == {"direct": 30, "paraphrase": 30, "identifier_exact": 25,
                      "ambiguous": 15}, counts
    assert len({q["question"] for q in questions}) == 100, "perguntas duplicadas"
    doc_ids = {d["doc_id"] for d in corpus}
    by_id = {d["doc_id"]: d for d in corpus}
    for q in questions:
        assert q["gold_doc_id"] in doc_ids
        if q["subtype"] == "identifier_exact":
            assert by_id[q["gold_doc_id"]]["identifier"] in q["question"], q
        if q["subtype"] == "paraphrase":
            ident = by_id[q["gold_doc_id"]]["identifier"]
            assert normalize(ident) not in normalize(q["question"]), q
        if q["subtype"] == "ambiguous":
            assert q["sibling_doc_id"] in doc_ids
            assert q["sibling_doc_id"] != q["gold_doc_id"]
    blob = normalize(" ".join(d["text"] for d in corpus) + " " +
                     " ".join(q["question"] for q in questions))
    for pattern in [r"\b\d{3}\.\d{3}\.\d{3}-\d{2}\b", r"\b[\w.]+@[\w.]+\b",
                    r"\b\d{2} \d{4,5}-\d{4}\b"]:
        assert not re.search(pattern, blob), f"possivel PII: {pattern}"
    words = [len(d["text"].split()) for d in corpus]
    print(f"corpus: 60 docs, {min(words)}-{max(words)} palavras/chunk, "
          f"media {sum(words) / len(words):.0f}")
    print("perguntas:", dict(counts))


def main():
    corpus, questions = build()
    validate(corpus, questions)
    corpus_fields = ["doc_id", "area", "kind", "identifier", "title", "text"]
    q_fields = ["id", "subtype", "area", "question", "gold_doc_id", "sibling_doc_id"]
    with (HERE / "ptbr_code_docs_corpus_60.csv").open("w", newline="", encoding="utf-8") as fh:
        w = csv.DictWriter(fh, fieldnames=corpus_fields)
        w.writeheader()
        w.writerows({k: d[k] for k in corpus_fields} for d in corpus)
    with (HERE / "ptbr_code_docs_corpus_60.jsonl").open("w", encoding="utf-8") as fh:
        for d in corpus:
            fh.write(json.dumps({k: d[k] for k in corpus_fields}, ensure_ascii=False) + "\n")
    with (HERE / "ptbr_code_docs_questions_100.csv").open("w", newline="", encoding="utf-8") as fh:
        w = csv.DictWriter(fh, fieldnames=q_fields)
        w.writeheader()
        w.writerows({k: q[k] for k in q_fields} for q in questions)
    with (HERE / "ptbr_code_docs_questions_100.jsonl").open("w", encoding="utf-8") as fh:
        for q in questions:
            fh.write(json.dumps({k: q[k] for k in q_fields}, ensure_ascii=False) + "\n")
    print("arquivos gerados em", HERE)


if __name__ == "__main__":
    main()
