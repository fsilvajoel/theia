# Proposal

## Why

O Compose só é validado à mão (`docker compose config -q`). Uma variável renomeada pode quebrar o deploy no Coolify sem o CI perceber. Base: `docs/deploy/checklist-coolify.md`, seções 1 e 3.

## What Changes

- Passo no `verificar.yml` que roda `docker compose -f docker-compose.prod.yml config -q`.
- Valores fictícios fixos no passo, marcados como não secretos, para as variáveis obrigatórias (`DATABASE_URL` na produção; `AUTHENTICATION_API_KEY`, `EVOLUTION_DB_PASSWORD` e `WEBHOOK_APIKEY` no dev).
- O mesmo para o Compose de dev (raiz + `compose.dev.yml`).
- Checagens extras no de produção: `ESPACAMENTO_ENVIOS_SEGUNDOS` no `worker` e nenhuma porta no host.

## Out of Scope

- Mudar o fluxo de deploy ou o Compose de produção.
- Build e publicação da imagem.
