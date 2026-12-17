"""O "Fiz" soma o peso da tarefa uma única vez e mostra o progresso até a meta."""

from datetime import date

from tests.fakes.cenario_lembrete import CenarioLembrete

from tehia.modulos.conversa.textos.carregador import Textos
from tehia.shared.tempo import dia_local


def _progress(points: int, goal: int) -> str:
    template = Textos.carregar().textos["pontuacao.progresso"]
    return template.format(pontos=points, meta=goal)


async def test_done_adds_weight_and_shows_progress() -> None:
    scenario = CenarioLembrete()
    task = await scenario.criar_tarefa("pagar boleto", weight=3)
    await scenario.disparar(task, scenario.relogio.agora())

    await scenario.responder("1")

    assert [e.tarefa_id for e in scenario.points.eventos.values()] == [task]
    assert scenario.canal.mensagens_enviadas[-1][1] == _progress(3, 10)


async def test_repeated_done_counts_only_once() -> None:
    scenario = CenarioLembrete()
    task = await scenario.criar_tarefa("pagar boleto", weight=3)
    await scenario.disparar(task, scenario.relogio.agora())
    scenario.ir_para(scenario.quando_agendado(f"lembrete.{task}.2"))
    await scenario.executar_agendado(f"lembrete.{task}.2")

    await scenario.responder("1", id_mensagem="done")
    await scenario.responder("1", id_mensagem="done")
    await scenario.responder("1")  # responde a pergunta antiga do 1º toque

    (event,) = scenario.points.eventos.values()
    today = dia_local(scenario.relogio.agora(), "America/Sao_Paulo")
    assert await scenario.points.pontos_do_dia(event.usuario_id, today) == 3


async def test_chosen_goal_is_used_in_progress() -> None:
    scenario = CenarioLembrete()
    task = await scenario.criar_tarefa("pagar boleto", weight=5)
    await scenario.disparar(task, scenario.relogio.agora())
    user = scenario.tarefas.tarefas[0].usuario_id
    now = scenario.relogio.agora()
    for timezone in ("America/Sao_Paulo", "America/Manaus"):
        day = date.fromisoformat(dia_local(now, timezone))
        await scenario.days.definir_meta(user, day, 20)

    await scenario.responder("1")

    assert scenario.canal.mensagens_enviadas[-1][1] == _progress(5, 20)
