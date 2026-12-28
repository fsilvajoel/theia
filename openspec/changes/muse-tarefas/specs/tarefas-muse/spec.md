## ADDED Requirements

### Requirement: Listar as próprias tarefas
O conector MUST listar só as tarefas pendentes e as concluídas hoje da pessoa do token.

#### Scenario: Duas pessoas
- **WHEN** cada uma tem as suas tarefas e uma delas chama `listar_tarefas`
- **THEN** a resposta traz apenas as dela

### Requirement: Criar tarefa pelas regras da web
`criar_tarefa` MUST aplicar o mesmo limite de texto, pesos, regra de horário e teto de pendentes da web, sem usar IA.

#### Scenario: Horário desligado
- **WHEN** `AVISOS_WEB_ATIVOS` está desligado e chega um horário
- **THEN** nada é gravado e a resposta diz que horário não está disponível

### Requirement: Aceite para criar
O conector MUST recusar a criação para vínculo cujo aceite não cita criar tarefas.

#### Scenario: Vínculo anterior
- **WHEN** quem autorizou antes chama `criar_tarefa`
- **THEN** nada é gravado e a pessoa é orientada a conectar de novo
