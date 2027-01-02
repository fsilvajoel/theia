"""Worker que sobrevive a queda de banco.

No Procrastinate, uma exceção no heartbeat, no agendador periódico, na escuta de avisos ou
na busca de job derruba o worker inteiro. Aqui as falhas passageiras de conexão são
toleradas dentro do processo; qualquer outro erro continua subindo.
"""

import asyncio
import datetime
import logging
from collections.abc import Awaitable, Callable, Iterable, Iterator
from itertools import islice
from typing import TypeVar

import psycopg

from procrastinate.exceptions import ConnectorException
from procrastinate.jobs import Job, Status
from procrastinate.manager import JobManager, NotificationCallback

logger = logging.getLogger(__name__)

_MAX_DELAY_SECONDS = 30.0
# Fecho e reagendamento de job: cerca de 2 minutos de espera, além do tempo das tentativas.
_JOB_STATUS_RETRIES = 8
_STARTUP_RETRIES = 5
# Escuta que durou isto é considerada saudável: a espera volta ao começo.
_HEALTHY_LISTEN_SECONDS = 60.0

Result = TypeVar("Result")


def is_transient(error: BaseException) -> bool:
    """Conexão perdida, pool esgotado ou tempo estourado (tudo ``OperationalError``)."""
    cause = error.__cause__ if isinstance(error, ConnectorException) else error
    return isinstance(cause, psycopg.OperationalError)


def backoff_delays() -> Iterator[float]:
    delay = 1.0
    while True:
        yield delay
        delay = min(delay * 2, _MAX_DELAY_SECONDS)


def _log_failure(operation: str, error: BaseException) -> None:
    # Só o tipo: a mensagem do driver pode trazer o endereço do banco.
    cause = error.__cause__ or error
    logger.warning("banco indisponivel em %s (%s)", operation, type(cause).__name__)


class ResilientJobManager(JobManager):
    """``JobManager`` que tolera queda de banco nas operações do laço do worker.

    Enfileirar, cancelar e listar jobs ficam como na biblioteca: quem chama trata o erro.
    """

    sleep: Callable[[float], Awaitable[None]] = staticmethod(asyncio.sleep)

    async def _retry(
        self,
        name: str,
        operation: Callable[[], Awaitable[Result]],
        retries: int | None,
    ) -> Result:
        """Repete em falha passageira; ``retries=None`` insiste até o banco voltar."""
        delays: Iterator[float] = backoff_delays()
        if retries is not None:
            delays = islice(delays, retries)
        while True:
            try:
                return await operation()
            except ConnectorException as error:
                delay = next(delays, None)
                if delay is None or not is_transient(error):
                    raise
                _log_failure(name, error)
                await self.sleep(delay)

    async def fetch_job(self, queues: Iterable[str] | None, worker_id: int) -> Job | None:
        # Sem repetir: o worker busca de novo no próximo ciclo.
        try:
            return await super().fetch_job(queues=queues, worker_id=worker_id)
        except ConnectorException as error:
            if not is_transient(error):
                raise
            _log_failure("fetch_job", error)
            return None

    async def update_heartbeat(self, worker_id: int) -> None:
        # Sem repetir: o próximo batimento vem em seguida.
        try:
            await super().update_heartbeat(worker_id)
        except ConnectorException as error:
            if not is_transient(error):
                raise
            _log_failure("update_heartbeat", error)

    async def unregister_worker(self, worker_id: int) -> None:
        # Na parada com o banco fora, o registro velho é podado na subida seguinte.
        try:
            await super().unregister_worker(worker_id)
        except ConnectorException as error:
            if not is_transient(error):
                raise
            _log_failure("unregister_worker", error)

    async def finish_job(self, job: Job, status: Status, delete_job: bool) -> None:
        # Desistir deixa o job em ``doing``, segurando o lock da conversa.
        finish = super().finish_job
        await self._retry(
            "finish_job",
            lambda: finish(job=job, status=status, delete_job=delete_job),
            _JOB_STATUS_RETRIES,
        )

    async def retry_job(
        self,
        job: Job,
        retry_at: datetime.datetime | None = None,
        priority: int | None = None,
        queue: str | None = None,
        lock: str | None = None,
    ) -> None:
        retry = super().retry_job
        await self._retry(
            "retry_job",
            lambda: retry(job=job, retry_at=retry_at, priority=priority, queue=queue, lock=lock),
            _JOB_STATUS_RETRIES,
        )

    async def defer_periodic_job(
        self, job: Job, periodic_id: str, defer_timestamp: int
    ) -> int | None:
        # O banco não repete o mesmo horário, então insistir não duplica.
        defer = super().defer_periodic_job
        return await self._retry(
            "defer_periodic_job",
            lambda: defer(job=job, periodic_id=periodic_id, defer_timestamp=defer_timestamp),
            None,
        )

    async def register_worker(self) -> int:
        register = super().register_worker
        return await self._retry("register_worker", register, _STARTUP_RETRIES)

    async def prune_stalled_workers(self, seconds_since_heartbeat: float) -> list[int]:
        prune = super().prune_stalled_workers
        return await self._retry(
            "prune_stalled_workers",
            lambda: prune(seconds_since_heartbeat),
            _STARTUP_RETRIES,
        )

    async def listen_for_jobs(
        self,
        *,
        on_notification: NotificationCallback,
        queues: Iterable[str] | None = None,
    ) -> None:
        # Avisos perdidos na reconexão são cobertos pela busca periódica.
        loop = asyncio.get_running_loop()
        delays = backoff_delays()
        while True:
            started = loop.time()
            try:
                await super().listen_for_jobs(on_notification=on_notification, queues=queues)
                return
            except ConnectorException as error:
                if not is_transient(error):
                    raise
                _log_failure("listen_for_jobs", error)
            if loop.time() - started >= _HEALTHY_LISTEN_SECONDS:
                delays = backoff_delays()
            await self.sleep(next(delays))
