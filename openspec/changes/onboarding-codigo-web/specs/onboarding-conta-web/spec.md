## ADDED Requirements

### Requirement: Oferta da conta da web no primeiro contato
Com a ligação de contas ativa e o endereço do portal configurado, a primeira mensagem do onboarding SHALL dizer onde pegar o código (tela Conta) e o formato `LIGAR CÓDIGO`. A oferta MUST NOT pedir resposta nem se repetir.

#### Scenario: Ligação ativa
- **WHEN** um número novo manda a primeira mensagem
- **THEN** o aviso inclui a linha com o endereço da tela Conta, seguido do pedido de aceite de sempre

#### Scenario: Ligação desligada
- **WHEN** a chave está desligada
- **THEN** as mensagens são as mesmas de antes

#### Scenario: Quem ignora a linha
- **WHEN** a pessoa responde ao aceite
- **THEN** o cadastro segue sem nova menção à conta da web

### Requirement: Resumo com código pendente
Enquanto houver código enviado pelo número e não confirmado, o sistema MUST NOT perguntar sobre o resumo do fim do dia nem marcar a pergunta como feita.

#### Scenario: Cadastro concluído antes da confirmação na web
- **WHEN** a pessoa manda o código, responde 1 e termina o cadastro antes de confirmar na web
- **THEN** a mensagem de conclusão sai sem a pergunta do resumo
