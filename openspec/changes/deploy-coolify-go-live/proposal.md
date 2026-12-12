# Proposal

## Why

A base precisa estar disponível no homeserver para o go-live de 17/12, passar pelo beta de 17 a 20/12 e congelar mudanças do dia 1 em 20/12. `docs/deploy_homeserver_coolify.md` define Coolify, Compose, segredos, rede e backup; `docs/etapa8_implementacaoMVP.md` §2 fixa calendário e restauração de backup antes do go-live. Há também uma divergência de nome de variável: o Compose deve usar `AUTHENTICATION_API_KEY`, não o nome antigo `EVOLUTION_API_KEY`.

## What Changes

- Registra checklist verificável de deploy no Coolify e critérios de entrada/saída para go-live, beta e congelamento.
- Exige backup do Postgres a cada 6 h, retenção conforme plano vigente e teste de restauração antes do go-live.
- Exige conferência estática do Compose e da configuração no Coolify para `AUTHENTICATION_API_KEY`.
- Proíbe segredos e arquivos `.env` em arquivos versionados, logs e evidências do card.

## Out of Scope

- Implementar ou alterar Compose, workflow de deploy, serviços, aplicação ou migrações.
- Publicar serviços internos, expor a Evolution/Redis ou introduzir um novo provedor.
- Colocar valores de segredo, dump de banco ou dados pessoais no repositório, issue ou evidência.
- Fazer deploy real sem credenciais, revisão e autorização operacional do Joel.

## Capabilities

### New Capabilities
- `deploy-coolify-go-live`: critérios de configuração, verificação, backup e marcos operacionais do deploy.

## Impact

- Complementa S12–S14 e WAI-03, sem substituir os testes automatizados WAI-01/WAI-02.
- O roteiro de backup e recuperação vem de `docs/deploy_homeserver_coolify.md` §§2 e 4–5; o calendário vem de `docs/etapa8_implementacaoMVP.md` §§1–3.
