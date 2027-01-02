"""A limpeza da fila apaga só job terminado e antigo, sem fazer mensagem voltar."""

import os
from collections.abc import AsyncIterator
from uuid import uuid4

import pytest
from fastapi.testclient import TestClient
from procrastinate import App
from sqlalchemy import text
from sqlalchemy.ext.asyncio import AsyncEngine

from tehia.adaptadores.banco.mensagens_recebidas import MensagensRecebidasRepositorio
from tehia.adaptadores.banco.sessao import criar_engine
from tehia.apps.api.composicao import criar_app
from tehia.apps.worker.composicao import criar_worker
from tehia.apps.worker.processador import ConsumidorMensagens
from tehia.settings import Settings
from tehia.shared.portas.canal import MensagemRecebida
from tehia.shared.portas.fila import ErroFila
from tests.fakes.fake_fila import FakeFila

pytestmark = [pytest.mark.integracao, pytest.mark.asyncio]

CLEANUP = "clean_old_jobs"
SWEEP = "requeue_orphan_messages"
_HOUR = 1
_DAY = 24


def _settings() -> Settings:
    return Settings(
        DATABASE_URL=os.environ.get(
            "DATABASE_URL", "postgresql+psycopg://tehia:tehia@localhost:5433/tehia"
        ),
        EVOLUTION_API_KEY="x",
        WEBHOOK_APIKEY="x",
        CHAVE_MESTRA="x",
    )


class _Delivery:
    """No lugar do motor: anota cada resposta que sairia."""

    def __init__(self) -> None:
        self.answered: list[str] = []

    async def executar(self, entrada: MensagemRecebida) -> None:
        self.answered.append(entrada.id_externo)


@pytest.fixture
async def engine() -> AsyncIterator[AsyncEngine]:
    engine = criar_engine(_settings())
    yield engine
    await engine.dispose()


async def _job(engine: AsyncEngine, queue: str, status: str, age_hours: int) -> int:
    """Job no estado pedido, com todos os eventos envelhecidos."""
    path = {"todo": [], "doing": ["doing"], "cancelled": ["cancelled"]}.get(
        status, ["doing", status]
    )
    async with engine.begin() as connection:
        job_id = await connection.scalar(
            text(
                "INSERT INTO procrastinate_jobs (queue_name, task_name) "
                "VALUES (:queue, 'teste') RETURNING id"
            ),
            {"queue": queue},
        )
        for step in path:
            await connection.execute(
                text(
                    "UPDATE procrastinate_jobs "
                    "SET status = CAST(:status AS procrastinate_job_status) WHERE id = :id"
                ),
                {"status": step, "id": job_id},
            )
    await _age_job(engine, int(job_id), age_hours)
    return int(job_id)


async def _age_job(engine: AsyncEngine, job_id: int, hours: int) -> None:
    async with engine.begin() as connection:
        await connection.execute(
            text(
                "UPDATE procrastinate_events SET at = now() - make_interval(hours => :h) "
                "WHERE job_id = :id"
            ),
            {"h": hours, "id": job_id},
        )


async def _remaining(engine: AsyncEngine, queue: str) -> set[int]:
    async with engine.connect() as connection:
        rows = await connection.execute(
            text("SELECT id FROM procrastinate_jobs WHERE queue_name = :q"), {"q": queue}
        )
        return set(rows.scalars())


async def _events(engine: AsyncEngine, *job_ids: int) -> int:
    async with engine.connect() as connection:
        return int(
            await connection.scalar(
                text("SELECT count(*) FROM procrastinate_events WHERE job_id = ANY(:ids)"),
                {"ids": list(job_ids)},
            )
            or 0
        )


async def _clean(app: App) -> None:
    await app.tasks[CLEANUP](timestamp=0)


async def test_only_old_finished_jobs_are_deleted(engine: AsyncEngine) -> None:
    queue = f"cleanup-{uuid4().hex}"
    app = criar_worker(_settings())
    old_done = 8 * _DAY
    young_done = 6 * _DAY
    old_failed = 31 * _DAY
    young_failed = 29 * _DAY
    deleted = {
        await _job(engine, queue, "succeeded", old_done),
        await _job(engine, queue, "cancelled", old_done),
        await _job(engine, queue, "failed", old_failed),
        await _job(engine, queue, "aborted", old_failed),
    }
    kept = {
        await _job(engine, queue, "succeeded", young_done),
        await _job(engine, queue, "cancelled", young_done),
        await _job(engine, queue, "failed", young_failed),
        await _job(engine, queue, "aborted", young_failed),
        # Pendente e em execução não se apagam, por mais velhos que sejam.
        await _job(engine, queue, "todo", 365 * _DAY),
        await _job(engine, queue, "doing", 365 * _DAY),
    }
    periodic = next(iter(deleted))
    try:
        async with engine.begin() as connection:
            # A rodada periódica que aponta para o job não pode travar o apagamento.
            await connection.execute(
                text(
                    "INSERT INTO procrastinate_periodic_defers "
                    "(task_name, defer_timestamp, job_id) VALUES (:t, 1, :id)"
                ),
                {"t": queue, "id": periodic},
            )
        assert await _events(engine, *deleted) > 0

        async with app.open_async():
            await _clean(app)

        assert await _remaining(engine, queue) == kept
        assert await _events(engine, *deleted) == 0
    finally:
        async with engine.begin() as connection:
            await connection.execute(
                text("DELETE FROM procrastinate_periodic_defers WHERE task_name = :t"),
                {"t": queue},
            )
            await connection.execute(
                text("DELETE FROM procrastinate_jobs WHERE queue_name = :q"), {"q": queue}
            )


def _webhook(settings: Settings, message_id: str) -> None:
    """Grava a pendente pelo webhook, sem enfileirar (o teste cria o job na própria fila)."""
    queue = FakeFila(
        enfileirar_erro=ErroFila(codigo="fila.falha_enfileirar", mensagem="falha ao enfileirar")
    )
    payload = {
        "event": "messages.upsert",
        "data": {
            "key": {
                "id": message_id,
                "remoteJid": f"55119{uuid4().int % 10**8:08d}@s.whatsapp.net",
                "fromMe": False,
            },
            "messageType": "conversation",
            "message": {"conversation": "comprar leite"},
        },
    }
    with TestClient(criar_app(settings, fila=queue)) as client:
        client.post("/webhook/evolution", json=payload, headers={"X-API-Key": "x"})


async def _count(engine: AsyncEngine, table: str, column: str, value: str) -> int:
    async with engine.connect() as connection:
        return int(
            await connection.scalar(
                text(f"SELECT count(*) FROM {table} WHERE {column} = :v"),  # noqa: S608
                {"v": value},
            )
            or 0
        )


@pytest.mark.parametrize("outcome", ["succeeded", "failed"])
async def test_message_of_a_deleted_job_is_not_requeued_nor_answered_again(
    engine: AsyncEngine, outcome: str
) -> None:
    settings = _settings()
    message_id = f"cleanup-{uuid4()}"
    key = f"evolution:{message_id}"
    queue = f"cleanup-{uuid4().hex}"
    delivery = _Delivery()
    consumer = ConsumidorMensagens(MensagensRecebidasRepositorio(engine), delivery)
    app = criar_worker(settings, consumidor=consumer)
    task = "tehia.adaptadores.procrastinate.tarefas.processar_mensagem"
    try:
        _webhook(settings, message_id)
        assert await _count(engine, "mensagens_pendentes", "id_externo", message_id) == 1
        async with app.open_async():
            job_id = await app.configure_task(task, queueing_lock=key, queue=queue).defer_async(
                mensagem_id=message_id
            )
            if outcome == "succeeded":
                await app.run_worker_async(
                    queues=[queue], wait=False, install_signal_handlers=False
                )
                assert delivery.answered == [message_id]
                age = 8 * _DAY
            else:
                # Job que falhou de vez: a pendente fica para trás.
                async with engine.begin() as connection:
                    for status in ("doing", "failed"):
                        await connection.execute(
                            text(
                                "UPDATE procrastinate_jobs SET status = "
                                "CAST(:s AS procrastinate_job_status) WHERE id = :id"
                            ),
                            {"s": status, "id": job_id},
                        )
                age = 31 * _DAY
            answered = list(delivery.answered)
            await _age_job(engine, job_id, age)
            async with engine.begin() as connection:
                await connection.execute(
                    text(
                        "UPDATE mensagens_pendentes "
                        "SET recebida_em = now() - make_interval(hours => :h) "
                        "WHERE id_externo = :id"
                    ),
                    {"h": age + _HOUR, "id": message_id},
                )

            await _clean(app)
            assert await _count(engine, "procrastinate_jobs", "queueing_lock", key) == 0
            # Nenhuma pendente vencida sobra sem job para a rodada de órfãs reclamar.
            assert await _count(engine, "mensagens_pendentes", "id_externo", message_id) == 0

            await app.tasks[SWEEP](timestamp=0)
            assert await _count(engine, "procrastinate_jobs", "queueing_lock", key) == 0
            await app.run_worker_async(queues=[queue], wait=False, install_signal_handlers=False)
            assert delivery.answered == answered
    finally:
        async with engine.begin() as connection:
            for statement in (
                "DELETE FROM mensagens_pendentes WHERE id_externo = :id",
                "DELETE FROM mensagens_recebidas WHERE id_externo = :id",
                "DELETE FROM procrastinate_jobs WHERE queueing_lock = :key",
            ):
                await connection.execute(text(statement), {"id": message_id, "key": key})


async def test_cleanup_purges_expired_messages_and_the_webhook_does_not(
    engine: AsyncEngine,
) -> None:
    prefix = f"purge-{uuid4()}"
    # Idade em horas da dedupe e da pendente.
    ages = {"day_old": 23, "expired_pending": 25, "week_old": 6 * _DAY, "expired": 8 * _DAY}
    ids = {name: f"{prefix}-{name}" for name in ages}

    async def survivors(table: str) -> set[str]:
        async with engine.connect() as connection:
            rows = await connection.execute(
                text(f"SELECT id_externo FROM {table} WHERE id_externo = ANY(:ids)"),  # noqa: S608
                {"ids": list(ids.values())},
            )
            return set(rows.scalars())

    try:
        async with engine.begin() as connection:
            for name, hours in ages.items():
                row = {"id": ids[name], "h": hours}
                await connection.execute(
                    text(
                        "INSERT INTO mensagens_recebidas (canal, id_externo, recebida_em) "
                        "VALUES ('evolution', :id, now() - make_interval(hours => :h))"
                    ),
                    row,
                )
                await connection.execute(
                    text(
                        "INSERT INTO mensagens_pendentes "
                        "(canal, id_externo, remetente, tipo, texto, recebida_em) "
                        "VALUES ('evolution', :id, 'r', 'texto', 't', "
                        "now() - make_interval(hours => :h))"
                    ),
                    row,
                )

        _webhook(_settings(), f"{prefix}-trigger")
        assert await survivors("mensagens_recebidas") == set(ids.values())
        assert await survivors("mensagens_pendentes") == set(ids.values())

        app = criar_worker(_settings())
        async with app.open_async():
            await _clean(app)

        assert await survivors("mensagens_recebidas") == set(ids.values()) - {ids["expired"]}
        assert await survivors("mensagens_pendentes") == {ids["day_old"]}
    finally:
        async with engine.begin() as connection:
            await connection.execute(
                text("DELETE FROM mensagens_recebidas WHERE id_externo LIKE :p"),
                {"p": f"{prefix}%"},
            )
