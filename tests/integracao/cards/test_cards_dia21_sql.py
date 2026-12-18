"""Testes de integração para o card do dia 21 no Postgres."""

import os
from collections.abc import AsyncGenerator
from datetime import UTC, date, datetime, timedelta
from uuid import uuid4

import pytest
from sqlalchemy import text
from sqlalchemy.ext.asyncio import AsyncSession, async_sessionmaker

from tehia.adaptadores.banco.sessao import criar_engine
from tehia.apps.worker.cards import WeekTotals
from tehia.apps.worker.cards_sql import CardSourceSQL
from tehia.modulos.cards.dominio.numbers import CardNumbers
from tehia.modulos.cards.infra.repositorio import SqlCardRepository
from tehia.settings import Settings
from tehia.shared.ids import UsuarioId

pytestmark = pytest.mark.integracao

NOW = datetime(2027, 1, 23, 2, 55, tzinfo=UTC)


@pytest.fixture
async def session() -> AsyncGenerator[AsyncSession]:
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


async def test_two_cards_per_person_day_seven_and_day_twentyone(session: AsyncSession) -> None:
    """Uma pessoa pode ter card do dia 7 e card do dia 21."""
    repository = SqlCardRepository(session)
    user_id = UsuarioId(uuid4())

    # Card do dia 7
    numbers7 = CardNumbers(7, 10, 5, 3)
    await repository.save(user_id, numbers7, NOW)
    assert await repository.get(user_id, 7) == numbers7
    assert await repository.get(user_id, 21) is None

    # Card do dia 21
    numbers21 = CardNumbers(21, 50, 15, 7)
    await repository.save(user_id, numbers21, NOW)
    assert await repository.get(user_id, 7) == numbers7
    assert await repository.get(user_id, 21) == numbers21

    # get_latest retorna o mais recente (dia 21)
    latest = await repository.get_latest(user_id)
    assert latest == numbers21


async def test_reserve_and_release_by_challenge_day(session: AsyncSession) -> None:
    """Reserva e liberação funcionam por challenge_day."""
    repository = SqlCardRepository(session)
    user_id = UsuarioId(uuid4())
    numbers7 = CardNumbers(7, 10, 5, 3)
    numbers21 = CardNumbers(21, 50, 15, 7)

    await repository.save(user_id, numbers7, NOW)
    await repository.save(user_id, numbers21, NOW)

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


async def test_week_totals_day_twentyone_covers_all_days(session: AsyncSession) -> None:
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


async def test_delete_removes_both_cards(session: AsyncSession) -> None:
    """APAGAR remove ambos os cards da pessoa."""
    from tehia.modulos.cards.infra.exclusao import ApagadorCardsSQL
    from tehia.shared.portas.exclusao import TitularDados

    repository = SqlCardRepository(session)
    user_id = UsuarioId(uuid4())

    await repository.save(user_id, CardNumbers(7, 10, 5, 3), NOW)
    await repository.save(user_id, CardNumbers(21, 50, 15, 7), NOW)

    assert await repository.get(user_id, 7) is not None
    assert await repository.get(user_id, 21) is not None

    await ApagadorCardsSQL(session).apagar(
        TitularDados(usuario_id=user_id, canal="evolution", telefone="x")
    )

    assert await repository.get(user_id, 7) is None
    assert await repository.get(user_id, 21) is None
