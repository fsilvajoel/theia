"""FL-15 no banco: encaminhada passa pelo worker e o texto original não fica em tabela nenhuma.

Webhook (repositório real de mensagens) → job do worker → motor com
adaptadores SQL; canal, IA e fila são fakes. Depois de salvar, varre todas
as tabelas do schema ``public`` procurando o marcador do texto original.
"""

from collections.abc import AsyncIterator, Sequence
from datetime import UTC, datetime
from uuid import uuid4

import pytest
from procrastinate import App
from procrastinate.testing import InMemoryConnector
from sqlalchemy import text
from sqlalchemy.ext.asyncio import AsyncEngine, AsyncSession, async_sessionmaker

from tehia.adaptadores.banco.mensagens_recebidas import MensagensRecebidasRepositorio
from tehia.adaptadores.banco.sessao import criar_engine
from tehia.adaptadores.procrastinate.fila import FilaProcrastinate
from tehia.apps.worker.composicao import (
    Compartilhadas,
    EventosEmBuffer,
    TranscricaoIndisponivel,
    criar_worker,
)
from tehia.apps.worker.exclusao import montar_apagar_dados
from tehia.modulos.captura.casos_de_uso.extrair_tarefas import ExtrairTarefas
from tehia.modulos.conversa.textos.carregador import Textos
from tehia.modulos.usuarios.usuario.infra.modelo import UsuarioModelo
from tehia.settings import Settings
from tehia.shared.ids import UsuarioId
from tehia.shared.portas.canal import MensagemRecebida
from tehia.shared.portas.ia import ErroIA
from tehia.shared.resultado import Err, Ok, Resultado
from tests.fakes.fake_canal import FakeCanal
from tests.fakes.fake_configuracao import FakeConfiguracao

pytestmark = pytest.mark.integracao

TAREFA_WEBHOOK = "tehia.adaptadores.procrastinate.tarefas.processar_mensagem"
CANAL = "evolution"
AGORA = datetime(2026, 12, 12, 12, 0, tzinfo=UTC)


def _settings() -> Settings:
    return Settings(
        DATABASE_URL="postgresql+psycopg://tehia:tehia@localhost:5433/tehia",
        EVOLUTION_API_KEY="x",
        WEBHOOK_APIKEY="x",
        CHAVE_MESTRA="x",
    )


class _IA:
    """Devolve uma tarefa reescrita: nada do texto original volta da IA."""

    def __init__(self) -> None:
        self.prompts: list[str] = []

    def completar(
        self, prompt: str, schema: dict[str, object]
    ) -> Resultado[dict[str, object], ErroIA]:
        self.prompts.append(prompt)
        return Ok(
            {
                "tarefas": [
                    {
                        "descricao": "Ligar para o dentista",
                        "quando": "2026-12-13T09:00:00-03:00",
                        "peso": 3,
                    }
                ]
            }
        )

    def classificar_intencao(self, texto: str, intencoes: Sequence[str]) -> Resultado[str, ErroIA]:
        return Err(ErroIA(codigo="ia.nao_usado", mensagem="nao usado"))


class _Relogio:
    def agora(self) -> datetime:
        return AGORA


@pytest.fixture
async def engine() -> AsyncIterator[AsyncEngine]:
    motor = criar_engine(_settings())
    yield motor
    await motor.dispose()


async def _ocorrencias(sessao: AsyncSession, marcador: str) -> dict[str, int]:
    tabelas = await sessao.execute(
        text(
            "SELECT table_name FROM information_schema.tables "
            "WHERE table_schema = 'public' AND table_type = 'BASE TABLE'"
        )
    )
    achados: dict[str, int] = {}
    for (tabela,) in tabelas.all():
        consulta = f'SELECT count(*) FROM "{tabela}" t WHERE strpos(t::text, :m) > 0'  # noqa: S608
        quantidade = int((await sessao.execute(text(consulta), {"m": marcador})).scalar_one())
        if quantidade:
            achados[str(tabela)] = quantidade
    return achados


async def test_encaminhada_salva_tarefa_sem_deixar_o_texto_original_no_banco(
    engine: AsyncEngine,
) -> None:
    settings = _settings()
    sessoes = async_sessionmaker(engine, class_=AsyncSession, expire_on_commit=False)
    canal, config, relogio, ia = FakeCanal(), FakeConfiguracao(), _Relogio(), _IA()
    mensagens = MensagensRecebidasRepositorio(engine)
    app = criar_worker(
        settings,
        sessoes=sessoes,
        mensagens=mensagens,
        compartilhadas=Compartilhadas(
            canal=canal,
            fila=FilaProcrastinate(settings, app=App(connector=InMemoryConnector())),
            transcricao=TranscricaoIndisponivel(),
            ia=ia,
            relogio=relogio,
            config=config,
            textos=Textos.carregar(),
            extrator=ExtrairTarefas(ia, config, EventosEmBuffer(), relogio),
        ),
    )
    tarefa = app.tasks[TAREFA_WEBHOOK]
    usuario_id = UsuarioId(uuid4())
    telefone = f"55119{uuid4().int % 10**8:08d}@s.whatsapp.net"
    marcador = f"xyzoriginal{uuid4().hex}"
    ids: list[str] = []
    async with sessoes() as sessao:
        sessao.add(
            UsuarioModelo(
                id=usuario_id,
                canal=CANAL,
                telefone=telefone,
                nome="Ana",
                fuso="America/Sao_Paulo",
                horario_checkin=None,
                status="ativo",
                consentiu_em=AGORA,
                criado_em=AGORA,
            )
        )
        await sessao.commit()

    async def receber(conteudo: str, encaminhada: bool) -> None:
        mensagem = MensagemRecebida(
            canal=CANAL,
            id_externo=f"fl15-{uuid4()}",
            remetente=telefone,
            tipo="texto",
            texto=conteudo,
            encaminhada=encaminhada,
            recebida_em="",
        )
        ids.append(mensagem.id_externo)
        assert await mensagens.registrar(mensagem)
        await tarefa.func(mensagem_id=mensagem.id_externo)

    textos = Textos.carregar().textos
    try:
        await receber(f"amanhã às 9h ligar pro dentista {marcador}", encaminhada=True)
        assert len(canal.perguntas_feitas) == 1
        assert canal.perguntas_feitas[0][2].startswith("Chegou um texto encaminhado.")
        assert "13/12 às 09:00" in canal.perguntas_feitas[0][2]
        assert marcador in ia.prompts[0]  # o texto vai para a IA, mas não fica guardado

        await receber("1", encaminhada=False)
        assert canal.mensagens_enviadas[-1][1] == textos["captura.salvo"]

        async with sessoes() as sessao:
            linhas = await sessao.execute(
                text("SELECT texto, origem, peso FROM tarefas WHERE usuario_id = :u"),
                {"u": usuario_id},
            )
            assert [tuple(linha) for linha in linhas.all()] == [
                ("Ligar para o dentista", "encaminhada", 3)
            ]
            assert await _ocorrencias(sessao, marcador) == {}
    finally:
        async with sessoes() as sessao:
            await montar_apagar_dados(sessao)(usuario_id)
            for id_externo in ids:
                await sessao.execute(
                    text("DELETE FROM mensagens_recebidas WHERE id_externo = :i"),
                    {"i": id_externo},
                )
                await sessao.execute(
                    text("DELETE FROM acoes_executadas WHERE chave LIKE :p"),
                    {"p": f"{id_externo}:%"},
                )
            await sessao.commit()
