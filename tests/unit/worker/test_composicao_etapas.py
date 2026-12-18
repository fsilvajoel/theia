"""Fiação das etapas do roteador na composição do worker."""

from datetime import UTC, datetime, time
from uuid import uuid4

from tests.fakes.bateria import FakeBateria
from tests.fakes.captura import FakeAlteracaoPeso, FakeExtrator, FakeRepositorioTarefas
from tests.fakes.estado_conversa import FakeRepositorioEstado
from tests.fakes.eventos import FakeEventos
from tests.fakes.fake_canal import FakeCanal
from tests.fakes.fake_cards import FakeCards
from tests.fakes.fake_configuracao import FakeConfiguracao
from tests.fakes.fake_fila import FakeFila
from tests.fakes.fake_relogio import FakeRelogio
from tests.fakes.fechamento import FakeDias
from tests.fakes.guilds import FakeGuildRepository
from tests.fakes.ia import FakeIA
from tests.fakes.identidade import FakeIdentidade
from tests.fakes.invites import FakeInviteRepository
from tests.fakes.pausa import FakePausa
from tests.fakes.perguntas import FakePerguntas
from tests.fakes.registro_execucao import FakeRegistroExecucao
from tests.fakes.turmas import reservar_vaga_livre

from tehia.apps.worker.composicao import Portas, montar_processador, montar_roteador
from tehia.modulos.conversa.app.processar_entrada import Origem
from tehia.modulos.conversa.textos.carregador import Textos
from tehia.modulos.cutucada.casos_de_uso.invites import InviteService
from tehia.modulos.lembretes.fluxos.lembrete import ConclusaoSemPontos
from tehia.modulos.pontuacao.casos_de_uso.bateria import BateriaCasoDeUso
from tehia.shared.conversa.contexto import UsuarioContexto
from tehia.shared.erros import Erro
from tehia.shared.ids import UsuarioId
from tehia.shared.portas.canal import MensagemRecebida, RespostaOpcao
from tehia.shared.portas.transcricao import ErroTranscricao
from tehia.shared.resultado import Ok, Resultado

AGORA = datetime(2026, 12, 12, 12, 0, tzinfo=UTC)
FONE = "5511988887777"


class _Uow:
    async def commit(self) -> None: ...

    async def rollback(self) -> None: ...


class _Transcricao:
    def transcrever(self, audio_bytes: bytes) -> Resultado[str, ErroTranscricao]:
        raise AssertionError


async def _concluir(
    usuario_id: UsuarioId, nome: str, horario: time, agora: datetime
) -> Resultado[None, list[Erro]]:
    return Ok(None)


async def _apagar(usuario_id: UsuarioId) -> Resultado[None, list[Erro]]:
    return Ok(None)


class _Cenario:
    def __init__(self, config: dict[str, str] | None = None) -> None:
        self.canal = FakeCanal()
        self.pausa = FakePausa()
        self.eventos = FakeEventos()
        self.perguntas = FakePerguntas()
        self.estado = FakeRepositorioEstado()
        self.ia = FakeIA(resposta="captura")
        self.identidade = FakeIdentidade()
        self.usuario = UsuarioContexto(
            id=UsuarioId(uuid4()),
            status="ativo",
            fuso="America/Sao_Paulo",
            destino=FONE,
        )
        self.identidade._por_chave[("evolution", FONE)] = self.usuario  # noqa: SLF001
        self.portas = Portas(
            identidade=self.identidade,
            transcricao=_Transcricao(),
            repositorio_estado=self.estado,
            eventos=self.eventos,
            pausa=self.pausa,
            perguntas=self.perguntas,
            canal=self.canal,
            fila=FakeFila(),
            registro=FakeRegistroExecucao(),
            unidade_trabalho=_Uow(),
            relogio=FakeRelogio(AGORA),
            config=FakeConfiguracao(
                valores={"numero_operador": "+5511999999999", **(config or {})}
            ),
            dias=FakeDias(),
            textos=Textos.carregar(),
            extrator=FakeExtrator(),
            tarefas=FakeRepositorioTarefas(),
            alteracao_peso=FakeAlteracaoPeso(),
            lembretes=FakeRepositorioTarefas(),
            ia=self.ia,
            concluir_onboarding=_concluir,
            reservar_vaga=reservar_vaga_livre,
            reminder_completion=ConclusaoSemPontos(FakeRepositorioTarefas()),
            invites=InviteService(FakeInviteRepository()),
            bateria=BateriaCasoDeUso(FakeBateria(), FakeDias()),
            cards=FakeCards(),
            guilds=FakeGuildRepository(),
            apagar_dados=_apagar,
        )
        self.processador = montar_processador(self.portas)

    async def enviar(self, texto: str, id_externo: str = "m1") -> None:
        await self.processador.executar(
            MensagemRecebida(
                canal="evolution",
                id_externo=id_externo,
                remetente=FONE,
                tipo="texto",
                texto=texto,
                encaminhada=False,
                recebida_em="2026-12-12T12:00:00Z",
            )
        )

    def textos_enviados(self) -> list[str]:
        return [t for _, t in self.canal.mensagens_enviadas]


def test_ordem_das_etapas_e_registro_dos_fluxos() -> None:
    c = _Cenario()
    roteador = montar_roteador(c.portas)
    assert [e.nome for e in roteador.etapas] == [
        "crise",
        "proativo",
        "opcao",
        "ack",
        "comando",
        "fluxo_ativo",
        "cadastro",
        "regra",
        "ia",
        "padrao",
    ]
    assert set(roteador.fluxos.nomes) >= {
        "onboarding",
        "pausar",
        "voltar",
        "apagar",
        "ajuda",
        "captura",
    }
    assert "nota_rapida" not in roteador.fluxos.nomes
    assert roteador.fluxos.comandos["pausar"] == "pausar"


async def test_crise_vence_comando_e_fluxo_ativo() -> None:
    c = _Cenario()
    await c.enviar("apagar", "m1")
    assert await c.estado.obter(c.usuario.id, AGORA) is not None
    await c.enviar("eu quero me matar", "m2")
    assert [p[1] for p in c.pausa.pausas] == ["crise"]
    assert Textos.carregar().textos["crise.resposta_fixa"] in c.textos_enviados()
    assert await c.estado.obter(c.usuario.id, AGORA) is None
    assert c.ia.chamadas == []


async def test_pausar_com_fluxo_ativo_pausa_e_confirma() -> None:
    c = _Cenario()
    await c.enviar("apagar", "m1")
    await c.enviar("pausar", "m2")
    assert [p[1] for p in c.pausa.pausas] == ["pedido"]
    assert Textos.carregar().textos["comandos.pausar.confirmacao"] in c.textos_enviados()


async def test_voto_de_enquete_vai_ao_fluxo_dono() -> None:
    c = _Cenario()
    await c.enviar("apagar", "m1")
    aberta = await c.perguntas.aberta_mais_recente(c.usuario.id, AGORA)
    assert aberta is not None
    assert aberta.fluxo == "apagar"
    await c.processador.executar(
        RespostaOpcao(opcao_id=str(aberta.pergunta_id), texto=aberta.opcoes[0]),
        origem=_origem(),
    )
    assert Textos.carregar().textos["comandos.apagar.concluido"] in c.textos_enviados()
    assert await c.estado.obter(c.usuario.id, AGORA) is None


async def test_ia_com_flag_desligada_nao_chama_a_ia() -> None:
    c = _Cenario()
    await c.enviar("qualquer coisa solta")
    assert c.ia.chamadas == []


async def test_ia_com_flag_ligada_classifica_uma_vez() -> None:
    c = _Cenario({"roteamento_ia_ativo": "true"})
    await c.enviar("qualquer coisa solta")
    assert len(c.ia.chamadas) == 1


def _origem() -> Origem:
    return Origem(canal="evolution", remetente=FONE)
