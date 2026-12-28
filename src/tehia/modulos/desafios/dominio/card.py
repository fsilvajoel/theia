"""O que entra no cartão da retrospectiva, e o texto equivalente. Sem I/O.

Tudo aqui é tratado como público: nada de tarefa, placar alheio ou dia individual.
"""

import unicodedata
from collections.abc import Sequence, Set
from datetime import date, timedelta
from typing import Final

from tehia.modulos.desafios.dominio.board import Member, current_goal, group_total
from tehia.modulos.desafios.dominio.challenge import PAID_CAPACITY, Challenge, Topic
from tehia.shared.ids import UsuarioId
from tehia.shared.portas.challenge_card import ChallengeCardContent

_DAYS_AFTER_END: Final = 2
_TOPIC_NAMES: Final[dict[Topic, str]] = {
    Topic.STUDY: "Estudos",
    Topic.READING: "Leitura",
    Topic.LANGUAGES: "Idiomas",
    Topic.PROJECT: "Projeto",
    Topic.CREATION: "Criação",
}


def card_available_from(challenge: Challenge) -> date:
    """Dois dias depois do último: ainda dá para marcar "ontem" e o total fecha."""
    return challenge.last_day + timedelta(days=_DAYS_AFTER_END)


def _alphabetical(nickname: str) -> tuple[str, str]:
    """Ordem alfabética sem que o acento jogue o nome para o fim."""
    decomposed = unicodedata.normalize("NFKD", nickname.casefold())
    return "".join(c for c in decomposed if not unicodedata.combining(c)), nickname


def build_card(
    challenge: Challenge,
    members: Sequence[Member],
    me: UsuarioId,
    authorized: Set[UsuarioId],
    *,
    show_points: bool,
    show_nickname: bool,
    site: str | None,
) -> ChallengeCardContent:
    """``members`` são os participantes atuais; ``me`` precisa estar entre eles.

    Os outros aparecem se autorizaram; eu, só se pedir (``show_nickname``).
    """
    mine = next(member for member in members if member.user_id == me)
    topic = _TOPIC_NAMES[challenge.topic]
    duration = challenge.duration
    total = group_total(challenge, members)
    if total is None:
        headline = f"Fizemos {duration} dias de {topic}"
        goal_reached = False
    elif total == 0:
        # Sem número: "somamos 0" soaria como cobrança.
        headline = f"Nosso desafio de {duration} dias de {topic}"
        goal_reached = False
    else:
        unit = "dia ativo" if total == 1 else "dias ativos"
        headline = f"Juntos somamos {total} {unit}"
        goal_reached = total >= current_goal(challenge, len(members))
    shown = (
        member.nickname
        for member in members
        if (show_nickname if member.user_id == me else member.user_id in authorized)
    )
    return ChallengeCardContent(
        title=f"{topic} · {duration} dias",
        period=f"{challenge.starts_on:%d/%m} a {challenge.last_day:%d/%m}",
        headline=headline,
        goal_reached=goal_reached,
        nicknames=tuple(sorted(filter(None, shown), key=_alphabetical))[:PAID_CAPACITY],
        my_points=f"Marquei {len(mine.marked)} de {duration} dias" if show_points else None,
        site=site,
    )


def card_text(content: ChallengeCardContent) -> str:
    """A mesma informação da imagem, para o texto alternativo e o compartilhamento."""
    sentences = ["Tehia", content.title, content.period, content.headline]
    if content.goal_reached:
        sentences.append("Meta batida")
    if content.nicknames:
        sentences.append(f"Com: {', '.join(content.nicknames)}")
    if content.my_points is not None:
        sentences.append(content.my_points)
    if content.site is not None:
        sentences.append(content.site)
    return ". ".join(sentences) + "."
