# Proposal

## Why

TD-03 já planeja a bateria opcional do dia na onda P1, com consentimento de um toque e flag, mas o ciclo de desligamento e apagamento precisa ficar verificável. `docs/etapa8_implementacaoMVP.md` §§1 e 5 e `docs/planejamento/cards-desafio-21-dias.md` TD-03 motivam a mudança. Esta change complementa o requisito “Bateria do dia” de `desafio-ano-novo-2027` e não recria o card TD-03.

## What Changes

- Define apagamento dos valores de bateria ao fim da fase e proteção contra reaparecimento em logs, eventos ou exports.
- Registra testes de conformidade com a flag `bateria_ativa` desligada por padrão e o consentimento de um toque já definidos no requisito “Bateria do dia” e no TD-03.
- Torna a data de encerramento da fase configurável no gerenciamento do sistema; sem data válida, a flag não pode ser ativada.
- Mantém a bateria isolada de diagnóstico, recomendação clínica, ranking, cards e protocolo de crise.

## Out of Scope

- Reimplementar TD-03, a meta sugerida de TD-02 ou o check-in geral.
- Alterar a política de retenção dos demais dados do Desafio.
- Usar a bateria para diagnóstico, alegações de tratamento/melhora/redução de medicação, ou decisões de crise.
- Alterar código, migrações ou `docs/` existentes nesta change.

## Capabilities

### New Capabilities
- `ciclo-vida-bateria`: especifica somente o apagamento do dado ao fim da fase; a coleta, flag e consentimento permanecem no requisito existente “Bateria do dia” e no TD-03.
- A change `gerenciamento-configuracoes-operacionais` define como a data de encerramento é mantida e auditada.

## Impact

- Dependência direta: TD-02 e TD-03 em `docs/planejamento/cards-desafio-21-dias.md`; TD-03 continua sendo o card da funcionalidade, sem card duplicado.
- A mudança limita-se ao dado da bateria, mesmo que a política geral de retenção dos demais dados seja distinta.
