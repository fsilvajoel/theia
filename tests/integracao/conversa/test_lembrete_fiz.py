"""Resposta "Fiz" no worker com Postgres: nenhum job do lembrete sobra e o retry não repete nada.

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

TAREFA_WEBHOOK = "tehia.adaptadores.procrastinate.tarefas.processar_mensagem"


class _IA:
    def completar(
        self, prompt: str, schema: dict[str, object]
    ) -> Resultado[dict[str, object], ErroIA]:
        quando = (datetime.now(UTC) + timedelta(hours=1)).isoformat()
        return Ok({"tarefas": [{"descricao": "comprar pão", "quando": quando, "peso": 1}]})

    def classificar_intencao(self, texto: str, intencoes: object) -> Resultado[str, ErroIA]:
        return Err(ErroIA(codigo="ia.nao_usado", mensagem="nao usado"))


class _Relogio:
    def agora(self) -> datetime:
        return datetime.now(UTC)


@pytest.fixture
async def engine() -> AsyncIterator[AsyncEngine]:
    motor = criar_engine(
        Settings(
            DATABASE_URL="postgresql+psycopg://tehia:tehia@localhost:5433/tehia",
            EVOLUTION_API_KEY="x",
            WEBHOOK_APIKEY="x",
            CHAVE_MESTRA="x",
        )
    )
    yield motor
    await motor.dispose()


async def test_fiz_cancela_os_jobs_e_o_retry_nao_duplica(engine: AsyncEngine) -> None:
    settings = Settings(
        DATABASE_URL="postgresql+psycopg://tehia:tehia@localhost:5433/tehia",
        EVOLUTION_API_KEY="x",
        WEBHOOK_APIKEY="x",
        CHAVE_MESTRA="x",
    )
    sessoes = async_sessionmaker(engine, class_=AsyncSession, expire_on_commit=False)
    canal, mensagens, conector = FakeCanal(), FakeMensagensRecebidas(), InMemoryConnector()
    relogio, config = _Relogio(), FakeConfiguracao()
    compartilhadas = Compartilhadas(
        canal=canal,
        fila=FilaProcrastinate(settings, app=App(connector=conector)),
        transcricao=TranscricaoIndisponivel(),
        ia=_IA(),
        relogio=relogio,
        config=config,
        textos=Textos.carregar(),
        extrator=ExtrairTarefas(_IA(), config, EventosEmBuffer(), relogio),
    )
    app = criar_worker(
        settings, sessoes=sessoes, compartilhadas=compartilhadas, mensagens=mensagens
    )
    remetente = f"55119{uuid4().int % 10**8:08d}@s.whatsapp.net"

    async def receber(texto: str, tipo: str = "texto") -> str:
        mensagem = MensagemRecebida(
            canal="evolution",
            id_externo=f"fiz-{uuid4()}",
            remetente=remetente,
            tipo=tipo,
            texto=texto,
            encaminhada=False,
            recebida_em="",
        )
        assert await mensagens.registrar(mensagem)
        await app.tasks[TAREFA_WEBHOOK].func(mensagem_id=mensagem.id_externo)
        return mensagem.id_externo

    def jobs_do_lembrete(status: str) -> list[str]:
        return [
            str(job["queueing_lock"])
            for job in conector.jobs.values()
            if job["status"] == status and str(job["queueing_lock"]).startswith("lembrete.")
        ]

    nome = f"Ana{uuid4().hex[:8]}"
    for texto, tipo in (("oi", "texto"), ("1", TIPO_VOTO), (nome, "texto"), ("8h", "texto")):
        await receber(texto, tipo)
    await receber("comprar pão daqui a uma hora")
    await receber("1")

    (primeiro,) = [
        job for job in conector.jobs.values() if str(job["queueing_lock"]).startswith("lembrete.")
    ]
    await app.tasks[NOME_TAREFA_PROATIVA].func(**primeiro["args"])
    primeiro["status"] = "succeeded"
    assert len(jobs_do_lembrete("todo")) == 1  # o 2º toque

    resposta = await receber("1")
    assert jobs_do_lembrete("todo") == []
    cancelados = jobs_do_lembrete("cancelled")
    perguntas, enviadas = len(canal.perguntas_feitas), len(canal.mensagens_enviadas)

    await app.tasks[TAREFA_WEBHOOK].func(mensagem_id=resposta)

    assert jobs_do_lembrete("todo") == []
    assert jobs_do_lembrete("cancelled") == cancelados
    assert (len(canal.perguntas_feitas), len(canal.mensagens_enviadas)) == (perguntas, enviadas)
    async with sessoes() as sessao:
        linhas = await sessao.execute(
            text(
                "SELECT t.status FROM tarefas t JOIN usuarios u ON u.id = t.usuario_id "
                "WHERE u.nome = :nome"
            ),
            {"nome": nome},
        )
        assert linhas.scalar_one() == "feita"
