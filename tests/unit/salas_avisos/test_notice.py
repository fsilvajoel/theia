"""Quando o aviso pode sair e o token do link que o desliga."""

from datetime import UTC, datetime, timedelta
from typing import Final
from uuid import uuid4

import pytest

from tehia.modulos.salas.dominio.notice import (
    may_notify,
    read_unsubscribe_token,
    unsubscribe_token,
)
from tehia.shared.ids import UsuarioId

from .support import NOW, candidate

SECRET: Final = "s" * 32


def _local(day: int, hour: int, minute: int, month: int = 12, year: int = 2026) -> datetime:
    """Hora de São Paulo (UTC-3)."""
    return datetime(year, month, day, hour, minute, tzinfo=UTC) + timedelta(hours=3)


@pytest.mark.parametrize(
    ("hour", "minute", "expected"),
    [(8, 59, False), (9, 0, True), (20, 59, True), (21, 0, False)],
)
def test_so_sai_das_9_as_21(hour: int, minute: int, expected: bool) -> None:
    now = _local(28, hour, minute)
    assert may_notify(candidate(now), now) is expected


@pytest.mark.parametrize(
    ("remaining", "expected"),
    [(timedelta(minutes=5), True), (timedelta(minutes=4, seconds=59), False)],
)
def test_so_sai_com_5_minutos_ou_mais_pela_frente(remaining: timedelta, expected: bool) -> None:
    assert may_notify(candidate(remaining=remaining), NOW) is expected


@pytest.mark.parametrize(
    ("now", "expected"),
    [
        (_local(26, 12, 0), False),
        (_local(27, 9, 0), True),
        (_local(2, 20, 59, month=1, year=2027), True),
        (_local(3, 9, 0, month=1, year=2027), False),
    ],
)
def test_so_sai_com_o_desafio_em_andamento(now: datetime, expected: bool) -> None:
    assert may_notify(candidate(now), now) is expected


def test_desafio_nao_liberado_nao_avisa() -> None:
    assert may_notify(candidate(released=False), NOW) is False


def test_horario_vale_no_fuso_da_pessoa() -> None:
    # 21:30 em Lisboa, 18:30 em São Paulo.
    now = datetime(2026, 12, 28, 21, 30, tzinfo=UTC)
    assert may_notify(candidate(now, timezone="Europe/Lisbon"), now) is False
    assert may_notify(candidate(now), now) is True


def test_token_ida_e_volta_sem_preenchimento() -> None:
    user_id = UsuarioId(uuid4())
    token = unsubscribe_token(SECRET, user_id)
    head, signature = token.split(".")
    assert head == user_id.hex
    assert len(signature) == 43
    assert "=" not in signature
    assert read_unsubscribe_token(SECRET, token) == user_id


def test_token_alterado_em_qualquer_posicao_nao_vale() -> None:
    token = unsubscribe_token(SECRET, UsuarioId(uuid4()))
    for index, char in enumerate(token):
        changed = token[:index] + ("A" if char != "A" else "B") + token[index + 1 :]
        assert read_unsubscribe_token(SECRET, changed) is None, index


@pytest.mark.parametrize("token", ["", "semponto", ".", "a.b.c", "zz.zz", "é.é", "\ud800.x"])
def test_token_malformado_nao_vale(token: str) -> None:
    assert read_unsubscribe_token(SECRET, token) is None


def test_token_de_outro_segredo_nao_vale() -> None:
    token = unsubscribe_token("o" * 32, UsuarioId(uuid4()))
    assert read_unsubscribe_token(SECRET, token) is None
