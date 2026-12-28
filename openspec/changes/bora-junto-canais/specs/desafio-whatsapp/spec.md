# Spec Delta

## Purpose

Ver o desafio e marcar o dia pelo WhatsApp, sem expor tarefa e sem marcar por engano.

## ADDED Requirements

### Requirement: Comando DESAFIO
Com `DESAFIOS_ATIVOS` e cadastro completo, a mensagem inteira `DESAFIO` ou `DESAFIOS` SHALL mostrar um resumo com nome, dia, total do grupo quando visível e só a linha da própria pessoa. MUST NOT citar tarefa nem outra pessoa do placar.

#### Scenario: Um desafio em andamento
- **WHEN** a pessoa manda `DESAFIO` e ainda não marcou hoje
- **THEN** recebe o resumo e a pergunta numerada "marcar" ou "agora não"

#### Scenario: Sem desafio em andamento
- **WHEN** a pessoa não tem desafio em andamento
- **THEN** recebe a explicação e o link da web

#### Scenario: Flag desligada
- **WHEN** `DESAFIOS_ATIVOS` está desligada
- **THEN** a mensagem segue o caminho normal

### Requirement: Escolha do desafio
Com mais de um desafio, o sistema SHALL perguntar qual, com no máximo 4 opções. Acima de 4, MUST mostrar os 3 que terminam antes e a opção de ver na web. A IA MUST NOT escolher.

#### Scenario: Dois desafios
- **WHEN** a pessoa tem dois desafios e escolhe um número
- **THEN** recebe o resumo daquele desafio

### Requirement: Marcação explícita
Só a resposta à pergunta aberta SHALL marcar, e apenas o dia de hoje. "Fiz" e texto livre MUST NOT marcar. A pergunta MUST vencer em 1 hora ou na virada do dia local.

#### Scenario: Marcar
- **WHEN** a pessoa responde "marcar" à oferta
- **THEN** o dia é marcado uma vez

#### Scenario: Fiz logo depois
- **WHEN** a pessoa manda `FIZ` após o comando
- **THEN** conclui tarefa privada e não marca o desafio

#### Scenario: Pergunta velha
- **WHEN** a resposta chega após vencer, ou depois de outro fluxo
- **THEN** nada é marcado
