"""Tarefas pelo Muse sobre o Postgres: mesmas regras da web e só as da própria pessoa."""

from collections.abc import AsyncIterator
from datetime import datetime, timedelta
from uuid import UUID

import pytest
from sqlalchemy import text
from sqlalchemy.ext.asyncio import AsyncEngine, AsyncSession

from tehia.adaptadores.banco.sessao import criar_engine
from tehia.apps.api.muse.contracts import CreateTaskStatus, MuseUser
from tehia.apps.api.muse.tasks import SqlMuseTasks
from tehia.modulos.captura.tarefa.dominio.criacao import MAX_AHEAD, MAX_PENDING_TASKS
from tehia.modulos.captura.tarefa.dominio.tarefa import NovaTarefa, Origem, TarefaId
from tehia.modulos.captura.tarefa.infra.repositorio import RepositorioTarefasSQL
from tehia.modulos.conversa.textos.carregador import Textos
from tehia.shared.ids import UsuarioId
from tests.fakes.fake_fila import FakeFila

from .test_end_to_end import _settings, create_person, delete_person

pytestmark = pytest.mark.integracao

NOW = datetime.fromisoformat("2026-12-27T15:00:00+00:00")


class _Clock:
    def agora(self) -> datetime:
        return NOW


@pytest.fixture
async def engine() -> AsyncIterator[AsyncEngine]:
    database = criar_engine(_settings())
    yield database
    await database.dispose()


@pytest.fixture
async def people(engine: AsyncEngine) -> AsyncIterator[tuple[MuseUser, MuseUser]]:
    ids = (await create_person(engine), await create_person(engine))
    yield (
        MuseUser(ids[0], "America/Sao_Paulo", tasks_consented=True),
        MuseUser(ids[1], "America/Sao_Paulo", tasks_consented=True),
    )
    for user_id in ids:
        await delete_person(engine, user_id, [])


def _tasks(engine: AsyncEngine, *, task_times: bool = True) -> SqlMuseTasks:
    return SqlMuseTasks(engine, _Clock(), Textos.carregar(), FakeFila(), task_times=task_times)


async def _stored(engine: AsyncEngine, user_id: UsuarioId) -> int:
    async with AsyncSession(engine) as session:
        count: int | None = await session.scalar(
            text("SELECT count(*) FROM tarefas WHERE usuario_id = :u"), {"u": user_id}
        )
    return count or 0


async def test_each_person_creates_and_sees_only_their_own(
    engine: AsyncEngine, people: tuple[MuseUser, MuseUser]
) -> None:
    ana, leo = people
    tasks = _tasks(engine)
    due = NOW + timedelta(hours=2)

    created = await tasks.create_task(ana, "  regar as plantas  ", "critica", due)
    await tasks.create_task(leo, "ler", "media", None)

    assert created.status is CreateTaskStatus.CREATED
    assert created.task is not None
    assert (created.task.text, created.task.weight) == ("regar as plantas", "critica")
    assert created.task.due == due
    assert created.task.due is not None
    assert created.task.due.utcoffset() == timedelta(hours=-3)
    assert "regar" not in created.message
    listed = await tasks.list_tasks(ana)
    assert [entry.task_id for entry in listed.pending] == [created.task.task_id]
    assert [entry.text for entry in (await tasks.list_tasks(leo)).pending] == ["ler"]


async def test_done_today_is_listed_apart(
    engine: AsyncEngine, people: tuple[MuseUser, MuseUser]
) -> None:
    ana, leo = people
    tasks = _tasks(engine)
    created = await tasks.create_task(ana, "ler", "leve", None)
    assert created.task is not None
    task_id: UUID = created.task.task_id
    async with AsyncSession(engine) as session, session.begin():
        repository = RepositorioTarefasSQL(session)
        # A conclusão alheia não pega; a da própria pessoa, sim.
        assert await repository.concluir(leo.user_id, TarefaId(task_id), NOW) is None
        assert await repository.concluir(ana.user_id, TarefaId(task_id), NOW) is not None

    listed = await tasks.list_tasks(ana)

    assert listed.pending == ()
    assert [entry.task_id for entry in listed.done_today] == [task_id]


@pytest.mark.parametrize(
    ("content", "due", "task_times", "status"),
    [
        ("   ", None, True, CreateTaskStatus.INVALID_TEXT),
        ("x" * 121, None, True, CreateTaskStatus.INVALID_TEXT),
        ("a\x00b", None, True, CreateTaskStatus.INVALID_TEXT),
        ("\ud800", None, True, CreateTaskStatus.INVALID_TEXT),
        ("ler", NOW, False, CreateTaskStatus.DUE_UNAVAILABLE),
        ("ler", NOW - timedelta(minutes=2), True, CreateTaskStatus.INVALID_DUE),
        ("ler", NOW + MAX_AHEAD + timedelta(minutes=1), True, CreateTaskStatus.INVALID_DUE),
    ],
)
async def test_refused_tasks_are_not_stored(
    engine: AsyncEngine,
    people: tuple[MuseUser, MuseUser],
    content: str,
    due: datetime | None,
    task_times: bool,
    status: CreateTaskStatus,
) -> None:
    ana, _ = people

    result = await _tasks(engine, task_times=task_times).create_task(ana, content, "media", due)

    assert (result.status, result.task) == (status, None)
    assert await _stored(engine, ana.user_id) == 0


async def test_pending_limit_is_shared_with_the_web(
    engine: AsyncEngine, people: tuple[MuseUser, MuseUser]
) -> None:
    ana, _ = people
    async with AsyncSession(engine) as session, session.begin():
        new = NovaTarefa(texto="ler", origem=Origem.WEB, peso=3, quando=None)
        await RepositorioTarefasSQL(session).criar(ana.user_id, [new] * MAX_PENDING_TASKS, NOW)

    result = await _tasks(engine).create_task(ana, "mais uma", "media", None)

    assert result.status is CreateTaskStatus.TOO_MANY
    assert await _stored(engine, ana.user_id) == MAX_PENDING_TASKS
