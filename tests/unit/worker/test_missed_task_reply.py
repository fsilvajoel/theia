"""Mensagem sem tarefa: orienta na primeira vez e manda a ajuda na segunda seguida."""

from uuid import uuid4

import pytest
from tests.fakes.cenario_lembrete import INICIO, CenarioLembrete

from tehia.modulos.captura.dominio.schema_extracao import TarefaExtraida
from tehia.modulos.captura.fluxos.captura import FluxoCaptura
from tehia.modulos.conversa.textos.carregador import Textos
from tehia.shared.conversa.acoes import Acao, ChaveTexto, EnviarTexto
from tehia.shared.conversa.contexto import Contexto, UsuarioContexto
from tehia.shared.conversa.estado import EstadoConversa
from tehia.shared.ids import UsuarioId
from tehia.shared.portas.canal import MensagemRecebida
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


async def _smart_capture(
    scenario: CenarioLembrete, text: str, state: EstadoConversa | None
) -> list[Acao]:
    """O que o interpretador usa quando a IA responde "nada"."""
    user = await scenario._usuario_ativo()  # noqa: SLF001
    flow = FluxoCaptura(scenario.extrator, scenario.tarefas)
    context = Contexto(
        UsuarioContexto(user, "ativo", "America/Sao_Paulo", "5511900000000"), INICIO, "m1", {}
    )
    message = MensagemRecebida("evolution", "m1", "r", "texto", text, False, "")
    return await flow.without_task(message, state, context)


@pytest.mark.parametrize(
    ("data", "key"),
    [(None, "captura.nao_achei"), ({"sem": 1}, "comandos.ajuda.lista")],
)
async def test_nothing_from_the_interpreter_counts_as_a_miss(
    data: dict[str, int] | None, key: str
) -> None:
    scenario = await _scenario()
    state = None
    if data is not None:
        state = EstadoConversa(
            UsuarioId(uuid4()), "captura", "aguardando_texto", dict(data), INICIO, INICIO
        )

    actions = await _smart_capture(scenario, "qualquer coisa solta", state)

    assert isinstance(actions[0], EnviarTexto)
    assert actions[0].chave == key
