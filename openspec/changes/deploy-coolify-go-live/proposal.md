# Proposal

## Why

A base precisa estar em produção para o go-live, passar pelo beta e congelar mudanças do dia 1. O desenho vigente está em `docs/deploy/checklist-coolify.md`: imagem publicada pelo GitHub Actions, Coolify só baixa e sobe, nginx com o domínio do projeto na frente, banco em uma base Supabase já existente (limpa antes) e apenas dois ambientes, produção e dev.

## What Changes

- Registra o checklist verificável de configuração (Supabase, chaves, GitHub, Coolify, nginx, WhatsApp) e os critérios de go-live, beta e congelamento.
- Exige conferência do Compose e do Coolify para `AUTHENTICATION_API_KEY`.
- Proíbe segredos e `.env` em arquivos versionados, logs e evidências.

## Out of Scope

- Ambiente de staging.
- Cloudflare Tunnel (desenho antigo, substituído por nginx).
- Backup e teste de restauração (adiados por decisão do dono).
- Workflows, Dockerfile e Compose (`deploy-pipeline-producao`).
- Executar a limpeza da base (`deploy-migracao-supabase`, só com aceite do dono).
- Publicar Evolution, Redis ou o webhook interno.
- Deploy real sem autorização do dono.

## Capabilities

### New Capabilities
- `deploy-coolify-go-live`: critérios de configuração, verificação, marcos operacionais e segredos do deploy.

## Impact

- Depende de `deploy-pipeline-producao`, `deploy-migracao-supabase`, `deploy-heartbeat-worker` e `deploy-monitor-externo`.
- O calendário vem de `docs/etapa8_implementacaoMVP.md`.
