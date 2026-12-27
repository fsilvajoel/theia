from datetime import UTC, datetime, timedelta
from typing import cast
from uuid import uuid4

import pytest

from tehia.shared.conversa.acoes import TipoEvento, criar_tipo_evento
from tehia.shared.conversa.estado import TTL_ESTADO, DadosEstado, EstadoConversa, validar_dados
from tehia.shared.ids import UsuarioId
from tehia.shared.resultado import Err, Ok

AGORA = datetime(2026, 12, 11, 12, 0, tzinfo=UTC)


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
