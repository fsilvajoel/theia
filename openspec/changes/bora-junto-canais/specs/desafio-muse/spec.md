# Spec Delta

## Purpose

Ver e marcar desafios pelo Muse, só com o que a pessoa aceitou compartilhar.

## ADDED Requirements

### Requirement: Ferramentas condicionadas
`ver_desafios` e `marcar_desafio` SHALL existir só com `DESAFIOS_ATIVOS` e MUST exigir vínculo com o texto de aceite que cita os desafios, conferido a cada chamada.

#### Scenario: Flag desligada
- **WHEN** `DESAFIOS_ATIVOS` está desligada
- **THEN** o conector responde como antes, sem as duas ferramentas

#### Scenario: Aceite antigo
- **WHEN** o vínculo tem aceite anterior
- **THEN** as ferramentas não são listadas, a chamada é recusada e o restante do vínculo continua

### Requirement: Ver desafios
`ver_desafios` SHALL devolver só dados de desafio: apelidos do placar, pontos, total e meta quando visíveis e frases prontas de hoje e ontem. Desafio encerrado MUST sair da lista após 7 dias. MUST NOT devolver tarefa.

#### Scenario: Grupo pequeno
- **WHEN** o desafio tem menos de 4 participantes
- **THEN** total e meta vêm vazios

#### Scenario: Tarefa privada
- **WHEN** alguém do grupo concluiu tarefa privada
- **THEN** texto, horário e quantidade não aparecem na resposta

### Requirement: Marcar desafio
`marcar_desafio` SHALL marcar hoje ou ontem, sem duplicar. Sem desafio informado e com mais de um possível, MUST devolver as opções sem marcar. Concluir tarefa pelo Muse MUST NOT marcar desafio.

#### Scenario: Repetir o pedido
- **WHEN** a mesma marcação é pedida de novo
- **THEN** a resposta diz que já estava marcado

#### Scenario: Mais de um desafio
- **WHEN** há dois desafios marcáveis e nenhum foi informado
- **THEN** volta a lista para escolher e nada é marcado

#### Scenario: Desafio alheio
- **WHEN** o desafio informado não é da pessoa
- **THEN** a resposta é "não encontrado" e nada é marcado

### Requirement: Link da sessão
`ver_desafios` SHALL trazer em cada desafio o campo opcional `session_url`, com `{WEB_URL_BASE}/desafios/{id}/sala`, só com `SALAS_ATIVAS` e o desafio em andamento; senão, nulo. O link MUST NOT dizer se há alguém na sessão, nem quem.

#### Scenario: Salas ligadas
- **WHEN** o desafio está em andamento
- **THEN** `session_url` traz o link

#### Scenario: Salas desligadas ou desafio fora do período
- **WHEN** `SALAS_ATIVAS` está desligada, ou o desafio não começou, encerrou ou aguarda liberação
- **THEN** `session_url` é nulo
