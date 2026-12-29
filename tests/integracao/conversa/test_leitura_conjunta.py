"""Identificação, estado e perguntas abertas saem de uma única ida ao banco."""

from collections.abc import AsyncIterator
from datetime import UTC, datetime, timedelta
from uuid import uuid4

import pytest
from sqlalchemy import delete, event
from sqlalchemy.ext.asyncio import AsyncEngine, AsyncSession, async_sessionmaker

from tehia.adaptadores.banco.sessao import criar_engine
from tehia.apps.worker.snapshot import ConversationReads, build_conversation_reads
from tehia.modulos.usuarios.usuario.infra.modelo import UsuarioModelo
from tehia.settings import Settings
from tehia.shared.conversa.acoes import ChaveTexto, Perguntar
from tehia.shared.ids import PerguntaId

pytestmark = [pytest.mark.integracao, pytest.mark.asyncio]

NOW = datetime(2026, 12, 11, 19, 0, 0, tzinfo=UTC)
PHONE = "+5511777555555"


class _Statements:
    def __init__(self, engine: AsyncEngine) -> None:
        self.count = 0
        event.listen(engine.sync_engine, "before_cursor_execute", self._add)

    def _add(self, *_args: object) -> None:
        self.count += 1


@pytest.fixture
async def database() -> AsyncIterator[tuple[async_sessionmaker[AsyncSession], _Statements]]:
    settings = Settings(
        DATABASE_URL="postgresql+psycopg://tehia:tehia@localhost:5433/tehia",
        EVOLUTION_API_KEY="x",
        WEBHOOK_APIKEY="x",
        CHAVE_MESTRA="x",
    )
    engine = criar_engine(settings)
    sessions = async_sessionmaker(engine, class_=AsyncSession, expire_on_commit=False)

    async def erase() -> None:
        async with sessions() as session:
            await session.execute(delete(UsuarioModelo).where(UsuarioModelo.telefone == PHONE))
            await session.commit()

    await erase()
    yield sessions, _Statements(engine)
    await erase()
    await engine.dispose()


def _question(expires_at: datetime) -> Perguntar:
    return Perguntar(
        pergunta_id=PerguntaId(uuid4()),
        chave=ChaveTexto("geral.midia"),
        opcoes=(),
        fluxo="lembrete",
        expira_em=expires_at,
    )


async def _seed(reads: ConversationReads) -> tuple[PerguntaId, PerguntaId]:
    user = await reads.identity.identificar("whatsapp", PHONE, NOW)
    await reads.states.salvar(user.id, "captura", "peso", {}, NOW)
    older, newer = (_question(NOW + timedelta(hours=1)) for _ in range(2))
    await reads.questions.registrar(user.id, older, ("sim", "não"), NOW - timedelta(minutes=2))
    await reads.questions.registrar(user.id, newer, ("sim", "não"), NOW - timedelta(minutes=1))
    expired = _question(NOW - timedelta(seconds=1))
    await reads.questions.registrar(user.id, expired, ("sim", "não"), NOW)
    await reads.unit_of_work.commit()
    return older.pergunta_id, newer.pergunta_id


@pytest.mark.parametrize("linking_on", [False, True])
async def test_one_round_trip_brings_user_state_and_open_questions(
    database: tuple[async_sessionmaker[AsyncSession], _Statements], linking_on: bool
) -> None:
    sessions, statements = database
    async with sessions() as session:
        older, newer = await _seed(build_conversation_reads(session, linking_on))

    async with sessions() as session:
        reads = build_conversation_reads(session, linking_on)
        before = statements.count
        user = await reads.identity.identificar("whatsapp", PHONE, NOW)
        state = await reads.states.obter(user.id, NOW)
        opened = await reads.questions.abertas(user.id, NOW)

    assert statements.count - before == 1
    assert (user.status, user.destino, user.consented) == ("novo", PHONE, False)
    assert state is not None
    assert (state.fluxo, state.passo) == ("captura", "peso")
    assert [q.pergunta_id for q in opened] == [newer, older]


async def test_expired_state_is_ignored(
    database: tuple[async_sessionmaker[AsyncSession], _Statements],
) -> None:
    sessions, _ = database
    async with sessions() as session:
        await _seed(build_conversation_reads(session, False))
    later = NOW + timedelta(days=30)
    async with sessions() as session:
        reads = build_conversation_reads(session, False)
        user = await reads.identity.identificar("whatsapp", PHONE, later)

        assert await reads.states.obter(user.id, later) is None
        assert await reads.questions.abertas(user.id, later) == []


@pytest.mark.parametrize("write", ["commit", "state"])
async def test_a_write_forgets_what_was_read_ahead(
    database: tuple[async_sessionmaker[AsyncSession], _Statements], write: str
) -> None:
    sessions, statements = database
    async with sessions() as session:
        await _seed(build_conversation_reads(session, False))
    async with sessions() as session:
        reads = build_conversation_reads(session, False)
        user = await reads.identity.identificar("whatsapp", PHONE, NOW)
        if write == "commit":
            await reads.unit_of_work.commit()
        else:
            await reads.states.limpar(user.id)
        before = statements.count
        state = await reads.states.obter(user.id, NOW)
        await reads.questions.abertas(user.id, NOW)

    assert statements.count - before == 2
    assert (state is None) == (write == "state")


async def test_without_preload_each_read_goes_to_the_database(
    database: tuple[async_sessionmaker[AsyncSession], _Statements],
) -> None:
    sessions, statements = database
    async with sessions() as session:
        await _seed(build_conversation_reads(session, False))
    async with sessions() as session:
        reads = build_conversation_reads(session, False, preload=False)
        before = statements.count
        user = await reads.identity.identificar("whatsapp", PHONE, NOW)
        await reads.states.obter(user.id, NOW)
        await reads.questions.abertas(user.id, NOW)

    assert statements.count - before == 3
