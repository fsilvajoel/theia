"""Apagamento das cópias contra uma réplica das tabelas da Evolution 2.3.8."""

import os
from collections.abc import AsyncIterator
from dataclasses import dataclass
from datetime import UTC, datetime, timedelta
from uuid import uuid4

import pytest
from sqlalchemy import text
from sqlalchemy.ext.asyncio import AsyncEngine, AsyncSession, create_async_engine

from tehia.adaptadores.banco.channel_erasures import SqlPendingErasures
from tehia.adaptadores.evolution.copies import EvolutionMessageCopies
from tehia.apps.worker.channel_copies import GRACE, ChannelCopyCleanup
from tehia.apps.worker.exclusao import montar_apagar_dados
from tehia.modulos.usuarios.usuario.infra.identidade import IdentidadeSQL
from tehia.shared.resultado import Ok

pytestmark = pytest.mark.integracao

NOW = datetime(2026, 12, 20, 12, 0, tzinfo=UTC)

# Só as colunas que o adaptador usa (conferidas na Evolution de desenvolvimento).
_SCHEMA = (
    'CREATE TABLE "Message" (id TEXT PRIMARY KEY, key JSONB NOT NULL, '
    '"messageTimestamp" INTEGER NOT NULL)',
    'CREATE TABLE "IsOnWhatsapp" (id TEXT PRIMARY KEY, "remoteJid" VARCHAR(100) NOT NULL, '
    '"jidOptions" TEXT NOT NULL, lid VARCHAR(100))',
)


def _url() -> str:
    return os.environ.get(
        "TEHIA_TEST_DATABASE_URL", "postgresql+psycopg://tehia:tehia@localhost:5433/tehia"
    )


@dataclass(frozen=True)
class FakeClock:
    now: datetime

    def agora(self) -> datetime:
        return self.now


@dataclass(frozen=True)
class Evolution:
    engine: AsyncEngine
    url: str

    async def add(
        self,
        message_id: str,
        jid: str,
        *,
        alt: str | None = None,
        participant: str = "",
        at: datetime = NOW,
    ) -> None:
        async with self.engine.begin() as connection:
            await connection.execute(
                text(
                    'INSERT INTO "Message" VALUES (:id, jsonb_strip_nulls(jsonb_build_object('
                    "'remoteJid', CAST(:jid AS text), 'remoteJidAlt', CAST(:alt AS text), "
                    "'participant', CAST(:participant AS text))), :at)"
                ),
                {
                    "id": message_id,
                    "jid": jid,
                    "alt": alt,
                    "participant": participant,
                    "at": int(at.timestamp()),
                },
            )

    async def ids(self, table: str = "Message") -> set[str]:
        async with self.engine.connect() as connection:
            result = await connection.execute(text(f'SELECT id FROM "{table}"'))  # noqa: S608
            return set(result.scalars())


@pytest.fixture
async def evolution() -> AsyncIterator[Evolution]:
    schema = f"evolution_{uuid4().hex[:10]}"
    admin = create_async_engine(_url())
    async with admin.begin() as connection:
        await connection.execute(text(f"CREATE SCHEMA {schema}"))
    url = f"{_url()}?options=-csearch_path%3D{schema}"
    engine = create_async_engine(url)
    async with engine.begin() as connection:
        for statement in _SCHEMA:
            await connection.execute(text(statement))
    yield Evolution(engine, url)
    await engine.dispose()
    async with admin.begin() as connection:
        await connection.execute(text(f"DROP SCHEMA {schema} CASCADE"))
    await admin.dispose()


async def test_erases_only_the_holder_in_every_identifier_form(evolution: Evolution) -> None:
    phone, lid = "111@s.whatsapp.net", "999@lid"
    await evolution.add("recebida", lid, alt=phone)
    await evolution.add("enviada", phone)
    await evolution.add("so-lid", lid)
    await evolution.add("em-grupo", "1@g.us", participant=lid)
    await evolution.add("de-outro-no-grupo", "1@g.us", participant="222@s.whatsapp.net")
    await evolution.add("outro", "888@lid", alt="222@s.whatsapp.net")
    await evolution.add("depois-do-pedido", phone, at=NOW + timedelta(days=1))
    async with evolution.engine.begin() as connection:
        await connection.execute(
            text(
                'INSERT INTO "IsOnWhatsapp" VALUES '
                "('titular', '111@s.whatsapp.net', '111@s.whatsapp.net,999@lid', 'lid'), "
                "('outro', '222@s.whatsapp.net', '222@s.whatsapp.net', NULL)"
            )
        )
    copies = EvolutionMessageCopies(evolution.url)

    assert await copies.erase_holder(phone, NOW) == 4
    assert await evolution.ids() == {"de-outro-no-grupo", "outro", "depois-do-pedido"}
    assert await evolution.ids("IsOnWhatsapp") == {"outro"}
    assert await copies.erase_holder(phone, NOW) == 0


async def test_erases_only_expired_messages(evolution: Evolution) -> None:
    await evolution.add("vencida", "111@lid", at=NOW - timedelta(days=31))
    await evolution.add("no-prazo", "111@lid", at=NOW - timedelta(days=29))

    erased = await EvolutionMessageCopies(evolution.url).erase_older_than(NOW - timedelta(days=30))

    assert erased == 1
    assert await evolution.ids() == {"no-prazo"}


async def _pending(engine: AsyncEngine, phone: str) -> int:
    async with engine.connect() as connection:
        result = await connection.execute(
            text("SELECT count(*) FROM apagamentos_canal WHERE telefone = :t"), {"t": phone}
        )
        return int(result.scalar_one())


@pytest.mark.parametrize("enabled", [False, True])
async def test_apagar_queues_the_erasure_only_when_enabled(
    evolution: Evolution, enabled: bool
) -> None:
    phone = f"55{uuid4().int % 10**11:011d}@s.whatsapp.net"
    app_engine = create_async_engine(_url())
    try:
        async with AsyncSession(app_engine, expire_on_commit=False) as session:
            user = await IdentidadeSQL(session).identificar("evolution", phone, NOW)
            await session.commit()
        async with AsyncSession(app_engine) as session:
            erase = montar_apagar_dados(session, erase_channel_copies=enabled)
            assert await erase(user.id) == Ok(None)
        assert await _pending(app_engine, phone) == int(enabled)
        if not enabled:
            return
        await evolution.add("mensagem", phone, at=NOW)
        down = EvolutionMessageCopies(_url().rsplit("/", 1)[0] + "/banco_que_nao_existe")
        later = FakeClock(datetime.now(UTC) + GRACE + timedelta(minutes=1))
        pending = SqlPendingErasures(app_engine)

        await ChannelCopyCleanup(down, pending, 30, later).erase_requested()
        assert await _pending(app_engine, phone) == 1

        copies = EvolutionMessageCopies(evolution.url)
        await ChannelCopyCleanup(copies, pending, 30, later).erase_requested()
        assert await _pending(app_engine, phone) == 0
        assert await evolution.ids() == set()
    finally:
        async with app_engine.begin() as connection:
            await connection.execute(
                text("DELETE FROM apagamentos_canal WHERE telefone = :t"), {"t": phone}
            )
        await app_engine.dispose()
