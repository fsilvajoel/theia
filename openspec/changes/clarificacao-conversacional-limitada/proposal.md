# Proposal

> **SUSPENSO: crise fora do MVP; não despachar.** Vale só para o trabalho de crise desta change (tarefas e requisitos de crise); o restante não é afetado.

## Why

Os fluxos de captura podem receber dados ausentes ou ambíguos, mas os cards existentes definem expiração de perguntas e uma nova tentativa para JSON inválido sem estabelecer um limite para ciclos de esclarecimento com a pessoa. Falta um contador por etapa e uma política finita; os cards FL-09 a FL-12 definem o contexto de captura a complementar.

## What Changes

- Define clarificações por fluxo e etapa, contando apenas respostas que não resolvem os campos explicitamente necessários.
- Exige que cada fluxo indique o que falta ou está inválido e faça perguntas curtas e específicas, sem presumir valores ausentes.
- Torna o limite de tentativas uma configuração tipada consultada por `ConfiguracaoPort`, sem valor padrão oculto.
- Define uma saída segura para limite atingido ou configuração ausente/inválida: encerrar a tentativa atual sem persistir candidatos, informar a pessoa e registrar somente um evento categorizado.

## Out of Scope

- Alterar o roteador, a precedência de crise, comandos ou respostas de opções descritos nos cards MC.
- Redefinir schema, prompt, provedor de IA, extração, confirmação de captura ou expiração de perguntas já descritos em FL-09 a FL-12.
- Manter histórico bruto, criar resumo conversacional ou encaminhar ambiguidades comuns a atendimento humano.
- Alterar código, migrações, `docs/` existentes ou outras changes OpenSpec nesta change.

## Capabilities

### New Capabilities
- `clarificacao-conversacional`: limita ciclos de esclarecimento por fluxo e etapa e define recuperação segura.

## Impact

- Complementa os cards MC-01/MC-04/MC-09/MC-12 e FL-09 a FL-12; não substitui esses cards.
- A configuração administrativa depende de `gerenciamento-configuracoes-operacionais` e de `ConfiguracaoPort`.
- A proposta de limite operacional de uma a três tentativas é uma estimativa [I], não uma decisão de produto. O valor permitido e o limite máximo precisam ser confirmados pelo Joel antes da implementação.
