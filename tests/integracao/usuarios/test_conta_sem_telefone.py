"""Conta sem telefone fica fora das listagens do worker; com telefone, entra."""

import os
from collections.abc import AsyncIterator
from dataclasses import dataclass
from datetime import UTC, date, datetime, time
from typing import Final
from uuid import uuid4

import pytest
from sqlalchemy import text
from sqlalchemy.ext.asyncio import AsyncEngine, AsyncSession

from tehia.adaptadores.banco.sessao import criar_engine
from tehia.apps.worker.cards_sql import EnrolledSQL
from tehia.apps.worker.checkin import ConvidadosSQL
from tehia.apps.worker.fechamento_sql import ParticipantesSQL
from tehia.apps.worker.guilds_sql import GuildMembersSQL
from tehia.modulos.turmas.dominio.turma import TurmaId
from tehia.modulos.usuarios.usuario.infra.identidade import IdentidadeSQL
from tehia.settings import Settings
from tehia.shared.ids import UsuarioId

pytestmark = pytest.mark.integracao

NOW: Final = datetime(2026, 12, 27, 12, tzinfo=UTC)
CLASS_ID: Final = TurmaId(901)


@dataclass(frozen=True)
class Accounts:
    engine: AsyncEngine
    web: UsuarioId
    phone: UsuarioId


@pytest.fixture
async def accounts() -> AsyncIterator[Accounts]:
    """Duas pessoas ativas, iguais em tudo menos no telefone; apagadas no fim."""
    url = os.environ.get(
        "TEHIA_TEST_DATABASE_URL", "postgresql+psycopg://tehia:tehia@localhost:5460/tehia"
    )
    engine = criar_engine(
        Settings(DATABASE_URL=url, EVOLUTION_API_KEY="x", WEBHOOK_APIKEY="x", CHAVE_MESTRA="x")
    )
    web, phone, guild = UsuarioId(uuid4()), UsuarioId(uuid4()), uuid4()
    suffix = uuid4().hex[:7]
    async with AsyncSession(engine) as session, session.begin():
        for user_id, channel, number in (
            (web, "web", None),
            (phone, "evolution", f"55{uuid4().int % 10**11:011d}@s.whatsapp.net"),
        ):
            await session.execute(
                text(
                    "INSERT INTO usuarios (id, canal, telefone, status, horario_checkin, "
                    "consentiu_em, criado_em) "
                    "VALUES (:id, :channel, :number, 'ativo', :checkin, :now, :now)"
                ),
                {
                    "id": user_id,
                    "channel": channel,
                    "number": number,
                    "checkin": time(8),
                    "now": NOW,
                },
            )
        await session.execute(
            text(
                "INSERT INTO turmas (id, inicio, vagas, limite_onboarding_dia) "
                "VALUES (:id, :start, 10, 10)"
            ),
            {"id": CLASS_ID, "start": date(2027, 1, 2)},
        )
        await session.execute(
            text(
                "INSERT INTO guildas (id, nome, codigo, token, criada_em) "
                "VALUES (:id, 'Firmes', :code, :token, :now)"
            ),
            {"id": guild, "code": f"T{suffix}", "token": f"t-{guild}", "now": NOW},
        )
        for user_id in (web, phone):
            await session.execute(
                text(
                    "INSERT INTO inscricoes_turma (turma_id, usuario_id, inscrito_em) "
                    "VALUES (:class_id, :user, :now)"
                ),
                {"class_id": CLASS_ID, "user": user_id, "now": NOW},
            )
            await session.execute(
                text(
                    "INSERT INTO membros (guilda_id, usuario_id, entrou_em) "
                    "VALUES (:guild, :user, :now)"
                ),
                {"guild": guild, "user": user_id, "now": NOW},
            )
    yield Accounts(engine, web, phone)
    async with AsyncSession(engine) as session, session.begin():
        for statement in (
            "DELETE FROM membros WHERE guilda_id = :guild",
            "DELETE FROM guildas WHERE id = :guild",
            "DELETE FROM inscricoes_turma WHERE turma_id = :class_id",
            "DELETE FROM turmas WHERE id = :class_id",
            "DELETE FROM usuarios WHERE id IN (:web, :phone)",
        ):
            await session.execute(
                text(statement),
                {"guild": guild, "class_id": CLASS_ID, "web": web, "phone": phone},
            )
    await engine.dispose()


async def test_day_closing_skips_account_without_phone(accounts: Accounts) -> None:
    listed = {p.id for p in await ParticipantesSQL(accounts.engine).listar_ativos()}
    assert accounts.phone in listed
    assert accounts.web not in listed


async def test_checkin_skips_account_without_phone(accounts: Accounts) -> None:
    listed = {p.id for p in await ConvidadosSQL(accounts.engine).listar_ativos()}
    assert accounts.phone in listed
    assert accounts.web not in listed


async def test_guild_listing_skips_account_without_phone(accounts: Accounts) -> None:
    listed = {p.id for p in await GuildMembersSQL(accounts.engine).listar_ativos()}
    assert accounts.phone in listed
    assert accounts.web not in listed


async def test_card_listing_skips_account_without_phone(accounts: Accounts) -> None:
    listed = {p.id for p in await EnrolledSQL(accounts.engine, CLASS_ID).listar_ativos()}
    assert accounts.phone in listed
    assert accounts.web not in listed


async def test_identity_by_id_ignores_account_without_phone(accounts: Accounts) -> None:
    async with AsyncSession(accounts.engine) as session:
        identity = IdentidadeSQL(session)
        assert await identity.por_id(accounts.web) is None
        assert await identity.por_id(accounts.phone) is not None
