# ciclo-vida-bateria Specification

## Purpose

Define o apagamento do dado de bateria ao fim da fase, complementando o requisito de coleta existente sem duplicar TD-03.

## Requirements

### Requirement: Data final da bateria configurável
A data de fim da fase SHALL ser configurável pelo gerenciamento do sistema. Sem data válida, a flag `bateria_ativa` MUST NOT ser habilitada. A coleta continua subordinada à flag desligada por padrão e ao consentimento de um toque definidos no requisito “Bateria do dia”.

#### Scenario: Data de encerramento ausente
- **WHEN** não há data de encerramento válida configurada
- **THEN** `bateria_ativa` não pode ser habilitada e nenhum valor de bateria é coletado

### Requirement: Apagamento da bateria ao fim da fase
Ao fim da fase, o sistema MUST apagar todos os valores de bateria armazenados e impedir que sejam recuperados de registros derivados ou exports. O apagamento SHALL ser idempotente e limitado ao dado de bateria; não altera a retenção de outros dados.

#### Scenario: Encerramento da fase
- **WHEN** chega a data de encerramento da fase configurada e confirmada pelo responsável
- **THEN** todos os valores de bateria são apagados de armazenamento operacional e de registros derivados, de forma idempotente

#### Scenario: Outros dados retidos
- **WHEN** a pessoa consentiu que outros dados do desafio sejam mantidos após a fase
- **THEN** os valores de bateria ainda são apagados e não são restaurados por export ou recuperação operacional

#### Scenario: Flag inativa ou consentimento ausente
- **WHEN** `bateria_ativa` está desligada, ou a pessoa não consentiu/retirou consentimento para a coleta já especificada
- **THEN** a bateria não é coletada e o procedimento de apagamento não cria novos valores
