"""Os 3 toques são perguntas com opções, respondidas por voto ou por número."""

import pytest
from tests.fakes.cenario_lembrete import CenarioLembrete

from tehia.modulos.captura.tarefa.dominio.tarefa import StatusTarefa


async def test_three_touches_are_questions_with_three_options() -> None:
    scenario = CenarioLembrete()
    task = await scenario.criar_tarefa("pagar boleto")
    await scenario.disparar(task, scenario.relogio.agora())
    for touch in (2, 3):
        scenario.ir_para(scenario.quando_agendado(f"lembrete.{task}.{touch}"))
        await scenario.executar_agendado(f"lembrete.{task}.{touch}")

    assert [question[3] for question in scenario.canal.perguntas_feitas] == [
        ("Fiz", "Adiar 15 min", "Hoje não")
    ] * 3
    assert scenario.canal.mensagens_enviadas == []


@pytest.mark.parametrize("by_poll", [True, False])
async def test_done_by_poll_vote_or_number(by_poll: bool) -> None:
    scenario = CenarioLembrete()
    task = await scenario.criar_tarefa("pagar boleto")
    await scenario.disparar(task, scenario.relogio.agora())

    if by_poll:
        await scenario.vote("1")
    else:
        await scenario.responder("1")

    assert scenario.tarefas.tarefas[0].status is StatusTarefa.FEITA
    assert scenario.chaves_pendentes() == set()
