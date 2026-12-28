"""Testes da etapa de ack: emoji e confirmação solta sempre têm resposta, sem IA."""

from datetime import UTC, datetime, timedelta
from uuid import uuid4

import pytest
from tests.fakes.perguntas import FakePerguntas

from tehia.modulos.conversa.app.etapa_ack import EtapaAck
from tehia.modulos.conversa.app.etapas import Decisao
from tehia.shared.conversa.acoes import (
    ChaveTexto,
    EnviarTexto,
    Perguntar,
    RegistrarEvento,
    TipoEvento,
)
from tehia.shared.conversa.contexto import Contexto, UsuarioContexto
from tehia.shared.conversa.estado import ESPERA_NUMERO, EstadoConversa
from tehia.shared.ids import PerguntaId, UsuarioId
from tehia.shared.portas.canal import MensagemRecebida

AGORA = datetime(2026, 12, 12, 12, 0, tzinfo=UTC)
USUARIO_ID = UsuarioId(uuid4())
OPCOES = ("Fiz", "Adiar 15 min", "Hoje não")


def _contexto() -> Contexto:
    return Contexto(
        usuario=UsuarioContexto(
            id=USUARIO_ID, status="ativo", fuso="America/Sao_Paulo", destino="dest"
        ),
        agora=AGORA,
        id_entrada="entrada-teste",
        flags={},
    )


def _texto(texto: str) -> MensagemRecebida:
    return MensagemRecebida(
        canal="whatsapp",
        id_externo="msg",
        remetente="dest",
        tipo="texto",
        texto=texto,
        encaminhada=False,
        recebida_em="2026-12-12T12:00:00Z",
    )


def _estado(dados: dict[str, bool]) -> EstadoConversa:
    return EstadoConversa(
        usuario_id=USUARIO_ID,
        fluxo="peso",
        passo="tarefa",
        dados=dict(dados),
        atualizado_em=AGORA,
        expira_em=AGORA + timedelta(hours=24),
    )


async def _lembrete_aberto(perguntas: FakePerguntas) -> PerguntaId:
    pergunta_id = PerguntaId(uuid4())
    await perguntas.registrar(
        USUARIO_ID,
        Perguntar(
            pergunta_id=pergunta_id,
            fluxo="lembrete",
            chave=ChaveTexto("teste.pergunta"),
            opcoes=tuple(ChaveTexto(o) for o in OPCOES),
            expira_em=AGORA + timedelta(hours=1),
        ),
        OPCOES,
        AGORA - timedelta(minutes=5),
    )
    return pergunta_id


def _evento(motivo: str) -> RegistrarEvento:
    return RegistrarEvento(TipoEvento("ack.tratado"), {"motivo": motivo})


@pytest.mark.parametrize("texto", ["👍", "👍🏻", "👍🏿", "✅", "👌", "👍 👍"])
async def test_joinha_sem_pendencia_recebe_ack_afirmativo(texto: str) -> None:
    decisao = await EtapaAck(FakePerguntas()).aplicar(_texto(texto), None, _contexto())

    assert decisao == Decisao(
        etapa="ack",
        acoes=[EnviarTexto(ChaveTexto("conversa.ack_afirmativo")), _evento("b")],
    )


@pytest.mark.parametrize("texto", ["ok", "OK!", "Beleza", "tá", "tudo bem", "Okey."])
async def test_palavra_de_confirmacao_sem_pendencia_recebe_ack_afirmativo(texto: str) -> None:
    decisao = await EtapaAck(FakePerguntas()).aplicar(_texto(texto), None, _contexto())

    assert decisao is not None
    assert decisao.acoes[0] == EnviarTexto(ChaveTexto("conversa.ack_afirmativo"))


@pytest.mark.parametrize("texto", ["vlw", "Valeu!", "obrigado", "Muito obrigada"])
async def test_agradecimento_nunca_cobra_resposta(texto: str) -> None:
    perguntas = FakePerguntas()
    await _lembrete_aberto(perguntas)

    decisao = await EtapaAck(perguntas).aplicar(_texto(texto), None, _contexto())

    assert decisao == Decisao(
        etapa="ack",
        acoes=[EnviarTexto(ChaveTexto("conversa.ack_agradecimento")), _evento("d")],
    )
    assert perguntas.respostas == {}


@pytest.mark.parametrize("texto", ["ok", "👍"])
async def test_ok_ao_lembrete_nao_cobra_nem_conclui(texto: str) -> None:
    perguntas = FakePerguntas()
    await _lembrete_aberto(perguntas)

    decisao = await EtapaAck(perguntas).aplicar(_texto(texto), None, _contexto())

    assert decisao == Decisao(
        etapa="ack",
        acoes=[EnviarTexto(ChaveTexto("conversa.ack_lembrete")), _evento("e")],
    )
    assert perguntas.respostas == {}


@pytest.mark.parametrize("texto", ["🦄", "🙃😂", "...", "?!", "❤️", "   ", ""])
async def test_emoji_desconhecido_ou_sem_letra_recebe_ack_generico(texto: str) -> None:
    decisao = await EtapaAck(FakePerguntas()).aplicar(_texto(texto), None, _contexto())

    assert decisao == Decisao(
        etapa="ack",
        acoes=[EnviarTexto(ChaveTexto("conversa.ack_generico")), _evento("c")],
    )


@pytest.mark.parametrize("texto", ["🦄"])
async def test_com_lembrete_aberto_pede_o_numero_e_nao_conclui(texto: str) -> None:
    perguntas = FakePerguntas()
    await _lembrete_aberto(perguntas)

    decisao = await EtapaAck(perguntas).aplicar(_texto(texto), None, _contexto())

    assert decisao == Decisao(
        etapa="ack",
        acoes=[
            EnviarTexto(
                ChaveTexto("conversa.ack_pendente"),
                {"opcoes": "1. Fiz\n2. Adiar 15 min\n3. Hoje não"},
            ),
            _evento("a"),
        ],
    )
    assert perguntas.respostas == {}


async def test_espera_de_numero_pede_o_numero() -> None:
    estado = _estado({ESPERA_NUMERO: True})

    decisao = await EtapaAck(FakePerguntas()).aplicar(_texto("ok"), estado, _contexto())

    assert decisao is not None
    assert decisao.acoes == [
        EnviarTexto(ChaveTexto("conversa.ack_pendente_numero")),
        _evento("a"),
    ]


@pytest.mark.parametrize("texto", ["1", "Fiz", "pagar a conta", "ok pagar a conta", "oi"])
async def test_texto_com_conteudo_segue_a_cascata(texto: str) -> None:
    perguntas = FakePerguntas()
    await _lembrete_aberto(perguntas)

    assert await EtapaAck(perguntas).aplicar(_texto(texto), None, _contexto()) is None


async def test_fluxo_ativo_sem_pendencia_segue_a_cascata() -> None:
    estado = _estado({})

    assert await EtapaAck(FakePerguntas()).aplicar(_texto("👍"), estado, _contexto()) is None
