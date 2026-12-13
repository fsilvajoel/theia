# Proposal

## Why

Os fluxos de captura podem receber dados ausentes ou ambíguos, mas os cards existentes definem expiração de perguntas e uma nova tentativa para JSON inválido sem estabelecer um limite para ciclos de esclarecimento com a pessoa. `docs/ia/theia-gap-analysis.md` identifica a ausência de contador por etapa; `docs/ia/theia-evolution-plan.md` P1-02 recomenda uma política finita, e `docs/planejamento/cards-fluxos-conversacao.md` FL-09 a FL-12 define o contexto de captura a complementar.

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

- Complementa `docs/planejamento/cards-motor-conversacao.md` MC-01/MC-04/MC-09/MC-12 e `docs/planejamento/cards-fluxos-conversacao.md` FL-09 a FL-12; não substitui esses cards.
- A configuração administrativa depende de `gerenciamento-configuracoes-operacionais` e de `ConfiguracaoPort` previsto em `docs/planejamento/card-esqueleto-arquitetura.md` (S9).
- A proposta de limite operacional de uma a três tentativas é uma estimativa [I], não uma decisão de produto. O valor permitido e o limite máximo precisam ser confirmados pelo Joel antes da implementação.
