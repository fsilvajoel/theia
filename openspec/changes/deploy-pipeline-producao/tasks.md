# Tasks

Referência: os arquivos `ci.yml`, `deploy.yml`, `actions/setup` e `infra/deploy/` do pilla. Copiar a estrutura; muda só o que é da stack (uv no lugar de pnpm, uma imagem só, sem staging).

> **Desenho diferente em produção.** O deploy no ar usa `verificar.yml` + `deploy.yml` (após o verificar verde), o `Dockerfile` da raiz e o `docker-compose.prod.yml`; `infra/deploy/`, `ci.yml` e `actions/setup` não existem. As tarefas 2.1, 2.3 a 2.6 e 3.x como escritas ficaram para trás. Seguem sem fazer: usuário não root e `uv` fixado na imagem, correção de `opensspec/` no `.dockerignore`, `no-new-privileges`/`cap_drop`, normalização da `DATABASE_URL`, pool configurável e gitleaks/`pip-audit` no CI. Revisar o delta antes de arquivar.

## A. Não depende da API publicada

### 1. Aplicação (teste antes do código)
- [x] 1.1 `env_ignore_empty=True` em `settings.py`; teste: variável booleana e numérica vazias valem o padrão
  - `tests/unit/test_settings_env_vazia.py`.
- [x] 1.2 Normalizar `DATABASE_URL` como em `url_migracao.py`; teste com `postgresql://` e `postgresql+psycopg://`
  - Feito: `src/tehia/adaptadores/banco/url_migracao.py` e `tests/unit/banco/test_url_migracao.py`.
- [x] 1.3 Desligar `/docs`, `/redoc` e `/openapi.json` em produção (variável definida na imagem); teste: 404 em produção, 200 em dev
  - Feito por `DOCS_ATIVOS` (desligado por padrão), não por variável da imagem.
- [x] 1.4 Tornar o tamanho do pool de conexões configurável, com o padrão atual; teste do valor padrão e do definido
  - Feito: `BANCO_POOL_TAMANHO` em `src/tehia/settings.py` (padrão 2); `tests/unit/banco/test_sessao.py` (padrão e valor definido).

### 2. Imagem e Compose
- [ ] 2.1 Mover o Dockerfile para `infra/deploy/Dockerfile`, alvo `api`, `USER` não root, versão do `uv` fixada; conferir com `docker build`
- [ ] 2.2 Corrigir `.dockerignore` (`opensspec/` → `openspec/`)
- [ ] 2.3 Apontar o `docker-compose.yml` da raiz (dev) para o novo Dockerfile; conferir a subida local com o Postgres do `compose.dev.yml`
- [ ] 2.4 Criar `infra/deploy/docker-compose.yml`: imagem `ghcr.io/fsilvajoel/theia-api:${IMAGE_TAG:?}` em `api`, `worker`, `migrar` e `evolution-webhook`, `pull_policy: always`
- [ ] 2.5 No mesmo arquivo: `expose` no lugar de `ports`, `no-new-privileges` e `cap_drop: ALL` na aplicação, mesmas variáveis e volumes, sem Postgres do app; `DATABASE_URL` obrigatória
- [ ] 2.6 Conferir `docker compose -f infra/deploy/docker-compose.yml config -q` com valores fictícios

### 3. CI/CD
- [ ] 3.1 Criar `.github/actions/setup` (uv, Python e `uv sync --locked`)
- [ ] 3.2 Criar `ci.yml`: job `static` (ruff, formatação, mypy, lint-imports, `pip-audit` informativo, gitleaks com checksum, aviso de PR > 400 linhas) e job `test` (unitários, migrações, integração com Postgres) e remover `verificar.yml`
- [ ] 3.3 Criar `deploy.yml`: `static`, `test`, `images` (GHCR, tags `main` e SHA) e `deploy` (environment `production`, `POST` no webhook, `concurrency` sem cancelar)
- [ ] 3.4 Conferir o `ci.yml` verde no próprio PR (`make verificar` local antes)

### 4. Depende de decisão do dono
- [ ] 4.1 Decisão: a limpeza de 30 dias das mensagens da Evolution precisa existir antes dos convidados? Se sim, abrir card próprio
- [ ] 4.2 🧑 Aprovar o PR e o merge; tornar `static` e `test` obrigatórios na proteção da `main`

## B. Depende da API publicada

- [ ] 5.1 Após o primeiro `deploy.yml` com secrets: job `deploy` com HTTP 2xx e Coolify na tag esperada
- [ ] 5.2 Ensaiar a volta de versão por `IMAGE_TAG` a partir do segundo deploy, com ok do dono
