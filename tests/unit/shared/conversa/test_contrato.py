from datetime import UTC, datetime, timedelta
from typing import cast
from uuid import uuid4

import pytest

from tehia.shared.conversa.acoes import (
    Acao,
    Agendar,
    AlertarOperador,
    Cancelar,
    ChaveTexto,
    EnviarTexto,
    LimparEstado,
    Pausar,
    Perguntar,
    RegistrarEvento,
    SalvarEstado,
    TipoEvento,
    criar_tipo_evento,
)
from tehia.shared.conversa.contexto import Contexto, UsuarioContexto
from tehia.shared.conversa.entrada import Entrada, EventoProativo
from tehia.shared.conversa.estado import (
    TTL_ESTADO,
    DadosEstado,
    EstadoConversa,
    validar_dados,
)
from tehia.shared.conversa.fluxo import Fluxo
from tehia.shared.erros import Erro
from tehia.shared.ids import PerguntaId, UsuarioId
from tehia.shared.portas.canal import MensagemRecebida, RespostaOpcao
from tehia.shared.resultado import Err, Ok, Resultado

AGORA = datetime(2026, 12, 11, 12, 0, tzinfo=UTC)


def test_cada_acao_do_contrato() -> None:
    pergunta_id = PerguntaId(uuid4())
    expira_em = AGORA + timedelta(hours=1)

    acoes: list[Acao] = [
        EnviarTexto(chave=ChaveTexto("geral.ola"), variaveis={"nome": "Jo"}),
        Perguntar(
            pergunta_id=pergunta_id,
            fluxo="captura",
            chave=ChaveTexto("captura.confirmar"),
            opcoes=(ChaveTexto("sim"), ChaveTexto("nao")),
            expira_em=expira_em,
        ),
        SalvarEstado(fluxo="captura", passo="inicio", dados={"etapa": 1}),
        LimparEstado(),
        Agendar(
            chave="lembrete:1",
            quando=AGORA,
            fluxo="lembrete",
            tipo="lembrete.toque",
            dados={"vez": 1},
        ),
        Cancelar(chave="lembrete:1"),
        RegistrarEvento(
            tipo=TipoEvento("lembrete.toque"),
            dados={"vez": 1, "ok": True},
        ),
        Pausar(motivo="pedido"),
        AlertarOperador(motivo="crise"),
    ]

    assert [type(acao) for acao in acoes] == [
        EnviarTexto,
        Perguntar,
        SalvarEstado,
        LimparEstado,
        Agendar,
        Cancelar,
        RegistrarEvento,
        Pausar,
        AlertarOperador,
    ]
    assert isinstance(acoes[0], EnviarTexto)
    assert acoes[0].chave == ChaveTexto("geral.ola")
    assert isinstance(acoes[1], Perguntar)
    assert acoes[1].pergunta_id == pergunta_id
    assert acoes[1].opcoes == (ChaveTexto("sim"), ChaveTexto("nao"))
    assert isinstance(acoes[2], SalvarEstado)
    assert acoes[2].dados == {"etapa": 1}
    assert isinstance(acoes[4], Agendar)
    assert acoes[4].tipo == "lembrete.toque"
    assert isinstance(acoes[5], Cancelar)
    assert acoes[5].chave == "lembrete:1"
    assert isinstance(acoes[6], RegistrarEvento)
    assert acoes[6].dados == {"vez": 1, "ok": True}
    assert isinstance(acoes[7], Pausar)
    assert acoes[7].motivo == "pedido"
    assert isinstance(acoes[8], AlertarOperador)
    assert acoes[8].motivo == "crise"


def test_defaults_das_acoes_nao_sao_compartilhados() -> None:
    primeira = EnviarTexto(chave=ChaveTexto("geral.ola"))
    segunda = EnviarTexto(chave=ChaveTexto("geral.ola"))
    evento = RegistrarEvento(tipo=TipoEvento("geral.ola"))

    assert primeira.variaveis == {}
    assert primeira.variaveis is not segunda.variaveis
    assert evento.dados == {}


def test_entrada_reune_mensagem_opcao_e_evento_proativo() -> None:
    usuario_id = UsuarioId(uuid4())
    entradas: list[Entrada] = [
        MensagemRecebida(
            canal="whatsapp",
            id_externo="msg-1",
            remetente="5511999999999",
            tipo="texto",
            texto="oi",
            encaminhada=False,
            recebida_em="2026-12-11T12:00:00Z",
        ),
        RespostaOpcao(opcao_id="op-1", texto="1"),
        EventoProativo(
            id_evento="lembrete:1",
            usuario_id=usuario_id,
            fluxo="lembrete",
            tipo="lembrete.toque",
            dados={"vez": 1},
            disparado_em=AGORA,
        ),
    ]

    assert isinstance(entradas[0], MensagemRecebida)
    assert isinstance(entradas[1], RespostaOpcao)
    assert isinstance(entradas[2], EventoProativo)
    assert entradas[2].id_evento == "lembrete:1"


def test_expirado_so_e_verdadeiro_quando_agora_atinge_expira_em() -> None:
    estado = EstadoConversa(
        usuario_id=UsuarioId(uuid4()),
        fluxo="captura",
        passo="inicio",
        dados={},
        atualizado_em=AGORA,
        expira_em=AGORA + TTL_ESTADO,
    )

    assert TTL_ESTADO == timedelta(hours=24)
    assert not estado.expirado(AGORA + TTL_ESTADO - timedelta(seconds=1))
    assert estado.expirado(AGORA + TTL_ESTADO)
    assert estado.expirado(AGORA + TTL_ESTADO + timedelta(seconds=1))


def test_validar_dados_aceita_valores_no_limite() -> None:
    dados: DadosEstado = {
        "k" * 40: "v" * 200,
        "numero": 2,
        "feito": True,
        "vazio": None,
    }

    resultado = validar_dados(dados)

    assert isinstance(resultado, Ok)
    assert resultado.valor == dados


def test_validar_dados_reune_todos_os_erros_juntos() -> None:
    dados = cast(
        DadosEstado,
        {
            "k" * 41: "ok",
            "texto": "v" * 201,
            "preco": 1.5,
            "lista": ["a"],
        },
    )

    resultado = validar_dados(dados)

    assert isinstance(resultado, Err)
    assert [erro.codigo for erro in resultado.erro] == [
        "estado.chave_muito_longa",
        "estado.valor_muito_longo",
        "estado.tipo_invalido",
        "estado.tipo_invalido",
    ]


@pytest.mark.parametrize(
    "valor",
    ["crise", "crise.detectada", "lembrete.toque", "a_b.c_d"],
)
def test_criar_tipo_evento_aceita_padrao_valido(valor: str) -> None:
    resultado = criar_tipo_evento(valor)

    assert isinstance(resultado, Ok)
    assert resultado.valor == TipoEvento(valor)


@pytest.mark.parametrize(
    "valor",
    [
        "",
        "Crise.detectada",
        "crise.",
        ".crise",
        "crise..detectada",
        "crise-detectada",
        "crise detectada",
        "crise1",
    ],
)
def test_criar_tipo_evento_recusa_fora_do_padrao(valor: str) -> None:
    resultado = criar_tipo_evento(valor)

    assert isinstance(resultado, Err)
    assert resultado.erro.codigo == "evento.tipo_invalido"


def test_contexto_e_fluxo_do_contrato() -> None:
    contexto = Contexto(
        usuario=UsuarioContexto(
            id=UsuarioId(uuid4()),
            status="novo",
            fuso="America/Sao_Paulo",
            destino="5511999999999",
        ),
        agora=AGORA,
        id_entrada="msg-1",
        flags={"bateria_ativa": False},
    )

    class FluxoDeExemplo:
        @property
        def nome(self) -> str:
            return "exemplo"

        async def iniciar(
            self, entrada: Entrada, contexto: Contexto
        ) -> Resultado[list[Acao], list[Erro]]:
            return Ok([LimparEstado()])

        async def tratar(
            self, entrada: Entrada, estado: EstadoConversa, contexto: Contexto
        ) -> Resultado[list[Acao], list[Erro]]:
            return Ok([LimparEstado()])

    fluxo: Fluxo = FluxoDeExemplo()

    assert contexto.usuario.status == "novo"
    assert contexto.flags["bateria_ativa"] is False
    assert fluxo.nome == "exemplo"
