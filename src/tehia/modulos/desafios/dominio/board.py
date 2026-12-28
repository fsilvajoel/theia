"""Placar, meta e total do grupo. Sem I/O."""

from collections.abc import Sequence
from dataclasses import dataclass
from datetime import date

from tehia.modulos.desafios.dominio.challenge import Challenge
from tehia.shared.ids import UsuarioId


@dataclass(frozen=True, slots=True)
class Member:
    user_id: UsuarioId
    nickname: str
    joined_on: date
    today: date
    """Hoje no fuso da própria pessoa."""
    marked: frozenset[date]
    active: frozenset[date]


@dataclass(frozen=True, slots=True)
class BoardRow:
    nickname: str
    points: int
    position: int | None
    is_me: bool


def group_goal(members: int, duration: int) -> int:
    """60% de participantes vezes dias, arredondado para cima, só com inteiros."""
    raise NotImplementedError


def group_total(challenge: Challenge, members: Sequence[Member]) -> int | None:
    """Dias ativos do grupo no período; ``None`` com menos de 4 participantes.

    Por pessoa, ``active`` unido a ``marked`` desde a entrada, sem o hoje não marcado.
    """
    raise NotImplementedError


def leaderboard(members: Sequence[Member], me: UsuarioId) -> list[BoardRow]:
    """Os 3 primeiros e a própria linha (sem posição se fora deles); empate por apelido.

    Pontos são os dias de ``marked``: quem chama passa só os dias do período desde a entrada.
    """
    raise NotImplementedError
