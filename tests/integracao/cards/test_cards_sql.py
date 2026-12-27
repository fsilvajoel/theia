"""7.2: números do card no Postgres, reserva do envio, totais da semana e APAGAR."""

import os
from collections.abc import AsyncIterator
from datetime import UTC, date, datetime, timedelta
from uuid import uuid4

import pytest
from sqlalchemy import text
from sqlalchemy.ext.asyncio import AsyncSession, async_sessionmaker

from tehia.adaptadores.banco.sessao import criar_engine
from tehia.apps.worker.cards import WeekTotals
from tehia.apps.worker.cards_sql import CardSourceSQL
from tehia.modulos.cards.dominio.numbers import CardNumbers
from tehia.modulos.cards.infra.exclusao import ApagadorCardsSQL
from tehia.modulos.cards.infra.repositorio import SqlCardRepository
from tehia.settings import Settings
from tehia.shared.ids import UsuarioId
from tehia.shared.portas.exclusao import TitularDados

pytestmark = pytest.mark.integracao

NOW = datetime(2027, 1, 9, 2, 55, tzinfo=UTC)


@pytest.fixture
async def session() -> AsyncIterator[AsyncSession]:
    """Nada é commitado: a transação é desfeita no fim."""
    url = os.environ.get(
        "TEHIA_TEST_DATABASE_URL", "postgresql+psycopg://tehia:tehia@localhost:5433/tehia"
    )
    engine = criar_engine(
        Settings(DATABASE_URL=url, EVOLUTION_API_KEY="x", WEBHOOK_APIKEY="x", CHAVE_MESTRA="x")
    )
    factory = async_sessionmaker(engine, class_=AsyncSession, expire_on_commit=False)
    async with factory() as opened:
        yield opened
        await opened.rollback()
    await engine.dispose()


async def test_um_card_por_pessoa_reserva_e_apaga(session: AsyncSession) -> None:
    repository = SqlCardRepository(session)
    user_id = UsuarioId(uuid4())
    numbers = CardNumbers(7, 2, 1, 3)

    assert await repository.get(user_id, 7) is None
    await repository.save(user_id, numbers, NOW)
    await repository.save(user_id, CardNumbers(7, 9, 9, 9), NOW)
    assert await repository.get(user_id, 7) == numbers

    assert await repository.reserve_send(user_id, 7, NOW)
    assert not await repository.reserve_send(user_id, 7, NOW)
    await repository.release_send(user_id, 7)
    assert await repository.reserve_send(user_id, 7, NOW)

    await ApagadorCardsSQL(session).apagar(
        TitularDados(usuario_id=user_id, canal="evolution", telefone="x")
    )
    assert await repository.get(user_id, 7) is None
    assert await repository.get(user_id, 21) is None


async def test_totais_da_semana_e_bloqueio_ativo(session: AsyncSession) -> None:
    user_id = UsuarioId(uuid4())
    for day in ("2027-01-01", "2027-01-02", "2027-01-08"):
        await session.execute(
            text(
                "INSERT INTO pontos_eventos (id, usuario_id, tarefa_id, pontos, dia_local) "
                "VALUES (:id, :u, :t, 3, :d)"
            ),
            {"id": uuid4(), "u": user_id, "t": uuid4(), "d": day},
        )
    await session.execute(
        text("INSERT INTO dias (usuario_id, dia_local, na_meta) VALUES (:u, '2027-01-08', true)"),
        {"u": user_id},
    )
    source = CardSourceSQL(session)

    totals = await source.totals(user_id, date(2027, 1, 2), date(2027, 1, 8))

    assert totals == WeekTotals(tasks_done=2, days_on_goal=1, best_streak=0)
    assert not await source.lock_active(user_id)


async def test_reserva_por_dia_de_desafio(session: AsyncSession) -> None:
    """Reserva e liberação funcionam por dia do desafio (7 e 21, independentes)."""
    repository = SqlCardRepository(session)
    user_id = UsuarioId(uuid4())
    numeros_7 = CardNumbers(7, 10, 5, 3)
    numeros_21 = CardNumbers(21, 50, 15, 7)

    await repository.save(user_id, numeros_7, NOW)
    await repository.save(user_id, numeros_21, NOW)

    # Reserva dia 7
    assert await repository.reserve_send(user_id, 7, NOW)
    assert not await repository.reserve_send(user_id, 7, NOW)  # já reservado

    # Reserva dia 21 (independente)
    assert await repository.reserve_send(user_id, 21, NOW)
    assert not await repository.reserve_send(user_id, 21, NOW)  # já reservado

    # Libera dia 7
    await repository.release_send(user_id, 7)
    assert await repository.reserve_send(user_id, 7, NOW)  # pode reservar de novo

    # Dia 21 continua reservado
    assert not await repository.reserve_send(user_id, 21, NOW)


async def test_totais_dia_21_cobrem_vinte_e_um_dias(session: AsyncSession) -> None:
    """Totais do dia 21 cobrem dias 1 a 21 (início do desafio em 2027-01-02)."""
    user_id = UsuarioId(uuid4())
    for day in range(1, 22):  # dias 1 a 21 do desafio
        day_date = date(2027, 1, 2) + timedelta(days=day - 1)  # desafio começa em 02/01
        await session.execute(
            text(
                "INSERT INTO pontos_eventos (id, usuario_id, tarefa_id, pontos, dia_local) "
                "VALUES (:id, :u, :t, 3, :d)"
            ),
            {"id": uuid4(), "u": user_id, "t": uuid4(), "d": day_date.isoformat()},
        )
    # Dias na meta
    for day in [1, 5, 10, 15, 21]:
        day_date = date(2027, 1, 2) + timedelta(days=day - 1)
        await session.execute(
            text("INSERT INTO dias (usuario_id, dia_local, na_meta) VALUES (:u, :d, true)"),
            {"u": user_id, "d": day_date.isoformat()},
        )
    source = CardSourceSQL(session)

    totals = await source.totals(user_id, date(2027, 1, 2), date(2027, 1, 22))

    assert totals == WeekTotals(tasks_done=21, days_on_goal=5, best_streak=0)
