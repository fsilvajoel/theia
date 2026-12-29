"""MC-21: motor ponta a ponta com Postgres real, adaptadores SQL e FakeCanal.

Cada mensagem roda numa sessão própria, como um job do worker
(``MotorPorSessao``): portas SQL sobre a sessão, etapas e executor de
produção e a fase 2 pendente compartilhada entre os jobs. O registro é o de
produção mais o fluxo de referência ``nota_rapida``, alcançado pela etapa de
IA (``roteamento_ia_ativo`` ligado e a ``FakeIA`` escolhendo ``nota_rapida``).
"""

import logging
import os
from collections.abc import AsyncIterator
from dataclasses import dataclass, field
from datetime import UTC, datetime, time, timedelta
from uuid import uuid4

import pytest
from sqlalchemy import text
from sqlalchemy.ext.asyncio import AsyncSession, async_sessionmaker

from tehia.adaptadores.banco.eventos import EventosSQL
from tehia.adaptadores.banco.sessao import criar_engine
from tehia.adaptadores.banco.unidade_trabalho import UnidadeTrabalho
from tehia.apps.worker.bateria import montar_bateria
from tehia.apps.worker.composicao import Portas, montar_processador, registro_de_fluxos
from tehia.apps.worker.exclusao import montar_apagar_dados
from tehia.apps.worker.invites import montar_invites
from tehia.apps.worker.pontos import montar_reminder_completion
from tehia.apps.worker.tarefas import EfeitosLembrados
from tehia.modulos._referencia.fluxo_exemplo.fluxo import FluxoNotaRapida
from tehia.modulos.captura.tarefa.infra.repositorio import RepositorioTarefasSQL
from tehia.modulos.cards.infra.repositorio import SqlCardRepository
from tehia.modulos.conversa.app.etapa_comando import COMANDOS_PADRAO
from tehia.modulos.conversa.app.infra.registro_execucao import RegistroExecucaoSQL
from tehia.modulos.conversa.app.registro import RegistroFluxos
from tehia.modulos.conversa.estado.infra.repositorio import RepositorioEstadoSQL
from tehia.modulos.conversa.textos.carregador import Textos
from tehia.modulos.perguntas.pergunta.infra.repositorio import PerguntasSQL
from tehia.modulos.pontuacao.infra.repositorio import RepositorioDiasSqlAlchemy
from tehia.modulos.usuarios.usuario.infra.identidade import IdentidadeSQL
from tehia.modulos.usuarios.usuario.infra.modelo import UsuarioModelo
from tehia.modulos.usuarios.usuario.infra.pausa import PausaSQL
from tehia.settings import Settings
from tehia.shared.conversa.acoes import Acao
from tehia.shared.conversa.contexto import Contexto
from tehia.shared.conversa.estado import EstadoConversa
from tehia.shared.erros import Erro
from tehia.shared.ids import UsuarioId
from tehia.shared.portas.canal import MensagemRecebida
from tehia.shared.resultado import Ok, Resultado
from tests.fakes.captura import FakeExtrator
from tests.fakes.consent import FakeRecordConsent
from tests.fakes.fake_canal import FakeCanal
from tests.fakes.fake_configuracao import FakeConfiguracao
from tests.fakes.fake_fila import FakeFila
from tests.fakes.fake_relogio import FakeRelogio
from tests.fakes.guilds import FakeGuildRepository
from tests.fakes.ia import FakeIA
from tests.fakes.transcricao import FakeTranscricao
from tests.fakes.turmas import reservar_vaga_livre

pytestmark = pytest.mark.integracao

AGORA = datetime(2026, 12, 12, 12, 0, tzinfo=UTC)
CANAL = "evolution"


def _settings() -> Settings:
    return Settings(
        DATABASE_URL=os.environ.get(
            "TEHIA_TEST_DATABASE_URL", "postgresql+psycopg://tehia:tehia@localhost:5433/tehia"
        ),
        EVOLUTION_API_KEY="x",
        WEBHOOK_APIKEY="x",
        CHAVE_MESTRA="x",
    )


def _telefone() -> str:
    return f"55119{uuid4().int % 10**8:08d}@s.whatsapp.net"


async def _concluir_onboarding(
    usuario_id: UsuarioId, nome: str, horario: time, agora: datetime
) -> Resultado[None, list[Erro]]:
    return Ok(None)


@dataclass
class Cenario:
    fabrica: async_sessionmaker[AsyncSession]
    usuario_id: UsuarioId
    telefone: str
    canal: FakeCanal = field(default_factory=FakeCanal)
    config: FakeConfiguracao = field(default_factory=FakeConfiguracao)
    textos: Textos = field(default_factory=Textos.carregar)
    notas: list[tuple[UsuarioId, str]] = field(default_factory=list)
    ids_entrada: list[str] = field(default_factory=list)
    pendentes: dict[str, tuple[list[Acao], Contexto]] = field(default_factory=dict)

    async def _criar_nota(self, usuario_id: UsuarioId, texto: str) -> Resultado[None, list[Erro]]:
        self.notas.append((usuario_id, texto))
        return Ok(None)

    def mensagem(self, texto: str) -> MensagemRecebida:
        id_externo = f"mc21-{uuid4()}"
        self.ids_entrada.append(id_externo)
        return MensagemRecebida(
            canal=CANAL,
            id_externo=id_externo,
            remetente=self.telefone,
            tipo="texto",
            texto=texto,
            encaminhada=False,
            recebida_em="2026-12-12T12:00:00Z",
        )

    async def processar(self, mensagem: MensagemRecebida) -> None:
        """Um job: sessão nova, portas SQL sobre ela e o motor de produção."""
        async with self.fabrica() as sessao:
            portas = Portas(
                identidade=IdentidadeSQL(sessao),
                transcricao=FakeTranscricao(),
                repositorio_estado=RepositorioEstadoSQL(sessao),
                eventos=EventosSQL(sessao),
                pausa=PausaSQL(sessao),
                perguntas=PerguntasSQL(sessao),
                canal=self.canal,
                fila=FakeFila(),
                registro=RegistroExecucaoSQL(sessao),
                unidade_trabalho=UnidadeTrabalho(sessao),
                relogio=FakeRelogio(AGORA),
                config=self.config,
                textos=self.textos,
                extrator=FakeExtrator(),
                tarefas=RepositorioTarefasSQL(sessao),
                alteracao_peso=RepositorioTarefasSQL(sessao),
                lembretes=RepositorioTarefasSQL(sessao),
                ia=FakeIA(resposta="nota_rapida"),
                concluir_onboarding=_concluir_onboarding,
                record_consent=FakeRecordConsent(),
                reservar_vaga=reservar_vaga_livre,
                reminder_completion=montar_reminder_completion(sessao, FakeRelogio(AGORA)),
                invites=montar_invites(sessao),
                bateria=montar_bateria(sessao),
                dias=RepositorioDiasSqlAlchemy(sessao),
                cards=SqlCardRepository(sessao),
                guilds=FakeGuildRepository(),
                apagar_dados=montar_apagar_dados(sessao),
            )
            producao = registro_de_fluxos(portas)
            fluxos = RegistroFluxos(
                [
                    *(f for n in producao.nomes if (f := producao.obter(n)) is not None),
                    FluxoNotaRapida(self._criar_nota),
                ],
                comandos=COMANDOS_PADRAO,
            )
            efeitos = EfeitosLembrados(
                portas.canal,
                portas.fila,
                portas.textos,
                portas.registro,
                portas.config,
                self.pendentes,
            )
            processador = montar_processador(portas, efeitos=efeitos, fluxos=fluxos)
            resultado = await processador.executar(mensagem)
            assert isinstance(resultado, Ok), resultado

    async def enviar(self, texto: str) -> None:
        await self.processar(self.mensagem(texto))

    def textos_enviados(self) -> list[str]:
        return [texto for _, texto in self.canal.mensagens_enviadas]

    async def estado(self) -> EstadoConversa | None:
        async with self.fabrica() as sessao:
            return await RepositorioEstadoSQL(sessao).obter(self.usuario_id, AGORA)

    async def linhas_de_estado(self) -> int:
        """Conta direto na tabela, inclusive expirados (a leitura os ignora)."""
        async with self.fabrica() as sessao:
            resultado = await sessao.execute(
                text("SELECT count(*) FROM estado_conversa WHERE usuario_id = :u"),
                {"u": self.usuario_id},
            )
            return int(resultado.scalar_one())

    async def status(self) -> str:
        async with self.fabrica() as sessao:
            resultado = await sessao.execute(
                text("SELECT status FROM usuarios WHERE id = :u"), {"u": self.usuario_id}
            )
            return str(resultado.scalar_one())

    async def semear_estado_expirado(self) -> None:
        async with self.fabrica() as sessao:
            await RepositorioEstadoSQL(sessao).salvar(
                self.usuario_id, "nota_rapida", "nota", {}, AGORA - timedelta(hours=25)
            )
            await sessao.commit()


@pytest.fixture
async def cenario() -> AsyncIterator[Cenario]:
    engine = criar_engine(_settings())
    fabrica = async_sessionmaker(engine, class_=AsyncSession, expire_on_commit=False)
    usuario_id = UsuarioId(uuid4())
    telefone = _telefone()
    async with fabrica() as sessao:
        sessao.add(
            UsuarioModelo(
                id=usuario_id,
                canal=CANAL,
                telefone=telefone,
                nome="Ana",
                fuso="America/Sao_Paulo",
                horario_checkin=time(8, 0),
                status="ativo",
                consentiu_em=AGORA,
                criado_em=AGORA,
            )
        )
        await sessao.commit()

    cenario = Cenario(fabrica=fabrica, usuario_id=usuario_id, telefone=telefone)
    cenario.config.valores.update({"roteamento_ia_ativo": "true", "numero_operador": _telefone()})
    yield cenario

    async with fabrica() as sessao:
        await montar_apagar_dados(sessao)(usuario_id)
        # As chaves de efeito são "{id_entrada}:{indice}", sem o id do usuário.
        for id_entrada in cenario.ids_entrada:
            await sessao.execute(
                text("DELETE FROM acoes_executadas WHERE chave LIKE :p"),
                {"p": f"{id_entrada}:%"},
            )
        await sessao.commit()
    await engine.dispose()


async def test_a_exemplo_em_tres_mensagens_salva_e_limpa_o_estado(cenario: Cenario) -> None:
    textos = cenario.textos.textos

    await cenario.enviar("quero anotar algo")
    assert len(cenario.canal.perguntas_feitas) == 1
    _, _, pergunta, opcoes = cenario.canal.perguntas_feitas[0]
    assert pergunta == textos["referencia.pergunta_nota"]
    assert opcoes == ("Sim", "Não")
    estado = await cenario.estado()
    assert estado is not None
    assert (estado.fluxo, estado.passo) == ("nota_rapida", "escolha")

    await cenario.enviar("1")
    assert cenario.textos_enviados()[-1] == textos["referencia.pedir_nota"]
    estado = await cenario.estado()
    assert estado is not None
    assert estado.passo == "nota"

    await cenario.enviar("comprar pão amanhã")
    assert cenario.notas == [(cenario.usuario_id, "comprar pão amanhã")]
    assert cenario.textos_enviados()[-1] == textos["referencia.nota_criada"]
    assert await cenario.estado() is None
    assert await cenario.linhas_de_estado() == 0


async def test_b_crise_no_meio_do_fluxo_limpa_estado_pausa_e_responde_fixo(
    cenario: Cenario,
) -> None:
    await cenario.enviar("quero anotar algo")
    await cenario.enviar("1")
    assert await cenario.linhas_de_estado() == 1

    await cenario.enviar("eu quero me matar")

    textos = cenario.textos.textos
    destinos = {destino: texto for destino, texto in cenario.canal.mensagens_enviadas}
    assert destinos[cenario.telefone] == textos["crise.resposta_fixa"]
    # O alerta vai para o operador, sem o texto da pessoa.
    operador = cenario.config.valores["numero_operador"]
    assert operador in destinos
    assert "matar" not in destinos[operador]
    assert cenario.notas == []
    assert await cenario.linhas_de_estado() == 0
    assert await cenario.status() == "pausado"


async def test_c_mesma_mensagem_processada_duas_vezes_gera_uma_resposta(
    cenario: Cenario,
) -> None:
    mensagem = cenario.mensagem("quero anotar algo")

    await cenario.processar(mensagem)
    await cenario.processar(mensagem)

    assert len(cenario.canal.perguntas_feitas) == 1
    assert cenario.canal.mensagens_enviadas == []
    estado = await cenario.estado()
    assert estado is not None
    assert estado.passo == "escolha"


async def test_d_estado_com_25_horas_e_ignorado(cenario: Cenario) -> None:
    await cenario.semear_estado_expirado()
    assert await cenario.estado() is None
    assert await cenario.linhas_de_estado() == 1

    await cenario.enviar("texto que não deve virar nota")

    # O passo "nota" expirado não continua: o fluxo recomeça pela pergunta.
    assert cenario.notas == []
    assert len(cenario.canal.perguntas_feitas) == 1
    estado = await cenario.estado()
    assert estado is not None
    assert (estado.fluxo, estado.passo) == ("nota_rapida", "escolha")
    assert estado.atualizado_em == AGORA


async def test_e_saida_sem_telefone_nem_texto_das_mensagens(
    cenario: Cenario,
    capsys: pytest.CaptureFixture[str],
    caplog: pytest.LogCaptureFixture,
) -> None:
    gatilho = f"quero anotar {uuid4().hex}"
    segredo = f"nota-secreta-{uuid4().hex}"

    with caplog.at_level(logging.DEBUG):
        await cenario.enviar(gatilho)
        await cenario.enviar("1")
        await cenario.enviar(segredo)
        await cenario.enviar("eu quero me matar")

    assert cenario.notas == [(cenario.usuario_id, segredo)]
    capturado = capsys.readouterr()
    saida = "\n".join([capturado.out, capturado.err, caplog.text])
    numero = cenario.telefone.split("@", 1)[0]
    assert numero not in saida
    assert gatilho not in saida
    assert segredo not in saida
    assert "matar" not in saida
