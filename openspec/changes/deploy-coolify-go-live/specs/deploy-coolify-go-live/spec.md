# Spec Delta

## Purpose

Define os gates operacionais de deploy, go-live, beta e congelamento da Tehia. Backup do Postgres está fora, por decisão do dono.

## ADDED Requirements

### Requirement: Deploy pelo Coolify com imagem pronta
A produção SHALL ser implantada pelo Coolify a partir de `infra/deploy/docker-compose.yml` da `main`, baixando a imagem publicada pelo GitHub Actions, com *Auto Deploy* desligado. No Coolify a chave da Evolution MUST ser cadastrada como `AUTHENTICATION_API_KEY`. Segredos MUST permanecer fora de arquivos versionados e de evidências.

#### Scenario: Verificação do nome da chave
- **WHEN** o Compose e as variáveis do Coolify são revisados
- **THEN** a chave está como `AUTHENTICATION_API_KEY` e nenhum valor secreto aparece no diff ou na evidência

### Requirement: Exposição pelo nginx
O acesso público SHALL passar pelo nginx no domínio do projeto. O nginx MUST liberar apenas as rotas previstas e responder 404 ao resto, incluindo `/webhook/evolution`, `/docs`, `/redoc` e `/openapi.json`. Evolution, Redis e Postgres da Evolution MUST NOT ser expostos.

#### Scenario: Rota interna pedida de fora
- **WHEN** `/webhook/evolution` é pedido pelo domínio público
- **THEN** a resposta é 404

### Requirement: Banco de produção a partir de base existente limpa
A produção SHALL usar uma base Supabase já existente, limpa antes do primeiro deploy, com a Data API desligada. A limpeza MUST NOT ser executada sem o aceite explícito do dono. O dev SHALL usar Postgres local.

#### Scenario: Limpeza sem aceite
- **WHEN** o aceite do dono não está registrado
- **THEN** nada é apagado e o primeiro deploy fica bloqueado

### Requirement: Go-live da base
A operação MUST concluir o checklist de go-live antes de admitir os dez participantes iniciais. O checklist SHALL comprovar healthchecks, smoke autorizado, heartbeat, monitor e contingência manual. MUST NOT considerar deploy verde sozinho como go-live.

#### Scenario: Gate incompleto
- **WHEN** falta evidência obrigatória de prontidão
- **THEN** o go-live fica bloqueado e o item pendente é comunicado ao responsável

#### Scenario: Go-live aprovado
- **WHEN** todos os gates estão verdes e o dono autoriza
- **THEN** o piloto controlado pode começar, com evidência sem dados pessoais ou segredos

### Requirement: Beta e congelamento
O sistema SHALL operar em beta com registro de incidentes. No congelamento, MUST congelar as mudanças destinadas ao dia 1 do Desafio; trabalho posterior só entra atrás de flag aprovada.

#### Scenario: Alteração após congelamento
- **WHEN** uma mudança não prevista para o dia 1 é proposta após o congelamento
- **THEN** ela exige flag desligada por padrão e aceite do dono

### Requirement: Credenciais não versionadas
O fluxo de deploy MUST guardar segredos só no Coolify, nos secrets do GitHub ou em cofre. MUST NOT versionar `.env`, chaves, exports de configuração ou credenciais em logs, PRs e evidências.

#### Scenario: Revisão de arquivos e evidências
- **WHEN** o checklist é fechado
- **THEN** diff, artefatos e registros não contêm segredo nem `.env`
