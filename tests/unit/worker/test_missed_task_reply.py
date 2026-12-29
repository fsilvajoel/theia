"""Mensagem sem tarefa: orienta na primeira vez e manda a ajuda na segunda seguida."""

import pytest
from tests.fakes.cenario_lembrete import CenarioLembrete

from tehia.modulos.captura.dominio.schema_extracao import TarefaExtraida
from tehia.modulos.conversa.textos.carregador import Textos
from tehia.shared.conversa.acoes import ChaveTexto
from tehia.shared.resultado import Ok


def _text(key: str) -> str:
    rendered = Textos.carregar().renderizar(ChaveTexto(key), {})
    assert isinstance(rendered, Ok)
    return rendered.valor


def _last(scenario: CenarioLembrete) -> str:
    return scenario.canal.mensagens_enviadas[-1][1]


async def _scenario(config: dict[str, str] | None = None) -> CenarioLembrete:
    scenario = CenarioLembrete(config)
    await scenario._usuario_ativo()  # noqa: SLF001
    scenario.extrator.resultado = Ok([])
    return scenario


@pytest.mark.parametrize(
    ("config", "help_key"),
    [
        ({}, "comandos.ajuda.lista"),
        (
            {"desafios_ativos": "true", "jogo_unico_ativo": "true"},
            "comandos.ajuda.lista_com_desafio_jogo_unico",
        ),
    ],
)
async def test_second_miss_in_a_row_sends_the_help(config: dict[str, str], help_key: str) -> None:
    scenario = await _scenario(config)

    await scenario.responder("qualquer coisa solta")
    assert _last(scenario) == _text("captura.nao_achei")

    await scenario.responder("outra coisa solta")
    assert _last(scenario) == _text(help_key)

    # Depois da ajuda a contagem recomeça.
    await scenario.responder("mais uma coisa qualquer")
    assert _last(scenario) == _text("captura.nao_achei")


async def test_greeting_keeps_its_text_and_resets_the_count() -> None:
    scenario = await _scenario()
    await scenario.responder("qualquer coisa solta")

    await scenario.responder("oi")
    assert _last(scenario) == _text("captura.sem_tarefa")

    await scenario.responder("outra coisa solta")
    assert _last(scenario) == _text("captura.nao_achei")


async def test_valid_task_after_a_miss_is_noted() -> None:
    scenario = await _scenario()
    await scenario.responder("qualquer coisa solta")
    scenario.extrator.resultado = Ok([TarefaExtraida("comprar pão")])

    await scenario.responder("preciso comprar pão")

    await scenario.responder("1")

    assert [t.texto for _, novas, _ in scenario.tarefas.criadas for t in novas] == ["Comprar pão"]
    assert _last(scenario) == _text("captura.salvo")
