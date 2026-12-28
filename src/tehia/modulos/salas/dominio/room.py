"""Sessão de 25 minutos, presença e resposta. Sem I/O."""

from dataclasses import dataclass
from datetime import date, datetime, timedelta
from enum import StrEnum
from typing import Final, NewType
from uuid import UUID

from tehia.shared.assuntos import Topic
from tehia.shared.ids import UsuarioId

SESSION_LENGTH: Final = timedelta(minutes=25)

RoomId = NewType("RoomId", UUID)


class Mode(StrEnum):
    NEUTRAL = "neutro"
    """"Ana está focando"; é o padrão."""
    TOPIC = "assunto"
    """Frase pronta do assunto do desafio."""


class Answer(StrEnum):
    """Resposta particular: nunca aparece para outra pessoa."""

    DONE = "fiz"
    PROGRESS = "avancei"
    STUCK = "travei"


@dataclass(frozen=True, slots=True)
class RoomChallenge:
    """O que a sala sabe do desafio."""

    id: UUID
    topic: Topic
    starts_on: date
    duration: int
    timezone: str
    """Fuso de quem criou; rege o calendário do desafio."""
    released: bool


@dataclass(frozen=True, slots=True)
class Room:
    id: RoomId
    challenge_id: UUID
    starts_at: datetime
    ends_at: datetime
    """``starts_at`` mais ``SESSION_LENGTH``: todos terminam juntos."""


@dataclass(frozen=True, slots=True)
class Presence:
    user_id: UsuarioId
    nickname: str
    mode: Mode
    entered_at: datetime


def is_running(challenge: RoomChallenge, now: datetime) -> bool:
    """Liberado e, no fuso do desafio, entre o primeiro e o último dia (inclusive)."""
    raise NotImplementedError


def is_open(room: Room, now: datetime) -> bool:
    """``starts_at <= now < ends_at``."""
    raise NotImplementedError


def session_day(room: Room, timezone: str) -> date:
    """Data de ``starts_at`` no fuso da pessoa: é o dia que o "Fiz" guarda."""
    raise NotImplementedError


def answer_deadline(room: Room, timezone: str) -> datetime:
    """Instante (exclusivo) em que acaba o dia seguinte ao de ``ends_at``, no fuso da pessoa."""
    raise NotImplementedError
