# canal-whatsapp-mensagens Specification

## Purpose

Entrada, ordenação, processamento e resposta de mensagens no canal WhatsApp: webhook, fila, worker e envio pela Evolution.

## Requirements

### Requirement: Entrada autenticada e suportada
O webhook SHALL autenticar os eventos recebidos da Evolution e MUST aceitar apenas texto, áudio ou voto de enquete que o normalizador reconheça.

#### Scenario: Mensagem de texto
- **WHEN** um evento autenticado contém uma mensagem direta de texto válida
- **THEN** o sistema persiste a mensagem recebida e a enfileira para o worker

#### Scenario: Mensagem de áudio
- **WHEN** um evento autenticado contém uma mensagem direta de áudio válida
- **THEN** o sistema persiste os metadados da mensagem e a enfileira para processamento de áudio

#### Scenario: Voto de enquete
- **WHEN** um evento autenticado contém um voto de enquete reconhecido
- **THEN** o sistema o persiste e o enfileira como resposta à pergunta

#### Scenario: Evento não suportado
- **WHEN** o evento não é texto, áudio nem voto de enquete reconhecido
- **THEN** o webhook o ignora sem persistir conteúdo nem enfileirar trabalho

### Requirement: Deduplicação e serialização por conversa
O sistema SHALL deduplicar cada mensagem pelo seu identificador externo e MUST processar mensagens de uma mesma conversa em série, sem bloquear conversas diferentes entre si. A chave de lock SHALL ser pseudonimizada e MUST NOT expor o número do remetente em claro nos metadados da fila ou nos logs.

#### Scenario: Mensagem duplicada
- **WHEN** o mesmo identificador externo é recebido mais de uma vez
- **THEN** apenas um trabalho é enfileirado

#### Scenario: Mensagens simultâneas da mesma pessoa
- **WHEN** mensagens distintas da mesma pessoa são enfileiradas
- **THEN** o worker não processa essas mensagens em paralelo

#### Scenario: Conversas independentes
- **WHEN** há mensagens pendentes de remetentes diferentes
- **THEN** uma conversa não bloqueia a outra

#### Scenario: Privacidade da chave de lock
- **WHEN** um trabalho de mensagem é enfileirado
- **THEN** a chave de lock não contém o número do remetente em claro e os metadados/logs não incluem seu telefone

### Requirement: Processamento e resposta pelo canal
O worker SHALL entregar a mensagem ao motor de conversa e enviar pelo canal a resposta produzida, mantendo falhas visíveis à fila para retry.

#### Scenario: Texto processado
- **WHEN** uma mensagem de texto é processada com sucesso
- **THEN** as ações do motor são executadas e a resposta sai pela Evolution

#### Scenario: Áudio processado
- **WHEN** uma mensagem de áudio é processada com sucesso
- **THEN** a mídia é baixada apenas em memória, transcrita e encaminhada ao motor, sem persistir bytes em disco

#### Scenario: Áudio acima do limite configurado
- **WHEN** a mídia excede `EVOLUTION_AUDIO_MAX_BYTES`
- **THEN** o baixador a rejeita antes de repassar os bytes ao motor e o fluxo usa a resposta fixa de falha de áudio

#### Scenario: Falha do canal ou do motor
- **WHEN** o envio ou o processamento falha
- **THEN** a tarefa falha explicitamente para que a fila aplique sua política de retry

### Requirement: Fila de entrega confiável
A fila SHALL aceitar tarefas de entrega com lock opcional, agendar eventos proativos e cancelar por chave de forma idempotente.

#### Scenario: Cancelar tarefa existente
- **WHEN** uma tarefa agendada é cancelada pela chave
- **THEN** ela não é executada e a operação retorna sucesso

#### Scenario: Cancelar chave inexistente ou já cancelada
- **WHEN** a chave não existe ou a tarefa já foi cancelada
- **THEN** a operação permanece idempotente e retorna sucesso

#### Scenario: Chave de agendamento duplicada
- **WHEN** uma tarefa é agendada novamente com uma chave ainda ativa
- **THEN** a fila retorna o erro de duplicidade definido pelo contrato
