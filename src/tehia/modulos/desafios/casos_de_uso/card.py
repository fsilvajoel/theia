"""Cartão da retrospectiva: o que mostrar e quem autorizou o apelido. Sem commit."""

from dataclasses import dataclass
from datetime import date, datetime

from tehia.modulos.desafios.casos_de_uso.participate import freeze_goal, to_member
from tehia.modulos.desafios.dominio.card import build_card, card_available_from
from tehia.modulos.desafios.dominio.challenge import ChallengeId, local_day
from tehia.modulos.desafios.providers.repository import ChallengeRepository
from tehia.shared.ids import UsuarioId
from tehia.shared.portas.challenge_card import ChallengeCardContent
from tehia.shared.portas.dias_ativos import ActiveDaysPort


@dataclass(frozen=True, slots=True)
class CardState:
    available_from: date
    content: ChallengeCardContent | None
    """``None`` antes do prazo e em desafio nunca liberado."""
    authorized: bool
    """Se o apelido de quem lê pode sair no cartão dos outros."""


class ChallengeCards:
    def __init__(
        self, repository: ChallengeRepository, active_days: ActiveDaysPort, site: str | None
    ) -> None:
        self._repository = repository
        self._active_days = active_days
        self._site = site

    async def state(
        self,
        user_id: UsuarioId,
        challenge_id: ChallengeId,
        now: datetime,
        *,
        show_points: bool,
        show_nickname: bool,
    ) -> CardState | None:
        """``None`` para desafio inexistente ou alheio, sem distinção."""
        # Mesma trava do detalhe: participantes e ``departed_days`` saem coerentes.
        challenge = await self._repository.get(challenge_id, lock=True)
        if challenge is None:
            return None
        rows = await self._repository.members(challenge_id)
        me = next((row for row in rows if row.user_id == user_id), None)
        if me is None:
            return None
        available_from = card_available_from(challenge)
        # O prazo precisa ter chegado no calendário do desafio e no de quem lê.
        today = min(local_day(now, challenge.timezone), local_day(now, me.timezone))
        if not challenge.released or today < available_from:
            return CardState(available_from, None, me.on_card)
        challenge = await freeze_goal(self._repository, challenge, now)
        active = await self._active_days.days_by_user(
            [row.user_id for row in rows], challenge.starts_on, challenge.last_day
        )
        content = build_card(
            challenge,
            [to_member(challenge, row, active[row.user_id], now) for row in rows],
            user_id,
            {row.user_id for row in rows if row.on_card},
            show_points=show_points,
            show_nickname=show_nickname,
            site=self._site,
        )
        return CardState(available_from, content, me.on_card)

    async def authorize(self, user_id: UsuarioId, challenge_id: ChallengeId, on: bool) -> bool:
        """Vale em qualquer fase; ``False`` se a pessoa não participa."""
        # A trava faz fila com a saída.
        if await self._repository.get(challenge_id, lock=True) is None:
            return False
        rows = await self._repository.members(challenge_id)
        if all(row.user_id != user_id for row in rows):
            return False
        await self._repository.set_card_consent(challenge_id, user_id, on)
        return True
