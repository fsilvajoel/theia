"""Convite, entrada, saída, marcação e reação. Sem commit.

Quem trava pessoa e desafio trava nesta ordem.
"""

from dataclasses import dataclass
from datetime import date, datetime
from enum import StrEnum
from uuid import UUID

from tehia.modulos.desafios.dominio.challenge import Challenge, ChallengeId, Topic
from tehia.modulos.desafios.providers.repository import ChallengeRepository
from tehia.shared.ids import UsuarioId


class JoinStatus(StrEnum):
    JOINED = "entrou"
    ALREADY_IN = "ja_participa"
    FULL = "lotado"
    CLOSED = "entrada_encerrada"
    NOT_FOUND = "nao_encontrado"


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


async def freeze_goal(
    repository: ChallengeRepository, challenge: Challenge, now: datetime
) -> Challenge:
    """Fixa a meta, sob trava, no primeiro acesso após o 3º dia; devolve o desafio atual."""
    raise NotImplementedError


async def leave_challenge(
    repository: ChallengeRepository, user_id: UsuarioId, challenge_id: ChallengeId, now: datetime
) -> bool:
    """Regra de saída, usada por ``Participation.leave`` e pelo apagador.

    Fixa a meta antes; o dono passa a quem entrou primeiro; sem ninguém, o desafio é apagado.
    ``False`` se a pessoa não participa.
    """
    raise NotImplementedError


class Participation:
    def __init__(self, repository: ChallengeRepository, secret: str) -> None:
        self._repository = repository
        self._secret = secret

    async def preview(self, token: str, now: datetime) -> InvitePreview | None:
        """Resumo público do convite; ``None`` para link inválido ou trocado."""
        raise NotImplementedError

    async def join(
        self, user_id: UsuarioId, token: str, now: datetime
    ) -> tuple[JoinStatus, ChallengeId | None]:
        """Entra pelo convite; o id é ``None`` só em ``NOT_FOUND``."""
        raise NotImplementedError

    async def leave(self, user_id: UsuarioId, challenge_id: ChallengeId, now: datetime) -> bool:
        """Sai do desafio; ``False`` se não participa."""
        raise NotImplementedError

    async def mark(
        self,
        user_id: UsuarioId,
        timezone: str,
        challenge_id: ChallengeId,
        day: date,
        now: datetime,
    ) -> MarkStatus:
        """Marca hoje ou ontem no fuso da pessoa."""
        raise NotImplementedError

    async def unmark(
        self,
        user_id: UsuarioId,
        timezone: str,
        challenge_id: ChallengeId,
        day: date,
        now: datetime,
    ) -> MarkStatus:
        """Desfaz a marcação de hoje ou ontem."""
        raise NotImplementedError

    async def clap(
        self, user_id: UsuarioId, challenge_id: ChallengeId, mark_id: UUID, on: bool
    ) -> bool:
        """``False`` se não participa ou a marcação não é do desafio."""
        raise NotImplementedError
