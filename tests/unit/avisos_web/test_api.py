"""Horário na tarefa da web, chave dos avisos e exigências da flag."""

from collections.abc import AsyncIterator, Iterator
from contextlib import asynccontextmanager
from dataclasses import dataclass, replace
from datetime import datetime, timedelta

import pytest
from fastapi.testclient import TestClient
from pydantic import ValidationError
from tests.fakes.fake_fila import FakeFila
from tests.fakes.fake_mensagens import FakeMensagensRecebidas
from tests.unit.api.test_web_access import BASE, JSON, KNOWN, NOW, World, enter, register

from tehia.apps.api import composicao
from tehia.apps.api.web import rotas_avisos
from tehia.apps.api.web.contratos import WebNoticeSwitch, WebWork
from tehia.settings import Settings
from tehia.shared.ids import UsuarioId


@dataclass
class FakeSwitch(WebNoticeSwitch):
    linked: bool = False
    on: bool = False

    async def state(self, user_id: UsuarioId) -> tuple[bool, bool]:
        return self.linked, self.on

    async def turn(self, user_id: UsuarioId, on: bool, now: datetime) -> bool:
        if on and not self.linked:
            return False
        self.on = on
        return True


def settings(**overrides: object) -> Settings:
    values: dict[str, object] = {
        "DATABASE_URL": "postgresql+psycopg://localhost:5432/tehia",
        "EVOLUTION_API_KEY": "x",
        "WEBHOOK_APIKEY": "x",
        "CHAVE_MESTRA": "x",
        "WEB_ATIVA": True,
        "WEB_URL_BASE": BASE,
        "WEB_SEGREDO": "s" * 32,
        "SMTP_HOST": "localhost",
        "EMAIL_REMETENTE": "tehia@exemplo.com",
        **overrides,
    }
    return Settings.model_validate(values)


def client_for(world: World, switch: FakeSwitch, *, active: bool) -> TestClient:
    base = world.dependencies()

    @asynccontextmanager
    async def with_switch() -> AsyncIterator[WebWork]:
        async with base.scope() as work:
            yield replace(work, notice_switch=switch)

    deps = replace(
        base,
        scope=with_switch,
        web_notice_router=rotas_avisos.router,
        task_times=active,
    )
    flags = {"LIGAR_WHATSAPP_ATIVO": True, "AVISOS_WEB_ATIVOS": True} if active else {}
    app = composicao.criar_app(
        settings=settings(**flags),
        fila=FakeFila(),
        mensagens=FakeMensagensRecebidas(),
        web=deps,
    )
    return TestClient(app, base_url=BASE, headers={"Origin": BASE})


@pytest.fixture
def switch() -> FakeSwitch:
    return FakeSwitch()


@pytest.fixture
def world() -> World:
    return World()


@pytest.fixture
def on(world: World, switch: FakeSwitch) -> Iterator[TestClient]:
    with client_for(world, switch, active=True) as client:
        enter(client, world, KNOWN)
        register(client)
        yield client


def test_task_accepts_an_optional_time(on: TestClient) -> None:
    due = NOW + timedelta(hours=2)
    created = on.post("/api/tarefas", json={"text": "ligar", "due": due.isoformat()})
    assert created.status_code == 201
    assert datetime.fromisoformat(created.json()["due"]) == due
    assert "due" not in on.post("/api/tarefas", json={"text": "ler"}).json()


@pytest.mark.parametrize("delta", [timedelta(minutes=-2), timedelta(days=400)])
def test_time_in_the_past_or_too_far_is_refused(on: TestClient, delta: timedelta) -> None:
    body = {"text": "ligar", "due": (NOW + delta).isoformat()}
    answer = on.post("/api/tarefas", json=body)
    assert (answer.status_code, answer.json()) == (422, {"code": "horario_invalido"})


def test_time_without_zone_is_refused(on: TestClient) -> None:
    body = {"text": "ligar", "due": "2027-01-01T10:00:00"}
    assert on.post("/api/tarefas", json=body).status_code == 422


def test_switch_needs_a_linked_number(on: TestClient, switch: FakeSwitch) -> None:
    assert on.get("/api/avisos-whatsapp").json() == {"linked": False, "on": False}
    refused = on.post("/api/avisos-whatsapp", json={"on": True})
    assert (refused.status_code, refused.json()) == (409, {"code": "whatsapp_nao_ligado"})
    switch.linked = True
    assert on.post("/api/avisos-whatsapp", json={"on": True}).status_code == 204
    assert on.get("/api/avisos-whatsapp").json() == {"linked": True, "on": True}
    assert on.post("/api/avisos-whatsapp", json={"on": False}).status_code == 204
    assert not switch.on


def test_flag_off_has_no_switch_and_refuses_time(world: World, switch: FakeSwitch) -> None:
    with client_for(world, switch, active=False) as off:
        enter(off, world, KNOWN)
        register(off)
        assert off.get("/api/avisos-whatsapp", headers=JSON).status_code == 404
        body = {"text": "ligar", "due": (NOW + timedelta(hours=1)).isoformat()}
        answer = off.post("/api/tarefas", json=body)
        assert (answer.status_code, answer.json()) == (422, {"code": "horario_indisponivel"})


def test_flag_requires_the_whatsapp_link() -> None:
    assert settings().AVISOS_WEB_ATIVOS is False
    with pytest.raises(ValidationError, match="LIGAR_WHATSAPP_ATIVO"):
        settings(AVISOS_WEB_ATIVOS=True)
