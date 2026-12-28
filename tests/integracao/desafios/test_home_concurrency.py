"""Tela inicial sem travas: coerência com saídas simultâneas e rodadas sem impasse."""

import asyncio
from collections.abc import AsyncIterator
from datetime import timedelta
from typing import Final, Literal
from uuid import UUID

import pytest
from sqlalchemy import text
from sqlalchemy.ext.asyncio import AsyncEngine, AsyncSession

from tehia.adaptadores.banco.dias_ativos import SqlActiveDays
from tehia.apps.worker.exclusao import montar_apagar_dados
from tehia.modulos.desafios.casos_de_uso.manage import ManageChallenges
from tehia.modulos.desafios.casos_de_uso.participate import Participation
from tehia.modulos.desafios.casos_de_uso.view import ChallengeSummary, ViewChallenges
from tehia.modulos.desafios.dominio.challenge import Challenge, ChallengeId
from tehia.modulos.desafios.infra.repository import SqlChallengeRepository
from tehia.modulos.desafios.providers.repository import MemberRow
from tehia.shared.erros import Erro
from tehia.shared.ids import UsuarioId
from tehia.shared.resultado import Ok, Resultado

from .support import NOW, TIMEOUT, TODAY, add_challenge, add_person, open_engine, wait_blocked

pytestmark = pytest.mark.integracao

SECRET: Final = "s" * 32
EARLIER: Final = NOW - timedelta(days=2)

PausePoint = Literal["challenges", "members"]
Departure = Literal["leave", "erase", "remove"]


@pytest.fixture
async def engine() -> AsyncIterator[AsyncEngine]:
    async with open_engine() as created:
        yield created


class PausingRepository(SqlChallengeRepository):
    """Para a leitura da tela inicial depois de ``point``, até ``resume``."""

    def __init__(self, session: AsyncSession, point: PausePoint) -> None:
        super().__init__(session)
        self._point = point
        self.paused = asyncio.Event()
        self.resume = asyncio.Event()

    async def _pause(self, point: PausePoint) -> None:
        if point == self._point and not self.paused.is_set():
            self.paused.set()
            await self.resume.wait()

    async def of_user(self, user_id: UsuarioId) -> list[Challenge]:
        found = await super().of_user(user_id)
        await self._pause("challenges")
        return found

    async def members(self, challenge_id: ChallengeId) -> list[MemberRow]:
        found = await super().members(challenge_id)
        await self._pause("members")
        return found


async def _group(engine: AsyncEngine) -> tuple[list[UsuarioId], ChallengeId]:
    """Cinco pessoas há três dias num desafio; a última tem dois dias ativos privados."""
    async with AsyncSession(engine) as session:
        people = [await add_person(session) for _ in range(5)]
        challenge_id = await add_challenge(session, [(user_id, EARLIER) for user_id in people])
        await session.execute(
            text("UPDATE desafios SET inicio = :day WHERE id = :id"),
            {"day": TODAY - timedelta(days=2), "id": challenge_id},
        )
        for back in (1, 2):
            await session.execute(
                text("INSERT INTO dias_guardados (usuario_id, dia) VALUES (:user, :day)"),
                {"user": people[-1], "day": TODAY - timedelta(days=back)},
            )
        await session.commit()
    return people, challenge_id


async def _home(
    repository: SqlChallengeRepository, session: AsyncSession, user_id: UsuarioId
) -> list[ChallengeSummary]:
    return await ViewChallenges(repository, SqlActiveDays(session)).home(user_id, NOW)


async def _read(engine: AsyncEngine, user_id: UsuarioId) -> list[ChallengeSummary]:
    async with AsyncSession(engine) as session, session.begin():
        return await _home(SqlChallengeRepository(session), session, user_id)


async def _depart(
    engine: AsyncEngine,
    how: Departure,
    user_id: UsuarioId,
    challenge_id: ChallengeId,
    nickname: str = "",
) -> None:
    """``remove``: ``user_id`` é quem conduz e tira ``nickname``."""
    async with AsyncSession(engine) as session:
        if how == "erase":
            assert await montar_apagar_dados(session)(user_id) == Ok(None)
            return
        async with session.begin():
            if how == "remove":
                manage = ManageChallenges(
                    SqlChallengeRepository(session), SECRET, SqlActiveDays(session)
                )
                assert await manage.remove(user_id, challenge_id, nickname, NOW)
                return
            participation = Participation(
                SqlChallengeRepository(session), SECRET, SqlActiveDays(session)
            )
            assert await participation.leave(user_id, challenge_id, NOW)


@pytest.mark.parametrize("point", ["challenges", "members"])
@pytest.mark.parametrize("how", ["leave", "erase"])
async def test_departure_during_home_never_changes_the_total(
    engine: AsyncEngine, point: PausePoint, how: Departure
) -> None:
    people, challenge_id = await _group(engine)
    reader, leaver = people[0], people[-1]
    (before,) = await _read(engine, reader)
    assert before.group_total == 2

    async with AsyncSession(engine) as session, session.begin():
        repository = PausingRepository(session, point)
        reading = asyncio.create_task(_home(repository, session, reader))
        await asyncio.wait_for(repository.paused.wait(), TIMEOUT)
        # A saída não espera a leitura e é confirmada no meio dela.
        await asyncio.wait_for(_depart(engine, how, leaver, challenge_id), TIMEOUT)
        repository.resume.set()
        (during,) = await asyncio.wait_for(reading, TIMEOUT)

    (after,) = await _read(engine, reader)
    # Um total menor no meio entregaria os dias de quem saiu.
    assert (during.group_total, after.group_total) == (2, 2)


async def test_home_locks_no_challenge(engine: AsyncEngine) -> None:
    async with AsyncSession(engine) as session:
        ana = await add_person(session)
        ids: list[UUID] = [await add_challenge(session, [(ana, NOW)]) for _ in range(6)]
        # Cinco encerrados e um em andamento.
        await session.execute(
            text("UPDATE desafios SET inicio = :day WHERE id = ANY(:ids)"),
            {"day": TODAY - timedelta(days=30), "ids": ids[:5]},
        )
        await session.commit()

    async with AsyncSession(engine) as session, session.begin():
        repository = PausingRepository(session, "members")
        reading = asyncio.create_task(_home(repository, session, ana))
        await asyncio.wait_for(repository.paused.wait(), TIMEOUT)
        async with AsyncSession(engine) as other:
            free = await other.execute(
                text("SELECT id FROM desafios WHERE id = ANY(:ids) FOR UPDATE SKIP LOCKED"),
                {"ids": ids},
            )
            locked = len(ids) - len(free.all())
        repository.resume.set()
        assert len(await asyncio.wait_for(reading, TIMEOUT)) == 6

    assert locked == 0, f"{locked} de {len(ids)} desafios travados"


@pytest.mark.parametrize("how", ["leave", "erase", "remove"])
async def test_leaving_the_next_round_does_not_deadlock(
    engine: AsyncEngine, how: Departure
) -> None:
    async with AsyncSession(engine) as session:
        ana, leo, bia, cid = [await add_person(session) for _ in range(4)]
        made = [await add_challenge(session, [(leo, NOW)]) for _ in range(2)]
        # A rodada antiga tem o menor id: é a primeira numa fila na ordem do id.
        old, new = sorted(made)
        await session.execute(
            text("UPDATE participacoes SET usuario_id = :ana WHERE desafio_id = :new"),
            {"ana": ana, "new": new},
        )
        await session.execute(
            text("UPDATE desafios SET dono_id = :ana WHERE id = :new"), {"ana": ana, "new": new}
        )
        await session.execute(
            text("UPDATE desafios SET proximo_id = :new WHERE id = :old"), {"new": new, "old": old}
        )
        if how == "remove":
            # Quem sai é outra pessoa: a rodada nova continua existindo.
            await SqlChallengeRepository(session).add_member(new, cid, NOW)
            await session.execute(
                text(
                    "INSERT INTO apelidos (usuario_id, apelido, criado_em) "
                    "VALUES (:cid, :name, now())"
                ),
                {"cid": cid, "name": f"cid{cid.hex[:8]}"},
            )
        # Bia só consta como quem criou as duas: a exclusão dela trava ambas.
        await session.execute(
            text("UPDATE desafios SET criador_id = :bia WHERE id = ANY(:ids)"),
            {"bia": bia, "ids": [old, new]},
        )
        await session.commit()
    nickname = f"cid{cid.hex[:8]}" if how == "remove" else ""

    async def erase() -> Resultado[None, list[Erro]]:
        async with AsyncSession(engine) as other:
            return await montar_apagar_dados(other)(bia)

    async with AsyncSession(engine) as gate:
        # Cada um para com o que travou. A remoção para já na leitura dos participantes, para a
        # exclusão chegar antes das travas seguintes dela.
        await gate.execute(
            text(
                "LOCK TABLE apelidos IN ACCESS EXCLUSIVE MODE"
                if how == "remove"
                else "LOCK TABLE participacoes IN EXCLUSIVE MODE"
            )
        )
        departing = asyncio.create_task(_depart(engine, how, ana, new, nickname))
        await wait_blocked(engine, 1, departing)
        erasing = asyncio.create_task(erase())
        await wait_blocked(engine, 2, erasing)
        await gate.rollback()

    results = await asyncio.wait_for(
        asyncio.gather(departing, erasing, return_exceptions=True), TIMEOUT
    )
    assert list(results) == [None, Ok(None)]
    async with AsyncSession(engine) as session:
        repository = SqlChallengeRepository(session)
        previous = await repository.get(old)
        assert previous is not None
        kept = how == "remove"
        assert previous.next_id == (new if kept else None)
        assert (await repository.get(new) is not None) is kept
