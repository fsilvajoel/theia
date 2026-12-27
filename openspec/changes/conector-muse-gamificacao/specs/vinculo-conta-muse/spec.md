# Spec Delta

## Purpose

Liga a conta do Muse de uma pessoa ao seu telefone na Tehia, com prova de posse e consentimento, e permite desfazer essa ligação a qualquer momento.

## ADDED Requirements

### Requirement: Código de vínculo pedido pelo WhatsApp
Com o conector ligado, a Tehia SHALL gerar, a pedido da pessoa pelo comando `MUSE`, um código de uso único com validade de 10 minutos, e MUST avisar que o código não deve ser passado a ninguém. Só quem consentiu no cadastro recebe código.

#### Scenario: Pessoa cadastrada pede o código
- **WHEN** uma pessoa com cadastro ativo ou pausado envia `MUSE`
- **THEN** a Tehia responde com o código, a validade e o aviso para não compartilhar

#### Scenario: Pessoa sem consentimento pede o código
- **WHEN** um telefone sem cadastro concluído envia `MUSE`
- **THEN** nenhum código é gerado e a conversa segue como hoje

#### Scenario: Novo pedido invalida o anterior
- **WHEN** a pessoa pede um segundo código antes de usar o primeiro
- **THEN** apenas o segundo é aceito

#### Scenario: Desvínculo com o conector desligado
- **WHEN** `MUSE_ATIVO` está desligada e uma pessoa com vínculo envia `MUSE SAIR`
- **THEN** o vínculo é desfeito, para não voltar a valer quando a flag for religada

#### Scenario: Conector desligado
- **WHEN** `MUSE_ATIVO` está desligada e a pessoa envia `MUSE`
- **THEN** a palavra não é tratada como comando e nenhum código é gerado

### Requirement: Autorização exige código e consentimento explícito
A autorização SHALL seguir OAuth 2.1 com PKCE. A página de autorização MUST pedir o código e um aceite explícito que informe quais dados vão para a Meta, o limite de 18 anos e como desfazer. O sistema MUST registrar a data e a versão do texto aceito. O URI de redirecionamento MUST estar na lista permitida por configuração, e a página MUST mostrar o destino da autorização.

#### Scenario: Autorização concluída
- **WHEN** a pessoa informa um código válido e marca o aceite
- **THEN** o conector recebe a autorização e o vínculo fica registrado com o aceite

#### Scenario: Redirecionamento não permitido
- **WHEN** um cliente se registra ou pede autorização com URI fora da lista permitida
- **THEN** o pedido é recusado sem redirecionar e sem pedir código

#### Scenario: Sem aceite
- **WHEN** a pessoa informa o código e não marca o aceite
- **THEN** nada é autorizado e o código continua válido até expirar

#### Scenario: Código errado, usado ou vencido
- **WHEN** o código informado não é válido
- **THEN** a página recusa com a mesma mensagem genérica nos três casos

#### Scenario: Tentativas demais
- **WHEN** há 5 tentativas erradas na mesma autorização ou o limite por origem ou global é excedido
- **THEN** novas tentativas são recusadas por um período

### Requirement: Credenciais de acesso
Tokens e códigos SHALL ser opacos e guardados só como resumo criptográfico. O token de acesso MUST expirar em até 1 hora, ser renovável, valer só para o conector da Tehia e para os escopos concedidos (leitura, ou leitura e escrita). Tokens MUST NOT aparecer em URLs ou logs. A renovação MUST ser rotativa, e o reuso de um token de renovação já trocado MUST revogar o vínculo.

#### Scenario: Token de outro destino
- **WHEN** chega um token emitido para outro recurso
- **THEN** a chamada é recusada como não autorizada

#### Scenario: Token vencido
- **WHEN** o token de acesso expirou
- **THEN** a chamada é recusada e a renovação emite um novo sem pedir outro código

#### Scenario: Renovação reutilizada
- **WHEN** um token de renovação já trocado é apresentado de novo
- **THEN** a chamada é recusada e todos os tokens daquele vínculo são revogados

#### Scenario: Escopo só de leitura
- **WHEN** um token só de leitura chama `registrar_conclusao`
- **THEN** a chamada é recusada e nada muda

### Requirement: Identidade vem só do token
Toda chamada de ferramenta SHALL agir sobre a pessoa ligada ao token. O conector MUST NOT aceitar telefone ou identificador de pessoa como argumento.

#### Scenario: Tarefa de outra pessoa
- **WHEN** uma chamada informa o identificador de uma tarefa de outra conta
- **THEN** nada muda e a resposta não revela que a tarefa existe

#### Scenario: Chamada sem token
- **WHEN** qualquer ferramenta é chamada sem token válido
- **THEN** o conector responde 401 com a indicação de onde autenticar e nenhum dado

### Requirement: Revogação e exclusão
A pessoa SHALL poder desfazer o vínculo pelo comando `MUSE SAIR` ou pela revogação OAuth, com efeito na chamada seguinte. `MUSE SAIR` MUST revogar também códigos de vínculo e de autorização pendentes, e MUST funcionar mesmo com o conector desligado. O `APAGAR` confirmado MUST remover vínculos, códigos e tokens.

#### Scenario: Desvínculo pelo WhatsApp
- **WHEN** a pessoa envia `MUSE SAIR` e depois o Muse chama uma ferramenta
- **THEN** a chamada é recusada como não autorizada

#### Scenario: Exclusão de dados
- **WHEN** a pessoa confirma o `APAGAR`
- **THEN** nenhum registro de vínculo, código ou token dela permanece
