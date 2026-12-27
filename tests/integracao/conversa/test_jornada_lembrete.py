"""Jornada única: onboarding, captura de tarefa e lembrete respondido por enquete e número.

Banco e adaptadores SQL reais; canal e fila em memória (sem número real).
Funde test_ligacao_worker, test_lembrete_fiz e test_reminder_poll_and_number
em uma só jornada (um onboarding), preservando os asserts distintos de cada uma.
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
from tehia.apps.worker.exclusao import montar_apagar_dados
from tehia.apps.worker.tarefas import NOME_TAREFA_PROATIVA
from tehia.modulos.captura.casos_de_uso.extrair_tarefas import ExtrairTarefas
from tehia.modulos.conversa.textos.carregador import Textos
from tehia.settings import Settings
from tehia.shared.ids import UsuarioId
from tehia.shared.portas.canal import MensagemRecebida
from tehia.shared.portas.ia import ErroIA
from tehia.shared.portas.mensagens import TIPO_VOTO
from tehia.shared.resultado import Err, Ok, Resultado
from tests.fakes.fake_canal import FakeCanal
from tests.fakes.fake_configuracao import FakeConfiguracao
from tests.fakes.fake_mensagens import FakeMensagensRecebidas

pytestmark = pytest.mark.integracao

TAREFA_WEBHOOK = "tehia.adaptadores.procrastinate.tarefas.processar_mensagem"
DATABASE_URL = "postgresql+psycopg://tehia:tehia@localhost:5433/tehia"


def _settings() -> Settings:
    return Settings(
        DATABASE_URL=DATABASE_URL,
        EVOLUTION_API_KEY="x",
        WEBHOOK_APIKEY="x",
        CHAVE_MESTRA="x",
    )


class _IA:
    def completar(
        self, prompt: str, schema: dict[str, object]
    ) -> Resultado[dict[str, object], ErroIA]:
        quando = (datetime.now(UTC) + timedelta(hours=1)).isoformat()
        return Ok({"tarefas": [{"descricao": "comprar pão", "quando": quando, "peso": 3}]})

    def classificar_intencao(self, texto: str, intencoes: object) -> Resultado[str, ErroIA]:
        return Err(ErroIA(codigo="ia.nao_usado", mensagem="nao usado"))


class _Relogio:
    """Relógio num dia único e futuro: o limite diário de entrada da turma não vê outros testes."""

    def __init__(self) -> None:
        self._dia = timedelta(days=400 + uuid4().int % 3000)

    def agora(self) -> datetime:
        return datetime.now(UTC) + self._dia


@pytest.fixture
async def engine() -> AsyncIterator[AsyncEngine]:
    motor = criar_engine(_settings())
    yield motor
    await motor.dispose()


@pytest.fixture
async def sessoes(engine: AsyncEngine) -> async_sessionmaker[AsyncSession]:
    return async_sessionmaker(engine, class_=AsyncSession, expire_on_commit=False)


@pytest.fixture
async def nome(sessoes: async_sessionmaker[AsyncSession]) -> AsyncIterator[str]:
    """Nome único da pessoa da jornada; no fim apaga só os dados dela (LGPD), sem DELETE global."""
    nome = f"Ana{uuid4().hex[:8]}"
    yield nome
    async with sessoes() as sessao:
        linhas = await sessao.execute(
            text("SELECT id FROM usuarios WHERE nome = :nome"), {"nome": nome}
        )
        ids = [UsuarioId(linha.id) for linha in linhas.all()]
    for usuario_id in ids:
        async with sessoes() as sessao:
            await montar_apagar_dados(sessao)(usuario_id)


async def test_jornada_onboarding_captura_e_lembrete(
    sessoes: async_sessionmaker[AsyncSession], nome: str
) -> None:
    """Onboarding → captura → lembrete (voto de enquete adiando, depois "Fiz" por número)."""
    settings = _settings()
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
            id_externo=f"jornada-{uuid4()}",
            remetente=remetente,
            tipo=tipo,
            texto=texto,
            encaminhada=False,
            recebida_em="",
        )
        assert await mensagens.registrar(mensagem)
        await app.tasks[TAREFA_WEBHOOK].func(mensagem_id=mensagem.id_externo)
        return str(mensagem.id_externo)

    def jobs_do_lembrete(status: str) -> list[str]:
        return [
            str(job["queueing_lock"])
            for job in conector.jobs.values()
            if job["status"] == status and str(job["queueing_lock"]).startswith("lembrete.")
        ]

    textos = Textos.carregar().textos

    # --- onboarding: consentimento, nome e horário de check-in -------------
    await receber("oi")
    assert len(canal.perguntas_feitas) == 1  # consentimento
    await receber("1", tipo=TIPO_VOTO)  # voto da enquete
    assert canal.mensagens_enviadas[-1][1] == textos["onboarding.pedir_nome"]
    await receber(nome)
    await receber("8h")
    assert canal.mensagens_enviadas[-1][1] == textos["onboarding.concluido"]

    # --- captura: confirmação e salvamento da tarefa -----------------------
    await receber("comprar pão daqui a uma hora")
    assert len(canal.perguntas_feitas) == 2  # confirmação da captura
    await receber("1")
    assert canal.mensagens_enviadas[-1][1] == textos["captura.salvo"]

    # A tarefa só persiste com o commit da unidade de trabalho do job (TD-01):
    # lê numa sessão nova.
    async with sessoes() as sessao:
        linhas = await sessao.execute(
            text(
                "SELECT t.texto, t.peso, t.status FROM tarefas t "
                "JOIN usuarios u ON u.id = t.usuario_id "
                "WHERE u.nome = :nome AND u.status = 'ativo'"
            ),
            {"nome": nome},
        )
        assert [tuple(linha) for linha in linhas.all()] == [("Comprar pão", 3, "pendente")]
    assert mensagens.pendentes == {}

    # --- lembrete: 1º toque enviado ----------------------------------------
    (primeiro,) = [
        job for job in conector.jobs.values() if str(job["queueing_lock"]).startswith("lembrete.")
    ]
    assert primeiro["status"] == "todo"
    await app.tasks[NOME_TAREFA_PROATIVA].func(**primeiro["args"])
    primeiro["status"] = "succeeded"
    assert len(jobs_do_lembrete("todo")) == 1  # o 2º toque
    assert canal.perguntas_feitas[-1][3] == ("Fiz", "Adiar 15 min", "Hoje não")

    # voto de enquete: adia (2) — cancela o toque pendente e agenda o adiado
    await receber("2", TIPO_VOTO)

    # 2º toque, adiado
    (segundo,) = [
        job
        for job in conector.jobs.values()
        if job["status"] == "todo" and str(job["queueing_lock"]).startswith("lembrete.")
    ]
    await app.tasks[NOME_TAREFA_PROATIVA].func(**segundo["args"])
    segundo["status"] = "succeeded"
    assert canal.perguntas_feitas[-1][3] == ("Fiz", "Adiar 15 min", "Hoje não")

    # número digitado: "Fiz" (1) cancela os toques seguintes e não duplica no retry
    resposta = await receber("1")

    assert jobs_do_lembrete("todo") == []
    cancelados = jobs_do_lembrete("cancelled")
    antes = (len(canal.perguntas_feitas), len(canal.mensagens_enviadas))

    await app.tasks[TAREFA_WEBHOOK].func(mensagem_id=resposta)
    assert jobs_do_lembrete("todo") == []
    assert jobs_do_lembrete("cancelled") == cancelados
    assert (len(canal.perguntas_feitas), len(canal.mensagens_enviadas)) == antes

    async with sessoes() as sessao:
        linhas = await sessao.execute(
            text(
                "SELECT t.status FROM tarefas t JOIN usuarios u ON u.id = t.usuario_id "
                "WHERE u.nome = :nome"
            ),
            {"nome": nome},
        )
        assert linhas.scalar_one() == "feita"

    # "Fiz" repetido não soma pontos de novo (tarefa de peso 3).
    await receber("1")
    async with sessoes() as sessao:
        linhas = await sessao.execute(
            text(
                "SELECT p.pontos FROM pontos_eventos p JOIN usuarios u ON u.id = p.usuario_id "
                "WHERE u.nome = :nome"
            ),
            {"nome": nome},
        )
        assert linhas.scalars().all() == [3]
    assert any("3 de 10 pontos" in content for _, content in canal.mensagens_enviadas)
