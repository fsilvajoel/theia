# Proposal

> **SUSPENSO: crise fora do MVP; não despachar.** Vale só para o trabalho de crise desta change (tarefas e requisitos de crise); o restante não é afetado.

## Why

O Joel definiu que as políticas de lembretes, o fim da fase da bateria e os metadados de revisão da crise devem ser configuráveis no projeto, em vez de valores fixos no código. A ADR 0014 (`docs/adrs/0014-criar-modulo-de-painel-de-controle.md`) escolhe um módulo de painel com acesso administrativo, MFA e auditoria; o card S9 prevê `ConfiguracaoPort`, tabela SQL e configuração por ambiente até o painel do pós-MVP.

## What Changes

- Cria uma capability comum de gerenciamento de parâmetros operacionais tipados e auditáveis.
- Cobre os parâmetros de redução de ritmo e espaçamento de recuperação dos lembretes, data de fim de fase da bateria, e metadados de revisor/responsável pelo corpus de crise.
- Mantém os consumidores dependentes de `ConfiguracaoPort`; painel futuro administra os mesmos parâmetros sem deploy.
- Até a interface existir, permite configurar pela base operacional já prevista (tabela SQL/ambiente), com validação e registro de alteração.
- Impede que configuração administrativa seja confundida com consentimento da pessoa, aprovação profissional ou permissão para desligar o protocolo de crise.

## Out of Scope

- Definir valores concretos de produto para redução de ritmo ou espaçamento; o administrador escolhe valores válidos conforme política aprovada.
- Transformar a ativação de `bateria_ativa` em consentimento da pessoa.
- Aprovar automaticamente uma lista de crise quando seus metadados forem preenchidos.
- Gerir ou exibir segredos de provedores nesta change; as chaves continuam sob os controles da ADR 0014 e não são exibidas.
- Implementar código ou alterar a ADR/documentos existentes nesta change.

## Capabilities

### New Capabilities
- `configuracoes-operacionais`: parâmetros administrativos tipados, validados, auditados e consumidos pelas features.

## Impact

- Depende de S4/S6/S9 e da ADR 0014 em `docs/adrs/0014-criar-modulo-de-painel-de-controle.md`.
- Fornece configuração para `lembrete-tres-toques`, `flag-bateria-ativa` e `revisao-lista-crise`; não substitui os requisitos de cada capability.
- No período sem painel, mantém o fluxo operacional S9; a UI do painel é planejada para depois do MVP conforme ADR 0014.
