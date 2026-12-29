"""Pedido de remover, horários por extenso e chaves de lembrete."""

from datetime import UTC, datetime, timedelta
from uuid import UUID

import pytest

from tehia.shared.conversa.reminders import cancel_future_reminders
from tehia.shared.conversa.remove_command import parse_remove, parse_remove_numbers
from tehia.shared.conversa.when import format_delay, format_when

NOW = datetime(2026, 12, 12, 12, 0, tzinfo=UTC)  # sábado, 9h em São Paulo
ZONE = "America/Sao_Paulo"


@pytest.mark.parametrize(
    ("text", "words"),
    [
        ("tira o pão", ("pao",)),
        ("Apaga o dentista da lista.", ("dentista",)),
        ("tirar o lixo", ()),
        ("apaga tudo", ()),
        ("apagar", ()),
        ("preciso tirar o passaporte", ()),
        ("apaga a tarefa do dentista", ("dentista",)),
        ("tira o item pão da lista", ("pao",)),
        ("risca o pão da lista", ("pao",)),
        # Sem "da lista", riscar é concluir (ver parse_done).
        ("risca o pão", ()),
        ("riscar o fósforo", ()),
        ("apaga a tarefa", ("tarefa",)),
        ("remove a 2", ()),
    ],
)
def test_parse_remove(text: str, words: tuple[str, ...]) -> None:
    assert parse_remove(text) == words


@pytest.mark.parametrize(
    ("text", "numbers"),
    [
        ("remove a 2", (2,)),
        ("Tira o 1.", (1,)),
        ("apaga a tarefa 3", (3,)),
        ("exclui o item 2 da lista", (2,)),
        ("risca a 2 da lista", (2,)),
        ("risca a 2", ()),
        ("tira a segunda", (2,)),
        ("apaga 1 e 3", (1, 3)),
        ("tirar 2", ()),
        ("tira 2 fotos", ()),
        ("apaga tudo", ()),
        ("2", ()),
    ],
)
def test_parse_remove_numbers(text: str, numbers: tuple[int, ...]) -> None:
    assert parse_remove_numbers(text) == numbers


@pytest.mark.parametrize(
    ("delta", "expected"),
    [
        (timedelta(hours=1), "hoje às 10:00"),
        (timedelta(days=1), "amanhã às 09:00"),
        (timedelta(days=6), "sexta, 18/12 às 09:00"),
        (timedelta(days=20), "01/01 às 09:00"),
    ],
)
def test_format_when(delta: timedelta, expected: str) -> None:
    assert format_when(NOW + delta, NOW, ZONE) == expected


def test_format_delay() -> None:
    assert format_delay(NOW + timedelta(hours=1), NOW, ZONE) == "daqui a 1 hora (às 10:00)"
    assert format_delay(NOW + timedelta(minutes=30), NOW, ZONE) == "daqui a 30 min (às 09:30)"
    assert format_delay(NOW + timedelta(minutes=90), NOW, ZONE) is None


def test_cancel_only_the_next_touch() -> None:
    task = UUID(int=1)
    assert cancel_future_reminders(task, None)[0].chave == f"lembrete.{task}.1"
    assert cancel_future_reminders(task, 1)[0].chave == f"lembrete.{task}.2"
    assert cancel_future_reminders(task, 3) == []
