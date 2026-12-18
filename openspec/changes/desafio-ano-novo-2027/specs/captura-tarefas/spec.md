# Spec Delta

## Purpose

Permite que a pessoa jogue tarefas para a Tehia do jeito que for mais fácil (texto, áudio ou mensagem encaminhada) e receba de volta uma tarefa confirmada, com data, hora e peso.

## ADDED Requirements

### Requirement: Captura por texto
O sistema SHALL transformar uma mensagem de texto livre em uma ou mais tarefas propostas, com descrição, data e hora quando houver, e peso sugerido.

#### Scenario: Texto com várias tarefas
- **WHEN** a pessoa envia "pagar a luz amanhã, lavar a louça e fechar o relatório até sexta"
- **THEN** a Tehia propõe 3 tarefas com datas e pesos sugeridos e pede confirmação antes de salvar

### Requirement: Captura por áudio
O sistema SHALL transcrever o áudio recebido, descartar o arquivo de áudio logo após a transcrição e tratar o texto como captura por texto.

#### Scenario: Áudio vira lista
- **WHEN** a pessoa envia um áudio listando tarefas
- **THEN** a Tehia propõe a lista transcrita para confirmação
- **AND** nenhum arquivo de áudio permanece armazenado

#### Scenario: Áudio no plano grátis
- **WHEN** uma pessoa do plano grátis, fora do período do desafio, envia um áudio
- **THEN** a Tehia não transcreve, explica com tom gentil que áudio é do plano completo e convida a mandar por texto

### Requirement: Captura por mensagem encaminhada
O sistema SHALL reconhecer mensagens encaminhadas e interpretá-las como pedido de tarefa vindo de outra pessoa, guardando apenas a tarefa extraída e nunca o texto original nem o remetente.

#### Scenario: Recado da família
- **WHEN** a pessoa encaminha "não esquece de levar o filho na creche amanhã às 7h30"
- **THEN** a Tehia propõe a tarefa "Levar o filho na creche" para o dia seguinte às 7h30 e pede confirmação
- **AND** o texto original encaminhado não é armazenado

#### Scenario: Encaminhada no plano grátis
- **WHEN** uma pessoa do plano grátis, fora do período do desafio, encaminha uma mensagem
- **THEN** a Tehia explica que encaminhar é do plano completo e convida a reescrever a tarefa por texto

### Requirement: Datas relativas confirmadas
Como a mensagem encaminhada não traz a data em que foi escrita, o sistema MUST interpretar datas relativas ("amanhã", "sexta") a partir do momento em que recebe a mensagem e MUST sempre exibir a data absoluta na confirmação.

#### Scenario: "Amanhã" encaminhado
- **WHEN** uma mensagem encaminhada diz "amanhã" e chega num dia qualquer
- **THEN** a confirmação mostra a data resolvida explicitamente e oferece a opção de mudar

### Requirement: Confirmação antes de salvar
Nenhuma tarefa capturada SHALL ser salva ou agendada sem a confirmação da pessoa, feita por uma pergunta com opções (Salvar / Mudar / Descartar).

#### Scenario: Pessoa descarta
- **WHEN** a pessoa escolhe "Descartar" na confirmação
- **THEN** nenhuma tarefa é salva e nenhum lembrete é criado

#### Scenario: Sem resposta à confirmação
- **WHEN** a confirmação fica sem resposta por 12 horas
- **THEN** a proposta expira sem salvar a tarefa

### Requirement: Protocolo de crise em toda entrada
O sistema MUST aplicar o protocolo fixo de crise da base (palavras-chave, sem IA) ao texto digitado, ao texto transcrito do áudio e ao texto encaminhado, antes de qualquer processamento por IA.

#### Scenario: Palavra de crise no áudio
- **WHEN** a transcrição de um áudio contém uma palavra-chave de crise
- **THEN** a Tehia envia a mensagem fixa com CVV 188 e SAMU 192, pausa os lembretes e gera o alerta para revisão humana, sem chamar a IA
