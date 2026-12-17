"""6.3: entrada por ``ENTRAR <codigo>`` no worker com Postgres atribui a quem convidou.

Banco e adaptadores SQL reais; canal e fila em memória (sem número real).
"""

from collections.abc import AsyncIterator
from datetime import UTC, datetime
from uuid import uuid4

import pytest
from procrastinate import App
from procrastinate.testing import InMemoryConnector
from sqlalchemy import text
from sqlalchemy.ext.asyncio import AsyncEngine, AsyncSession, async_sessionmaker

from tehia.adaptadores.banco.sessao import criar_engine
from tehia.adaptadores.procrastinate.fila import FilaProcrastinate
from tehia.apps.worker.composicao import (
    Compartilhadas,
    EventosEmBuffer,
    IAIndisponivel,
    TranscricaoIndisponivel,
    criar_worker,
)
from tehia.apps.worker.invites import montar_invites
from tehia.modulos.captura.casos_de_uso.extrair_tarefas import ExtrairTarefas
from tehia.modulos.conversa.textos.carregador import Textos
from tehia.modulos.usuarios.usuario.infra.identidade import IdentidadeSQL
from tehia.settings import Settings
from tehia.shared.portas.canal import MensagemRecebida
from tests.fakes.fake_canal import FakeCanal
from tests.fakes.fake_configuracao import FakeConfiguracao
from tests.fakes.fake_mensagens import FakeMensagensRecebidas

pytestmark = pytest.mark.integracao

WEBHOOK_TASK = "tehia.adaptadores.procrastinate.tarefas.processar_mensagem"
DATABASE_URL = "postgresql+psycopg://tehia:tehia@localhost:5433/tehia"


class _Clock:
    def agora(self) -> datetime:
        return datetime.now(UTC)


def _settings() -> Settings:
    return Settings(
        DATABASE_URL=DATABASE_URL,
        EVOLUTION_API_KEY="x",
        WEBHOOK_APIKEY="x",
        CHAVE_MESTRA="x",
    )


@pytest.fixture
async def engine() -> AsyncIterator[AsyncEngine]:
    database = criar_engine(_settings())
    yield database
    await database.dispose()


def _sender() -> str:
    return f"55119{uuid4().int % 10**8:08d}@s.whatsapp.net"


async def test_entry_by_code_is_attributed_to_the_inviter(engine: AsyncEngine) -> None:
    sessions = async_sessionmaker(engine, class_=AsyncSession, expire_on_commit=False)
    channel, inbox, clock = FakeCanal(), FakeMensagensRecebidas(), _Clock()
    config, ai = FakeConfiguracao(), IAIndisponivel()
    shared = Compartilhadas(
        canal=channel,
        fila=FilaProcrastinate(_settings(), app=App(connector=InMemoryConnector())),
        transcricao=TranscricaoIndisponivel(),
        ia=ai,
        relogio=clock,
        config=config,
        textos=Textos.carregar(),
        extrator=ExtrairTarefas(ai, config, EventosEmBuffer(), clock),
    )
    app = criar_worker(_settings(), sessoes=sessions, compartilhadas=shared, mensagens=inbox)
    inviter_phone, friend_phone = _sender(), _sender()

    async with sessions() as session:
        inviter = await IdentidadeSQL(session).identificar(
            "evolution", inviter_phone, clock.agora()
        )
        code = await montar_invites(session).get_or_create_code(inviter.id, clock.agora())
        await session.commit()

    for content in (f"ENTRAR {code}", "1"):
        message = MensagemRecebida(
            canal="evolution",
            id_externo=f"invite-{uuid4()}",
            remetente=friend_phone,
            tipo="texto",
            texto=content,
            encaminhada=False,
            recebida_em="",
        )
        assert await inbox.registrar(message)
        await app.tasks[WEBHOOK_TASK].func(mensagem_id=message.id_externo)

    async with sessions() as session:
        friend = await IdentidadeSQL(session).identificar("evolution", friend_phone, clock.agora())
        rows = await session.execute(
            text("SELECT convidante_id FROM entradas_convite WHERE convidado_id = :u"),
            {"u": friend.id},
        )
        assert rows.scalars().all() == [inviter.id]
