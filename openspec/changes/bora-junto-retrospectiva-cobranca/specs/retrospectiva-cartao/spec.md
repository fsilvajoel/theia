# Spec Delta

## Purpose

Deixar a pessoa levar, ao fim do desafio, uma imagem que diz "fizemos isso juntos", sem expor tarefas, pontos de outras pessoas nem quem não apareceu.

## ADDED Requirements

### Requirement: Flag da retrospectiva
O cartão SHALL existir só com `RETROSPECTIVA_ATIVA`, que MUST exigir `DESAFIOS_ATIVOS`.

#### Scenario: Flag desligada
- **WHEN** `RETROSPECTIVA_ATIVA` está desligada
- **THEN** as rotas do cartão respondem 404 e a tela não mostra a função

#### Scenario: Sem desafios
- **WHEN** `RETROSPECTIVA_ATIVA` está ligada sem `DESAFIOS_ATIVOS`
- **THEN** a aplicação não sobe

### Requirement: Disponibilidade
O cartão SHALL ficar disponível a partir de 2 dias depois do último dia do desafio, no calendário do desafio e no de quem lê, valendo o mais tarde. Antes disso, a rota MUST responder 409 `ainda_nao` com a data em `available_from`.

#### Scenario: Antes do prazo
- **WHEN** a pessoa pede o cartão no dia seguinte ao último dia
- **THEN** a resposta é 409 `ainda_nao` e a tela mostra a data a partir da qual fica disponível

#### Scenario: Prazo com fuso diferente
- **WHEN** quem lê está em um fuso em que já é o dia seguinte ao prazo do calendário do desafio
- **THEN** a data de disponibilidade é a mais tarde entre os dois calendários

### Requirement: Quem gera
Só quem participa agora SHALL gerar o cartão. Quem saiu, foi removido ou apagou a conta MUST receber 404, o mesmo de um desafio inexistente.

#### Scenario: Quem saiu
- **WHEN** a pessoa saiu do desafio e pede o cartão
- **THEN** a resposta é 404

#### Scenario: Desafio alheio
- **WHEN** a pessoa não participa do desafio
- **THEN** a resposta é o mesmo 404 de um desafio inexistente

### Requirement: Conteúdo do cartão
O cartão MUST mostrar o assunto, a duração, o período em dia e mês e a frase do total. O total do grupo SHALL aparecer só com 4 ou mais participantes. "Meta batida" SHALL aparecer só se a meta foi batida e o total aparece. O cartão MUST NOT mostrar tarefa, horário ou quantidade; pontos, posição ou dia ativo de outra pessoa; quem não apareceu ou quem saiu; nem link ou id de convite.

#### Scenario: Grupo com menos de 4
- **WHEN** o grupo tem 3 participantes
- **THEN** a frase é "Fizemos 21 dias de Leitura", sem número do grupo

#### Scenario: Meta não batida
- **WHEN** o total não bate a meta
- **THEN** não há fração, nem "faltaram N", nem "Meta batida"

#### Scenario: Tarefa privada
- **WHEN** um participante criou uma tarefa privada com texto, horário e quantidade marcadores
- **THEN** nenhum desses valores aparece no cartão nem no texto equivalente

### Requirement: Título sem o nome de quem criou
O título SHALL usar o assunto e o período de dias, sem o apelido do dono do desafio.

#### Scenario: Título
- **WHEN** o desafio tem o dono "Ana" e assunto "Leitura" com 21 dias
- **THEN** o título é "Leitura · 21 dias" e "Ana" não aparece

### Requirement: Autorização do apelido
A pessoa SHALL poder autorizar ou desfazer que o próprio apelido apareça no cartão, por desafio, em qualquer fase do desafio. A autorização vem desligada, MUST NOT passar para a rodada seguinte e MUST valer só para o cartão dos outros e o da própria pessoa quando ela ligar essa opção.

#### Scenario: Autorizar
- **WHEN** a pessoa liga a autorização
- **THEN** o apelido aparece na lista "Com" dos cartões gerados depois, em ordem alfabética, com os outros que autorizaram

#### Scenario: Desfazer
- **WHEN** a pessoa desfaz a autorização
- **THEN** o apelido deixa de aparecer nos cartões gerados depois

#### Scenario: Apelido de quem não autorizou
- **WHEN** outra pessoa não autorizou
- **THEN** o apelido dela não aparece no cartão, mesmo que tenha marcado o desafio

### Requirement: Pontos próprios
A pessoa SHALL poder incluir os próprios pontos no cartão ("Marquei 14 de 21 dias"). A opção MUST vir desligada e MUST NOT mostrar pontos de outra pessoa.

#### Scenario: Pontos desligados
- **WHEN** a opção de pontos está desligada
- **THEN** a linha de pontos não aparece

### Requirement: Formatos e texto equivalente
O cartão SHALL sair em PNG nos formatos 1080×1920 (`alto`) e 1080×1080 (`quadrado`). A rota de texto MUST devolver a frase equivalente ao cartão, usada como texto alternativo da prévia e no compartilhamento. Imagem e texto MUST sair da mesma função, para não divergirem.

#### Scenario: Formato inválido
- **WHEN** o formato pedido não é `alto` nem `quadrado`
- **THEN** a resposta é 422

#### Scenario: Limite de pedidos
- **WHEN** a conta gera mais de 20 cartões em 15 minutos
- **THEN** a resposta é 429

### Requirement: Nada guardado
O cartão MUST ser gerado em memória e não MUST ser gravado em disco. A resposta MUST ter `Cache-Control: no-store`. O evento de log do cartão MUST conter só a contagem de cartões gerados, sem apelido, id ou opções; o log de acesso registra só o endereço chamado, sem apelido.

#### Scenario: Log
- **WHEN** um cartão é gerado
- **THEN** o evento de log tem a contagem e nenhum apelido, id ou opção

#### Scenario: Falha ao desenhar
- **WHEN** o desenho falha
- **THEN** a resposta é 500 genérico e a tela oferece "Tentar de novo"

### Requirement: Aviso de imagem já baixada
A tela SHALL dizer, ao pedir a autorização do apelido, que a imagem já baixada ou enviada não é recolhida.

#### Scenario: Pedido de autorização
- **WHEN** a pessoa abre a opção de autorizar o apelido
- **THEN** a tela informa que a imagem já baixada não é recolhida
