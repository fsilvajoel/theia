## ADDED Requirements

### Requirement: Cadeia ordenada com fallback
O adaptador da OpenRouter SHALL tentar os modelos da cadeia na ordem, passando ao próximo quando o passo atual falhar por 402, 404, 429, 5xx, timeout ou erro de transporte. A cadeia padrão do código SHALL ser `deepseek/deepseek-v4.1-flash`, `openai/gpt-6-luna`, `z-ai/glm-5.3:free`. Resposta inválida (JSON quebrado ou formato inesperado), 401 e 403 MUST NOT acionar o próximo modelo.

#### Scenario: Fallback por 402
- **GIVEN** a cadeia `[A, B, C]` e o modelo A respondendo 402
- **WHEN** o app pede uma completude de IA
- **THEN** B é chamado e sua resposta é devolvida, e o log registra `codigo=http_402` para A

#### Scenario: Fallback por 404
- **GIVEN** o modelo A sem endpoint ZDR (404) com ZDR forçado
- **WHEN** o app pede uma completude de IA
- **THEN** B é chamado e o log registra `codigo=http_404` para A

#### Scenario: Fallback por 429, 5xx, timeout e transporte
- **WHEN** A falha com 429, 503, timeout ou erro de transporte
- **THEN** B é chamado em cada caso

#### Scenario: Cadeia esgotada
- **GIVEN** todos os modelos da cadeia falhando com erros elegíveis
- **WHEN** o app pede uma completude de IA
- **THEN** o usuário recebe a mesma resposta amigável de hoje e o log registra o código do último erro, sem texto do usuário

#### Scenario: Resposta inválida não avança
- **GIVEN** o modelo A respondendo 200 com JSON quebrado
- **WHEN** o app pede uma completude de IA
- **THEN** B não é chamado, o erro `resposta_invalida` é registrado e o usuário recebe a resposta amigável

#### Scenario: Chave inválida não avança
- **WHEN** A responde 401
- **THEN** B não é chamado e o erro é registrado

### Requirement: Privacidade preservada em todos os passos
Toda chamada, em qualquer passo, SHALL enviar `provider = {zdr: true, data_collection: "deny", require_parameters: true}`. Modelo sem endpoint ZDR devolve 404 e por isso é pulado. O sistema MUST NOT logar a chave, o token de administrador nem texto de usuário, prompt ou resposta da IA.

#### Scenario: Provider em todos os passos
- **WHEN** a cadeia percorre três modelos
- **THEN** as três requisições levam o mesmo `provider` com ZDR

#### Scenario: Log sem segredo
- **WHEN** qualquer passo falha
- **THEN** a saída de log não contém a chave, o token admin nem o texto do usuário

### Requirement: Cadeia editável em banco, sem redeploy
A cadeia SHALL ser lida da chave `ia.cadeia_modelos` em Postgres (tabela `configuracao_operacional`), com cache por processo de 30 a 60 s. A mudança MUST valer no worker e na API sem reinício, em até o TTL. O banco SHALL guardar apenas IDs de modelo; `OPENROUTER_API_KEY` MUST permanecer só em variável de ambiente.

#### Scenario: Edição refletida sem reiniciar
- **GIVEN** o worker rodando com a cadeia `[A, B]` em cache
- **WHEN** o administrador grava `[C, A]` e passa o TTL
- **THEN** a chamada seguinte tenta C primeiro, sem reinício

#### Scenario: Valor inválido volta ao padrão
- **GIVEN** o banco com valor vazio, JSON quebrado, ID mal formado ou lista acima do limite
- **WHEN** a cadeia é lida
- **THEN** vale a cadeia padrão do código e um log de aviso `cadeia_invalida` é emitido, sem o valor

#### Scenario: Banco indisponível
- **WHEN** a leitura da cadeia falha
- **THEN** vale o último valor em cache; sem cache, a cadeia padrão

### Requirement: API administrativa protegida
O FastAPI SHALL expor `GET /admin/ia/cadeia`, `PUT /admin/ia/cadeia` e `GET /admin/ia/estado`, autenticadas por `Authorization: Bearer` com o valor de `ADMIN_API_TOKEN`, comparado em tempo constante. Sem `ADMIN_API_TOKEN` definido, as rotas MUST NOT existir (404). O token MUST NOT aparecer em log nem em resposta.

#### Scenario: Token ausente
- **WHEN** uma requisição chega sem cabeçalho de autorização
- **THEN** a resposta é 401 e nada é lido nem gravado

#### Scenario: Token errado
- **WHEN** o token enviado não confere
- **THEN** a resposta é 403 e nada é gravado

#### Scenario: API desligada
- **GIVEN** `ADMIN_API_TOKEN` não definido
- **WHEN** qualquer rota `/admin/ia/*` é chamada
- **THEN** a resposta é 404

#### Scenario: Consulta do estado
- **GIVEN** o modelo B respondeu por último e A falhou com 402
- **WHEN** o administrador consulta `GET /admin/ia/estado`
- **THEN** a resposta traz, por modelo, o último sucesso e o último código de erro com horário, sem texto de usuário

### Requirement: Validação ao salvar a cadeia
O `PUT /admin/ia/cadeia` SHALL aceitar apenas de 1 a 5 IDs no formato `provedor/modelo` (aceita sufixo como `:free`), sem duplicata. A verificação opcional contra a lista pública da OpenRouter MUST ser apenas aviso e não bloquear a gravação.

#### Scenario: Cadeia válida
- **WHEN** o administrador envia 3 IDs válidos
- **THEN** a cadeia é gravada e a resposta traz a cadeia efetiva

#### Scenario: ID inválido, duplicado ou excesso
- **WHEN** o corpo tem ID sem `/`, ID repetido ou mais de 5 itens
- **THEN** a resposta é 422 e a cadeia anterior permanece

#### Scenario: ID fora da lista pública
- **WHEN** um ID bem formado não existe na lista da OpenRouter, ou a lista não pôde ser consultada
- **THEN** a cadeia é gravada e a resposta inclui um aviso
