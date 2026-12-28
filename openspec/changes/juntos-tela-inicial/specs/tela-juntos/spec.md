# Spec Delta

## Purpose

Faz da tela inicial do portal o lugar do grupo, sem expor nada que seja só de uma pessoa.

## ADDED Requirements

### Requirement: Grupo no cartão do desafio
A lista de desafios SHALL trazer, por desafio, o total e a meta do grupo, os pontos de quem lê e quem está na sessão agora. O total e a meta MUST seguir a mesma regra do placar: nulos com menos de 4 participantes, e dia ativo privado de hoje só entra a partir de amanhã. Quem não participa MUST NOT receber nada do desafio.

#### Scenario: Grupo com menos de 4 pessoas
- **WHEN** quem participa abre a tela e o desafio tem 3 pessoas
- **THEN** o total e a meta vêm nulos

#### Scenario: Tarefa privada concluída hoje
- **WHEN** um participante conclui uma tarefa privada hoje e não marca o dia
- **THEN** o total visto pelos outros não muda hoje e nada da tarefa aparece

#### Scenario: Quem não participa
- **WHEN** uma pessoa sem participação abre a tela
- **THEN** o desafio não aparece

### Requirement: Quem está focando
Com as salas ligadas, o cartão SHALL mostrar somente o que a tela do desafio já mostra ao participante: apelido e modo de quem está na sessão. Com `SALAS_ATIVAS` desligada o campo MUST ser nulo.

#### Scenario: Sessão em andamento
- **WHEN** alguém do grupo está numa sessão
- **THEN** o cartão mostra o apelido dessa pessoa e oferece "Bora junto"

#### Scenario: Salas desligadas
- **WHEN** as salas estão desligadas
- **THEN** o cartão não mostra sessão nem "Bora junto"

### Requirement: Tela inicial "Juntos"
A tela inicial SHALL mostrar os cartões dos desafios, o progresso pessoal e um atalho para "Meu espaço", e MUST NOT listar tarefas. Sem desafio em andamento, ela SHALL explicar em poucas linhas como funciona em grupo.

#### Scenario: Pessoa sem desafio
- **WHEN** a pessoa abre a tela sem nenhum desafio
- **THEN** ela vê como funciona em grupo e o botão de criar desafio

### Requirement: Comemoração e fim
A comemoração de marcação no desafio SHALL dizer o que a pessoa somou ao grupo. Tarefa privada e sessão MUST NOT prometer soma imediata. O fim do desafio SHALL ter texto diferente quando a meta foi batida.

#### Scenario: Marcou hoje
- **WHEN** a pessoa marca o dia de hoje
- **THEN** a comemoração diz que ela somou 1 dia ao grupo

#### Scenario: Meta batida
- **WHEN** o desafio termina com o total igual ou maior que a meta
- **THEN** o texto do fim diz que a meta foi batida
