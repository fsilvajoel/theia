"""App real sobre Postgres, com relógio controlado e e-mail em memória."""

import os
from collections.abc import AsyncIterator, Mapping
from contextlib import asynccontextmanager
from dataclasses import dataclass, field
from datetime import UTC, date, datetime, timedelta
from typing import Final
from urllib.parse import urlsplit
from uuid import UUID, uuid4

import pytest
from httpx import ASGITransport, AsyncClient, Response
from sqlalchemy import text
from sqlalchemy.ext.asyncio import AsyncEngine, AsyncSession

from tehia.adaptadores.banco.sessao import criar_engine
from tehia.adaptadores.configuracao.web import web_config
from tehia.apps.api import composicao
from tehia.apps.api.web import composicao as web_composition
from tehia.settings import Settings
from tehia.shared.ids import UsuarioId
from tests.fakes.accounts import FakeEmail
from tests.fakes.fake_fila import FakeFila
from tests.fakes.fake_mensagens import FakeMensagensRecebidas
from tests.fakes.fake_relogio import FakeRelogio

URL: Final = os.environ.get(
    "TEHIA_TEST_DATABASE_URL", "postgresql+psycopg://tehia:tehia@localhost:5433/tehia"
)
BASE: Final = "https://tehia.test"
# Meio-dia em São Paulo.
NOW: Final = datetime(2026, 12, 27, 15, tzinfo=UTC)
TODAY: Final = date(2026, 12, 27)


@dataclass
class Person:
    client: AsyncClient
    email: str
    nickname: str
    user_id: UsuarioId

    async def get(self, path: str) -> Response:
        return await self.client.get(f"/api{path}")

    async def post(self, path: str, body: Mapping[str, object] | None = None) -> Response:
        return await self.client.post(f"/api{path}", json=dict(body or {}))

    async def create_task(self, content: str) -> str:
        response = await self.post("/tarefas", {"text": content})
        assert response.status_code == 201, response.text
        return str(response.json()["id"])

    async def done(self, task_id: str) -> Response:
        return await self.post(f"/tarefas/{task_id}/concluir")


@dataclass
class World:
    engine: AsyncEngine
    settings: Settings
    clock: FakeRelogio
    mail: FakeEmail
    clients: list[AsyncClient] = field(default_factory=list)
    people: list[Person] = field(default_factory=list)
    suffix: str = field(default_factory=lambda: uuid4().hex[:6])

    def client(self, settings: Settings | None = None) -> AsyncClient:
        """App nova (limites zerados) com a fiação real, menos relógio e e-mail."""
        settings = settings or self.settings
        config = web_config(settings)
        assert config is not None
        app = composicao.criar_app(
            settings=settings,
            fila=FakeFila(),
            mensagens=FakeMensagensRecebidas(),
            web=web_composition.web_dependencies(settings, config, self.engine),
        )
        client = AsyncClient(
            transport=ASGITransport(app=app), base_url=BASE, headers={"Origin": BASE}
        )
        self.clients.append(client)
        return client

    async def sign_in(self, email: str, client: AsyncClient | None = None) -> AsyncClient:
        client = client or self.client()
        assert (await client.post("/api/entrar", json={"email": email})).status_code == 202
        confirmed = await client.post("/api/entrar/confirmar", json={"token": self.mail.last_token})
        assert confirmed.status_code == 204, confirmed.text
        return client

    async def person(self, name: str) -> Person:
        nickname = f"{name}_{self.suffix}"
        email = f"{nickname}@exemplo.com"
        client = await self.sign_in(email)
        body = {"adult": True, "terms": True, "nickname": nickname}
        registered = await client.post("/api/cadastro", json=body)
        assert registered.status_code == 204, registered.text
        (user_id,) = await self.column(
            "SELECT usuario_id FROM acessos WHERE identificador = :email", email=email
        )
        assert isinstance(user_id, UUID)
        person = Person(client, email, nickname, UsuarioId(user_id))
        self.people.append(person)
        return person

    async def column(self, query: str, **params: object) -> list[object]:
        async with AsyncSession(self.engine) as session:
            return list((await session.execute(text(query), params)).scalars())

    async def execute(self, statement: str, **params: object) -> None:
        async with AsyncSession(self.engine) as session, session.begin():
            await session.execute(text(statement), params)

    async def set_timezone(self, person: Person, timezone: str) -> None:
        await self.execute(
            "UPDATE usuarios SET fuso = :tz WHERE id = :id", tz=timezone, id=person.user_id
        )

    def advance(self, **delta: float) -> None:
        self.clock.definir(self.clock.agora() + timedelta(**delta))

    async def forget_people(self) -> None:
        """Apaga as contas pela própria API (e com elas os desafios)."""
        for person in self.people:
            await person.client.request("DELETE", "/api/eu", json={"confirm": "APAGAR"})
        self.people.clear()


def web_settings(**overrides: object) -> Settings:
    values: dict[str, object] = {
        "DATABASE_URL": URL,
        "EVOLUTION_API_KEY": "x",
        "WEBHOOK_APIKEY": "x",
        "CHAVE_MESTRA": "x",
        "WEB_ATIVA": True,
        "WEB_URL_BASE": BASE,
        "WEB_SEGREDO": "s" * 32,
        "SMTP_HOST": "localhost",
        "EMAIL_REMETENTE": "tehia@exemplo.com",
        "DESAFIOS_ATIVOS": True,
        # Portão e observador dos testes de trava usam o mesmo engine da app.
        "BANCO_POOL_EXCEDENTE": 8,
        **overrides,
    }
    return Settings.model_validate(values)


@asynccontextmanager
async def open_world(monkeypatch: pytest.MonkeyPatch) -> AsyncIterator[World]:
    clock = FakeRelogio(NOW)
    mail = FakeEmail()
    monkeypatch.setattr(web_composition, "RelogioSistema", lambda: clock)
    monkeypatch.setattr(web_composition, "SmtpEmail", lambda *args, **kwargs: mail)
    settings = web_settings()
    engine = criar_engine(settings)
    world = World(engine, settings, clock, mail)
    try:
        yield world
    finally:
        await world.forget_people()
        for client in world.clients:
            await client.aclose()
        await engine.dispose()


@dataclass(frozen=True)
class Group:
    """Desafio de leitura de 7 dias, de Ana, com as pessoas na ordem de entrada."""

    challenge_id: str
    token: str
    members: list[Person]


async def invite_token(owner: Person, challenge_id: str) -> str:
    response = await owner.get(f"/desafios/{challenge_id}/convite")
    assert response.status_code == 200, response.text
    return urlsplit(str(response.json()["url"])).path.rsplit("/", 1)[1]


async def create_challenge(owner: Person, starts_on: date = TODAY, duration: int = 7) -> str:
    body = {"topic": "leitura", "duration": duration, "starts_on": starts_on.isoformat()}
    response = await owner.post("/desafios", body)
    assert response.status_code == 201, response.text
    return str(response.json()["id"])


async def group(world: World, *names: str, starts_on: date = TODAY) -> Group:
    members = [await world.person(name) for name in names]
    challenge_id = await create_challenge(members[0], starts_on)
    token = await invite_token(members[0], challenge_id)
    for member in members[1:]:
        response = await member.post("/convite/entrar", {"token": token})
        assert response.status_code == 200, response.text
    return Group(challenge_id, token, members)
