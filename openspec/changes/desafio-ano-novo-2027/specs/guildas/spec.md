# Spec Delta

## Purpose

Permite que amigos formem guildas e disputem um ranking de desempenho na meta, sem revelar nenhuma tarefa e sem conversa entre membros, como motor de engajamento e de viralização.

## ADDED Requirements

### Requirement: Apelido único
Para participar de guildas, a pessoa SHALL escolher um apelido único (3 a 20 caracteres, letras, números e _), que é a única identificação exibida a outros membros.

#### Scenario: Apelido já usado
- **WHEN** a pessoa escolhe um apelido que já existe
- **THEN** a Tehia pede outro e sugere variações livres

#### Scenario: Telefone nunca exposto
- **WHEN** um membro vê o ranking
- **THEN** nenhum telefone nem nome real aparece, apenas apelidos

### Requirement: Criar guilda
A pessoa SHALL poder criar uma guilda com nome, recebendo um código de convite. Cada guilda MUST ter no máximo 30 membros, e cada pessoa no máximo 3 guildas.

#### Scenario: Guilda criada
- **WHEN** a pessoa pede "criar guilda Firmes 2027"
- **THEN** a Tehia cria a guilda, informa o código e oferece a cutucada de convite pronta

### Requirement: Entrar em guilda
A pessoa SHALL entrar em uma guilda pelo código ou pelo link de convite. Se ela ainda não for usuária, a entrada MUST passar pelo onboarding e pela regra de vagas da turma.

#### Scenario: Entrada por link
- **WHEN** um novo usuário abre o link de convite e envia a mensagem pré-preenchida com o código
- **THEN** ele faz o onboarding e entra na guilda ao terminar

#### Scenario: Guilda cheia
- **WHEN** a pessoa tenta entrar numa guilda com 30 membros
- **THEN** a Tehia avisa que a guilda está cheia

### Requirement: Ranking por desempenho na meta
O ranking SHALL ordenar os membros por dias na meta nos últimos 7 dias e, no empate, pela média da % da meta cumprida com teto de 100% por dia. Pontos absolutos e tarefas MUST NOT ser exibidos.

#### Scenario: Quem infla pesos não dispara
- **WHEN** um membro faz 40 pontos com meta 10 e outro faz 10 com meta 10
- **THEN** os dois contam 100% naquele dia

#### Scenario: Conteúdo protegido
- **WHEN** qualquer membro consulta o ranking
- **THEN** só aparecem posição, apelido, dias na meta e % média

### Requirement: Ranking no WhatsApp e na web
O sistema SHALL enviar o ranking da guilda em texto quando pedido e uma vez por semana, e SHALL oferecer uma página web só de leitura, acessível por um link com token difícil de adivinhar.

#### Scenario: Ranking semanal
- **WHEN** chega o domingo à noite
- **THEN** cada membro recebe o top 5 da guilda e a própria posição

#### Scenario: Link inválido
- **WHEN** alguém abre a página com um token inexistente
- **THEN** a página responde "não encontrado" sem revelar se a guilda existe

### Requirement: Sair da guilda
A pessoa SHALL poder sair de uma guilda a qualquer momento. O comando APAGAR MUST remover a pessoa de todas as guildas e liberar o apelido.

#### Scenario: Saída
- **WHEN** a pessoa pede para sair da guilda
- **THEN** ela deixa de aparecer no ranking imediatamente
