from collections.abc import Mapping
from datetime import UTC, datetime, timedelta
from typing import cast
from uuid import uuid4

import pytest

from tehia.shared.conversa.acoes import ChaveTexto, RegistrarEvento, TipoEvento
from tehia.shared.conversa.contexto import Contexto, UsuarioContexto
from tehia.shared.conversa.entrada import EventoProativo
from tehia.shared.conversa.estado import (
    TTL_ESTADO,
    DadosEstado,
    EstadoConversa,
    validar_dados,
)
from tehia.shared.ids import UsuarioId
from tehia.shared.resultado import Err, Ok


def test_ttl_estado_e_de_24_horas() -> None:
    assert TTL_ESTADO == timedelta(hours=24)


def test_estado_expira_na_borda_e_depois_dela() -> None:
    expira_em = datetime(2026, 12, 11, 12, tzinfo=UTC)
    estado = EstadoConversa(
        usuario_id=UsuarioId(uuid4()),
        fluxo="captura",
        passo="inicio",
        dados={},
        atualizado_em=expira_em - TTL_ESTADO,
        expira_em=expira_em,
    )

    assert not estado.expirado(expira_em - timedelta(microseconds=1))
    assert estado.expirado(expira_em)
    assert estado.expirado(expira_em + timedelta(microseconds=1))


def test_validar_dados_reune_todos_os_erros_de_limites_e_tipo() -> None:
    dados = cast(
        DadosEstado,
        {
            "k" * 41: "ok",
            "texto_longo": "x" * 201,
            "tipo_invalido": [],
        },
    )

    resultado = validar_dados(dados)

    assert isinstance(resultado, Err)
    assert [erro.codigo for erro in resultado.erro] == [
        "ESTADO_CHAVE_LONGA",
        "ESTADO_TEXTO_LONGO",
        "ESTADO_TIPO_INVALIDO",
    ]


def test_validar_dados_aceita_os_tipos_e_limites_do_contrato() -> None:
    dados: DadosEstado = {
        "k" * 40: "x" * 200,
        "inteiro": 12,
        "booleano": False,
        "nulo": None,
    }

    resultado = validar_dados(dados)

    assert isinstance(resultado, Ok)
    assert resultado.valor is dados


@pytest.mark.parametrize("tipo", ["", "Rota", "rota.", ".rota", "rota-evento", "rota evento"])
def test_registrar_evento_recusa_tipo_invalido(tipo: str) -> None:
    with pytest.raises(ValueError, match="Tipo de evento inválido"):
        RegistrarEvento(tipo=TipoEvento(tipo))


def test_registrar_evento_aceita_tipo_com_formato_do_contrato() -> None:
    acao = RegistrarEvento(
        tipo=TipoEvento("rota_decidida"),
        dados={"etapa": "crise", "tentativa": 1, "aceito": True},
    )
    assert acao.tipo == "rota_decidida"


def test_contexto_e_evento_proativo_expoem_os_campos_do_contrato() -> None:
    agora = datetime(2026, 12, 11, 12, tzinfo=UTC)
    usuario_id = UsuarioId(uuid4())
    usuario = UsuarioContexto(
        id=usuario_id,
        status="ativo",
        fuso="America/Sao_Paulo",
        destino="destino-privado",
    )
    contexto = Contexto(
        usuario=usuario,
        agora=agora,
        id_entrada="entrada-1",
        flags={"roteamento_ia_ativo": False},
    )
    evento = EventoProativo(
        id_evento="agendamento-1",
        usuario_id=usuario_id,
        fluxo="lembrete",
        tipo="lembrete.toque",
        dados={"lembrete_id": "id"},
        disparado_em=agora,
    )

    assert contexto.usuario is usuario
    assert contexto.id_entrada == "entrada-1"
    assert evento.usuario_id == usuario_id
    assert evento.tipo == "lembrete.toque"


def test_chave_texto_e_dados_de_estado_usam_mapeamentos_tipados() -> None:
    chave = ChaveTexto("crise.resposta_fixa")
    dados: Mapping[str, object] = {"ok": 1}
    assert str(chave) == "crise.resposta_fixa"
    assert dados["ok"] == 1
