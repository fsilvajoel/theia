"""Convite, entrada, saída, marcação e reação. Sem commit.

Quem trava pessoa e desafio trava nesta ordem.
"""

from dataclasses import dataclass, replace
from datetime import date, datetime
from enum import StrEnum
from uuid import UUID

from tehia.modulos.desafios.dominio.board import Member, group_goal, member_days
from tehia.modulos.desafios.dominio.challenge import (
    ENTRY_DAYS,
    Challenge,
    ChallengeId,
    Topic,
    can_mark,
    local_day,
)
from tehia.modulos.desafios.providers.repository import ChallengeRepository, MemberRow
from tehia.shared.credenciais import digest
from tehia.shared.ids import UsuarioId
from tehia.shared.portas.dias_ativos import ActiveDaysPort


class JoinStatus(StrEnum):
    JOINED = "entrou"
    ALREADY_IN = "ja_participa"
    FULL = "lotado"
    CLOSED = "entrada_encerrada"
    NOT_FOUND = "nao_encontrado"
    WAITING_RELEASE = "aguardando_liberacao"


class MarkStatus(StrEnum):
    DONE = "ok"
    UNCHANGED = "igual"
    NOT_ALLOWED = "dia_invalido"
    NOT_FOUND = "nao_encontrado"


@dataclass(frozen=True, slots=True)
class InvitePreview:
    topic: Topic
    duration: int
    starts_on: date
    owner_nickname: str


def to_member(
    challenge: Challenge, row: MemberRow, active: frozenset[date], now: datetime
) -> Member:
    """``marked`` sai só com os dias do período desde a entrada, no fuso da pessoa."""
    joined_on = local_day(row.joined_at, row.timezone)
    first = max(challenge.starts_on, joined_on)
    return Member(
        user_id=row.user_id,
        nickname=row.nickname,
        joined_on=joined_on,
        today=local_day(now, row.timezone),
        marked=frozenset(day for day in row.marked if first <= day <= challenge.last_day),
        active=active,
    )


async def freeze_goal(
    repository: ChallengeRepository, challenge: Challenge, now: datetime
) -> Challenge:
    """Fixa a meta, sob trava, no primeiro acesso após o 3º dia; devolve o desafio atual."""

    def due(current: Challenge) -> bool:
        elapsed = (local_day(now, current.timezone) - current.starts_on).days
        return current.released and current.goal is None and elapsed >= ENTRY_DAYS

    if not due(challenge):
        return challenge
    current = await repository.get(challenge.id, lock=True)
    if current is None:
        return challenge
    if not due(current):
        return current
    members = await repository.members(current.id)
    frozen = replace(current, goal=group_goal(len(members), current.duration))
    await repository.save(frozen)
    return frozen


async def leave_challenge(
    repository: ChallengeRepository,
    active_days: ActiveDaysPort,
    user_id: UsuarioId,
    challenge_id: ChallengeId,
    now: datetime,
) -> bool:
    """Regra de saída, usada por ``leave``, ``remove`` e pelo apagador.

    Os dias da pessoa passam a ``departed_days``, para o total não denunciar o que era dela.
    Fixa a meta antes; o dono passa a quem entrou primeiro; sem ninguém, o desafio é apagado.
    ``False`` se a pessoa não participa.
    """
    # A última saída apaga o desafio, e isso grava na rodada anterior.
    await repository.lock_with_previous(challenge_id)
    challenge = await repository.get(challenge_id, lock=True)
    if challenge is None:
        return False
    members = await repository.members(challenge_id)
    leaving = next((member for member in members if member.user_id == user_id), None)
    if leaving is None:
        return False
    remaining = [member for member in members if member.user_id != user_id]
    challenge = await freeze_goal(repository, challenge, now)
    # Antes de tirar a pessoa: as marcações dela são fonte de dia ativo.
    active = await active_days.days_by_user([user_id], challenge.starts_on, challenge.last_day)
    days = member_days(challenge, to_member(challenge, leaving, active[user_id], now))
    await repository.remove_member(challenge_id, user_id)
    if not remaining:
        await repository.delete(challenge_id)
        return True
    owner_id = remaining[0].user_id if challenge.owner_id == user_id else challenge.owner_id
    await repository.save(
        replace(challenge, owner_id=owner_id, departed_days=challenge.departed_days + days)
    )
    return True


class Participation:
    def __init__(
        self, repository: ChallengeRepository, secret: str, active_days: ActiveDaysPort
    ) -> None:
        self._repository = repository
        self._secret = secret
        self._active_days = active_days

    async def preview(self, token: str, now: datetime) -> InvitePreview | None:
        """Resumo público do convite; ``None`` para link inválido ou trocado."""
        challenge = await self._repository.lock_by_invite(digest(self._secret, token))
        if challenge is None:
            return None
        members = await self._repository.members(challenge.id)
        owner = next(m.nickname for m in members if m.user_id == challenge.owner_id)
        return InvitePreview(challenge.topic, challenge.duration, challenge.starts_on, owner)

    async def join(
        self, user_id: UsuarioId, token: str, now: datetime
    ) -> tuple[JoinStatus, ChallengeId | None]:
        """Entra pelo convite; o id é ``None`` só em ``NOT_FOUND``."""
        await self._repository.lock_user(user_id)
        challenge = await self._repository.lock_by_invite(digest(self._secret, token))
        if challenge is None:
            return JoinStatus.NOT_FOUND, None
        return await self._enter(user_id, challenge, now)

    async def join_next(
        self, user_id: UsuarioId, challenge_id: ChallengeId, now: datetime
    ) -> tuple[JoinStatus, ChallengeId | None]:
        """Quem participa de um desafio entra sem link na rodada seguinte.

        Vale só enquanto o convite da rodada seguinte não foi trocado: depois de remover
        alguém (ou de trocar o link), entra-se apenas pelo link novo.
        """
        await self._repository.lock_user(user_id)
        # O anterior é lido sem trava: só o desafio em que se entra é travado.
        previous = await self._repository.get(challenge_id)
        if previous is None or previous.next_id is None:
            return JoinStatus.NOT_FOUND, None
        members = await self._repository.members(challenge_id)
        if all(member.user_id != user_id for member in members):
            return JoinStatus.NOT_FOUND, None
        challenge = await self._repository.get(previous.next_id, lock=True)
        if challenge is None:
            return JoinStatus.NOT_FOUND, None
        members = await self._repository.members(challenge.id)
        joined = any(member.user_id == user_id for member in members)
        if not joined and challenge.invite_version > 1:
            return JoinStatus.NOT_FOUND, None
        return await self._enter(user_id, challenge, now)

    async def _enter(
        self, user_id: UsuarioId, challenge: Challenge, now: datetime
    ) -> tuple[JoinStatus, ChallengeId]:
        """Regras de vaga e prazo. Chame com a pessoa e o desafio travados."""
        members = await self._repository.members(challenge.id)
        if any(member.user_id == user_id for member in members):
            return JoinStatus.ALREADY_IN, challenge.id
        if not challenge.released:
            return JoinStatus.WAITING_RELEASE, challenge.id
        if not challenge.accepts_entry(local_day(now, challenge.timezone)):
            return JoinStatus.CLOSED, challenge.id
        if len(members) >= challenge.capacity:
            return JoinStatus.FULL, challenge.id
        await self._repository.add_member(challenge.id, user_id, now)
        return JoinStatus.JOINED, challenge.id

    async def leave(self, user_id: UsuarioId, challenge_id: ChallengeId, now: datetime) -> bool:
        """Sai do desafio; ``False`` se não participa."""
        return await leave_challenge(
            self._repository, self._active_days, user_id, challenge_id, now
        )

    async def mark(
        self,
        user_id: UsuarioId,
        timezone: str,
        challenge_id: ChallengeId,
        day: date,
        now: datetime,
    ) -> MarkStatus:
        """Marca hoje ou ontem no fuso da pessoa."""
        refusal = await self._refusal(user_id, timezone, challenge_id, day, now)
        if refusal is not None:
            return refusal
        done = await self._repository.mark(challenge_id, user_id, day, now)
        return MarkStatus.DONE if done else MarkStatus.UNCHANGED

    async def unmark(
        self,
        user_id: UsuarioId,
        timezone: str,
        challenge_id: ChallengeId,
        day: date,
        now: datetime,
    ) -> MarkStatus:
        """Desfaz a marcação de hoje ou ontem."""
        refusal = await self._refusal(user_id, timezone, challenge_id, day, now)
        if refusal is not None:
            return refusal
        done = await self._repository.unmark(challenge_id, user_id, day)
        return MarkStatus.DONE if done else MarkStatus.UNCHANGED

    async def clap(
        self, user_id: UsuarioId, challenge_id: ChallengeId, mark_id: UUID, on: bool
    ) -> bool:
        """``False`` se não participa ou a marcação não é do desafio."""
        # A trava impede que a saída ou o desfazer corram junto com a reação.
        if await self._repository.get(challenge_id, lock=True) is None:
            return False
        members = await self._repository.members(challenge_id)
        if all(member.user_id != user_id for member in members):
            return False
        return await self._repository.clap(challenge_id, mark_id, user_id, on)

    async def _refusal(
        self,
        user_id: UsuarioId,
        timezone: str,
        challenge_id: ChallengeId,
        day: date,
        now: datetime,
    ) -> MarkStatus | None:
        """Trava o desafio e diz por que a pessoa não pode mexer no dia, se não puder."""
        challenge = await self._repository.get(challenge_id, lock=True)
        if challenge is None:
            return MarkStatus.NOT_FOUND
        members = await self._repository.members(challenge_id)
        me = next((member for member in members if member.user_id == user_id), None)
        if me is None:
            return MarkStatus.NOT_FOUND
        today = local_day(now, timezone)
        joined_on = local_day(me.joined_at, timezone)
        if not can_mark(challenge, day, today, joined_on):
            return MarkStatus.NOT_ALLOWED
        return None
