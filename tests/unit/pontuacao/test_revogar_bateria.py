"""Testes do fluxo de revogação da bateria do dia."""

from datetime import UTC, datetime
from uuid import uuid4

from tests.fakes.bateria import FakeBateria
from tests.fakes.fechamento import FakeDias

from tehia.modulos.pontuacao.casos_de_uso.bateria import BateriaCasoDeUso
from tehia.modulos.pontuacao.dominio.bateria import Bateria, ConsentimentoBateria
from tehia.modulos.pontuacao.fluxos.revogar_bateria import (
    FLUXO_REVOGAR_BATERIA,
    FluxoRevogarBateria,
)
from tehia.shared.conversa.contexto import Contexto, UsuarioContexto
from tehia.shared.ids import UsuarioId
from tehia.shared.portas.canal import MensagemRecebida as CanalMensagemRecebida
from tehia.shared.resultado import Ok

AGORA = datetime(2026, 12, 12, 12, 0, tzinfo=UTC)
FONE = "5511988887777@s.whatsapp.net"


async def test_revogar_bateria_chama_revogar_e_responde() -> None:
    """Revogar chama bateria.revogar e responde com a chave de revogado."""
    usuario_id = UsuarioId(uuid4())
    repositorio = FakeBateria()
    repositorio.consentimentos[usuario_id] = ConsentimentoBateria.ACEITO
    # Simular que já tinha algum valor de bateria gravado
    repositorio.valores[(usuario_id, AGORA.date())] = Bateria.BAIXA

    bateria = BateriaCasoDeUso(repositorio, FakeDias())
    fluxo = FluxoRevogarBateria(bateria)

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
    # Verifica que é um EnviarTexto com a chave correta
    from tehia.shared.conversa.acoes import EnviarTexto

    assert isinstance(acoes[0], EnviarTexto)
    assert str(acoes[0].chave) == "checkin.bateria.revogado"

    # Verifica que o consentimento foi revogado (RETIRADO) e os valores apagados
    assert await repositorio.consentimento(usuario_id) is ConsentimentoBateria.RETIRADO
    assert (usuario_id, AGORA.date()) not in repositorio.valores


async def test_revogar_bateria_sem_consentimento_previo_ainda_revogar() -> None:
    """Mesmo sem consentimento prévio, o fluxo chama revogar (idempotente)."""
    usuario_id = UsuarioId(uuid4())
    repositorio = FakeBateria()
    # Sem consentimento prévio (AUSENTE)

    bateria = BateriaCasoDeUso(repositorio, FakeDias())
    fluxo = FluxoRevogarBateria(bateria)

    entrada = CanalMensagemRecebida(
        canal="evolution",
        id_externo="m1",
        remetente=FONE,
        tipo="texto",
        texto="parar bateria",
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
    # revogar foi chamado e setou RETIRADO
    assert await repositorio.consentimento(usuario_id) is ConsentimentoBateria.RETIRADO


def test_fluxo_tem_nome_correto() -> None:
    """O fluxo tem o nome esperado para registro."""
    assert FLUXO_REVOGAR_BATERIA == "bateria_revogar"
    fluxo = FluxoRevogarBateria(BateriaCasoDeUso(FakeBateria(), FakeDias()))
    assert fluxo.nome == "bateria_revogar"
