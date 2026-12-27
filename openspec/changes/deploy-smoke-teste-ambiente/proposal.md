# Proposal

## Why

O go-live exige um smoke depois do deploy, sem roteiro definido do que conta como passou. Base: `docs/deploy/checklist-coolify.md`, seção 6.

## What Changes

Roteiro com critério de passou e falhou por passo:

- De fora: `/health` pelo domínio responde ok; `/webhook/evolution`, `/docs` e `/openapi.json` dão 404.
- Na `api`: `alembic current` com os dois heads; no `worker`: `procrastinate healthchecks`.
- Evolution em `open`, sem imprimir a chave.
- Mensagem de um telefone de teste: cadastro, anotação, lembrete e "Fiz"; áudio transcrito.
- Redeploy sem pedir QR de novo; logs sem segredo, telefone ou conteúdo.

## Out of Scope

- Envio a número que não seja o de teste.
- Teste de carga.
- Staging.
