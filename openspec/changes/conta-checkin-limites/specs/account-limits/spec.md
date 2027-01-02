## ADDED Requirements

### Requirement: Check-in na ligação de contas
Uma conta que passa a ter telefone por ligação MUST ter horário de check-in: o dela, o da conta absorvida ou 08:00.

#### Scenario: Número sem cadastro
- **WHEN** uma conta só web é ligada a um número sem cadastro no telefone
- **THEN** o check-in fica em 08:00

### Requirement: Limite de pendentes no WhatsApp
A captura pelo WhatsApp MUST descartar texto que não se pode guardar e MUST NOT passar de 200 tarefas pendentes.

#### Scenario: Lista quase cheia
- **WHEN** chegam mais tarefas do que cabem
- **THEN** só as que cabem são anotadas e a pessoa é avisada com acolhimento
