"""A fila abre um pool pequeno uma vez por processo e se recupera de falha ao abrir."""

import asyncio
from datetime import UTC, datetime

import pytest
from procrastinate import App, PsycopgConnector
from procrastinate.testing import InMemoryConnector
from psycopg import AsyncConnection
from psycopg.rows import TupleRow
from psycopg_pool import AsyncConnectionPool, PoolTimeout

from tehia.adaptadores.procrastinate.app import criar_app
from tehia.adaptadores.procrastinate.fila import FilaProcrastinate
from tehia.apps.worker.composicao import criar_compartilhadas, criar_worker
from tehia.settings import Settings
from tehia.shared.resultado import Err, Ok

WHEN = datetime(2030, 1, 1, tzinfo=UTC)


def _settings() -> Settings:
    return Settings(
        DATABASE_URL="postgresql+psycopg://localhost:1/tehia",
        EVOLUTION_API_KEY="x",
        WEBHOOK_APIKEY="x",
        CHAVE_MESTRA="x",
    )


class CountingConnector(InMemoryConnector):
    def __init__(self) -> None:
        super().__init__()
        self.opened = 0
        self.closed = 0

    async def open_async(self, pool: object | None = None) -> None:
        await asyncio.sleep(0)
        self.opened += 1

    async def close_async(self) -> None:
        self.closed += 1


class FlakyPool(AsyncConnectionPool[AsyncConnection[TupleRow]]):
    """Pool que não abre enquanto ``failing`` for verdadeiro."""

    def __init__(self, failing: list[bool]) -> None:
        # Sem ``super().__init__``: nenhuma conexão de verdade é criada.
        self._failing = failing
        self.discarded = False

    async def open(self, wait: bool = False, timeout: float = 30.0) -> None:  # noqa: ASYNC109
        if self._failing[0]:
            raise PoolTimeout("sem conexao")

    async def close(self, timeout: float = 5.0) -> None:  # noqa: ASYNC109
        self.discarded = True


async def test_queue_opens_once_and_closes_only_on_shutdown() -> None:
    connector = CountingConnector()
    queue = FilaProcrastinate(_settings(), App(connector=connector))

    results = await asyncio.gather(
        *(queue.enfileirar("tarefa", {"n": n}) for n in range(5)),
        queue.agendar("chave", WHEN, "tarefa", {}),
    )
    assert isinstance(await queue.cancelar("chave"), Ok)

    assert all(isinstance(result, Ok) for result in results)
    assert (connector.opened, connector.closed) == (1, 0)

    await queue.fechar()
    await queue.fechar()

    assert connector.closed == 1


@pytest.mark.parametrize("operation", ["enfileirar", "agendar", "cancelar"])
async def test_failed_open_is_discarded_and_the_next_call_tries_again(operation: str) -> None:
    failing = [True]
    pools: list[FlakyPool] = []

    def factory(**_: object) -> FlakyPool:
        pools.append(FlakyPool(failing))
        return pools[-1]

    queue = FilaProcrastinate(_settings(), App(connector=PsycopgConnector(pool_factory=factory)))

    async def call() -> object:
        if operation == "enfileirar":
            return await queue.enfileirar("tarefa", {})
        if operation == "agendar":
            return await queue.agendar("chave", WHEN, "tarefa", {})
        return await queue.cancelar("chave")

    first = await call()
    second = await call()

    assert isinstance(first, Err)
    assert isinstance(second, Err)
    expected = "cancelar" if operation == "cancelar" else "enfileirar"
    assert first.erro.codigo == f"fila.falha_{expected}"
    assert [pool.discarded for pool in pools] == [True, True]


def test_queue_pool_holds_a_single_connection() -> None:
    queue = FilaProcrastinate(_settings())
    connector = queue._app.connector  # noqa: SLF001
    assert isinstance(connector, PsycopgConnector)
    assert connector._pool_args["min_size"] == 1  # noqa: SLF001
    assert connector._pool_args["max_size"] == 1  # noqa: SLF001


def test_worker_app_pool_is_small() -> None:
    connector = criar_app(_settings()).connector
    assert isinstance(connector, PsycopgConnector)
    assert connector._pool_args["min_size"] == 1  # noqa: SLF001
    assert connector._pool_args["max_size"] == 3  # noqa: SLF001


async def test_queue_can_share_the_worker_app() -> None:
    connector = CountingConnector()
    queue = FilaProcrastinate(_settings())
    queue.usar_app(App(connector=connector))

    assert isinstance(await queue.enfileirar("tarefa", {}), Ok)
    assert connector.opened == 1
    with pytest.raises(RuntimeError):
        queue.usar_app(App(connector=connector))


@pytest.mark.parametrize("injected", [False, True])
def test_worker_shares_its_pool_only_with_the_queue_it_creates(
    monkeypatch: pytest.MonkeyPatch, injected: bool
) -> None:
    shared: list[App] = []
    monkeypatch.setattr(FilaProcrastinate, "usar_app", lambda _, app: shared.append(app))
    settings = _settings()

    parts = criar_compartilhadas(settings) if injected else None
    app = criar_worker(settings, compartilhadas=parts)

    assert shared == ([] if injected else [app])
