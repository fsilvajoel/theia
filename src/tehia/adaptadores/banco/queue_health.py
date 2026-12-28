"""Saúde da fila do Procrastinate (somente leitura, sem carregar ``args``)."""

from typing import Final

from sqlalchemy import text
from sqlalchemy.ext.asyncio import AsyncConnection, AsyncEngine

# Lembrete é um job como os outros: vencido em ``todo`` entra na mesma regra.
# Sem ``scheduled_at``, o job vence quando foi enfileirado (evento mais recente).
_HAS_PROBLEM: Final = text(
    """
    SELECT EXISTS (
        SELECT 1 FROM procrastinate_jobs j
         WHERE j.status = 'todo'
           AND COALESCE(
                   j.scheduled_at,
                   (SELECT max(e.at) FROM procrastinate_events e WHERE e.job_id = j.id)
               ) < now() - interval '5 minutes'
    ) OR EXISTS (
        SELECT 1 FROM procrastinate_jobs j
         WHERE j.status = 'doing'
           AND (SELECT max(e.at) FROM procrastinate_events e
                 WHERE e.job_id = j.id AND e.type = 'started') < now() - interval '10 minutes'
    ) OR EXISTS (
        SELECT 1 FROM procrastinate_events e
          JOIN procrastinate_jobs j ON j.id = e.job_id
         WHERE j.status = 'failed' AND e.type = 'failed' AND e.at > now() - interval '1 hour'
    )
    """
)


async def queue_has_problem(connection: AsyncConnection) -> bool:
    """Job vencido há mais de 5 min, em execução há mais de 10 ou com falha na última hora."""
    return bool(await connection.scalar(_HAS_PROBLEM))


class QueueHealthSQL:
    def __init__(self, engine: AsyncEngine) -> None:
        self._engine = engine

    async def is_healthy(self) -> bool:
        async with self._engine.connect() as connection:
            return not await queue_has_problem(connection)
