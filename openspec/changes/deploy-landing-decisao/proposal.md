# Proposal

## Why

O desenho antigo previa landing e formulário de inscrição expostos por túnel (`docs/deploy_homeserver_coolify.md`, seção 3). Agora a frente pública é o nginx com o domínio do projeto, e não há landing no código: `portal/` é o painel (ADR 0028, pós-MVP). O checklist (`docs/deploy/checklist-coolify.md`, seção 5) expõe só `/health` e, com guildas, `/g/`.

## What Changes

- Decisão do dono: o go-live tem landing? Qual?
- Se tiver, abrir card de implementação e ajustar a rota no nginx. Se não, o `/` segue respondendo 404.

## Out of Scope

- Implementar a landing ou publicar o portal.
- Expor o webhook interno (não será exposto).
