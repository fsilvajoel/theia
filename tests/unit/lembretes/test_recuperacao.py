"""Recuperação de atrasos: até 2 h envia uma vez, acima expira; sem duplicar nem furar a pausa."""

from datetime import UTC, datetime, timedelta
from uuid import uuid4

import pytest
from tests.fakes.cenario_lembrete import CenarioLembrete

from tehia.modulos.lembretes.fluxos.lembrete import Pontualidade, classificar_atraso

AGORA = datetime(2026, 12, 12, 12, 0, tzinfo=UTC)


@pytest.mark.parametrize(
    ("atraso", "esperado"),
    [
        (timedelta(0), Pontualidade.NO_HORARIO),
        (timedelta(minutes=5), Pontualidade.NO_HORARIO),
        (timedelta(minutes=5, seconds=1), Pontualidade.RECUPERADO),
        (timedelta(minutes=90), Pontualidade.RECUPERADO),
        (timedelta(hours=2), Pontualidade.RECUPERADO),
        (timedelta(hours=2, seconds=1), Pontualidade.EXPIRADO),
    ],
)
def test_bordas_do_atraso(atraso: timedelta, esperado: Pontualidade) -> None:
    assert classificar_atraso(AGORA - atraso, AGORA) is esperado


async def test_atraso_de_90_minutos_envia_uma_vez_sem_rajada() -> None:
    cenario = CenarioLembrete()
    tarefa = await cenario.criar_tarefa("pagar boleto")
    devido = cenario.relogio.agora() - timedelta(minutes=90)

    await cenario.disparar(tarefa, devido)
    await cenario.disparar(tarefa, devido)

    assert cenario.textos_perguntados() == ["Foi mal, atrasei: pagar boleto"]
    # O toque seguinte parte de agora, não do horário original: nada vence em seguida.
    assert cenario.quando_agendado(f"lembrete.{tarefa}.2") == cenario.relogio.agora() + timedelta(
        minutes=30
    )


async def test_mesmo_toque_com_outra_chave_nao_reenvia() -> None:
    cenario = CenarioLembrete()
    tarefa = await cenario.criar_tarefa("pagar boleto")
    devido = cenario.relogio.agora()

    await cenario.disparar(tarefa, devido)
    await cenario.disparar(tarefa, devido, chave=f"outra-{uuid4()}")

    assert len(cenario.canal.perguntas_feitas) == 1


async def test_atraso_alem_da_janela_expira_sem_envio() -> None:
    cenario = CenarioLembrete()
    tarefa = await cenario.criar_tarefa("pagar boleto")

    await cenario.disparar(tarefa, cenario.relogio.agora() - timedelta(hours=2, seconds=1))

    assert cenario.canal.perguntas_feitas == []
    assert cenario.fila.agendadas == []
    assert "lembrete.expirado" in cenario.tipos_de_evento()


async def test_pausa_ativa_bloqueia_a_recuperacao() -> None:
    cenario = CenarioLembrete()
    tarefa = await cenario.criar_tarefa("pagar boleto")
    await cenario.pausar()

    await cenario.disparar(tarefa, cenario.relogio.agora() - timedelta(minutes=90))

    assert cenario.canal.perguntas_feitas == []
    assert cenario.fila.agendadas == []
    assert "proativo.suprimido" in cenario.tipos_de_evento()
