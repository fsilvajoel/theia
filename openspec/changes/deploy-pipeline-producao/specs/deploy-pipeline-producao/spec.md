# Spec Delta

## Purpose

Define como o código da Tehia é verificado, vira imagem e sobe em produção, no mesmo arranjo do projeto de referência.

## ADDED Requirements

### Requirement: Verificação em cada PR
O repositório SHALL ter um workflow `ci.yml` disparado por pull request, com os jobs `static` e `test` em paralelo. O job `static` MUST incluir lint, formatação, tipos, fronteiras, gitleaks, audit informativo e aviso de PR acima de 400 linhas. O job `test` MUST rodar os testes unitários, as migrações e os testes de integração contra um Postgres do próprio CI.

#### Scenario: PR com teste quebrado
- **WHEN** um PR tem um teste que falha
- **THEN** o job `test` falha e o PR aparece como não verde

#### Scenario: Audit com aviso
- **WHEN** o audit de dependências aponta uma vulnerabilidade
- **THEN** o aviso aparece no log e o job não é bloqueado por ele

### Requirement: Deploy só depois de verificação e imagem
Cada push na `main`, ou execução manual nela, SHALL rodar `deploy.yml` com `static`, `test` e `images` em paralelo. O job `deploy` MUST esperar os três verdes, usar o environment `production` e chamar o Coolify por `POST` com os secrets `COOLIFY_WEBHOOK` e `COOLIFY_TOKEN`. A imagem MUST ser publicada no GHCR com as tags `main` e o SHA do commit. MUST NOT existir ambiente de staging.

#### Scenario: Verificação vermelha
- **WHEN** `static`, `test` ou `images` falha
- **THEN** o job `deploy` não roda

#### Scenario: Secrets ausentes
- **WHEN** `COOLIFY_WEBHOOK` ou `COOLIFY_TOKEN` não está definido
- **THEN** o job publica um aviso e termina sem erro, sem acionar o Coolify

#### Scenario: Coolify recusa a chamada
- **WHEN** a resposta do webhook não é 2xx
- **THEN** o job falha e mostra o código HTTP sem expor o token

### Requirement: Stack de produção sem porta no host
O Compose de produção SHALL usar a imagem do GHCR identificada por `IMAGE_TAG` (obrigatória), sem compilar no servidor e sem serviço de Postgres do app. MUST NOT publicar portas no host. Os serviços da aplicação MUST rodar como usuário não root, com `no-new-privileges` e sem capacidades Linux. A API e o worker MUST subir só depois da migração concluída.

#### Scenario: Tag ausente
- **WHEN** o Compose de produção é renderizado sem `IMAGE_TAG`
- **THEN** a renderização falha

#### Scenario: Voltar versão
- **WHEN** `IMAGE_TAG` recebe o SHA de um commit anterior verde e há redeploy
- **THEN** a stack sobe a imagem daquele commit, sem desfazer migrações

### Requirement: Aplicação pronta para produção
Em produção, a API MUST NOT servir `/docs`, `/redoc` nem `/openapi.json`. Variável de ambiente vazia SHALL valer como não definida. Uma `DATABASE_URL` iniciada por `postgresql://` SHALL funcionar na aplicação como funciona na migração.

#### Scenario: Documentação da API em produção
- **WHEN** `/openapi.json` é pedido à API em produção
- **THEN** a resposta é 404

#### Scenario: Variável booleana vazia
- **WHEN** uma variável booleana é definida como texto vazio
- **THEN** a aplicação sobe com o valor padrão
