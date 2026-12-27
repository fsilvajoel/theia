# Proposal

## Why

`docs/deploy_homeserver_coolify.md` descreve o desenho antigo: Coolify compilando a cada push, Compose da raiz e Cloudflare Tunnel. O vigente está em `docs/deploy/checklist-coolify.md` (imagem no GHCR, webhook, nginx, base Supabase existente, produção e dev).

## What Changes

- Antes do deploy: aviso no topo do documento antigo apontando para o checklist, e correção das seções 1 a 3.
- Depois do primeiro deploy: documento de operação do deploy com o que foi confirmado (como o `docs/dev/deploy.md` do projeto de referência).

## Out of Scope

- Decisão de landing (`deploy-landing-decisao`) e backup.
- Runbook de incidentes (`deploy-runbook-operacao`).
