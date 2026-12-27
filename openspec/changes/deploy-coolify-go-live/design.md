# Design

## Context

Produção é uma stack Docker Compose no Coolify, com imagem do GHCR, banco no Supabase e nginx na frente. Dev é a máquina local com Postgres no `compose.dev.yml`. Não há staging. O checklist verifica configuração e evidência operacional sem guardar valores secretos.

## Goals / Non-Goals

**Goals:**
- Tornar os marcos go-live, beta e congelamento verificáveis.
- Confirmar o deploy sem expor Evolution, Redis ou o webhook, e com a chave pelo nome vigente.

**Non-Goals:**
- Escrever workflows, Dockerfile ou Compose (`deploy-pipeline-producao`).
- Backup e restauração do Postgres.
- Especificar funcionalidades de produto.

## Decisions

### 1. CI/CD igual ao projeto de referência

O GitHub Actions verifica, publica a imagem e chama o webhook do Coolify; *Auto Deploy* desligado. Alternativa descartada: o Coolify compilar a cada push, que sobe código não verificado.

### 2. nginx no lugar do Cloudflare Tunnel

O nginx atende o domínio do projeto e libera só `/health` e, com guildas, `/g/`. O proxy do Coolify não pode ser alcançável direto pela internet.

### 3. Nome da chave

No Coolify a variável é `AUTHENTICATION_API_KEY`. O Compose a repassa aos contêineres da aplicação como `EVOLUTION_API_KEY`, nome que o código lê; não se cadastra `EVOLUTION_API_KEY` no Coolify.

### 4. Marcos com evidência segura

Deploy verde não basta: go-live exige healthchecks, smoke autorizado, heartbeat, monitor e contingência manual. Evidências registram status e horários, nunca segredos, telefone ou conversa.

## Risks / Trade-offs

- A base do Supabase já existe: a limpeza apaga tudo e não tem volta. Só com aceite do dono.
- Sem staging, todo merge na `main` vai para produção; a proteção é o CI e a volta por `IMAGE_TAG`.
- Sem backup, uma falha do banco perde os dados do piloto. Risco aceito pelo dono.

## Open Questions

- Confirmar no dev que a versão da Evolution em uso aceita `AUTHENTICATION_API_KEY`.
