"""Migração 0028: restrições dos códigos e limpeza em cascata com a conta."""

from collections.abc import AsyncIterator
from datetime import UTC, datetime
from typing import Final
from uuid import UUID, uuid4

import pytest
from sqlalchemy import text
from sqlalchemy.exc import IntegrityError
from sqlalchemy.ext.asyncio import AsyncSession, create_async_engine

from tests.integracao.web.support import URL

pytestmark = pytest.mark.integracao

_NOW: Final = datetime(2026, 12, 28, 15, tzinfo=UTC)
_INSERT: Final = text(
    "INSERT INTO whatsapp_link_codes (user_id, code_digest, state, phone_user_id, expires_at) "
    "VALUES (:user, :digest, :state, :phone, :now)"
)


@pytest.fixture
async def session() -> AsyncIterator[AsyncSession]:
    """Nada é confirmado: a transação é desfeita na saída."""
    engine = create_async_engine(URL)
    async with AsyncSession(engine) as opened:
        yield opened
        await opened.rollback()
    await engine.dispose()


async def _user(session: AsyncSession) -> UUID:
    user_id = uuid4()
    await session.execute(
        text("INSERT INTO usuarios (id, canal, criado_em) VALUES (:id, 'web', :now)"),
        {"id": user_id, "now": _NOW},
    )
    return user_id


async def _code(
    session: AsyncSession,
    user_id: UUID,
    *,
    state: str = "waiting_code",
    phone: UUID | None = None,
    digest: str | None = None,
) -> None:
    await session.execute(
        _INSERT,
        {
            "user": user_id,
            "digest": digest or uuid4().hex,
            "state": state,
            "phone": phone,
            "now": _NOW,
        },
    )


@pytest.mark.parametrize(("state", "has_phone"), [("waiting_code", True), ("waiting_web", False)])
async def test_state_and_sender_agree(session: AsyncSession, state: str, has_phone: bool) -> None:
    user_id = await _user(session)
    phone = await _user(session) if has_phone else None

    with pytest.raises(IntegrityError):
        await _code(session, user_id, state=state, phone=phone)


async def test_digest_is_unique(session: AsyncSession) -> None:
    await _code(session, await _user(session), digest="resumo-repetido")
    other = await _user(session)

    with pytest.raises(IntegrityError):
        await _code(session, other, digest="resumo-repetido")


@pytest.mark.parametrize("deleted", ["web", "phone"])
async def test_deleting_either_account_removes_the_rows(
    session: AsyncSession, deleted: str
) -> None:
    web, phone = await _user(session), await _user(session)
    await _code(session, web, state="waiting_phone", phone=phone)
    await session.execute(
        text(
            "INSERT INTO whatsapp_link_attempts (user_id, failures, window_started_at) "
            "VALUES (:user, 1, :now)"
        ),
        {"user": phone, "now": _NOW},
    )

    target = web if deleted == "web" else phone
    await session.execute(text("DELETE FROM usuarios WHERE id = :id"), {"id": target})

    codes = await session.scalar(
        text("SELECT count(*) FROM whatsapp_link_codes WHERE user_id = :user"), {"user": web}
    )
    attempts = await session.scalar(
        text("SELECT count(*) FROM whatsapp_link_attempts WHERE user_id = :user"), {"user": phone}
    )
    assert codes == 0
    assert attempts == (1 if deleted == "web" else 0)
