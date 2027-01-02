"""Queda de banco não derruba o worker; conexões são conferidas e recicladas."""

import asyncio
from collections.abc import Iterable

import psycopg
import pytest
from procrastinate import App, PsycopgConnector
from procrastinate.connector import Notify
from procrastinate.exceptions import ConnectorException
from procrastinate.testing import InMemoryConnector

from tehia.adaptadores.banco.sessao import (
    CONNECTION_PARAMS,
    criar_engine,
    criar_engine_sincrono,
)
from tehia.adaptadores.procrastinate.app import criar_app
from tehia.adaptadores.procrastinate.resilience import (
    ResilientJobManager,
    backoff_delays,
    is_transient,
)
from tehia.apps.worker.periodic import register_periodic
from tehia.settings import Settings


def _settings() -> Settings:
    return Settings.model_validate(
        {
            "DATABASE_URL": "postgresql+psycopg://u:p@localhost:1/x",
            "EVOLUTION_API_KEY": "k",
            "WEBHOOK_APIKEY": "w",
            "CHAVE_MESTRA": "c",
        }
    )


def _wrapped(cause: Exception) -> ConnectorException:
    error = ConnectorException()
    error.__cause__ = cause
    return error


class FlakyConnector(InMemoryConnector):
    """Banco em memória que pode "cair": enquanto ``down``, toda consulta falha."""

    def __init__(self) -> None:
        super().__init__()
        self.down = False
        self.failures = 0
        self.listens = 0

    def _check(self) -> None:
        if self.down:
            self.failures += 1
            raise _wrapped(psycopg.OperationalError("conexao fechada pelo servidor"))

    async def execute_query_async(self, query: str, **arguments: object) -> None:
        self._check()
        await super().execute_query_async(query, **arguments)

    async def execute_query_one_async(self, query: str, **arguments: object) -> dict[str, object]:
        self._check()
        row: dict[str, object] = await super().execute_query_one_async(query, **arguments)
        return row

    async def execute_query_all_async(
        self, query: str, **arguments: object
    ) -> list[dict[str, object]]:
        self._check()
        rows: list[dict[str, object]] = await super().execute_query_all_async(query, **arguments)
        return rows

    async def listen_notify(self, on_notification: Notify, channels: Iterable[str]) -> None:
        self.listens += 1
        self._check()
        await super().listen_notify(on_notification, channels)
        # Como o conector real: só volta cancelado ou com o banco fora.
        while not self.down:  # noqa: ASYNC110
            await asyncio.sleep(0.01)
        self._check()


async def _no_wait(seconds: float) -> None:
    await asyncio.sleep(0.01)


async def _run_through_outage(resilient: bool) -> tuple[bool, list[int], FlakyConnector]:
    connector = FlakyConnector()
    app = App(connector=connector)
    if resilient:
        manager = ResilientJobManager(connector)
        manager.sleep = _no_wait
        app.job_manager = manager
    done: list[int] = []

    @app.task(name="record")
    async def record(value: int) -> None:
        done.append(value)

    async def tick(timestamp: int) -> None:
        return None

    register_periodic(app, "* * * * * *", "tick", tick)

    async with app.open_async():
        worker = asyncio.create_task(
            app.run_worker_async(
                install_signal_handlers=False,
                fetch_job_polling_interval=0.02,
                update_heartbeat_interval=0.02,
                abort_job_polling_interval=0.02,
            )
        )
        await asyncio.sleep(0.2)
        connector.down = True
        # Mais de um segundo: o agendador periódico precisa esbarrar na queda.
        await asyncio.sleep(1.3)
        connector.down = False
        alive = not worker.done()
        if alive:
            await record.defer_async(value=7)
            async with asyncio.timeout(5):
                while not done:  # noqa: ASYNC110
                    await asyncio.sleep(0.02)
        worker.cancel()
        await asyncio.gather(worker, return_exceptions=True)
    return alive, done, connector


async def test_library_job_manager_dies_on_outage() -> None:
    alive, _, _ = await _run_through_outage(resilient=False)
    assert not alive


async def test_worker_survives_outage_and_processes_afterwards() -> None:
    alive, done, connector = await _run_through_outage(resilient=True)
    assert alive
    assert done == [7]
    assert connector.failures > 0
    assert connector.listens >= 2  # a escuta de avisos voltou


def test_only_connection_failures_are_transient() -> None:
    assert is_transient(_wrapped(psycopg.OperationalError()))
    assert is_transient(_wrapped(psycopg.errors.QueryCanceled()))
    assert is_transient(psycopg.OperationalError())
    assert not is_transient(_wrapped(psycopg.errors.ForeignKeyViolation()))
    assert not is_transient(ConnectorException())


def test_backoff_doubles_up_to_the_cap() -> None:
    delays = backoff_delays()
    assert [next(delays) for _ in range(7)] == [1.0, 2.0, 4.0, 8.0, 16.0, 30.0, 30.0]


async def test_non_transient_error_is_not_swallowed() -> None:
    class Broken(FlakyConnector):
        async def execute_query_async(self, query: str, **arguments: object) -> None:
            raise _wrapped(psycopg.errors.ForeignKeyViolation())

    with pytest.raises(ConnectorException):
        await ResilientJobManager(Broken()).update_heartbeat(1)


async def test_startup_retries_are_bounded() -> None:
    connector = FlakyConnector()
    connector.down = True
    manager = ResilientJobManager(connector)
    manager.sleep = _no_wait
    with pytest.raises(ConnectorException):
        await manager.register_worker()
    assert connector.failures == 6


def test_engines_ping_recycle_and_keep_alive() -> None:
    settings = _settings()
    for pool in (criar_engine(settings).pool, criar_engine_sincrono(settings).pool):
        assert pool._pre_ping
        assert pool._recycle == 300
    assert CONNECTION_PARAMS["keepalives"] == 1
    # Parâmetros de startup (``options``) o pooler pode recusar.
    assert "options" not in CONNECTION_PARAMS
    assert "prepare_threshold" not in CONNECTION_PARAMS


async def test_worker_pool_checks_recycles_and_keeps_alive() -> None:
    app = criar_app(_settings())
    assert isinstance(app.job_manager, ResilientJobManager)
    connector = app.connector
    assert isinstance(connector, PsycopgConnector)
    pool = await connector._create_pool(connector._pool_args)
    assert pool._check is not None
    assert pool.max_lifetime == 600
    assert pool.max_idle == 300
    assert pool.kwargs == CONNECTION_PARAMS
