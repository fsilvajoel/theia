"""Apaga os jobs terminados antigos (eventos em cascata) e as mensagens vencidas.

Só o Procrastinate apaga (``delete_old_jobs``): conta a idade pelo evento mais
recente e nunca toca em job ``todo`` ou ``doing``.

A rodada de órfãs (``orphan_messages``) trata como órfã a pendente sem job.
Por isso a retenção é muito maior que as 24 h de vida da pendente, e o expurgo
dela roda antes, aqui mesmo. É o único expurgo das mensagens (dedupe de 7 dias e
pendente de 24 h): o webhook não apaga nada, para não gastar idas ao banco.
"""

from typing import Final

from procrastinate import App
from sqlalchemy.ext.asyncio import AsyncEngine

from tehia.adaptadores.banco.mensagens_recebidas import purge_expired_messages

from .periodic import register_periodic

TASK_NAME: Final = "clean_old_jobs"
CRON: Final = "23 * * * *"
# Concluídos e cancelados.
DONE_RETENTION_HOURS: Final = 7 * 24
# Falhos e abortados ficam mais, para investigar.
FAILED_RETENTION_HOURS: Final = 30 * 24


def register_queue_cleanup(app: App, engine: AsyncEngine, cron: str = CRON) -> None:
    async def clean_old_jobs(timestamp: int) -> None:
        async with engine.begin() as connection:
            await purge_expired_messages(connection)
        await app.job_manager.delete_old_jobs(nb_hours=DONE_RETENTION_HOURS, include_cancelled=True)
        await app.job_manager.delete_old_jobs(
            nb_hours=FAILED_RETENTION_HOURS, include_failed=True, include_aborted=True
        )

    register_periodic(app, cron, TASK_NAME, clean_old_jobs)
