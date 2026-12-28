"""API web de entrada, conta e tarefas, com fakes no lugar do banco e do SMTP."""

import json
from collections.abc import AsyncIterator, Iterator
from contextlib import asynccontextmanager
from dataclasses import dataclass, field
from datetime import UTC, date, datetime, timedelta
from urllib.parse import urlsplit
from uuid import UUID, uuid4

import pytest
from fastapi import APIRouter
from fastapi.testclient import TestClient
from httpx import Response
from structlog.testing import capture_logs
from tests.fakes.accounts import FakeAccessRepository, FakeEmail
from tests.fakes.challenges import FakeChallengeRepository
from tests.fakes.eventos import FakeEventos
from tests.fakes.fake_fila import FakeFila
from tests.fakes.fake_mensagens import FakeMensagensRecebidas
from tests.fakes.fake_relogio import FakeRelogio
from tests.fakes.guilds import FakeGuildRepository
from tests.fakes.rooms import FakeNoticeRepository, FakeRoomRepository

from tehia.apps.api import composicao
from tehia.apps.api.conclusao import CompletionResult, CompletionStatus
from tehia.apps.api.web.contratos import TaskItem, WebDependencies, WebTasks, WebWork
from tehia.modulos.contas.dominio.access import (
    LOGIN_LINK_TTL,
    RESEND_INTERVAL,
    SESSION_TTL,
    WebSession,
    known_timezone,
)
from tehia.modulos.guildas.casos_de_uso.guilds import GuildService
from tehia.settings import Settings
from tehia.shared.credenciais import digest, generate_secret_token
from tehia.shared.ids import UsuarioId
from tehia.shared.peso_tarefa import PesoTarefa
from tehia.shared.portas.dias_ativos import ActiveDaysPort

BASE = "https://tehia.test"
KNOWN = "ana@exemplo.com"
UNKNOWN = "bia@exemplo.com"
NOW = datetime(2026, 12, 27, 15, tzinfo=UTC)
JSON = {"Content-Type": "application/json"}


class FakeAccess:
    """Mesmas regras do ``AccessService``, sobre o repositório em memória."""

    def __init__(self, repository: FakeAccessRepository) -> None:
        self.repository = repository

    async def request_link(self, email: str, now: datetime) -> str | None:
        token = generate_secret_token()
        saved = await self.repository.save_link(
            email, digest("s", token), now, now + LOGIN_LINK_TTL, now - RESEND_INTERVAL
        )
        return token if saved else None

    async def confirm(self, token: str, now: datetime) -> str | None:
        email = await self.repository.consume_link(digest("s", token), now)
        if email is None:
            return None
        user_id = await self.repository.find_or_create_user(email, now)
        session = generate_secret_token()
        await self.repository.create_session(digest("s", session), user_id, now, now + SESSION_TTL)
        return session

    async def sign_in(self, email: str, now: datetime) -> str:
        user_id = await self.repository.find_or_create_user(email, now)
        session = generate_secret_token()
        await self.repository.create_session(digest("s", session), user_id, now, now + SESSION_TTL)
        return session

    async def session(self, token: str, now: datetime) -> WebSession | None:
        return await self.repository.find_session(digest("s", token), now)

    async def sign_out(self, token: str) -> None:
        await self.repository.delete_session(digest("s", token))

    async def sign_out_everywhere(self, user_id: UsuarioId) -> None:
        await self.repository.delete_sessions(user_id)

    async def complete_registration(
        self, user_id: UsuarioId, now: datetime, timezone: str | None = None
    ) -> None:
        await self.repository.complete_registration(user_id, now, known_timezone(timezone))

    async def email_of(self, user_id: UsuarioId) -> str | None:
        return await self.repository.find_email(user_id)


@dataclass
class FakeWebTasks(WebTasks):
    open: dict[UUID, tuple[UsuarioId, str]] = field(default_factory=dict)
    weights: dict[UUID, PesoTarefa] = field(default_factory=dict)

    async def pending(self, user_id: UsuarioId) -> list[TaskItem]:
        return [
            TaskItem(id=k, text=t, weight=self.weights.get(k, PesoTarefa.MEDIA))
            for k, (owner, t) in self.open.items()
            if owner == user_id
        ]

    async def done_since(self, user_id: UsuarioId, since: datetime) -> list[TaskItem]:
        return []

    async def pending_count(self, user_id: UsuarioId) -> int:
        return len(await self.pending(user_id))

    async def create(
        self,
        user_id: UsuarioId,
        text: str,
        now: datetime,
        due: datetime | None = None,
        weight: PesoTarefa = PesoTarefa.MEDIA,
    ) -> TaskItem:
        task_id = uuid4()
        self.open[task_id] = (user_id, text)
        self.weights[task_id] = weight
        return TaskItem(id=task_id, text=text, due=due, weight=weight)

    async def set_weight(self, user_id: UsuarioId, task_id: UUID, weight: PesoTarefa) -> bool:
        if self.open.get(task_id, (None, ""))[0] != user_id:
            return False
        self.weights[task_id] = weight
        return True

    async def discard_pending(self, user_id: UsuarioId, task_id: UUID) -> bool:
        if self.open.get(task_id, (None, ""))[0] != user_id:
            return False
        del self.open[task_id]
        return True


@dataclass
class FakeDays(ActiveDaysPort):
    days: dict[UsuarioId, set[date]] = field(default_factory=dict)

    async def days_by_user(
        self, user_ids: object, since: date, until: date
    ) -> dict[UsuarioId, frozenset[date]]:
        assert isinstance(user_ids, list)
        return {u: frozenset(self.days.get(u, set())) for u in user_ids}

    async def heavy_days(self, user_id: UsuarioId, until: date) -> frozenset[date]:
        return frozenset()

    async def points_on(self, user_id: UsuarioId, day: date) -> int:
        return 0


class OrderedEmail(FakeEmail):
    """Anota quando o envio aconteceu, para conferir que veio depois do commit."""

    events: list[str]

    async def send(self, to: str, subject: str, body: str) -> None:
        self.events.append("send")
        await super().send(to, subject, body)


@dataclass
class World:
    mail: OrderedEmail = field(default_factory=OrderedEmail)
    access: FakeAccessRepository = field(default_factory=FakeAccessRepository)
    guilds: FakeGuildRepository = field(default_factory=FakeGuildRepository)
    tasks: FakeWebTasks = field(default_factory=FakeWebTasks)
    days: FakeDays = field(default_factory=FakeDays)
    clock: FakeRelogio = field(default_factory=lambda: FakeRelogio(NOW))
    events: list[str] = field(default_factory=list)
    recorded: FakeEventos = field(default_factory=FakeEventos)
    deleted: list[UsuarioId] = field(default_factory=list)
    account_vanished: bool = False

    def __post_init__(self) -> None:
        self.mail.events = self.events

    def dependencies(self, challenges: APIRouter | None = None) -> WebDependencies:
        @asynccontextmanager
        async def scope() -> AsyncIterator[WebWork]:
            async def lock_account(user_id: UsuarioId) -> bool:
                return user_id in self.access.accounts

            async def lock_account_for_write(user_id: UsuarioId) -> bool:
                self.events.append("lock_write")
                return user_id in self.access.accounts

            yield WebWork(
                access=FakeAccess(self.access),
                guilds=GuildService(self.guilds),
                tasks=self.tasks,
                days=self.days,
                challenges=FakeChallengeRepository(),
                rooms=FakeRoomRepository(FakeChallengeRepository()),
                notices=FakeNoticeRepository(),
                events=self.recorded,
                lock_account=lock_account,
                lock_account_for_write=lock_account_for_write,
            )
            self.events.append("commit")

        async def complete(user_id: UsuarioId, timezone: str, task_id: UUID) -> CompletionResult:
            if self.tasks.open.get(task_id, (None, ""))[0] != user_id:
                return CompletionResult(CompletionStatus.NOT_FOUND)
            del self.tasks.open[task_id]
            self.days.days.setdefault(user_id, set()).add(NOW.date())
            return CompletionResult(CompletionStatus.COMPLETED)

        async def delete_user(user_id: UsuarioId) -> bool:
            if self.account_vanished:
                return False
            self.deleted.append(user_id)
            await self.access.delete_user_data(user_id)
            return True

        return WebDependencies(
            scope=scope,
            email=self.mail,
            clock=self.clock,
            complete_task=complete,
            delete_user=delete_user,
            challenge_router=challenges,
        )


def _client(
    monkeypatch: pytest.MonkeyPatch,
    world: World,
    *,
    base: str = BASE,
    active: bool = True,
    ip_header: str = "",
    challenges: bool = False,
    router: APIRouter | None = None,
) -> TestClient:
    settings = Settings(
        DATABASE_URL="postgresql+psycopg://localhost:5432/tehia",
        EVOLUTION_API_KEY="x",
        WEBHOOK_APIKEY="x",
        CHAVE_MESTRA="x",
        WEB_ATIVA=active,
        WEB_URL_BASE=base,
        WEB_SEGREDO="s" * 32,
        SMTP_HOST="localhost",
        EMAIL_REMETENTE="tehia@exemplo.com",
        WEB_CABECALHO_IP=ip_header,
        DESAFIOS_ATIVOS=challenges,
    )
    app = composicao.criar_app(
        settings=settings,
        fila=FakeFila(),
        mensagens=FakeMensagensRecebidas(),
        web=world.dependencies(router),
    )
    return TestClient(app, base_url=base, headers={"Origin": base})


@pytest.fixture
def world() -> World:
    return World()


@pytest.fixture
def client(monkeypatch: pytest.MonkeyPatch, world: World) -> Iterator[TestClient]:
    with _client(monkeypatch, world) as test_client:
        yield test_client


def login(client: TestClient, email: str, **headers: str) -> Response:
    return client.post("/api/entrar", json={"email": email}, headers=headers)


def confirm(client: TestClient, token: str) -> Response:
    return client.post("/api/entrar/confirmar", json={"token": token})


def enter(client: TestClient, world: World, email: str = KNOWN) -> None:
    login(client, email)
    assert confirm(client, world.mail.last_token).status_code == 204


def register(client: TestClient, nickname: str = "ana_1") -> Response:
    body = {"adult": True, "terms": True, "nickname": nickname}
    return client.post("/api/cadastro", json=body)


def test_routes_do_not_exist_with_flag_off(monkeypatch: pytest.MonkeyPatch, world: World) -> None:
    with _client(monkeypatch, world, active=False) as off:
        assert off.get("/api/eu").status_code == 404
        assert login(off, KNOWN).status_code == 404


def test_login_answer_does_not_reveal_account(client: TestClient, world: World) -> None:
    enter(client, world)
    world.clock.definir(NOW + timedelta(minutes=2))
    known, unknown = login(client, KNOWN), login(client, UNKNOWN)
    too_soon = login(client, KNOWN)
    answers = {(r.status_code, r.content) for r in (known, unknown, too_soon)}
    assert answers == {(202, b"")}
    assert len(world.mail.sent) == 3


def test_link_is_committed_before_the_email(client: TestClient, world: World) -> None:
    login(client, KNOWN)
    assert world.events == ["commit", "send"]


def test_email_link_carries_token_only_in_fragment(client: TestClient, world: World) -> None:
    login(client, KNOWN)
    url = urlsplit(world.mail.last_link)
    assert (url.path, url.query) == ("/entrar/confirmar", "")
    assert "token=" in url.fragment
    assert world.mail.sent[-1].subject == "Seu link para entrar na Tehia"


def test_opening_link_does_not_consume_it(client: TestClient, world: World) -> None:
    login(client, KNOWN)
    assert client.get("/api/entrar/confirmar").status_code == 405
    assert confirm(client, world.mail.last_token).status_code == 204
    again = confirm(client, world.mail.last_token)
    assert (again.status_code, again.json()) == (400, {"code": "link_invalido"})


def test_cookie_flags(client: TestClient, world: World) -> None:
    login(client, KNOWN)
    cookie = confirm(client, world.mail.last_token).headers["set-cookie"].lower()
    assert cookie.startswith("__host-tehia=")
    for flag in ("httponly", "secure", "samesite=lax", "path=/", "max-age=2592000"):
        assert flag in cookie


def test_local_cookie_is_not_secure(monkeypatch: pytest.MonkeyPatch, world: World) -> None:
    with _client(monkeypatch, world, base="http://localhost:3000") as local:
        login(local, KNOWN)
        cookie = confirm(local, world.mail.last_token).headers["set-cookie"].lower()
    assert cookie.startswith("tehia_dev=")
    assert "secure" not in cookie


def test_confirm_drops_previous_session(client: TestClient, world: World) -> None:
    enter(client, world)
    world.clock.definir(NOW + timedelta(minutes=2))
    enter(client, world)
    assert len(world.access.sessions) == 1


@pytest.mark.parametrize("origin", ["https://mal.com", f"{BASE}/", f"{BASE}.mal.com"])
def test_write_from_other_origin_is_refused(client: TestClient, origin: str) -> None:
    response = client.post("/api/sair", headers={"Origin": origin, **JSON})
    assert (response.status_code, response.json()["code"]) == (403, "origem_invalida")
    assert response.headers["cache-control"] == "no-store"


def test_write_must_be_json(client: TestClient) -> None:
    response = client.post(
        "/api/entrar", content=b"email=a@b.com", headers={"Content-Type": "text/plain"}
    )
    assert (response.status_code, response.json()) == (415, {"code": "tipo_invalido"})


@pytest.mark.parametrize(
    "content",
    [b'{"email": 987654}', b'{"email": "a@b.com", "x": "segredo"}', b'{"email": "segredo'],
)
def test_validation_error_does_not_echo_input(client: TestClient, content: bytes) -> None:
    response = client.post("/api/entrar", content=content, headers=JSON)
    assert (response.status_code, response.json()) == (422, {"code": "requisicao_invalida"})


def test_invalid_email(client: TestClient) -> None:
    response = login(client, "sem-arroba")
    assert (response.status_code, response.json()) == (422, {"code": "email_invalido"})


def test_mail_failure_keeps_answer_and_logs_no_email(client: TestClient, world: World) -> None:
    world.mail.error = OSError(f"recusado para {KNOWN}")
    with capture_logs() as entries:
        assert login(client, KNOWN).status_code == 202
    assert [e["event"] for e in entries] == ["web.email_not_sent"]
    assert KNOWN not in str(entries)


def test_ip_limit_uses_only_the_configured_header(
    monkeypatch: pytest.MonkeyPatch, world: World
) -> None:
    with _client(monkeypatch, world, ip_header="CF-Connecting-IP") as limited:
        first = {"CF-Connecting-IP": "203.0.113.1"}
        codes = [login(limited, KNOWN, **first).status_code for _ in range(11)]
        assert codes == [202] * 10 + [429]
        assert login(limited, KNOWN, **{"CF-Connecting-IP": "203.0.113.2"}).status_code == 202
        # confirmar tem o próprio contador
        assert confirm(limited, "x").status_code == 400


@pytest.mark.parametrize(
    ("first", "same", "other"),
    [
        ("2001:db8:1:2::1", "2001:db8:1:2:ffff::9", "2001:db8:1:3::1"),
        ("::ffff:203.0.113.1", "203.0.113.1", "::ffff:203.0.113.2"),
    ],
)
def test_ip_limit_groups_ipv6_by_64(
    monkeypatch: pytest.MonkeyPatch, world: World, first: str, same: str, other: str
) -> None:
    with _client(monkeypatch, world, ip_header="CF-Connecting-IP") as limited:
        for _ in range(10):
            login(limited, KNOWN, **{"CF-Connecting-IP": first})
        assert login(limited, KNOWN, **{"CF-Connecting-IP": same}).status_code == 429
        assert login(limited, KNOWN, **{"CF-Connecting-IP": other}).status_code == 202


@pytest.mark.parametrize("ip_header", ["", "CF-Connecting-IP"])
def test_without_edge_header_only_the_global_limit_applies(
    monkeypatch: pytest.MonkeyPatch, world: World, ip_header: str
) -> None:
    with _client(monkeypatch, world, ip_header=ip_header) as open_client:
        forged = {"X-Forwarded-For": "203.0.113.1"}
        codes = [login(open_client, f"p{n}@exemplo.com", **forged).status_code for n in range(201)]
        assert codes == [202] * 200 + [429]
        # Recusado pelo teto: nenhum link foi gravado por cima do que já saiu.
        assert len(world.access.links) == len(world.mail.sent) == 200


def test_global_limit_counts_only_what_is_sent(client: TestClient, world: World) -> None:
    for _ in range(250):
        assert login(client, "sem-arroba").status_code == 422
        assert login(client, KNOWN).status_code == 202
    assert len(world.mail.sent) == 1
    assert login(client, UNKNOWN).status_code == 202
    assert len(world.mail.sent) == 2


def test_confirm_has_no_global_limit(client: TestClient, world: World) -> None:
    assert {confirm(client, "x").status_code for _ in range(250)} == {400}
    enter(client, world)


def test_email_limit_keeps_the_neutral_answer(client: TestClient, world: World) -> None:
    answers = set()
    for minute in range(7):
        world.clock.definir(NOW + timedelta(minutes=2 * minute))
        response = login(client, KNOWN)
        answers.add((response.status_code, response.content))
    assert answers == {(202, b"")}
    assert len(world.mail.sent) == 5
    # O último link enviado continua valendo.
    assert confirm(client, world.mail.last_token).status_code == 204
    world.clock.definir(NOW + timedelta(minutes=61))
    login(client, KNOWN)
    assert len(world.mail.sent) == 6


@pytest.mark.parametrize(("base", "warned"), [(BASE, True), ("http://localhost:3000", False)])
def test_warns_when_published_without_ip_header(
    monkeypatch: pytest.MonkeyPatch, world: World, base: str, warned: bool
) -> None:
    with capture_logs() as entries, _client(monkeypatch, world, base=base):
        pass
    assert ("web.ip_limit_disabled" in [e["event"] for e in entries]) is warned


@pytest.mark.parametrize(
    ("path", "body"),
    [
        ("/api/entrar", r'{"email": "a\ud800@exemplo.com"}'),
        ("/api/entrar", r'{"email": "a@exemplo.com", "next": "/\ud800"}'),
        ("/api/entrar/confirmar", r'{"token": "\ud800"}'),
        ("/api/cadastro", r'{"adult": true, "terms": true, "nickname": "a\ud800"}'),
        ("/api/tarefas", r'{"text": "a\ud800"}'),
    ],
)
def test_lone_surrogate_is_refused(client: TestClient, world: World, path: str, body: str) -> None:
    enter(client, world)
    register(client)
    response = client.post(path, content=body.encode(), headers=JSON)
    assert (response.status_code, response.json()) == (422, {"code": "requisicao_invalida"})


def test_body_size_is_capped(client: TestClient) -> None:
    huge = b'{"email": "' + b"a" * (64 * 1024) + b'"}'

    def chunks() -> Iterator[bytes]:  # sem Content-Length
        yield huge[:1000]
        yield huge[1000:]

    for content in (huge, chunks()):
        response = client.post("/api/entrar", content=content, headers=JSON)
        assert (response.status_code, response.json()) == (413, {"code": "corpo_grande_demais"})
        assert response.headers["cache-control"] == "no-store"


def test_pending_tasks_are_capped(client: TestClient, world: World) -> None:
    enter(client, world)
    register(client)
    for number in range(200):
        assert client.post("/api/tarefas", json={"text": f"t{number}"}).status_code == 201
    full = client.post("/api/tarefas", json={"text": "mais uma"})
    assert (full.status_code, full.json()) == (409, {"code": "limite_de_tarefas"})


def test_registration_takes_the_write_lock(client: TestClient, world: World) -> None:
    enter(client, world)
    register(client)
    assert world.events.count("lock_write") == 1
    client.patch("/api/eu", json={"nickname": "outro_1"})
    assert world.events.count("lock_write") == 1


def test_requires_session_and_registration(client: TestClient, world: World) -> None:
    assert client.get("/api/eu").json() == {"code": "nao_autenticado"}
    enter(client, world)
    assert client.get("/api/eu").json() == {"nickname": None, "email": KNOWN, "registered": False}
    pending = client.get("/api/tarefas")
    assert (pending.status_code, pending.json()) == (403, {"code": "cadastro_pendente"})
    assert pending.headers["cache-control"] == "no-store"


def test_registration_and_nickname(client: TestClient, world: World) -> None:
    enter(client, world)
    refused = client.post("/api/cadastro", json={"adult": False, "terms": True, "nickname": "a_1"})
    assert refused.status_code == 422
    assert register(client, "a").json() == {"code": "apelido_invalido"}
    world.guilds.nicknames[UsuarioId(uuid4())] = "ocupado"
    taken = register(client, "Ocupado")
    assert taken.status_code == 409
    assert taken.json() == {"code": "apelido_ocupado", "suggestion": "Ocupado_1"}
    assert register(client).status_code == 204
    assert client.patch("/api/eu", json={"nickname": "ana_nova"}).status_code == 204
    assert client.get("/api/eu").json() == {
        "nickname": "ana_nova",
        "email": KNOWN,
        "registered": True,
    }


def test_sign_out_clears_cookie(client: TestClient, world: World) -> None:
    enter(client, world)
    response = client.post("/api/sair", headers=JSON)
    assert response.status_code == 204
    assert "max-age=0" in response.headers["set-cookie"].lower()
    assert not world.access.sessions
    assert client.get("/api/eu").status_code == 401


def test_sign_out_everywhere(client: TestClient, world: World) -> None:
    enter(client, world)
    assert client.post("/api/sair/todos", headers=JSON).status_code == 204
    assert not world.access.sessions


def test_delete_account(client: TestClient, world: World) -> None:
    enter(client, world)
    wrong = client.request("DELETE", "/api/eu", json={"confirm": "sim"})
    assert wrong.status_code == 422
    assert not world.deleted
    response = client.request("DELETE", "/api/eu", json={"confirm": "APAGAR"})
    assert response.status_code == 204
    assert len(world.deleted) == 1
    assert "max-age=0" in response.headers["set-cookie"].lower()


def test_tasks_flow(client: TestClient, world: World) -> None:
    enter(client, world)
    register(client)
    for text in ("   ", "x" * 121, "a\x00b"):
        answer = client.post("/api/tarefas", json={"text": text})
        assert (answer.status_code, answer.json()) == (422, {"code": "texto_invalido"})
    created = client.post("/api/tarefas", json={"text": "  lavar a louça  "})
    assert created.status_code == 201
    assert created.json()["text"] == "lavar a louça"
    task_id = created.json()["id"]
    assert client.get("/api/tarefas").json() == {"pending": [created.json()], "done_today": []}
    done = client.post(f"/api/tarefas/{task_id}/concluir", headers=JSON)
    assert done.json() == {
        "celebration": "short",
        "active_days": 1,
        "streak": 1,
        "points_today": 0,
        "joker_held": False,
        "rescued": False,
    }
    assert client.get("/api/progresso").json() == {
        "active_days": 1,
        "active_last_30": 1,
        "streak": 1,
        "active_today": True,
        "points_today": 0,
        "joker_held": False,
        "joker_available": True,
        "rescuable": 0,
    }
    for url in (f"/api/tarefas/{task_id}/descartar", "/api/tarefas/nao-e-uuid/concluir"):
        missing = client.post(url, headers=JSON)
        assert (missing.status_code, missing.json()) == (404, {"code": "tarefa_nao_encontrada"})
    other = client.post("/api/tarefas", json={"text": "outra"}).json()["id"]
    assert client.post(f"/api/tarefas/{other}/descartar", headers=JSON).status_code == 204


@pytest.mark.parametrize(("enabled", "status"), [(False, 404), (True, 200)])
def test_challenge_router_follows_flag(
    monkeypatch: pytest.MonkeyPatch, world: World, enabled: bool, status: int
) -> None:
    router = APIRouter()

    @router.get("/api/desafios")
    async def listing() -> list[str]:
        return []

    with _client(monkeypatch, world, challenges=enabled, router=router) as test_client:
        assert test_client.get("/api/desafios").status_code == status


@pytest.mark.parametrize(
    ("sent", "stored"),
    [
        ("Europe/Lisbon", "Europe/Lisbon"),
        ("Marte/Olimpo", "America/Sao_Paulo"),
        ("../../etc/passwd", "America/Sao_Paulo"),
        ("localtime", "America/Sao_Paulo"),
        ("A" * 65, "America/Sao_Paulo"),
        ("\ud800", "America/Sao_Paulo"),
        ("", "America/Sao_Paulo"),
        (None, "America/Sao_Paulo"),
    ],
)
def test_registration_timezone(
    client: TestClient, world: World, sent: str | None, stored: str
) -> None:
    enter(client, world)
    body = {"adult": True, "terms": True, "nickname": "ana_1", "timezone": sent}
    response = client.post("/api/cadastro", content=json.dumps(body).encode(), headers=JSON)
    assert response.status_code == 204
    assert [account.timezone for account in world.access.accounts.values()] == [stored]
    client.post("/api/cadastro", json={**body, "timezone": "Asia/Tokyo"})
    assert [account.timezone for account in world.access.accounts.values()] == [stored]


def test_entry_is_recorded_after_the_link_is_committed(client: TestClient, world: World) -> None:
    enter(client, world)
    assert [event.tipo for event in world.recorded.registrados] == ["web.entrou"]


def test_lost_entry_event_keeps_the_entry(
    client: TestClient, world: World, monkeypatch: pytest.MonkeyPatch
) -> None:
    async def broken(_: object) -> None:
        raise RuntimeError(f"banco fora: {KNOWN}")

    monkeypatch.setattr(world.recorded, "registrar", broken)
    with capture_logs() as entries:
        enter(client, world)
    assert client.get("/api/eu").status_code == 200
    assert "web.entry_event_lost" in [e["event"] for e in entries]
    assert KNOWN not in str(entries)


def test_task_weight_is_chosen_and_changed_only_by_the_owner(
    client: TestClient, world: World
) -> None:
    enter(client, world)
    register(client)
    created = client.post("/api/tarefas", json={"text": "relatório", "weight": 5}).json()
    assert created["weight"] == 5
    url = f"/api/tarefas/{created['id']}/peso"

    assert client.post(url, json={"weight": 1}).status_code == 204
    assert client.get("/api/tarefas").json()["pending"][0]["weight"] == 1
    assert client.post(url, json={"weight": 2}).status_code == 422
    assert client.post(f"/api/tarefas/{uuid4()}/peso", json={"weight": 1}).status_code == 404
