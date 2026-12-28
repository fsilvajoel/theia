# Spec Delta

## Purpose

Mostra a cada pessoa o próprio jogo, sem expor tarefa nem dados de outra pessoa.

## ADDED Requirements

### Requirement: Jogo pessoal
Para quem tem conta registrada, `GET /jogo` SHALL trazer o dia de hoje no fuso de quem lê, o total de dias ativos, a sequência atual e a maior, se hoje já é dia ativo, os marcos, o próximo marco e os dias ativos dos últimos 84 dias, hoje incluído, em ordem crescente. Os dias ativos e a sequência MUST ser os mesmos do progresso. A resposta MUST NOT conter dados de outra pessoa nem texto de tarefa.

#### Scenario: Conta sem atividade
- **WHEN** a pessoa sem dia ativo abre o jogo
- **THEN** os totais vêm zerados, o histórico vem vazio e o próximo marco é o de 3 dias

#### Scenario: Sequência quebrada
- **WHEN** a pessoa teve 5 dias seguidos, parou e voltou há 2 dias
- **THEN** a sequência atual é 2 e a maior é 5

#### Scenario: Virada do dia
- **WHEN** o dia vira no fuso de quem lê
- **THEN** hoje, a sequência e o histórico seguem o novo dia

#### Scenario: Sem sessão
- **WHEN** alguém sem conta registrada pede o jogo
- **THEN** o pedido é recusado como no progresso

### Requirement: Marcos
Cada marco SHALL informar a data do N-ésimo dia ativo quando alcançado e nada quando não alcançado.

#### Scenario: Marco alcançado
- **WHEN** a pessoa completa o sétimo dia ativo
- **THEN** o marco de 7 dias aparece alcançado nessa data e o próximo passa a ser o de 21

### Requirement: Retorno para o jogo
`/jogo` SHALL ser um destino permitido após entrar.

#### Scenario: Entrar a partir do jogo
- **WHEN** a pessoa pede o link de acesso com destino `/jogo`
- **THEN** ela volta para `/jogo` depois de entrar
