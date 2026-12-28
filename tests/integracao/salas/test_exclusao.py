"""APAGAR: nada das salas sobra de quem apagou; o dos outros fica."""

from datetime import date

import pytest
from sqlalchemy import text
from sqlalchemy.ext.asyncio import AsyncSession

from tehia.apps.worker.exclusao import montar_apagar_dados
from tehia.modulos.salas.dominio.room import Answer
from tehia.modulos.salas.infra.exclusao import ApagadorSalasSQL
from tehia.shared.ids import UsuarioId
from tehia.shared.portas.exclusao import TitularDados
from tehia.shared.resultado import Ok

from .support import TEN, Scene, at, enter_sequence

pytestmark = pytest.mark.integracao

_PERSONAL = (
    "salas_presencas",
    "salas_avisos_ligados",
    "salas_avisos_enviados",
    "dias_guardados",
)


async def _fill(scene: Scene, user_id: UsuarioId) -> None:
    async with scene.work() as repository:
        room = await enter_sequence(repository, user_id, scene.challenge)
        assert room is not None
        await repository.answer(room.id, user_id, Answer.DONE, at(25))
        await repository.keep_day(user_id, date(2026, 12, 28))
    async with scene.engine.begin() as connection:
        await connection.execute(
            text("INSERT INTO salas_avisos_ligados (usuario_id, ligado_em) VALUES (:id, :now)"),
            {"id": user_id, "now": TEN},
        )
        await connection.execute(
            text(
                "INSERT INTO salas_avisos_enviados (usuario_id, dia, enviado_em) "
                "VALUES (:id, :day, :now)"
            ),
            {"id": user_id, "day": date(2026, 12, 28), "now": TEN},
        )


async def _counts(scene: Scene, user_id: UsuarioId) -> list[int]:
    return [await scene.count(table, user_id) for table in _PERSONAL]


async def test_eraser_alone_removes_the_rooms_rows(scene: Scene) -> None:
    """Sem as cascatas: a conta e a participação continuam."""
    await _fill(scene, scene.ana)
    await _fill(scene, scene.leo)
    async with AsyncSession(scene.engine) as session, session.begin():
        await ApagadorSalasSQL(session).apagar(TitularDados(scene.ana, None, None))
    assert await _counts(scene, scene.ana) == [0, 0, 0, 1]
    assert await _counts(scene, scene.leo) == [1, 1, 1, 1]


async def test_full_deletion(scene: Scene) -> None:
    await _fill(scene, scene.ana)
    await _fill(scene, scene.leo)
    async with AsyncSession(scene.engine) as session:
        assert await montar_apagar_dados(session)(scene.ana) == Ok(None)
    assert await _counts(scene, scene.ana) == [0, 0, 0, 0]
    assert await _counts(scene, scene.leo) == [1, 1, 1, 1]
