from datetime import UTC, datetime, timedelta

import pytest
from procrastinate import App
from procrastinate.testing import InMemoryConnector

from tehia.adaptadores.procrastinate.fila import FilaProcrastinate
from tehia.settings import Settings
from tehia.shared.portas.fila import FilaPort
from tehia.shared.resultado import Err, Ok
from tests.fakes.fake_fila import FakeFila

_NOW = datetime(2026, 12, 11, 19, 0, tzinfo=UTC)
_PROACTIVE_TASK = "disparar_evento_proativo"


@pytest.fixture(params=["fake", "procrastinate"], ids=["fake", "procrastinate"])
def queue(request: pytest.FixtureRequest) -> tuple[FilaPort, FakeFila | InMemoryConnector]:
    if request.param == "fake":
        fake = FakeFila()
        return fake, fake

    connector = InMemoryConnector()
    settings = Settings(
        DATABASE_URL="postgresql+psycopg://tehia:tehia@localhost:5433/nao-usado",
        EVOLUTION_API_KEY="x",
        WEBHOOK_APIKEY="x",
        CHAVE_MESTRA="x",
    )
    return FilaProcrastinate(settings, app=App(connector=connector)), connector


@pytest.mark.asyncio
async def test_queue_enqueue_keeps_channel_lock_separate_from_message_dedup(
    queue: tuple[FilaPort, FakeFila | InMemoryConnector],
) -> None:
    queue_port, backend = queue

    result = await queue_port.enfileirar(
        "processar_mensagem",
        {"mensagem_id": "message-1"},
        queueing_lock="evolution:message-1",
        lock="conversa:sender-1",
    )

    assert isinstance(result, Ok)
    if isinstance(backend, FakeFila):
        assert backend.enfileiradas == [
            ("processar_mensagem", {"mensagem_id": "message-1"}, "evolution:message-1")
        ]
        assert backend.locks == ["conversa:sender-1"]
    else:
        [job] = backend.jobs.values()
        assert job["queueing_lock"] == "evolution:message-1"
        assert job["lock"] == "conversa:sender-1"


@pytest.mark.asyncio
async def test_queue_schedules_an_unregistered_proactive_task(
    queue: tuple[FilaPort, FakeFila | InMemoryConnector],
) -> None:
    queue_port, backend = queue

    result = await queue_port.agendar(
        "reminder:1:touch:1",
        _NOW + timedelta(hours=1),
        _PROACTIVE_TASK,
        {"id_evento": "reminder:1:touch:1"},
    )

    assert isinstance(result, Ok)
    if isinstance(backend, FakeFila):
        assert backend.agendadas == [
            (
                "reminder:1:touch:1",
                _NOW + timedelta(hours=1),
                _PROACTIVE_TASK,
                {"id_evento": "reminder:1:touch:1"},
            )
        ]
    else:
        [job] = backend.jobs.values()
        assert job["task_name"] == _PROACTIVE_TASK
        assert job["queueing_lock"] == "reminder:1:touch:1"


@pytest.mark.asyncio
async def test_queue_scheduling_same_key_returns_already_enqueued(
    queue: tuple[FilaPort, FakeFila | InMemoryConnector],
) -> None:
    queue_port, backend = queue
    schedule_at = _NOW + timedelta(hours=1)

    first = await queue_port.agendar("reminder:1:touch:1", schedule_at, _PROACTIVE_TASK, {})
    duplicate = await queue_port.agendar("reminder:1:touch:1", schedule_at, _PROACTIVE_TASK, {})

    assert isinstance(first, Ok)
    assert isinstance(duplicate, Err)
    assert duplicate.erro.codigo == "fila.ja_enfileirado"
    if isinstance(backend, FakeFila):
        assert len(backend.agendadas) == 1
    else:
        assert len(backend.jobs) == 1


@pytest.mark.asyncio
async def test_queue_cancel_is_idempotent_by_key(
    queue: tuple[FilaPort, FakeFila | InMemoryConnector],
) -> None:
    queue_port, backend = queue
    schedule_at = _NOW + timedelta(hours=1)
    await queue_port.agendar("reminder:1:touch:1", schedule_at, _PROACTIVE_TASK, {})
    await queue_port.agendar("reminder:2:touch:1", schedule_at, _PROACTIVE_TASK, {})

    first_cancel = await queue_port.cancelar("reminder:1:touch:1")
    repeated_cancel = await queue_port.cancelar("reminder:1:touch:1")
    missing_cancel = await queue_port.cancelar("not-found")
    rescheduled = await queue_port.agendar("reminder:1:touch:1", schedule_at, _PROACTIVE_TASK, {})

    assert isinstance(first_cancel, Ok)
    assert isinstance(repeated_cancel, Ok)
    assert isinstance(missing_cancel, Ok)
    assert isinstance(rescheduled, Ok)
    if isinstance(backend, FakeFila):
        assert backend.active_schedules == {"reminder:1:touch:1", "reminder:2:touch:1"}
    else:
        statuses = sorted((job["queueing_lock"], job["status"]) for job in backend.jobs.values())
        assert statuses == [
            ("reminder:1:touch:1", "cancelled"),
            ("reminder:1:touch:1", "todo"),
            ("reminder:2:touch:1", "todo"),
        ]
