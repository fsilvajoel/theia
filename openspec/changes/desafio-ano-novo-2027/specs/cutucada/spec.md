# Spec Delta

## Purpose

Prepara mensagens prontas com link para que o próprio usuário convide ou cutuque amigos pelo WhatsApp dele, criando o ciclo viral sem que o bot escreva para quem não é usuário.

## ADDED Requirements

### Requirement: Mensagem pronta enviada pelo usuário
O sistema SHALL gerar a cutucada como um texto curto com um link de compartilhamento que abre o WhatsApp da pessoa já com o texto preenchido, para ela escolher o contato e enviar.

#### Scenario: Pedido de cutucada
- **WHEN** a pessoa pede "cutucar alguém"
- **THEN** a Tehia devolve o texto pronto e o link de compartilhamento

### Requirement: Bot nunca escreve para não usuários
O sistema MUST NOT enviar mensagens para números que nunca falaram com a Tehia.

#### Scenario: Pedido para a Tehia mandar
- **WHEN** a pessoa pede "manda você para o João"
- **THEN** a Tehia explica que quem envia é a pessoa e entrega a cutucada pronta

### Requirement: Tipos de cutucada
O sistema SHALL oferecer três tipos: convite para o desafio, convite para uma guilda (com código) e incentivo a um amigo que já está no desafio. O texto MUST ter tom leve de corrente, sem pressão nem ameaça.

#### Scenario: Convite de guilda
- **WHEN** a pessoa pede a cutucada da guilda
- **THEN** o link leva o amigo a mandar para a Tehia uma mensagem pré-preenchida com o código da guilda

#### Scenario: Texto sem saúde
- **WHEN** qualquer cutucada é gerada
- **THEN** o texto não menciona TDAH, diagnóstico nem remédio de quem envia

### Requirement: Atribuição do convite
O sistema SHALL registrar qual usuário originou cada entrada por cutucada, para medir o ciclo viral.

#### Scenario: Entrada atribuída
- **WHEN** um novo usuário entra com o código de convite de outro
- **THEN** a entrada fica associada a quem convidou
