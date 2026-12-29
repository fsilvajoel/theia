"""Devolve à fila a mensagem gravada que ficou sem job.

O webhook grava a pendente e só depois enfileira: se a fila falha ou o processo
cai entre os dois, nada mais a leria e o expurgo de 24 h a apagaria. A cada
minuto esta rodada procura a pendente sem job nenhum, em qualquer estado, e a
enfileira com as mesmas chaves do webhook. Job falho ou cancelado conta como
job: reprocessar o que já começou poderia repetir efeitos.

Depende de o worker guardar os jobs terminados (``delete_jobs="never"``, o
padrão do Procrastinate): a pendente de job falho continua na tabela. Eles só
saem dias depois, quando a pendente já venceu (``queue_cleanup``).
"""

from collections.abc import Sequence
from dataclasses import dataclass
from datetime import timedelta
from typing import Final, Protocol

import structlog
from procrastinate import App
from sqlalchemy import text
from sqlalchemy.ext.asyncio import AsyncEngine

from tehia.shared.portas.fila import (
    TAREFA_MENSAGEM_RECEBIDA,
    FilaPort,
    chave_lock_conversa,
    chave_unica_mensagem,
)
from tehia.shared.resultado import Err

from .periodic import register_periodic

TASK_NAME: Final = "requeue_orphan_messages"
CRON: Final = "* * * * *"
# Mais nova que isto, o webhook ainda pode estar enfileirando (o pool espera até 30 s).
MIN_AGE: Final = timedelta(seconds=60)
# Mais velha que isto, a resposta chegaria fora de contexto (um "sim", um "amanhã").
MAX_AGE: Final = timedelta(minutes=30)

_log = structlog.get_logger()

_ORPHANS: Final = text(
    """
    SELECT p.canal, p.id_externo, p.remetente,
           p.recebida_em < now() - make_interval(secs => :max_age) AS stale
      FROM mensagens_pendentes p
     WHERE p.canal = 'evolution'
       AND p.recebida_em < now() - make_interval(secs => :min_age)
       AND NOT EXISTS (
               SELECT 1 FROM procrastinate_jobs j
                WHERE j.queueing_lock = p.canal || ':' || p.id_externo
           )
     ORDER BY p.recebida_em
    """
)


@dataclass(frozen=True, slots=True)
class OrphanMessage:
    channel: str
    message_id: str
    sender: str
    stale: bool


class OrphanStore(Protocol):
    async def orphans(self) -> Sequence[OrphanMessage]:
        """Pendentes sem job com mais de ``MIN_AGE``, na ordem de chegada."""
        ...


class SqlOrphanStore(OrphanStore):
    def __init__(self, engine: AsyncEngine) -> None:
        self._engine = engine

    async def orphans(self) -> Sequence[OrphanMessage]:
        async with self._engine.connect() as connection:
            rows = await connection.execute(
                _ORPHANS,
                {"min_age": MIN_AGE.total_seconds(), "max_age": MAX_AGE.total_seconds()},
            )
            return [
                OrphanMessage(
                    channel=str(row.canal),
                    message_id=str(row.id_externo),
                    sender=str(row.remetente),
                    stale=bool(row.stale),
                )
                for row in rows
            ]


@dataclass(frozen=True, slots=True)
class OrphanSweep:
    store: OrphanStore
    queue: FilaPort

    async def run(self) -> None:
        """Para na primeira falha da fila, para não passar a frente de quem chegou antes."""
        stale = 0
        for message in await self.store.orphans():
            if message.stale:
                stale += 1
                continue
            result = await self.queue.enfileirar(
                TAREFA_MENSAGEM_RECEBIDA,
                {"mensagem_id": message.message_id},
                queueing_lock=chave_unica_mensagem(message.channel, message.message_id),
                lock=chave_lock_conversa(message.channel, message.sender),
            )
            if isinstance(result, Err):
                if result.erro.codigo == "fila.ja_enfileirado":
                    continue
                raise RuntimeError(f"{TASK_NAME}: {result.erro.codigo}")
            _log.warning("mensagem.reenfileirada", id_externo=message.message_id)
        if stale:
            _log.error("mensagem.sem_job_vencida", quantidade=stale)


def register_orphan_sweep(app: App, sweep: OrphanSweep, cron: str = CRON) -> None:
    async def requeue_orphan_messages(timestamp: int) -> None:
        await sweep.run()

    register_periodic(app, cron, TASK_NAME, requeue_orphan_messages)
