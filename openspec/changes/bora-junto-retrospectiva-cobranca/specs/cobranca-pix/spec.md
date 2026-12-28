# Spec Delta

## Purpose

Cobrar o desafio pago por Pix e liberar sozinho depois da confirmação do provedor, sem liberar nem cobrar duas vezes, guardando o mínimo sobre quem paga.

## ADDED Requirements

### Requirement: Flag da cobrança
A cobrança SHALL existir só com `COBRANCA_ATIVA`, que MUST exigir `DESAFIOS_ATIVOS` e as variáveis `MERCADO_PAGO_TOKEN`, `MERCADO_PAGO_SEGREDO_AVISO` e `MERCADO_PAGO_URL_AVISO`. Desligada, o desafio volta à liberação manual.

#### Scenario: Flag desligada
- **WHEN** `COBRANCA_ATIVA` está desligada
- **THEN** as rotas de cobrança respondem 404 e a tela de pagamento não aparece, e a liberação segue pelo comando manual

#### Scenario: Credencial faltando
- **WHEN** `COBRANCA_ATIVA` está ligada e uma das três variáveis do Mercado Pago falta
- **THEN** a aplicação não sobe

#### Scenario: Flag desligada com credencial
- **WHEN** `COBRANCA_ATIVA` está desligada e a credencial está cadastrada
- **THEN** os avisos de cobranças abertas e a conferência periódica continuam

### Requirement: Criar cobrança
Só o dono de um desafio aguardando liberação SHALL criar cobrança. A cobrança MUST ser gravada e confirmada no banco antes da chamada ao provedor. O valor MUST ser 2990 centavos, fixado no servidor. Há no máximo uma cobrança aberta por desafio, e a validade MUST ser de 24 horas.

#### Scenario: Repetir o toque
- **WHEN** a pessoa pede o Pix de novo com uma cobrança aberta e válida
- **THEN** recebe a mesma cobrança, sem nova chamada que cria outro Pix

#### Scenario: Cobrança vencida
- **WHEN** a cobrança aberta passou de 24 horas
- **THEN** outra é criada

#### Scenario: Documento inválido
- **WHEN** o documento informado tem formato inválido
- **THEN** a resposta é 422 `documento_invalido` e nada é gravado

#### Scenario: Provedor fora do ar
- **WHEN** o provedor não responde na criação
- **THEN** a resposta é 503 `pagamento_indisponivel`, a mensagem não traz dado pessoal, e repetir usa a mesma chave de repetição

#### Scenario: Desafio já liberado
- **WHEN** o desafio já foi liberado
- **THEN** a resposta é 409 `ja_liberado` e nenhuma cobrança é criada

#### Scenario: Cobrança de outra pessoa
- **WHEN** a pessoa não é dona do desafio
- **THEN** a resposta é 404

### Requirement: Dados do pagador
O documento, o e-mail e o corpo do aviso MUST NOT ser gravados em banco, log, evento ou mensagem de erro. O código copia e cola e o QR MUST NOT ser guardados: vêm de nova consulta ao provedor. A tela e o banco guardam valor, situação, datas e o id externo.

#### Scenario: CPF fora do banco e do log
- **WHEN** uma cobrança é criada com um documento de teste
- **THEN** o documento não aparece em nenhuma tabela, log nem erro

#### Scenario: Copia e cola
- **WHEN** a tela pede o Pix de novo depois de recarregar
- **THEN** o código é obtido do provedor e não lido de uma coluna do banco

### Requirement: Aviso do provedor
A rota de aviso SHALL conferir a assinatura em tempo constante e consultar o pagamento na API do provedor antes de decidir. O corpo do aviso MUST NOT decidir nada sozinho. Assinatura errada ou ausente responde 401 sem efeito. Corpo acima do limite responde 413. Falha na consulta responde 500 para o provedor reenviar. Evento de outro tipo responde 200 e é ignorado.

#### Scenario: Assinatura errada
- **WHEN** o aviso chega com assinatura errada
- **THEN** a resposta é 401 e nenhuma cobrança muda

#### Scenario: Consulta falhando
- **WHEN** a assinatura é válida e a consulta ao provedor falha
- **THEN** a resposta é 500 e nenhuma cobrança muda

#### Scenario: Evento de outro tipo
- **WHEN** o aviso é de um tipo que não é pagamento
- **THEN** a resposta é 200 e nada muda

#### Scenario: Corpo grande
- **WHEN** o corpo passa do limite de tamanho
- **THEN** a resposta é 413

### Requirement: Liberação
A liberação SHALL acontecer só quando o pagamento está aprovado, em reais, com 2990 centavos e com a referência de uma cobrança nossa. A cobrança MUST ser travada e marcada como paga na mesma transação que chama a liberação. Repetir o aviso MUST NOT mudar nada.

#### Scenario: Pago corretamente
- **WHEN** o provedor confirma o pagamento aprovado de 2990 centavos
- **THEN** a cobrança vira paga e o desafio é liberado

#### Scenario: Aviso repetido ou simultâneo
- **WHEN** o mesmo pagamento chega duas vezes ao mesmo tempo
- **THEN** o desafio é liberado uma vez só e a cobrança fica paga uma vez

#### Scenario: Pago depois de vencida, desafio ainda aguardando
- **WHEN** o pagamento é confirmado depois do vencimento e o desafio ainda aguarda liberação
- **THEN** o desafio é liberado; se o início já passou, começa no dia

### Requirement: Casos fora do caminho
Pagamento que não casa com a liberação SHALL ir para a situação de conferência, sem devolução automática. Valor ou moeda errados MUST marcar `divergente`. Pagamento para desafio já liberado de outra forma, ou para desafio ou conta que não existe mais, MUST marcar `a_devolver`.

#### Scenario: Valor errado
- **WHEN** o provedor confirma 3000 centavos
- **THEN** o desafio não é liberado e a cobrança fica `divergente`

#### Scenario: Pago após liberação manual
- **WHEN** o desafio foi liberado à mão e depois chega um pagamento
- **THEN** a cobrança fica `a_devolver` e nenhum saldo é gerado automaticamente

#### Scenario: Conta apagada
- **WHEN** o pagamento chega para uma cobrança sem desafio ou conta
- **THEN** a cobrança fica `a_devolver`

#### Scenario: Contestação ou devolução parcial
- **WHEN** o provedor informa contestação, mediação ou devolução parcial de uma cobrança aberta, vencida ou paga
- **THEN** a cobrança fica `divergente`, o desafio não muda, a data do pagamento já gravada é mantida e `estornar` continua valendo

#### Scenario: Pagamento recusado
- **WHEN** o provedor recusa o pagamento de uma cobrança aberta
- **THEN** a cobrança fica `vencida`

#### Scenario: Segundo pagamento
- **WHEN** chega um pagamento com id externo diferente do já gravado na cobrança
- **THEN** a cobrança e o desafio não mudam, o aviso responde 200 e o log `cobranca.pagamento_extra` leva só o id externo do pagamento extra

### Requirement: Limite de consulta e recusa na criação
`GET` da cobrança SHALL aceitar 120 pedidos por conta a cada 15 minutos. A recusa do provedor na criação MUST responder 422 `documento_invalido` e registrar `cobranca.recusada` só com o status HTTP.

#### Scenario: Consulta além do limite
- **WHEN** a conta passa de 120 consultas em 15 minutos
- **THEN** a resposta é 429 `muitas_tentativas`

#### Scenario: Recusa registrada
- **WHEN** o provedor recusa a criação
- **THEN** o log não traz documento, e-mail nem corpo

### Requirement: Conferência periódica e "Já paguei"
O worker SHALL consultar as cobranças abertas a cada 15 minutos. A tela MUST ter "Já paguei", que também só consulta o provedor e tem limite de uso. Ambos usam o mesmo caso de liberação.

#### Scenario: Aviso perdido
- **WHEN** o aviso não chegou e o pagamento já foi aprovado
- **THEN** a conferência periódica libera o desafio

#### Scenario: "Já paguei" sem pagamento
- **WHEN** a pessoa toca em "Já paguei" e o provedor ainda não aprovou
- **THEN** a cobrança continua aberta e nada é liberado

#### Scenario: Limite de uso
- **WHEN** a conta toca em "Já paguei" além do limite
- **THEN** a resposta é 429

### Requirement: Liberação manual com cobrança aberta
Liberar à mão um desafio com cobrança aberta MUST cancelar a cobrança no provedor. Se ela já foi paga, MUST virar `a_devolver`.

#### Scenario: Liberação manual com cobrança aberta
- **WHEN** o dono libera o desafio pelo comando manual com cobrança aberta
- **THEN** a cobrança é cancelada no provedor

### Requirement: Devolução manual
A devolução SHALL ser feita por comando de operação, `estornar <código>`, que chama o provedor. A cobrança MUST ficar `estornada` só quando o provedor confirmar. Devolvido antes de alguém entrar, o desafio volta a aguardar; com convidados dentro, o desafio continua.

#### Scenario: Estorno confirmado
- **WHEN** o comando é executado e o provedor confirma
- **THEN** a cobrança fica `estornada`

#### Scenario: Estorno sem confirmação
- **WHEN** o provedor não confirma a devolução
- **THEN** a cobrança não fica `estornada`

#### Scenario: Devolvido sem convidados
- **WHEN** a devolução acontece antes de alguém entrar
- **THEN** o desafio volta a aguardar liberação

### Requirement: Apagar conta
Apagar a conta MUST NOT chamar o provedor. A conta apagada MUST zerar os vínculos da cobrança; a cobrança aberta sem desafio é cancelada depois pelo worker. Valor, datas, situação e id externo ficam para contabilidade e devolução.

#### Scenario: Conta apagada com cobrança aberta
- **WHEN** a conta é apagada com uma cobrança aberta
- **THEN** a cobrança perde o vínculo e o worker a cancela depois, sem chamada ao provedor no momento do apagamento

### Requirement: Comando de listar pendências
O comando de operação `desafios_admin pendencias` SHALL listar as cobranças em `divergente` e `a_devolver`.

#### Scenario: Lista vazia
- **WHEN** não há cobranças para conferir
- **THEN** o comando informa que a lista está vazia

#### Scenario: Lista com cobranças
- **WHEN** há cobranças `divergente` ou `a_devolver`
- **THEN** o comando mostra o código e a situação, sem dado pessoal
