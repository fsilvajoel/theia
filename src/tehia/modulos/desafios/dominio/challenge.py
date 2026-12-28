"""Assunto, desafio, calendário e convite. Sem I/O."""

from dataclasses import dataclass
from datetime import date
from enum import StrEnum
from typing import Final, NewType
from uuid import UUID

from tehia.shared.ids import UsuarioId


class Topic(StrEnum):
    STUDY = "estudos"
    READING = "leitura"
    LANGUAGES = "idiomas"
    PROJECT = "projeto"
    CREATION = "criacao"


DURATIONS: Final = (7, 21)
FREE_CAPACITY: Final = 4
PAID_CAPACITY: Final = 10
ENTRY_DAYS: Final = 3
MIN_FOR_TOTAL: Final = 4

ChallengeId = NewType("ChallengeId", UUID)


class Phase(StrEnum):
    WAITING_RELEASE = "aguardando"
    UPCOMING = "em_breve"
    OPEN = "aberto"
    """Em andamento, ainda aceitando entrada."""
    RUNNING = "fechado"
    """Em andamento, entrada encerrada."""
    FINISHED = "encerrado"


@dataclass(frozen=True, slots=True)
class Challenge:
    id: ChallengeId
    owner_id: UsuarioId
    topic: Topic
    duration: int
    starts_on: date
    timezone: str
    """Fuso de quem criou; rege o calendário do desafio."""
    capacity: int
    invite_version: int
    released: bool
    goal: int | None
    next_id: ChallengeId | None

    @property
    def last_day(self) -> date:
        """``starts_on`` mais ``duration - 1`` dias."""
        raise NotImplementedError

    def phase(self, today: date) -> Phase:
        """Fase no dia ``today`` do calendário do desafio."""
        raise NotImplementedError

    def accepts_entry(self, today: date) -> bool:
        """Liberado e ainda não passou do 3º dia."""
        raise NotImplementedError


def invite_token(secret: str, challenge_id: ChallengeId, version: int) -> str:
    """HMAC-SHA256 de ``convite:{id}:{versão}`` em base64 url sem ``=`` (43 caracteres)."""
    raise NotImplementedError


def can_mark(challenge: Challenge, day: date, today: date, joined_on: date) -> bool:
    """Só hoje e ontem, dentro do período e não antes da entrada."""
    raise NotImplementedError
