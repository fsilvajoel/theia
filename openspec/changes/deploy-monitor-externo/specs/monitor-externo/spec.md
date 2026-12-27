## ADDED Requirements

### Requirement: Vigia fora do servidor
A operação SHALL manter um vigia externo que alerta quando um check de produção recebe sinal de falha ou fica 5 minutos sem ping. O go-live MUST NOT ser aprovado sem um alerta de teste recebido.

#### Scenario: Worker parado
- **WHEN** o worker é parado no ensaio em desenvolvimento, com checks de ensaio
- **THEN** o alerta chega em até 6 minutos

#### Scenario: Sinal de falha
- **WHEN** um check recebe o sinal de falha
- **THEN** o dono é alertado sem esperar o fim da tolerância

### Requirement: Alerta por Telegram sem dado pessoal
Os alertas SHALL chegar pelo Telegram do dono, com e-mail de reserva, contendo só o nome do problema e o horário. MUST NOT usar o WhatsApp da Tehia como canal.

#### Scenario: Conteúdo do alerta
- **WHEN** um alerta de teste é recebido
- **THEN** ele não contém telefone, nome, texto de usuário, URL com token nem segredo

### Requirement: Gasto e deploy vigiados
A chave do OpenRouter usada em produção MUST ter limite de gasto, e falhas de deploy no Coolify e no GitHub Actions SHALL notificar o dono.

#### Scenario: Conferência antes dos convidados
- **WHEN** o checklist de go-live é fechado
- **THEN** o limite aparece no painel da chave e uma notificação de teste de deploy foi recebida
