## ADDED Requirements

### Requirement: Sem eco no WhatsApp
Tarefa criada pelo Muse MUST NOT entrar no resumo "Anotei" do WhatsApp nem contar no teto diário de resumos. O lembrete no horário MUST continuar.

#### Scenario: Criada no Muse
- **WHEN** a pessoa com avisos ligados anota uma tarefa no Muse, com ou sem horário
- **THEN** nenhum resumo é enviado

#### Scenario: Horário chega
- **WHEN** chega o horário de uma tarefa criada no Muse
- **THEN** o lembrete sai como o das tarefas do portal

#### Scenario: Criada no portal
- **WHEN** há tarefas do portal e do Muse sem resumo
- **THEN** o resumo traz só as do portal

### Requirement: Alterações pelo Muse não ecoam
Concluir, remover, remarcar e desfazer pelo Muse MUST NOT devolver ao resumo uma tarefa que já não estava nele.

#### Scenario: Remarcar tarefa já lembrada
- **WHEN** a pessoa remarca pelo Muse, ou desfaz a remarcação de, uma tarefa do portal já lembrada
- **THEN** nenhum "Anotei" é enviado e o horário novo segue valendo para o lembrete
