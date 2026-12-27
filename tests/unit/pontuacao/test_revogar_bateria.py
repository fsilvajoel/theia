"""Testes do fluxo de revogação da bateria do dia."""

from datetime import UTC, datetime
from uuid import uuid4

import pytest
from tests.fakes.bateria import FakeBateria
from tests.fakes.fechamento import FakeDias

from tehia.modulos.pontuacao.casos_de_uso.bateria import BateriaCasoDeUso
from tehia.modulos.pontuacao.dominio.bateria import Bateria, ConsentimentoBateria
from tehia.modulos.pontuacao.fluxos.revogar_bateria import FluxoRevogarBateria
from tehia.shared.conversa.acoes import EnviarTexto
from tehia.shared.conversa.contexto import Contexto, UsuarioContexto
from tehia.shared.ids import UsuarioId
from tehia.shared.portas.canal import MensagemRecebida as CanalMensagemRecebida
from tehia.shared.resultado import Ok

AGORA = datetime(2026, 12, 12, 12, 0, tzinfo=UTC)
FONE = "5511988887777@s.whatsapp.net"


@pytest.mark.parametrize("consentimento_previo", [ConsentimentoBateria.ACEITO, None])
async def test_revogar_bateria_retira_consentimento_e_apaga_valores(
    consentimento_previo: ConsentimentoBateria | None,
) -> None:
    """Revogar (idempotente, com ou sem consentimento prévio) marca RETIRADO e apaga valores."""
    usuario_id = UsuarioId(uuid4())
    repositorio = FakeBateria()
    if consentimento_previo is not None:
        repositorio.consentimentos[usuario_id] = consentimento_previo
        repositorio.valores[(usuario_id, AGORA.date())] = Bateria.BAIXA

    fluxo = FluxoRevogarBateria(BateriaCasoDeUso(repositorio, FakeDias()))

    entrada = CanalMensagemRecebida(
        canal="evolution",
        id_externo="m1",
        remetente=FONE,
        tipo="texto",
        texto="sem bateria",
        encaminhada=False,
        recebida_em=AGORA.isoformat(),
    )
    contexto = Contexto(
        usuario=UsuarioContexto(
            id=usuario_id,
            status="ativo",
            fuso="America/Sao_Paulo",
            destino=FONE,
        ),
        agora=AGORA,
        id_entrada="m1",
        flags={"bateria_ativa": True},
    )

    resultado = await fluxo.iniciar(entrada, contexto)

    assert isinstance(resultado, Ok)
    acoes = resultado.valor
    assert len(acoes) == 1
    assert isinstance(acoes[0], EnviarTexto)
    assert str(acoes[0].chave) == "checkin.bateria.revogado"
    assert await repositorio.consentimento(usuario_id) is ConsentimentoBateria.RETIRADO
    assert (usuario_id, AGORA.date()) not in repositorio.valores
