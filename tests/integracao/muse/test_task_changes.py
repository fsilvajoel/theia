"""Remover, remarcar e desfazer pelo Muse: só da própria pessoa, sem efeito repetido."""

from collections.abc import AsyncIterator
from datetime import datetime, timedelta
from uuid import UUID, uuid4

import pytest
from sqlalchemy import text
from sqlalchemy.ext.asyncio import AsyncEngine, AsyncSession

from tehia.adaptadores.banco.sessao import criar_engine
from tehia.adaptadores.procrastinate.fila import FilaProcrastinate
from tehia.apps.api.muse.contracts import (
    MuseUser,
    RemoveTaskStatus,
    RescheduleTaskStatus,
    UndoChangeKind,
    UndoStatus,
)
from tehia.apps.api.muse.tasks import SqlMuseTasks
from tehia.modulos.captura.tarefa.dominio.tarefa import NovaTarefa, Origem, TarefaId
from tehia.modulos.captura.tarefa.infra.repositorio import RepositorioTarefasSQL
from tehia.modulos.conversa.textos.carregador import Textos
from tehia.shared.ids import UsuarioId

from .test_end_to_end import _settings, create_person, delete_person

pytestmark = pytest.mark.integracao

NOW = datetime.fromisoformat("2026-12-27T15:00:00+00:00")
LATER = NOW + timedelta(hours=2)
TOMORROW = NOW + timedelta(days=1)


class _Clock:
    def agora(self) -> datetime:
        return NOW


@pytest.fixture
async def engine() -> AsyncIterator[AsyncEngine]:
    database = criar_engine(_settings())
    yield database
    await database.dispose()


@pytest.fixture
async def queue() -> AsyncIterator[FilaProcrastinate]:
    fila = FilaProcrastinate(_settings())
    yield fila
    await fila.fechar()


@pytest.fixture
async def people(engine: AsyncEngine) -> AsyncIterator[tuple[MuseUser, MuseUser]]:
    ids = (await create_person(engine), await create_person(engine))
    ana, leo = (
        MuseUser(i, "America/Sao_Paulo", tasks_consented=True, task_changes_consented=True)
        for i in ids
    )
    yield ana, leo
    for user_id in ids:
        await delete_person(engine, user_id, [])
        async with AsyncSession(engine) as session, session.begin():
            await session.execute(
                text("DELETE FROM acoes_desfazer WHERE usuario_id = :u"), {"u": user_id}
            )


@pytest.fixture
def tasks(engine: AsyncEngine, queue: FilaProcrastinate) -> SqlMuseTasks:
    return SqlMuseTasks(engine, _Clock(), Textos.carregar(), queue, task_times=True)


async def _whatsapp_task(
    engine: AsyncEngine, user_id: UsuarioId, due: datetime | None = LATER
) -> UUID:
    async with AsyncSession(engine) as session, session.begin():
        new = NovaTarefa(texto="pagar boleto", origem=Origem.TEXTO, peso=3, quando=due)
        (task,) = await RepositorioTarefasSQL(session).criar(user_id, [new], NOW)
    return task.id


async def _row(engine: AsyncEngine, task_id: UUID) -> tuple[str, datetime | None]:
    async with AsyncSession(engine) as session:
        result = await session.execute(
            text("SELECT status, quando FROM tarefas WHERE id = :i"), {"i": task_id}
        )
        status, due = result.one()
    return status, due


async def _jobs(engine: AsyncEngine, task_id: UUID) -> list[tuple[str, datetime | None]]:
    async with AsyncSession(engine) as session:
        result = await session.execute(
            text(
                "SELECT status::text, scheduled_at FROM procrastinate_jobs "
                "WHERE queueing_lock LIKE :k ORDER BY id"
            ),
            {"k": f"lembrete.{task_id}.%"},
        )
        return [(row[0], row[1]) for row in result]


def _todo(jobs: list[tuple[str, datetime | None]]) -> list[datetime | None]:
    return [at for status, at in jobs if status == "todo"]


async def test_nobody_reaches_another_persons_task(
    engine: AsyncEngine, tasks: SqlMuseTasks, people: tuple[MuseUser, MuseUser]
) -> None:
    ana, leo = people
    task_id = await _whatsapp_task(engine, ana.user_id)

    removed = await tasks.remove_task(leo, task_id)
    moved = await tasks.reschedule_task(leo, task_id, TOMORROW)
    unknown = await tasks.remove_task(leo, uuid4())

    assert (removed.status, removed.task) == (RemoveTaskStatus.NOT_FOUND, None)
    assert (moved.status, moved.task) == (RescheduleTaskStatus.NOT_FOUND, None)
    assert unknown.status is RemoveTaskStatus.NOT_FOUND
    assert await _row(engine, task_id) == ("pendente", LATER)
    assert await _jobs(engine, task_id) == []
    await tasks.remove_task(ana, task_id)
    assert (await tasks.undo_last_change(leo)).status is UndoStatus.NOTHING
    assert (await _row(engine, task_id))[0] == "descartada"


async def test_remove_repeated_has_one_effect_and_undo_restores(
    engine: AsyncEngine, tasks: SqlMuseTasks, people: tuple[MuseUser, MuseUser]
) -> None:
    ana, _ = people
    task_id = await _whatsapp_task(engine, ana.user_id)

    first = await tasks.remove_task(ana, task_id)
    again = await tasks.remove_task(ana, task_id)

    assert first.status is RemoveTaskStatus.REMOVED
    assert first.task is not None
    assert first.task.text == "pagar boleto"
    assert "boleto" not in first.message
    assert again.status is RemoveTaskStatus.ALREADY_REMOVED
    assert (await _row(engine, task_id))[0] == "descartada"

    undone = await tasks.undo_last_change(ana)
    repeated = await tasks.undo_last_change(ana)

    assert undone.status is UndoStatus.UNDONE
    assert [(c.change, c.task.task_id) for c in undone.changes] == [
        (UndoChangeKind.REMOVAL_UNDONE, task_id)
    ]
    assert repeated.status is UndoStatus.NOTHING
    assert await _row(engine, task_id) == ("pendente", LATER)
    assert _todo(await _jobs(engine, task_id)) == [LATER]


async def test_reschedule_moves_the_queued_reminder_and_undo_brings_it_back(
    engine: AsyncEngine,
    queue: FilaProcrastinate,
    tasks: SqlMuseTasks,
    people: tuple[MuseUser, MuseUser],
) -> None:
    ana, _ = people
    task_id = await _whatsapp_task(engine, ana.user_id)
    await queue.agendar(f"lembrete.{task_id}.1", LATER, "disparar_evento_proativo", {})

    moved = await tasks.reschedule_task(ana, task_id, TOMORROW)
    again = await tasks.reschedule_task(ana, task_id, TOMORROW)

    assert moved.status is RescheduleTaskStatus.RESCHEDULED
    assert moved.task is not None
    assert moved.task.due == TOMORROW
    assert again.status is RescheduleTaskStatus.UNCHANGED
    assert await _row(engine, task_id) == ("pendente", TOMORROW)
    assert _todo(await _jobs(engine, task_id)) == [TOMORROW]

    # A repetição não sobrescreveu o diário: o desfaz volta ao horário original.
    undone = await tasks.undo_last_change(ana)

    assert [c.change for c in undone.changes] == [UndoChangeKind.DUE_RESTORED]
    assert await _row(engine, task_id) == ("pendente", LATER)
    assert _todo(await _jobs(engine, task_id)) == [LATER]


async def test_web_task_is_left_to_the_notice_sweep(
    engine: AsyncEngine, tasks: SqlMuseTasks, people: tuple[MuseUser, MuseUser]
) -> None:
    """Sem job: quem avisa tarefa da web é a varredura, só de quem ligou os avisos."""
    ana, _ = people
    created = await tasks.create_task(ana, "ler", "media", LATER)
    assert created.task is not None
    task_id = created.task.task_id
    async with AsyncSession(engine) as session, session.begin():
        await session.execute(
            text("UPDATE tarefas SET aviso_hora_em = :n, lembrete_toque = 1 WHERE id = :i"),
            {"n": NOW, "i": task_id},
        )

    moved = await tasks.reschedule_task(ana, task_id, TOMORROW)

    assert moved.status is RescheduleTaskStatus.RESCHEDULED
    assert await _jobs(engine, task_id) == []
    async with AsyncSession(engine) as session:
        mark = await session.scalar(
            text("SELECT aviso_hora_em FROM tarefas WHERE id = :i"), {"i": task_id}
        )
    assert mark is None


async def test_undo_removes_what_the_muse_just_created(
    engine: AsyncEngine, tasks: SqlMuseTasks, people: tuple[MuseUser, MuseUser]
) -> None:
    ana, _ = people
    created = await tasks.create_task(ana, "ler", "media", None)
    assert created.task is not None

    undone = await tasks.undo_last_change(ana)

    assert [c.change for c in undone.changes] == [UndoChangeKind.CREATION_UNDONE]
    assert (await _row(engine, created.task.task_id))[0] == "descartada"


async def test_done_tasks_stay_done(
    engine: AsyncEngine, tasks: SqlMuseTasks, people: tuple[MuseUser, MuseUser]
) -> None:
    ana, _ = people
    removed_id = await _whatsapp_task(engine, ana.user_id)
    done_id = await _whatsapp_task(engine, ana.user_id, None)
    await tasks.remove_task(ana, removed_id)
    async with AsyncSession(engine) as session, session.begin():
        repository = RepositorioTarefasSQL(session)
        await repository.concluir(ana.user_id, TarefaId(done_id), NOW + timedelta(seconds=1))

    removal = await tasks.remove_task(ana, done_id)
    move = await tasks.reschedule_task(ana, done_id, TOMORROW)
    undone = await tasks.undo_last_change(ana)

    assert removal.status is RemoveTaskStatus.ALREADY_DONE
    assert move.status is RescheduleTaskStatus.ALREADY_DONE
    assert undone.status is UndoStatus.BLOCKED_BY_COMPLETION
    assert (await _row(engine, removed_id))[0] == "descartada"
    assert (await _row(engine, done_id))[0] == "feita"


@pytest.mark.parametrize(
    ("due", "task_times", "status"),
    [
        (NOW - timedelta(minutes=2), True, RescheduleTaskStatus.INVALID_DUE),
        (NOW + timedelta(days=400), True, RescheduleTaskStatus.INVALID_DUE),
        (TOMORROW, False, RescheduleTaskStatus.DUE_UNAVAILABLE),
    ],
)
async def test_reschedule_follows_the_creation_rules(
    engine: AsyncEngine,
    queue: FilaProcrastinate,
    people: tuple[MuseUser, MuseUser],
    due: datetime,
    task_times: bool,
    status: RescheduleTaskStatus,
) -> None:
    ana, _ = people
    task_id = await _whatsapp_task(engine, ana.user_id)
    port = SqlMuseTasks(engine, _Clock(), Textos.carregar(), queue, task_times=task_times)

    result = await port.reschedule_task(ana, task_id, due)

    assert (result.status, result.task) == (status, None)
    assert await _row(engine, task_id) == ("pendente", LATER)
