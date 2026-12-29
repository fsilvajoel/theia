## ADDED Requirements

### Requirement: Remover a própria tarefa
`remover_tarefa` MUST tirar só tarefa pendente da pessoa do token, sem usar IA e sem mudar pontos, meta ou sequência.

#### Scenario: Tarefa de outra pessoa
- **WHEN** chega o identificador de uma tarefa alheia
- **THEN** nada muda e a resposta é a mesma de tarefa inexistente

#### Scenario: Chamada repetida
- **WHEN** a mesma remoção chega de novo
- **THEN** nada muda, o diário de desfazer é preservado e a resposta diz que já estava fora

### Requirement: Remarcar a própria tarefa
`remarcar_tarefa` MUST seguir a regra de horário da criação e mover os lembretes da tarefa.

#### Scenario: Tarefa anotada pelo WhatsApp
- **WHEN** ela é remarcada
- **THEN** o job do horário antigo é cancelado e um é agendado no novo

#### Scenario: Tarefa da web ou do Muse
- **WHEN** ela é remarcada
- **THEN** nenhum job é criado e a varredura de avisos volta a poder avisar quem os ligou

#### Scenario: Mesmo horário
- **WHEN** chega o horário que a tarefa já tem
- **THEN** nada muda

### Requirement: Desfazer a última alteração
`desfazer_alteracao` MUST reverter a última anotação, remoção ou remarcação dos últimos 30 minutos, do WhatsApp ou do Muse.

#### Scenario: Conclusão depois
- **WHEN** algo foi concluído depois da alteração
- **THEN** nada é alterado

#### Scenario: Chamada repetida
- **WHEN** `desfazer_alteracao` chega duas vezes
- **THEN** só a primeira muda algo

### Requirement: Aceite para alterar
O conector MUST recusar as três ferramentas para vínculo cujo aceite não as cita.

#### Scenario: Vínculo anterior
- **WHEN** quem autorizou antes chama uma delas
- **THEN** nada muda e a pessoa é orientada a conectar de novo
