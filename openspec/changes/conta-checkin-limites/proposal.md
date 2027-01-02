## Why

Ligar uma conta só web a um número de WhatsApp sem cadastro deixava a conta sem horário de check-in, e a pessoa nunca recebia o check-in. Além disso, o teto de 200 tarefas pendentes e a limpeza do texto valiam na web e no Muse, mas não na captura pelo WhatsApp.

## What Changes

- Na junção de contas, quem passa a ter telefone ganha horário de check-in: o da própria conta, o da absorvida ou o padrão do onboarding (08:00).
- A captura pelo WhatsApp usa a mesma limpeza de texto e o mesmo teto dos outros canais, com resposta acolhedora quando a lista enche.

## Capabilities

### New Capabilities

- `account-limits`: horário de check-in na ligação de contas e limite de pendentes no WhatsApp.

### Modified Capabilities

## Impact

`adaptadores/banco/account_merge`, `modulos/captura`, `apps/worker/interpreter` e textos novos em `pt_br.toml`. Sem migração: contas já ligadas sem horário não são corrigidas por esta mudança.
