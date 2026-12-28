# Bora junto 2: desafio em grupo — Implementation Plan

> **For agentic workers:** REQUIRED SUB-SKILL: Use superpowers:subagent-driven-development or superpowers:executing-plans to implement this plan task-by-task. Steps use checkbox (`- [ ]`) syntax for tracking.

**Goal:** Criar um desafio, convidar por link, marcar o dia e acompanhar o grupo pela web, sem expor tarefa privada.

**Architecture:** Módulo novo `modulos/desafios`, que nunca lê tarefas: recebe de `ActiveDaysPort` só o conjunto de dias ativos por pessoa. As contas do grupo são funções puras; o banco garante unicidade e limites. O portal consulta a API a cada 15 segundos com a tela aberta.

**Tech Stack:** o mesmo do plano 1.

**Spec:** `docs/superpowers/specs/2026-12-27-bora-junto-design.md` (entrega 2 e seção 10). Exige o plano `2026-12-27-bora-junto-1-conta-web.md` concluído.

## O que mudou na execução

O texto abaixo é o plano original. Onde divergir, vale isto:

- **`departed_days`** (coluna `dias_de_quem_saiu`): guarda, sem ligação com a pessoa, o que quem saiu tinha somado. O total do grupo não cai.
- **`dias_guardados`:** datas marcadas por quem saiu, para a pessoa não perder dias ativos. Apagar a conta remove.
- **`desafios_gratis`:** o desafio grátis vale uma vez por conta.
- **Rota `POST /api/desafios/{id}/proxima`:** entra na rodada seguinte sem link; 404 se o link dela foi trocado.
- **409 `aguardando_liberacao`:** resposta ao tentar entrar em desafio ainda não liberado.
- **Perfil `portal`:** no Compose de produção, o portal só sobe com `COMPOSE_PROFILES=portal`.
- **Prova de privacidade:** cobre a web; WhatsApp e Muse ficam para a entrega 4.

## Global Constraints

- Valem todas as do plano 1.
- Assuntos, lista fechada: `estudos`, `leitura`, `idiomas`, `projeto`, `criacao`. Nenhum campo de texto livre em tabela do grupo.
- Duração: 7 ou 21 dias. Entrada: até o 3º dia. Tamanho: 4 pessoas no grátis, 10 no liberado.
- Ponto: no máximo 1 por pessoa, desafio e dia. Marcar e desfazer: só hoje e ontem, no fuso da pessoa.
- Tarefa privada: 0 ponto, conta como dia ativo, entra no total do grupo só no dia seguinte.
- Total do grupo só aparece com 4 ou mais participantes.
- O grupo nunca vê quem não apareceu nem o dia ativo de cada pessoa.
- Flag `DESAFIOS_ATIVOS`, padrão `false`; exige `WEB_ATIVA`. `GUILDAS_ATIVAS` continua desligada.

## Review Focus

1. Quem recebe o convite não tem conta: depois do e-mail e do cadastro, volta direto ao convite. (Task 5)
2. Participantes em fusos diferentes perto da meia-noite: cada um marca no próprio dia, sem ponto duplo. (Task 3)
3. O dono apaga a conta no meio do desafio: o grupo continua, com novo dono. (Task 3)
4. Duas pessoas tocam em "Entrar" na última vaga: só uma entra; a outra lê uma mensagem gentil. (Task 3)
5. Quem foi removido usa o link antigo: não entra. (Task 3)

## Decisões que o desenho deixou para quem constrói

- **Convite:** o token é derivado do segredo, do id e da versão do convite. O dono pode rever o link e o banco guarda só o resumo.
- **Remover alguém troca o link** automaticamente.
- **Primeiro desafio criado é grátis.** Do segundo em diante, nasce aguardando liberação e não aceita entrada até o Joel liberar pelo código. Se a liberação vier depois do início escolhido, o desafio começa no dia da liberação.
- **Calendário do desafio** segue o fuso de quem criou. O dia de cada marcação segue o fuso da pessoa.
- **Dias de quem entrou depois** contam a partir da entrada.

## Estrutura de arquivos

| Arquivo | Responsabilidade |
|---|---|
| `src/tehia/modulos/desafios/dominio/challenge.py` | Assunto, desafio, calendário e convite |
| `src/tehia/modulos/desafios/dominio/board.py` | Placar, meta e total do grupo |
| `src/tehia/modulos/desafios/casos_de_uso/{manage,participate,view}.py` | Conduzir; participar; ler |
| `src/tehia/modulos/desafios/providers/repository.py` | `ChallengeRepository` (Protocol) |
| `src/tehia/modulos/desafios/infra/{repository,exclusao}.py` | SQL e exclusão |
| `src/tehia/apps/api/web/rotas_desafios.py` | Rotas |
| `src/tehia/apps/worker/desafios_admin.py` | Liberar e resumir, por linha de comando |
| `portal/src/app/(app)/desafios/*`, `portal/src/app/convite/[token]/page.tsx` | Telas |

---

### Task 1: Regras do desafio

**Files:**
- Create: `src/tehia/modulos/desafios/dominio/{challenge,board}.py` e `__init__.py` dos pacotes
- Test: `tests/unit/desafios/{test_challenge,test_board}.py`

**Interfaces:**
- Produces:

```python
# challenge.py
class Topic(StrEnum): STUDY = "estudos"; READING = "leitura"; LANGUAGES = "idiomas"; PROJECT = "projeto"; CREATION = "criacao"
DURATIONS = (7, 21); FREE_CAPACITY = 4; PAID_CAPACITY = 10; ENTRY_DAYS = 3; MIN_FOR_TOTAL = 4
ChallengeId = NewType("ChallengeId", UUID)
class Phase(StrEnum): WAITING_RELEASE = "aguardando"; UPCOMING = "em_breve"; OPEN = "aberto"; RUNNING = "fechado"; FINISHED = "encerrado"

@dataclass(frozen=True, slots=True)
class Challenge:
    id: ChallengeId
    owner_id: UsuarioId
    topic: Topic
    duration: int
    starts_on: date
    timezone: str
    capacity: int
    invite_version: int
    released: bool
    goal: int | None
    next_id: ChallengeId | None
    @property
    def last_day(self) -> date: ...
    def phase(self, today: date) -> Phase: ...
    def accepts_entry(self, today: date) -> bool: ...
def invite_token(secret: str, challenge_id: ChallengeId, version: int) -> str: ...
def can_mark(challenge: Challenge, day: date, today: date, joined_on: date) -> bool: ...

# board.py
@dataclass(frozen=True, slots=True)
class Member:
    user_id: UsuarioId
    nickname: str
    joined_on: date
    today: date
    marked: frozenset[date]
    active: frozenset[date]
@dataclass(frozen=True, slots=True)
class BoardRow:
    nickname: str
    points: int
    position: int | None
    is_me: bool
def group_goal(members: int, duration: int) -> int: ...
def group_total(challenge: Challenge, members: Sequence[Member]) -> int | None: ...
def leaderboard(members: Sequence[Member], me: UsuarioId) -> list[BoardRow]: ...
```

- [ ] **Step 1: Testes que falham**

```python
def test_goal_is_sixty_percent_rounded_up() -> None:
    assert group_goal(5, 21) == 63
    assert group_goal(4, 7) == 17

def test_moving_day_counts_as_active_without_points() -> None:
    ana = member("ana", marked=set(), active={YESTERDAY})
    assert group_total(CHALLENGE, [ana, *three_idle]) == 1
    assert row_of(leaderboard([ana, *three_idle], ana.user_id), "ana").points == 0

def test_private_day_of_today_waits_until_tomorrow() -> None:
    ana = member("ana", marked=set(), active={TODAY})
    assert group_total(CHALLENGE, [ana, *three_idle]) == 0

def test_marked_today_counts_now_and_only_once() -> None:
    ana = member("ana", marked={TODAY}, active={TODAY})
    assert group_total(CHALLENGE, [ana, *three_idle]) == 1

def test_total_hidden_below_four() -> None:
    assert group_total(CHALLENGE, [ana, leo, rui]) is None

def test_board_shows_top_three_and_me_without_position() -> None:
    rows = leaderboard([m("ana", 6), m("leo", 5), m("rui", 5), m("bia", 3), eu(2)], ME)
    assert [(r.nickname, r.position) for r in rows] == [("ana", 1), ("leo", 2), ("rui", 2), ("eu", None)]
```

Em `test_challenge.py`: fase em cada fronteira (véspera, dias 1, 3, 4, último e seguinte); `accepts_entry` verdadeiro da criação até o dia 3 e falso sem liberação; `can_mark` só hoje e ontem, dentro do período e não antes da entrada; token muda com a versão e tem 43 caracteres. Em `test_board.py`: dia fora do período ou anterior à entrada não soma; empate se ordena por apelido; "hoje" é o de cada pessoa.
- [ ] **Step 2:** `uv run pytest tests/unit/desafios -v`. Expected: FAIL por import.
- [ ] **Step 3:** Implementar. Meta em inteiros: `(members * duration * 3 + 4) // 5`. O total de cada pessoa é o número de dias do período em `active ∪ marked`, excluindo hoje quando hoje não está em `marked`. Token: HMAC-SHA256 em base64 url, sem `=`, sobre `convite:{id}:{versão}`.
- [ ] **Step 4:** Rodar de novo. Expected: PASS.
- [ ] **Step 5:** Commit: `feat(desafios): regras de ponto, dia ativo e placar`.

### Task 2: Banco e dia ativo

**Files:**
- Create: `migrations/versions/0026_desafios.py`, `src/tehia/modulos/desafios/{providers/repository,infra/repository,infra/exclusao}.py`
- Modify: `src/tehia/adaptadores/banco/dias_ativos.py`, `src/tehia/apps/worker/exclusao.py`, `pyproject.toml`
- Test: `tests/integracao/desafios/test_repository_sql.py`

**Interfaces:**
- Consumes: tipos da Task 1.
- Produces:

```python
@dataclass(frozen=True, slots=True)
class FeedItem:
    id: UUID
    nickname: str
    day: date
    claps: int
    clapped_by_me: bool
@dataclass(frozen=True, slots=True)
class MemberRow:
    user_id: UsuarioId
    nickname: str
    timezone: str
    joined_at: datetime
    marked: frozenset[date]
class ChallengeRepository(Protocol):
    async def lock_user(self, user_id: UsuarioId) -> None: ...
    async def created_count(self, user_id: UsuarioId) -> int: ...
    async def create(self, challenge: Challenge, release_code: str, invite_digest: str, now: datetime) -> bool: ...
    async def get(self, challenge_id: ChallengeId, *, lock: bool = False) -> Challenge | None: ...
    async def lock_by_invite(self, invite_digest: str) -> Challenge | None: ...
    async def lock_by_release_code(self, code: str) -> Challenge | None: ...
    async def release_code(self, challenge_id: ChallengeId) -> str: ...
    async def save(self, challenge: Challenge, invite_digest: str) -> None: ...
    async def delete(self, challenge_id: ChallengeId) -> None: ...
    async def of_user(self, user_id: UsuarioId) -> list[Challenge]: ...
    async def members(self, challenge_id: ChallengeId) -> list[MemberRow]: ...
    async def add_member(self, challenge_id: ChallengeId, user_id: UsuarioId, now: datetime) -> None: ...
    async def remove_member(self, challenge_id: ChallengeId, user_id: UsuarioId) -> None: ...
    async def mark(self, challenge_id: ChallengeId, user_id: UsuarioId, day: date, now: datetime) -> bool: ...
    async def unmark(self, challenge_id: ChallengeId, user_id: UsuarioId, day: date) -> bool: ...
    async def feed(self, challenge_id: ChallengeId, me: UsuarioId, limit: int) -> list[FeedItem]: ...
    async def clap(self, challenge_id: ChallengeId, mark_id: UUID, user_id: UsuarioId, on: bool) -> bool: ...
```

- [ ] **Step 1: Testes que falham:** marcar duas vezes o mesmo dia cria uma linha e a segunda chamada devolve `False`; `remove_member` apaga marcações e reações feitas e recebidas; `clap` em marcação de outro desafio devolve `False`; `SqlActiveDays` une tarefa concluída e marcação no mesmo dia num só dia; `alembic downgrade 0025_contas_web` e `upgrade heads` funcionam. E este, sobre o contrato de privacidade do banco:

```python
async def test_group_tables_have_no_free_text(session: AsyncSession) -> None:
    columns = await text_columns(session, ("desafios", "participacoes", "marcacoes", "reacoes"))
    assert columns == {"desafios": {"assunto", "fuso", "convite_resumo", "codigo_liberacao"}}
```

- [ ] **Step 2:** Rodar `uv run pytest -m integracao tests/integracao/desafios -v`. Expected: FAIL.
- [ ] **Step 3:** Migração `0026_desafios` (`down_revision = "0025_contas_web"`):

```sql
CREATE TABLE desafios (
  id UUID PRIMARY KEY,
  criador_id UUID,
  dono_id UUID NOT NULL,
  assunto TEXT NOT NULL CHECK (assunto IN ('estudos','leitura','idiomas','projeto','criacao')),
  duracao SMALLINT NOT NULL CHECK (duracao IN (7, 21)),
  inicio DATE NOT NULL,
  fuso TEXT NOT NULL,
  capacidade SMALLINT NOT NULL CHECK (capacidade BETWEEN 2 AND 10),
  convite_versao INTEGER NOT NULL DEFAULT 1,
  convite_resumo TEXT NOT NULL UNIQUE,
  codigo_liberacao TEXT NOT NULL UNIQUE,
  liberado_em TIMESTAMPTZ,
  meta SMALLINT,
  proximo_id UUID REFERENCES desafios (id) ON DELETE SET NULL,
  criado_em TIMESTAMPTZ NOT NULL
);
CREATE TABLE participacoes (
  desafio_id UUID NOT NULL REFERENCES desafios (id) ON DELETE CASCADE,
  usuario_id UUID NOT NULL,
  entrou_em TIMESTAMPTZ NOT NULL,
  PRIMARY KEY (desafio_id, usuario_id)
);
CREATE INDEX participacoes_usuario_idx ON participacoes (usuario_id);
CREATE TABLE marcacoes (
  id UUID PRIMARY KEY,
  desafio_id UUID NOT NULL,
  usuario_id UUID NOT NULL,
  dia DATE NOT NULL,
  criada_em TIMESTAMPTZ NOT NULL,
  UNIQUE (desafio_id, usuario_id, dia),
  FOREIGN KEY (desafio_id, usuario_id) REFERENCES participacoes ON DELETE CASCADE
);
CREATE INDEX marcacoes_usuario_dia_idx ON marcacoes (usuario_id, dia);
CREATE TABLE reacoes (
  marcacao_id UUID NOT NULL REFERENCES marcacoes (id) ON DELETE CASCADE,
  usuario_id UUID NOT NULL,
  PRIMARY KEY (marcacao_id, usuario_id)
);
```

- [ ] **Step 4:** Implementar o repositório. O apelido vem de `apelidos`; nada em `desafios` consulta `tarefas`, `pontos_eventos` ou `dias`. O feed traz marcações da mais recente para a mais antiga, até 30, e o horário não sai do repositório. Incluir o módulo nos contratos do import-linter.
- [ ] **Step 5:** Rodar os testes e `make verificar`. Expected: PASS.
- [ ] **Step 6:** Commit: `feat(desafios): persistência e dia ativo unificado`.

### Task 3: Casos de uso

**Files:**
- Create: `src/tehia/modulos/desafios/casos_de_uso/{manage,participate,view}.py`, `tests/fakes/challenges.py`
- Modify: `src/tehia/modulos/desafios/infra/exclusao.py`
- Test: `tests/unit/desafios/{test_manage,test_participate,test_view}.py`, `tests/integracao/desafios/test_concurrency.py`

**Interfaces:**
- Consumes: `ChallengeRepository`, `ActiveDaysPort`, funções da Task 1.
- Produces (todos recebem `now: datetime`; nenhum faz commit):

```python
class ManageChallenges:
    def __init__(self, repository: ChallengeRepository, secret: str) -> None: ...
    async def create(self, user_id, timezone: str, topic: Topic, duration: int, starts_on: date, now) -> Resultado[Challenge, Erro]: ...
    async def invite(self, user_id, challenge_id) -> str | None: ...
    async def rotate_invite(self, user_id, challenge_id) -> str | None: ...
    async def remove(self, user_id, challenge_id, nickname: str, now) -> bool: ...
    async def repeat(self, user_id, challenge_id, starts_on: date, now) -> Resultado[Challenge, Erro]: ...
    async def release(self, code: str, now) -> Challenge | None: ...

class JoinStatus(StrEnum): JOINED = "entrou"; ALREADY_IN = "ja_participa"; FULL = "lotado"; CLOSED = "entrada_encerrada"; NOT_FOUND = "nao_encontrado"
class Participation:
    def __init__(self, repository: ChallengeRepository, secret: str) -> None: ...
    async def preview(self, token: str, now) -> InvitePreview | None: ...
    async def join(self, user_id, token: str, now) -> tuple[JoinStatus, ChallengeId | None]: ...
    async def leave(self, user_id, challenge_id, now) -> bool: ...
    async def mark(self, user_id, timezone: str, challenge_id, day: date, now) -> MarkStatus: ...
    async def unmark(self, user_id, timezone: str, challenge_id, day: date, now) -> MarkStatus: ...
    async def clap(self, user_id, challenge_id, mark_id: UUID, on: bool) -> bool: ...
class MarkStatus(StrEnum): DONE = "ok"; UNCHANGED = "igual"; NOT_ALLOWED = "dia_invalido"; NOT_FOUND = "nao_encontrado"

class ViewChallenges:
    def __init__(self, repository: ChallengeRepository, active_days: ActiveDaysPort) -> None: ...
    async def mine(self, user_id, now) -> list[ChallengeCard]: ...
    async def details(self, user_id, challenge_id, now) -> ChallengeView | None: ...
```

`user_id` é `UsuarioId` e `challenge_id` é `ChallengeId`. Tipos de leitura, em `view.py` (`InvitePreview` em `participate.py`):

```python
InvitePreview(topic: Topic, duration: int, starts_on: date, owner_nickname: str)
ChallengeCard(id: ChallengeId, topic: Topic, duration: int, owner_nickname: str, day: int, phase: Phase, marked_today: bool)
ChallengeView(card: ChallengeCard, is_owner: bool, points: int, can_mark_yesterday: bool,
    group_total: int | None, group_goal: int | None, board: list[BoardRow], feed: list[FeedItem],
    member_nicknames: list[str], capacity: int, release_code: str | None, next_id: ChallengeId | None)
```

`member_nicknames` vem preenchido só para o dono; `release_code`, só para o dono com liberação pendente.

- [ ] **Step 1: Testes que falham**

```python
async def test_first_is_free_and_second_waits_release() -> None:
    first, second = await create(ana), await create(ana)
    assert (first.released, first.capacity) == (True, 4)
    assert (second.released, second.capacity) == (False, 4)
    assert (await join(leo, second))[0] is JoinStatus.CLOSED

async def test_release_opens_ten_seats_and_never_starts_in_the_past() -> None:
    released = await manage.release(code, NOW + timedelta(days=5))
    assert released is not None
    assert (released.capacity, released.starts_on) == (10, local_day(NOW + timedelta(days=5)))

async def test_removed_member_cannot_use_old_link() -> None:
    assert await manage.remove(ana, challenge.id, "leo", NOW)
    assert (await participation.join(leo, old_token, NOW))[0] is JoinStatus.NOT_FOUND

async def test_owner_leaving_passes_to_earliest_member() -> None:
    await participation.leave(ana, challenge.id, NOW)
    assert (await repository.get(challenge.id)).owner_id == leo

async def test_goal_freezes_when_entry_closes() -> None:
    before = (await view.details(ana, challenge.id, DAY_4)).group_goal
    await participation.leave(leo, challenge.id, DAY_5)
    assert (await repository.get(challenge.id)).goal == before

async def test_each_person_marks_in_own_timezone() -> None:
    late = datetime(2027, 1, 12, 2, 30, tzinfo=UTC)  # 11/01 em São Paulo, 12/01 em Lisboa
    assert await mark(ana, "America/Sao_Paulo", date(2027, 1, 11), late) is MarkStatus.DONE
    assert await mark(rui, "Europe/Lisbon", date(2027, 1, 12), late) is MarkStatus.DONE
    assert await mark(rui, "Europe/Lisbon", date(2027, 1, 12), late) is MarkStatus.UNCHANGED

async def test_last_seat_goes_to_one_person(engine: AsyncEngine) -> None:
    results = await asyncio.gather(join_in_own_session(leo), join_in_own_session(rui))
    assert sorted(r[0] for r in results) == [JoinStatus.JOINED, JoinStatus.FULL]
```

Também: o início aceita de hoje até 30 dias à frente; último participante a sair apaga o desafio; o dono não remove a si mesmo; quem não participa recebe `None` ou `NOT_FOUND` em tudo; `repeat` só pelo dono, depois do fim, uma vez, e os antigos veem `next_id` sem entrar automaticamente; apagar a conta do dono passa o desafio adiante e zera `criador_id`.
- [ ] **Step 2:** Rodar os testes. Expected: FAIL.
- [ ] **Step 3:** Implementar. `create`, `repeat` e `join` travam pessoa e depois desafio, nesta ordem, em todos os casos. A meta é fixada no primeiro acesso após o 3º dia, sob trava, e `leave` e `remove` fixam antes de tirar alguém. Até lá, a tela mostra a meta provisória. `ApagadorDesafiosSQL` reutiliza a regra de saída e entra em `montar_apagar_dados`. Código de liberação: 8 caracteres de `LINK_CODE_ALPHABET`, movido para `shared/credenciais.py`.
- [ ] **Step 4:** Rodar os testes e `make verificar`. Expected: PASS.
- [ ] **Step 5:** Commit: `feat(desafios): criar, convidar, entrar, marcar e sair`.

### Task 4: API do desafio e prova de privacidade

**Files:**
- Create: `src/tehia/apps/api/web/rotas_desafios.py`
- Modify: `src/tehia/apps/api/web/{composicao,contratos}.py`, `src/tehia/settings.py`, `.env.example`
- Test: `tests/integracao/web/{test_challenges,test_privacy}.py`

**Interfaces:**
- Consumes: Task 3, `registered_session`, `celebration`.
- Produces: rotas abaixo. Todas exigem cadastro, exceto a prévia do convite, que é pública.

| Rota | Resultado |
|---|---|
| `GET /api/desafios` | lista de `ChallengeCard` |
| `POST /api/desafios` `{topic, duration, starts_on}` | 201 `{id}`; 422 `dados_invalidos` |
| `GET /api/desafios/{id}` | `ChallengeView`; 404 |
| `GET /api/desafios/{id}/convite` e `POST .../convite/trocar` | `{url}`; 404 se não for dono |
| `POST /api/convite/previa` `{token}` | `InvitePreview`; 404 |
| `POST /api/convite/entrar` `{token}` | `{id}`; 409 `lotado` ou `entrada_encerrada`; 404 |
| `POST /api/desafios/{id}/marcar` `{day}` e `.../desmarcar` `{day}` | `{celebration, active_days, streak}`; 409 `dia_invalido` |
| `POST /api/desafios/{id}/reacoes` `{mark_id, on}` | 204; 404 |
| `POST /api/desafios/{id}/remover` `{nickname}`, `.../sair`, `.../repetir` `{starts_on}` | 204, 204, 201 `{id}` |

- [ ] **Step 1: Testes que falham**

```python
SECRET_TASK = "tirar lixo do banheiro zq7"

async def test_group_never_learns_private_task(ana: Client, leo: Client) -> None:
    before = (await leo.get(f"/api/desafios/{cid}")).json()
    task = await ana.create_task(SECRET_TASK)
    await ana.complete(task)
    after = await leo.get(f"/api/desafios/{cid}")
    assert SECRET_TASK not in after.text
    assert after.json() == before  # nada muda no mesmo dia: total, placar ou feed

async def test_private_day_raises_only_the_total_tomorrow(ana: Client, leo: Client) -> None:
    control = await tomorrow_view(leo, ana_completes=False)
    faxina = await tomorrow_view(leo, ana_completes=True)
    assert control.pop("group_total") == 0
    assert faxina.pop("group_total") == 1
    assert faxina == control

async def test_outsider_cannot_tell_foreign_from_missing(rui: Client) -> None:
    foreign, missing = await rui.get(f"/api/desafios/{cid}"), await rui.get(f"/api/desafios/{uuid4()}")
    assert (foreign.status_code, foreign.content) == (missing.status_code, missing.content)
```

`tomorrow_view` refaz o mesmo grupo num banco limpo, com ids fixos, avança o relógio um dia e devolve o JSON lido por Léo. A última asserção de acesso se repete para marcar, reagir, convite, remover e sair. Também: resposta não contém `user_id`, e-mail, horário de marcação nem dia ativo individual de outra pessoa; toda rota de escrita recusa outra origem; com `DESAFIOS_ATIVOS=false`, 404.
- [ ] **Step 2:** Rodar os dois arquivos. Expected: FAIL.
- [ ] **Step 3:** Implementar as rotas. Link: `<WEB_URL_BASE>/convite/<token>`; como o token vai no caminho, a página usa `Referrer-Policy: no-referrer` e ele não vai para os logs. Prévia e entrada usam `OriginLimiter` com 30 por IP e 600 no total a cada 15 minutos. Eventos sem conteúdo via `EventosPort`: `web.entrou`, `desafio.criado`, `desafio.entrou`, `desafio.marcado`; este último guarda só o assunto.
- [ ] **Step 4:** Rodar os testes e `make verificar`. Expected: PASS.
- [ ] **Step 5:** Commit: `feat(web): API de desafios com teste de privacidade`.

### Task 5: Telas do desafio

**Files:**
- Create: `portal/src/app/convite/[token]/page.tsx`, `portal/src/app/(app)/desafios/novo/page.tsx`, `portal/src/app/(app)/desafios/[id]/page.tsx`, `portal/src/components/desafio/{cartao,placar,feed,convite,conduzir}.tsx`, `portal/src/lib/desafio/{textos,atualizacao}.ts` e testes
- Modify: `portal/src/app/(app)/page.tsx`, `portal/src/lib/api/tipos.ts`

**Interfaces:**
- Consumes: rotas da Task 4; `destinationFor`, `<Festa>`, `api`.
- Produces: `challengeName(topic, owner, duration): string`; `feedText(topic, nickname, day, today): string`; `markLabel(topic): string`; `startPolling(load: () => Promise<void>, everyMs: number): () => void`.

- [ ] **Step 1: Testes que falham**

```ts
it("usa só frases prontas", () => {
  expect(challengeName("leitura", "ana", 21)).toBe("Leitura · ana · 21 dias");
  expect(feedText("estudos", "ana", "2027-01-11", "2027-01-11")).toBe("ana estudou hoje");
  expect(feedText("leitura", "ana", "2027-01-10", "2027-01-11")).toBe("ana leu ontem");
  expect(feedText("leitura", "ana", "2027-01-08", "2027-01-11")).toBe("ana leu em 08/01");
});
it("não consulta com a aba escondida nem empilha chamadas", async () => {
  // relógio falso: 1 chamada pendente durante 45 s conta 1; aba oculta por 60 s conta 0
});
```

O nome usa separadores em vez de "da Ana": não se adivinha o gênero de ninguém. Frases por assunto: "estudou", "leu", "praticou um idioma", "avançou no projeto", "criou algo". Botões: "Estudei hoje", "Li hoje", "Pratiquei hoje", "Avancei hoje", "Criei hoje".
- [ ] **Step 2:** `pnpm test`. Expected: FAIL. Implementar `textos.ts` e `atualizacao.ts` (15 s, pausa com a aba oculta, atualiza ao voltar). Rodar de novo. Expected: PASS.
- [ ] **Step 3:** Construir as telas:
  - **Convite:** assunto, duração e quem chamou; "Suas tarefas pessoais nunca aparecem. Elas só ajudam o grupo a somar dias ativos."; "Entrar no desafio". Lotado: "Esse grupo já está completo. Que tal criar o seu?" Encerrada: "A entrada desse desafio já fechou. Que tal criar o seu?" Sem sessão, passa por Entrar e Cadastro com `next`.
  - **Novo:** 5 assuntos, 7 ou 21 dias e início. Depois, "Chame sua turma" com copiar e o compartilhamento do aparelho. Aguardando liberação: "Esse desafio vai até 10 pessoas e custa R$ 29,90. Combine o Pix com quem convidou você para o teste e informe o código {código}."
  - **Desafio:** a tela desenhada na seção 5 do desenho, sem "Bora junto", que é da próxima entrega. Total oculto quando `group_total` for nulo. "Marcar ontem" e "Desfazer" discretos. Fim: "Juntos, vocês somaram {n} dias ativos." com repetir para o dono e "Entrar na próxima rodada" para os demais.
  - **Conduzir, só para o dono:** trocar link e remover pessoa, com confirmação. **Sair:** para todos, com confirmação.
  - **Início:** desafios ativos no topo, com o botão de marcar o dia.
- [ ] **Step 4:** Conferir no navegador, em 360 px, com 4 contas: criar; entrar por convite sem conta; marcar; reagir; concluir tarefa privada e confirmar que os outros não veem mudança; avançar o relógio de teste; remover alguém e tentar o link antigo. Guardar capturas.
- [ ] **Step 5:** `pnpm lint && pnpm typecheck && pnpm test && pnpm build`. Expected: verdes.
- [ ] **Step 6:** Commit: `feat(portal): telas do desafio em grupo`.

### Task 6: Operar o teste

**Files:**
- Create: `src/tehia/apps/worker/desafios_admin.py`, `portal/Dockerfile`, `portal/.dockerignore`, `docs/deploy/bora-junto.md`
- Modify: `docker-compose.yml`, `docker-compose.prod.yml`, `.github/workflows/deploy.yml`, `docs/deploy/checklist-coolify.md`
- Test: `tests/integracao/desafios/test_admin.py`

**Interfaces:**
- Consumes: `ManageChallenges.release`, tabela `eventos`.
- Produces: `python -m tehia.apps.worker.desafios_admin liberar <código>` e `... resumo`.

- [ ] **Step 1: Testes que falham:** `liberar` muda capacidade e início, repetir não muda nada, código desconhecido sai com 1 e mensagem neutra; `resumo` imprime só contagens: grupos, pessoas, voltaram no 3º dia, convites aceitos por desafio e segundos desafios liberados. Nenhuma saída contém apelido ou e-mail. "Voltou no 3º dia" significa ter dia ativo no dia da entrada + 2; quem entrou há menos tempo fica fora do denominador.
- [ ] **Step 2:** Rodar o teste. Expected: FAIL. Implementar. Rodar de novo. Expected: PASS.
- [ ] **Step 3:** Imagem do portal em modo standalone, usuário sem privilégio, `API_INTERNA=http://api:8000` no build. Serviço `portal` nos dois Compose e variáveis novas em `api` e `worker`; em produção, `WEB_SEGREDO` vem de variável mágica do Coolify. Publicar também a imagem `theia-portal` no workflow.
- [ ] **Step 4:** Escrever o guia: domínio, e-mail transacional por SMTP com SPF e DKIM, flags, liberar por Pix, resumo e volta atrás (desligar `DESAFIOS_ATIVOS` e `WEB_ATIVA`). O proxy envia o domínio ao portal; a API fica só na rede interna, salvo rotas já públicas. Conferir que o IP real chega à API pelo repasse do portal, senão o limite por IP vira limite global.
- [ ] **Step 5:** `docker compose config -q` nos dois arquivos, build das duas imagens e o roteiro da Task 5 contra os contêineres locais. Expected: passa.
- [ ] **Step 6:** Commit: `feat(desafios): operação do teste e empacotamento do portal`.

## Pronto quando

Quatro pessoas completam o roteiro nos contêineres locais e `test_privacy.py` passa. Publicar, contratar e-mail e fazer merge na `main` são passos separados, cada um com ok do Joel.

## Depois do teste

"Bora junto" de 25 minutos e os canais WhatsApp e Muse (entregas 3 e 4) ganham planos próprios, já com o que os grupos ensinarem.
