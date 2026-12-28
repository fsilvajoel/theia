"""Repositório dos desafios sobre o Postgres: unicidade, saída, dia ativo e privacidade."""

from collections.abc import AsyncIterator
from datetime import timedelta
from typing import Final
from uuid import UUID, uuid4

import pytest
from sqlalchemy import text
from sqlalchemy.ext.asyncio import AsyncEngine, AsyncSession

from tehia.adaptadores.banco.dias_ativos import SqlActiveDays
from tehia.apps.worker.exclusao import montar_apagar_dados
from tehia.modulos.desafios.dominio.challenge import ChallengeId
from tehia.modulos.desafios.infra.repository import SqlChallengeRepository
from tehia.shared.ids import UsuarioId
from tehia.shared.resultado import Ok
from tests.integracao.web.support import World

from .support import NOW, TODAY, add_challenge, add_person, open_engine

pytestmark = pytest.mark.integracao

_GROUP_TABLES: Final = ("desafios", "participacoes", "marcacoes", "reacoes")
# Tipos que não comportam texto; qualquer outro conta como coluna de texto.
_CLOSED_TYPES: Final = frozenset(
    {"uuid", "smallint", "integer", "bigint", "boolean", "date", "timestamp with time zone"}
)


@pytest.fixture
async def engine() -> AsyncIterator[AsyncEngine]:
    async with open_engine() as created:
        yield created


@pytest.fixture
async def session(engine: AsyncEngine) -> AsyncIterator[AsyncSession]:
    """Sessão sem commit automático: o que o teste não confirmar é desfeito."""
    async with AsyncSession(engine) as opened:
        yield opened


async def _mark_id(session: AsyncSession, challenge_id: ChallengeId, user_id: UsuarioId) -> UUID:
    found = await session.execute(
        text("SELECT id FROM marcacoes WHERE desafio_id = :c AND usuario_id = :u"),
        {"c": challenge_id, "u": user_id},
    )
    return UUID(str(found.scalar_one()))


async def _marks(session: AsyncSession, challenge_id: ChallengeId) -> list[UsuarioId]:
    found = await session.execute(
        text("SELECT usuario_id FROM marcacoes WHERE desafio_id = :c"), {"c": challenge_id}
    )
    return [UsuarioId(value) for value in found.scalars()]


async def _claps(session: AsyncSession, challenge_id: ChallengeId) -> set[tuple[UUID, UUID]]:
    """Pares (quem marcou, quem reagiu) do desafio."""
    found = await session.execute(
        text(
            "SELECT m.usuario_id, r.usuario_id FROM reacoes r "
            "JOIN marcacoes m ON m.id = r.marcacao_id WHERE m.desafio_id = :c"
        ),
        {"c": challenge_id},
    )
    return {(row[0], row[1]) for row in found}


async def test_second_mark_of_same_day_creates_nothing(session: AsyncSession) -> None:
    ana = await add_person(session)
    challenge_id = await add_challenge(session, [(ana, NOW)])
    repository = SqlChallengeRepository(session)
    assert await repository.mark(challenge_id, ana, TODAY, NOW) is True
    assert await repository.mark(challenge_id, ana, TODAY, NOW + timedelta(hours=1)) is False
    assert await _marks(session, challenge_id) == [ana]


async def test_removing_member_erases_marks_and_claps_both_ways(session: AsyncSession) -> None:
    ana, leo, rui = [await add_person(session) for _ in range(3)]
    members = [(ana, NOW), (leo, NOW), (rui, NOW)]
    group = await add_challenge(session, members)
    other = await add_challenge(session, members)
    repository = SqlChallengeRepository(session)
    for challenge_id in (group, other):
        for user_id in (ana, leo, rui):
            assert await repository.mark(challenge_id, user_id, TODAY, NOW)
        for author, fan in ((ana, leo), (leo, ana), (ana, rui)):
            mark_id = await _mark_id(session, challenge_id, author)
            assert await repository.clap(challenge_id, mark_id, fan, True)

    await repository.remove_member(group, leo)

    assert sorted(await _marks(session, group)) == sorted([ana, rui])
    assert await _claps(session, group) == {(ana, rui)}
    assert [m.user_id for m in await repository.members(group)].count(leo) == 0
    # O outro desafio fica como estava.
    assert sorted(await _marks(session, other)) == sorted([ana, leo, rui])
    assert await _claps(session, other) == {(ana, leo), (leo, ana), (ana, rui)}


async def test_task_and_mark_of_same_local_day_are_one_day(world: World) -> None:
    person = await world.person("lia")
    # 27/12 15h em UTC já é dia 28 em Auckland.
    await world.set_timezone(person, "Pacific/Auckland")
    local_today = TODAY + timedelta(days=1)
    body = {"topic": "leitura", "duration": 7, "starts_on": local_today.isoformat()}
    created = await person.post("/desafios", body)
    assert created.status_code == 201, created.text

    assert (await person.done(await person.create_task("ler um capítulo"))).status_code == 200
    marked = await person.post(
        f"/desafios/{created.json()['id']}/marcar", {"day": local_today.isoformat()}
    )
    assert marked.status_code == 200, marked.text

    async with AsyncSession(world.engine) as session:
        found = await SqlActiveDays(session).days_by_user(
            [person.user_id], TODAY - timedelta(days=7), TODAY + timedelta(days=7)
        )
    assert found == {person.user_id: frozenset({local_today})}
    assert marked.json()["active_days"] == 1


async def test_active_days_joins_both_sources(session: AsyncSession) -> None:
    ana = await add_person(session)
    challenge_id = await add_challenge(session, [(ana, NOW)])
    repository = SqlChallengeRepository(session)
    both, only_task, only_mark = (TODAY + timedelta(days=n) for n in range(3))
    for day in (both, only_task):
        await session.execute(
            text(
                "INSERT INTO pontos_eventos (id, usuario_id, tarefa_id, pontos, dia_local, "
                "criado_em) VALUES (:id, :u, :task, 1, :day, :now)"
            ),
            {"id": uuid4(), "u": ana, "task": uuid4(), "day": day.isoformat(), "now": NOW},
        )
    for day in (both, only_mark):
        assert await repository.mark(challenge_id, ana, day, NOW)
    found = await SqlActiveDays(session).days_by_user([ana], both, only_mark)
    assert found == {ana: frozenset({both, only_task, only_mark})}


async def test_deleting_owner_account_passes_challenge_on(engine: AsyncEngine) -> None:
    async with AsyncSession(engine) as session:
        ana, leo, rui = [await add_person(session) for _ in range(3)]
        # ``rui`` é inserido antes, mas ``leo`` entrou primeiro.
        challenge_id = await add_challenge(
            session,
            [(ana, NOW), (rui, NOW + timedelta(hours=2)), (leo, NOW + timedelta(hours=1))],
        )
        await session.commit()
        assert await montar_apagar_dados(session)(ana) == Ok(None)

    async with AsyncSession(engine) as session:
        row = (
            await session.execute(
                text("SELECT dono_id, criador_id FROM desafios WHERE id = :c"), {"c": challenge_id}
            )
        ).one()
        members = await SqlChallengeRepository(session).members(challenge_id)
    assert (row.dono_id, row.criador_id) == (leo, None)
    assert [member.user_id for member in members] == [leo, rui]


async def test_group_tables_have_no_free_text(session: AsyncSession) -> None:
    found = await session.execute(
        text(
            "SELECT table_name, column_name, data_type FROM information_schema.columns "
            "WHERE table_schema = current_schema() AND table_name = ANY(:tables)"
        ),
        {"tables": list(_GROUP_TABLES)},
    )
    rows = found.all()
    assert {row.table_name for row in rows} == set(_GROUP_TABLES)
    text_columns = {
        (row.table_name, row.column_name) for row in rows if row.data_type not in _CLOSED_TYPES
    }
    assert text_columns == {
        ("desafios", name) for name in ("assunto", "fuso", "convite_resumo", "codigo_liberacao")
    }
