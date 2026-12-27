## ADDED Requirements

### Requirement: Prazo para a cópia de mensagens do canal
O sistema SHALL apagar periodicamente, da base da ferramenta do canal, as mensagens mais antigas que o prazo de retenção configurado, e MUST NOT apagar antes de a mensagem poder ser processada.

#### Scenario: Mensagem vencida
- **WHEN** a limpeza roda e há mensagem mais antiga que o prazo
- **THEN** a cópia é removida

#### Scenario: Mensagem dentro do prazo
- **WHEN** a mensagem é mais nova que o prazo
- **THEN** ela permanece e o áudio dela ainda pode ser baixado

#### Scenario: Prazo ausente ou inválido
- **WHEN** não há prazo válido configurado
- **THEN** a limpeza não apaga nada e registra o problema sem conteúdo nem telefone

### Requirement: APAGAR alcança a cópia do canal
O APAGAR confirmado SHALL remover as mensagens daquele titular da base da ferramenta do canal, sem afetar outras pessoas.

#### Scenario: APAGAR com a base disponível
- **WHEN** a pessoa confirma APAGAR
- **THEN** as cópias das mensagens dela são removidas e as de outros titulares permanecem

#### Scenario: Base indisponível
- **WHEN** a remoção da cópia falha
- **THEN** os dados da aplicação são apagados mesmo assim e a remoção é tentada de novo até concluir

#### Scenario: Registros sem dado pessoal
- **WHEN** a limpeza ou o apagamento registra resultado ou erro
- **THEN** o registro não contém telefone nem conteúdo de mensagem
