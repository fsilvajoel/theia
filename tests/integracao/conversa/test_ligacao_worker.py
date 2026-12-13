"""Ponta a ponta no worker: pendente do webhook → motor com adaptadores SQL reais.

Canal, IA e fila são fakes (sem rede); banco é o Postgres de teste.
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
    TranscricaoIndisponivel,
    criar_worker,
)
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


def _settings() -> Settings:
    return Settings(
        DATABASE_URL="postgresql+psycopg://tehia:tehia@localhost:5433/tehia",
        EVOLUTION_API_KEY="x",
        WEBHOOK_APIKEY="x",
        CHAVE_MESTRA="x",
    )


class _IA:
    def completar(
        self, prompt: str, schema: dict[str, object]
    ) -> Resultado[dict[str, object], ErroIA]:
        return Ok({"tarefas": [{"descricao": "comprar pão", "quando": None, "peso": 1}]})

    def classificar_intencao(self, texto: str, intencoes: object) -> Resultado[str, ErroIA]:
        return Err(ErroIA(codigo="ia.nao_usado", mensagem="nao usado"))


class _Relogio:
    def agora(self) -> datetime:
        return datetime.now(UTC)


@pytest.fixture
async def engine() -> AsyncIterator[AsyncEngine]:
    motor = criar_engine(_settings())
    yield motor
    await motor.dispose()


async def test_mensagens_do_webhook_passam_pelo_motor_ate_salvar_a_tarefa(
    engine: AsyncEngine,
) -> None:
    settings = _settings()
    sessoes = async_sessionmaker(engine, class_=AsyncSession, expire_on_commit=False)
    canal, mensagens = FakeCanal(), FakeMensagensRecebidas()
    relogio, config = _Relogio(), FakeConfiguracao()
    compartilhadas = Compartilhadas(
        canal=canal,
        fila=FilaProcrastinate(settings, app=App(connector=InMemoryConnector())),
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
    tarefa = app.tasks[TAREFA_WEBHOOK]
    remetente = f"55119{uuid4().int % 10**8:08d}@s.whatsapp.net"
    nome = f"Ana{uuid4().hex[:8]}"

    async def receber(texto: str, tipo: str = "texto") -> None:
        mensagem = MensagemRecebida(
            canal="evolution",
            id_externo=f"lig-{uuid4()}",
            remetente=remetente,
            tipo=tipo,
            texto=texto,
            encaminhada=False,
            recebida_em="",
        )
        assert await mensagens.registrar(mensagem)
        await tarefa.func(mensagem_id=mensagem.id_externo)

    textos = Textos.carregar().textos

    await receber("oi")
    assert len(canal.perguntas_feitas) == 1  # consentimento
    await receber("1", tipo=TIPO_VOTO)  # voto da enquete
    assert canal.mensagens_enviadas[-1][1] == textos["onboarding.pedir_nome"]
    await receber(nome)
    await receber("8h")
    assert canal.mensagens_enviadas[-1][1] == textos["onboarding.concluido"]

    await receber("comprar pão amanhã")
    assert len(canal.perguntas_feitas) == 2  # confirmação da captura
    await receber("1")
    assert canal.mensagens_enviadas[-1][1] == textos["captura.salvo"]

    # RepositorioTarefasSQL só faz flush (TD-01): a tarefa só persiste se a
    # unidade de trabalho do job fizer o commit. Lê numa sessão nova.
    async with sessoes() as sessao:
        linhas = await sessao.execute(
            text(
                "SELECT t.texto, t.peso, t.status FROM tarefas t "
                "JOIN usuarios u ON u.id = t.usuario_id "
                "WHERE u.nome = :nome AND u.status = 'ativo'"
            ),
            {"nome": nome},
        )
        assert [tuple(linha) for linha in linhas.all()] == [("comprar pão", 1, "pendente")]
    assert mensagens.pendentes == {}
