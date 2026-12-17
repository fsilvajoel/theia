"""Lembrete no worker com Postgres, respondido por voto de enquete e por número.

Banco e adaptadores SQL reais; canal e fila em memória (sem número real).
"""

from collections.abc import AsyncIterator
from datetime import UTC, datetime, timedelta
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
    TranscricaoIndisponivel,
    criar_worker,
)
from tehia.apps.worker.tarefas import NOME_TAREFA_PROATIVA
from tehia.modulos.captura.casos_de_uso.extrair_tarefas import ExtrairTarefas
from tehia.modulos.conversa.textos.carregador import Textos
from tehia.settings import Settings
from tehia.shared.portas.canal import MensagemRecebida
from tehia.shared.portas.ia import ErroIA
from tehia.shared.portas.mensagens import TIPO_VOTO
from tehia.shared.resultado import Err, Ok, Resultado
from tests.fakes.fake_canal import FakeCanal
from tests.fakes.fake_configuracao import FakeConfiguracao
from tests.fakes.fake_mensagens import FakeMensagensRecebidas

pytestmark = pytest.mark.integracao

WEBHOOK_TASK = "tehia.adaptadores.procrastinate.tarefas.processar_mensagem"
DATABASE_URL = "postgresql+psycopg://tehia:tehia@localhost:5433/tehia"


class _AI:
    def completar(
        self, prompt: str, schema: dict[str, object]
    ) -> Resultado[dict[str, object], ErroIA]:
        when = (datetime.now(UTC) + timedelta(hours=1)).isoformat()
        return Ok({"tarefas": [{"descricao": "comprar pão", "quando": when, "peso": 3}]})

    def classificar_intencao(self, texto: str, intencoes: object) -> Resultado[str, ErroIA]:
        return Err(ErroIA(codigo="ia.nao_usado", mensagem="nao usado"))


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


async def test_reminder_answered_by_poll_vote_and_by_number(engine: AsyncEngine) -> None:
    sessions = async_sessionmaker(engine, class_=AsyncSession, expire_on_commit=False)
    channel, inbox, connector = FakeCanal(), FakeMensagensRecebidas(), InMemoryConnector()
    clock, config = _Clock(), FakeConfiguracao()
    shared = Compartilhadas(
        canal=channel,
        fila=FilaProcrastinate(_settings(), app=App(connector=connector)),
        transcricao=TranscricaoIndisponivel(),
        ia=_AI(),
        relogio=clock,
        config=config,
        textos=Textos.carregar(),
        extrator=ExtrairTarefas(_AI(), config, EventosEmBuffer(), clock),
    )
    app = criar_worker(_settings(), sessoes=sessions, compartilhadas=shared, mensagens=inbox)
    sender = f"55119{uuid4().int % 10**8:08d}@s.whatsapp.net"

    async def receive(content: str, kind: str = "texto") -> None:
        message = MensagemRecebida(
            canal="evolution",
            id_externo=f"poll-{uuid4()}",
            remetente=sender,
            tipo=kind,
            texto=content,
            encaminhada=False,
            recebida_em="",
        )
        assert await inbox.registrar(message)
        await app.tasks[WEBHOOK_TASK].func(mensagem_id=message.id_externo)

    async def run_next_touch() -> None:
        (job,) = [
            job
            for job in connector.jobs.values()
            if job["status"] == "todo" and str(job["queueing_lock"]).startswith("lembrete.")
        ]
        await app.tasks[NOME_TAREFA_PROATIVA].func(**job["args"])
        job["status"] = "succeeded"

    name = f"Ana{uuid4().hex[:8]}"
    for content, kind in (("oi", "texto"), ("1", TIPO_VOTO), (name, "texto"), ("8h", "texto")):
        await receive(content, kind)
    await receive("comprar pão daqui a uma hora")
    await receive("1")

    await run_next_touch()
    assert channel.perguntas_feitas[-1][3] == ("Fiz", "Adiar 15 min", "Hoje não")
    await receive("2", TIPO_VOTO)  # voto de enquete: adia

    await run_next_touch()  # 2º toque, adiado
    assert channel.perguntas_feitas[-1][3] == ("Fiz", "Adiar 15 min", "Hoje não")
    await receive("1")  # número digitado: fiz

    async with sessions() as session:
        rows = await session.execute(
            text(
                "SELECT t.status FROM tarefas t JOIN usuarios u ON u.id = t.usuario_id "
                "WHERE u.nome = :name"
            ),
            {"name": name},
        )
        assert rows.scalar_one() == "feita"

    # "Fiz" repetido não soma de novo (tarefa de peso 3).
    await receive("1")
    async with sessions() as session:
        rows = await session.execute(
            text(
                "SELECT p.pontos FROM pontos_eventos p JOIN usuarios u ON u.id = p.usuario_id "
                "WHERE u.nome = :name"
            ),
            {"name": name},
        )
        assert rows.scalars().all() == [3]
    assert any("3 de 10 pontos" in content for _, content in channel.mensagens_enviadas)
