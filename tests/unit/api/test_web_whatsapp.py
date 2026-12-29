"""Rotas de ligar o WhatsApp: os casos de uso são trocados, só a camada web é testada."""

from collections.abc import AsyncIterator, Iterator
from contextlib import asynccontextmanager
from dataclasses import dataclass, field, replace
from datetime import datetime, timedelta

import pytest
from fastapi.testclient import TestClient
from httpx2 import Response
from structlog.testing import capture_logs
from tests.fakes.fake_fila import FakeFila
from tests.fakes.fake_mensagens import FakeMensagensRecebidas
from tests.unit.api.test_web_access import BASE, KNOWN, NOW, World, enter, register

from tehia.apps.api import composicao
from tehia.apps.api.web import rotas_whatsapp
from tehia.apps.api.web.contratos import WebDependencies, WebWhatsapp, WebWork
from tehia.modulos.contas.dominio.whatsapp_link import (
    ConfirmStatus,
    IssueResult,
    IssueStatus,
    LinkState,
    LinkView,
    PendingView,
)
from tehia.settings import Settings
from tehia.shared.ids import UsuarioId

CODE = "ABCD2345"
EXPIRES = NOW + timedelta(minutes=10)
NUMBER = "5511999990000"

WRITES = [f"/api/whatsapp/{name}" for name in ("codigo", "confirmar", "cancelar", "desligar")]
ROUTES = [("GET", "/api/whatsapp"), *[("POST", path) for path in WRITES]]


@dataclass
class Stub(WebWhatsapp):
    """Respostas do ``WhatsappLinking`` e a ordem do que as rotas fizeram."""

    view: LinkView = LinkView(linked=False, phone_suffix=None, pending=None)
    issued: IssueStatus = IssueStatus.ISSUED
    confirmed: ConfirmStatus = ConfirmStatus.LINKED
    had_phone: bool = True
    gone: bool = False
    """A conta sumiu depois de a sessão ser lida: as travas respondem ``False``."""
    confirmed_at: datetime | None = None
    calls: list[str] = field(default_factory=list)
    users: set[UsuarioId] = field(default_factory=set)

    def _called(self, name: str, user_id: UsuarioId) -> None:
        self.calls.append(name)
        self.users.add(user_id)

    async def status(self, user_id: UsuarioId, now: object) -> LinkView:
        self._called("status", user_id)
        return self.view

    async def issue(self, user_id: UsuarioId, now: object) -> IssueResult:
        self._called("issue", user_id)
        if self.issued is not IssueStatus.ISSUED:
            return IssueResult(self.issued)
        return IssueResult(self.issued, CODE, EXPIRES)

    async def confirm(self, user_id: UsuarioId, expires_at: datetime, now: object) -> ConfirmStatus:
        self._called("confirm", user_id)
        self.confirmed_at = expires_at
        return self.confirmed

    async def cancel(self, user_id: UsuarioId) -> None:
        self._called("cancel", user_id)

    async def unlink(self, user_id: UsuarioId) -> bool:
        self._called("unlink", user_id)
        return self.had_phone


def _dependencies(world: World, stub: Stub, number: str | None) -> WebDependencies:
    base = world.dependencies()

    @asynccontextmanager
    async def scope() -> AsyncIterator[WebWork]:
        async with base.scope() as work:

            async def lock_account(user_id: UsuarioId) -> bool:
                stub.calls.append("lock")
                return not stub.gone and await work.lock_account(user_id)

            async def lock_account_for_write(user_id: UsuarioId) -> bool:
                stub.calls.append("lock_write")
                return not stub.gone and await work.lock_account_for_write(user_id)

            yield replace(
                work,
                whatsapp=stub,
                lock_account=lock_account,
                lock_account_for_write=lock_account_for_write,
            )

    return replace(base, scope=scope, whatsapp_router=rotas_whatsapp.router, whatsapp_number=number)


def _app(world: World, stub: Stub, *, on: bool = True, number: str | None = NUMBER) -> TestClient:
    settings = Settings(
        DATABASE_URL="postgresql+psycopg://localhost:5432/tehia",
        EVOLUTION_API_KEY="x",
        WEBHOOK_APIKEY="x",
        CHAVE_MESTRA="x",
        WEB_ATIVA=True,
        WEB_URL_BASE=BASE,
        WEB_SEGREDO="s" * 32,
        SMTP_HOST="localhost",
        EMAIL_REMETENTE="tehia@exemplo.com",
        LIGAR_WHATSAPP_ATIVO=on,
    )
    app = composicao.criar_app(
        settings=settings,
        fila=FakeFila(),
        mensagens=FakeMensagensRecebidas(),
        web=_dependencies(world, stub, number),
    )
    return TestClient(app, base_url=BASE, headers={"Origin": BASE})


@pytest.fixture
def world() -> World:
    return World()


@pytest.fixture
def stub() -> Stub:
    return Stub()


def _signed_up(client: TestClient, world: World, email: str = KNOWN, name: str = "ana_1") -> None:
    enter(client, world, email)
    assert register(client, name).status_code == 204


@pytest.fixture
def client(world: World, stub: Stub) -> Iterator[TestClient]:
    with _app(world, stub) as test_client:
        _signed_up(test_client, world)
        stub.calls.clear()  # o cadastro também trava a conta
        yield test_client


def _body(path: str) -> dict[str, str]:
    return {"expires_at": "2026-12-27T15:10:00.123456Z"} if path.endswith("confirmar") else {}


def _post(client: TestClient, path: str) -> Response:
    return client.post(path, json=_body(path))


def _answer(response: Response) -> tuple[int, object]:
    return response.status_code, response.json()


def test_flag_off_has_none_of_the_routes(world: World, stub: Stub) -> None:
    with _app(world, stub, on=False) as off:
        _signed_up(off, world)
        stub.calls.clear()
        for method, path in ROUTES:
            assert off.request(method, path, json=_body(path)).status_code == 404, path
        assert off.get("/api/eu").status_code == 200
    assert stub.calls == []


@pytest.mark.parametrize(("method", "path"), ROUTES)
def test_requires_session_and_registration(
    world: World, stub: Stub, method: str, path: str
) -> None:
    with _app(world, stub) as client:
        anonymous = client.request(method, path, json=_body(path))
        assert _answer(anonymous) == (401, {"code": "nao_autenticado"})
        enter(client, world, KNOWN)
        stub.calls.clear()  # registrar a entrada também trava a conta
        unregistered = client.request(method, path, json=_body(path))
        assert _answer(unregistered) == (403, {"code": "cadastro_pendente"})
    assert stub.calls == []


@pytest.mark.parametrize("path", WRITES)
def test_write_from_other_origin_is_refused(client: TestClient, stub: Stub, path: str) -> None:
    response = client.post(path, json=_body(path), headers={"Origin": "https://mal.com"})
    assert _answer(response) == (403, {"code": "origem_invalida"})
    assert stub.calls == []


def test_status_without_pending(client: TestClient, stub: Stub) -> None:
    stub.view = LinkView(linked=True, phone_suffix="1234", pending=None)
    assert client.get("/api/whatsapp").json() == {
        "linked": True,
        "phone_suffix": "1234",
        "pending": None,
    }


def test_status_with_pending(client: TestClient, stub: Stub) -> None:
    pending = PendingView(LinkState.WAITING_WEB, EXPIRES, "9876", merges_accounts=True)
    stub.view = LinkView(linked=False, phone_suffix=None, pending=pending)
    assert client.get("/api/whatsapp").json() == {
        "linked": False,
        "phone_suffix": None,
        "pending": {
            "state": "waiting_web",
            "expires_at": "2026-12-27T15:10:00Z",
            "phone_suffix": "9876",
            "merges_accounts": True,
        },
    }


def test_code_is_answered_once_and_kept_out_of_logs_and_events(
    client: TestClient, world: World, stub: Stub
) -> None:
    before = len(world.recorded.registrados)
    with capture_logs() as entries:
        response = _post(client, "/api/whatsapp/codigo")
    assert _answer(response) == (
        200,
        {
            "code": CODE,
            "message": f"LIGAR {CODE}",
            "whatsapp_url": f"https://wa.me/{NUMBER}?text=LIGAR%20{CODE}",
            "expires_at": "2026-12-27T15:10:00Z",
        },
    )
    assert response.headers["cache-control"] == "no-store"
    assert CODE not in str(entries)
    assert len(world.recorded.registrados) == before
    assert stub.calls == ["lock", "issue"]


def test_code_without_tehia_number_has_no_url(world: World, stub: Stub) -> None:
    with _app(world, stub, number=None) as client:
        _signed_up(client, world)
        assert _post(client, "/api/whatsapp/codigo").json()["whatsapp_url"] is None


def test_code_limit_is_five_per_hour_per_account(
    client: TestClient, world: World, stub: Stub
) -> None:
    codes = [_post(client, "/api/whatsapp/codigo").status_code for _ in range(5)]
    assert codes == [200] * 5
    stub.calls.clear()
    refused = _post(client, "/api/whatsapp/codigo")
    assert _answer(refused) == (429, {"code": "muitas_tentativas"})
    assert stub.calls == []
    client.cookies.clear()
    _signed_up(client, world, "bia@exemplo.com", "bia_1")
    assert _post(client, "/api/whatsapp/codigo").status_code == 200
    client.cookies.clear()
    world.clock.definir(NOW + timedelta(minutes=59))
    enter(client, world, KNOWN)
    assert _post(client, "/api/whatsapp/codigo").status_code == 429
    world.clock.definir(NOW + timedelta(minutes=61))
    assert _post(client, "/api/whatsapp/codigo").status_code == 200


def test_refused_code_does_not_spend_the_limit(client: TestClient, stub: Stub) -> None:
    stub.issued = IssueStatus.ALREADY_LINKED
    for _ in range(6):
        refused = _post(client, "/api/whatsapp/codigo")
        assert _answer(refused) == (409, {"code": "whatsapp_ja_ligado"})
    stub.issued = IssueStatus.ISSUED
    assert _post(client, "/api/whatsapp/codigo").status_code == 200


def test_code_for_vanished_account(client: TestClient, stub: Stub) -> None:
    stub.issued = IssueStatus.ACCOUNT_MISSING
    response = _post(client, "/api/whatsapp/codigo")
    assert _answer(response) == (401, {"code": "nao_autenticado"})


@pytest.mark.parametrize(
    ("result", "expected"),
    [
        (ConfirmStatus.NOTHING_PENDING, "nada_para_confirmar"),
        (ConfirmStatus.ALREADY_LINKED, "whatsapp_ja_ligado"),
        (ConfirmStatus.CODE_CHANGED, "codigo_mudou"),
    ],
)
def test_confirm_refusals_still_commit(
    client: TestClient, world: World, stub: Stub, result: ConfirmStatus, expected: str
) -> None:
    stub.confirmed = result
    world.events.clear()
    assert _answer(_post(client, "/api/whatsapp/confirmar")) == (409, {"code": expected})
    # A sessão e a confirmação: a recusa não desfaz o que o caso de uso gravou.
    assert world.events == ["commit", "commit"]


def test_confirm_takes_no_lock_and_records_nothing(
    client: TestClient, world: World, stub: Stub
) -> None:
    before = len(world.recorded.registrados)
    response = _post(client, "/api/whatsapp/confirmar")
    assert (response.status_code, response.content) == (204, b"")
    assert stub.calls == ["confirm"]
    # O instante chega ao caso de uso com os microssegundos.
    assert stub.confirmed_at == EXPIRES + timedelta(microseconds=123456)
    assert len(world.recorded.registrados) == before


def test_cancel(client: TestClient, stub: Stub) -> None:
    assert _post(client, "/api/whatsapp/cancelar").status_code == 204
    assert stub.calls == ["lock", "cancel"]


@pytest.mark.parametrize("had_phone", [True, False])
def test_unlink_takes_the_write_lock(client: TestClient, stub: Stub, had_phone: bool) -> None:
    stub.had_phone = had_phone
    assert _post(client, "/api/whatsapp/desligar").status_code == 204
    assert stub.calls == ["lock_write", "unlink"]


@pytest.mark.parametrize("path", [p for p in WRITES if not p.endswith("confirmar")])
def test_deleted_account_is_refused_before_the_use_case(
    client: TestClient, stub: Stub, path: str
) -> None:
    stub.gone = True
    assert _answer(_post(client, path)) == (401, {"code": "nao_autenticado"})
    assert not {"issue", "cancel", "unlink"} & set(stub.calls)


def test_each_route_acts_on_the_session_account(
    client: TestClient, world: World, stub: Stub
) -> None:
    for method, path in ROUTES:
        assert client.request(method, path, json=_body(path)).status_code in (200, 204), path
    assert stub.users == set(world.access.accounts)


@pytest.mark.parametrize("body", [{}, {"expires_at": "2026-12-27T15:10:00"}])
def test_confirm_requires_the_instant_with_timezone(
    client: TestClient, stub: Stub, body: dict[str, str]
) -> None:
    assert client.post("/api/whatsapp/confirmar", json=body).status_code == 422
    assert stub.calls == []


def test_delete_of_a_vanished_account_does_not_say_deleted(
    client: TestClient, world: World
) -> None:
    world.account_vanished = True
    response = client.request("DELETE", "/api/eu", json={"confirm": "APAGAR"})
    assert _answer(response) == (401, {"code": "nao_autenticado"})
    assert "set-cookie" not in response.headers
    assert world.deleted == []
