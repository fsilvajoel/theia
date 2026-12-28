# Spec Delta

## Purpose

Permite que a pessoa entre na Tehia pela web só com o e-mail, cuide das tarefas privadas no Meu espaço e apague tudo quando quiser. Sem senha e sem depender do WhatsApp.

## ADDED Requirements

### Requirement: Entrada por link de e-mail
A web SHALL permitir entrar só com o e-mail, por um link de uso único válido por 15 minutos. O link MUST NOT ser gasto ao abrir a página: só o botão "Entrar na Tehia" o consome. A resposta ao pedido do link MUST ser igual exista ou não a conta.

#### Scenario: Pedido de link
- **WHEN** a pessoa informa um e-mail na tela Entrar
- **THEN** a Tehia envia um link válido por 15 minutos e mostra "Olhe seu e-mail. O link vale por 15 minutos."

#### Scenario: Leitor automático abre o link
- **WHEN** um leitor automático de e-mail abre o link antes da pessoa
- **THEN** a página mostra só o botão "Entrar na Tehia" e o link continua válido

#### Scenario: Link usado
- **WHEN** a pessoa toca em "Entrar na Tehia" com um link válido
- **THEN** a sessão é criada e o link não pode ser usado de novo

#### Scenario: Link vencido ou usado
- **WHEN** a pessoa abre um link vencido ou já usado
- **THEN** a página mostra "Esse link não vale mais. Peça outro, é rápido." e nenhuma sessão é criada

#### Scenario: Pedido para e-mail inexistente
- **WHEN** a pessoa informa um e-mail que ainda não tem conta
- **THEN** a resposta é a mesma de um e-mail com conta

### Requirement: Reenvio do link
A Tehia SHALL aceitar um novo pedido de link só depois de 60 segundos do anterior, e o link anterior MUST deixar de valer quando o novo for enviado.

#### Scenario: Reenvio antes de 60 segundos
- **WHEN** a pessoa pede outro link antes de 60 segundos
- **THEN** a API responde 202 neutro e não envia nada; na tela, o botão "Enviar de novo" só fica disponível após 60 segundos

#### Scenario: Reenvio depois de 60 segundos
- **WHEN** a pessoa pede outro link depois de 60 segundos
- **THEN** o novo link é enviado e o anterior não entra mais

### Requirement: Normalização do e-mail
A Tehia SHALL normalizar o e-mail antes de comparar, ignorando espaços e diferença entre maiúsculas e minúsculas. O e-mail MUST ter até 254 caracteres, uma `@`, um domínio com ponto e nenhum espaço ou caractere de controle.

#### Scenario: E-mail digitado com maiúsculas e espaço
- **WHEN** a pessoa digita `Ana@Exemplo.com ` e depois `ana@exemplo.com`
- **THEN** as duas entradas levam à mesma conta

#### Scenario: E-mail inválido
- **WHEN** a pessoa informa um e-mail sem `@` ou sem domínio com ponto
- **THEN** a tela recusa o pedido sem enviar nada

### Requirement: Limite de pedidos
A API SHALL limitar os pedidos de entrada por origem, por e-mail (5 envios por hora) e no total (200 envios a cada 15 minutos). O excesso por origem ou no total MUST receber `muitas_tentativas`; o excesso por e-mail MUST receber a mesma resposta 202 neutra, sem envio. O limite por origem (10 a cada 15 minutos) só vale com `WEB_CABECALHO_IP` configurado.

#### Scenario: Excesso de pedidos
- **WHEN** uma origem excede o limite de pedidos de entrada
- **THEN** a API responde `muitas_tentativas` e nenhum e-mail é enviado

#### Scenario: Excesso por e-mail
- **WHEN** o mesmo e-mail passa de 5 envios em uma hora
- **THEN** a API responde 202 neutro e nenhum e-mail é enviado

### Requirement: Primeiro acesso
A Tehia SHALL exigir, no primeiro acesso, 18 anos ou mais, o aceite do termo de uso e um apelido. Sem cadastro concluído, a pessoa MUST NOT acessar Meu espaço, Início ou Conta.

#### Scenario: Cadastro concluído
- **WHEN** a pessoa informa o apelido, confirma 18 anos ou mais e aceita o termo
- **THEN** o cadastro fica concluído e ela segue para o destino que pediu

#### Scenario: Acesso sem cadastro
- **WHEN** uma pessoa com sessão, mas sem cadastro concluído, abre Meu espaço
- **THEN** ela é levada à tela de cadastro e a volta fica guardada

#### Scenario: Apelido com as regras de exibição
- **WHEN** a pessoa escolhe o apelido na tela de cadastro
- **THEN** a tela mostra "É assim que os grupos vão ver você"

### Requirement: Sessão web
A Tehia SHALL manter a sessão em cookie `HttpOnly`, `Secure` e `SameSite=Lax`, com validade de 30 dias e revogação pela pessoa em Conta. Escritas na API MUST exigir `Origin` igual à origem do portal e `Content-Type: application/json`.

#### Scenario: Sessão vencida com o app aberto
- **WHEN** a sessão vence enquanto a pessoa usa o app
- **THEN** a próxima ação leva à tela Entrar, e depois de entrar ela volta à tela onde estava

#### Scenario: Revogação em Conta
- **WHEN** a pessoa toca em "Sair de todos os aparelhos" em Conta
- **THEN** todas as sessões dela deixam de valer

#### Scenario: Escrita de outra origem
- **WHEN** uma escrita chega com `Origin` diferente da origem do portal
- **THEN** a API recusa a escrita

### Requirement: Tarefa privada no Meu espaço
A pessoa SHALL criar, concluir e descartar tarefas no Meu espaço, com selo fixo "Só você vê". Tarefa concluída ou descartada sozinha MUST ser sempre privada, em qualquer canal, e o texto, o assunto, o horário e a quantidade dela MUST NOT sair para outra pessoa.

#### Scenario: Tarefa criada no Meu espaço
- **WHEN** a pessoa escreve uma tarefa e toca em "Fiz" ou "Descartar"
- **THEN** a tarefa aparece como privada e o selo "🔒 Só você vê" fica visível

#### Scenario: Meu espaço vazio
- **WHEN** a pessoa não tem tarefas
- **THEN** a tela mostra "Nada por aqui. Que tal uma coisa pequena?"

#### Scenario: Toque duplo em "Fiz"
- **WHEN** a pessoa toca duas vezes em "Fiz" na mesma tarefa
- **THEN** a tarefa é concluída e pontuada uma vez só

#### Scenario: Concluir sem internet
- **WHEN** o envio de "Fiz" ou "Descartar" falha
- **THEN** a tarefa volta à lista e aparece "Não deu para salvar. Tentar de novo"

#### Scenario: Atualização otimista
- **WHEN** a pessoa toca em "Fiz" ou "Descartar"
- **THEN** a tela mostra a mudança na hora e o botão fica desativado até a resposta

### Requirement: Conta sem telefone
A conta da web SHALL existir sem telefone. O worker de envios do WhatsApp MUST NOT tentar envio para conta sem telefone, e os demais destinatários MUST receber normalmente.

#### Scenario: Conta da web no envio
- **WHEN** o worker processa envios e encontra uma conta sem telefone
- **THEN** nenhuma tentativa de envio é feita para ela e os outros recebem

#### Scenario: Consulta de conta sem telefone
- **WHEN** uma consulta de identidade encontra conta sem telefone
- **THEN** ela devolve nulo, sem erro

### Requirement: Apagar conta
A pessoa SHALL apagar a conta em Conta, digitando APAGAR para confirmar. O apagamento MUST remover tudo: tarefas, marcações, reações, sessões e links de entrada, e MUST remover a participação em desafios. Os dias já somados MUST continuar no total do grupo como um número sem ligação com a pessoa.

#### Scenario: Confirmação
- **WHEN** a pessoa toca em "Apagar tudo" em Conta
- **THEN** a tela pede para digitar APAGAR antes de apagar

#### Scenario: Apagamento concluído
- **WHEN** a pessoa confirma o apagamento
- **THEN** nenhum dado dela permanece, inclusive marcações e reações, e a sessão deixa de valer

#### Scenario: Conta com desafio ativo
- **WHEN** a pessoa apaga a conta estando em um desafio
- **THEN** o desafio segue para os demais participantes, com o dono trocado conforme as regras de desafio

### Requirement: Sem dados nos logs
A Tehia MUST NOT gravar e-mail, telefone, token ou texto de tarefa em logs.

#### Scenario: Pedido de link registrado
- **WHEN** um pedido de link é processado
- **THEN** o log não contém o e-mail, o link nem o token

### Requirement: Flag de entrada
Todas as rotas web SHALL existir apenas com `WEB_ATIVA` ligada, que vem desligada por padrão. Com a flag desligada, a API MUST responder como antes deste change.

#### Scenario: Flag desligada
- **WHEN** a API sobe sem `WEB_ATIVA`
- **THEN** as rotas `/api/*` da web respondem como inexistentes e o restante segue igual

### Requirement: Termo e privacidade
O termo de uso e a política de privacidade SHALL dizer que a Tehia guarda e-mail, que o grupo vê apelido, pontos e total de dias ativos, e que tarefas privadas nunca aparecem para outras pessoas.

#### Scenario: Leitura antes do aceite
- **WHEN** a pessoa lê o termo no cadastro
- **THEN** o texto informa o que o grupo vê e o que nunca vê
