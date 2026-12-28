"""Quem estava sozinha sai do desafio: a sessão vazia não segura a próxima."""

from collections.abc import Awaitable, Callable

import pytest
from sqlalchemy import text
from sqlalchemy.ext.asyncio import AsyncSession

from tehia.adaptadores.banco.dias_ativos import SqlActiveDays
from tehia.apps.worker.exclusao import montar_apagar_dados
from tehia.modulos.desafios.casos_de_uso.manage import ManageChallenges
from tehia.modulos.desafios.casos_de_uso.participate import leave_challenge
from tehia.modulos.desafios.infra.repository import SqlChallengeRepository
from tehia.shared.resultado import Ok

from .support import Scene, at, enter_sequence

pytestmark = pytest.mark.integracao

# Sempre Léo, que está só na sessão; Ana é quem conduz o desafio.
type Departure = Callable[[Scene, AsyncSession], Awaitable[None]]


async def _leaves(scene: Scene, session: AsyncSession) -> None:
    repository = SqlChallengeRepository(session)
    days = SqlActiveDays(session)
    assert await leave_challenge(repository, days, scene.leo, scene.challenge, at(5))
    await session.commit()


async def _is_removed(scene: Scene, session: AsyncSession) -> None:
    nickname = await session.execute(
        text("SELECT apelido FROM apelidos WHERE usuario_id = :id"), {"id": scene.leo}
    )
    manage = ManageChallenges(SqlChallengeRepository(session), "s", SqlActiveDays(session))
    assert await manage.remove(scene.ana, scene.challenge, str(nickname.scalar_one()), at(5))
    await session.commit()


async def _erases_account(scene: Scene, session: AsyncSession) -> None:
    assert await montar_apagar_dados(session)(scene.leo) == Ok(None)


@pytest.mark.parametrize("departure", [_leaves, _is_removed, _erases_account])
async def test_next_opening_gets_the_full_session(scene: Scene, departure: Departure) -> None:
    async with scene.work() as repository:
        abandoned = await enter_sequence(repository, scene.leo, scene.challenge)
    assert abandoned is not None
    async with AsyncSession(scene.engine) as session:
        await departure(scene, session)

    async with scene.work() as repository:
        assert await repository.current_room(scene.challenge, at(10)) is None
        opened = await enter_sequence(repository, scene.rui, scene.challenge, now=at(10))
    assert opened is not None
    assert opened.id != abandoned.id
    assert (opened.starts_at, opened.ends_at) == (at(10), at(35))
    assert await scene.count("salas_sessoes") == 1
    assert await scene.count("salas_presencas") == 1
