"""Rotas das salas e do aviso: os casos de uso são trocados, só a camada web é testada."""

from collections.abc import Iterator
from dataclasses import dataclass, field, replace
from datetime import UTC, date, datetime, timedelta
from uuid import UUID

import pytest
from fastapi.testclient import TestClient
from httpx2 import Response
from structlog.testing import capture_logs
from tests.fakes.fake_fila import FakeFila
from tests.fakes.fake_mensagens import FakeMensagensRecebidas
from tests.fakes.rooms import FakeNoticeRepository, FakeRoomRepository
from tests.unit.api.test_web_access import BASE, KNOWN, NOW, World, enter, register

from tehia.apps.api import composicao
from tehia.apps.api.web import rotas_desafios, rotas_salas
from tehia.modulos.salas.casos_de_uso.notify import RoomNotices
from tehia.modulos.salas.casos_de_uso.rooms import (
    AnswerResult,
    AnswerStatus,
    EnterStatus,
    LiveRoom,
    RoomPerson,
    RoomService,
    RoomView,
)
from tehia.modulos.salas.dominio.room import Answer, Mode, RoomId
from tehia.settings import Settings
from tehia.shared.assuntos import Topic
from tehia.shared.ids import UsuarioId

ID = "7f1c2a9e-4b3d-4c8a-9e21-5d6f0a1b2c3d"
NOT_FOUND = (404, {"code": "nao_encontrado"})
VIEW = RoomView(
    topic=Topic.READING,
    running=True,
    server_now=NOW,
    room=LiveRoom(
        id=RoomId(UUID(ID)),
        ends_at=NOW + timedelta(minutes=25),
        people=[RoomPerson("ana_1", Mode.NEUTRAL, is_me=True)],
        am_in=True,
    ),
    pending=None,
)

WRITES: list[tuple[str, dict[str, object]]] = [
    (f"/api/desafios/{ID}/sala/entrar", {}),
    (f"/api/salas/{ID}/sair", {}),
    (f"/api/salas/{ID}/resposta", {"answer": "fiz"}),
    ("/api/avisos", {"on": True}),
    ("/api/avisos/desligar", {"token": "x"}),
]
ROUTES: list[tuple[str, str, dict[str, object] | None]] = [
    ("GET", f"/api/desafios/{ID}/sala", None),
    ("GET", "/api/avisos", None),
    *[("POST", path, body) for path, body in WRITES],
]


@dataclass
class Stubs:
    """Respostas dos casos de uso e o que as rotas pediram a eles."""

    view: RoomView | None = VIEW
    enter_status: EnterStatus = EnterStatus.ENTERED
    left: bool = True
    result: AnswerResult = field(default_factory=lambda: AnswerResult(AnswerStatus.SAVED))
    keeps: date | None = None
    """Dia que a resposta guarda, para a contagem antes e depois."""
    notice_on: bool = False
    token_ok: bool = True
    calls: list[tuple[object, ...]] = field(default_factory=list)


def _install(monkeypatch: pytest.MonkeyPatch, stubs: Stubs, world: World) -> None:
    async def view(
        _: RoomService, user_id: UsuarioId, timezone: str, challenge_id: UUID, now: datetime
    ) -> RoomView | None:
        stubs.calls.append(("view", challenge_id, now))
        return stubs.view

    async def enter_room(
        _: RoomService,
        user_id: UsuarioId,
        timezone: str,
        challenge_id: UUID,
        mode: Mode,
        now: datetime,
    ) -> tuple[EnterStatus, RoomView | None]:
        stubs.calls.append(("enter", challenge_id, mode))
        refused = stubs.enter_status in (EnterStatus.NOT_FOUND, EnterStatus.NOT_RUNNING)
        return stubs.enter_status, None if refused else stubs.view

    async def leave(_: RoomService, user_id: UsuarioId, room_id: RoomId, now: datetime) -> bool:
        stubs.calls.append(("leave", room_id))
        return stubs.left

    async def answer(
        _: RoomService,
        user_id: UsuarioId,
        timezone: str,
        room_id: RoomId,
        given: Answer,
        now: datetime,
    ) -> AnswerResult:
        stubs.calls.append(("answer", room_id, given))
        if stubs.keeps is not None:
            world.days.days.setdefault(user_id, set()).add(stubs.keeps)
        return stubs.result

    async def lock_user(_: FakeRoomRepository, user_id: UsuarioId) -> None:
        stubs.calls.append(("lock_user",))

    async def claim(_: FakeNoticeRepository, user_id: UsuarioId, day: date, now: datetime) -> bool:
        stubs.calls.append(("claim", day))
        return True

    async def is_on(_: RoomNotices, user_id: UsuarioId) -> bool:
        return stubs.notice_on

    async def turn(_: RoomNotices, user_id: UsuarioId, on: bool, now: datetime) -> None:
        stubs.calls.append(("turn", on))

    async def unsubscribe(_: RoomNotices, token: str) -> bool:
        stubs.calls.append(("unsubscribe", token))
        return stubs.token_ok

    monkeypatch.setattr(RoomService, "view", view)
    monkeypatch.setattr(RoomService, "enter", enter_room)
    monkeypatch.setattr(RoomService, "leave", leave)
    monkeypatch.setattr(RoomService, "answer", answer)
    monkeypatch.setattr(RoomNotices, "is_on", is_on)
    monkeypatch.setattr(RoomNotices, "turn", turn)
    monkeypatch.setattr(RoomNotices, "unsubscribe", unsubscribe)
    monkeypatch.setattr(FakeRoomRepository, "lock_user", lock_user)
    monkeypatch.setattr(FakeNoticeRepository, "claim", claim)


def _app(world: World, *, rooms: bool) -> TestClient:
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
        DESAFIOS_ATIVOS=True,
        SALAS_ATIVAS=rooms,
    )
    deps = replace(world.dependencies(rotas_desafios.router), room_router=rotas_salas.router)
    app = composicao.criar_app(
        settings=settings, fila=FakeFila(), mensagens=FakeMensagensRecebidas(), web=deps
    )
    return TestClient(app, base_url=BASE, headers={"Origin": BASE})


@pytest.fixture
def world() -> World:
    return World()


@pytest.fixture
def stubs(monkeypatch: pytest.MonkeyPatch, world: World) -> Stubs:
    found = Stubs()
    _install(monkeypatch, found, world)
    return found


@pytest.fixture
def visitor(world: World, stubs: Stubs) -> Iterator[TestClient]:
    with _app(world, rooms=True) as client:
        yield client


@pytest.fixture
def client(visitor: TestClient, world: World) -> TestClient:
    enter(visitor, world, KNOWN)
    assert register(visitor).status_code == 204
    return visitor


def _answer(response: Response) -> tuple[int, object]:
    return response.status_code, response.json()


def test_flag_off_has_none_of_the_routes(world: World, stubs: Stubs) -> None:
    with _app(world, rooms=False) as off:
        enter(off, world, KNOWN)
        assert register(off).status_code == 204
        for method, path, body in ROUTES:
            assert off.request(method, path, json=body).status_code == 404, path
        assert off.get("/api/desafios").status_code == 200
        assert off.get("/api/eu").status_code == 200
    assert stubs.calls == []


def test_all_seven_routes_exist_with_flag_on(client: TestClient, stubs: Stubs) -> None:
    for method, path, body in ROUTES:
        assert client.request(method, path, json=body).status_code in (200, 204), path
    assert len(ROUTES) == 7


def test_needs_session_except_unsubscribe(visitor: TestClient, stubs: Stubs) -> None:
    for method, path, body in ROUTES:
        expected = 204 if path == "/api/avisos/desligar" else 401
        assert visitor.request(method, path, json=body).status_code == expected, path
    assert stubs.calls == [("unsubscribe", "x")]


def test_writes_need_the_own_origin(client: TestClient, stubs: Stubs) -> None:
    client.headers.pop("Origin")
    for path, body in WRITES:
        assert _answer(client.post(path, json=body)) == (403, {"code": "origem_invalida"}), path
    assert stubs.calls == []


def test_missing_and_malformed_ids_look_the_same(client: TestClient, stubs: Stubs) -> None:
    stubs.view, stubs.enter_status, stubs.left = None, EnterStatus.NOT_FOUND, False
    stubs.result = AnswerResult(AnswerStatus.NOT_FOUND)
    for raw in (ID, "abc"):
        answers = [
            client.get(f"/api/desafios/{raw}/sala"),
            client.post(f"/api/desafios/{raw}/sala/entrar", json={}),
            client.post(f"/api/salas/{raw}/sair", json={}),
            client.post(f"/api/salas/{raw}/resposta", json={"answer": "fiz"}),
        ]
        assert [_answer(a) for a in answers] == [NOT_FOUND] * 4, raw


def test_view_is_returned_as_it_is(client: TestClient, stubs: Stubs) -> None:
    body = client.get(f"/api/desafios/{ID}/sala").json()
    assert body["topic"] == "leitura"
    assert body["room"]["people"] == [{"nickname": "ana_1", "mode": "neutro", "is_me": True}]
    assert stubs.calls == [("view", UUID(ID), NOW)]


@pytest.mark.parametrize(
    ("status", "expected", "events"),
    [
        (EnterStatus.ENTERED, (200, None), ["sala.entrou"]),
        (EnterStatus.ALREADY_IN, (200, None), []),
        (EnterStatus.NOT_RUNNING, (409, "desafio_fora_de_andamento"), []),
        (EnterStatus.NOT_FOUND, (404, "nao_encontrado"), []),
    ],
)
def test_enter_status(
    client: TestClient,
    world: World,
    stubs: Stubs,
    status: EnterStatus,
    expected: tuple[int, str | None],
    events: list[str],
) -> None:
    stubs.enter_status = status
    world.recorded.registrados.clear()
    response = client.post(f"/api/desafios/{ID}/sala/entrar", json={})
    assert (response.status_code, response.json().get("code")) == expected
    assert [e.tipo for e in world.recorded.registrados] == events
    assert all(e.dados == {} for e in world.recorded.registrados)


def test_mode_defaults_to_neutral(client: TestClient, stubs: Stubs) -> None:
    client.post(f"/api/desafios/{ID}/sala/entrar", json={})
    client.post(f"/api/desafios/{ID}/sala/entrar", json={"mode": "assunto"})
    assert [c[2] for c in stubs.calls] == [Mode.NEUTRAL, Mode.TOPIC]


@pytest.mark.parametrize(
    ("path", "body", "code"),
    [
        (f"/api/desafios/{ID}/sala/entrar", {"mode": "video"}, "dados_invalidos"),
        (f"/api/salas/{ID}/resposta", {"answer": "talvez"}, "dados_invalidos"),
        (f"/api/desafios/{ID}/sala/entrar", {"mode": "neutro", "x": 1}, "requisicao_invalida"),
        (f"/api/salas/{ID}/resposta", {"answer": "fiz", "x": 1}, "requisicao_invalida"),
        ("/api/avisos", {"on": True, "x": 1}, "requisicao_invalida"),
        ("/api/avisos/desligar", {"token": "x", "x": 1}, "requisicao_invalida"),
    ],
)
def test_unknown_values_and_extra_fields(
    client: TestClient, stubs: Stubs, path: str, body: dict[str, object], code: str
) -> None:
    assert _answer(client.post(path, json=body)) == (422, {"code": code})
    assert stubs.calls == []


def test_leave(client: TestClient, world: World, stubs: Stubs) -> None:
    world.recorded.registrados.clear()
    assert client.post(f"/api/salas/{ID}/sair", json={}).status_code == 204
    stubs.left = False
    assert _answer(client.post(f"/api/salas/{ID}/sair", json={})) == NOT_FOUND
    # Só a saída de verdade gasta o aviso do dia.
    left = ("leave", UUID(ID))
    assert stubs.calls == [left, ("claim", NOW.date()), left]
    assert world.recorded.registrados == []


@pytest.mark.parametrize(
    ("status", "expected"),
    [
        (AnswerStatus.SAVED, 200),
        (AnswerStatus.UNCHANGED, 200),
        (AnswerStatus.TOO_EARLY, 409),
        (AnswerStatus.TOO_LATE, 409),
        (AnswerStatus.ALREADY_ANSWERED, 409),
        (AnswerStatus.NOT_FOUND, 404),
    ],
)
def test_answer_status(
    client: TestClient, stubs: Stubs, status: AnswerStatus, expected: int
) -> None:
    stubs.result = AnswerResult(status)
    response = client.post(f"/api/salas/{ID}/resposta", json={"answer": "avancei"})
    assert response.status_code == expected
    if expected != 200:
        assert response.json() == {"code": status.value}


def test_done_counts_days_before_and_after(client: TestClient, world: World, stubs: Stubs) -> None:
    (user_id,) = world.access.accounts
    today = NOW.date()
    world.days.days[user_id] = {today - timedelta(days=1), today - timedelta(days=2)}
    stubs.keeps = today
    stubs.result = AnswerResult(AnswerStatus.SAVED, mark_day=today)
    response = client.post(f"/api/salas/{ID}/resposta", json={"answer": "fiz"})
    assert response.json() == {
        "celebration": "milestone",
        "active_days": 3,
        "streak": 3,
        "mark_day": "2026-12-27",
    }
    # Pessoa travada antes do caso de uso.
    assert [c[0] for c in stubs.calls] == ["lock_user", "answer"]


@pytest.mark.parametrize(
    ("answer", "status", "celebrated"),
    [
        ("fiz", AnswerStatus.SAVED, "short"),
        ("fiz", AnswerStatus.UNCHANGED, "none"),
        ("avancei", AnswerStatus.SAVED, "none"),
        ("travei", AnswerStatus.SAVED, "none"),
    ],
)
def test_only_a_new_done_is_celebrated(
    client: TestClient, stubs: Stubs, answer: str, status: AnswerStatus, celebrated: str
) -> None:
    stubs.result = AnswerResult(status)
    body = client.post(f"/api/salas/{ID}/resposta", json={"answer": answer}).json()
    assert body == {"celebration": celebrated, "active_days": 0, "streak": 0, "mark_day": None}


def test_answer_leaves_no_event_and_no_log(client: TestClient, world: World, stubs: Stubs) -> None:
    world.recorded.registrados.clear()
    with capture_logs() as entries:
        client.post(f"/api/salas/{ID}/resposta", json={"answer": "travei"})
    assert world.recorded.registrados == []
    assert "travei" not in str(entries)


def test_today_is_the_day_of_the_person(client: TestClient, world: World, stubs: Stubs) -> None:
    (user_id,) = world.access.accounts
    # 02:00 UTC do dia 28 ainda é dia 27 em São Paulo.
    world.clock.definir(datetime(2026, 12, 28, 2, tzinfo=UTC))
    world.days.days[user_id] = {date(2026, 12, 28)}
    body = client.post(f"/api/salas/{ID}/resposta", json={"answer": "avancei"}).json()
    assert body["streak"] == 0  # com o "hoje" em UTC seria 1


def test_notice_state_and_switch(client: TestClient, stubs: Stubs) -> None:
    assert client.get("/api/avisos").json() == {"on": False}
    stubs.notice_on = True
    assert client.get("/api/avisos").json() == {"on": True}
    for on in (True, False):
        assert client.post("/api/avisos", json={"on": on}).status_code == 204
    assert stubs.calls == [("turn", True), ("turn", False)]


def test_unsubscribe_by_token(visitor: TestClient, stubs: Stubs) -> None:
    for _ in range(2):
        assert visitor.post("/api/avisos/desligar", json={"token": "bom"}).status_code == 204
    stubs.token_ok = False
    assert _answer(visitor.post("/api/avisos/desligar", json={"token": "ruim"})) == NOT_FOUND
