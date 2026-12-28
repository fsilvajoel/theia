"""Apagar a conta mantém o total do grupo, mesmo com as conclusões sendo apagadas junto."""

import os
from collections.abc import AsyncIterator
from datetime import UTC, date, datetime, timedelta
from uuid import uuid4
from zoneinfo import ZoneInfo

import pytest
from sqlalchemy import text
from sqlalchemy.ext.asyncio import AsyncEngine, AsyncSession, create_async_engine

from tehia.adaptadores.banco.dias_ativos import SqlActiveDays
from tehia.apps.worker.exclusao import montar_apagar_dados
from tehia.modulos.desafios.casos_de_uso.view import ViewChallenges
from tehia.modulos.desafios.dominio.challenge import Challenge, ChallengeId, Topic
from tehia.modulos.desafios.infra.repository import SqlChallengeRepository
from tehia.shared.ids import UsuarioId
from tehia.shared.resultado import Ok

pytestmark = pytest.mark.integracao

ZONE = "America/Sao_Paulo"

_OWNERS = "SELECT id FROM usuarios WHERE canal = 'teste_desafio'"
_CLEANUP = (
    f"DELETE FROM desafios WHERE dono_id IN ({_OWNERS})",  # noqa: S608
    f"DELETE FROM pontos_eventos WHERE usuario_id IN ({_OWNERS})",  # noqa: S608
    "DELETE FROM usuarios WHERE canal = 'teste_desafio'",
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


async def _person(session: AsyncSession, now: datetime) -> UsuarioId:
    user_id = UsuarioId(uuid4())
    await session.execute(
        text(
            "INSERT INTO usuarios (id, canal, telefone, fuso, status, consentiu_em, criado_em) "
            "VALUES (:id, 'teste_desafio', :phone, :zone, 'ativo', :now, :now)"
        ),
        {"id": user_id, "phone": uuid4().hex, "zone": ZONE, "now": now},
    )
    return user_id


async def _completed(session: AsyncSession, user_id: UsuarioId, day: date, now: datetime) -> None:
    await session.execute(
        text(
            "INSERT INTO pontos_eventos (id, usuario_id, tarefa_id, pontos, dia_local, criado_em) "
            "VALUES (:id, :user, :task, 1, :day, :now)"
        ),
        {"id": uuid4(), "user": user_id, "task": uuid4(), "day": day.isoformat(), "now": now},
    )


async def test_deleting_account_keeps_group_total(engine: AsyncEngine) -> None:
    now = datetime.now(UTC)
    today = now.astimezone(ZoneInfo(ZONE)).date()
    started = now - timedelta(days=2)
    async with AsyncSession(engine) as session:
        repository = SqlChallengeRepository(session)
        people = [await _person(session, started) for _ in range(5)]
        owner, leaving = people[0], people[1]
        ids: list[ChallengeId] = []
        for _ in range(2):
            challenge = Challenge(
                id=ChallengeId(uuid4()),
                owner_id=owner,
                topic=Topic.READING,
                duration=7,
                starts_on=today - timedelta(days=2),
                timezone=ZONE,
                capacity=10,
                invite_version=1,
                released=True,
                goal=None,
                next_id=None,
            )
            assert await repository.create(challenge, uuid4().hex, uuid4().hex, started)
            for user_id in people:
                await repository.add_member(challenge.id, user_id, started)
            ids.append(challenge.id)
        await _completed(session, leaving, today - timedelta(days=2), now)
        # Dia ativo só por marcação em um dos desafios: também conta no outro.
        await repository.mark(ids[0], leaving, today - timedelta(days=1), now)

        view = ViewChallenges(repository, SqlActiveDays(session))

        async def totals() -> list[int | None]:
            found = [await view.details(owner, item, now) for item in ids]
            return [item.group_total for item in found if item is not None]

        before = await totals()
        assert before == [2, 2]
        assert await montar_apagar_dados(session)(leaving) == Ok(None)
        assert await totals() == before
        await session.commit()
