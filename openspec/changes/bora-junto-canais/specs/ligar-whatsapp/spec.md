# Spec Delta

## Purpose

Ter uma conta só na web e no WhatsApp, sem permitir que alguém tome a conta de outra pessoa.

## ADDED Requirements

### Requirement: Flag da ligação
A ligação SHALL existir só com `LIGAR_WHATSAPP_ATIVO`, que MUST exigir `WEB_ATIVA`.

#### Scenario: Flag desligada
- **WHEN** a flag está desligada
- **THEN** as rotas não existem e `LIGAR <código>` segue o caminho normal

### Requirement: Código de uso único
Quem tem cadastro e não tem número ligado SHALL poder gerar um código de 8 caracteres, válido por 10 minutos, no máximo 5 por hora. Só o resumo MUST ficar no banco. Cinco erros do mesmo número em 15 minutos MUST bloquear novas tentativas. `LIGAR` encaminhado MUST ser recusado sem gastar o código.

#### Scenario: Gerar
- **WHEN** a pessoa pede o código em Conta
- **THEN** ele aparece uma vez na resposta e não vai para log nem evento

#### Scenario: Tarefa que começa com ligar
- **WHEN** a pessoa manda "ligar dentista"
- **THEN** a mensagem continua sendo tarefa

### Requirement: Três confirmações
A ligação SHALL exigir o código enviado, o "1" digitado no WhatsApp e a confirmação logada na web, que mostra o final do número e MUST valer só para o código exibido. As respostas no WhatsApp MUST NOT trazer dado da conta web.

#### Scenario: Sem o "1"
- **WHEN** a pessoa responde "2" ou deixa vencer
- **THEN** nada é ligado

#### Scenario: Código trocado
- **WHEN** a confirmação se refere a um código já substituído
- **THEN** é recusada com 409 `codigo_mudou`

#### Scenario: Número já ligado
- **WHEN** o número já pertence a uma conta com e-mail
- **THEN** a ligação é recusada

### Requirement: Junção de contas
Se o número tem cadastro, SHALL sobreviver a conta do WhatsApp; senão, a da web. A junção MUST ser uma transação, sem perder tarefa nem dia ativo, sem repetir ponto no mesmo desafio e dia, e MUST manter a pausa de qualquer das duas.

#### Scenario: Mesmo desafio e mesmo dia
- **WHEN** as duas contas marcaram o mesmo dia no mesmo desafio
- **THEN** sobra uma participação e um ponto

#### Scenario: Erro no meio
- **WHEN** a junção falha
- **THEN** as duas contas ficam como estavam

#### Scenario: APAGAR durante a junção
- **WHEN** o número absorvido responde ao APAGAR enquanto a junção termina
- **THEN** recebe uma só resposta, que não afirma ter apagado

### Requirement: Desligar o WhatsApp
Em Conta, a pessoa SHALL poder desligar o número. A conta MUST manter e-mail, tarefas e dias; o vínculo do Muse e a conversa pendente MUST sair.

#### Scenario: Desligar
- **WHEN** a pessoa confirma o desligamento
- **THEN** a conta volta a ser só web, e nova mensagem daquele número começa outro cadastro
