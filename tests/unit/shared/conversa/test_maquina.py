from collections.abc import Mapping
from datetime import UTC, datetime, timedelta
from typing import ClassVar
from uuid import UUID, uuid4

import pytest

from tehia.shared.conversa.acoes import (
    Acao,
    ChaveTexto,
    EnviarTexto,
    LimparEstado,
    Perguntar,
    SalvarEstado,
)
from tehia.shared.conversa.contexto import Contexto, UsuarioContexto
from tehia.shared.conversa.entrada import Entrada
from tehia.shared.conversa.estado import EstadoConversa
from tehia.shared.conversa.fluxo import Fluxo
from tehia.shared.conversa.maquina import FluxoPorPassos
from tehia.shared.erros import Erro
from tehia.shared.ids import UsuarioId
from tehia.shared.portas.canal import MensagemRecebida
from tehia.shared.resultado import Ok, Resultado

AGORA = datetime(2026, 12, 11, 12, 0, tzinfo=UTC)
USUARIO_ID = UsuarioId(uuid4())


def criar_contexto() -> Contexto:
    return Contexto(
        usuario=UsuarioContexto(
            id=USUARIO_ID,
            status="ativo",
            fuso="America/Sao_Paulo",
            destino="5511999999999",
        ),
        agora=AGORA,
        id_entrada="msg-1",
        flags={},
    )


def criar_estado(passo: str) -> EstadoConversa:
    return EstadoConversa(
        usuario_id=USUARIO_ID,
        fluxo="teste",
        passo=passo,
        dados={},
        atualizado_em=AGORA,
        expira_em=AGORA + timedelta(hours=24),
    )


def criar_entrada(texto: str = "oi") -> MensagemRecebida:
    return MensagemRecebida(
        canal="whatsapp",
        id_externo="msg-1",
        remetente="5511999999999",
        tipo="texto",
        texto=texto,
        encaminhada=False,
        recebida_em="2026-12-11T12:00:00Z",
    )


class FluxoDeTeste(FluxoPorPassos):
    nome: ClassVar[str] = "teste"
    passos: ClassVar[Mapping[str, str]] = {"inicio": "_passo_inicio"}

    async def iniciar(
        self, entrada: Entrada, contexto: Contexto
    ) -> Resultado[list[Acao], list[Erro]]:
        return Ok([self.salvar("inicio", {})])

    async def _passo_inicio(
        self, entrada: Entrada, estado: EstadoConversa, contexto: Contexto
    ) -> Resultado[list[Acao], list[Erro]]:
        return Ok([EnviarTexto(ChaveTexto("geral.ola"))])


def test_maquina_e_abstrata_e_expoe_nome() -> None:
    with pytest.raises(TypeError):
        FluxoPorPassos()  # type: ignore[abstract]

    fluxo: Fluxo = FluxoDeTeste()

    assert fluxo.nome == "teste"
    assert FluxoDeTeste.nome == "teste"


async def test_tratar_com_passo_desconhecido_limpa_e_pede_recomecar() -> None:
    fluxo = FluxoDeTeste()

    resultado = await fluxo.tratar(
        criar_entrada(), criar_estado("passo_que_nao_existe"), criar_contexto()
    )

    assert resultado == Ok(
        [LimparEstado(), EnviarTexto(ChaveTexto("geral.recomecar"))]
    )


async def test_tratar_despacha_para_o_metodo_do_passo() -> None:
    fluxo = FluxoDeTeste()

    resultado = await fluxo.tratar(
        criar_entrada(), criar_estado("inicio"), criar_contexto()
    )

    assert resultado == Ok([EnviarTexto(ChaveTexto("geral.ola"))])


def test_salvar_carimba_o_nome_do_fluxo() -> None:
    fluxo = FluxoDeTeste()

    acao = fluxo.salvar("inicio", {"etapa": 1})

    assert acao == SalvarEstado(fluxo="teste", passo="inicio", dados={"etapa": 1})
    assert isinstance(acao, SalvarEstado)


def test_perguntar_carimba_fluxo_e_expira_com_agora_mais_validade() -> None:
    fluxo = FluxoDeTeste()
    validade = timedelta(minutes=30)

    acao = fluxo.perguntar(
        chave=ChaveTexto("teste.pergunta"),
        opcoes=(ChaveTexto("teste.sim"), ChaveTexto("teste.nao")),
        contexto=criar_contexto(),
        validade=validade,
    )

    assert isinstance(acao, Perguntar)
    assert acao.fluxo == "teste"
    assert acao.chave == ChaveTexto("teste.pergunta")
    assert acao.opcoes == (ChaveTexto("teste.sim"), ChaveTexto("teste.nao"))
    assert acao.expira_em == AGORA + validade
    assert isinstance(acao.pergunta_id, UUID)
