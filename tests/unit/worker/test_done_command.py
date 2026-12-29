"""Comando FIZ: conclui e pontua pela lista, inclusive tarefa que nunca gerou lembrete."""

from datetime import timedelta
from uuid import UUID

import pytest
from tests.fakes.cenario_lembrete import CenarioLembrete

from tehia.modulos.captura.tarefa.dominio.tarefa import StatusTarefa
from tehia.modulos.conversa.textos.carregador import Textos
from tehia.shared.conversa.acoes import ChaveTexto
from tehia.shared.conversa.done_command import (
    DoneCommand,
    matching_past,
    parse_done,
    parse_past_done,
)
from tehia.shared.ids import PerguntaId
from tehia.shared.resultado import Ok
from tehia.shared.tempo import dia_local


def _text(key: str, **variables: str) -> str:
    rendered = Textos.carregar().renderizar(ChaveTexto(key), variables)
    assert isinstance(rendered, Ok)
    return rendered.valor


def _last(scenario: CenarioLembrete) -> str:
    return scenario.canal.mensagens_enviadas[-1][1]


def _status(scenario: CenarioLembrete, task: UUID) -> StatusTarefa:
    return next(t.status for t in scenario.tarefas.tarefas if t.id == task)


async def _day_points(scenario: CenarioLembrete) -> int:
    user = scenario.tarefas.tarefas[0].usuario_id
    today = dia_local(scenario.relogio.agora(), "America/Sao_Paulo")
    return await scenario.points.pontos_do_dia(user, today)


@pytest.mark.parametrize("command", ["FIZ", "feito", "Concluir", "conclui!"])
async def test_lists_pending_and_completes_the_chosen_number(command: str) -> None:
    scenario = CenarioLembrete()
    first = await scenario.criar_tarefa("pagar boleto", weight=3)
    second = await scenario.criar_tarefa("ligar pro dentista", weight=5)

    await scenario.responder(command)
    assert _last(scenario) == _text(
        "comandos.concluir.pergunta", resumo="1. pagar boleto\n2. ligar pro dentista"
    )

    await scenario.responder("2")

    assert _last(scenario) == _text("pontuacao.progresso", pontos="5", meta="10")
    assert _status(scenario, second) is StatusTarefa.FEITA
    assert _status(scenario, first) is StatusTarefa.PENDENTE
    assert await _day_points(scenario) == 5


async def test_single_pending_task_still_asks_for_the_number() -> None:
    scenario = CenarioLembrete()
    task = await scenario.criar_tarefa("regar as plantas")

    await scenario.responder("fiz")

    assert "1. regar as plantas" in _last(scenario)
    assert _status(scenario, task) is StatusTarefa.PENDENTE


async def test_repeating_the_answer_scores_only_once() -> None:
    scenario = CenarioLembrete()
    await scenario.criar_tarefa("pagar boleto", weight=3)
    await scenario.criar_tarefa("outra", weight=1)

    await scenario.responder("fiz")
    await scenario.responder("1", id_mensagem="done")
    await scenario.responder("1", id_mensagem="done")
    await scenario.responder("fiz")
    assert "1. outra" in _last(scenario)
    assert "pagar boleto" not in _last(scenario)

    assert await _day_points(scenario) == 3
    assert len(scenario.points.eventos) == 1


async def test_invalid_number_repeats_the_list_and_cancel_ends() -> None:
    scenario = CenarioLembrete()
    task = await scenario.criar_tarefa("pagar boleto")
    await scenario.responder("fiz")

    await scenario.responder("7")
    assert "1. pagar boleto" in _last(scenario)

    await scenario.responder("cancelar")
    assert _last(scenario) == _text("comandos.concluir.cancelado")
    assert _status(scenario, task) is StatusTarefa.PENDENTE


async def test_state_expires_after_one_hour() -> None:
    scenario = CenarioLembrete()
    task = await scenario.criar_tarefa("pagar boleto")
    await scenario.responder("fiz")
    scenario.ir_para(scenario.relogio.agora() + timedelta(hours=1))

    await scenario.responder("1")

    assert _last(scenario) == _text("comandos.concluir.cancelado")
    assert _status(scenario, task) is StatusTarefa.PENDENTE


async def test_without_pending_tasks_answers_kindly() -> None:
    scenario = CenarioLembrete()
    await scenario._usuario_ativo()  # noqa: SLF001

    await scenario.responder("fiz")

    assert _last(scenario) == _text("comandos.concluir.sem_tarefa")


@pytest.mark.parametrize("toque_sent", [False, True])
async def test_completed_task_gets_no_further_reminders(toque_sent: bool) -> None:
    scenario = CenarioLembrete()
    task = await scenario.criar_tarefa("pagar boleto")
    if toque_sent:
        await scenario.disparar(task, scenario.relogio.agora())
    asked = len(scenario.canal.perguntas_feitas)

    await scenario.responder("concluir")
    await scenario.responder("1")
    due = scenario.relogio.agora() + timedelta(minutes=30)
    scenario.ir_para(due)
    await scenario.disparar(task, due, toque=2 if toque_sent else 1)

    assert _status(scenario, task) is StatusTarefa.FEITA
    assert len(scenario.canal.perguntas_feitas) == asked
    assert "lembrete.descartado" in scenario.tipos_de_evento()


async def test_completing_a_reminded_task_counts_as_answered() -> None:
    scenario = CenarioLembrete()
    task = await scenario.criar_tarefa("pagar boleto")
    await scenario.disparar(task, scenario.relogio.agora())
    user = scenario.tarefas.tarefas[0].usuario_id

    await scenario.responder("concluir")
    await scenario.responder("1")

    later = scenario.relogio.agora() + timedelta(hours=3)
    assert await scenario.tarefas.contar_sem_resposta_consecutivas(user, None, later) == 0


async def test_fiz_answering_an_open_reminder_completes_that_task() -> None:
    scenario = CenarioLembrete()
    other = await scenario.criar_tarefa("sem horario")
    reminded = await scenario.criar_tarefa("pagar boleto")
    await scenario.disparar(reminded, scenario.relogio.agora())

    await scenario.responder("Fiz")

    assert _status(scenario, reminded) is StatusTarefa.FEITA
    assert _status(scenario, other) is StatusTarefa.PENDENTE
    assert _last(scenario) == _text("pontuacao.progresso", pontos="1", meta="10")


async def _is_open(scenario: CenarioLembrete, question_id: str) -> bool:
    question = await scenario.perguntas.por_id(PerguntaId(UUID(question_id)))
    assert question is not None
    return question.respondida_em is None


async def test_completing_by_list_closes_only_that_task_questions() -> None:
    scenario = CenarioLembrete()
    other = await scenario.criar_tarefa("outra")
    task = await scenario.criar_tarefa("pagar boleto")
    now = scenario.relogio.agora()
    await scenario.disparar(other, now)
    await scenario.disparar(task, now)
    await scenario.disparar(task, now, toque=2)
    other_question, first, second = (p[1] for p in scenario.canal.perguntas_feitas)

    await scenario.responder("concluir")
    await scenario.responder("2")

    assert not await _is_open(scenario, first)
    assert not await _is_open(scenario, second)
    assert await _is_open(scenario, other_question)
    assert _status(scenario, other) is StatusTarefa.PENDENTE


@pytest.mark.parametrize("answer", ["Fiz", "1"])
async def test_next_answer_does_not_fall_on_the_closed_question(answer: str) -> None:
    scenario = CenarioLembrete()
    task = await scenario.criar_tarefa("pagar boleto")
    await scenario.disparar(task, scenario.relogio.agora())
    await scenario.responder("concluir")
    await scenario.responder("1")

    await scenario.responder(answer)

    assert _last(scenario) != _text("lembrete.nada_pendente")
    assert len(scenario.points.eventos) == 1


@pytest.mark.parametrize("word", ["feito", "Feito!", "fiz!"])
async def test_done_word_with_open_reminder_completes_the_reminded_task(word: str) -> None:
    scenario = CenarioLembrete()
    other = await scenario.criar_tarefa("sem horario")
    reminded = await scenario.criar_tarefa("pagar boleto")
    await scenario.disparar(reminded, scenario.relogio.agora())
    (question,) = (p[1] for p in scenario.canal.perguntas_feitas)

    await scenario.responder(word)

    assert _status(scenario, reminded) is StatusTarefa.FEITA
    assert _status(scenario, other) is StatusTarefa.PENDENTE
    assert _last(scenario) == _text("pontuacao.progresso", pontos="1", meta="10")
    assert not await _is_open(scenario, question)
    assert f"lembrete.{reminded}.2" not in scenario.chaves_pendentes()


async def test_done_word_after_the_question_expired_shows_the_list() -> None:
    scenario = CenarioLembrete()
    task = await scenario.criar_tarefa("pagar boleto")
    await scenario.disparar(task, scenario.relogio.agora())
    scenario.ir_para(scenario.relogio.agora() + timedelta(hours=13))

    await scenario.responder("feito")

    assert "1. pagar boleto" in _last(scenario)
    assert _status(scenario, task) is StatusTarefa.PENDENTE


async def test_help_mentions_the_command() -> None:
    assert "FIZ:" in _text("comandos.ajuda.lista")


@pytest.mark.parametrize("command", ["Fiz 1", "feito 2", "FIZ 9!"])
async def test_done_with_number_lists_first_and_marks_nothing(command: str) -> None:
    scenario = CenarioLembrete()
    first = await scenario.criar_tarefa("pagar boleto")
    second = await scenario.criar_tarefa("ligar pro dentista")

    await scenario.responder(command)

    assert _last(scenario) == _text(
        "comandos.concluir.pergunta", resumo="1. pagar boleto\n2. ligar pro dentista"
    )
    assert _status(scenario, first) is StatusTarefa.PENDENTE
    assert _status(scenario, second) is StatusTarefa.PENDENTE


@pytest.mark.parametrize("answer", ["fiz 2", "Feito 2."])
async def test_done_with_number_completes_from_the_list_just_shown(answer: str) -> None:
    scenario = CenarioLembrete()
    first = await scenario.criar_tarefa("pagar boleto")
    second = await scenario.criar_tarefa("ligar pro dentista")
    await scenario.responder("fiz")

    await scenario.responder(answer)

    assert _status(scenario, second) is StatusTarefa.FEITA
    assert _status(scenario, first) is StatusTarefa.PENDENTE


async def test_done_with_number_after_the_list_expired_lists_again() -> None:
    scenario = CenarioLembrete()
    task = await scenario.criar_tarefa("pagar boleto")
    await scenario.responder("fiz")
    scenario.ir_para(scenario.relogio.agora() + timedelta(hours=1))

    await scenario.responder("fiz 1")

    assert "1. pagar boleto" in _last(scenario)
    assert _status(scenario, task) is StatusTarefa.PENDENTE


async def test_done_with_number_and_open_reminder_still_asks() -> None:
    scenario = CenarioLembrete()
    task = await scenario.criar_tarefa("pagar boleto")
    await scenario.disparar(task, scenario.relogio.agora())

    await scenario.responder("fiz 1")

    assert "1. pagar boleto" in _last(scenario)
    assert _status(scenario, task) is StatusTarefa.PENDENTE


@pytest.mark.parametrize(
    ("text", "command"),
    [
        ("marca o pão como feito", DoneCommand(words=("pao",))),
        ("Marque a tarefa do dentista como concluída.", DoneCommand(words=("dentista",))),
        ("marca a 2 como feita", DoneCommand(numbers=(2,))),
        ("risca o pão", DoneCommand(words=("pao",))),
        ("risca a tarefa 2", DoneCommand(numbers=(2,))),
        ("2 feito", DoneCommand(numbers=(2,))),
        ("fiz a tarefa 2", DoneCommand(numbers=(2,))),
        ("terminei tudo", DoneCommand(everything=True)),
        ("tudo feito", DoneCommand(everything=True)),
        ("marca tudo como feito", DoneCommand(everything=True)),
        ("risca tudo", DoneCommand(everything=True)),
        ("risca o pão da lista", None),
        ("marca dentista amanhã", None),
        ("pão feito", None),
    ],
)
def test_done_with_other_words(text: str, command: DoneCommand | None) -> None:
    assert parse_done(text) == command


def test_everything_is_not_a_bare_done() -> None:
    assert not DoneCommand(everything=True).bare


@pytest.mark.parametrize(
    ("text", "task"),
    [
        ("paguei a luz", "Pagar a luz"),
        ("Já paguei a luz!", "pagar a luz"),
        ("comprei o pão", "Comprar pão"),
        ("liguei pro dentista", "Ligar pro dentista"),
        ("entreguei o relatório", "Entregar o relatório"),
        ("marquei o médico", "Marcar médico"),
        ("comecei o curso", "Começar o curso"),
        ("vendi o sofá", "Vender o sofá"),
        ("pedi o remédio", "Pedir remédio"),
        ("levei o cachorro", "Levar os cachorros"),
        ("pão feito", "Comprar pão"),
        ("a tarefa do dentista feita", "Ligar pro dentista"),
        ("o relatório já foi feito", "Entregar o relatório"),
    ],
)
def test_past_notice_matches_the_task(text: str, task: str) -> None:
    past = parse_past_done(text)
    assert past is not None
    assert matching_past(past, ["Regar as plantas", task]) == [1]


@pytest.mark.parametrize(
    ("text", "task"),
    [
        ("comprei o pão", "Ligar pro dentista"),
        ("comprei o pão", "Fazer pão"),
        ("paguei o carro", "Pagar o carroceiro"),
        ("paguei a luz", "Ver a luz"),
        ("paguei", "Pagar a luz"),
        ("paguei a luz?", "Pagar a luz"),
        ("não paguei a luz", "Pagar a luz"),
        ("paguei a luz e a água", "Pagar a luz"),
        ("pão feito?", "Comprar pão"),
        ("o pão não foi feito", "Comprar pão"),
        ("bem feito", "Comprar pão"),
    ],
)
def test_past_notice_does_not_match(text: str, task: str) -> None:
    past = parse_past_done(text)
    assert past is None or matching_past(past, [task]) == []


async def test_past_verb_concludes_the_only_match() -> None:
    scenario = CenarioLembrete()
    light = await scenario.criar_tarefa("Pagar a luz")
    other = await scenario.criar_tarefa("Comprar pão")

    await scenario.responder("paguei a luz")

    assert _status(scenario, light) is StatusTarefa.FEITA
    assert _status(scenario, other) is StatusTarefa.PENDENTE


async def test_past_verb_with_two_alike_asks() -> None:
    scenario = CenarioLembrete()
    light = await scenario.criar_tarefa("Pagar conta de luz")
    water = await scenario.criar_tarefa("Pagar conta de água")

    await scenario.responder("paguei a conta")

    assert _last(scenario) == _text(
        "comandos.concluir.pergunta", resumo="1. Pagar conta de luz\n2. Pagar conta de água"
    )
    assert _status(scenario, light) is StatusTarefa.PENDENTE
    assert _status(scenario, water) is StatusTarefa.PENDENTE


@pytest.mark.parametrize("text", ["terminei tudo", "tudo feito"])
async def test_done_everything_only_lists(text: str) -> None:
    scenario = CenarioLembrete()
    task = await scenario.criar_tarefa("pagar boleto")
    await scenario.disparar(task, scenario.relogio.agora())

    await scenario.responder(text)

    assert "1. pagar boleto" in _last(scenario)
    assert _status(scenario, task) is StatusTarefa.PENDENTE
