# Spec Delta

## Purpose

Transforma tarefas cumpridas na moeda do produto: cada tarefa tem peso, cada dia tem uma meta de pontos calibrada pela bateria da pessoa, e a sequência perdoa, sem culpa.

## ADDED Requirements

### Requirement: Peso das tarefas em escala fixa
Toda tarefa SHALL ter um peso de 1 (leve), 3 (média) ou 5 (crítica). A Tehia MUST propor o peso, e a pessoa pode corrigi-lo na confirmação ou depois.

#### Scenario: Peso proposto
- **WHEN** a pessoa captura "levar o filho na creche" e "lavar a louça"
- **THEN** a Tehia propõe "creche" como crítica (5) e "louça" como leve (1), e a pessoa confirma ou ajusta

#### Scenario: Peso fora da escala
- **WHEN** a pessoa tenta definir o peso 10
- **THEN** a Tehia oferece apenas as opções leve, média e crítica

### Requirement: Pontos ao concluir
O sistema SHALL somar o peso da tarefa aos pontos do dia quando a pessoa responder "Fiz", e MUST contar cada tarefa uma única vez.

#### Scenario: Fiz em lembrete
- **WHEN** a pessoa responde "Fiz" ao lembrete de uma tarefa de peso 3
- **THEN** os pontos do dia aumentam em 3 e a Tehia mostra o progresso até a meta

#### Scenario: Fiz repetido
- **WHEN** a pessoa responde "Fiz" duas vezes para a mesma tarefa
- **THEN** os pontos são somados só uma vez

### Requirement: Meta diária de pontos
A pessoa SHALL definir uma meta de pontos para o dia, com mínimo de 3. A partir do segundo dia, a Tehia MUST sugerir a meta com base na média dos últimos dias.

#### Scenario: Primeiro dia
- **WHEN** a pessoa começa o desafio
- **THEN** a Tehia pergunta quantos pontos ela quer fazer hoje, sugerindo 10

#### Scenario: Meta abaixo do mínimo
- **WHEN** a pessoa define a meta 1
- **THEN** a Tehia ajusta para 3 e explica com leveza que esse é o mínimo

### Requirement: Bateria do dia
No check-in da manhã, o sistema SHALL perguntar, de forma opcional, se a bateria está baixa, média ou cheia, e MUST usar a resposta só para calibrar a meta sugerida. Exige consentimento prévio de um toque. Entra na onda P1, opcional e atrás da flag `bateria_ativa`; com a flag desligada, a pergunta não é feita.

#### Scenario: Bateria baixa
- **WHEN** a pessoa responde "baixa" e sua média recente é 10 pontos
- **THEN** a Tehia sugere uma meta menor (cerca de 6, nunca abaixo de 3) com mensagem acolhedora

#### Scenario: Sem consentimento
- **WHEN** a pessoa não deu o consentimento da bateria
- **THEN** a pergunta da bateria não é feita e a meta é sugerida só pelo histórico

#### Scenario: Sem comentário clínico
- **WHEN** a pessoa informa bateria baixa por vários dias seguidos
- **THEN** a Tehia não faz diagnóstico nem comentário sobre saúde e só mantém a meta calibrada

### Requirement: Dia na meta e sequência com coringa
Um dia SHALL contar como "na meta" quando os pontos atingem a meta do dia. A sequência MUST tolerar um dia fora da meta por semana (coringa) sem zerar.

#### Scenario: Coringa usado
- **WHEN** a pessoa fica fora da meta pela primeira vez na semana
- **THEN** a sequência se mantém e a Tehia avisa que o coringa da semana foi usado

### Requirement: Resgate por tarefa
Quando a sequência é quebrada, o sistema SHALL oferecer um resgate: concluir no dia seguinte uma tarefa de peso 3 ou mais restaura a sequência. O resgate vale no máximo uma vez a cada 7 dias.

#### Scenario: Resgate concluído
- **WHEN** a sequência quebrou ontem e hoje a pessoa conclui uma tarefa de peso 3
- **THEN** a sequência é restaurada e a Tehia comemora sem culpa

#### Scenario: Resgate já usado
- **WHEN** a pessoa já usou o resgate nos últimos 7 dias
- **THEN** a sequência recomeça do zero com mensagem acolhedora de recomeço

### Requirement: Resumo noturno
No fim do dia, o sistema SHALL enviar um resumo de até 3 linhas: pontos feitos e meta, o que fica para amanhã e o dia do desafio. O resumo MUST falar só de tarefas e nunca perguntar sobre sentimentos.

#### Scenario: Dia abaixo da meta
- **WHEN** a pessoa fez 6 de 10 pontos
- **THEN** o resumo mostra "6 de 10", lista o que fica para amanhã e não usa linguagem de culpa
