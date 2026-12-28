"""Meta diária no WhatsApp: escolher, ver no "Fiz" e tirar, só com a flag."""

import pytest
from tests.fakes.cenario_lembrete import CenarioLembrete

from tehia.modulos.conversa.textos.carregador import Textos
from tehia.shared.conversa.acoes import ChaveTexto
from tehia.shared.conversa.goal_command import GoalCommand, parse_goal_command
from tehia.shared.resultado import Ok

_ON = {"jogo_unico_ativo": "true", "meta_diaria_ativa": "true"}


def _text(key: str, **variables: str) -> str:
    rendered = Textos.carregar().renderizar(ChaveTexto(key), variables)
    assert isinstance(rendered, Ok)
    return rendered.valor


def _sent(scenario: CenarioLembrete) -> list[str]:
    return [message for _, message in scenario.canal.mensagens_enviadas]


@pytest.mark.parametrize(
    ("message", "expected"),
    [
        ("META 5", GoalCommand(5)),
        ("meta de 12 pontos.", GoalCommand(12)),
        ("sem meta", GoalCommand(None)),
        ("Tirar a meta", GoalCommand(None)),
        ("meta", None),
        ("meta 5 km de corrida", None),
        ("bater a meta 5", None),
    ],
)
def test_goal_command_is_the_whole_message(message: str, expected: GoalCommand | None) -> None:
    assert parse_goal_command(message) == expected


@pytest.mark.parametrize(
    ("message", "goal", "reply"),
    [("meta 8", 8, "escolhida"), ("meta 1", 3, "minimo"), ("meta 5000", 1000, "maximo")],
)
async def test_choosing_a_goal(message: str, goal: int, reply: str) -> None:
    scenario = CenarioLembrete(dict(_ON))
    user = await scenario.usuario_ativo()

    await scenario.responder(message)

    assert scenario.daily_goals.goals == {user: goal}
    assert _sent(scenario)[-1] == _text(f"meta_diaria.{reply}", meta=str(goal))


async def test_done_shows_points_over_the_goal_and_celebrates_it() -> None:
    scenario = CenarioLembrete(dict(_ON))
    await scenario.criar_tarefa("um", weight=3)
    await scenario.criar_tarefa("dois", weight=3)
    await scenario.responder("meta 5")

    await scenario.responder("fiz")
    await scenario.responder("1")
    assert _sent(scenario)[-2:] == [
        _text("jogo_unico.feito", dias="1", sequencia="1"),
        _text("meta_diaria.andamento", pontos="3", meta="5"),
    ]

    await scenario.responder("fiz")
    await scenario.responder("1")
    assert _sent(scenario)[-1] == _text("meta_diaria.batida", pontos="6", meta="5")


async def test_goal_and_progress_show_today_and_how_to_change() -> None:
    scenario = CenarioLembrete(dict(_ON))
    await scenario.usuario_ativo()

    await scenario.responder("meta")
    assert _sent(scenario)[-1] == _text("meta_diaria.como_escolher")

    await scenario.responder("meta 5")
    await scenario.responder("meta")
    assert _sent(scenario)[-2:] == [
        _text("meta_diaria.andamento", pontos="0", meta="5"),
        _text("meta_diaria.como_mudar"),
    ]

    await scenario.responder("sem meta")
    assert scenario.daily_goals.goals == {}
    assert _sent(scenario)[-1] == _text("meta_diaria.removida")


async def test_help_mentions_the_goal() -> None:
    scenario = CenarioLembrete(dict(_ON))
    await scenario.usuario_ativo()

    await scenario.responder("ajuda")

    assert _sent(scenario)[-1] == _text("comandos.ajuda.meta_diaria")


async def test_flag_off_keeps_the_single_game_as_it_was() -> None:
    scenario = CenarioLembrete({"jogo_unico_ativo": "true"})
    user = await scenario.usuario_ativo()
    scenario.daily_goals.goals[user] = 5
    await scenario.criar_tarefa("um", weight=3)

    await scenario.responder("fiz")
    await scenario.responder("1")
    await scenario.responder("sem meta")
    await scenario.responder("ajuda")

    assert scenario.daily_goals.goals == {user: 5}
    sent = _sent(scenario)
    assert _text("jogo_unico.feito_pontos", dias="1", sequencia="1", pontos="3") in sent
    assert _text("comandos.ajuda.meta_diaria") not in sent
