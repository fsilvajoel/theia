"""APAGAR não deixa vínculo, código nem token do Muse, e o token deixa de valer."""

import os
from collections.abc import AsyncIterator
from datetime import UTC, datetime, timedelta
from uuid import uuid4

import pytest
from sqlalchemy import text
from sqlalchemy.ext.asyncio import AsyncEngine, AsyncSession, create_async_engine

from tehia.apps.worker.exclusao import montar_apagar_dados
from tehia.modulos.muse.dominio.credentials import CONSENT_VERSION, SCOPE_READ
from tehia.modulos.muse.infra.repository import sql_repository_scope
from tehia.modulos.muse.providers.repository import (
    Approval,
    AuthorizationRequest,
    ExchangeStatus,
    TokenPair,
)
from tehia.shared.ids import UsuarioId
from tehia.shared.resultado import Ok

pytestmark = pytest.mark.integracao

NOW = datetime(2027, 1, 10, 15, 0, tzinfo=UTC)

_COUNTS = (
    "SELECT count(*) FROM muse_links WHERE user_id = :u",
    "SELECT count(*) FROM muse_link_codes WHERE user_id = :u",
    "SELECT count(*) FROM muse_tokens WHERE token_digest LIKE :tag",
    "SELECT count(*) FROM muse_authorization_codes WHERE code_digest LIKE :tag",
)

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


async def _linked_user(engine: AsyncEngine, tag: str) -> UsuarioId:
    """Pessoa com vínculo, tokens e um código de vínculo ainda pendente."""
    user_id = UsuarioId(uuid4())
    async with engine.begin() as connection:
        await connection.execute(
            text(
                "INSERT INTO usuarios (id, canal, telefone, fuso, status, consentiu_em, "
                "criado_em) VALUES (:id, 'teste_muse', :phone, 'America/Sao_Paulo', 'ativo', "
                ":now, :now)"
            ),
            {"id": user_id, "phone": uuid4().hex, "now": NOW},
        )
    soon = NOW + timedelta(minutes=10)
    async with sql_repository_scope(engine)() as repository:
        await repository.replace_link_code(user_id, f"link-{tag}", soon, NOW)
        await repository.save_request(
            AuthorizationRequest(
                request_digest=f"request-{tag}",
                client_id="client",
                redirect_uri="https://muse.example/cb",
                redirect_uri_explicit=True,
                state=None,
                code_challenge="challenge",
                scopes=(SCOPE_READ,),
                resource="https://tehia.example/muse/mcp",
                expires_at=soon,
            ),
            NOW,
        )
        approved = await repository.approve(
            Approval(
                request_digest=f"request-{tag}",
                link_code_digest=f"link-{tag}",
                authorization_code_digest=f"auth-{tag}",
                authorization_code_expires_at=soon,
                consent_version=CONSENT_VERSION,
                scopes=(SCOPE_READ,),
            ),
            NOW,
        )
        assert approved == user_id
        status = await repository.exchange_code(
            f"auth-{tag}",
            TokenPair(
                access_digest=f"access-{tag}",
                access_expires_at=NOW + timedelta(hours=1),
                refresh_digest=f"refresh-{tag}",
                refresh_expires_at=NOW + timedelta(days=30),
                scopes=(SCOPE_READ,),
                refresh_scopes=(SCOPE_READ,),
            ),
            NOW,
        )
        assert status is ExchangeStatus.ISSUED
        await repository.replace_link_code(user_id, f"pending-{tag}", soon, NOW)
    return user_id


async def _counts(engine: AsyncEngine, user_id: UsuarioId, tag: str) -> list[int]:
    params: dict[str, object] = {"u": user_id, "tag": f"%-{tag}"}
    async with engine.connect() as connection:
        return [
            int((await connection.execute(text(query), params)).scalar_one()) for query in _COUNTS
        ]


async def test_erasure_removes_everything_of_the_person_only(engine: AsyncEngine) -> None:
    tag, other_tag = uuid4().hex, uuid4().hex
    user_id = await _linked_user(engine, tag)
    other_id = await _linked_user(engine, other_tag)
    assert all(await _counts(engine, user_id, tag))

    async with AsyncSession(engine) as session:
        assert await montar_apagar_dados(session)(user_id) == Ok(None)

    assert await _counts(engine, user_id, tag) == [0, 0, 0, 0]
    assert all(await _counts(engine, other_id, other_tag))
    async with sql_repository_scope(engine)() as repository:
        assert await repository.find_access(f"access-{tag}", NOW) is None
        assert await repository.find_refresh(f"refresh-{tag}", NOW) is None
