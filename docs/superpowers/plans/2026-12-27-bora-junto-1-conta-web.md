# Bora junto 1: base e conta na web — Implementation Plan

> **For agentic workers:** REQUIRED SUB-SKILL: Use superpowers:subagent-driven-development or superpowers:executing-plans to implement this plan task-by-task. Steps use checkbox (`- [ ]`) syntax for tracking.

**Goal:** A pessoa entra na Tehia pela web só com e-mail, escolhe apelido, cuida das tarefas privadas, vê seus dias ativos e pode apagar tudo.

**Architecture:** Módulo novo `modulos/contas` (e-mail, link de entrada, sessão) e API JSON em `apps/api/web`, montada só com `WEB_ATIVA=true`. O portal Next.js chama `/api/*` na mesma origem, repassado ao FastAPI. Conta da web é uma linha de `usuarios` com `canal='web'` e `telefone` nulo.

**Tech Stack:** Python 3.13, FastAPI, SQLAlchemy 2 assíncrono, Alembic, Postgres 16, SMTP pela biblioteca padrão; Next.js 16.5.1, React 19, Tailwind 4, Vitest 5, pnpm 12.

**Spec:** `docs/superpowers/specs/2026-12-27-bora-junto-design.md` (entregas 0 e 1). Continua em `2026-12-27-bora-junto-2-desafio.md`.

## O que mudou na execução

O texto abaixo é o plano original. Onde divergir, vale isto:

- **Limites:** o teto de 10 por IP só vale com `WEB_CABECALHO_IP` definido. `entrar` também limita 5 envios por hora por e-mail (202 neutro) e 200 envios a cada 15 minutos no total (429). `confirmar` não tem teto global.
- **Reenvio:** antes de 60 segundos a API responde 202 neutro e não envia.

## Global Constraints

- Só Claude escreve código; nenhum modelo externo. Subagente: `model` explícito (sonnet é o padrão) e linha `Router: claude-only`.
- Trabalhar em worktree próprio, nunca no checkout principal (`$REPO`, a raiz do repositório).
- Nunca `--no-verify` nem desligar hooks. Push, PR e merge só com ok do Joel: merge na `main` dispara o workflow de deploy.
- Identificadores em inglês; comentários e docstrings em pt-BR; tabelas e colunas seguem o português já usado. `mypy` estrito, sem `Any`; TypeScript sem `any`.
- Textos em pt-BR, curtos, sem culpa. Proibidos: falhou, atrasad, esqueceu, deveria, preguiça, humor, saúde, TDAH.
- Nenhum dado de saúde. Nada de crise; a guarda existente fica como está.
- Tarefa é sempre privada: texto, assunto, horário e quantidade nunca saem para outra pessoa.
- E-mail, telefone, token e texto de tarefa nunca vão para logs.
- Link de entrada: 15 minutos, uso único. Reenvio: 60 segundos, e o anterior deixa de valer. Sessão web: 30 dias, revogável.
- Tudo atrás de `WEB_ATIVA`, padrão `false`.
- Sem teste de componente nesta fase; a lógica do portal tem teste.
- Antes de usar biblioteca, consultar o Context7 (`ctx7`); no portal, também `node_modules/next/dist/docs/`, como manda `portal/AGENTS.md`.
- Banco de teste próprio na porta 5460. A 5433 é compartilhada com outras sessões: não migrar nem limpar.

## Review Focus

1. Leitor automático de e-mail abre o link antes da pessoa: abrir não gasta o link; só o botão gasta. (Task 4)
2. A pessoa digita `Ana@Exemplo.com ` hoje e `ana@exemplo.com` amanhã: é a mesma conta. (Task 3)
3. O worker encontra uma conta sem telefone: nenhuma tentativa de envio, e os demais recebem normalmente. (Task 2)
4. Toque duplo em "Fiz": conclui e pontua uma vez só. (Task 5)
5. A sessão vence com o app aberto: a pessoa vai para Entrar e volta à tela onde estava. (Task 7)

## Estrutura de arquivos

| Arquivo | Responsabilidade |
|---|---|
| `src/tehia/modulos/contas/dominio/access.py` | Normalizar e-mail, prazos e destino após entrar. Sem I/O |
| `src/tehia/modulos/contas/casos_de_uso/access.py` | `AccessService`: pedir link, confirmar, ler e revogar sessão |
| `src/tehia/modulos/contas/providers/repository.py` | `AccessRepository` (Protocol) |
| `src/tehia/modulos/contas/infra/{repository,exclusao}.py` | SQL e exclusão |
| `src/tehia/shared/portas/{email,dias_ativos}.py` | `EmailPort` e `ActiveDaysPort` |
| `src/tehia/shared/dias_ativos.py` | Sequência e marcos, puros |
| `src/tehia/adaptadores/email/smtp.py` | Envio por SMTP |
| `src/tehia/adaptadores/banco/dias_ativos.py` | Une as fontes de dia ativo |
| `src/tehia/adaptadores/configuracao/web.py` | `WebConfig` validada |
| `src/tehia/apps/api/conclusao.py` | Conclusão comum a Muse e web |
| `src/tehia/apps/api/web/{composicao,seguranca,contratos}.py` | Montagem, cookie e origem, JSON |
| `src/tehia/apps/api/web/{rotas_acesso,rotas_conta,rotas_tarefas}.py` | Rotas |
| `portal/src/lib/api/*`, `portal/src/app/*` | Cliente tipado e telas |

---

### Task 1: Base única e especificação

**Files:**
- Modify: `tests/unit/worker/test_registro_fluxos.py` (conflito conhecido), `CLAUDE.md`, `openspec/config.yaml`
- Create: `openspec/changes/bora-junto-mvp/{proposal,design,tasks}.md`, `openspec/changes/bora-junto-mvp/specs/{conta-web,desafios}/spec.md`, `docs/adrs/0029-entrar-na-web-por-link-de-email.md`

**Interfaces:**
- Produces: branch `feat/bora-junto-conta-web` com as duas correções, `DoneFlow` e `reminder_question_id(tarefa_id: UUID, toque: int) -> PerguntaId`.

- [ ] **Step 1:** Criar o worktree a partir de `docs/desenho-bora-junto`, já atualizado com `origin/main`:

```bash
git -C "$REPO" worktree add -b feat/bora-junto-conta-web "$REPO-wt-conta-web" docs/desenho-bora-junto
cd "$REPO-wt-conta-web" && git merge --no-edit origin/main
```

- [ ] **Step 2:** `git merge --no-edit fix/meta-sim-e-digitos` e depois `git merge --no-edit fix/concluir-sem-horario`. No conflito de `test_registro_fluxos.py`, manter os imports e fluxos dos dois lados (Muse e `concluir`).
- [ ] **Step 3:** Subir o banco isolado, migrar e verificar:

```bash
docker run -d --name tehia-bora-junto-db -e POSTGRES_USER=tehia -e POSTGRES_PASSWORD=tehia -e POSTGRES_DB=tehia -p 127.0.0.1:5460:5432 postgres:16
export TEHIA_TEST_DATABASE_URL=postgresql+psycopg://tehia:tehia@localhost:5460/tehia
DATABASE_URL=$TEHIA_TEST_DATABASE_URL uv run alembic upgrade heads
make verificar
uv run pytest -m integracao tests/integracao/guildas tests/integracao/muse
```

Expected: tudo verde. Os testes de integração mais antigos têm a porta 5433 fixa; a suíte inteira de integração roda no CI, com banco limpo.
- [ ] **Step 4:** Escrever a mudança OpenSpec `bora-junto-mvp`, com um cenário para cada linha das tabelas "Ponto e dia ativo" e "O que o grupo vê" do desenho. Run: `openspec validate bora-junto-mvp --strict`. Expected: válido.
- [ ] **Step 5:** Escrever a ADR 0029: link por e-mail em vez de senha ou provedor externo; mesma origem com repasse de `/api`; complementa a 0028. Em `CLAUDE.md` e no contexto de `openspec/config.yaml`, trocar o produto para "companhia para fazer as coisas, para o público geral; a web é o centro; WhatsApp e Muse são canais". Manter intactas as regras de crise, saúde e tom.
- [ ] **Step 6:** Commit: `docs: especifica o Bora junto e atualiza o posicionamento`.

### Task 2: Conta sem telefone

**Files:**
- Create: `migrations/versions/0025_contas_web.py`
- Modify: `src/tehia/modulos/usuarios/usuario/{dominio/__init__,infra/modelo,infra/identidade}.py`, `src/tehia/apps/worker/{fechamento_sql,guilds_sql,cards_sql,checkin,demo_sql}.py`
- Test: `tests/integracao/usuarios/test_conta_sem_telefone.py`

**Interfaces:**
- Produces: `Usuario.telefone: str | None`; tabelas `acessos`, `links_entrada`, `sessoes_web`; `tarefas.origem` aceita `'web'`; `Origem.WEB = "web"`.

- [ ] **Step 1: Teste que falha**

```python
async def test_worker_listings_skip_accounts_without_phone(engine: AsyncEngine) -> None:
    web_id, phone_id = await insert_active_users(engine)  # canal web/telefone nulo; whatsapp/com telefone
    listed = {p.id for p in await ParticipantesSQL(engine).listar_ativos()}
    assert phone_id in listed
    assert web_id not in listed

async def test_identity_by_id_ignores_account_without_phone(session: AsyncSession) -> None:
    assert await IdentidadeSQL(session).por_id(web_id) is None
```

Repetir a primeira asserção para `ConvidadosSQL`, para a listagem de guildas (web com linha em `membros`) e para a de cards (web inscrita na turma).
- [ ] **Step 2:** Rodar `uv run pytest -m integracao tests/integracao/usuarios/test_conta_sem_telefone.py -v`. Expected: FAIL, `telefone` não aceita nulo.
- [ ] **Step 3:** Migração `0025_contas_web` (`down_revision = "0024_muse"`):

```sql
ALTER TABLE usuarios ALTER COLUMN telefone DROP NOT NULL;
ALTER TABLE usuarios ADD CONSTRAINT ck_usuarios_telefone CHECK (canal = 'web' OR telefone IS NOT NULL);
ALTER TABLE tarefas DROP CONSTRAINT ck_tarefas_origem;
ALTER TABLE tarefas ADD CONSTRAINT ck_tarefas_origem
  CHECK (origem IN ('texto', 'audio', 'encaminhada', 'web'));
CREATE TABLE acessos (
  tipo TEXT NOT NULL CHECK (tipo IN ('email')),
  identificador TEXT NOT NULL,
  usuario_id UUID NOT NULL,
  criado_em TIMESTAMPTZ NOT NULL,
  PRIMARY KEY (tipo, identificador)
);
CREATE INDEX acessos_usuario_idx ON acessos (usuario_id);
CREATE TABLE links_entrada (
  email TEXT PRIMARY KEY,
  resumo TEXT NOT NULL UNIQUE,
  enviado_em TIMESTAMPTZ NOT NULL,
  expira_em TIMESTAMPTZ NOT NULL
);
CREATE TABLE sessoes_web (
  resumo TEXT PRIMARY KEY,
  usuario_id UUID NOT NULL,
  criada_em TIMESTAMPTZ NOT NULL,
  expira_em TIMESTAMPTZ NOT NULL
);
CREATE INDEX sessoes_web_usuario_idx ON sessoes_web (usuario_id);
```

Uma linha por e-mail em `links_entrada` faz o novo link substituir o anterior. O `downgrade` recusa voltar se houver usuário sem telefone ou tarefa `web`.
- [ ] **Step 4:** Atualizar os modelos. As quatro listagens do worker filtram `UsuarioModelo.telefone.is_not(None)`; `SqlDemoStore.list_accounts` também. `IdentidadeSQL.por_id` devolve `None` sem telefone.
- [ ] **Step 5:** Rodar o teste e `make verificar`. Expected: PASS. Testar `alembic downgrade 0024_muse` e `upgrade heads` no banco vazio da 5460.
- [ ] **Step 6:** Commit: `feat(contas): aceita conta da web sem telefone`.

### Task 3: Link de entrada e sessão

**Files:**
- Create: `src/tehia/modulos/contas/**` (lista acima), `src/tehia/shared/portas/email.py`, `src/tehia/shared/credenciais.py`, `src/tehia/adaptadores/email/smtp.py`, `src/tehia/adaptadores/configuracao/web.py`
- Modify: `src/tehia/settings.py`, `src/tehia/modulos/muse/dominio/credentials.py`, `src/tehia/apps/worker/exclusao.py`, `pyproject.toml`, `.env.example`, `compose.dev.yml`
- Test: `tests/unit/contas/test_access.py`, `tests/unit/configuracao/test_web_config.py`, `tests/unit/email/test_smtp.py`, `tests/integracao/contas/test_access_sql.py`

**Interfaces:**
- Produces:

```python
# shared/credenciais.py (movidas do módulo muse, que passa a importá-las daqui)
def generate_secret_token() -> str: ...
def digest(secret: str, value: str) -> str: ...

# modulos/contas/dominio/access.py
LOGIN_LINK_TTL = timedelta(minutes=15); RESEND_INTERVAL = timedelta(seconds=60); SESSION_TTL = timedelta(days=30)
def normalize_email(typed: str) -> str | None: ...
def safe_next_path(path: str | None) -> str: ...

# modulos/contas/casos_de_uso/access.py
@dataclass(frozen=True, slots=True)
class WebSession:
    user_id: UsuarioId
    timezone: str
    registered: bool
class AccessService:
    def __init__(self, repository: AccessRepository, secret: str) -> None: ...
    async def request_link(self, email: str, now: datetime) -> str | None: ...
    async def confirm(self, token: str, now: datetime) -> str | None: ...
    async def session(self, token: str, now: datetime) -> WebSession | None: ...
    async def sign_out(self, token: str) -> None: ...
    async def sign_out_everywhere(self, user_id: UsuarioId) -> None: ...
    async def complete_registration(self, user_id: UsuarioId, now: datetime) -> None: ...

# shared/portas/email.py
class EmailPort(Protocol):
    async def send(self, to: str, subject: str, body: str) -> None: ...

# adaptadores/configuracao/web.py
@dataclass(frozen=True, slots=True)
class WebConfig:
    base_url: str
    secret: str = field(repr=False)
def web_config(settings: Settings) -> WebConfig | None: ...
```

`request_link` devolve o token a enviar, ou `None` quando a espera de 60 s não passou. `confirm` devolve o token da sessão, ou `None` para link inválido. Nenhum método faz commit.

- [ ] **Step 1: Testes que falham**

```python
@pytest.mark.parametrize(("typed", "expected"), [
    (" Ana@Exemplo.com ", "ana@exemplo.com"), ("ana", None), ("a@b", None),
    ("ana@exemplo.com\nBcc: x@y.com", None), ("a" * 250 + "@x.com", None),
])
def test_normalize_email(typed: str, expected: str | None) -> None:
    assert normalize_email(typed) == expected

@pytest.mark.parametrize(("path", "expected"), [
    ("/convite/" + "a" * 43, "/convite/" + "a" * 43), ("/espaco", "/espaco"),
    ("https://mal.com", "/"), ("//mal.com", "/"), ("/\\mal.com", "/"), (None, "/"),
])
def test_safe_next_path(path: str | None, expected: str) -> None:
    assert safe_next_path(path) == expected

async def test_same_email_in_any_case_is_one_account() -> None:
    first, second = await enter("Ana@Exemplo.com"), await enter("ana@exemplo.com ")
    assert first.user_id == second.user_id

async def test_link_is_single_use_and_expires() -> None:
    assert await service.confirm(token, NOW) is not None
    assert await service.confirm(token, NOW) is None
    assert await service.confirm(other_token, NOW + timedelta(minutes=15)) is None

async def test_new_link_replaces_previous_after_60_seconds() -> None:
    assert await service.request_link(EMAIL, NOW + timedelta(seconds=59)) is None
    new = await service.request_link(EMAIL, NOW + timedelta(seconds=60))
    assert new is not None and await service.confirm(old, NOW + timedelta(seconds=61)) is None

async def test_session_expires_and_can_be_revoked() -> None:
    assert await service.session(web_token, NOW + timedelta(days=30)) is None
    await service.sign_out_everywhere(user_id)
    assert await service.session(web_token, NOW) is None
```

`test_web_config.py`: com `WEB_ATIVA=true`, `Settings()` recusa `WEB_URL_BASE` insegura, `WEB_SEGREDO` com menos de 32 caracteres e `SMTP_HOST` ou `EMAIL_REMETENTE` vazios; a mensagem de erro não contém o valor. Desligada, tudo pode ficar vazio.

`test_smtp.py`: com `smtplib.SMTP` falso, usa `starttls` quando `SMTP_TLS=true`, e o erro propagado não contém o destinatário.

`test_access_sql.py`: duas chamadas simultâneas a `confirm` com o mesmo token criam uma só sessão; dois primeiros acessos simultâneos do mesmo e-mail criam um só usuário; apagar os dados remove `acessos`, `links_entrada` e `sessoes_web`; nenhuma tabela contém o token em claro.
- [ ] **Step 2:** Rodar os quatro arquivos. Expected: FAIL por import.
- [ ] **Step 3:** Implementar o domínio. E-mail: até 254 caracteres, uma `@`, domínio com ponto, sem espaço nem caractere de controle. Caminhos aceitos: `/`, `/espaco`, `/conta`, `/desafios/novo`, `/desafios/<uuid>` e `/convite/<22 a 64 caracteres de base64 url>`.
- [ ] **Step 4:** Implementar repositório e serviço. Consumo com `DELETE ... WHERE resumo = :r AND expira_em > :now RETURNING email`. Depois, `pg_advisory_xact_lock(hashtext('contas:' || email))` e busca ou criação do usuário (`canal='web'`, `status='em_cadastro'`). `registered` equivale a `consentiu_em IS NOT NULL`.
- [ ] **Step 5:** Settings novos: `WEB_ATIVA: bool = False`, `WEB_URL_BASE: str = ""`, `WEB_SEGREDO: SecretStr | None = None`, `SMTP_HOST: str = ""`, `SMTP_PORTA: int = 587`, `SMTP_USUARIO: str = ""`, `SMTP_SENHA: SecretStr | None = None`, `SMTP_TLS: bool = True`, `EMAIL_REMETENTE: str = ""`. O adaptador usa `smtplib` em `asyncio.to_thread`, com 10 s de limite. Em `compose.dev.yml`, acrescentar Mailpit só em `127.0.0.1` (SMTP 1025, tela 8025).
- [ ] **Step 6:** Incluir `ApagadorContasSQL` em `montar_apagar_dados`; ele lê os e-mails em `acessos` antes de apagar os links. Incluir `tehia.modulos.contas` em todos os contratos do import-linter que listam módulos, com exceção de `sqlalchemy` só para `infra`.
- [ ] **Step 7:** Rodar os quatro arquivos e `make verificar`. Expected: PASS.
- [ ] **Step 8:** Commit: `feat(contas): link de entrada por e-mail e sessão web`.

### Task 4: API de acesso e conta

**Files:**
- Create: `src/tehia/apps/api/web/{__init__,composicao,seguranca,contratos,rotas_acesso,rotas_conta}.py`
- Modify: `src/tehia/apps/api/composicao.py`, `src/tehia/modulos/guildas/{casos_de_uso/guilds,providers/repository,infra/repository}.py`, `src/tehia/modulos/conversa/textos/pt_br.toml`
- Test: `tests/unit/api/test_web_access.py`, `tests/integracao/web/test_account.py`

**Interfaces:**
- Consumes: `AccessService`, `EmailPort`, `WebConfig`, `montar_apagar_dados`.
- Produces: `criar_app(..., web: WebDependencies | None = None)`; dependências FastAPI `current_session(request) -> WebSession` (401 sem sessão) e `registered_session(request) -> WebSession` (403 `cadastro_pendente`); `GuildService.change_nickname(user_id: UsuarioId, nickname: str, now: datetime) -> NicknameResult`.

| Rota | Entrada | Saída |
|---|---|---|
| `POST /api/entrar` | `{email, next?}` | 202 sempre que o formato for válido; 422 `email_invalido` |
| `POST /api/entrar/confirmar` | `{token}` | 204 com cookie; 400 `link_invalido` |
| `GET /api/eu` | | `{nickname: str \| null, email, registered}` |
| `POST /api/cadastro` | `{adult: true, terms: true, nickname}` | 204; 422 `apelido_invalido`; 409 `apelido_ocupado` com `suggestion` |
| `PATCH /api/eu` | `{nickname}` | igual ao cadastro |
| `POST /api/sair` e `POST /api/sair/todos` | | 204 e cookie apagado |
| `DELETE /api/eu` | `{confirm: "APAGAR"}` | 204 e cookie apagado |

Erros sempre como `{"code": str, "suggestion"?: str}`.

- [ ] **Step 1: Testes que falham**

```python
def test_routes_do_not_exist_with_flag_off(client_off: TestClient) -> None:
    assert client_off.get("/api/eu").status_code == 404

def test_login_answer_does_not_reveal_account(client: TestClient) -> None:
    known, unknown = login(client, KNOWN), login(client, UNKNOWN)
    assert (known.status_code, known.content) == (unknown.status_code, unknown.content) == (202, b"")

def test_email_link_carries_token_only_in_fragment(client: TestClient, mail: FakeEmail) -> None:
    login(client, KNOWN)
    url = urlsplit(mail.last_link)
    assert url.path == "/entrar/confirmar" and url.query == "" and "token=" in url.fragment

def test_opening_link_does_not_consume_it(client: TestClient, mail: FakeEmail) -> None:
    assert client.get("/api/entrar/confirmar").status_code == 405
    assert confirm(client, mail.last_token).status_code == 204

def test_cookie_flags(client: TestClient) -> None:
    cookie = confirm(client, token).headers["set-cookie"].lower()
    for flag in ("httponly", "secure", "samesite=lax", "path=/", "max-age=2592000"):
        assert flag in cookie

def test_write_from_other_origin_is_refused(client: TestClient) -> None:
    response = client.post("/api/sair", headers={"Origin": "https://mal.com"})
    assert (response.status_code, response.json()["code"]) == (403, "origem_invalida")

def test_mail_failure_keeps_answer_and_logs_no_email(client: TestClient, logs: LogCapture) -> None:
    assert login(client, KNOWN).status_code == 202
    assert KNOWN not in str(logs.entries)
```

`test_account.py`: `adult` ou `terms` falso dá 422; apelido ocupado dá sugestão; trocar apelido libera o antigo; `DELETE /api/eu` remove a pessoa de todas as tabelas com `usuario_id` (descobrir as colunas em `information_schema`) e a sessão antiga passa a dar 401.
- [ ] **Step 2:** Rodar os dois arquivos. Expected: FAIL.
- [ ] **Step 3:** Implementar `seguranca.py`: cookie `__Host-tehia` (em `http://localhost`, `tehia_dev` sem `Secure`); escrita exige `Origin` igual a `WEB_URL_BASE` e `Content-Type: application/json`; `Cache-Control: no-store` em `/api/*`. Reutilizar `OriginLimiter` de `apps/api/muse/oauth.py`, movendo-o para `apps/api/limites.py`: 10 pedidos por IP e 200 no total a cada 15 minutos em `entrar`, e o mesmo em `confirmar`. Excesso: 429 `muitas_tentativas`.
- [ ] **Step 4:** Implementar as rotas. Commit antes do envio; o e-mail sai em `BackgroundTask`, fora da fila, para o token não ficar gravado em job. Link: `<WEB_URL_BASE>/entrar/confirmar#token=<token>&next=<caminho>`. Textos em `pt_br.toml`: assunto "Seu link para entrar na Tehia"; corpo "Oi! Toque para entrar: {link}\n\nVale por 15 minutos e só uma vez. Se não foi você, é só ignorar."
- [ ] **Step 5:** Rodar os testes e `make verificar`. Expected: PASS.
- [ ] **Step 6:** Commit: `feat(web): API de entrada, cadastro e conta`.

### Task 5: Tarefas privadas e dias ativos

**Files:**
- Create: `src/tehia/shared/dias_ativos.py`, `src/tehia/shared/portas/dias_ativos.py`, `src/tehia/adaptadores/banco/dias_ativos.py`, `src/tehia/apps/api/conclusao.py`, `src/tehia/apps/api/web/rotas_tarefas.py`
- Modify: `src/tehia/apps/api/muse/{completion,gamification}.py` (passam a usar `conclusao.py`), `src/tehia/modulos/captura/tarefa/dominio/tarefa.py`
- Test: `tests/unit/shared/test_dias_ativos.py`, `tests/integracao/web/test_tasks.py`

**Interfaces:**
- Produces:

```python
# shared/portas/dias_ativos.py
class ActiveDaysPort(Protocol):
    async def days_by_user(
        self, user_ids: Sequence[UsuarioId], since: date, until: date
    ) -> dict[UsuarioId, frozenset[date]]: ...

# shared/dias_ativos.py
MILESTONES: Final = (3, 7, 21)
def current_streak(days: AbstractSet[date], today: date) -> int: ...
class Celebration(StrEnum): NONE = "none"; SHORT = "short"; MILESTONE = "milestone"
def celebration(total_before: int, total_after: int, *, did_something: bool) -> Celebration: ...

# apps/api/conclusao.py
async def complete_task(engine: AsyncEngine, clock: RelogioPort, user_id: UsuarioId,
    timezone: str, task_id: UUID, *, source: Literal["muse", "web"]) -> CompletionResult: ...
```

| Rota | Saída |
|---|---|
| `GET /api/tarefas` | `{pending: [{id, text}], done_today: [{id, text}]}` |
| `POST /api/tarefas` `{text}` | 201 `{id, text}`; 422 `texto_invalido` fora de 1 a 120 |
| `POST /api/tarefas/{id}/concluir` | `{celebration, active_days, streak}`; 404 |
| `POST /api/tarefas/{id}/descartar` | 204; 404 se não estiver pendente |
| `GET /api/progresso` | `{active_days, active_last_30, streak, active_today}` |

- [ ] **Step 1: Testes que falham**

```python
def test_streak_survives_until_today_ends() -> None:
    assert current_streak({D - timedelta(days=2), D - timedelta(days=1)}, D) == 2
    assert current_streak({D - timedelta(days=1), D}, D) == 2
    assert current_streak({D - timedelta(days=2)}, D) == 0

def test_celebration() -> None:
    assert celebration(2, 3, did_something=True) is Celebration.MILESTONE
    assert celebration(3, 3, did_something=True) is Celebration.SHORT
    assert celebration(3, 3, did_something=False) is Celebration.NONE

async def test_double_tap_scores_once(client: AsyncClient) -> None:
    first, second = await asyncio.gather(done(client, task_id), done(client, task_id))
    assert {first.status_code, second.status_code} == {200}
    assert await points_rows(task_id) == 1

async def test_tasks_of_others_look_missing(client: AsyncClient) -> None:
    assert (await done(client, someone_elses_task)).status_code == 404
```

Também em `test_tasks.py`: descartar tarefa já feita dá 404 e ela continua feita; conclusão às 23h30 e à 0h30 de São Paulo conta em dias diferentes; tarefa da web usa peso 3; os testes atuais do Muse passam sem mudar asserções.
- [ ] **Step 2:** Rodar os dois arquivos. Expected: FAIL.
- [ ] **Step 3:** Implementar. `SqlActiveDays` lê, por enquanto, só `SELECT DISTINCT usuario_id, dia_local FROM pontos_eventos`. O dia nasce quando algo é feito, sem depender do fechamento noturno. `complete_task` fecha as perguntas dos três toques daquela tarefa com `reminder_question_id`, além do tratamento da lembrada por último que já existe.
- [ ] **Step 4:** Rodar os testes e `make verificar`. Expected: PASS.
- [ ] **Step 5:** Commit: `feat(web): tarefas privadas e dias ativos`.

### Task 6: Cliente da API no portal

**Files:**
- Create: `portal/src/lib/api/{tipos,cliente,erros}.ts`, `portal/src/lib/api/cliente.test.ts`, `portal/src/lib/navegacao.ts`, `portal/src/lib/navegacao.test.ts`
- Modify: `portal/next.config.ts`, `portal/README.md`, `.github/workflows/verificar.yml`

**Interfaces:**
- Produces:

```ts
export type Celebration = "none" | "short" | "milestone";
export interface Me { nickname: string | null; email: string; registered: boolean }
export interface Task { id: string; text: string }
export interface Progress { active_days: number; active_last_30: number; streak: number; active_today: boolean }
export class ApiError extends Error { status: number; code: string; suggestion?: string }
export async function api<T>(path: string, init?: { method?: "POST" | "PATCH" | "DELETE"; body?: unknown }): Promise<T>;
export function loginPath(currentPath: string): string;
export function parseLoginFragment(hash: string): { token: string; next: string } | null;
export function safeNext(path: string | null): string;
```

- [ ] **Step 1: Testes que falham**

```ts
it("transforma erro da API em ApiError", async () => {
  mockFetch(409, { code: "apelido_ocupado", suggestion: "ana_1" });
  await expect(api("/eu")).rejects.toMatchObject({ status: 409, code: "apelido_ocupado", suggestion: "ana_1" });
});
it("sem rede vira codigo sem_conexao", async () => {
  mockFetchRejects();
  await expect(api("/eu")).rejects.toMatchObject({ code: "sem_conexao" });
});
it("recusa destino externo", () => {
  expect(safeNext("//mal.com")).toBe("/");
  expect(safeNext("/convite/" + "a".repeat(43))).toBe("/convite/" + "a".repeat(43));
});
it("guarda a tela atual ao pedir login", () => {
  expect(loginPath("/espaco")).toBe("/entrar?next=%2Fespaco");
});
```

- [ ] **Step 2:** `cd portal && pnpm install --frozen-lockfile && pnpm test`. Expected: FAIL.
- [ ] **Step 3:** Implementar. Em `next.config.ts`, repassar `/api/:path*` para `${API_INTERNA ?? "http://localhost:8000"}/api/:path*` e usar `output: "standalone"`. Conferir na documentação instalada se o destino é fixado no build e registrar no README.
- [ ] **Step 4:** Criar o job `portal` no `verificar.yml`: Node 22, `pnpm install --frozen-lockfile`, `lint`, `typecheck`, `test`, `build`, tudo em `portal/`. Rodar os mesmos quatro comandos localmente. Expected: verdes.
- [ ] **Step 5:** Commit: `feat(portal): cliente da API e verificação no CI`.

### Task 7: Telas de entrada, Início, Meu espaço e Conta

**Files:**
- Create: `portal/src/app/entrar/page.tsx`, `portal/src/app/entrar/confirmar/page.tsx`, `portal/src/app/cadastro/page.tsx`, `portal/src/app/(app)/{layout,page}.tsx`, `portal/src/app/(app)/espaco/page.tsx`, `portal/src/app/(app)/conta/page.tsx`, `portal/src/components/{navegacao,festa,progresso,lista-tarefas}.tsx`, `portal/src/components/ui/{input,dialog,checkbox}.tsx`, `portal/src/lib/sessao.ts`, `portal/src/lib/sessao.test.ts`
- Delete: `portal/src/app/page.tsx`, `portal/src/components/lembretes/*`, `portal/src/lib/lembretes/*` (dados de exemplo)
- Modify: `portal/src/app/{layout.tsx,manifest.ts}`, `docs/legal/termo-de-uso.md`

**Interfaces:**
- Consumes: Task 6.
- Produces: `destinationFor(me: Me | null, currentPath: string): string | null` (para onde redirecionar, ou `null`); `<Festa kind={Celebration} />`; layout `(app)` autenticado.

- [ ] **Step 1: Teste que falha**

```ts
it("manda para entrar e guarda a volta", () => {
  expect(destinationFor(null, "/espaco")).toBe("/entrar?next=%2Fespaco");
});
it("cadastro pendente guarda o convite", () => {
  expect(destinationFor({ nickname: null, email: "a@b.co", registered: false }, "/convite/" + "a".repeat(43)))
    .toBe("/cadastro?next=%2Fconvite%2F" + "a".repeat(43));
});
it("não redireciona quem está pronto", () => {
  expect(destinationFor({ nickname: "ana", email: "a@b.co", registered: true }, "/")).toBeNull();
});
```

- [ ] **Step 2:** `pnpm test`. Expected: FAIL. Implementar `sessao.ts`; qualquer 401 da API leva a `loginPath(pathname)`. Rodar de novo. Expected: PASS.
- [ ] **Step 3:** Construir as telas para 360 px de largura, com as cores já definidas em `globals.css` e estes textos:
  - **Entrar:** "Faça junto. Sem culpa." · campo "Seu e-mail" · "Receber link". Depois: "Olhe seu e-mail. O link vale por 15 minutos." e "Enviar de novo" após 60 s.
  - **Confirmar:** só o botão "Entrar na Tehia"; a página nunca confirma sozinha e apaga o fragmento da barra de endereço. Inválido: "Esse link não vale mais. Peça outro, é rápido."
  - **Cadastro:** apelido com "É assim que os grupos vão ver você", "Tenho 18 anos ou mais" e "Li e aceito o termo".
  - **Início:** dias ativos em destaque, sequência menor ao lado e até 3 tarefas com "Fiz".
  - **Meu espaço:** selo fixo "🔒 Só você vê", campo "O que você quer fazer?", "Fiz" e "Descartar". Vazia: "Nada por aqui. Que tal uma coisa pequena?"
  - **Conta:** apelido, "Sair", "Sair de todos os aparelhos" e "Apagar tudo", que pede digitar APAGAR.
- [ ] **Step 4:** Atualização otimista em "Fiz" e "Descartar"; no erro, a tarefa volta e aparece "Não deu para salvar. Tentar de novo". Botão desativado durante o envio. `<Festa>` respeita `prefers-reduced-motion`; marco usa "Você chegou a {n} dias ativos!".
- [ ] **Step 5:** Atualizar o termo com e-mail, sessão, o que grupos veem e o que nunca veem. Marcar no próprio PR que o texto precisa de revisão jurídica.
- [ ] **Step 6:** Conferir no navegador, com API, banco 5460 e Mailpit: entrar, cadastrar, criar tarefa, "Fiz", vencer a sessão no banco e tocar em "Fiz" (vai a Entrar e volta ao Meu espaço), apagar conta. Guardar capturas em 360 px.
- [ ] **Step 7:** `pnpm lint && pnpm typecheck && pnpm test && pnpm build` e `make verificar`. Expected: verdes.
- [ ] **Step 8:** Commit: `feat(portal): entrada, Meu espaço e conta`.

## Pronto quando

A pessoa entra só com e-mail, usa Meu espaço, vê dias ativos e apaga tudo, com `WEB_ATIVA=true` no ambiente local; com a flag desligada, a API responde como antes.
