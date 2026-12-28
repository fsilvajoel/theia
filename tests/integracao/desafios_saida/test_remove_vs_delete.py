"""O dono remove alguém enquanto essa pessoa apaga a conta: sem impasse e sem sobra."""

import asyncio
import os
from collections.abc import AsyncIterator, Sequence
from dataclasses import dataclass
from datetime import UTC, date, datetime, timedelta
from uuid import uuid4
from zoneinfo import ZoneInfo

import pytest
from sqlalchemy import text
from sqlalchemy.ext.asyncio import AsyncEngine, AsyncSession, create_async_engine

from tehia.adaptadores.banco.dias_ativos import SqlActiveDays
from tehia.apps.worker.exclusao import montar_apagar_dados
from tehia.modulos.desafios.casos_de_uso.manage import ManageChallenges
from tehia.modulos.desafios.dominio.challenge import Challenge, ChallengeId, Topic
from tehia.modulos.desafios.infra.exclusao import ApagadorDesafiosSQL
from tehia.modulos.desafios.infra.repository import SqlChallengeRepository
from tehia.modulos.usuarios.usuario.infra.casos_de_uso import ApagarDadosUsuario
from tehia.shared.ids import UsuarioId
from tehia.shared.portas.dias_ativos import ActiveDaysPort
from tehia.shared.resultado import Ok

pytestmark = pytest.mark.integracao

ZONE = "America/Sao_Paulo"
_WAIT = 15

_OWNERS = "SELECT id FROM usuarios WHERE canal = 'teste_impasse'"
_CLEANUP = (
    f"DELETE FROM desafios WHERE dono_id IN ({_OWNERS})",  # noqa: S608
    f"DELETE FROM dias_guardados WHERE usuario_id IN ({_OWNERS})",  # noqa: S608
    f"DELETE FROM apelidos WHERE usuario_id IN ({_OWNERS})",  # noqa: S608
    "DELETE FROM usuarios WHERE canal = 'teste_impasse'",
)


@pytest.fixture
async def engine() -> AsyncIterator[AsyncEngine]:
    created = create_async_engine(
        os.environ.get(
            "TEHIA_TEST_DATABASE_URL", "postgresql+psycopg://tehia:tehia@localhost:5433/tehia"
        )
    )
    yield created
    async with created.begin() as connection:
        for statement in _CLEANUP:
            await connection.execute(text(statement))
    await created.dispose()


@dataclass(frozen=True, slots=True)
class Scene:
    owner: UsuarioId
    target: UsuarioId
    target_nickname: str
    challenge: ChallengeId
    now: datetime


async def _scene(engine: AsyncEngine) -> Scene:
    """Desafio de duas pessoas, com um dia marcado por quem vai ser removido."""
    now = datetime.now(UTC)
    today = now.astimezone(ZoneInfo(ZONE)).date()
    owner, target = UsuarioId(uuid4()), UsuarioId(uuid4())
    nickname = f"alvo{uuid4().hex[:8]}"
    challenge = Challenge(
        id=ChallengeId(uuid4()),
        owner_id=owner,
        topic=Topic.READING,
        duration=7,
        starts_on=today - timedelta(days=1),
        timezone=ZONE,
        capacity=4,
        invite_version=1,
        released=True,
        goal=None,
        next_id=None,
    )
    async with AsyncSession(engine) as session, session.begin():
        for user_id, name in ((owner, f"dono{uuid4().hex[:8]}"), (target, nickname)):
            await session.execute(
                text(
                    "INSERT INTO usuarios (id, canal, telefone, fuso, status, consentiu_em, "
                    "criado_em) VALUES (:id, 'teste_impasse', :phone, :zone, 'ativo', :now, :now)"
                ),
                {"id": user_id, "phone": uuid4().hex, "zone": ZONE, "now": now},
            )
            await session.execute(
                text(
                    "INSERT INTO apelidos (usuario_id, apelido, criado_em) "
                    "VALUES (:id, :name, :now)"
                ),
                {"id": user_id, "name": name, "now": now},
            )
        repository = SqlChallengeRepository(session)
        assert await repository.create(challenge, uuid4().hex, uuid4().hex, now)
        for user_id in (owner, target):
            await repository.add_member(challenge.id, user_id, now - timedelta(days=1))
        await repository.mark(challenge.id, target, today, now)
    return Scene(owner, target, nickname, challenge.id, now)


async def _pid(session: AsyncSession) -> int:
    return int((await session.execute(text("SELECT pg_backend_pid()"))).scalar_one())


async def _until_blocked(engine: AsyncEngine, pid: int) -> None:
    """Espera o outro lado parar numa trava: é o que fixa a intercalação."""
    query = text("SELECT wait_event_type FROM pg_stat_activity WHERE pid = :pid")
    async with asyncio.timeout(_WAIT):
        while True:
            async with engine.connect() as connection:
                if (await connection.execute(query, {"pid": pid})).scalar() == "Lock":
                    return
            await asyncio.sleep(0.02)


async def _remove(session: AsyncSession, scene: Scene) -> bool:
    manage = ManageChallenges(SqlChallengeRepository(session), "s", SqlActiveDays(session))
    removed = await manage.remove(scene.owner, scene.challenge, scene.target_nickname, scene.now)
    await session.commit()
    return removed


async def _assert_nothing_left(engine: AsyncEngine, scene: Scene) -> None:
    async with engine.connect() as connection:
        for table in ("usuarios", "participacoes", "marcacoes", "dias_guardados"):
            column = "id" if table == "usuarios" else "usuario_id"
            query = text(f"SELECT count(*) FROM {table} WHERE {column} = :u")  # noqa: S608
            found = (await connection.execute(query, {"u": scene.target})).scalar_one()
            assert found == 0, table


async def test_removal_that_ends_before_deletion_leaves_nothing(engine: AsyncEngine) -> None:
    scene = await _scene(engine)
    async with AsyncSession(engine) as session:
        assert await _remove(session, scene)
    async with AsyncSession(engine) as session:
        assert await montar_apagar_dados(session)(scene.target) == Ok(None)
    await _assert_nothing_left(engine, scene)


async def test_removal_in_progress_when_deletion_starts(engine: AsyncEngine) -> None:
    scene = await _scene(engine)
    async with AsyncSession(engine) as removing, AsyncSession(engine) as deleting:
        # O dono já segura o desafio; o APAGAR trava a conta e para na fila dele.
        await SqlChallengeRepository(removing).get(scene.challenge, lock=True)
        pid = await _pid(deleting)
        deletion = asyncio.create_task(montar_apagar_dados(deleting)(scene.target))
        await _until_blocked(engine, pid)
        async with asyncio.timeout(_WAIT):
            assert await _remove(removing, scene)
            assert await deletion == Ok(None)
    await _assert_nothing_left(engine, scene)


class _PausingDays(ActiveDaysPort):
    """Segura o APAGAR dentro da saída, já com as travas dos desafios."""

    def __init__(self, session: AsyncSession) -> None:
        self._inner = SqlActiveDays(session)
        self.reached = asyncio.Event()
        self.resume = asyncio.Event()

    async def days_by_user(
        self, user_ids: Sequence[UsuarioId], since: date, until: date
    ) -> dict[UsuarioId, frozenset[date]]:
        self.reached.set()
        await self.resume.wait()
        return await self._inner.days_by_user(user_ids, since, until)

    async def heavy_days(self, user_id: UsuarioId, until: date) -> frozenset[date]:
        return await self._inner.heavy_days(user_id, until)

    async def points_on(self, user_id: UsuarioId, day: date) -> int:
        return await self._inner.points_on(user_id, day)


async def test_removal_that_arrives_during_deletion_finds_nobody(engine: AsyncEngine) -> None:
    scene = await _scene(engine)
    async with AsyncSession(engine) as removing, AsyncSession(engine) as deleting:
        days = _PausingDays(deleting)
        delete = ApagarDadosUsuario(deleting, (ApagadorDesafiosSQL(deleting, days),))
        deletion = asyncio.create_task(delete(scene.target))
        async with asyncio.timeout(_WAIT):
            await days.reached.wait()
            pid = await _pid(removing)
            removal = asyncio.create_task(_remove(removing, scene))
            await _until_blocked(engine, pid)
            days.resume.set()
            assert await deletion == Ok(None)
            assert await removal is False
    await _assert_nothing_left(engine, scene)
