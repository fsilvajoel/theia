# Spec Delta

## Purpose

Define um contrato único para perguntas com opções fechadas, independente do canal, garantindo resposta clicável quando possível e interpretação por código, sem IA.

## ADDED Requirements

### Requirement: Contrato agnóstico ao canal
Toda pergunta com opções fechadas SHALL ser emitida pelo domínio como uma pergunta com 2 a 4 opções, e o adaptador do canal MUST decidir o formato de exibição.

#### Scenario: Canal não oficial
- **WHEN** a pergunta "Fiz / Adiar 15 min / Hoje não" sai pelo canal não oficial
- **THEN** ela é enviada como enquete do WhatsApp de escolha única, com os números 1/2/3 no texto

#### Scenario: Canal oficial
- **WHEN** a mesma pergunta sai pelo canal oficial
- **THEN** ela é enviada como botões de resposta rápida

### Requirement: Resposta por voto ou número
O sistema SHALL aceitar como resposta válida tanto o voto na enquete quanto o número ou o texto exato da opção digitados, e MUST interpretar a resposta por código, sem chamar a IA.

#### Scenario: Voto na enquete
- **WHEN** a pessoa toca em "Fiz" na enquete
- **THEN** o sistema registra "Fiz" para a pergunta correspondente

#### Scenario: Número digitado
- **WHEN** a pessoa responde "1"
- **THEN** o sistema registra a primeira opção da pergunta aberta mais recente

### Requirement: Primeira resposta vale
Para cada pergunta, o sistema SHALL considerar apenas a primeira resposta válida e MUST ignorar votos alterados ou repetidos depois disso.

#### Scenario: Voto trocado
- **WHEN** a pessoa vota "Fiz" e depois troca para "Hoje não"
- **THEN** vale "Fiz", e a troca é ignorada

### Requirement: Resposta fora das opções
Uma resposta livre que não corresponde a nenhuma opção SHALL ser tratada como mensagem nova (captura ou conversa), e a pergunta MUST continuar aberta até expirar.

#### Scenario: Texto livre
- **WHEN** a pessoa responde "depois vejo isso" a uma pergunta com opções
- **THEN** a mensagem segue o fluxo normal e a pergunta continua aberta

### Requirement: Reserva quando a enquete falha
Se o canal não oficial não conseguir enviar a enquete, o sistema SHALL reenviar a pergunta em texto com respostas numeradas.

#### Scenario: Falha no envio da enquete
- **WHEN** o envio da enquete retorna erro
- **THEN** a mesma pergunta é enviada em texto com "1 Fiz · 2 Adiar 15 min · 3 Hoje não"
