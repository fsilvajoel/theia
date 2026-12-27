## ADDED Requirements

### Requirement: Nenhum processamento de áudio antes do aceite
O sistema MUST NOT baixar nem transcrever áudio de quem não tem aceite registrado, e SHALL pedir que a pessoa responda por escrito.

#### Scenario: Áudio de número novo
- **WHEN** um número sem aceite envia áudio
- **THEN** nada é baixado nem enviado à transcrição e a pessoa recebe o pedido de responder por escrito

#### Scenario: Áudio depois do aceite
- **WHEN** quem já aceitou envia áudio
- **THEN** o áudio é transcrito e descartado como hoje

### Requirement: Consentimento completo e explícito
O pedido de aceite SHALL informar o tratamento das tarefas, a possibilidade de dado sensível, o cuidado com dados de terceiros, o envio ao exterior e onde ler o termo, e MUST exigir a declaração de 18 anos ou mais.

#### Scenario: Aceite com declaração de idade
- **WHEN** a pessoa aceita declarando ter 18 anos ou mais
- **THEN** o cadastro segue

#### Scenario: Menor de idade
- **WHEN** a pessoa indica ter menos de 18 anos
- **THEN** o cadastro é encerrado e os dados dela são apagados

#### Scenario: Resposta ambígua
- **WHEN** a resposta não é um aceite nem uma recusa reconhecidos
- **THEN** o sistema repete a pergunta sem registrar aceite

### Requirement: Registro do aceite com versão do termo
O sistema SHALL gravar o momento e a versão do termo aceito no instante do aceite, inclusive para quem vai para a fila de espera ou começa no dia seguinte.

#### Scenario: Aceite com vaga
- **WHEN** a pessoa aceita
- **THEN** o momento e a versão são gravados antes de perguntar o nome

#### Scenario: Aceite sem vaga imediata
- **WHEN** a pessoa aceita e vai para a fila ou para o dia seguinte
- **THEN** o momento e a versão ficam registrados

### Requirement: Recusa apaga e a mensagem é verdadeira
Na recusa, o sistema SHALL apagar o cadastro, o estado da conversa, os eventos e a cópia de mensagens daquele número, e MUST NOT afirmar que nada foi guardado quando algo foi.

#### Scenario: Recusa
- **WHEN** a pessoa escolhe não aceitar
- **THEN** não sobra linha dela nas tabelas da aplicação, salvo o identificador técnico de mensagem com prazo de expiração
- **AND** a resposta diz o que foi apagado

#### Scenario: Volta depois de recusar
- **WHEN** o mesmo número escreve de novo
- **THEN** começa um cadastro novo, com o aviso e o pedido de aceite

### Requirement: Expiração de cadastro sem aceite
O sistema SHALL apagar os dados de números sem aceite registrado depois do prazo configurado.

#### Scenario: Cadastro abandonado
- **WHEN** um número sem aceite ultrapassa o prazo
- **THEN** os dados dele são apagados

#### Scenario: Cadastro aceito
- **WHEN** há aceite registrado, mesmo em fila de espera
- **THEN** a expiração não o alcança
