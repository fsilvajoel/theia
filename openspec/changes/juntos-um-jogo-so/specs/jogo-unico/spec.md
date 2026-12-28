## ADDED Requirements

### Requirement: Flag desligada não muda nada
O sistema SHALL ter a flag `JOGO_UNICO_ATIVO`, desligada por padrão, e com ela desligada MUST se
comportar como antes.

#### Scenario: Conclusão com a flag desligada
- **WHEN** a pessoa conclui uma tarefa com a flag desligada
- **THEN** a resposta mostra pontos e meta do dia

### Requirement: Progresso em dias ativos
Com a flag ligada, a resposta do "Fiz", os comandos `META` e `PROGRESSO` e as ferramentas do Muse
SHALL falar de dias ativos e sequência, a mesma conta da web, sem pontos, peso nem meta.

#### Scenario: Marco de dias ativos
- **WHEN** a conclusão faz o total de dias ativos alcançar 3, 7 ou 21
- **THEN** a resposta comemora o marco uma única vez

#### Scenario: Contratos do Muse
- **WHEN** o Muse consulta o progresso, a próxima ação ou registra uma conclusão
- **THEN** os campos de pontos e meta vão nulos e o progresso traz os dias ativos

### Requirement: Jogo antigo desligado
Com a flag ligada, o check-in MUST NOT perguntar meta nem bateria, e o resumo noturno, os cards e
as guildas (inclusive `/g/` e `ver_guilda`) SHALL se comportar como desligados, mesmo com as flags
antigas ligadas.

#### Scenario: Página de guilda
- **WHEN** alguém abre `/g/{token}` com a flag ligada
- **THEN** recebe o 404 neutro

### Requirement: Dados preservados
Com a flag ligada, o sistema MUST continuar gravando os pontos e MUST NOT apagar dados do jogo
antigo, para que desligar a flag volte ao comportamento anterior.

#### Scenario: Conclusão com a flag ligada
- **WHEN** a pessoa conclui uma tarefa
- **THEN** o lançamento de pontos é gravado como antes
