"""Testes do roteador mínimo: registro de fluxos e as três primeiras etapas."""

from collections.abc import Sequence
from datetime import UTC, datetime, timedelta
from re import Pattern, compile
from uuid import uuid4

import pytest
from tests.fakes.fake_configuracao import FakeConfiguracao

from tehia.modulos._referencia.fluxo_exemplo.fluxo import FluxoNotaRapida
from tehia.modulos.conversa.app.etapas import Decisao
from tehia.modulos.conversa.app.registro import RegistroFluxos
from tehia.modulos.conversa.app.roteador import Roteador
from tehia.shared.conversa.acoes import (
    Acao,
    ChaveTexto,
    EnviarTexto,
    LimparEstado,
    Perguntar,
    RegistrarEvento,
    SalvarEstado,
    TipoEvento,
)
from tehia.shared.conversa.contexto import Contexto, StatusUsuario, UsuarioContexto
from tehia.shared.conversa.entrada import Entrada
from tehia.shared.conversa.estado import EstadoConversa
from tehia.shared.erros import Erro
from tehia.shared.ids import UsuarioId
from tehia.shared.portas.canal import MensagemRecebida, RespostaOpcao
from tehia.shared.resultado import Err, Ok, Resultado

AGORA = datetime(2026, 12, 12, 12, 0, tzinfo=UTC)
USUARIO_ID = UsuarioId(uuid4())

_ACAO_INICIAR = EnviarTexto(ChaveTexto("teste.iniciou"))
_ACAO_TRATAR = EnviarTexto(ChaveTexto("teste.tratou"))


class FluxoFalso:
    """Fluxo de teste que grava as chamadas e devolve o que foi configurado."""

    def __init__(
        self,
        nome: str = "captura",
        acoes_iniciar: Sequence[Acao] | None = None,
        acoes_tratar: Sequence[Acao] | None = None,
        erro_iniciar: bool = False,
        erro_tratar: bool = False,
        excecao_iniciar: bool = False,
        excecao_tratar: bool = False,
    ) -> None:
        self._nome = nome
        self._acoes_iniciar = list(acoes_iniciar) if acoes_iniciar is not None else [_ACAO_INICIAR]
        self._acoes_tratar = list(acoes_tratar) if acoes_tratar is not None else [_ACAO_TRATAR]
        self._erro_iniciar = erro_iniciar
        self._erro_tratar = erro_tratar
        self._excecao_iniciar = excecao_iniciar
        self._excecao_tratar = excecao_tratar
        self.chamadas_iniciar: list[Entrada] = []
        self.chamadas_tratar: list[tuple[Entrada, EstadoConversa]] = []

    @property
    def nome(self) -> str:
        return self._nome

    async def iniciar(
        self, entrada: Entrada, contexto: Contexto
    ) -> Resultado[list[Acao], list[Erro]]:
        self.chamadas_iniciar.append(entrada)
        if self._excecao_iniciar:
            raise RuntimeError("falha de teste no iniciar")
        if self._erro_iniciar:
            return Err([Erro(codigo="teste.erro", mensagem="erro de teste")])
        return Ok(list(self._acoes_iniciar))

    async def tratar(
        self, entrada: Entrada, estado: EstadoConversa, contexto: Contexto
    ) -> Resultado[list[Acao], list[Erro]]:
        self.chamadas_tratar.append((entrada, estado))
        if self._excecao_tratar:
            raise RuntimeError("falha de teste no tratar")
        if self._erro_tratar:
            return Err([Erro(codigo="teste.erro", mensagem="erro de teste")])
        return Ok(list(self._acoes_tratar))


class EtapaFalsa:
    """Etapa de teste que decide com o nome e as ações configurados."""

    def __init__(self, etapa: str, acoes: Sequence[Acao]) -> None:
        self.nome = etapa
        self._decisao = Decisao(etapa=etapa, acoes=list(acoes))

    async def aplicar(
        self, entrada: Entrada, estado: EstadoConversa | None, contexto: Contexto
    ) -> Decisao | None:
        return self._decisao


async def _criar_nota(usuario_id: UsuarioId, texto: str) -> Resultado[None, list[Erro]]:
    return Ok(None)


def _contexto(status: StatusUsuario = "ativo") -> Contexto:
    return Contexto(
        usuario=UsuarioContexto(
            id=USUARIO_ID,
            status=status,
            fuso="America/Sao_Paulo",
            destino="destino-de-teste",
        ),
        agora=AGORA,
        id_entrada="entrada-teste",
        flags={},
    )


def _mensagem(texto: str = "oi") -> MensagemRecebida:
    return MensagemRecebida(
        canal="whatsapp",
        id_externo="msg-teste",
        remetente="destino-de-teste",
        tipo="texto",
        texto=texto,
        encaminhada=False,
        recebida_em="2026-12-12T12:00:00Z",
    )


def _estado(fluxo: str = "captura", passo: str = "inicio") -> EstadoConversa:
    return EstadoConversa(
        usuario_id=USUARIO_ID,
        fluxo=fluxo,
        passo=passo,
        dados={},
        atualizado_em=AGORA,
        expira_em=AGORA + timedelta(hours=24),
    )


def _registro(fluxos: Sequence[FluxoFalso]) -> RegistroFluxos:
    return RegistroFluxos(
        fluxos=list(fluxos),
        comandos={"/nota": "nota_rapida"},
        regras=[(compile(r"^/nota$"), "nota_rapida")],
    )


def _ultimo_evento(acoes: Sequence[Acao]) -> RegistrarEvento:
    ultimo = acoes[-1]
    assert isinstance(ultimo, RegistrarEvento)
    return ultimo


def _roteador(fluxos: Sequence[FluxoFalso], config: FakeConfiguracao) -> Roteador:
    return Roteador(_registro(fluxos), config)


async def test_fluxo_ativo_registrado_chama_tratar_e_etapa_e_fluxo_ativo() -> None:
    fluxo = FluxoFalso()
    roteador = _roteador([fluxo], FakeConfiguracao())
    estado = _estado()

    acoes = await roteador.handle(_mensagem(), estado, _contexto())

    assert fluxo.chamadas_tratar == [(_mensagem(), estado)]
    assert fluxo.chamadas_iniciar == []
    assert acoes[:-1] == [_ACAO_TRATAR]
    assert _ultimo_evento(acoes).tipo == TipoEvento("rota.decidida")
    assert _ultimo_evento(acoes).dados == {"etapa": "fluxo_ativo"}


async def test_fluxo_ativo_nao_registrado_devolve_em_breve_e_limpa_estado() -> None:
    roteador = _roteador([], FakeConfiguracao())
    estado = _estado(fluxo="onboarding")

    acoes = await roteador.handle(_mensagem(), estado, _contexto())

    assert acoes[:-1] == [EnviarTexto(ChaveTexto("geral.em_breve")), LimparEstado()]
    assert _ultimo_evento(acoes).dados == {"etapa": "fluxo_ativo"}


@pytest.mark.parametrize("status", ["novo", "em_cadastro"])
async def test_usuario_novo_ou_em_cadastro_inicia_fluxo_de_cadastro(status: StatusUsuario) -> None:
    fluxo = FluxoFalso(nome="onboarding")
    roteador = _roteador([fluxo], FakeConfiguracao())

    acoes = await roteador.handle(_mensagem(), None, _contexto(status))

    assert len(fluxo.chamadas_iniciar) == 1
    assert acoes[:-1] == [_ACAO_INICIAR]
    assert _ultimo_evento(acoes).dados == {"etapa": "cadastro"}


async def test_cadastro_usa_fluxo_cadastro_da_configuracao() -> None:
    fluxo = FluxoFalso(nome="boas_vindas")
    config = FakeConfiguracao(valores={"fluxo_cadastro": "boas_vindas"})
    roteador = _roteador([fluxo], config)

    acoes = await roteador.handle(_mensagem(), None, _contexto("novo"))

    assert len(fluxo.chamadas_iniciar) == 1
    assert _ultimo_evento(acoes).dados == {"etapa": "cadastro"}


async def test_cadastro_nao_registrado_devolve_em_breve() -> None:
    roteador = _roteador([], FakeConfiguracao())

    acoes = await roteador.handle(_mensagem(), None, _contexto("em_cadastro"))

    assert acoes[:-1] == [EnviarTexto(ChaveTexto("geral.em_breve"))]
    assert _ultimo_evento(acoes).dados == {"etapa": "cadastro"}


async def test_usuario_ativo_sem_estado_inicia_fluxo_padrao_da_configuracao() -> None:
    fluxo = FluxoFalso(nome="nota_rapida")
    config = FakeConfiguracao(valores={"fluxo_padrao": "nota_rapida"})
    roteador = _roteador([fluxo], config)

    acoes = await roteador.handle(_mensagem(), None, _contexto("ativo"))

    assert len(fluxo.chamadas_iniciar) == 1
    assert acoes[:-1] == [_ACAO_INICIAR]
    assert _ultimo_evento(acoes).dados == {"etapa": "padrao"}


async def test_usuario_ativo_sem_configuracao_inicia_captura_por_padrao() -> None:
    fluxo = FluxoFalso(nome="captura")
    roteador = _roteador([fluxo], FakeConfiguracao())

    acoes = await roteador.handle(_mensagem(), None, _contexto("ativo"))

    assert len(fluxo.chamadas_iniciar) == 1
    assert _ultimo_evento(acoes).dados == {"etapa": "padrao"}


async def test_fluxo_padrao_nao_registrado_devolve_nao_entendi() -> None:
    roteador = _roteador([], FakeConfiguracao())

    acoes = await roteador.handle(_mensagem(), None, _contexto("ativo"))

    assert acoes[:-1] == [EnviarTexto(ChaveTexto("geral.nao_entendi"))]
    assert _ultimo_evento(acoes).dados == {"etapa": "padrao"}


async def test_erro_de_fluxo_padrao_vira_erro_generico_limpa_e_registra_evento() -> None:
    fluxo = FluxoFalso(nome="captura", erro_iniciar=True)
    roteador = _roteador([fluxo], FakeConfiguracao())

    acoes = await roteador.handle(_mensagem(), None, _contexto("ativo"))

    assert acoes[:-1] == [
        EnviarTexto(ChaveTexto("geral.erro_generico")),
        LimparEstado(),
        RegistrarEvento(TipoEvento("fluxo.erro"), {"fluxo": "captura"}),
    ]
    assert _ultimo_evento(acoes).dados == {"etapa": "padrao"}


async def test_excecao_de_fluxo_ativo_vira_erro_generico_limpa_e_registra_evento() -> None:
    fluxo = FluxoFalso(excecao_tratar=True)
    roteador = _roteador([fluxo], FakeConfiguracao())

    acoes = await roteador.handle(_mensagem(), _estado(), _contexto())

    assert acoes[:-1] == [
        EnviarTexto(ChaveTexto("geral.erro_generico")),
        LimparEstado(),
        RegistrarEvento(TipoEvento("fluxo.erro"), {"fluxo": "captura"}),
    ]
    assert _ultimo_evento(acoes).dados == {"etapa": "fluxo_ativo"}


async def test_excecao_de_fluxo_de_cadastro_vira_erro_generico() -> None:
    fluxo = FluxoFalso(nome="onboarding", excecao_iniciar=True)
    roteador = _roteador([fluxo], FakeConfiguracao())

    acoes = await roteador.handle(_mensagem(), None, _contexto("novo"))

    assert acoes[:-1] == [
        EnviarTexto(ChaveTexto("geral.erro_generico")),
        LimparEstado(),
        RegistrarEvento(TipoEvento("fluxo.erro"), {"fluxo": "onboarding"}),
    ]
    assert _ultimo_evento(acoes).dados == {"etapa": "cadastro"}


async def test_entrada_nao_mensagem_sem_estado_cai_no_padrao_sem_texto() -> None:
    fluxo = FluxoFalso(nome="captura")
    roteador = _roteador([fluxo], FakeConfiguracao())
    entrada = RespostaOpcao(opcao_id="1", texto="1")

    acoes = await roteador.handle(entrada, None, _contexto("ativo"))

    assert fluxo.chamadas_iniciar == []
    assert acoes == [RegistrarEvento(TipoEvento("rota.decidida"), {"etapa": "padrao"})]


@pytest.mark.parametrize("status", ["novo", "em_cadastro"])
async def test_cadastro_vale_para_qualquer_tipo_de_entrada(status: StatusUsuario) -> None:
    fluxo = FluxoFalso(nome="onboarding")
    roteador = _roteador([fluxo], FakeConfiguracao())
    entrada = RespostaOpcao(opcao_id="1", texto="1")

    acoes = await roteador.handle(entrada, None, _contexto(status))

    assert len(fluxo.chamadas_iniciar) == 1
    assert _ultimo_evento(acoes).dados == {"etapa": "cadastro"}


class EtapaQuebrada:
    nome = "quebrada"

    async def aplicar(
        self, entrada: Entrada, estado: EstadoConversa | None, contexto: Contexto
    ) -> Decisao | None:
        raise RuntimeError("falha")


async def test_excecao_em_etapa_registra_a_etapa_real() -> None:
    roteador = Roteador(_registro([]), FakeConfiguracao(), etapas=[EtapaQuebrada()])

    acoes = await roteador.handle(_mensagem(), None, _contexto("ativo"))

    assert _ultimo_evento(acoes).dados == {"etapa": "quebrada"}
    assert LimparEstado() in acoes


async def test_etapas_injetadas_na_frente_decidem_primeiro() -> None:
    etapa = EtapaFalsa("personalizada", [_ACAO_TRATAR])
    roteador = Roteador(_registro([]), FakeConfiguracao(), etapas=[etapa])

    acoes = await roteador.handle(_mensagem(), None, _contexto("ativo"))

    assert acoes[:-1] == [_ACAO_TRATAR]
    assert _ultimo_evento(acoes).dados == {"etapa": "personalizada"}


def test_nome_de_fluxo_duplicado_levanta_value_error() -> None:
    with pytest.raises(ValueError, match="registro.fluxo_duplicado"):
        _registro([FluxoFalso(nome="captura"), FluxoFalso(nome="captura")])


def test_registro_obter_comandos_e_regras() -> None:
    fluxo = FluxoFalso(nome="nota_rapida")
    regra: tuple[Pattern[str], str] = (compile(r"^/nota$"), "nota_rapida")
    registro = RegistroFluxos(fluxos=[fluxo], comandos={"/nota": "nota_rapida"}, regras=[regra])

    assert registro.obter("nota_rapida") is fluxo
    assert registro.obter("inexistente") is None
    assert registro.comandos == {"/nota": "nota_rapida"}
    assert list(registro.regras) == [regra]


async def test_fluxo_exemplo_e_iniciado_no_padrao() -> None:
    fluxo = FluxoNotaRapida(_criar_nota)
    config = FakeConfiguracao(valores={"fluxo_padrao": "nota_rapida"})
    roteador = Roteador(RegistroFluxos([fluxo], {}, []), config)

    acoes = await roteador.handle(_mensagem("nota"), None, _contexto("ativo"))

    assert isinstance(acoes[0], Perguntar)
    assert acoes[0].fluxo == "nota_rapida"
    assert acoes[1] == SalvarEstado(fluxo="nota_rapida", passo="escolha", dados={})
    assert _ultimo_evento(acoes).dados == {"etapa": "padrao"}


async def test_fluxo_exemplo_e_tratado_no_fluxo_ativo() -> None:
    fluxo = FluxoNotaRapida(_criar_nota)
    roteador = Roteador(RegistroFluxos([fluxo], {}, []), FakeConfiguracao())
    estado = _estado(fluxo="nota_rapida", passo="escolha")
    entrada = RespostaOpcao(opcao_id="1", texto="1")

    acoes = await roteador.handle(entrada, estado, _contexto("ativo"))

    assert acoes[:-1] == [
        EnviarTexto(ChaveTexto("referencia.pedir_nota")),
        SalvarEstado(fluxo="nota_rapida", passo="nota", dados={}),
    ]
    assert _ultimo_evento(acoes).dados == {"etapa": "fluxo_ativo"}
