"""Pergunta única sobre o resumo e o comando com horário, sem IA."""

from datetime import UTC, datetime, time, timedelta
from uuid import uuid4

import pytest
from tests.fakes.challenges import FakeSummaryPreference
from tests.fakes.whatsapp_link import FakePhoneSide

from tehia.modulos.comandos.fluxos.resumo import SummaryTimeFlow
from tehia.modulos.conversa.app.summary_question import SummaryQuestion
from tehia.shared.conversa.acoes import Acao, ChaveTexto, EnviarTexto, Pausar
from tehia.shared.conversa.contexto import Contexto, StatusUsuario, UsuarioContexto
from tehia.shared.conversa.summary_command import SummaryCommand, parse_summary_command
from tehia.shared.ids import UsuarioId
from tehia.shared.portas.canal import MensagemRecebida
from tehia.shared.resultado import Ok

NOW = datetime(2027, 1, 4, 12, tzinfo=UTC)
USER = UsuarioId(uuid4())
REPLY: Acao = EnviarTexto(ChaveTexto("tarefas.anotada"))


class Config:
    def __init__(self, on: bool) -> None:
        self.value = "true" if on else "false"

    def get(self, chave: str) -> str | None:
        return self.value


def context(status: StatusUsuario = "ativo") -> Contexto:
    return Contexto(
        usuario=UsuarioContexto(id=USER, status=status, fuso="America/Sao_Paulo", destino="d"),
        agora=NOW,
        id_entrada="e",
        flags={},
    )


def message(text: str) -> MensagemRecebida:
    return MensagemRecebida(
        canal="whatsapp",
        id_externo="m",
        remetente="d",
        tipo="texto",
        texto=text,
        encaminhada=False,
        recebida_em="2027-01-04T12:00:00Z",
    )


@pytest.mark.parametrize(
    ("text", "expected"),
    [
        ("RESUMO 20:00", SummaryCommand(time(20))),
        ("  resumo às 23h55 ", SummaryCommand(time(23, 55))),
        ("resumo 12h", SummaryCommand(time(12))),
        ("RESUMO 11:59", SummaryCommand(None)),
        ("RESUMO 00:00", SummaryCommand(None)),
        ("RESUMO 25:00", SummaryCommand(None)),
        ("quero um resumo às 20:00 do livro", None),
        ("resumo", None),
    ],
)
def test_parses_only_the_whole_command(text: str, expected: SummaryCommand | None) -> None:
    assert parse_summary_command(text) == expected


async def test_time_command_turns_it_on_and_counts_as_asked() -> None:
    preference = FakeSummaryPreference()
    await preference.set_summary(USER, False)

    result = await SummaryTimeFlow(preference).iniciar(message("RESUMO 21:30"), context())

    assert result == Ok([EnviarTexto(ChaveTexto("resumo_dia.horario_definido"), {"hora": "21:30"})])
    choice = await preference.choice(USER)
    assert (choice.on, choice.at, choice.asked) == (True, time(21, 30), True)


async def test_asks_only_once() -> None:
    question = SummaryQuestion(FakeSummaryPreference(), Config(True))

    first = await question.after_reply(message("oi"), [REPLY], context())
    again = await question.after_reply(message("oi"), [REPLY], context())
    later = await question.claim(USER, NOW + timedelta(days=1))

    assert first == [REPLY, EnviarTexto(ChaveTexto("resumo_dia.pergunta"), {"hora": "20:45"})]
    assert again == [REPLY]
    assert later == []


@pytest.mark.parametrize(
    ("on", "status", "actions"),
    [
        (False, "ativo", [REPLY]),
        (True, "novo", [REPLY]),
        (True, "ativo", []),
        (True, "ativo", [REPLY, Pausar("pedido")]),
    ],
)
async def test_does_not_mark_when_the_question_does_not_appear(
    on: bool, status: StatusUsuario, actions: list[Acao]
) -> None:
    preference = FakeSummaryPreference()

    result = await SummaryQuestion(preference, Config(on)).after_reply(
        message("oi"), actions, context(status)
    )

    assert result == actions
    assert not preference.asked


async def test_waits_while_a_link_code_is_pending() -> None:
    preference = FakeSummaryPreference()
    linking = FakePhoneSide(waiting=True)
    question = SummaryQuestion(preference, Config(True), linking)

    assert await question.claim(USER, NOW) == []
    assert not preference.asked

    linking.waiting = False
    assert len(await question.claim(USER, NOW)) == 1
