"""Pedido de remarcar, lido por código."""

import pytest

from tehia.shared.conversa.reschedule_command import Reschedule, parse_reschedule


@pytest.mark.parametrize(
    ("text", "words", "name"),
    [
        ("muda o dentista pra sexta", ("dentista",), "dentista"),
        ("Adia o pão para amanhã às 10h", ("pao",), "pão"),
        ("remarca o dentista", ("dentista",), "dentista"),
        ("remarque a reunião pro dia 15", ("reuniao",), "reunião"),
        ("passa o dentista pra segunda-feira", ("dentista",), "dentista"),
        ("muda o horário do dentista para as 15h", ("dentista",), "dentista"),
        ("adia a tarefa do dentista na sexta", ("dentista",), "dentista"),
        ("muda o dentista sexta que vem?", ("dentista",), "dentista"),
        ("passa a reunião pra semana que vem", ("reuniao",), "reunião"),
    ],
)
def test_reschedule_request(text: str, words: tuple[str, ...], name: str) -> None:
    assert parse_reschedule(text) == Reschedule(words, name)


@pytest.mark.parametrize(
    "text",
    [
        "mudar a senha do banco",
        "passar no mercado",
        "adiar o dentista",
        # "Passa" sem horário novo é recado ou tarefa.
        "passa no mercado",
        "passa o cartão pro João",
        "passa a roupa",
        "preciso remarcar o dentista",
        "muda",
        "muda tudo pra amanhã",
    ],
)
def test_not_a_reschedule_request(text: str) -> None:
    assert parse_reschedule(text) is None
