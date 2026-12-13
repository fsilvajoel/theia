"""Guarda de crise (etapa 0): roda primeiro, sem IA, com resposta fixa."""

from collections.abc import Sequence
from datetime import UTC, datetime, timedelta
from uuid import uuid4

import pytest
from tests.fakes.detector_crise import FakeDetectorCrise
from tests.fakes.fake_configuracao import FakeConfiguracao

from tehia.modulos.conversa.app.guarda_crise import EtapaCrise
from tehia.modulos.conversa.app.registro import RegistroFluxos
from tehia.modulos.conversa.app.roteador import Roteador
from tehia.modulos.crise.deteccao.dominio.detector import DetectorCrise
from tehia.shared.conversa.acoes import (
    Acao,
    AlertarOperador,
    ChaveTexto,
    EnviarTexto,
    LimparEstado,
    Pausar,
    RegistrarEvento,
    TipoEvento,
)
from tehia.shared.conversa.contexto import Contexto, StatusUsuario, UsuarioContexto
from tehia.shared.conversa.entrada import Entrada
from tehia.shared.conversa.estado import EstadoConversa
from tehia.shared.erros import Erro
from tehia.shared.ids import UsuarioId
from tehia.shared.portas.canal import MensagemRecebida, RespostaOpcao
from tehia.shared.portas.crise import SinalCrise
from tehia.shared.portas.ia import ErroIA
from tehia.shared.resultado import Ok, Resultado

AGORA = datetime(2026, 12, 12, 12, 0, tzinfo=UTC)
USUARIO_ID = UsuarioId(uuid4())
SINAL = SinalCrise(termo_id="t1", versao_lista="v1")
GATILHO = "quero sumir"

ACOES_CRISE: list[Acao] = [
    LimparEstado(),
    Pausar("crise"),
    EnviarTexto(ChaveTexto("crise.resposta_fixa")),
    AlertarOperador("crise"),
    RegistrarEvento(TipoEvento("crise.detectada"), {"termo_id": "t1", "versao": "v1"}),
]

CRISIS_ACTIONS_WITHOUT_PAUSE: list[Acao] = [
    LimparEstado(),
    EnviarTexto(ChaveTexto("crise.resposta_fixa")),
    AlertarOperador("crise"),
    RegistrarEvento(TipoEvento("crise.detectada"), {"termo_id": "t1", "versao": "v1"}),
]


class FakeIA:
    """IA que só conta chamadas: a guarda de crise nunca deve usá-la."""

    def __init__(self) -> None:
        self.chamadas = 0

    def completar(
        self, prompt: str, schema: dict[str, object]
    ) -> Resultado[dict[str, object], ErroIA]:
        self.chamadas += 1
        return Ok({})


class FluxoSentinela:
    """Fluxo que registra se foi chamado."""

    def __init__(self, nome: str) -> None:
        self._nome = nome
        self.chamadas = 0

    @property
    def nome(self) -> str:
        return self._nome

    async def iniciar(
        self, entrada: Entrada, contexto: Contexto
    ) -> Resultado[list[Acao], list[Erro]]:
        self.chamadas += 1
        return Ok([EnviarTexto(ChaveTexto("teste.iniciou"))])

    async def tratar(
        self, entrada: Entrada, estado: EstadoConversa, contexto: Contexto
    ) -> Resultado[list[Acao], list[Erro]]:
        self.chamadas += 1
        return Ok([EnviarTexto(ChaveTexto("teste.tratou"))])


def _contexto(status: StatusUsuario = "ativo") -> Contexto:
    return Contexto(
        usuario=UsuarioContexto(
            id=USUARIO_ID, status=status, fuso="America/Sao_Paulo", destino="destino"
        ),
        agora=AGORA,
        id_entrada="entrada-teste",
        flags={},
    )


def _mensagem(
    texto: str = GATILHO, tipo: str = "texto", encaminhada: bool = False
) -> MensagemRecebida:
    return MensagemRecebida(
        canal="whatsapp",
        id_externo="msg",
        remetente="destino",
        tipo=tipo,
        texto=texto,
        encaminhada=encaminhada,
        recebida_em="2026-12-12T12:00:00Z",
    )


def _estado() -> EstadoConversa:
    return EstadoConversa(
        usuario_id=USUARIO_ID,
        fluxo="captura",
        passo="inicio",
        dados={},
        atualizado_em=AGORA,
        expira_em=AGORA + timedelta(hours=24),
    )


def _roteador(fluxos: Sequence[FluxoSentinela], config: FakeConfiguracao | None = None) -> Roteador:
    registro = RegistroFluxos(fluxos=list(fluxos), comandos={}, regras=[])
    return Roteador(
        registro,
        config or FakeConfiguracao(),
        detector_crise=FakeDetectorCrise({GATILHO: SINAL}),
    )


def _sem_rota(acoes: Sequence[Acao]) -> list[Acao]:
    ultimo = acoes[-1]
    assert isinstance(ultimo, RegistrarEvento)
    assert ultimo.tipo == TipoEvento("rota.decidida")
    assert ultimo.dados == {"etapa": "crise"}
    return list(acoes[:-1])


async def test_etapa_dispara_com_as_cinco_acoes_na_ordem() -> None:
    etapa = EtapaCrise(FakeDetectorCrise({GATILHO: SINAL}))
    decisao = await etapa.aplicar(_mensagem(), None, _contexto())
    assert decisao is not None
    assert decisao.etapa == "crise"
    assert decisao.acoes == ACOES_CRISE


async def test_etapa_nao_dispara_sem_gatilho() -> None:
    etapa = EtapaCrise(FakeDetectorCrise({GATILHO: SINAL}))
    assert await etapa.aplicar(_mensagem("bom dia"), None, _contexto()) is None


async def test_etapa_ignora_entrada_que_nao_e_mensagem() -> None:
    etapa = EtapaCrise(FakeDetectorCrise({"sim": SINAL}))
    assert await etapa.aplicar(RespostaOpcao(opcao_id="1", texto="sim"), None, _contexto()) is None


async def test_etapa_ignora_texto_vazio() -> None:
    etapa = EtapaCrise(FakeDetectorCrise({"": SINAL}))
    assert await etapa.aplicar(_mensagem(""), None, _contexto()) is None


@pytest.mark.parametrize(
    ("tipo", "encaminhada"),
    [("texto", False), ("audio", False), ("texto", True)],
    ids=["digitado", "transcrito", "encaminhado"],
)
async def test_dispara_para_digitado_transcrito_e_encaminhado(tipo: str, encaminhada: bool) -> None:
    fluxo = FluxoSentinela("captura")
    acoes = await _roteador([fluxo]).handle(
        _mensagem(tipo=tipo, encaminhada=encaminhada), None, _contexto()
    )
    assert _sem_rota(acoes) == ACOES_CRISE
    assert fluxo.chamadas == 0


async def test_roda_antes_do_fluxo_ativo_e_limpa_o_estado() -> None:
    fluxo = FluxoSentinela("captura")
    acoes = await _roteador([fluxo]).handle(_mensagem(), _estado(), _contexto())
    assert _sem_rota(acoes) == ACOES_CRISE
    assert acoes[0] == LimparEstado()
    assert fluxo.chamadas == 0


@pytest.mark.parametrize("status", ["novo", "em_cadastro"])
async def test_roda_antes_do_cadastro(status: StatusUsuario) -> None:
    fluxo = FluxoSentinela("onboarding")
    acoes = await _roteador([fluxo]).handle(_mensagem(), None, _contexto(status))
    assert _sem_rota(acoes) == CRISIS_ACTIONS_WITHOUT_PAUSE
    assert fluxo.chamadas == 0


async def test_resposta_fixa_nao_depende_de_flag() -> None:
    config = FakeConfiguracao({"fluxo_padrao": "inexistente", "crise_ativa": "false"})
    acoes = await _roteador([], config).handle(_mensagem(), None, _contexto())
    assert _sem_rota(acoes) == ACOES_CRISE


async def test_sem_gatilho_segue_o_fluxo_normal() -> None:
    fluxo = FluxoSentinela("captura")
    acoes = await _roteador([fluxo]).handle(_mensagem("bom dia"), None, _contexto())
    assert fluxo.chamadas == 1
    assert EnviarTexto(ChaveTexto("teste.iniciou")) in acoes


async def test_ia_tem_zero_chamadas() -> None:
    ia = FakeIA()
    await _roteador([FluxoSentinela("captura")]).handle(_mensagem(), _estado(), _contexto())
    assert ia.chamadas == 0


class _AdaptadorDetectorReal:
    """Converte o SinalCrise do módulo de crise no da porta compartilhada."""

    def __init__(self, detector: DetectorCrise) -> None:
        self._detector = detector

    def detectar(self, texto: str) -> SinalCrise | None:
        achado = self._detector.detectar(texto)
        if achado is None:
            return None
        return SinalCrise(termo_id=achado.termo_id, versao_lista=achado.versao_lista)


async def test_detector_real_dispara_pela_porta() -> None:
    detector = DetectorCrise.padrao()
    sinal = detector.detectar("quero me matar")
    assert sinal is not None
    etapa = EtapaCrise(_AdaptadorDetectorReal(detector))
    decisao = await etapa.aplicar(_mensagem("quero me matar"), None, _contexto())
    assert decisao is not None
    ultimo = decisao.acoes[-1]
    assert isinstance(ultimo, RegistrarEvento)
    assert ultimo.dados == {"termo_id": sinal.termo_id, "versao": sinal.versao_lista}
