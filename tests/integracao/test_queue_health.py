"""Conferência da fila do Procrastinate em Postgres real; nada é gravado (rollback)."""

from collections.abc import AsyncIterator

import pytest
from sqlalchemy import text
from sqlalchemy.ext.asyncio import AsyncConnection, create_async_engine

from tehia.adaptadores.banco.queue_health import queue_has_problem

_URL = "postgresql+psycopg://tehia:tehia@localhost:5433/tehia"

pytestmark = [pytest.mark.integracao, pytest.mark.asyncio]


@pytest.fixture
async def connection() -> AsyncIterator[AsyncConnection]:
    engine = create_async_engine(_URL)
    async with engine.connect() as opened:
        await opened.execute(text("DELETE FROM procrastinate_jobs"))
        yield opened
        await opened.rollback()
    await engine.dispose()


async def _job(
    connection: AsyncConnection,
    *path: str,
    due_minutes_ago: int | None = None,
    events_minutes_ago: int = 0,
) -> None:
    """Cria um job ``todo``, percorre os estados e envelhece os eventos."""
    job_id = await connection.scalar(
        text(
            "INSERT INTO procrastinate_jobs (queue_name, task_name, scheduled_at) "
            "VALUES ('default', 'teste', now() - make_interval(mins => CAST(:due AS integer))) "
            "RETURNING id"
        ),
        {"due": due_minutes_ago},
    )
    for status in path:
        await connection.execute(
            text(
                "UPDATE procrastinate_jobs SET status = CAST(:status AS procrastinate_job_status) "
                "WHERE id = :id"
            ),
            {"status": status, "id": job_id},
        )
    await connection.execute(
        text(
            "UPDATE procrastinate_events SET at = now() - make_interval(mins => :ago) "
            "WHERE job_id = :id"
        ),
        {"ago": events_minutes_ago, "id": job_id},
    )


async def test_empty_queue_is_healthy(connection: AsyncConnection) -> None:
    assert await queue_has_problem(connection) is False


@pytest.mark.parametrize(("minutes", "problem"), [(4, False), (6, True)])
async def test_overdue_scheduled_job(
    connection: AsyncConnection, minutes: int, problem: bool
) -> None:
    await _job(connection, due_minutes_ago=minutes)
    assert await queue_has_problem(connection) is problem


@pytest.mark.parametrize(("minutes", "problem"), [(4, False), (6, True)])
async def test_immediate_job_is_due_when_deferred(
    connection: AsyncConnection, minutes: int, problem: bool
) -> None:
    await _job(connection, events_minutes_ago=minutes)
    assert await queue_has_problem(connection) is problem


async def test_future_cancelled_and_finished_jobs_are_healthy(
    connection: AsyncConnection,
) -> None:
    await _job(connection, due_minutes_ago=-60, events_minutes_ago=120)
    await _job(connection, "cancelled", due_minutes_ago=60, events_minutes_ago=60)
    await _job(connection, "doing", "succeeded", due_minutes_ago=60, events_minutes_ago=60)
    assert await queue_has_problem(connection) is False


@pytest.mark.parametrize(("minutes", "problem"), [(9, False), (11, True)])
async def test_stuck_job(connection: AsyncConnection, minutes: int, problem: bool) -> None:
    await _job(connection, "doing", events_minutes_ago=minutes)
    assert await queue_has_problem(connection) is problem


@pytest.mark.parametrize(("minutes", "problem"), [(59, True), (61, False)])
async def test_recent_failure(connection: AsyncConnection, minutes: int, problem: bool) -> None:
    await _job(connection, "doing", "failed", events_minutes_ago=minutes)
    assert await queue_has_problem(connection) is problem
