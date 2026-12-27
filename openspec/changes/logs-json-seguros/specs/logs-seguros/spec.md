## ADDED Requirements

### Requirement: Log JSON com campos permitidos
API e worker SHALL emitir uma linha JSON por evento, com horário UTC, nível e serviço, contendo apenas campos permitidos, inclusive para registros de bibliotecas.

#### Scenario: Job processado pelo worker
- **WHEN** o worker iniciado pela CLI processa um job
- **THEN** cada linha é JSON e não contém os argumentos nem o lock do job

### Requirement: Sem dado pessoal nem segredo
Os logs MUST NOT conter texto de mensagem, transcrição, telefone, JID, nome, descrição de tarefa, resposta da bateria, prompt, resposta da IA, chave, token, URL de vigia, `DATABASE_URL`, link de ranking, corpo de requisição ou hash de telefone.

#### Scenario: Erro de banco
- **WHEN** uma consulta com telefone e texto fictícios falha, inclusive por violação de unicidade
- **THEN** o log mostra o tipo do erro e nenhum dos valores

#### Scenario: Chamada HTTP externa
- **WHEN** o app chama um serviço cuja URL contém um token fictício
- **THEN** o token não aparece na saída

#### Scenario: Página de ranking
- **WHEN** `GET /g/{token}` é atendida
- **THEN** o token e o IP do cliente não aparecem na saída

### Requirement: Logs de contêiner limitados
O Compose SHALL limitar o log de cada serviço por rotação (3 arquivos de 10 MB) e a Evolution MUST rodar em nível de log que não registre telefone nem conteúdo.

#### Scenario: Configuração renderizada
- **WHEN** `docker compose config` é executado
- **THEN** todos os serviços mostram o limite de rotação

### Requirement: Eventos de transcrição e de envio
O sistema SHALL registrar em `eventos` cada chamada de transcrição (sucesso ou falha) e cada erro de envio, só com códigos, contagens e identificadores permitidos.

#### Scenario: Transcrição falha
- **WHEN** o provedor de transcrição devolve erro
- **THEN** um evento com o código do erro é gravado, sem áudio nem texto
