# Spec Delta

## Purpose

Organiza o Desafio 21 dias de 2027 como uma turma com vagas limitadas e um calendário que libera recursos e marcos ao longo das semanas, servindo de gancho de lançamento.

## ADDED Requirements

### Requirement: Turma com vagas limitadas
Cada turma SHALL ter um teto de vagas configurável (150 na turma 1). Quem chega depois de a turma lotar MUST entrar na fila de espera.

#### Scenario: Turma lotada
- **WHEN** a pessoa manda a primeira mensagem e a turma já tem 150 inscritos
- **THEN** a Tehia avisa que as vagas acabaram e registra a pessoa na fila de espera da próxima turma

### Requirement: Entrada só por opt-in
A pessoa SHALL entrar no desafio apenas enviando a primeira mensagem para a Tehia, e o onboarding MUST respeitar o limite diário de entradas em lote.

#### Scenario: Limite diário atingido
- **WHEN** o limite de onboarding do dia já foi atingido
- **THEN** a pessoa recebe uma mensagem de que o onboarding dela começa no dia seguinte

### Requirement: Calendário do desafio
O desafio SHALL começar na data de início da turma (02/01/2027 na turma 1) e durar 21 dias. Cada pessoa MUST ver em qual dia do desafio está.

#### Scenario: Dia do desafio no resumo
- **WHEN** o resumo noturno é enviado no quinto dia
- **THEN** ele mostra "dia 5 de 21"

### Requirement: Liberação das guildas na semana 2
As guildas SHALL ficar disponíveis a partir do oitavo dia do desafio, com um aviso de liberação para todos os participantes.

#### Scenario: Tentativa antes da liberação
- **WHEN** a pessoa pede para criar uma guilda no dia 3
- **THEN** a Tehia diz que as guildas abrem no dia 8

#### Scenario: Dia da liberação
- **WHEN** começa o dia 8
- **THEN** cada participante recebe o aviso "guildas liberadas" com o jeito de criar ou entrar em uma

### Requirement: Marcos dos dias 7 e 21
No fim do dia 7 e do dia 21, o sistema SHALL gerar e enviar o card de retrospectiva da pessoa.

#### Scenario: Fim do dia 21
- **WHEN** termina o dia 21
- **THEN** a pessoa recebe o card final e a oferta do plano completo com preço de fundador da turma

### Requirement: Oferta paga
A oferta do plano completo SHALL ser apresentada entre o dia 14 e o dia 21, com pagamento por Pix manual nesta fase.

#### Scenario: Oferta no dia 14
- **WHEN** começa o dia 14
- **THEN** a pessoa recebe a oferta do plano completo, sem nenhuma cobrança automática
