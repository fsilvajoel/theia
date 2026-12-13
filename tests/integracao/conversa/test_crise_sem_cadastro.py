"""Crise antes do cadastro: resposta fixa igual, mas a pessoa nunca vira ``ativo`` sem aceite.

Pelo worker (pendente do webhook → motor com adaptadores SQL reais); canal,
IA e fila são fakes. Ao voltar a escrever ou mandar VOLTAR, segue para o
cadastro (pergunta de consentimento).
"""

from collections.abc import AsyncIterator, Awaitable, Callable
from dataclasses import dataclass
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
from tehia.apps.worker.exclusao import montar_apagar_dados
from tehia.modulos.captura.casos_de_uso.extrair_tarefas import ExtrairTarefas
from tehia.modulos.conversa.textos.carregador import Textos
from tehia.modulos.usuarios.usuario.infra.modelo import UsuarioModelo
from tehia.modulos.usuarios.usuario.infra.pausa import PausaSQL
from tehia.settings import Settings
from tehia.shared.ids import UsuarioId
from tehia.shared.portas.canal import MensagemRecebida
from tests.fakes.fake_canal import FakeCanal
from tests.fakes.fake_configuracao import FakeConfiguracao
from tests.fakes.fake_mensagens import FakeMensagensRecebidas

pytestmark = pytest.mark.integracao

TAREFA_WEBHOOK = "tehia.adaptadores.procrastinate.tarefas.processar_mensagem"
CANAL = "evolution"
AGORA = datetime(2026, 12, 12, 12, 0, tzinfo=UTC)
TEXTOS = Textos.carregar().textos


def _settings() -> Settings:
    return Settings(
        DATABASE_URL="postgresql+psycopg://tehia:tehia@localhost:5433/tehia",
        EVOLUTION_API_KEY="x",
        WEBHOOK_APIKEY="x",
        CHAVE_MESTRA="x",
    )


class _Relogio:
    def agora(self) -> datetime:
        return datetime.now(UTC)


@dataclass
class Pessoa:
    telefone: str
    canal: FakeCanal
    receber: Callable[[str], Awaitable[None]]
    fabrica: async_sessionmaker[AsyncSession]

    async def linha(self) -> tuple[str, datetime | None] | None:
        async with self.fabrica() as sessao:
            resultado = await sessao.execute(
                text(
                    "SELECT status, consentiu_em FROM usuarios WHERE canal = :c AND telefone = :t"
                ),
                {"c": CANAL, "t": self.telefone},
            )
            linha = resultado.one_or_none()
            return None if linha is None else (str(linha[0]), linha[1])

    def ultimas_perguntas(self) -> list[str]:
        return [texto for _, _, texto, _ in self.canal.perguntas_feitas]

    def textos_para_a_pessoa(self) -> list[str]:
        return [t for destino, t in self.canal.mensagens_enviadas if destino == self.telefone]


@pytest.fixture
async def engine() -> AsyncIterator[AsyncEngine]:
    motor = criar_engine(_settings())
    yield motor
    await motor.dispose()


@pytest.fixture
async def pessoa(engine: AsyncEngine) -> AsyncIterator[Pessoa]:
    settings = _settings()
    sessoes = async_sessionmaker(engine, class_=AsyncSession, expire_on_commit=False)
    canal, mensagens, relogio = FakeCanal(), FakeMensagensRecebidas(), _Relogio()
    config = FakeConfiguracao({"numero_operador": f"55119{uuid4().int % 10**8:08d}"})
    app = criar_worker(
        settings,
        sessoes=sessoes,
        mensagens=mensagens,
        compartilhadas=Compartilhadas(
            canal=canal,
            fila=FilaProcrastinate(settings, app=App(connector=InMemoryConnector())),
            transcricao=TranscricaoIndisponivel(),
            ia=IAIndisponivel(),
            relogio=relogio,
            config=config,
            textos=Textos.carregar(),
            extrator=ExtrairTarefas(IAIndisponivel(), config, EventosEmBuffer(), relogio),
        ),
    )
    tarefa = app.tasks[TAREFA_WEBHOOK]
    telefone = f"55119{uuid4().int % 10**8:08d}@s.whatsapp.net"
    ids: list[str] = []

    async def receber(conteudo: str) -> None:
        mensagem = MensagemRecebida(
            canal=CANAL,
            id_externo=f"crise-{uuid4()}",
            remetente=telefone,
            tipo="texto",
            texto=conteudo,
            encaminhada=False,
            recebida_em="",
        )
        ids.append(mensagem.id_externo)
        assert await mensagens.registrar(mensagem)
        await tarefa.func(mensagem_id=mensagem.id_externo)

    yield Pessoa(telefone, canal, receber, sessoes)

    async with sessoes() as sessao:
        resultado = await sessao.execute(
            text("SELECT id FROM usuarios WHERE canal = :c AND telefone = :t"),
            {"c": CANAL, "t": telefone},
        )
        usuario_id = resultado.scalar_one_or_none()
        if usuario_id is not None:
            await montar_apagar_dados(sessao)(UsuarioId(usuario_id))
        for id_externo in ids:
            await sessao.execute(
                text("DELETE FROM acoes_executadas WHERE chave LIKE :p"), {"p": f"{id_externo}:%"}
            )
        await sessao.commit()


async def _crise_como_primeira_mensagem(pessoa: Pessoa) -> None:
    await pessoa.receber("eu quero me matar")
    assert pessoa.textos_para_a_pessoa() == [TEXTOS["crise.resposta_fixa"]]
    linha = await pessoa.linha()
    assert linha is not None
    status, consentiu_em = linha
    assert consentiu_em is None
    assert status != "ativo"


async def test_crise_antes_do_cadastro_e_depois_oi_segue_para_o_cadastro(pessoa: Pessoa) -> None:
    await _crise_como_primeira_mensagem(pessoa)

    await pessoa.receber("oi")

    assert pessoa.ultimas_perguntas() == [TEXTOS["onboarding.pergunta_consentimento"]]
    assert TEXTOS["geral.nao_entendi"] not in pessoa.textos_para_a_pessoa()
    linha = await pessoa.linha()
    assert linha is not None
    assert linha[0] != "ativo"


async def test_crise_antes_do_cadastro_e_depois_voltar_segue_para_o_cadastro(
    pessoa: Pessoa,
) -> None:
    await _crise_como_primeira_mensagem(pessoa)

    await pessoa.receber("VOLTAR")

    assert pessoa.ultimas_perguntas() == [TEXTOS["onboarding.pergunta_consentimento"]]
    assert TEXTOS["comandos.voltar.confirmacao"] not in pessoa.textos_para_a_pessoa()
    linha = await pessoa.linha()
    assert linha is not None
    assert linha[0] != "ativo"


@pytest.mark.parametrize("mensagem", ["oi", "VOLTAR"])
async def test_pausado_sem_consentimento_de_antes_da_correcao_segue_para_o_cadastro(
    pessoa: Pessoa, mensagem: str
) -> None:
    """Linha que já ficou ``pausado`` sem aceite (o defeito) também vai para o cadastro."""
    async with pessoa.fabrica() as sessao:
        sessao.add(
            UsuarioModelo(
                id=uuid4(),
                canal=CANAL,
                telefone=pessoa.telefone,
                nome=None,
                fuso="America/Sao_Paulo",
                horario_checkin=None,
                status="pausado",
                consentiu_em=None,
                criado_em=AGORA,
            )
        )
        await sessao.commit()

    await pessoa.receber(mensagem)

    assert pessoa.ultimas_perguntas() == [TEXTOS["onboarding.pergunta_consentimento"]]
    linha = await pessoa.linha()
    assert linha is not None
    assert linha[0] != "ativo"


async def test_retomar_nunca_deixa_ativo_quem_nao_deu_o_aceite(engine: AsyncEngine) -> None:
    sessoes = async_sessionmaker(engine, class_=AsyncSession, expire_on_commit=False)
    usuario_id = UsuarioId(uuid4())
    async with sessoes() as sessao:
        sessao.add(
            UsuarioModelo(
                id=usuario_id,
                canal=CANAL,
                telefone=f"55119{uuid4().int % 10**8:08d}@s.whatsapp.net",
                nome=None,
                fuso="America/Sao_Paulo",
                horario_checkin=None,
                status="pausado",
                consentiu_em=None,
                criado_em=AGORA,
            )
        )
        await sessao.commit()
    try:
        async with sessoes() as sessao:
            await PausaSQL(sessao).retomar(usuario_id, AGORA)
        async with sessoes() as sessao:
            status = await sessao.scalar(
                text("SELECT status FROM usuarios WHERE id = :u"), {"u": usuario_id}
            )
        assert status == "novo"
    finally:
        async with sessoes() as sessao:
            await montar_apagar_dados(sessao)(usuario_id)
            await sessao.commit()
