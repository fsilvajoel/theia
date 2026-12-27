## ADDED Requirements

### Requirement: Lembretes e fila conferidos
O worker SHALL, a cada minuto, sinalizar falha no check `lembretes-e-fila` quando houver lembrete `todo` vencido há mais de 5 minutos, outro job `todo` vencido há mais de 5 minutos, job `doing` há mais de 10 minutos ou job `failed` na última hora; caso contrário SHALL sinalizar `ok`.

#### Scenario: Lembrete atrasado
- **WHEN** existe um job de lembrete `todo` vencido há 6 minutos
- **THEN** o check recebe o sinal de falha

#### Scenario: Agendamento futuro
- **WHEN** só há jobs agendados para o futuro e jobs concluídos ou cancelados
- **THEN** o check recebe `ok`

#### Scenario: Job com falha
- **WHEN** um job passou para `failed` há menos de 1 hora
- **THEN** o check recebe o sinal de falha

### Requirement: Sessão do WhatsApp conferida
O worker SHALL consultar o estado da instância na Evolution e sinalizar falha no check `whatsapp` quando o estado for diferente de `open` em 2 leituras seguidas; erro na consulta conta como diferente de `open`.

#### Scenario: Oscilação isolada
- **WHEN** uma leitura vem diferente de `open` e a seguinte vem `open`
- **THEN** o check não recebe sinal de falha

#### Scenario: Sessão caída
- **WHEN** duas leituras seguidas vêm diferentes de `open`
- **THEN** o check recebe o sinal de falha

### Requirement: Saldo de IA conferido
O worker SHALL sinalizar falha no check `ia` quando o saldo restante do limite da chave do OpenRouter for menor que 20% ou quando a chave não tiver limite.

#### Scenario: Saldo baixo
- **WHEN** o saldo restante é 10% do limite
- **THEN** o check `ia` recebe o sinal de falha

### Requirement: Conferências isoladas e sem dado pessoal
Cada conferência MUST ser independente e opcional (sem a respectiva URL, não roda), e sinais e logs MUST NOT conter argumentos de job, telefone, texto, nome ou segredo.

#### Scenario: Uma conferência quebra
- **WHEN** a consulta à Evolution levanta um erro
- **THEN** o ping do worker e as demais conferências continuam
