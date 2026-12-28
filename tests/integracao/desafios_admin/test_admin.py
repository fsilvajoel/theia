"""Operação do teste: liberar pelo código e resumo só com contagens."""

import asyncio
import os
from collections.abc import AsyncIterator
from datetime import UTC, date, datetime, timedelta
from uuid import uuid4

import pytest
from sqlalchemy import text
from sqlalchemy.ext.asyncio import AsyncSession, create_async_engine

from tehia.adaptadores.banco.dias_ativos import SqlActiveDays
from tehia.apps.worker.desafios_admin import Summary, format_summary, main, release, summarize
from tehia.modulos.desafios.casos_de_uso.manage import ManageChallenges
from tehia.modulos.desafios.casos_de_uso.participate import Participation
from tehia.modulos.desafios.dominio.challenge import Challenge, Topic
from tehia.modulos.desafios.infra.repository import SqlChallengeRepository
from tehia.shared.ids import UsuarioId
from tehia.shared.resultado import Ok

pytestmark = pytest.mark.integracao

NOW = datetime(2027, 1, 10, 15, 0, tzinfo=UTC)
TODAY = date(2027, 1, 10)
TIMEZONE = "America/Sao_Paulo"
SECRET = "s" * 32


def _database_url() -> str:
    return os.environ.get(
        "TEHIA_TEST_DATABASE_URL", "postgresql+psycopg://tehia:tehia@localhost:5433/tehia"
    )


@pytest.fixture
async def session() -> AsyncIterator[AsyncSession]:
    """Tabelas do grupo vazias, numa transação desfeita no fim."""
    engine = create_async_engine(_database_url())
    async with AsyncSession(engine) as open_session:
        await open_session.execute(text("DELETE FROM desafios"))
        yield open_session
        await open_session.rollback()
    await engine.dispose()


async def _nickname(session: AsyncSession, user: UsuarioId, nickname: str) -> None:
    await session.execute(
        text("INSERT INTO apelidos (usuario_id, apelido, criado_em) VALUES (:u, :a, :n)"),
        {"u": user, "a": nickname, "n": NOW},
    )


async def _create(session: AsyncSession, owner: UsuarioId, when: datetime) -> Challenge:
    manage = ManageChallenges(SqlChallengeRepository(session), SECRET, SqlActiveDays(session))
    created = await manage.create(owner, TIMEZONE, Topic.STUDY, 7, when.date(), when)
    assert isinstance(created, Ok)
    return created.valor


async def _join(
    session: AsyncSession, challenge: Challenge, user: UsuarioId, when: datetime
) -> None:
    repository = SqlChallengeRepository(session)
    token = await ManageChallenges(repository, SECRET, SqlActiveDays(session)).invite(
        challenge.owner_id, challenge.id
    )
    assert token is not None
    await Participation(repository, SECRET, SqlActiveDays(session)).join(user, token, when)


async def _active(session: AsyncSession, user: UsuarioId, day: date) -> None:
    await session.execute(
        text(
            "INSERT INTO pontos_eventos (id, usuario_id, tarefa_id, pontos, dia_local) "
            "VALUES (:id, :user, :task, 1, :day)"
        ),
        {"id": uuid4(), "user": user, "task": uuid4(), "day": day.isoformat()},
    )


async def _code(session: AsyncSession, challenge: Challenge) -> str:
    return await SqlChallengeRepository(session).release_code(challenge.id)


async def test_release_changes_capacity_and_start_once(session: AsyncSession) -> None:
    owner = UsuarioId(uuid4())
    await _create(session, owner, NOW)
    pending = await _create(session, owner, NOW)
    code = await _code(session, pending)
    later = NOW + timedelta(days=2)

    released = await release(session, f" {code.lower()} ", later)
    assert released is not None
    assert (released.capacity, released.released, released.starts_on) == (
        10,
        True,
        TODAY + timedelta(days=2),
    )

    again = await release(session, code, NOW + timedelta(days=5))
    assert again == released


async def test_release_unknown_code_changes_nothing(session: AsyncSession) -> None:
    assert await release(session, "NAOEXISTE", NOW) is None


async def test_summary_counts(session: AsyncSession) -> None:
    owner, returned, gone, recent = (UsuarioId(uuid4()) for _ in range(4))
    for index, user in enumerate((owner, returned, gone, recent)):
        await _nickname(session, user, f"pessoa{index}_{uuid4().hex[:8]}")
    start = NOW - timedelta(days=4)

    first = await _create(session, owner, start)
    await _join(session, first, returned, start)
    await _join(session, first, gone, start)
    second = await _create(session, owner, start)
    await _create(session, owner, start)  # fica aguardando liberação
    await release(session, await _code(session, second), start)
    await _join(session, second, recent, NOW - timedelta(days=2))  # último dia de entrada

    # Entrada em 06/01: o 3º dia é 08/01.
    await _active(session, owner, date(2027, 1, 8))
    await session.execute(
        text(
            "INSERT INTO marcacoes (id, desafio_id, usuario_id, dia, criada_em) "
            "VALUES (:id, :challenge, :user, :day, :now)"
        ),
        {
            "id": uuid4(),
            "challenge": first.id,
            "user": returned,
            "day": date(2027, 1, 8),
            "now": NOW,
        },
    )
    await _active(session, gone, date(2027, 1, 7))

    summary = await summarize(session, NOW)

    assert summary == Summary(
        groups=3,
        people=4,
        eligible_third_day=3,
        returned_third_day=2,
        accepted_per_challenge=(2, 1, 0),
        paid_releases=1,
    )


async def test_third_day_only_counts_after_it_ends(session: AsyncSession) -> None:
    owner = UsuarioId(uuid4())
    await _create(session, owner, NOW - timedelta(days=2))
    await _active(session, owner, TODAY)

    today = await summarize(session, NOW)
    tomorrow = await summarize(session, NOW + timedelta(days=1))

    assert (today.eligible_third_day, today.returned_third_day) == (0, 0)
    assert (tomorrow.eligible_third_day, tomorrow.returned_third_day) == (1, 1)


async def test_summary_text_has_only_counts(session: AsyncSession) -> None:
    owner = UsuarioId(uuid4())
    nickname = f"segredo_{uuid4().hex[:8]}"
    await _nickname(session, owner, nickname)
    challenge = await _create(session, owner, NOW)

    printed = format_summary(await summarize(session, NOW))

    assert nickname not in printed
    assert "@" not in printed
    assert str(owner) not in printed
    assert str(challenge.id) not in printed
    assert await _code(session, challenge) not in printed


async def test_summary_of_empty_database(session: AsyncSession) -> None:
    summary = await summarize(session, NOW)

    assert summary == Summary(0, 0, 0, 0, (), 0)
    assert "Convites aceitos por desafio: nenhum desafio" in format_summary(summary)


@pytest.fixture
def cli_environment(monkeypatch: pytest.MonkeyPatch) -> None:
    for name, value in (
        ("DATABASE_URL", _database_url()),
        ("EVOLUTION_API_KEY", "teste"),
        ("WEBHOOK_APIKEY", "teste"),
        ("CHAVE_MESTRA", "teste"),
    ):
        monkeypatch.setenv(name, value)


@pytest.mark.usefixtures("cli_environment")
def test_cli_unknown_code_exits_1_with_neutral_message(
    capsys: pytest.CaptureFixture[str],
) -> None:
    assert main(["liberar", "NAOEXISTE"]) == 1

    captured = capsys.readouterr()
    assert captured.out == ""
    assert captured.err.strip() == "Código não encontrado."


@pytest.mark.usefixtures("cli_environment")
def test_cli_releases_commits_and_summarizes(capsys: pytest.CaptureFixture[str]) -> None:
    owner = UsuarioId(uuid4())

    async def seed() -> tuple[Challenge, str]:
        engine = create_async_engine(_database_url())
        async with AsyncSession(engine, expire_on_commit=False) as open_session:
            challenge = await _create(open_session, owner, NOW)
            code = await _code(open_session, challenge)
            await open_session.commit()
        await engine.dispose()
        return challenge, code

    async def finish(challenge: Challenge) -> int:
        engine = create_async_engine(_database_url())
        async with AsyncSession(engine) as open_session:
            found = await SqlChallengeRepository(open_session).get(challenge.id)
            assert found is not None
            await SqlChallengeRepository(open_session).delete(challenge.id)
            await open_session.commit()
        await engine.dispose()
        return found.capacity

    challenge, code = asyncio.run(seed())
    try:
        assert main(["liberar", code]) == 0
        assert main(["resumo"]) == 0
    finally:
        capacity = asyncio.run(finish(challenge))

    assert capacity == 10
    output = capsys.readouterr().out
    assert "Desafio liberado: 10 vagas" in output
    assert "Grupos: " in output
    assert code not in output
