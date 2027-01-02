"""Tarefa criada ou remarcada pelo Muse não gera o "Anotei"; o lembrete continua."""

from datetime import timedelta
from uuid import UUID

import pytest

from tehia.apps.api.muse.contracts import CreateTaskStatus, MuseUser
from tehia.apps.api.muse.tasks import SqlMuseTasks
from tehia.modulos.conversa.textos.carregador import Textos
from tehia.shared.ids import UsuarioId
from tests.fakes.fake_fila import FakeFila

from .test_avisos_web import Scene, scene

pytestmark = pytest.mark.integracao

__all__ = ["scene"]


def _muse(scene: Scene) -> tuple[SqlMuseTasks, MuseUser]:
    tasks = SqlMuseTasks(
        scene.world.engine, scene.world.clock, Textos.carregar(), FakeFila(), task_times=True
    )
    user = MuseUser(
        UsuarioId(scene.person.user_id),
        "America/Sao_Paulo",
        tasks_consented=True,
        task_changes_consented=True,
    )
    return tasks, user


async def _create(scene: Scene, content: str, *, in_minutes: float | None = None) -> UUID:
    tasks, user = _muse(scene)
    due = None if in_minutes is None else scene.world.clock.agora() + timedelta(minutes=in_minutes)
    created = await tasks.create_task(user, content, "media", due)
    assert created.status is CreateTaskStatus.CREATED
    assert created.task is not None
    return created.task.task_id


@pytest.mark.parametrize("in_minutes", [None, 120])
async def test_no_summary_for_a_muse_task(scene: Scene, in_minutes: float | None) -> None:
    await scene.turn_on()
    await _create(scene, "regar as plantas", in_minutes=in_minutes)
    scene.world.advance(minutes=30)

    await scene.sweep()

    assert scene.texts() == []


async def test_muse_task_is_still_reminded_on_time(scene: Scene) -> None:
    await scene.turn_on()
    task = await _create(scene, "regar as plantas", in_minutes=60)
    scene.world.advance(minutes=60)

    await scene.sweep()
    await scene.sweep()

    ((_, _, _, kwargs),) = scene.queue.agendadas
    data = kwargs["dados"]
    assert isinstance(data, dict)
    assert data["tarefa_id"] == str(task)
    assert scene.texts() == []


async def test_portal_summary_keeps_its_daily_cap_and_skips_muse_tasks(scene: Scene) -> None:
    await scene.turn_on()
    for index in range(3):
        await _create(scene, f"do muse {index}")
        scene.world.advance(minutes=1)
    await scene.create("do portal")
    scene.world.advance(minutes=10)

    await scene.sweep()

    (summary,) = scene.texts()
    assert "do portal" in summary
    assert "do muse" not in summary


@pytest.mark.parametrize("undo", [False, True])
async def test_moving_a_reminded_portal_task_in_muse_does_not_echo(
    scene: Scene, undo: bool
) -> None:
    await scene.turn_on()
    task = UUID(await scene.create("ligar para a Ana", in_minutes=1))
    scene.world.advance(minutes=1)
    await scene.sweep()
    assert len(scene.queue.agendadas) == 1
    tasks, user = _muse(scene)
    await tasks.reschedule_task(user, task, scene.world.clock.agora() + timedelta(hours=2))
    if undo:
        await scene.sweep()
        await tasks.undo_last_change(user)
    scene.world.advance(minutes=15)

    await scene.sweep()

    assert scene.texts() == []


@pytest.mark.parametrize("action", ["complete", "remove_and_undo"])
async def test_completing_or_restoring_a_muse_task_does_not_echo(scene: Scene, action: str) -> None:
    await scene.turn_on()
    task = await _create(scene, "regar as plantas", in_minutes=120)
    if action == "complete":
        assert (await scene.person.done(str(task))).status_code == 200
    else:
        tasks, user = _muse(scene)
        await tasks.remove_task(user, task)
        await tasks.undo_last_change(user)
    scene.world.advance(minutes=30)

    await scene.sweep()

    assert scene.texts() == []
