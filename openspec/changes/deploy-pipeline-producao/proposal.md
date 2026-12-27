# Proposal

## Why

Faltam no repositório as peças do primeiro deploy: hoje há só `verificar.yml`, um Dockerfile que roda como root e um Compose que serve ao mesmo tempo ao dev e à produção. O dono decidiu usar CI/CD idêntico ao do projeto de referência (pilla). Base: `docs/deploy/checklist-coolify.md`, seção 1.

## What Changes

- `ci.yml` (PR) e `deploy.yml` (push na `main` e manual), com a action composta `.github/actions/setup`; `verificar.yml` sai.
- Imagem `ghcr.io/fsilvajoel/theia-api` publicada pelo GitHub Actions; o Coolify só baixa e sobe, acionado por webhook.
- `infra/deploy/Dockerfile` (usuário não root, `uv` fixado) e `infra/deploy/docker-compose.yml` de produção, sem porta no host.
- O `docker-compose.yml` da raiz e o `compose.dev.yml` ficam para o dev, com Postgres local.
- Ajustes na aplicação que afetam produção: `/docs` desligado, variável vazia, prefixo da `DATABASE_URL` e tamanho do pool.

## Out of Scope

- Ambiente de staging (só produção e dev).
- Configurar Coolify, nginx, DNS, GitHub ou Supabase (tarefas do dono, em `deploy-coolify-go-live`).
- Limpar a base do Supabase (`deploy-migracao-supabase`).
- Heartbeat e monitor (`deploy-heartbeat-worker`, `deploy-monitor-externo`).
- Validação do Compose no CI (`deploy-compose-validacao-ci`).

## Capabilities

### New Capabilities
- `deploy-pipeline-producao`: verificação, publicação de imagem, disparo do deploy e stack de produção.

## Impact

- `.github/`, `infra/deploy/`, `Dockerfile`, `docker-compose.yml`, `.dockerignore`, `Makefile` e configuração da aplicação (`settings.py`, API, sessão do banco).
