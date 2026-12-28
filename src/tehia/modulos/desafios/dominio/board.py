"""Placar, meta e total do grupo. Sem I/O."""

from collections.abc import Sequence
from dataclasses import dataclass
from datetime import date
from typing import Final

from tehia.modulos.desafios.dominio.challenge import MIN_FOR_TOTAL, Challenge
from tehia.shared.ids import UsuarioId

_TOP: Final = 3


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
    return (members * duration * 3 + 4) // 5


def current_goal(challenge: Challenge, members: int) -> int:
    """Meta já fixada ou, antes disso, a dos participantes de agora."""
    if challenge.goal is not None:
        return challenge.goal
    return group_goal(members, challenge.duration)


def member_days(challenge: Challenge, member: Member) -> int:
    """Quanto a pessoa soma ao grupo: ``active`` unido a ``marked`` no período, desde a entrada.

    O hoje dela só conta se estiver marcado.
    """
    first = max(challenge.starts_on, member.joined_on)
    return sum(
        first <= day <= challenge.last_day and (day in member.marked or day < member.today)
        for day in member.active | member.marked
    )


def group_total(challenge: Challenge, members: Sequence[Member]) -> int | None:
    """Dias ativos do grupo no período; ``None`` com menos de 4 participantes atuais.

    Soma ``member_days`` de quem está com o que ``departed_days`` guardou de quem saiu.
    """
    if len(members) < MIN_FOR_TOTAL:
        return None
    return challenge.departed_days + sum(member_days(challenge, member) for member in members)


def leaderboard(members: Sequence[Member], me: UsuarioId) -> list[BoardRow]:
    """Os 3 primeiros e a própria linha (sem posição se abaixo do 3º lugar); empate por apelido.

    Quem está com 0 ponto só aparece para si: o grupo não sabe quem ainda não veio.
    Pontos são os dias de ``marked``: quem chama passa só os dias do período desde a entrada.
    """
    ranked = sorted(members, key=lambda m: (-len(m.marked), m.nickname.casefold()))
    rows: list[BoardRow] = []
    position = 0
    for index, member in enumerate(ranked):
        points = len(member.marked)
        if index == 0 or points != len(ranked[index - 1].marked):
            position = index + 1
        is_me = member.user_id == me
        if index < _TOP and (points or is_me):
            rows.append(BoardRow(member.nickname, points, position, is_me))
        elif is_me:
            shown = position if position <= _TOP else None
            rows.append(BoardRow(member.nickname, points, shown, is_me))
    return rows
