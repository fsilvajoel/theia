# Proposal

## Why

O Compose só é validado à mão (`docker compose config -q`). Uma variável renomeada pode quebrar o deploy no Coolify sem o CI perceber. Base: `docs/deploy/checklist-coolify.md`, seções 1 e 3.

## What Changes

- Passo no job `static` do `ci.yml` e do `deploy.yml` que roda `docker compose -f infra/deploy/docker-compose.yml config -q`.
- Valores fictícios fixos no passo, marcados como não secretos, para as variáveis obrigatórias (`IMAGE_TAG`, `DATABASE_URL`, `AUTHENTICATION_API_KEY`, `EVOLUTION_DB_PASSWORD`, `WEBHOOK_APIKEY`).
- O mesmo para o Compose de dev (raiz + `compose.dev.yml`).
- Checagens extras no de produção: `ESPACAMENTO_ENVIOS_SEGUNDOS` no `worker` e nenhuma porta no host.

## Out of Scope

- Criar os workflows e o Compose de produção (`deploy-pipeline-producao`, que vem antes).
- Build e publicação da imagem.
