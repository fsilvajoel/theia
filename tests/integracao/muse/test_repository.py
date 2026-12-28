"""Vínculo com o Muse no Postgres: só resumos, uso único concorrente e reuso revogando."""

import asyncio
import os
from collections.abc import AsyncIterator, Awaitable, Callable
from dataclasses import dataclass
from datetime import UTC, datetime, timedelta
from uuid import uuid4

import pytest
from sqlalchemy import text
from sqlalchemy.ext.asyncio import AsyncEngine, AsyncSession, create_async_engine

from tehia.modulos.muse.dominio.credentials import (
    CONSENT_VERSION,
    MAX_LINK_CODE_ATTEMPTS,
    SCOPE_READ,
)
from tehia.modulos.muse.infra.repository import (
    UNUSED_CLIENT_AGE,
    SqlMuseRepository,
    sql_repository_scope,
)
from tehia.modulos.muse.providers.repository import (
    Approval,
    AuthorizationRequest,
    ExchangeStatus,
    MuseRepository,
    TokenPair,
)
from tehia.shared.ids import UsuarioId

pytestmark = pytest.mark.integracao

NOW = datetime(2027, 1, 10, 15, 0, tzinfo=UTC)
RESOURCE = "https://tehia.example/muse/mcp"

_OWNERS = "SELECT id FROM usuarios WHERE canal = 'teste_muse'"
_CLEANUP = (
    f"DELETE FROM muse_links WHERE user_id IN ({_OWNERS})",  # noqa: S608
    f"DELETE FROM muse_link_codes WHERE user_id IN ({_OWNERS})",  # noqa: S608
    "DELETE FROM usuarios WHERE canal = 'teste_muse'",
)


@pytest.fixture
async def engine() -> AsyncIterator[AsyncEngine]:
    created = create_async_engine(
        os.environ.get(
            "TEHIA_TEST_DATABASE_URL", "postgresql+psycopg://tehia:tehia@localhost:5433/tehia"
        )
    )
    yield created
    async with created.begin() as connection:
        for statement in _CLEANUP:
            await connection.execute(text(statement))
    await created.dispose()


async def _run[T](engine: AsyncEngine, action: Callable[[MuseRepository], Awaitable[T]]) -> T:
    async with sql_repository_scope(engine)() as repository:
        return await action(repository)


async def _race[T](
    engine: AsyncEngine,
    first: Callable[[MuseRepository], Awaitable[T]],
    second: Callable[[MuseRepository], Awaitable[T]],
) -> tuple[T, T]:
    """``second`` começa com ``first`` feito e ainda sem commit, em outra sessão."""
    async with sql_repository_scope(engine)() as repository:
        first_result = await first(repository)
        waiting = asyncio.create_task(_run(engine, second))
        done, _ = await asyncio.wait({waiting}, timeout=0.5)
        assert not done, "a segunda sessão deveria esperar o commit da primeira"
    return first_result, await asyncio.wait_for(waiting, timeout=10)


async def _count(engine: AsyncEngine, query: str, **params: object) -> int:
    async with engine.connect() as connection:
        return int((await connection.execute(text(query), params)).scalar_one())


async def _create_user(engine: AsyncEngine, *, consented: bool = True) -> UsuarioId:
    user_id = UsuarioId(uuid4())
    async with engine.begin() as connection:
        await connection.execute(
            text(
                "INSERT INTO usuarios (id, canal, telefone, fuso, status, consentiu_em, "
                "criado_em) VALUES (:id, 'teste_muse', :phone, 'America/Manaus', 'ativo', "
                ":consented, :now)"
            ),
            {
                "id": user_id,
                "phone": uuid4().hex,
                "consented": NOW if consented else None,
                "now": NOW,
            },
        )
    return user_id


@dataclass(frozen=True)
class _Flow:
    """Identificadores de uma autorização, únicos por teste."""

    tag: str

    def key(self, name: str) -> str:
        return f"{name}-{self.tag}"

    def request(self) -> AuthorizationRequest:
        return AuthorizationRequest(
            request_digest=self.key("request"),
            client_id="client",
            redirect_uri="https://muse.example/cb",
            redirect_uri_explicit=True,
            state="state",
            code_challenge="challenge",
            scopes=(SCOPE_READ,),
            resource=RESOURCE,
            expires_at=NOW + timedelta(minutes=15),
        )

    def approval(self, request: str = "request") -> Approval:
        return Approval(
            request_digest=self.key(request),
            link_code_digest=self.key("link"),
            authorization_code_digest=self.key(f"auth-{request}"),
            authorization_code_expires_at=NOW + timedelta(minutes=5),
            consent_version=CONSENT_VERSION,
            scopes=(SCOPE_READ,),
        )

    def pair(self, name: str) -> TokenPair:
        return TokenPair(
            access_digest=self.key(f"access-{name}"),
            access_expires_at=NOW + timedelta(hours=1),
            refresh_digest=self.key(f"refresh-{name}"),
            refresh_expires_at=NOW + timedelta(days=30),
            scopes=(SCOPE_READ,),
            refresh_scopes=(SCOPE_READ,),
        )


async def _prepare(engine: AsyncEngine, user_id: UsuarioId) -> _Flow:
    """Código de vínculo e pedido de autorização prontos para aprovar."""
    flow = _Flow(uuid4().hex)

    async def action(repository: MuseRepository) -> None:
        await repository.replace_link_code(
            user_id, flow.key("link"), NOW + timedelta(minutes=10), NOW
        )
        await repository.save_request(flow.request(), NOW)

    await _run(engine, action)
    return flow


async def _linked(engine: AsyncEngine) -> tuple[UsuarioId, _Flow]:
    user_id = await _create_user(engine)
    flow = await _prepare(engine, user_id)
    assert await _run(engine, lambda r: r.approve(flow.approval(), NOW)) == user_id
    return user_id, flow


async def _issued(engine: AsyncEngine) -> tuple[UsuarioId, _Flow]:
    user_id, flow = await _linked(engine)
    status = await _run(
        engine, lambda r: r.exchange_code(flow.key("auth-request"), flow.pair("1"), NOW)
    )
    assert status is ExchangeStatus.ISSUED
    return user_id, flow


async def _links(engine: AsyncEngine, user_id: UsuarioId) -> int:
    return await _count(engine, "SELECT count(*) FROM muse_links WHERE user_id = :u", u=user_id)


async def test_full_cycle_grants_with_user_timezone(engine: AsyncEngine) -> None:
    user_id, flow = await _issued(engine)

    grant = await _run(engine, lambda r: r.find_access(flow.key("access-1"), NOW))

    assert grant is not None
    assert (grant.user_id, grant.timezone) == (user_id, "America/Manaus")
    assert (grant.resource, grant.client_id, grant.scopes) == (RESOURCE, "client", (SCOPE_READ,))
    assert await _run(engine, lambda r: r.find_request(flow.key("request"), NOW)) is None
    expired = NOW + timedelta(hours=2)
    assert await _run(engine, lambda r: r.find_access(flow.key("access-1"), expired)) is None


async def test_approve_requires_consent_and_keeps_code(engine: AsyncEngine) -> None:
    user_id = await _create_user(engine, consented=False)
    flow = await _prepare(engine, user_id)

    assert await _run(engine, lambda r: r.approve(flow.approval(), NOW)) is None

    assert await _links(engine, user_id) == 0
    assert await _run(engine, lambda r: r.find_request(flow.key("request"), NOW)) is not None


async def test_failed_attempts_exhaust_the_request(engine: AsyncEngine) -> None:
    user_id = await _create_user(engine)
    flow = await _prepare(engine, user_id)
    for expected in range(1, MAX_LINK_CODE_ATTEMPTS + 1):
        total = await _run(engine, lambda r: r.count_failed_attempt(flow.key("request")))
        assert total == expected

    assert await _run(engine, lambda r: r.approve(flow.approval(), NOW)) is None


async def test_expired_code_and_replaced_code_are_refused(engine: AsyncEngine) -> None:
    user_id = await _create_user(engine)
    flow = await _prepare(engine, user_id)
    late = NOW + timedelta(minutes=11)
    assert await _run(engine, lambda r: r.approve(flow.approval(), late)) is None
    await _run(
        engine,
        lambda r: r.replace_link_code(user_id, flow.key("newer"), NOW + timedelta(minutes=10), NOW),
    )
    assert await _run(engine, lambda r: r.approve(flow.approval(), NOW)) is None


async def test_same_link_code_concurrently_creates_one_link(engine: AsyncEngine) -> None:
    user_id = await _create_user(engine)
    flow = await _prepare(engine, user_id)
    other = flow.key("other")
    await _run(
        engine,
        lambda r: r.save_request(
            AuthorizationRequest(
                request_digest=other,
                client_id="intruder",
                redirect_uri="https://muse.example/cb",
                redirect_uri_explicit=True,
                state=None,
                code_challenge="challenge",
                scopes=(SCOPE_READ,),
                resource=RESOURCE,
                expires_at=NOW + timedelta(minutes=15),
            ),
            NOW,
        ),
    )

    first, second = await _race(
        engine,
        lambda r: r.approve(flow.approval(), NOW),
        lambda r: r.approve(flow.approval("other"), NOW),
    )

    assert (first, second) == (user_id, None)
    assert await _links(engine, user_id) == 1


async def test_same_authorization_code_concurrently_issues_once(engine: AsyncEngine) -> None:
    user_id, flow = await _linked(engine)
    code = flow.key("auth-request")

    first, second = await _race(
        engine,
        lambda r: r.exchange_code(code, flow.pair("1"), NOW),
        lambda r: r.exchange_code(code, flow.pair("2"), NOW),
    )

    assert (first, second) == (ExchangeStatus.ISSUED, ExchangeStatus.REUSED)
    assert await _links(engine, user_id) == 0


async def test_same_refresh_concurrently_rotates_once(engine: AsyncEngine) -> None:
    user_id, flow = await _issued(engine)
    refresh = flow.key("refresh-1")

    first, second = await _race(
        engine,
        lambda r: r.rotate(refresh, flow.pair("2"), NOW),
        lambda r: r.rotate(refresh, flow.pair("3"), NOW),
    )

    assert (first, second) == (ExchangeStatus.ISSUED, ExchangeStatus.REUSED)
    assert await _links(engine, user_id) == 0
    assert await _run(engine, lambda r: r.find_access(flow.key("access-2"), NOW)) is None


async def test_rotation_retires_access_and_reuse_revokes(engine: AsyncEngine) -> None:
    user_id, flow = await _issued(engine)
    old = flow.key("refresh-1")
    status = await _run(engine, lambda r: r.rotate(old, flow.pair("2"), NOW))
    assert status is ExchangeStatus.ISSUED
    assert await _run(engine, lambda r: r.find_access(flow.key("access-1"), NOW)) is None
    assert await _run(engine, lambda r: r.find_access(flow.key("access-2"), NOW)) is not None

    assert await _run(engine, lambda r: r.find_refresh(old, NOW)) is None

    assert await _links(engine, user_id) == 0
    assert await _run(engine, lambda r: r.find_refresh(flow.key("refresh-2"), NOW)) is None


async def test_reused_authorization_code_revokes(engine: AsyncEngine) -> None:
    user_id, flow = await _issued(engine)

    assert (
        await _run(engine, lambda r: r.find_authorization_code(flow.key("auth-request"), NOW))
        is None
    )

    assert await _links(engine, user_id) == 0


@pytest.mark.parametrize("token", ["access-1", "refresh-1"])
async def test_revoke_and_unlink_remove_the_link(engine: AsyncEngine, token: str) -> None:
    user_id, flow = await _issued(engine)
    await _run(engine, lambda r: r.revoke(flow.key(token)))
    assert await _links(engine, user_id) == 0

    await _prepare(engine, user_id)
    assert await _run(engine, lambda r: r.unlink(user_id)) is False
    pending = "SELECT count(*) FROM muse_link_codes WHERE user_id = :u"
    assert await _count(engine, pending, u=user_id) == 0


async def test_clients_round_trip(engine: AsyncEngine) -> None:
    client_id = uuid4().hex
    await _run(engine, lambda r: r.save_client(client_id, '{"a": 1}', NOW))

    assert await _run(engine, lambda r: r.find_client(client_id)) == '{"a": 1}'
    assert await _run(engine, lambda r: r.find_client("ausente")) is None


async def test_new_writes_purge_expired_rows(engine: AsyncEngine) -> None:
    user_id, _ = await _issued(engine)
    later = NOW + timedelta(days=31)
    other = await _create_user(engine)
    await _run(
        engine,
        lambda r: r.replace_link_code(other, uuid4().hex, later + timedelta(minutes=10), later),
    )

    remaining = (
        "SELECT count(*) FROM muse_tokens t JOIN muse_links l ON l.id = t.link_id "
        "WHERE l.user_id = :u"
    )
    assert await _count(engine, remaining, u=user_id) == 0


async def test_scope_rolls_back_on_error(engine: AsyncEngine) -> None:
    client_id = uuid4().hex

    async def failing(repository: MuseRepository) -> None:
        assert isinstance(repository, SqlMuseRepository)
        await repository.save_client(client_id, "{}", NOW)
        raise LookupError

    with pytest.raises(LookupError):
        await _run(engine, failing)

    assert await _run(engine, lambda r: r.find_client(client_id)) is None


async def test_old_unused_clients_are_dropped_only_under_accumulation(
    engine: AsyncEngine, monkeypatch: pytest.MonkeyPatch
) -> None:
    async with engine.connect() as connection:
        session = AsyncSession(connection)
        repository = SqlMuseRepository(session)
        await repository.save_client("antigo", "{}", NOW - UNUSED_CLIENT_AGE)
        await repository.save_client("recente", "{}", NOW)
        assert await repository.find_client("antigo") == "{}"

        monkeypatch.setattr("tehia.modulos.muse.infra.repository.MAX_CLIENTS", 2)
        await repository.save_client("novo", "{}", NOW)

        assert await repository.find_client("antigo") is None
        assert await repository.find_client("recente") == "{}"
        await session.rollback()
