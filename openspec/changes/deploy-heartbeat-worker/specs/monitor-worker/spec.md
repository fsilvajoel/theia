## ADDED Requirements

### Requirement: Ping periódico do worker
O worker SHALL enviar um ping a `HEARTBEAT_URL` uma vez por minuto, por uma tarefa da própria fila, sem acumular pings pendentes.

#### Scenario: URL configurada
- **WHEN** a tarefa periódica roda com `HEARTBEAT_URL` definida
- **THEN** exatamente um ping é enviado

#### Scenario: URL ausente
- **WHEN** `HEARTBEAT_URL` não está definida ou está vazia
- **THEN** nenhuma chamada HTTP é feita e nenhum erro é registrado

#### Scenario: Falha de rede
- **WHEN** o ping falha por erro de rede, timeout ou resposta de erro
- **THEN** a tarefa termina sem derrubar o worker e registra um aviso só com o tipo do erro

### Requirement: URL do vigia fora dos logs
A URL do vigia e seu token MUST NOT aparecer em nenhum log, inclusive os de bibliotecas.

#### Scenario: Ping com log do worker em INFO
- **WHEN** a saída do processo é capturada durante um ping com sucesso e outro com falha, com o log raiz em INFO
- **THEN** nem a URL nem o token aparecem na saída
