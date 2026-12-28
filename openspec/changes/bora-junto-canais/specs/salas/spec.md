# Spec Delta

## Purpose

Fazer 25 minutos junto com o grupo do desafio, sem mostrar o que cada pessoa fez.

## ADDED Requirements

### Requirement: Flag das sessões
As sessões e o aviso SHALL existir só com `SALAS_ATIVAS`, que MUST exigir `DESAFIOS_ATIVOS`.

#### Scenario: Flag desligada
- **WHEN** `SALAS_ATIVAS` está desligada
- **THEN** as rotas de sala e de aviso respondem 404 e o worker não registra o envio

#### Scenario: Sem desafios
- **WHEN** `SALAS_ATIVAS` está ligada sem `DESAFIOS_ATIVOS`
- **THEN** a aplicação não sobe

### Requirement: Uma sessão por desafio
Só participantes SHALL ver e entrar, em desafio liberado e em andamento. MUST haver no máximo uma sessão vigente por desafio, com fim 25 minutos após o início.

#### Scenario: Segunda pessoa entra
- **WHEN** alguém toca em "Bora junto" às 10:10 numa sessão aberta às 10:00
- **THEN** entra nela, e todos terminam às 10:25

#### Scenario: Toques simultâneos
- **WHEN** duas pessoas abrem a sessão ao mesmo tempo
- **THEN** existe uma sessão com duas presenças

#### Scenario: Desafio alheio ou inexistente
- **WHEN** a pessoa não participa do desafio
- **THEN** a resposta é o mesmo 404 de um desafio inexistente

### Requirement: Presença
Cada pessoa SHALL aparecer como neutra (padrão) ou com a frase pronta do assunto. A lista MUST conter só quem está na sessão. Quem sai, é removida do desafio ou apaga a conta MUST sumir dela.

#### Scenario: Sozinha
- **WHEN** só a própria pessoa está na sessão
- **THEN** a tela não mostra ninguém além dela nem número de ausentes

#### Scenario: Sair
- **WHEN** a pessoa sai de uma sessão aberta
- **THEN** some da lista, não recebe a pergunta final e não recebe aviso naquele dia

### Requirement: Resposta final particular
Do fim da sessão até o fim do dia seguinte, no fuso da pessoa, ela SHALL poder responder Fiz, Avancei ou Travei, uma vez. A resposta MUST NOT chegar a outra pessoa, evento ou log, e MUST NOT marcar ponto. Só "Fiz" MUST guardar o dia do início como dia ativo.

#### Scenario: Antes do fim
- **WHEN** a resposta chega com a sessão em andamento
- **THEN** é recusada com 409 `sessao_em_andamento`

#### Scenario: Fiz
- **WHEN** a pessoa responde "Fiz"
- **THEN** o dia vira ativo, o total do grupo só o soma no dia seguinte e nenhuma marcação é criada

#### Scenario: Sessão do assunto
- **WHEN** quem entrou no modo do assunto responde e o dia ainda pode ser marcado
- **THEN** a tela oferece "Marcar o dia"

### Requirement: Aviso de sessão
O aviso por e-mail SHALL vir desligado. Ligado, MUST sair no máximo um por dia, das 9h às 21h (exclusive) no fuso da pessoa, com 5 minutos ou mais de sessão pela frente, só para quem não está nela. O texto MUST NOT trazer apelido e MUST ter link que desliga sem login.

#### Scenario: Segunda sessão no dia
- **WHEN** outra sessão começa depois de um aviso enviado naquele dia
- **THEN** nenhum outro e-mail sai

#### Scenario: Fora do horário
- **WHEN** são 21:00 no fuso da pessoa
- **THEN** o aviso não sai

#### Scenario: Desligar pelo link
- **WHEN** a pessoa abre o link do aviso e confirma no botão
- **THEN** o aviso é desligado; token inválido responde 404
