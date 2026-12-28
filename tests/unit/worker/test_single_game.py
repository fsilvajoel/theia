"""Um jogo só no WhatsApp: dias ativos e sequência no lugar de pontos, peso e meta."""

from datetime import date, timedelta
from uuid import uuid4

import pytest
from tests.fakes.cenario_lembrete import INICIO, CenarioLembrete
from tests.fakes.challenges import FakeActiveDays

from tehia.modulos.captura.dominio.schema_extracao import TarefaExtraida
from tehia.modulos.comandos.fluxos.peso import WeightRetiredFlow
from tehia.modulos.comandos.fluxos.progresso import GoalAsProgressFlow
from tehia.modulos.conversa.textos.carregador import Textos
from tehia.shared.conversa.acoes import ChaveTexto, EnviarTexto, LimparEstado
from tehia.shared.conversa.contexto import Contexto, UsuarioContexto
from tehia.shared.conversa.entrada import EventoProativo
from tehia.shared.conversa.estado import EstadoConversa
from tehia.shared.conversa.maquina import FluxoPorPassos
from tehia.shared.ids import UsuarioId
from tehia.shared.resultado import Ok
from tehia.shared.tempo import dia_local

_ON = {"jogo_unico_ativo": "true"}
_OLD_WORDS = ("ponto", "meta", "peso", "guilda")


def _text(key: str, **variables: str) -> str:
    rendered = Textos.carregar().renderizar(ChaveTexto(key), variables)
    assert isinstance(rendered, Ok)
    return rendered.valor


def _scenario() -> CenarioLembrete:
    return CenarioLembrete(dict(_ON))


def _last(scenario: CenarioLembrete) -> str:
    return scenario.canal.mensagens_enviadas[-1][1]


def _today() -> date:
    return date.fromisoformat(dia_local(INICIO, "America/Sao_Paulo"))


async def _past_days(scenario: CenarioLembrete, *offsets: int) -> None:
    user = await scenario.usuario_ativo()
    scenario.active_days.extra[user] = {_today() - timedelta(days=n) for n in offsets}


def _assert_no_old_game(message: str) -> None:
    assert not [word for word in _OLD_WORDS if word in message.lower()], message


async def test_reminder_done_shows_active_days_and_still_records_points() -> None:
    scenario = _scenario()
    task = await scenario.criar_tarefa("pagar boleto", weight=3)
    await scenario.disparar(task, scenario.relogio.agora())

    await scenario.responder("1")

    assert _last(scenario) == _text("jogo_unico.feito", dias="1", sequencia="1")
    _assert_no_old_game(_last(scenario))
    assert [e.pontos for e in scenario.points.eventos.values()] == [3]


async def test_done_command_counts_the_streak() -> None:
    scenario = _scenario()
    await _past_days(scenario, 1)
    await scenario.criar_tarefa("pagar boleto")

    await scenario.responder("fiz")
    await scenario.responder("1")

    assert _last(scenario) == _text("jogo_unico.feito", dias="2", sequencia="2")


async def test_milestone_is_celebrated_once() -> None:
    scenario = _scenario()
    await _past_days(scenario, 1, 2)
    await scenario.criar_tarefa("um")
    await scenario.criar_tarefa("dois")

    await scenario.responder("fiz")
    await scenario.responder("1")
    assert _last(scenario) == _text("jogo_unico.marco", dias="3")

    await scenario.responder("fiz")
    await scenario.responder("1")
    assert _last(scenario) == _text("jogo_unico.feito", dias="3", sequencia="3")


@pytest.mark.parametrize("command", ["meta", "META", "progresso"])
async def test_progress_commands_show_active_days(command: str) -> None:
    scenario = _scenario()
    await _past_days(scenario, 0, 1, 5)

    await scenario.responder(command)

    assert _last(scenario) == _text("jogo_unico.progresso", dias="3", sequencia="2")
    assert scenario.days.dias == {}


async def test_progress_without_streak_and_without_days() -> None:
    scenario = _scenario()
    await scenario.usuario_ativo()
    await scenario.responder("progresso")
    assert _last(scenario) == _text("jogo_unico.progresso_sem_dias")

    await _past_days(scenario, 5)
    await scenario.responder("progresso")
    assert _last(scenario) == _text("jogo_unico.progresso_sem_sequencia", dias="1")


async def test_weight_command_does_not_change_anything() -> None:
    scenario = _scenario()
    await scenario.criar_tarefa("pagar boleto", weight=3)

    await scenario.responder("peso")

    assert _last(scenario) == _text("comandos.peso.jogo_unico")


async def test_help_leaves_weight_out() -> None:
    scenario = _scenario()
    await scenario.usuario_ativo()

    await scenario.responder("ajuda")

    assert _last(scenario) == _text("comandos.ajuda.lista_jogo_unico")
    _assert_no_old_game(_last(scenario))


async def test_capture_confirmation_has_no_weight() -> None:
    scenario = _scenario()
    await scenario.usuario_ativo()
    scenario.extrator.resultado = Ok([TarefaExtraida(descricao="comprar pão", quando=None, peso=5)])

    await scenario.responder("comprar pão")

    question = scenario.canal.perguntas_feitas[-1]
    assert "1. Comprar pão" in question[2]
    assert "crítica" not in question[2]
    assert list(question[3]) == [
        _text("captura.opcao_salvar"),
        _text("captura.opcao_mudar"),
        _text("captura.opcao_descartar"),
    ]
    await scenario.responder("3")
    assert _last(scenario) == _text("captura.descartado")


async def test_off_keeps_todays_behaviour() -> None:
    scenario = CenarioLembrete({})
    await _past_days(scenario, 1, 2)
    await scenario.criar_tarefa("pagar boleto", weight=3)

    await scenario.responder("fiz")
    await scenario.responder("1")
    assert _last(scenario) == _text("pontuacao.progresso", pontos="3", meta="10")

    await scenario.responder("ajuda")
    assert _last(scenario) == _text("comandos.ajuda.lista")

    await scenario.responder("progresso")
    assert scenario.extrator.chamadas  # não é comando: vai para a captura


@pytest.mark.parametrize(
    ("flow", "step", "key"),
    [
        (GoalAsProgressFlow(FakeActiveDays()), "minimo", "jogo_unico.progresso_sem_dias"),
        (WeightRetiredFlow(), "valor", "comandos.peso.jogo_unico"),
    ],
)
async def test_question_left_open_before_the_flag_is_closed(
    flow: FluxoPorPassos, step: str, key: str
) -> None:
    user = UsuarioContexto(
        id=UsuarioId(uuid4()), status="ativo", fuso="America/Sao_Paulo", destino="x"
    )
    context = Contexto(usuario=user, agora=INICIO, id_entrada="m", flags={})
    state = EstadoConversa(user.id, flow.nome, step, {}, INICIO, INICIO + timedelta(hours=1))

    event = EventoProativo("e", user.id, flow.nome, "x", {}, INICIO)

    result = await flow.tratar(event, state, context)

    assert isinstance(result, Ok)
    reply, clear = result.valor
    assert isinstance(reply, EnviarTexto)
    assert reply.chave == ChaveTexto(key)
    assert isinstance(clear, LimparEstado)


async def test_muse_code_message_follows_the_flag() -> None:
    assert "pontos" not in _text("comandos.muse.codigo_jogo_unico", codigo="X")
